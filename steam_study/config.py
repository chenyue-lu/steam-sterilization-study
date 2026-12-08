"""Authoritative source mappings, assumptions and deterministic settings."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_WORKBOOK = PROJECT_ROOT / "DATASET.xlsx"
PRIVATE_DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"
QUALITY_FINDINGS_PATH = RESULTS_DIR / "quality_findings.csv"
EXPOSURE_PROFILES_PATH = RESULTS_DIR / "exposure_profiles.csv"
PROBE_SUMMARY_PATH = RESULTS_DIR / "probe_summary.csv"
RECORD_SUMMARY_PATH = RESULTS_DIR / "record_summary.csv"
FIGURES_DIR = RESULTS_DIR / "figures"
TEMPERATURE_FIGURE_PATH = FIGURES_DIR / "temperature_profiles.png"
CUMULATIVE_FIGURE_PATH = FIGURES_DIR / "cumulative_f0.png"
F0_COMPARISON_FIGURE_PATH = FIGURES_DIR / "f0_comparison.png"
MATPLOTLIB_CACHE_DIR = PROJECT_ROOT / ".venv" / "matplotlib"
SOURCE_SHA256 = "b0840ac452fce2403ffe7e1af22130bcf39660a93b52c45ed64961299f452028"

RECORDS = {
    "perforated_plate": {"worksheet": "Perforated plates", "time_header": "tiempo (h)"},
    "rod_type_rack": {"worksheet": "Rod Type Racks", "time_header": "Tiempo (h)"},
}
CHANNEL_IDS = tuple(f"CH{i:02d}" for i in range(1, 33) if i not in (15, 18, 21, 27))
# B:AC, in this order. These are recorded IDs, not known physical probe roles.
CHANNEL_COLUMNS = dict(zip(CHANNEL_IDS, (
    "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O",
    "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z", "AA", "AB", "AC",
)))
TIME_COLUMN = "elapsed_hours"  # Internal name; original headers stay in RECORDS.
TIME_UNITS = "hours"  # Explicit worksheet headers.
MINUTES_PER_HOUR = 60.0
TEMPERATURE_UNITS = "assumed degrees Celsius; unconfirmed"
REFERENCE_TEMPERATURE_C = 121.1
Z_C = 10.0
MASTER_SEED = 42
MINIMUM_LABEL = "lowest calculated F₀ among recorded channels"
DESCRIPTIVE_SD_DDOF = 1
DESCRIPTIVE_QUANTILE_METHOD = "linear"
RACK_TESTING_DECISION = "rack-level statistical significance cannot be determined from the available experimental design."

# Screening choices, not source specifications or process-acceptance thresholds.
TIME_INTERVAL_RTOL = 1e-7
TIME_INTERVAL_ATOL_HOURS = 1e-10
UNUSUAL_CHANGE_C_PER_MINUTE = 40.0

# No correction or observation exclusion is supported by the supplied evidence.
# Do not populate this without implementing and testing a source-cited correction.
SOURCE_SUPPORTED_CORRECTIONS = ()
