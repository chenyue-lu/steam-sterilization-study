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

Source attribution, rights ownership and redistribution terms are unresolved. The workbook, local snapshots in `data/`, `outputs/`, and unlisted files under `results/` remain ignored. Exact-path exceptions allow local tracking of the four required generated CSVs and three figures listed below. Local versioning does not grant redistribution rights: none of these source-derived artifacts has been cleared for public release. In particular, `exposure_profiles.csv` reproduces observed temperatures and `quality_findings.csv` includes source observations and metadata. Attribution and applicable reuse terms must be resolved before distributing the repository or these artifacts; this README's descriptive source facts also require review. No public download instructions or confirmed public reproduction rights are available. To reproduce the analysis, obtain authorized access and place the unchanged `DATASET.xlsx` at the repository root. No extra source snapshot is needed for the current loader. If a snapshot becomes necessary, keep its original filename under `data/` and leave it ignored. Publishing originals requires confirmed terms and an explicit file-specific allow rule.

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

`record_summary.csv` distinguishes expected, recorded, calculable, incalculable and unavailable channels. Recorded counts remain unknown when a record cannot load. It reports minimum, maximum and range of unrounded final F₀ across calculable channels, with all tied minimum IDs. A tie means exact equality of unrounded computed values. Probe minimum flags are blank for incalculable channels. If any channel is withheld, `minimum_scope_complete` is false and the available-channel minimum is explicitly limited to calculable results; withheld IDs remain visible. Exposure is calculated separately for each probe without averaging temperatures. The approved supplementary descriptive statistics below summarize the existing final probe values without changing those calculations.

The appended descriptive fields use recorded channels with `calculated_observed_window` status and finite final F₀. `descriptive_included_channels`, `descriptive_excluded_channels` and the corresponding ID lists identify their inventory; existing `start_minutes` and `end_minutes` identify the original observed window. Withheld or nonfinite results are excluded without replacing them with zero. When a record is unavailable, excluded recorded-channel counts remain unknown and expected unavailable channels are accounted for separately. Mean, median, SD, CV, Q1, Q3 and IQR are added to the existing record summary. `sd_status` and `cv_status` explain unavailable results. Testing and window decisions are recorded in the same CSV; no supplementary common-window calculation is generated.

The figures share time and temperature/exposure scales across the two records. Hatching identifies time outside observed coverage; lines stop at their last observation. Temperature gaps are not filled. Channels with withheld F₀ have no cumulative curve and are listed in the panel caption; an invalid time axis prevents drawing a potentially misleading time profile. Captions identify the lowest calculated F₀ among recorded channels and retain the source-review limitations.

## Statistical and mathematical models

The deterministic lethal-rate and cumulative-exposure model is

\[
L(T)=10^{(T-121.1)/10},\qquad F_{0,0}=0,\qquad
F_{0,n}=\sum_{i=1}^{n}\frac{L(T_{i-1})+L(T_i)}{2}(t_i-t_{i-1}),
\]

with assumed °C temperatures and elapsed-minute times defined above. SciPy cumulative trapezoidal integration uses the actual intervals separately for each probe. Cumulative F₀ starts at zero at the first observation, including when that timestamp is nonzero. Final F₀ is the last cumulative value, in minutes. No exposure before or after the observed window is extrapolated. F₀ represents modeled exposure, not measured microbial destruction.

Numerical verification includes constant 121.1 °C exposure (F₀ equals the observed duration in minutes, including a nonzero initial timestamp) and the hand-calculated unequal-interval example: hours `[0, 1/60, 3/60]` and temperatures `[121.1, 111.1, 121.1]` give lethal rates `[1, 0.1, 1]` and cumulative F₀ `[0, 0.55, 1.65]` minutes. Tests also verify nondecrease, endpoint/final agreement, exact tied minima, channel accounting, withholding and numerical failures.

### Comparability and testing decision

Evidence inspected for this decision: both original worksheets and their headers/endpoints; workbook sheet definitions, shared strings and embedded core/application properties; and the existing quality findings, exposure profiles, probe summaries and record summaries. The workbook supplies editing metadata and a company field, but no cycle identifiers, acquisition dates, channel-location map, documented time-origin event or experimental protocol. This decision uses the existing verified exposure outputs.

| Design question | Available evidence and interpretation |
|---|---|
| Experimental unit and replication | There is one supplied record per configuration. Each may represent one cycle, but a complete, independently conducted cycle is not established by the metadata. If each record is one cycle, the available cycle count is one per configuration; independence remains unverified. No independent replication is established. The 28 channels per record and repeated time observations are measurements within a record, not rack-level experimental replicates. |
| Units and channel selection | Hours are explicit in the headers; °C remains unconfirmed. The same 28 IDs appear in both records, but roles, locations, product-interior status and physical correspondence are unknown. Use all calculable recorded channels for transparent within-record description; matching IDs do not justify pairing or establish comparable probe placement. |
| Processing conditions | Recipes, setpoints, pressure, loads/products, initial conditions and other operating details are undocumented. Workbook authorship/editing timestamps do not establish acquisition dates, independence or comparable processing. Geometry cannot be isolated as the cause of differences. |
| Coverage and quality | Existing outputs show 172 observations over 0–85.5 minutes and 157 over 0–78 minutes, with all 28 channels calculable in each. Existing quality findings report no internal missing values or invalid timestamps; 44 temperature-change warnings remain unresolved. Coverage outside each observed window and whole-cycle completeness are unknown. Unequal endpoints limit direct comparison of final F₀ as exposure accumulated over different windows. |
| Shared time origin | Both numeric elapsed axes start at zero, but the source does not identify a common physical event represented by zero. The arithmetic intersection, 0–78 minutes, establishes only overlap of record-relative numbers. Equal durations would not establish equivalent process phases, conditions or channel populations. |

**Window decision:** retain every verified full-observed-window result as the primary comparison. A supplementary common-window analysis is not justified by an established shared process origin and will not proceed. No common-window boundaries or eligible matched-channel set are adopted. The rod-type record has no observations after 78 minutes through the perforated-plate endpoint of 85.5 minutes; its unobserved exposure there cannot be assumed zero or recovered from the other record. Do not truncate or replace primary outputs, extrapolate beyond either record, or bridge missing coverage. Interpret existing differences as descriptions of these records with unequal coverage, not estimates of a rack-geometry effect.

**Testing decision:** no rack-level significance testing will proceed with these inputs. Even under the single-cycle interpretation, one cycle per configuration provides no replicated within-configuration cycle variation. Probe variation and repeated observations cannot supply that missing replication. No p-values, inferential confidence intervals from probe variation, probe/time-point bootstrap or permutation inference, or nonparametric substitute will be reported. No justified pairing or inferential rack-effect estimate with a confidence interval can be specified from the available design. This decision does not depend on the size or direction of the observed differences.

The recorded conclusion is: **rack-level statistical significance cannot be determined from the available experimental design.** This does not constitute evidence of no difference.

**Descriptive extension:** report included/excluded channel counts, arithmetic mean, median, channel SD, CV, Q1, Q3 and IQR of existing final probe F₀, alongside the unchanged primary minima, maxima, ranges and all probe results. No channel subgroup is selected according to its F₀ or warning pattern. SD uses divisor `n - 1` (`ddof=1`); CV (%) is `100 × SD / mean`. SD and CV are unavailable with fewer than two eligible channels; CV is also unavailable when the mean is zero. Valid zero F₀ results remain included. Quartiles use linear interpolation of ordered values (`numpy.quantile(..., method="linear")`); IQR is Q3 minus Q1. With no eligible channels, mean, median and quartiles are unavailable as well. These describe variation among recorded channels, not estimates of cycle repeatability, a standard error, measurement uncertainty or statistical significance. The pipeline appends them to `record_summary.csv` using the same eligible final values reported in `probe_summary.csv`. The verified exposure calculations, original output fields and two profile figures remain unchanged.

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

### Supplementary description of final probe F₀

All exposure statistics are in minutes, while CV is a percentage; values are rounded to six decimals. Each row includes all 28 recorded channels and excludes none, using the original 85.5-minute and 78-minute windows respectively under the unconfirmed °C assumption. The exported ID lists make channel selection explicit. These are descriptive channel counts, not independent experimental sample sizes.

| Record | Included / excluded | Mean | Median | Channel SD (`ddof=1`) | CV (%) | Q1 | Q3 | IQR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Perforated-plate | 28 / 0 | 11.450749 | 11.415513 | 0.275234 | 2.403633 | 11.307273 | 11.491438 | 0.184164 |
| Rod-type rack | 28 / 0 | 11.667369 | 11.653457 | 0.168286 | 1.442361 | 11.511423 | 11.773134 | 0.261711 |

These supplementary statistics do not resolve the comparability limitations or alter the primary full-window results. No rack-level test, inferential confidence interval or common-window analysis is performed.

![Both records' observed channel temperatures, with unequal coverage and unit assumptions shown](results/figures/temperature_profiles.png)

![Both records' cumulative modeled F₀ profiles and minimum recorded channels](results/figures/cumulative_f0.png)

![Individual eligible final probe F₀ values, original channel IDs, recorded minima and descriptive boxes over unequal windows](results/figures/f0_comparison.png)

The comparison figure shows one point per eligible channel, with diamonds for all recorded minima. Boxes show the linearly calculated Q1–Q3 interval and median, with minimum–maximum whiskers. They are descriptive summaries, without standard errors or confidence intervals. Unavailable channels have an explicit label and no point.

The locally tracked [quality findings](results/quality_findings.csv), [exposure profiles](results/exposure_profiles.csv), [probe summary](results/probe_summary.csv) and [record summary](results/record_summary.csv), together with the three figures, preserve detailed results and limitations. Their inclusion in local Git history supports review and does not establish permission to redistribute their potentially restricted source information.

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

The entry point regenerates all four CSVs and three PNGs listed below, and exits nonzero if any calculation-blocking finding remains. It needs no credentials, runtime secrets or random seeds beyond configuration. Matplotlib uses a headless backend and keeps its font cache inside `.venv/matplotlib/`. Without the private workbook, the pipeline writes blocking findings, unavailable-channel summaries and figures identifying missing results, then exits nonzero. Synthetic tests remain runnable; the five source-dependent tests are explicitly skipped if the workbook is unavailable. With the supplied workbook, all 36 tests pass. The source audit covers the original observations, channel accounting, cumulative endpoints and supplementary statistics reconciled against final probe values. Additional tests check independently calculated descriptive expectations, even-inventory linear quartiles, the `n - 1` SD denominator, excluded/missing/unrecorded values, fewer than two eligible channels, zero mean, and comparison points/labels for withheld channels. Increasing the number of time observations is tested to leave the descriptive channel denominator and unsupported rack-level testing decision unchanged.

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
| [steam_study/plots.py](steam_study/plots.py) | Temperature/cumulative-F₀ profiles and a channel-level final-F₀ comparison |
| [tests/test_project.py](tests/test_project.py) | Consolidated synthetic and optional source-dependent tests |
| [results/quality_findings.csv](results/quality_findings.csv) | Generated quality findings and source context |
| [results/exposure_profiles.csv](results/exposure_profiles.csv) | Per-observation temperatures, minutes, lethal rates and cumulative F₀ |
| [results/probe_summary.csv](results/probe_summary.csv) | All channels, observed coverage, calculation status, final F₀ and minimum flags |
| [results/record_summary.csv](results/record_summary.csv) | Primary fields plus descriptive F₀ statistics, included/excluded IDs, availability and testing decisions |
| [results/figures/temperature_profiles.png](results/figures/temperature_profiles.png) | Both records' channel temperature profiles |
| [results/figures/cumulative_f0.png](results/figures/cumulative_f0.png) | Calculable channels' cumulative exposure and minima |
| [results/figures/f0_comparison.png](results/figures/f0_comparison.png) | Eligible final probe F₀ values and descriptive boxes, with original IDs, minima and coverage |

The original workbook and local instruction documents are excluded from Git. The seven generated artifacts above are tracked locally alongside code, tests, pinned dependencies and this README. Their redistribution remains unresolved; no public release or push is authorized by this milestone.

## Assumptions and limitations

Unconfirmed Celsius units remain consequential to any later exposure model. Unknown probe roles prevent assuming product-interior measurements or identifying proven product cold spots. Any later minimum must be described as the lowest calculated F₀ among recorded channels, with omitted/incalculable channels disclosed.

There is one observed record per rack type, with unequal coverage. Channels are not cycle replicates and cannot establish repeatability. Unknown operating conditions prevent attributing differences solely to rack geometry or claiming consistent superiority. Review warnings have unknown causes; their retention is not evidence that they are correct measurements. The source and reuse limitations above constrain independent reproduction and any future public release. These industrial records are not pharmaceutical manufacturing or qualification evidence.
