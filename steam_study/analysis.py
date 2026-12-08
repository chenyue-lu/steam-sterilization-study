"""Probe-level modeled exposure over preserved observed windows."""

import numpy as np
import pandas as pd
from scipy.integrate import cumulative_trapezoid

from . import config
from .data import FINDING_COLUMNS, finding

CALCULATED = "calculated_observed_window"
ASSUMPTIONS = (
    "Celsius assumed, unconfirmed; modeled exposure only. Unusual observations retained "
    "without correction; warning causes, probe roles and operating comparability unknown."
)
PROFILE_COLUMNS = (
    "record", "worksheet", "channel", "source_row", "source_cell", "elapsed_hours",
    "elapsed_minutes", "temperature_observed", "temperature_assumed_c", "lethal_rate",
    "cumulative_f0_minutes", "calculation_status", "calculation_limitation",
    "temperature_units", "source_file", "source_sha256",
)


def lethal_rates(temperature_c):
    """Dimensionless L = 10**((T - reference)/z), with assumed Celsius inputs."""
    temperatures = np.asarray(temperature_c, dtype=float)
    if temperatures.ndim != 1 or not np.isfinite(temperatures).all():
        raise ValueError("Temperatures must be a finite one-dimensional numeric array.")
    if not np.isfinite([config.REFERENCE_TEMPERATURE_C, config.Z_C]).all() or config.Z_C <= 0:
        raise ValueError("Reference temperature must be finite and z must be finite and positive.")
    try:
        with np.errstate(over="raise", invalid="raise"):
            rates = np.power(10.0, (temperatures - config.REFERENCE_TEMPERATURE_C) / config.Z_C)
    except FloatingPointError as exc:
        raise ValueError("Lethal-rate calculation exceeds finite numeric range; no values clipped.") from exc
    return rates


def calculate_exposure(elapsed_hours, temperature_c):
    """Return lethal rates and cumulative F₀ minutes using actual intervals.

    The first observation has zero cumulative exposure even if its timestamp is
    nonzero. No exposure before it or after the last point is added. Missing
    values are rejected rather than bridged; positive unequal intervals are valid.
    """
    hours = np.asarray(elapsed_hours, dtype=float)
    temperatures = np.asarray(temperature_c, dtype=float)
    if hours.ndim != 1 or temperatures.shape != hours.shape or len(hours) < 2:
        raise ValueError("Time and temperature arrays must be one-dimensional, equal-length and have at least two observations.")
    if not np.isfinite(hours).all() or (hours < 0).any() or (np.diff(hours) <= 0).any():
        raise ValueError("Elapsed hours must be finite, nonnegative and strictly increasing.")
    rates = lethal_rates(temperatures)
    try:
        with np.errstate(over="raise", invalid="raise"):
            minutes = (hours - hours[0]) * config.MINUTES_PER_HOUR
            cumulative = cumulative_trapezoid(rates, x=minutes, initial=0.0)
    except FloatingPointError as exc:
        raise ValueError("Integrated exposure exceeds finite numeric range; complete-window result withheld.") from exc
    if not np.isfinite(cumulative).all() or (np.diff(cumulative) < 0).any():
        raise ValueError("Cumulative exposure must be finite and nondecreasing.")
    return rates, cumulative


def numeric_view(values):
    """Keep invalid source values in raw columns, with gaps in numeric plot data."""
    numbers = pd.to_numeric(values, errors="coerce").to_numpy(dtype=float, na_value=np.nan, copy=True)
    numbers[[isinstance(value, (bool, np.bool_)) for value in values]] = np.nan
    numbers[~np.isfinite(numbers)] = np.nan
    return numbers


def eligible_final_probes(probes):
    """Select finite, defensible full-observed-window results, retaining zero F₀."""
    return [item for item in probes if item["recorded"] and item["calculation_status"] == CALCULATED
            and pd.notna(item["final_f0_minutes"]) and np.isfinite(item["final_f0_minutes"])]


def describe_final_f0(probes):
    """Descriptive spread of recorded channel results, never cycle repeatability."""
    included = eligible_final_probes(probes)
    included_ids = {item["channel"] for item in included}
    excluded = [item for item in probes if item["recorded"] and item["channel"] not in included_ids]
    values = np.array([item["final_f0_minutes"] for item in included], dtype=float)
    count = len(values)
    mean = float(values.mean()) if count else np.nan
    sd = float(values.std(ddof=config.DESCRIPTIVE_SD_DDOF)) if count >= 2 else np.nan
    q1, q3 = np.quantile(values, [0.25, 0.75], method=config.DESCRIPTIVE_QUANTILE_METHOD) if count else (np.nan, np.nan)
    return {
        "descriptive_included_channels": count,
        "descriptive_excluded_channels": len(excluded) if any(item["recorded"] for item in probes) else np.nan,
        "descriptive_included_channel_ids": ";".join(item["channel"] for item in included),
        "descriptive_excluded_channel_ids": ";".join(item["channel"] for item in excluded),
        "mean_f0_minutes": mean,
        "median_f0_minutes": float(np.median(values)) if count else np.nan,
        "sd_f0_minutes": sd,
        "cv_f0_percent": 100 * sd / mean if count >= 2 and mean != 0 else np.nan,
        "q1_f0_minutes": float(q1), "q3_f0_minutes": float(q3), "iqr_f0_minutes": float(q3 - q1),
        "sd_status": "available" if count >= 2 else "unavailable_fewer_than_two_eligible_channels",
        "cv_status": ("unavailable_fewer_than_two_eligible_channels" if count < 2 else
                      "unavailable_mean_zero" if mean == 0 else "available"),
        "descriptive_sd_ddof": config.DESCRIPTIVE_SD_DDOF,
        "descriptive_quantile_method": config.DESCRIPTIVE_QUANTILE_METHOD,
        "descriptive_scope": "Descriptive variation among recorded channels, not estimates of cycle repeatability; original full observed windows in start_minutes/end_minutes.",
        "comparison_window_decision": "full_observed_windows_only; shared_process_origin_unestablished",
        "rack_level_testing_status": "unsupported",
        "rack_level_testing_decision": config.RACK_TESTING_DECISION,
        "rack_level_testing_interpretation": "Independent cycle replication is unverified; probes and time points are not rack-level replicates. This is not evidence of no difference.",
    }


def analyze_records(records, quality_findings):
    """Return profiles, probe/record summaries and additional calculation findings.

    Input findings gate calculations. A blocked channel has no lethal-rate or
    cumulative result, including at its otherwise valid observations. No partial
    integration is silently substituted for its complete observed window.
    """
    profiles, probes, record_rows, calculation_findings = [], [], [], []
    for record, mapping in config.RECORDS.items():
        frame = records.get(record)
        checks = quality_findings[quality_findings["record"] == record]
        source = {name: checks.iloc[0][name] if len(checks) and name in checks else "unknown"
                  for name in ("source_file", "source_sha256")}
        hours = numeric_view(frame[config.TIME_COLUMN]) if frame is not None else np.array([])
        minutes = hours * config.MINUTES_PER_HOUR
        time_valid = len(hours) >= 2 and np.isfinite(hours).all() and (hours >= 0).all() and (np.diff(hours) > 0).all()
        start = minutes[0] if len(minutes) and np.isfinite(minutes[0]) else np.nan
        end = minutes[-1] if len(minutes) and np.isfinite(minutes[-1]) else np.nan
        duration = end - start if time_valid else np.nan
        record_probes = []
        for channel in config.CHANNEL_IDS:
            scoped = checks[(checks["channel"] == "") | (checks["channel"] == channel)]
            blockers = scoped[scoped["blocks_calculation"] == True]
            issues = list(dict.fromkeys(blockers["issue"]))
            warnings = int((scoped["severity"] == "warning").sum())
            temperatures = numeric_view(frame[channel]) if frame is not None else np.array([])
            rates, cumulative = np.full(len(hours), np.nan), np.full(len(hours), np.nan)
            status = "record_unavailable" if frame is None else "withheld"
            if frame is not None and not issues:
                try:
                    rates, cumulative = calculate_exposure(hours, temperatures)
                except ValueError as exc:
                    issues.append("numeric_calculation_error")
                    item = finding(record, "numeric_calculation_error", str(exc), channel=channel,
                                   blocking=True, decision="withhold_complete_window")
                    item.update(source)
                    calculation_findings.append(item)
                else:
                    status = CALCULATED
            if frame is None and not issues:
                issues.append("record_unavailable")
            limitation = ASSUMPTIONS + (" Withheld: " + "; ".join(issues) + "." if issues else "")
            valid_pairs = np.isfinite(minutes) & np.isfinite(temperatures)
            summary = {
                "record": record, "worksheet": mapping["worksheet"], "channel": channel,
                "recorded": frame is not None, "observation_count": len(hours),
                "valid_temperature_count": int(np.isfinite(temperatures).sum()),
                "first_source_row": int(frame.index[0]) if frame is not None and len(frame) else np.nan,
                "last_source_row": int(frame.index[-1]) if frame is not None and len(frame) else np.nan,
                "start_minutes": start, "end_minutes": end, "observed_duration_minutes": duration,
                "first_valid_temperature_minutes": minutes[valid_pairs][0] if valid_pairs.any() else np.nan,
                "last_valid_temperature_minutes": minutes[valid_pairs][-1] if valid_pairs.any() else np.nan,
                "calculation_status": status, "calculation_limitation": limitation,
                "review_warning_count": warnings,
                "final_f0_minutes": float(cumulative[-1]) if status == CALCULATED else np.nan,
                "is_minimum": False if status == CALCULATED else pd.NA,
                "minimum_label": config.MINIMUM_LABEL, "temperature_units": config.TEMPERATURE_UNITS,
                **source,
            }
            record_probes.append(summary)
            if frame is not None:
                profiles.append(pd.DataFrame({
                    "record": record, "worksheet": mapping["worksheet"], "channel": channel,
                    "source_row": frame.index, "source_cell": [f"{config.CHANNEL_COLUMNS[channel]}{row}" for row in frame.index],
                    "elapsed_hours": frame[config.TIME_COLUMN].to_numpy(), "elapsed_minutes": minutes,
                    "temperature_observed": frame[channel].to_numpy(), "temperature_assumed_c": temperatures,
                    "lethal_rate": rates, "cumulative_f0_minutes": cumulative,
                    "calculation_status": status, "calculation_limitation": limitation,
                    "temperature_units": config.TEMPERATURE_UNITS, **source,
                }))
        calculated = [item for item in record_probes if item["calculation_status"] == CALCULATED]
        minimum = min((item["final_f0_minutes"] for item in calculated), default=np.nan)
        maximum = max((item["final_f0_minutes"] for item in calculated), default=np.nan)
        # Exact equality of unrounded results retains all ties without merging near minima.
        minima = []
        for item in calculated:
            item["is_minimum"] = item["final_f0_minutes"] == minimum
            if item["is_minimum"]:
                minima.append(item["channel"])
        probes.extend(record_probes)
        withheld = [item["channel"] for item in record_probes if item["calculation_status"] != CALCULATED]
        record_status = ("record_unavailable" if frame is None else
                         "no_calculable_channels" if not calculated else
                         "partial_channel_results" if withheld else "calculated_observed_windows")
        record_rows.append({
            "record": record, "worksheet": mapping["worksheet"], "calculation_status": record_status,
            "observation_count": len(hours), "start_minutes": start, "end_minutes": end,
            "observed_duration_minutes": duration, "time_axis_valid": bool(time_valid),
            "expected_channels": len(config.CHANNEL_IDS),
            "recorded_channels": len(config.CHANNEL_IDS) if frame is not None else np.nan,
            "calculable_channels": len(calculated),
            "incalculable_recorded_channels": len(withheld) if frame is not None else np.nan,
            "unavailable_expected_channels": len(config.CHANNEL_IDS) if frame is None else 0,
            "withheld_or_unavailable_channel_ids": ";".join(withheld),
            "minimum_f0_minutes": minimum, "maximum_f0_minutes": maximum,
            "range_f0_minutes": maximum - minimum,
            "minimum_channel_ids": ";".join(minima), "minimum_scope_complete": not withheld,
            "minimum_label": config.MINIMUM_LABEL,
            "temperature_change_flags": int((checks["issue"] == "unusual_temperature_change").sum()),
            "review_warning_count": int((checks["severity"] == "warning").sum()),
            "calculation_limitation": ASSUMPTIONS + (" Minima cover calculable channels only; withheld or unavailable channels are listed." if withheld else " Observed windows only; cycle completeness unknown."),
            "temperature_units": config.TEMPERATURE_UNITS, **source,
        })
        # Append new fields without altering existing full-window results or their order.
        record_rows[-1].update(describe_final_f0(record_probes))
    profile_table = pd.concat(profiles, ignore_index=True) if profiles else pd.DataFrame(columns=PROFILE_COLUMNS)
    probe_table = pd.DataFrame(probes)
    probe_table["is_minimum"] = probe_table["is_minimum"].astype("boolean")
    return (profile_table.reindex(columns=PROFILE_COLUMNS), probe_table, pd.DataFrame(record_rows),
            pd.DataFrame(calculation_findings, columns=FINDING_COLUMNS))
