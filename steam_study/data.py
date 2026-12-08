"""Read preserved inputs and report issues without repairing observations."""

import hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException

from . import config

FINDING_COLUMNS = (
    "record", "worksheet", "channel", "source_row", "source_cell",
    "previous_source_row", "previous_source_cell", "issue", "severity",
    "blocks_calculation", "decision", "reason", "raw_value", "previous_raw_value",
    "elapsed_hours", "previous_elapsed_hours", "source_file", "source_sha256",
)


def finding(record, issue, reason, *, channel="", row="", column="",
            previous_row="", blocking=False, decision="retain", severity="info",
            raw_value="", previous_raw_value="", elapsed_hours="",
            previous_elapsed_hours=""):
    """Use original Excel row numbers and channel IDs for observation traceability."""
    return {
        "record": record, "worksheet": config.RECORDS[record]["worksheet"],
        "channel": channel, "source_row": row,
        "source_cell": f"{column}{row}" if column and row != "" else "",
        "previous_source_row": previous_row,
        "previous_source_cell": f"{column}{previous_row}" if column and previous_row != "" else "",
        "issue": issue, "severity": "error" if blocking else severity,
        "blocks_calculation": blocking, "decision": decision, "reason": reason,
        "raw_value": raw_value, "previous_raw_value": previous_raw_value,
        "elapsed_hours": elapsed_hours, "previous_elapsed_hours": previous_elapsed_hours,
    }


def load_record(book, record):
    """Trim only trailing empty formatting; retain internal blank observations."""
    mapping = config.RECORDS[record]
    if mapping["worksheet"] not in book.sheetnames:
        raise ValueError(f"Required worksheet is missing: {mapping['worksheet']}")
    sheet = book[mapping["worksheet"]]
    rows = list(sheet.iter_rows(values_only=True))
    while rows and all(value is None for value in rows[-1]):
        rows.pop()
    if not rows:
        raise ValueError("Worksheet has no populated header or observations.")
    width = max(i + 1 for row in rows for i, value in enumerate(row) if value is not None)
    header = list(rows[0][:width])
    expected = [mapping["time_header"], *config.CHANNEL_IDS]
    if header != expected:
        raise ValueError(f"Headers must preserve the original mapping. Expected {expected!r}; found {header!r}.")
    frame = pd.DataFrame(
        [row[:width] for row in rows[1:]],
        columns=[config.TIME_COLUMN, *config.CHANNEL_IDS],
        index=pd.Index(range(2, len(rows) + 1), name="source_row"),
        dtype=object,
    )
    frame.attrs["declared_dimension"] = sheet.calculate_dimension()
    frame.attrs["populated_dimension"] = f"A1:{get_column_letter(width)}{len(rows)}"
    return frame


def assess_record(frame, record):
    """Return findings and eligibility; never mutate, reorder or fill the frame."""
    if record not in config.RECORDS:
        raise ValueError(f"Unknown record: {record}")
    if list(frame.columns) != [config.TIME_COLUMN, *config.CHANNEL_IDS]:
        raise ValueError("Input columns must retain the configured time/channel mapping.")
    if not frame.index.is_unique or any(not isinstance(row, (int, np.integer)) or row < 2 for row in frame.index):
        raise ValueError("Source observation indices must be unique Excel row numbers starting at 2.")

    findings = []
    numeric = {}
    for name in frame.columns:
        channel = "" if name == config.TIME_COLUMN else name
        column = "A" if name == config.TIME_COLUMN else config.CHANNEL_COLUMNS[name]
        values = pd.to_numeric(frame[name], errors="coerce").to_numpy(dtype=float, na_value=np.nan, copy=True)
        for i, (row, raw) in enumerate(frame[name].items()):
            missing = raw is None or (isinstance(raw, str) and not raw.strip()) or bool(pd.isna(raw))
            if missing:
                issue = "missing_value"
            elif isinstance(raw, (bool, np.bool_)) or np.isnan(values[i]):
                issue = "nonnumeric_value"
            elif not np.isfinite(values[i]):
                issue = "nonfinite_value"
            else:
                continue
            values[i] = np.nan
            findings.append(finding(record, issue, "A finite numeric observation is required; original value retained.",
                                    channel=channel, row=int(row), column=column,
                                    blocking=True, decision="withhold_complete_window", raw_value=raw))
        numeric[name] = values

    times = numeric[config.TIME_COLUMN]
    rows = frame.index.to_numpy()
    time_bad = any(item["blocks_calculation"] and not item["channel"] for item in findings)
    if len(frame) < 2:
        time_bad = True
        findings.append(finding(record, "insufficient_observations", "At least two observations are required for integration.",
                                blocking=True, decision="withhold_complete_window"))
    seen = set()
    for i, time in enumerate(times):
        if not np.isfinite(time):
            continue
        issues = []
        if time < 0:
            issues.append(("negative_elapsed_time", "Elapsed hours cannot be negative."))
        if time in seen:
            issues.append(("duplicate_timestamp", "Repeated timestamp; do not aggregate or drop observations automatically."))
        seen.add(time)
        if i and np.isfinite(times[i - 1]) and time < times[i - 1]:
            issues.append(("decreasing_timestamp", "Timestamp decreases in source order; do not sort automatically."))
        for issue, reason in issues:
            time_bad = True
            findings.append(finding(record, issue, reason, row=int(rows[i]), column="A",
                                    previous_row=int(rows[i - 1]) if i else "",
                                    blocking=True, decision="withhold_complete_window",
                                    raw_value=frame.iloc[i, 0], previous_raw_value=frame.iloc[i - 1, 0] if i else ""))

    deltas = np.diff(times)
    positive = deltas[np.isfinite(deltas) & (deltas > 0)]
    if positive.size:
        median_interval = float(np.median(positive))
        for i, delta in enumerate(deltas, start=1):
            if np.isfinite(delta) and delta > 0 and not np.isclose(
                    delta, median_interval, rtol=config.TIME_INTERVAL_RTOL,
                    atol=config.TIME_INTERVAL_ATOL_HOURS):
                findings.append(finding(record, "irregular_interval",
                                        f"Positive interval {delta:g} hours differs from median {median_interval:g}; retain and use actual intervals in later integration.",
                                        row=int(rows[i]), column="A", previous_row=int(rows[i - 1]),
                                        decision="retain_actual_intervals", raw_value=frame.iloc[i, 0], previous_raw_value=frame.iloc[i - 1, 0],
                                        elapsed_hours=times[i], previous_elapsed_hours=times[i - 1]))

    blocked_channels = set()
    for channel in config.CHANNEL_IDS:
        values = numeric[channel]
        column = config.CHANNEL_COLUMNS[channel]
        channel_bad = time_bad or any(item["blocks_calculation"] and item["channel"] == channel for item in findings)
        if channel_bad:
            blocked_channels.add(channel)
        for i, delta in enumerate(deltas, start=1):
            if not (np.isfinite(delta) and delta > 0 and np.isfinite(values[i - 1:i + 1]).all()):
                continue
            rate = abs(values[i] - values[i - 1]) / (delta * config.MINUTES_PER_HOUR)
            if rate > config.UNUSUAL_CHANGE_C_PER_MINUTE:
                findings.append(finding(record, "unusual_temperature_change",
                                        f"Absolute adjacent change exceeds the {config.UNUSUAL_CHANGE_C_PER_MINUTE:g} assumed-C/min review screen; cause unknown. This is not an error diagnosis or acceptance criterion.",
                                        channel=channel, row=int(rows[i]), column=column,
                                        previous_row=int(rows[i - 1]), severity="warning", decision="retain_pending_review",
                                        raw_value=frame.iloc[i][channel], previous_raw_value=frame.iloc[i - 1][channel],
                                        elapsed_hours=times[i], previous_elapsed_hours=times[i - 1]))
        findings.append(finding(record, "channel_assessment",
                                "Structural eligibility only, conditional on assumed Celsius and review of warnings; no corrections or observation exclusions applied."
                                if not channel_bad else "Complete-window calculation withheld because of the reported input blockers; raw observations retained.",
                                channel=channel, blocking=channel_bad,
                                decision="withhold_complete_window" if channel_bad else "eligible_under_assumptions"))

    summary = {
        "record": record, "worksheet": config.RECORDS[record]["worksheet"],
        "observations": len(frame), "channels": len(config.CHANNEL_IDS),
        "start_hours": float(times[0]) if len(times) and np.isfinite(times[0]) else None,
        "end_hours": float(times[-1]) if len(times) and np.isfinite(times[-1]) else None,
        "blocked_channels": sorted(blocked_channels),
    }
    checks = {issue: sum(item["issue"] == issue for item in findings) for issue in (
        "missing_value", "nonnumeric_value", "nonfinite_value", "duplicate_timestamp",
        "decreasing_timestamp", "negative_elapsed_time", "irregular_interval", "unusual_temperature_change",
    )}
    findings.append(finding(record, "quality_check_summary",
                            repr(checks) + "; corrections=0; observation exclusions=0."))
    findings.append(finding(record, "record_coverage", repr(summary)))
    return findings, summary


def assess_inputs(path=config.SOURCE_WORKBOOK):
    """Assess both records, recording source fingerprint, context and input failures."""
    if config.SOURCE_SUPPORTED_CORRECTIONS:
        raise ValueError("Configured corrections need an explicit, tested implementation before use.")
    path = Path(path)
    findings, records, summaries = [], {}, []
    source_hash = ""
    try:
        source_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        book = load_workbook(path, read_only=True, data_only=False)
    except (OSError, BadZipFile, InvalidFileException, ET.ParseError, KeyError) as exc:
        for record in config.RECORDS:
            findings.append(finding(record, "source_unreadable", str(exc), blocking=True,
                                    decision="withhold_complete_window"))
    else:
        try:
            properties = book.properties
            property_note = repr({name: getattr(properties, name) for name in
                                  ("creator", "lastModifiedBy", "created", "modified")})
            for record in config.RECORDS:
                try:
                    frame = load_record(book, record)
                except ValueError as exc:
                    findings.append(finding(record, "record_input_error", str(exc), blocking=True,
                                            decision="withhold_complete_window"))
                    continue
                records[record] = frame
                record_findings, summary = assess_record(frame, record)
                findings.extend(record_findings)
                summaries.append(summary)
                findings.append(finding(record, "source_dimensions", repr(frame.attrs)))
                findings.append(finding(record, "file_properties",
                                        property_note + "; file properties do not establish data authorship or acquisition dates."))
        finally:
            book.close()
        with ZipFile(path) as archive:
            app = ET.fromstring(archive.read("docProps/app.xml")) if "docProps/app.xml" in archive.namelist() else None
            company = next((node.text for node in app.iter() if node.tag.endswith("}Company")), None) if app is not None else None
            broken = sum(node.text is not None and "#REF!" in node.text
                         for name in archive.namelist() if name.startswith("xl/charts/") and name.endswith(".xml")
                         for node in ET.fromstring(archive.read(name)).iter() if node.tag.endswith("}f"))
        for record in config.RECORDS:
            findings.append(finding(record, "source_context",
                                    f"Company property={company!r}; storage-path breadcrumb and company do not establish provenance. Source attribution and redistribution rights unresolved; channel roles, calibration, acquisition dates and operating conditions unknown."))
            findings.append(finding(record, "temperature_units_unconfirmed",
                                    config.TEMPERATURE_UNITS, severity="warning", decision="retain_assumption"))
            findings.append(finding(record, "unrecorded_channel_ids",
                                    "CH15, CH18, CH21 and CH27 absent from worksheet headers; reason unknown. No data fabricated."))
            if broken and record == "perforated_plate":
                findings.append(finding(record, "broken_chart_references",
                                        f"Embedded chart contains {broken} broken references; use worksheet cells, not chart caches.", severity="warning"))
            if source_hash != config.SOURCE_SHA256:
                findings.append(finding(record, "source_fingerprint_changed",
                                        "Workbook differs from the inspected original; review provenance and configured mappings before calculation.",
                                        blocking=True, decision="withhold_complete_window"))
        if source_hash != config.SOURCE_SHA256:
            for item in findings:
                if item["issue"] == "channel_assessment":
                    item.update(blocks_calculation=True, severity="error", decision="withhold_complete_window",
                                reason="Source fingerprint changed; review provenance before calculation.")
            for summary in summaries:
                summary["blocked_channels"] = list(config.CHANNEL_IDS)
            for item in findings:
                if item["issue"] == "record_coverage":
                    item["reason"] = repr(next(summary for summary in summaries if summary["record"] == item["record"]))
    table = pd.DataFrame(findings)
    table["source_file"] = path.name
    table["source_sha256"] = source_hash
    table = table.reindex(columns=FINDING_COLUMNS).fillna("")
    return records, table, summaries
