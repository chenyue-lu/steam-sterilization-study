# Steam sterilization study for validation and quality assurance

## Introduction

`steam_study` assesses two supplied temperature records labeled for perforated-plate and rod-type racks. This educational pharmaceutical-methods case study currently produces traceable input-quality findings. It supports descriptive comparison over observed windows; it provides no process-acceptance, sterility, compliance or pharmaceutical qualification conclusions. This README is the initial technical report and reproduction guide.

## Data and attribution

The local source is `DATASET.xlsx`, retained at the repository root under its original filename. It is read without saving or editing the workbook. Its SHA-256 is `b0840ac452fce2403ffe7e1af22130bcf39660a93b52c45ed64961299f452028`; a different fingerprint blocks calculation eligibility pending source review.

| Record | Exact worksheet | Populated cells | Observations | Channels | Observed elapsed hours |
|---|---|---|---:|---:|---|
| Perforated-plate | `Perforated plates` | A1:AC173 | 172 | 28 | 0–1.425 |
| Rod-type rack | `Rod Type Racks` | A1:AC158 | 157 | 28 | 0–1.3 |

Row 1 contains headers; observations begin on Excel row 2. Both records have a 30-second interval within floating-point precision. The first sheet's declared A1:AQ174 range includes empty formatting. Each record covers its observed window; neither cycle completeness nor acquisition dates are established.

Both sheets use B:AC for CH01–CH14, CH16–CH17, CH19–CH20, CH22–CH26 and CH28–CH32, in that order. CH15, CH18, CH21 and CH27 are absent for unknown reasons. Identical IDs across records do not establish matching physical locations.

The supplied brief describes industrial canned-food retort records; the workbook does not independently establish that provenance. Creator, modifier, company and file timestamps are embedded file properties, not verified data authorship or experiment dates. The local findings retain those properties. A stored OneDrive path is a provenance breadcrumb, not a source citation or verified access method. Temperature units, channel roles/locations, instruments, calibration, product/load specifications and operating conditions are undocumented. The existing chart contains broken references; its caches are not input data.

Source attribution, rights ownership and redistribution terms are unresolved. The workbook, local snapshots in `data/`, and generated reports in `results/` or `outputs/` remain ignored. There are no public download instructions or confirmed public reproduction rights. To reproduce the source assessment, obtain authorized access and place the unchanged `DATASET.xlsx` at the repository root. No extra source snapshot is needed for the current loader. If a snapshot becomes necessary, keep its original filename under `data/` and leave it ignored. Publishing any originals requires confirmed terms and an explicit file-specific allow rule. This README's descriptive source facts also need review before future publication.

Synthetic tests construct their own temperatures in memory. They are not observations and do not substitute for the private source in the reported assessment.

## Construction

### Input records and traceability

The loader uses `openpyxl` because the actual input is an Excel workbook. It validates the exact worksheet headers and channel order. Trailing empty formatting is outside the populated record; internal empty rows remain observations and are assessed. Original Excel row numbers remain the DataFrame index. Header case is retained in configuration, while the internal time name is `elapsed_hours`.

Numeric views support checks without mutating the original values. Every observation issue records its record, original channel where applicable, source row/cell, reason and decision. Adjacent-change findings also record the previous source cell, both temperatures and both elapsed times. Every CSV row includes the original filename and source fingerprint. Blank channel fields indicate record-wide or time-axis issues. Record-level context rows do not refer to a particular observation.

### Quality checks and decisions

Missing, nonnumeric and nonfinite values are blocking. Invalid time observations, duplicate/decreasing/negative elapsed times, or fewer than two observations block every channel in the record. A temperature defect blocks its channel's complete-window eligibility. An absent worksheet or changed header mapping blocks the affected record. A source-fingerprint change blocks both records. The pipeline returns a nonzero exit code when blockers are present and still writes the findings.

Positive unequal intervals are valid. Intervals differing from the median beyond the configured tolerance are informational findings with decision `retain_actual_intervals`, separate from unresolved review warnings and blocking errors. Later integration must use actual intervals. Adjacent absolute temperature changes greater than 40 assumed °C/min are review warnings. This analyst-selected screen is not a source specification, instrument-error diagnosis or process-acceptance limit. Missing temperatures are never bridged for this screen. No smoothing, sorting, interpolation, calibration adjustment or observation exclusion is applied.

`channel_assessment` entries account for all 56 recorded channels when both schemas load. `eligible_under_assumptions` means only that structural checks passed, conditional on unconfirmed Celsius units and review of warnings. `withhold_complete_window` prevents presenting affected results as complete-window exposure. Raw observations are retained in either case. There are currently no source-supported corrections; nonempty correction settings are rejected until an explicit, tested implementation exists.

## Statistical and mathematical models

Input assessment applies no fitted model. The configured later exposure model is

\[
L(T)=10^{(T-121.1)/10},\qquad F_0=\int L(T(t))\,dt,
\]

with assumed °C temperatures and time in minutes. Later calculations must convert elapsed hours by multiplying by 60 and apply trapezoidal integration separately to each probe's actual intervals over its observed window, with cumulative F₀ starting at zero. No F₀ calculation, integration verification, exposure summary or plot is implemented in this input-assessment stage. F₀ would represent modeled exposure, not measured microbial destruction.

## Configurations

All authoritative settings and record/channel mappings are in [steam_study/config.py](steam_study/config.py).

| Setting | Value and role |
|---|---|
| Temperature units | Assumed °C; unconfirmed |
| Time units | Hours, confirmed by `tiempo (h)` / `Tiempo (h)` |
| Reference temperature / z | 121.1 °C / 10 °C; reserved for later exposure calculations |
| Irregular-interval comparison | Relative tolerance 1e-7; absolute tolerance 1e-10 hours |
| Adjacent-change review screen | Absolute change greater than 40 assumed °C/min |
| Source-supported corrections | None |
| Randomness | `MASTER_SEED = 42`; assessment is deterministic, with no sampling or fitting |

## Results

The input assessment accounts for both records and all 28 recorded channels in each. It finds no missing/nonnumeric/nonfinite table values, duplicate/decreasing/negative timestamps, irregular sampling beyond roundoff, or structural calculation blockers. It identifies 27 adjacent-change warnings in the perforated-plate record and 17 in the rod-type-rack record. Together with two unit-assumption warnings and one chart-reference warning, there are 47 review warnings. No observation was corrected or excluded.

The local [results/quality_findings.csv](results/quality_findings.csv) contains individual findings, record-wide quality-check counts and coverage, source context, and channel decisions. It is ignored because it includes potentially restricted source observations. This screening does not establish that all temperatures are physically valid. There are no F₀ results or exposure rankings at this stage.

## Setup and reproduction

Tested on Windows with Python 3.14.7 and Git 2.55.0.windows.5. The single project environment is `.venv/`. The actual resolved direct dependencies are pandas 3.1.2, NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2 and openpyxl 3.1.5. [requirements.txt](requirements.txt) pins these and all resolved runtime dependencies. `pip check` reports no broken requirements. Tests use standard-library `unittest`; no test-framework dependency is needed.

From the repository root in PowerShell, create `.venv/` if it does not already exist:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
```

Use that environment's Python without relying on activation scripts or the Windows Store `python` alias:

```powershell
$env:PATH = (Join-Path (Get-Location) '.venv/Scripts') + ';' + $env:PATH
python run_pipeline.py
python -m unittest discover -s tests -v
python -m pip check
```

The entry point overwrites only its generated quality report. It needs no credentials, runtime secrets or random seeds beyond configuration. Without the private workbook, it writes blocking findings for both required records and exits nonzero. Synthetic tests remain runnable; the three source-dependent tests are explicitly skipped if the workbook is unavailable. With the supplied workbook, all 17 tests pass. The source audit compares every loaded value and all 44 serialized change findings with original worksheet cells, checking both endpoints, time values and channel IDs. A later calculation stage must add the brief's numerical integration verification before reporting exposure results.

## Repository and outputs

| Location | Contents |
|---|---|
| [.gitignore](.gitignore) | One root ignore policy for local instructions, source data, restricted reports, environment, caches and secrets |
| [README.md](README.md) | Initial technical report, source/access limitations and reproduction guide |
| [requirements.txt](requirements.txt) | Pinned resolved runtime dependencies |
| [run_pipeline.py](run_pipeline.py) | Single assessment entry point |
| [steam_study/__init__.py](steam_study/__init__.py) | Package initialization |
| [steam_study/config.py](steam_study/config.py) | Paths, original mappings, settings and correction policy |
| [steam_study/data.py](steam_study/data.py) | Read-only input loading, assessment and traceable decisions |
| [tests/test_project.py](tests/test_project.py) | Consolidated synthetic and optional source-dependent tests |
| [results/quality_findings.csv](results/quality_findings.csv) | Generated local assessment; ignored and not authorized for redistribution |

The original workbook, local instruction documents and source-derived reports are excluded from Git. The code, tests, pinned dependencies and README can be committed locally; source redistribution remains unresolved and no public release is authorized by this milestone.

## Assumptions and limitations

Unconfirmed Celsius units remain consequential to any later exposure model. Unknown probe roles prevent assuming product-interior measurements or identifying proven product cold spots. Any later minimum must be described as the lowest calculated F₀ among recorded channels, with omitted/incalculable channels disclosed.

There is one observed record per rack type, with unequal coverage. Channels are not cycle replicates and cannot establish repeatability. Unknown operating conditions prevent attributing differences solely to rack geometry or claiming consistent superiority. Review warnings have unknown causes; their retention is not evidence that they are correct measurements. The source and reuse limitations above constrain independent reproduction and any future public release. These industrial records are not pharmaceutical manufacturing or qualification evidence.
