# Steam sterilization study for validation and quality assurance

## Introduction

`steam_study` compares supplied perforated-plate and rod-type-rack temperature records through probe-level modeled exposure, channel variation and the lowest calculated F₀ among recorded channels. This educational pharmaceutical-methods case study produces traceable quality findings, numerical profiles, summaries and three figures. This README serves as both the public project explanation and short technical report; findings describe the observed records and provide no process-acceptance, sterility, compliance or pharmaceutical qualification conclusions.

## Data and attribution

**Dataset citation:** Palacios-Bravo, Holger Eugenio; Beltrón-Vinces, Carolina; Baquerizo-Crespo, Ricardo José (2026). *Enhancing Thermal Performance in Batch Retorts: Impact of Rack Geometry on Heat Transfer and Energy Efficiency.* Mendeley Data, version 1, published 5 May 2026. DOI: [10.17632/drrk66bhk9.1](https://doi.org/10.17632/drrk66bhk9.1). The [public dataset record](https://data.mendeley.com/datasets/drrk66bhk9/1) and [DataCite DOI metadata](https://api.datacite.org/dois/10.17632/drrk66bhk9.1), checked on 8 December 2026, agree on the contributor order and [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/). The record lists Universidad Técnica de Manabí as the institution.

The local source is `DATASET.xlsx`, retained at the repository root under its original filename and read without saving or editing it. The publisher's [version-1 file listing](https://data.mendeley.com/public-api/datasets/drrk66bhk9/files?folder_id=root&version=1&%24start=0&%24limit=1000) identifies that filename, file ID `9598174f-bb33-4991-9dcf-392eb3688a20`, size 100,860 bytes and SHA-256 `b0840ac452fce2403ffe7e1af22130bcf39660a93b52c45ed64961299f452028`. The local file matches both the published size and SHA-256, establishing correspondence with this public version. Direct binary download returned HTTP 403 in the verification environment; correspondence was verified against the publisher's checksum, not by claiming a second downloaded copy was compared. A different local fingerprint blocks calculation eligibility pending source review.

### Source access and reuse

Open the version-1 dataset record above and download `DATASET.xlsx` from Files (or extract that file from Download All). Place it unchanged at the repository root, keeping its original filename. In PowerShell, `Get-FileHash -LiteralPath DATASET.xlsx -Algorithm SHA256` should produce the fingerprint above. If automated downloads are denied, use the dataset's browser download controls; the DOI identifies the source independently of a transient download URL. No credentials or private source request are specified by the public record. Full reproduction requires obtaining this file; it is deliberately not bundled in Git.

CC BY 4.0 permits copying, redistribution and adaptation, including commercial use, subject to its conditions. Retain the contributor credit, source link, license notice/link and supplied copyright or warranty notices; identify changes and retain notices of prior changes. Do not imply contributor endorsement or impose legal or technical restrictions on the licensed material that conflict with the license. The material is supplied without warranties; see the [license legal code](https://creativecommons.org/licenses/by/4.0/legalcode.en). The dataset license covers the source material used here; it does not automatically license this project's independently written software.

**Changes relative to the source:** the workbook and its observations remain unchanged. This project selects its two worksheets, exports observations with original channel IDs and cell references, converts hours to minutes, adds quality findings, and constructs lethal rates, trapezoidal cumulative/final F₀, descriptive summaries and figures as defined below. No observation is corrected, smoothed, interpolated or excluded. Synthetic tests construct separate examples, not additional source observations. This attribution and change notice accompanies all four generated CSVs, all three figures and the source-derived findings in this README, including versions retained in the repository's Git history. Retain this notice with redistributed artifacts; standalone historical exports/checkouts also need the attribution and license information.

| Record | Exact worksheet | Populated cells | Observations | Channels | Observed elapsed hours |
|---|---|---|---:|---:|---|
| Perforated-plate | `Perforated plates` | A1:AC173 | 172 | 28 | 0–1.425 |
| Rod-type rack | `Rod Type Racks` | A1:AC158 | 157 | 28 | 0–1.3 |

Row 1 contains headers; observations begin on Excel row 2. Both records have a 30-second interval within floating-point precision. The first sheet's declared A1:AQ174 range includes empty formatting. Each record covers its observed window; neither cycle completeness nor acquisition dates are established.

Both sheets use B:AC for CH01–CH14, CH16–CH17, CH19–CH20, CH22–CH26 and CH28–CH32, in that order. CH15, CH18, CH21 and CH27 are absent for unknown reasons. Identical IDs across records do not establish matching physical locations.

The public description supports industrial canned-food autoclave processing and a multichannel logger, with sensors across loading carts and the free-steam region. It does not map individual channel IDs to those roles or establish matching positions across configurations. Temperature units remain unconfirmed; instruments, calibration, acquisition dates, product/load specifications and comparable operating conditions remain undocumented. File creator/modifier/company properties are not the dataset contributor citation or experiment dates. The existing chart contains broken references; its caches are not input data.

The workbook, any snapshots in `data/`, `outputs/`, and unlisted files under `results/` remain ignored as a repository policy, rather than evidence of a restrictive source license. Only the four required CSVs and three figures are allowlisted. No extra source snapshot is needed. Original-file redistribution is permitted by CC BY 4.0 subject to its terms, but would require a separate repository inclusion decision and review of embedded metadata.

## Construction

### Input records and traceability

The loader uses `openpyxl` because the actual input is an Excel workbook. It validates the exact worksheet headers and channel order. Trailing empty formatting is outside the populated record; internal empty rows remain observations and are assessed. Original Excel row numbers remain the DataFrame index. Header case is retained in configuration, while the internal time name is `elapsed_hours`.

Numeric views support checks without mutating the original values. Every observation issue records its record, original channel where applicable, source row/cell, reason and decision. Adjacent-change findings also record the previous source cell, both temperatures and both elapsed times. Every CSV row includes the original filename and source fingerprint. Blank channel fields indicate record-wide or time-axis issues. Record-level context rows do not refer to a particular observation.

### Quality checks and decisions

Missing, nonnumeric and nonfinite values are blocking. Invalid time observations, duplicate/decreasing/negative elapsed times, or fewer than two observations block every channel in the record. A temperature defect blocks its channel's complete-window eligibility. An absent worksheet or changed header mapping blocks the affected record. A source-fingerprint change blocks both records. The pipeline returns a nonzero exit code when blockers are present and still writes the findings.

Positive unequal intervals are valid. Intervals differing from the median beyond the configured tolerance are informational findings with decision `retain_actual_intervals`, separate from unresolved review warnings and blocking errors. Integration uses actual intervals. Adjacent absolute temperature changes exceeding the configured screen are review warnings, not instrument-error diagnoses or acceptance decisions. Missing temperatures are never bridged for this screen. No smoothing, sorting, interpolation, calibration adjustment or observation exclusion is applied.

`channel_assessment` entries account for all 56 recorded channels when both schemas load. `eligible_under_assumptions` means only that structural checks passed, conditional on unconfirmed Celsius units and review of warnings. `withhold_complete_window` prevents presenting affected results as complete-window exposure. Raw observations are retained in either case. There are currently no source-supported corrections; nonempty correction settings are rejected until an explicit, tested implementation exists.

### Exposure quantities and summaries

For observation index $i$, elapsed hours $h_i$ become elapsed minutes $t_i=60h_i$. `exposure_profiles.csv` preserves every loaded observation with its original channel, Excel row/cell, elapsed hours and `temperature_observed`. Its numeric view, `temperature_assumed_c`, supports calculation and plotting, with invalid values represented as gaps and originals retained separately. Lethal rates and cumulative F₀ are modeled quantities defined below, separate from the observed temperatures. The two profile figures reread this CSV with Python float conversion; the final-F₀ comparison uses the eligible probe-summary quantities.

`probe_summary.csv` accounts for every recorded channel, showing its observation count, record-window endpoints/duration, valid temperature count and first/last valid temperature times. `calculated_observed_window` means the entire observed window was calculated under the stated assumptions. `withheld` means complete-window calculation is blocked: lethal rates, cumulative F₀ and final F₀ are blank, with a reason and no partial-window substitute. Numerical overflow also creates an error in the quality findings; values are never clipped. `record_unavailable` rows account for configured expected channels when a record cannot load, without claiming those channels were observed.

`record_summary.csv` distinguishes expected, recorded, calculable, incalculable and unavailable channels. Recorded counts remain unknown when a record cannot load. It reports extrema, all minimum IDs and the descriptive statistics defined below. Probe minimum flags are blank for incalculable channels. If any channel is withheld, `minimum_scope_complete` is false and the minimum describes only calculable recorded channels; withheld IDs remain visible. Exposure is calculated separately for each probe without averaging temperatures. Descriptive summaries operate on those final probe values without changing their calculations.

The appended descriptive fields use recorded channels with `calculated_observed_window` status and finite final F₀. `descriptive_included_channels`, `descriptive_excluded_channels` and the corresponding ID lists identify their inventory; existing `start_minutes` and `end_minutes` identify the original observed window. Withheld or nonfinite results are excluded without replacing them with zero. When a record is unavailable, excluded recorded-channel counts remain unknown and expected unavailable channels are accounted for separately. Mean, median, SD, CV, Q1, Q3 and IQR are added to the existing record summary. `sd_status` and `cv_status` explain unavailable results. Testing and window decisions are recorded in the same CSV; no supplementary common-window calculation is generated.

The profile figures share time and temperature/exposure scales across the two records. Hatching identifies time outside observed coverage; lines stop at their last observation. Temperature gaps are not filled. Channels with withheld F₀ have no cumulative curve and are listed in the panel caption; an invalid time axis prevents drawing a potentially misleading time profile. Captions identify the lowest calculated F₀ among recorded channels and retain the source-review limitations.

## Statistical and mathematical models

### Modeled thermal exposure

For assumed Celsius temperature $T_i$, reference temperature $T_{\mathrm{ref}}$ and sensitivity $z$, the dimensionless lethal rate and cumulative exposure are

$$
L_i=10^{(T_i-T_{\mathrm{ref}})/z},\qquad F_{0,0}=0,\qquad
F_{0,n}=\sum_{i=1}^{n}\frac{L_{i-1}+L_i}{2}(t_i-t_{i-1}).
$$

SciPy cumulative trapezoidal integration uses each probe's actual minute intervals. Cumulative F₀ starts at zero at the first observation, including when that timestamp is nonzero. Final F₀ is the last cumulative value, in minutes; no exposure before or after the observed window is extrapolated. Reference and sensitivity settings appear under Configurations. F₀ represents modeled thermal exposure, not measured microbial destruction.

### Descriptive channel statistics

For the $n$ eligible final probe values $f_j$, report count, arithmetic mean $\bar f$, median, minimum, maximum, range and

$$
s=\sqrt{\frac{\sum_{j=1}^{n}(f_j-\bar f)^2}{n-1}},\qquad
\mathrm{CV}(\%)=100\frac{s}{\bar f}.
$$

Q1 and Q3 use `numpy.quantile(..., method="linear")`: interpolate between adjacent ordered values at zero-based rank $(n-1)p$, for $p=0.25$ and $0.75$. IQR is Q3 minus Q1. SD and CV are unavailable with fewer than two eligible channels; CV is also unavailable when the mean is zero. With no eligible values, the remaining descriptive statistics are unavailable. Valid zero F₀ results remain included; missing values are never converted to zero.

These quantities describe variation among recorded channels. Their denominator counts eligible channels, not cycles or time observations; neither SD nor CV estimates cycle repeatability, a standard error or an inferential confidence interval. Minimum ties use exact equality of unrounded final F₀ and retain every tied ID.

### Comparability and testing decision

Evidence inspected for this decision: both original worksheets and their headers/endpoints; workbook sheet definitions, shared strings and embedded core/application properties; and the existing quality findings, exposure profiles, probe summaries and record summaries. The workbook supplies editing metadata and a company field, but no cycle identifiers, acquisition dates, channel-location map, documented time-origin event or experimental protocol. This decision uses the existing verified exposure outputs.

| Design question | Available evidence and interpretation |
|---|---|
| Experimental unit and replication | One supplied record exists per configuration; a complete, independently conducted cycle is unverified. Even if each record is one cycle, only one cycle per configuration is available. The channels and repeated times are within-record measurements and do not establish independent rack-level replication. |
| Comparable channel selection | All calculable recorded IDs are retained transparently. Unknown channel roles and physical correspondence prevent justified pairing or matched-position selection. |
| Processing conditions | Recipes, setpoints, pressure, loads/products, initial conditions and other operating details are undocumented. Workbook authorship/editing timestamps do not establish acquisition dates, independence or comparable processing. Geometry cannot be isolated as the cause of differences. |
| Coverage and quality | Existing outputs show 172 observations over 0–85.5 minutes and 157 over 0–78 minutes, with all 28 channels calculable in each. Existing quality findings report no internal missing values or invalid timestamps; 44 temperature-change warnings remain unresolved. Coverage outside each observed window and whole-cycle completeness are unknown. Unequal endpoints limit direct comparison of final F₀ as exposure accumulated over different windows. |
| Shared time origin | Both numeric elapsed axes start at zero, but the source does not identify a common physical event represented by zero. The arithmetic intersection, 0–78 minutes, establishes only overlap of record-relative numbers. Equal durations would not establish equivalent process phases, conditions or channel populations. |

**Window decision:** retain full-observed-window results as the primary comparison. A supplementary common window is not computed because a shared process origin is unestablished. The rod-type record has no observations after 78 minutes through the perforated-plate endpoint of 85.5 minutes; that unobserved exposure cannot be assumed zero or recovered from the other record. Primary outputs are not truncated or replaced, and missing coverage is not extrapolated or bridged. Differences describe these records with unequal coverage, rather than a rack-geometry effect.

**Testing decision:** no rack-level significance testing will proceed with these inputs. Even under the single-cycle interpretation, one cycle per configuration provides no replicated within-configuration cycle variation. Probe variation and repeated observations cannot supply that missing replication. No p-values, inferential confidence intervals from probe variation, probe/time-point bootstrap or permutation inference, or nonparametric substitute will be reported. No justified pairing or inferential rack-effect estimate with a confidence interval can be specified from the available design. This decision does not depend on the size or direction of the observed differences.

The recorded conclusion is: **rack-level statistical significance cannot be determined from the available experimental design.** This is an unavailable test, not a nonsignificant result or evidence of no difference. Unsupported testing does not prevent the descriptive summaries, and no channel subgroup is selected according to its F₀ or warning pattern.

## Configurations

All authoritative settings and record/channel mappings are in [steam_study/config.py](steam_study/config.py).

| Setting | Value and role |
|---|---|
| Temperature units | Assumed °C; unconfirmed |
| Time units | Hours, confirmed by `tiempo (h)` / `Tiempo (h)` |
| Reference temperature $T_{\mathrm{ref}}$ / sensitivity $z$ | 121.1 °C / 10 °C |
| Irregular-interval comparison | Relative tolerance 1e-7; absolute tolerance 1e-10 hours |
| Adjacent-change review screen | Absolute change greater than 40 assumed °C/min |
| Source-supported corrections | None |
| Minimum ties | Exact equality of unrounded final F₀; retain every tied ID |
| Descriptive SD / quantiles | `ddof=1` / `method="linear"` |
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

The perforated-plate record has a wider range and larger channel SD, while the rod-type record has a higher median and larger IQR. These describe the observed channel inventories and do not establish consistent rack superiority.

![Both records' observed channel temperatures, with unequal coverage and unit assumptions shown](results/figures/temperature_profiles.png)

![Both records' cumulative modeled F₀ profiles and minimum recorded channels](results/figures/cumulative_f0.png)

![Individual eligible final probe F₀ values, original channel IDs, recorded minima and descriptive boxes over unequal windows](results/figures/f0_comparison.png)

The comparison figure shows one point per eligible channel, with diamonds for all recorded minima. Boxes show the linearly calculated Q1–Q3 interval and median, with minimum–maximum whiskers. They are descriptive summaries, without standard errors or confidence intervals. Unavailable channels have an explicit label and no point.

The tracked [quality findings](results/quality_findings.csv), [exposure profiles](results/exposure_profiles.csv), [probe summary](results/probe_summary.csv) and [record summary](results/record_summary.csv), together with the three figures, preserve detailed results and limitations. Their source material may be redistributed under the verified CC BY 4.0 terms with the attribution and transformation notice above. Existing findings and historical READMEs stating that permissions were unresolved record the earlier assessment; this source verification supersedes those statements without changing observations, calculations or historical files.

## Setup and reproduction

The tested environment is Windows 11, build 10.0.26300, AMD64, with CPython 3.14.7 and Git 2.55.0.windows.5. The single isolated environment is `.venv/`, with `include-system-site-packages = false` and bootstrap pip 26.2.1. Direct runtime versions are pandas 3.1.2, NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2 and openpyxl 3.1.5. [requirements.txt](requirements.txt) pins these and every resolved runtime dependency. Tests use standard-library `unittest`.

After downloading and checking the unchanged workbook as described under Source access and reuse, run the following from the repository root in PowerShell. The first command clears and recreates only `.venv/`, providing a clean reinstall at the same path:

```powershell
py -3.14 -m venv --clear .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
```

Use that environment's Python without relying on activation scripts or the Windows Store `python` alias:

```powershell
$env:PATH = (Join-Path (Get-Location) '.venv/Scripts') + ';' + $env:PATH
python --version
python -m pip check
python -m unittest discover -s tests -p "test_project.py"
python run_pipeline.py
git diff --exit-code -- results/
```

The entry point regenerates all four CSVs and three PNGs listed below and exits nonzero if calculation-blocking findings remain. It needs no credentials or secret environment variables. Matplotlib uses a headless backend and keeps its font cache inside `.venv/matplotlib/`.

All 36 tests pass after the clean reinstall, and `pip check` reports no broken requirements. Mathematical checks include constant 121.1 °C exposure with a nonzero initial timestamp, and hours `[0, 1/60, 3/60]` with temperatures `[121.1, 111.1, 121.1]`, whose hand-calculated cumulative F₀ is `[0, 0.55, 1.65]` minutes. Other checks cover source traceability, cumulative nondecrease/endpoints, ties, withheld results, independently calculated descriptives, linear quartiles, SD denominators, zero-mean CV and plot values. Increasing time observations is tested not to create independent experimental replicates.

With unchanged inputs, this clean environment reproduces the committed numerical tables and all three figures, including their plotted data. The environment exactly matches the pinned runtime dependencies; no pin or implementation corrections are required for the tested setup.

Without the locally downloaded workbook, five source-dependent tests are explicitly skipped and synthetic tests remain runnable. The pipeline writes source-unavailable findings, unavailable-channel summaries and figures, then exits nonzero. Committed outputs permit inspection but do not replace downloading the public source for full regeneration. Existing test messages referring to a "private workbook" describe local file availability; they do not override the verified public source and license.

## Repository and outputs

Public repository: [chenyue-lu/steam-sterilization-study](https://github.com/chenyue-lu/steam-sterilization-study), with `main` as the default branch. The complete project history is retained.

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

The original workbook and local instruction documents are excluded from Git. The seven generated artifacts above are tracked locally alongside code, tests, pinned dependencies and this README. Public distribution remains subject to the source/access and reuse conditions under Data and attribution.

### Publication and privacy review

The verified public license resolves the earlier source-copyright reuse gap for the seven generated artifacts, README results and source-specific mappings/facts in configuration and tests, including historical versions. No separately excluded third-party material was identified in the dataset record or reviewed workbook. The current citation and change notice must accompany a release; this verification does not rewrite older commits or retroactively insert notices into standalone copies of them. The dataset license does not establish contributor endorsement or pharmaceutical qualification.

CC BY 4.0 does not generally grant privacy or publicity rights. The reviewed tracked history contains the public workbook's creator/modifier names and company field in `quality_findings.csv`; these are source properties, not newly verified authors. No additional nonpublic personal information or absolute local storage paths were identified in tracked text. The untracked workbook embeds a personal cloud-storage path/account identifier; it is not reproduced in the tracked outputs and remains excluded from release. Public source availability is not itself a waiver of privacy rights.

Git commit metadata contains the repository author's email address. The owner's instruction to publish the completed `main` history authorizes that public history and its existing commit identities. No source-specific consent blocker beyond the documented public-source metadata was identified in this review. A separate software reuse license has not been selected; CC BY 4.0 here concerns the dataset material. The public release includes the tracked code, tests, documentation and seven generated artifacts; the raw workbook, local instructions, environment, caches and local-only inputs remain excluded.

### Acceptance review

This review uses the existing 36 passing tests, clean-reinstall reproduction comparison, preserved source fingerprint, committed outputs and documentation checks. No implementation or dependency changes occurred after that verification.

| Brief criterion | Status | Evidence |
|---|---|---|
| 1. Both records, original IDs and traceable quality decisions | Satisfied | Both worksheets, 28 original IDs per record and all 9,212 probe-observation rows are accounted for. Quality findings identify source rows/cells and both endpoints of change flags. The raw workbook is unchanged; no correction or observation exclusion was applied. All recorded channels have conditional modeled results; the four absent IDs and unknown metadata remain disclosed. |
| 2. Numerical verification under the specified settings | Satisfied | Existing tests pass for constant reference-temperature exposure, nonzero initial timestamps, the hand-calculated unequal-interval example, nondecreasing cumulative F₀ and agreement with final endpoints. |
| 3. Complete channel summaries and figures with consistent minima | Satisfied | All 56 calculable channels appear in probe summaries and profile data; coverage is explicit. The 112 temperature/cumulative curves and 56 final-F₀ points match the exported data. Minima CH14 and CH19 agree across tables and figures, and tests retain all exact ties and withhold incalculable results. |
| 4. Fresh-run reproduction and explicit access limitations | Satisfied for the tested environment | Clean recreation of the same `.venv/` from pinned requirements passes all tests and dependency checks. Four CSVs and three PNGs reproduce committed outputs byte for byte, including plotted data, with unchanged inputs. The version-1 source is publicly available under CC BY 4.0; it must be downloaded separately, and automated retrieval can encounter HTTP 403. |
| 5. GitHub deliverables and interpretive limits | Satisfied | The public GitHub repository contains code, quality findings, numerical verification, all tables/figures and this combined README/technical report. All 17 tracked files are linked above, and the report preserves the stated interpretive limits. Source attribution and reuse terms are verified; original data remain separately downloadable from the cited source. |

The approved statistical additions are satisfied: included/excluded channel IDs and counts, mean/median, `ddof=1` SD, percent CV and linear quartiles/IQR reconcile with eligible probe results. The comparison figure retains individual IDs, minima, coverage and unit assumptions. Comparability limits and the absence of a defensible common window are explicit. Unsupported rack-level significance testing is an acceptable documented outcome and does not block the descriptive analysis.

All five acceptance criteria are satisfied for this release under the stated assumptions and access conditions. Source-license clearance is established under the conditions above. Publication preserves the previously verified implementation, numerical outputs, figures and computational evidence; the release documentation does not rerun or alter the analysis.

## Assumptions and limitations

Unconfirmed Celsius units are consequential because the lethal-rate model is exponential. Unknown probe roles prevent assuming product-interior measurements or identifying proven product cold spots. A lowest calculated F₀ among recorded channels applies to the available inventory only; omitted or incalculable channels remain disclosed.

There is one observed record per rack type, with unequal coverage. Channels are not cycle replicates and cannot establish repeatability. Unknown operating conditions prevent attributing differences solely to rack geometry or claiming consistent superiority. Review warnings have unknown causes; their retention is not evidence that they are correct measurements. Reproduction requires the separately downloaded source; redistribution must retain its attribution and license notices, with privacy considerations reviewed separately. These industrial records are not pharmaceutical manufacturing or qualification evidence.
