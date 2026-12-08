"""Synthetic input-validation tests plus optional preserved-source checks."""

import csv
import hashlib
from io import StringIO
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter

from steam_study import config
from steam_study.analysis import CALCULATED, analyze_records, calculate_exposure, lethal_rates
from steam_study.data import assess_inputs, assess_record, load_record


def synthetic_frame(times):
    """Constructed temperatures, not source-derived measurements."""
    return pd.DataFrame(
        {config.TIME_COLUMN: times, **{channel: [70.0] * len(times) for channel in config.CHANNEL_IDS}},
        index=pd.Index(range(2, len(times) + 2), name="source_row"), dtype=object,
    )


class InputValidationTests(unittest.TestCase):
    def assess(self, frame):
        return assess_record(frame, "perforated_plate")

    def test_irregular_positive_intervals_are_valid_and_unchanged(self):
        frame = synthetic_frame([0, 1 / 60, 3 / 60])
        original = frame.copy(deep=True)
        findings, summary = self.assess(frame)
        self.assertTrue(any(item["issue"] == "irregular_interval" for item in findings))
        self.assertFalse(any(item["blocks_calculation"] for item in findings))
        self.assertEqual(summary["blocked_channels"], [])
        last_interval = next(item for item in findings if item["issue"] == "irregular_interval" and item["source_row"] == 4)
        self.assertEqual((last_interval["previous_source_cell"], last_interval["source_cell"]), ("A3", "A4"))
        self.assertEqual((last_interval["previous_raw_value"], last_interval["raw_value"]), (1 / 60, 3 / 60))
        self.assertEqual((last_interval["severity"], last_interval["decision"]), ("info", "retain_actual_intervals"))
        pd.testing.assert_frame_equal(frame, original)

    def test_float_roundoff_is_not_irregular_sampling(self):
        findings, _ = self.assess(synthetic_frame(np.arange(12) / 120))
        self.assertFalse(any(item["issue"] == "irregular_interval" for item in findings))

    def test_duplicate_decreasing_and_negative_times_block_every_channel(self):
        examples = (([0, 1 / 60, 1 / 60], "duplicate_timestamp"),
                    ([0, 2 / 60, 1 / 60], "decreasing_timestamp"),
                    ([0, 2 / 60, 0], "duplicate_timestamp"),
                    ([-1 / 60, 0, 1 / 60], "negative_elapsed_time"))
        for times, issue in examples:
            with self.subTest(times=times):
                frame = synthetic_frame(times)
                original = frame.copy(deep=True)
                findings, summary = self.assess(frame)
                self.assertTrue(any(item["issue"] == issue and item["blocks_calculation"] for item in findings))
                self.assertEqual(set(summary["blocked_channels"]), set(config.CHANNEL_IDS))
                pd.testing.assert_frame_equal(frame, original)

    def test_invalid_time_values_block_every_channel(self):
        for value in (None, "not a time", np.inf, True):
            with self.subTest(value=value):
                findings, summary = self.assess(synthetic_frame([0, value, 1]))
                self.assertEqual(set(summary["blocked_channels"]), set(config.CHANNEL_IDS))
                self.assertTrue(any(item["source_cell"] == "A3" and item["blocks_calculation"] for item in findings))

    def test_invalid_probe_values_only_block_the_affected_channel(self):
        for value in (None, "bad", np.inf, True, "=1+1"):
            with self.subTest(value=value):
                frame = synthetic_frame([0, 1 / 120, 2 / 120])
                frame.loc[3, "CH01"] = value
                original = frame.copy(deep=True)
                findings, summary = self.assess(frame)
                self.assertEqual(summary["blocked_channels"], ["CH01"])
                self.assertTrue(any(item["channel"] == "CH01" and item["source_cell"] == "B3"
                                    and item["blocks_calculation"] for item in findings))
                pd.testing.assert_frame_equal(frame, original)

    def test_too_few_observations_are_blocked(self):
        for times in ([], [0]):
            findings, summary = self.assess(synthetic_frame(times))
            self.assertTrue(any(item["issue"] == "insufficient_observations" for item in findings))
            self.assertEqual(len(summary["blocked_channels"]), len(config.CHANNEL_IDS))

    def test_unusual_change_is_traceable_and_not_automatically_removed(self):
        frame = synthetic_frame([0, 1 / 120])
        frame.loc[2, "CH03"] = 30
        frame.loc[3, "CH03"] = 100
        findings, summary = self.assess(frame)
        changes = [item for item in findings if item["issue"] == "unusual_temperature_change"]
        self.assertEqual(len(changes), 1)
        self.assertEqual((changes[0]["channel"], changes[0]["previous_source_cell"], changes[0]["source_cell"]),
                         ("CH03", "D2", "D3"))
        self.assertEqual((changes[0]["previous_raw_value"], changes[0]["raw_value"]), (30, 100))
        self.assertEqual(changes[0]["decision"], "retain_pending_review")
        self.assertEqual(summary["blocked_channels"], [])
        self.assertEqual(frame.loc[3, "CH03"], 100)

    def test_probe_changes_are_not_bridged_across_missing_values(self):
        frame = synthetic_frame([0, 1 / 120, 2 / 120])
        frame["CH01"] = [30, None, 100]
        findings, _ = self.assess(frame)
        self.assertFalse(any(item["issue"] == "unusual_temperature_change" for item in findings))

    def test_unknown_record_and_ambiguous_source_mapping_are_rejected(self):
        frame = synthetic_frame([0, 1])
        with self.assertRaisesRegex(ValueError, "Unknown record"):
            assess_record(frame, "unknown")
        with self.assertRaisesRegex(ValueError, "mapping"):
            self.assess(frame.rename(columns={"CH01": "probe_1"}))
        frame.index = [2, 2]
        with self.assertRaisesRegex(ValueError, "unique Excel row"):
            self.assess(frame)

    def test_missing_workbook_accounts_for_both_records(self):
        records, findings, summaries = assess_inputs(config.PROJECT_ROOT / "not_supplied.xlsx")
        self.assertEqual(records, {})
        self.assertEqual(summaries, [])
        self.assertEqual(set(findings["record"]), set(config.RECORDS))
        self.assertTrue(findings["blocks_calculation"].all())

    def test_unsupported_corrections_cannot_be_silently_ignored(self):
        with patch.object(config, "SOURCE_SUPPORTED_CORRECTIONS", ({"unimplemented": True},)):
            with self.assertRaisesRegex(ValueError, "explicit, tested implementation"):
                assess_inputs()


class WorkbookLoadingTests(unittest.TestCase):
    def setUp(self):
        self.book = Workbook()
        self.sheet = self.book.active
        self.sheet.title = "Perforated plates"
        self.sheet.append(["tiempo (h)", *config.CHANNEL_IDS])
        self.sheet.append([0, *([70] * 28)])
        self.sheet.append([1 / 120, *([71] * 28)])

    def tearDown(self):
        self.book.close()

    def test_original_ids_rows_and_values_survive_trailing_formatting(self):
        self.sheet.cell(174, 43).number_format = "0.00"
        frame = load_record(self.book, "perforated_plate")
        self.assertEqual(list(frame.columns[1:]), list(config.CHANNEL_IDS))
        self.assertEqual(list(frame.index), [2, 3])
        self.assertEqual(frame.loc[3, "CH32"], 71)
        self.assertEqual(frame.attrs["declared_dimension"], "A1:AQ174")
        self.assertEqual(frame.attrs["populated_dimension"], "A1:AC3")
        self.assertNotIn("CH15", frame.columns)

    def test_internal_blank_observation_is_retained_and_flagged(self):
        for cell in self.sheet[3]:
            cell.value = None
        self.sheet.append([2 / 120, *([72] * 28)])
        frame = load_record(self.book, "perforated_plate")
        findings, _ = assess_record(frame, "perforated_plate")
        self.assertEqual(list(frame.index), [2, 3, 4])
        self.assertTrue(any(item["issue"] == "missing_value" and item["source_cell"] == "A3" for item in findings))

    def test_missing_sheet_and_changed_headers_fail_clearly(self):
        with self.assertRaisesRegex(ValueError, "worksheet is missing"):
            load_record(self.book, "rod_type_rack")
        self.sheet["B1"] = "CH99"
        with self.assertRaisesRegex(ValueError, "original mapping"):
            load_record(self.book, "perforated_plate")


@unittest.skipUnless(config.SOURCE_WORKBOOK.is_file(), "Private workbook is not supplied; synthetic tests remain available.")
class PreservedSourceTests(unittest.TestCase):
    def test_serialized_findings_and_all_loaded_values_match_original_cells(self):
        records, findings, _ = assess_inputs()
        report = list(csv.DictReader(StringIO(findings.to_csv(index=False))))
        original = load_workbook(config.SOURCE_WORKBOOK, read_only=True, data_only=False)
        source_cells, expected_changes = {}, set()
        try:
            for record, frame in records.items():
                sheet = original[config.RECORDS[record]["worksheet"]]
                cells = {cell.coordinate: cell.value for row in sheet.iter_rows()
                         for cell in row if cell.value is not None}
                source_cells[record] = cells
                self.assertEqual(len(cells), (len(frame) + 1) * 29)
                for column_number, name in enumerate(frame.columns, start=1):
                    column = get_column_letter(column_number)
                    if column_number > 1:
                        self.assertEqual(cells[f"{column}1"], name)
                        self.assertEqual(config.CHANNEL_COLUMNS[name], column)
                    for row in frame.index:
                        self.assertEqual(frame.loc[row, name], cells[f"{column}{row}"])
                        if column_number > 1 and row > 2:
                            elapsed_minutes = (cells[f"A{row}"] - cells[f"A{row - 1}"]) * 60
                            change = abs(cells[f"{column}{row}"] - cells[f"{column}{row - 1}"])
                            if change > config.UNUSUAL_CHANGE_C_PER_MINUTE * elapsed_minutes:
                                expected_changes.add((record, name, int(row)))
        finally:
            original.close()
        reported_changes = set()
        for item in report:
            self.assertEqual(item["source_sha256"], config.SOURCE_SHA256)
            self.assertEqual(item["source_file"], "DATASET.xlsx")
            self.assertTrue(item["reason"])
            self.assertTrue(item["decision"])
            if item["issue"] != "unusual_temperature_change":
                continue
            cells = source_cells[item["record"]]
            row, previous = int(item["source_row"]), int(item["previous_source_row"])
            self.assertEqual(previous, row - 1)
            self.assertEqual(float(item["raw_value"]), cells[item["source_cell"]])
            self.assertEqual(float(item["previous_raw_value"]), cells[item["previous_source_cell"]])
            self.assertEqual(float(item["elapsed_hours"]), cells[f"A{row}"])
            self.assertEqual(float(item["previous_elapsed_hours"]), cells[f"A{previous}"])
            self.assertEqual(cells[item["source_cell"].rstrip("0123456789") + "1"], item["channel"])
            self.assertEqual(item["worksheet"], config.RECORDS[item["record"]]["worksheet"])
            self.assertEqual(item["decision"], "retain_pending_review")
            self.assertEqual(item["blocks_calculation"], "False")
            reported_changes.add((item["record"], item["channel"], row))
        self.assertEqual(reported_changes, expected_changes)
        self.assertEqual(len(reported_changes), 44)

    def test_both_records_original_ids_and_source_fingerprint(self):
        before = hashlib.sha256(config.SOURCE_WORKBOOK.read_bytes()).hexdigest()
        records, findings, summaries = assess_inputs()
        after = hashlib.sha256(config.SOURCE_WORKBOOK.read_bytes()).hexdigest()
        self.assertEqual(before, after)
        self.assertEqual(before, config.SOURCE_SHA256)
        self.assertEqual(set(records), set(config.RECORDS))
        self.assertEqual([item["observations"] for item in summaries], [172, 157])
        for frame in records.values():
            self.assertEqual(list(frame.columns[1:]), list(config.CHANNEL_IDS))
        self.assertFalse(findings["blocks_calculation"].any())
        self.assertEqual(len(findings[findings["issue"] == "channel_assessment"]), 56)
        changes = findings[findings["issue"] == "unusual_temperature_change"]
        self.assertGreater(len(changes), 0)
        for item in changes.to_dict("records"):
            self.assertEqual(records[item["record"]].loc[item["source_row"], item["channel"]], item["raw_value"])
            self.assertTrue(item["source_cell"])

    def test_changed_fingerprint_withholds_all_channel_results(self):
        with patch.object(config, "SOURCE_SHA256", "0" * 64):
            _, findings, summaries = assess_inputs()
        self.assertEqual(set(findings.loc[findings["issue"] == "source_fingerprint_changed", "record"]), set(config.RECORDS))
        self.assertTrue(findings.loc[findings["issue"] == "channel_assessment", "blocks_calculation"].all())
        self.assertTrue(all(len(summary["blocked_channels"]) == 28 for summary in summaries))
        records, _, _ = assess_inputs()
        profiles, probes, record_summaries, _ = analyze_records(records, findings)
        self.assertTrue(profiles["cumulative_f0_minutes"].isna().all())
        self.assertTrue(probes["final_f0_minutes"].isna().all())
        self.assertTrue(record_summaries["minimum_f0_minutes"].isna().all())

    def test_source_exposure_profiles_cover_all_channels_and_endpoints(self):
        records, findings, _ = assess_inputs()
        profiles, probes, summaries, errors = analyze_records(records, findings)
        self.assertEqual(len(profiles), 9212)
        self.assertEqual(len(probes), 56)
        self.assertEqual(len(summaries), 2)
        self.assertTrue(errors.empty)
        self.assertFalse(profiles.duplicated(["record", "channel", "source_row"]).any())
        indexed_probes = probes.set_index(["record", "channel"])
        for (record, channel), series in profiles.groupby(["record", "channel"], sort=False):
            frame = records[record]
            self.assertEqual(series["source_row"].tolist(), frame.index.tolist())
            np.testing.assert_array_equal(series["temperature_observed"], frame[channel])
            np.testing.assert_array_equal(series["elapsed_minutes"], frame[config.TIME_COLUMN].to_numpy(dtype=float) * 60)
            cumulative = series["cumulative_f0_minutes"].to_numpy()
            self.assertEqual(cumulative[0], 0)
            self.assertTrue(np.isfinite(cumulative).all())
            self.assertTrue((np.diff(cumulative) >= 0).all())
            self.assertEqual(cumulative[-1], indexed_probes.loc[(record, channel), "final_f0_minutes"])
        for item in summaries.to_dict("records"):
            actual = probes[probes["record"] == item["record"]]
            self.assertEqual(item["minimum_f0_minutes"], actual["final_f0_minutes"].min())
            self.assertEqual(item["maximum_f0_minutes"], actual["final_f0_minutes"].max())
            self.assertEqual(set(item["minimum_channel_ids"].split(";")), set(actual.loc[actual["is_minimum"], "channel"]))
            self.assertTrue(item["minimum_scope_complete"])


class ExposureCalculationTests(unittest.TestCase):
    def test_constant_reference_temperature_with_nonzero_start(self):
        for hours in ([0, 1 / 60, 3 / 60], [5, 5 + 1 / 60, 5 + 3 / 60]):
            with self.subTest(hours=hours):
                rates, cumulative = calculate_exposure(hours, [121.1, 121.1, 121.1])
                np.testing.assert_allclose(rates, [1, 1, 1], rtol=0, atol=1e-12)
                np.testing.assert_allclose(cumulative, [0, 1, 3], rtol=0, atol=1e-12)

    def test_hand_calculated_unequal_interval_example(self):
        rates, cumulative = calculate_exposure([0, 1 / 60, 3 / 60], [121.1, 111.1, 121.1])
        np.testing.assert_allclose(rates, [1, 0.1, 1], rtol=0, atol=1e-12)
        # Hand trapezoids: 1*(1+0.1)/2=0.55; 2*(0.1+1)/2=1.10.
        np.testing.assert_allclose(cumulative, [0, 0.55, 1.65], rtol=0, atol=1e-12)
        self.assertTrue((np.diff(cumulative) >= 0).all())

    def test_invalid_series_and_numerical_overflow_are_rejected(self):
        for hours, temperatures in (([0, 0], [121.1, 121.1]), ([1, 0], [121.1, 121.1]),
                                    ([0, np.nan], [121.1, 121.1]), ([0], [121.1]),
                                    ([0, 1], [121.1]), ([0, 1], [121.1, None]),
                                    ([0, 1], [121.1, np.inf]), ([-1, 0], [121.1, 121.1])):
            with self.subTest(hours=hours, temperatures=temperatures):
                with self.assertRaises(ValueError):
                    calculate_exposure(hours, temperatures)
        with self.assertRaisesRegex(ValueError, "numeric range"):
            lethal_rates([10000])


class ExposureSummaryTests(unittest.TestCase):
    def analyze(self, frame):
        findings, _ = assess_record(frame, "perforated_plate")
        return analyze_records({"perforated_plate": frame}, pd.DataFrame(findings))

    def test_all_tied_minima_and_unrounded_record_summary(self):
        frame = synthetic_frame([0, 1 / 60, 3 / 60])
        for channel in config.CHANNEL_IDS:
            frame[channel] = [121.1] * 3
        frame["CH01"] = [111.1] * 3
        frame["CH02"] = [111.1] * 3
        original = frame.copy(deep=True)
        profiles, probes, records, errors = self.analyze(frame)
        actual = probes[probes["record"] == "perforated_plate"]
        summary = records[records["record"] == "perforated_plate"].iloc[0]
        self.assertEqual(actual.loc[actual["is_minimum"], "channel"].tolist(), ["CH01", "CH02"])
        self.assertEqual(summary["minimum_channel_ids"], "CH01;CH02")
        self.assertAlmostEqual(summary["minimum_f0_minutes"], 0.3)
        self.assertAlmostEqual(summary["maximum_f0_minutes"], 3.0)
        self.assertAlmostEqual(summary["range_f0_minutes"], 2.7)
        self.assertEqual((summary["recorded_channels"], summary["calculable_channels"], summary["incalculable_recorded_channels"]), (28, 28, 0))
        self.assertTrue(summary["minimum_scope_complete"])
        self.assertTrue(errors.empty)
        self.assertEqual(set(profiles["channel"]), set(config.CHANNEL_IDS))
        for item in actual.to_dict("records"):
            series = profiles[profiles["channel"] == item["channel"]]
            self.assertEqual(series["cumulative_f0_minutes"].iloc[0], 0)
            self.assertTrue((np.diff(series["cumulative_f0_minutes"]) >= 0).all())
            self.assertEqual(series["cumulative_f0_minutes"].iloc[-1], item["final_f0_minutes"])
        pd.testing.assert_frame_equal(frame, original)

    def test_incalculable_channel_retains_observations_and_has_no_partial_f0(self):
        frame = synthetic_frame([0, 1 / 60, 3 / 60])
        frame.loc[3, "CH01"] = None
        profiles, probes, records, errors = self.analyze(frame)
        actual = probes[probes["record"] == "perforated_plate"]
        blocked = actual[actual["channel"] == "CH01"].iloc[0]
        self.assertEqual(blocked["calculation_status"], "withheld")
        self.assertTrue(pd.isna(blocked["final_f0_minutes"]))
        self.assertTrue(pd.isna(blocked["is_minimum"]))
        self.assertEqual(blocked["valid_temperature_count"], 2)
        affected = profiles[profiles["channel"] == "CH01"]
        self.assertEqual(affected["source_row"].tolist(), [2, 3, 4])
        self.assertEqual(affected["source_cell"].tolist(), ["B2", "B3", "B4"])
        self.assertTrue(affected["cumulative_f0_minutes"].isna().all())
        self.assertTrue(affected["lethal_rate"].isna().all())
        self.assertEqual(affected["temperature_observed"].tolist(), [70.0, None, 70.0])
        summary = records[records["record"] == "perforated_plate"].iloc[0]
        self.assertEqual((summary["recorded_channels"], summary["calculable_channels"], summary["incalculable_recorded_channels"]), (28, 27, 1))
        self.assertFalse(summary["minimum_scope_complete"])
        self.assertEqual(summary["withheld_or_unavailable_channel_ids"], "CH01")
        self.assertEqual(set(summary["minimum_channel_ids"].split(";")), set(config.CHANNEL_IDS) - {"CH01"})
        self.assertTrue(errors.empty)

    def test_invalid_time_axis_withholds_every_channel_and_minimum(self):
        profiles, probes, records, _ = self.analyze(synthetic_frame([0, 1, 1]))
        actual = probes[probes["record"] == "perforated_plate"]
        self.assertTrue(actual["final_f0_minutes"].isna().all())
        self.assertTrue(actual["is_minimum"].isna().all())
        self.assertTrue(profiles["cumulative_f0_minutes"].isna().all())
        summary = records[records["record"] == "perforated_plate"].iloc[0]
        self.assertEqual(summary["calculable_channels"], 0)
        self.assertEqual(summary["minimum_channel_ids"], "")
        self.assertTrue(pd.isna(summary["minimum_f0_minutes"]))
        self.assertFalse(summary["time_axis_valid"])

    def test_numerical_failure_is_explicit_and_does_not_drop_the_channel(self):
        frame = synthetic_frame([0, 1])
        frame["CH01"] = [10000, 10000]
        profiles, probes, records, errors = self.analyze(frame)
        self.assertEqual(errors["channel"].tolist(), ["CH01"])
        self.assertTrue(errors["blocks_calculation"].all())
        self.assertTrue(profiles.loc[profiles["channel"] == "CH01", "cumulative_f0_minutes"].isna().all())
        self.assertEqual(len(probes[probes["record"] == "perforated_plate"]), 28)
        self.assertEqual(records.iloc[0]["calculable_channels"], 27)

    def test_unavailable_record_is_accounted_for_without_inventing_observations(self):
        _, probes, records, _ = self.analyze(synthetic_frame([0, 1]))
        missing = records[records["record"] == "rod_type_rack"].iloc[0]
        self.assertEqual(missing["calculation_status"], "record_unavailable")
        self.assertTrue(pd.isna(missing["recorded_channels"]))
        self.assertEqual(missing["unavailable_expected_channels"], 28)
        self.assertEqual(missing["minimum_channel_ids"], "")
        missing_probes = probes[probes["record"] == "rod_type_rack"]
        self.assertFalse(missing_probes["recorded"].any())
        self.assertTrue(missing_probes["final_f0_minutes"].isna().all())

    def test_figures_omit_withheld_f0_and_preserve_actual_plot_values(self):
        from steam_study.plots import create_figures, plt
        frame = synthetic_frame([0, 1 / 60, 3 / 60])
        frame.loc[3, "CH01"] = None
        profiles, probes, records, _ = self.analyze(frame)
        figures = create_figures(profiles, probes, records)
        try:
            temp_lines = figures["temperature"].axes[0].get_lines()
            f0_lines = figures["cumulative"].axes[0].get_lines()
            self.assertEqual({line.get_label() for line in temp_lines}, set(config.CHANNEL_IDS))
            self.assertEqual({line.get_label() for line in f0_lines}, set(config.CHANNEL_IDS) - {"CH01"})
            for line in f0_lines:
                exported = profiles[profiles["channel"] == line.get_label()]
                np.testing.assert_array_equal(line.get_xdata(), exported["elapsed_minutes"])
                np.testing.assert_array_equal(line.get_ydata(), exported["cumulative_f0_minutes"])
            self.assertEqual(figures["cumulative"].axes[1].get_lines(), [])
            self.assertEqual(figures["cumulative"].axes[0].get_xlim(), figures["cumulative"].axes[1].get_xlim())
            for figure in figures.values():
                figure.canvas.draw()
        finally:
            for figure in figures.values():
                plt.close(figure)


if __name__ == "__main__":
    unittest.main()
