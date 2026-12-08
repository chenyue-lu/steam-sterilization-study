# Steam sterilization study for validation and quality assurance

## Introduction

`steam_study` compares two supplied temperature records labeled for perforated-plate and rod-type racks. This educational pharmaceutical-methods case study produces traceable quality findings, separate probe-level modeled exposure calculations, summaries, and temperature/cumulative-F₀ figures. It supports descriptive comparison over observed windows; it provides no process-acceptance, sterility, compliance or pharmaceutical qualification conclusions. This README is the technical report and reproduction guide.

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

### Exposure quantities and summaries

Elapsed minutes are elapsed hours multiplied by 60. `exposure_profiles.csv` preserves every loaded observation with its original channel, Excel row/cell, elapsed hours and observed temperature. Numeric temperature and elapsed-minute columns support calculation and plotting; invalid numeric values remain gaps, with their originals retained separately. It records lethal rates and cumulative F₀ for each calculable probe. The pipeline rereads this CSV for the figures, preserving the saved numeric values with Python float conversion.

`probe_summary.csv` accounts for every recorded channel, showing its observation count, record-window endpoints/duration, valid temperature count and first/last valid temperature times. `calculated_observed_window` means the entire observed window was calculated under the stated assumptions. `withheld` means complete-window calculation is blocked: lethal rates, cumulative F₀ and final F₀ are blank, with a reason and no partial-window substitute. Numerical overflow also creates an error in the quality findings; values are never clipped. `record_unavailable` rows account for configured expected channels when a record cannot load, without claiming those channels were observed.

`record_summary.csv` distinguishes expected, recorded, calculable, incalculable and unavailable channels. Recorded counts remain unknown when a record cannot load. It reports minimum, maximum and range of unrounded final F₀ across calculable channels, with all tied minimum IDs. A tie means exact equality of unrounded computed values. Probe minimum flags are blank for incalculable channels. If any channel is withheld, `minimum_scope_complete` is false and the available-channel minimum is explicitly limited to calculable results; withheld IDs remain visible. No channel temperatures or exposures are averaged.

The figures share time and temperature/exposure scales across the two records. Hatching identifies time outside observed coverage; lines stop at their last observation. Temperature gaps are not filled. Channels with withheld F₀ have no cumulative curve and are listed in the panel caption; an invalid time axis prevents drawing a potentially misleading time profile. Captions identify the lowest calculated F₀ among recorded channels and retain the source-review limitations.

## Statistical and mathematical models

The deterministic lethal-rate and cumulative-exposure model is

\[
L(T)=10^{(T-121.1)/10},\qquad F_{0,0}=0,\qquad
F_{0,n}=\sum_{i=1}^{n}\frac{L(T_{i-1})+L(T_i)}{2}(t_i-t_{i-1}),
\]

with assumed °C temperatures and elapsed-minute times defined above. SciPy cumulative trapezoidal integration uses the actual intervals separately for each probe. Cumulative F₀ starts at zero at the first observation, including when that timestamp is nonzero. Final F₀ is the last cumulative value, in minutes. No exposure before or after the observed window is extrapolated. F₀ represents modeled exposure, not measured microbial destruction.

Numerical verification includes constant 121.1 °C exposure (F₀ equals the observed duration in minutes, including a nonzero initial timestamp) and the hand-calculated unequal-interval example: hours `[0, 1/60, 3/60]` and temperatures `[121.1, 111.1, 121.1]` give lethal rates `[1, 0.1, 1]` and cumulative F₀ `[0, 0.55, 1.65]` minutes. Tests also verify nondecrease, endpoint/final agreement, exact tied minima, channel accounting, withholding and numerical failures.

## Configurations

All authoritative settings and record/channel mappings are in [steam_study/config.py](steam_study/config.py).

| Setting | Value and role |
|---|---|
| Temperature units | Assumed °C; unconfirmed |
| Time units | Hours, confirmed by `tiempo (h)` / `Tiempo (h)` |
| Reference temperature / z | 121.1 °C / 10 °C |
| Irregular-interval comparison | Relative tolerance 1e-7; absolute tolerance 1e-10 hours |
| Adjacent-change review screen | Absolute change greater than 40 assumed °C/min |
| Source-supported corrections | None |
| Minimum ties | Exact equality of unrounded final F₀; retain every tied ID |
| Randomness | `MASTER_SEED = 42`; pipeline is deterministic, with no sampling or fitting |

## Results

The input assessment accounts for both records and all 28 recorded channels in each. It finds no missing/nonnumeric/nonfinite table values, duplicate/decreasing/negative timestamps, irregular sampling beyond roundoff, or structural calculation blockers. It identifies 27 adjacent-change warnings in the perforated-plate record and 17 in the rod-type-rack record. Together with two unit-assumption warnings and one chart-reference warning, there are 47 review warnings. No observation was corrected or excluded.

All 56 recorded channels have calculable modeled exposure over their observed windows, conditional on the Celsius assumption and retention of unresolved review warnings. The numerical export contains 9,212 probe-observation rows.

| Record | Observed minutes | Calculable / recorded channels | Lowest calculated F₀ among recorded channels | Minimum F₀ (min) | Maximum F₀ (min) | Range (min) |
|---|---:|---:|---|---:|---:|---:|
| Perforated-plate | 85.5 | 28 / 28 | CH14 | 11.181422 | 12.534165 | 1.352743 |
| Rod-type rack | 78.0 | 28 / 28 | CH19 | 11.361096 | 12.036541 | 0.675445 |

Values in this table are rounded for display; CSVs retain computed precision. These findings describe the supplied observed records. Unequal coverage and unknown operating conditions prevent attributing differences to rack geometry. The screening does not establish that every temperature is a physically valid measurement.

![Both records' observed channel temperatures, with unequal coverage and unit assumptions shown](results/figures/temperature_profiles.png)

![Both records' cumulative modeled F₀ profiles and minimum recorded channels](results/figures/cumulative_f0.png)

The local [quality findings](results/quality_findings.csv), [exposure profiles](results/exposure_profiles.csv), [probe summary](results/probe_summary.csv) and [record summary](results/record_summary.csv) preserve detailed results and limitations. All generated artifacts remain ignored because they include potentially restricted source information; figure links require a local authorized run.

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

The entry point regenerates all four CSVs and both PNGs listed below, and exits nonzero if any calculation-blocking finding remains. It needs no credentials, runtime secrets or random seeds beyond configuration. Matplotlib uses a headless backend and keeps its font cache inside `.venv/matplotlib/`. Without the private workbook, the pipeline writes blocking findings, unavailable-channel summaries and figures identifying missing results, then exits nonzero. Synthetic tests remain runnable; the four source-dependent tests are explicitly skipped if the workbook is unavailable. With the supplied workbook, all 27 tests pass. The source audit compares every loaded value and all 44 serialized change findings with original worksheet cells, checking both endpoints, time values and channel IDs; it also checks exposure/channel accounting and all cumulative endpoints.

## Repository and outputs

| Location | Contents |
|---|---|
| [.gitignore](.gitignore) | One root ignore policy for local instructions, source data, restricted reports, environment, caches and secrets |
| [README.md](README.md) | Technical report, source/access limitations and reproduction guide |
| [requirements.txt](requirements.txt) | Pinned resolved runtime dependencies |
| [run_pipeline.py](run_pipeline.py) | Single entry point for quality findings, calculations, summaries and figures |
| [steam_study/__init__.py](steam_study/__init__.py) | Package initialization |
| [steam_study/config.py](steam_study/config.py) | Paths, original mappings, settings and correction policy |
| [steam_study/data.py](steam_study/data.py) | Read-only input loading, assessment and traceable decisions |
| [steam_study/analysis.py](steam_study/analysis.py) | Separate probe-level lethal rates, integration, withholding and summaries |
| [steam_study/plots.py](steam_study/plots.py) | Temperature and cumulative-F₀ figures from exported numerical profiles |
| [tests/test_project.py](tests/test_project.py) | Consolidated synthetic and optional source-dependent tests |
| [results/quality_findings.csv](results/quality_findings.csv) | Generated local assessment; ignored and not authorized for redistribution |
| [results/exposure_profiles.csv](results/exposure_profiles.csv) | Per-observation temperatures, minutes, lethal rates and cumulative F₀; ignored |
| [results/probe_summary.csv](results/probe_summary.csv) | All channels, observed coverage, calculation status, final F₀ and minimum flags; ignored |
| [results/record_summary.csv](results/record_summary.csv) | Coverage, channel accounting, exposure variation and all minimum IDs; ignored |
| [results/figures/temperature_profiles.png](results/figures/temperature_profiles.png) | Both records' channel temperature profiles; ignored |
| [results/figures/cumulative_f0.png](results/figures/cumulative_f0.png) | Calculable channels' cumulative exposure and minima; ignored |

The original workbook, local instruction documents and source-derived reports are excluded from Git. The code, tests, pinned dependencies and README can be committed locally; source redistribution remains unresolved and no public release is authorized by this milestone.

## Assumptions and limitations

Unconfirmed Celsius units remain consequential to any later exposure model. Unknown probe roles prevent assuming product-interior measurements or identifying proven product cold spots. Any later minimum must be described as the lowest calculated F₀ among recorded channels, with omitted/incalculable channels disclosed.

There is one observed record per rack type, with unequal coverage. Channels are not cycle replicates and cannot establish repeatability. Unknown operating conditions prevent attributing differences solely to rack geometry or claiming consistent superiority. Review warnings have unknown causes; their retention is not evidence that they are correct measurements. The source and reuse limitations above constrain independent reproduction and any future public release. These industrial records are not pharmaceutical manufacturing or qualification evidence.
