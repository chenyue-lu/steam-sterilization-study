# Steam sterilization study for validation and quality assurance

## Introduction

`steam_study` compares perforated-plate and rod-type-rack temperature records from industrial canned-food processing. This educational pharmaceutical-methods case study reports probe-level modeled thermal exposure, descriptive channel variation and the lowest calculated F₀ among recorded channels. Outputs include traceable quality findings, numerical profiles, summaries and three figures.

## Data and attribution

Palacios-Bravo, Holger Eugenio; Beltrón-Vinces, Carolina; Baquerizo-Crespo, Ricardo José (2026). *Enhancing Thermal Performance in Batch Retorts: Impact of Rack Geometry on Heat Transfer and Energy Efficiency.* Mendeley Data, version 1, published 5 May 2026. DOI: [10.17632/drrk66bhk9.1](https://doi.org/10.17632/drrk66bhk9.1).

The [public dataset record](https://data.mendeley.com/datasets/drrk66bhk9/1) lists Universidad Técnica de Manabí as the institution and describes a multichannel logger with sensors in loading carts and the free-steam region of an autoclave.

Download `DATASET.xlsx` from the version-1 record's Files section (or extract it from Download All) and place it unchanged at the repository root. The workbook is not bundled in Git. Use browser download controls if automated access is blocked. The local file matches the publisher's 100,860-byte size and SHA-256:

`b0840ac452fce2403ffe7e1af22130bcf39660a93b52c45ed64961299f452028`

Check the download in PowerShell with `Get-FileHash -LiteralPath DATASET.xlsx -Algorithm SHA256`.

| Record | Exact worksheet | Populated cells | Observations | Channels | Observed elapsed hours |
|---|---|---|---:|---:|---|
| Perforated-plate | `Perforated plates` | A1:AC173 | 172 | 28 | 0–1.425 |
| Rod-type rack | `Rod Type Racks` | A1:AC158 | 157 | 28 | 0–1.3 |

Row 1 contains headers; observations begin on Excel row 2. Both records have 30-second sampling within floating-point precision. Columns B:AC contain CH01–CH14, CH16–CH17, CH19–CH20, CH22–CH26 and CH28–CH32. CH15, CH18, CH21 and CH27 are absent for unknown reasons.

The dataset is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), permitting redistribution and adaptation, including commercial use. Retain contributor credit, the source and license links, supplied notices and notices of prior modifications; indicate any new changes. Do not imply endorsement or impose additional restrictions on the licensed material. It is provided without warranties; [the legal code](https://creativecommons.org/licenses/by/4.0/legalcode.en) governs reuse and does not automatically grant privacy or publicity rights. The dataset license does not license independently written project code.

The generated tables, figures and reported findings are transformations described below. Retain this attribution and transformation notice when redistributing them.

## Construction

The workbook is read without modification. Quality checks assess missing, nonnumeric and nonfinite values; negative, duplicate or decreasing timestamps; irregular sampling; and unusual adjacent temperature changes. Positive unequal intervals are valid and retained. Change flags prompt review rather than automatic removal or correction. No smoothing, interpolation, calibration adjustment or observation exclusion is applied; embedded chart caches are not input data.

Each observation retains its original record, channel ID and Excel row/cell reference. Quality findings identify decisions and reasons, with both source observations recorded for adjacent-change flags. CSV exports include the source filename and fingerprint. A changed source fingerprint or schema, invalid time axis or insufficient observations prevents complete-window calculation; a temperature defect withholds the affected channel's exposure result.

For observation index $i$, elapsed hours $h_i$ become elapsed minutes $t_i=60h_i$. Observed temperatures are preserved separately from their numeric, assumed-Celsius representation. Lethal rates and F₀ are constructed quantities calculated separately for each probe; temperatures are never averaged across probes.

Probe summaries account for every recorded channel, its observed coverage, calculation status, final F₀ and minimum flag. Record summaries distinguish calculable, incalculable and unavailable channels. Descriptive statistics include only recorded channels with a complete observed-window calculation and finite final F₀; included/excluded counts and IDs remain explicit. Missing or withheld results stay unavailable, never zero. Where any channel is withheld, the minimum is limited to calculable recorded channels; all exact ties are retained.

Profile figures use common scales across records, with hatching outside observed coverage. Lines stop at the last observation, temperature gaps are unfilled and withheld F₀ curves are identified.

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

## Configurations

Settings and original record/channel mappings are defined in [steam_study/config.py](steam_study/config.py).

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

All 56 recorded channels have calculable modeled exposure over their observed windows, conditional on the unconfirmed Celsius assumption and retention of review warnings. The export contains 9,212 probe-observation rows. There are no missing/nonnumeric/nonfinite table values, invalid timestamps, irregular intervals beyond roundoff or structural calculation blockers.

The assessment flags 27 adjacent temperature changes in the perforated-plate record and 17 in the rod-type record (44 total). With two unit-assumption warnings and one broken-chart-reference warning, there are 47 review warnings. No observation was corrected or excluded.

| Record | Observed minutes | Calculable / recorded channels | Lowest calculated F₀ among recorded channels | Minimum F₀ (min) | Maximum F₀ (min) | Range (min) |
|---|---:|---:|---|---:|---:|---:|
| Perforated-plate | 85.5 | 28 / 28 | CH14 | 11.181422 | 12.534165 | 1.352743 |
| Rod-type rack | 78.0 | 28 / 28 | CH19 | 11.361096 | 12.036541 | 0.675445 |

Values are rounded to six decimals; CSVs retain computed precision. Final F₀ covers each record's full observed window.

### Descriptive variation among channels

Each configuration includes all 28 recorded channels and excludes none, over 85.5 and 78 minutes respectively. Exposure statistics are in minutes; CV is a percentage. These channel counts are not independent cycle sample sizes.

| Record | Included / excluded | Mean | Median | Channel SD (`ddof=1`) | CV (%) | Q1 | Q3 | IQR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Perforated-plate | 28 / 0 | 11.450749 | 11.415513 | 0.275234 | 2.403633 | 11.307273 | 11.491438 | 0.184164 |
| Rod-type rack | 28 / 0 | 11.667369 | 11.653457 | 0.168286 | 1.442361 | 11.511423 | 11.773134 | 0.261711 |

The perforated-plate record has a wider range and larger channel SD, while the rod-type record has a higher median and larger IQR. These findings describe the observed channel inventories; their comparative interpretation is limited as discussed below.

![Both records' observed channel temperatures, with unequal coverage and unit assumptions shown](results/figures/temperature_profiles.png)

![Both records' cumulative modeled F₀ profiles and minimum recorded channels](results/figures/cumulative_f0.png)

![Individual eligible final probe F₀ values, original channel IDs, recorded minima and descriptive boxes over unequal windows](results/figures/f0_comparison.png)

The comparison figure shows one point per eligible channel, with diamonds for recorded minima. Boxes show linear Q1–Q3 quartiles and the median, with minimum–maximum whiskers. No standard errors or inferential confidence intervals are shown.

## Setup and reproduction

Tested on Windows 11 (build 10.0.26300, AMD64), CPython 3.14.7 and Git 2.55.0.windows.5. The isolated `.venv/` uses pip 26.2.1. Direct dependencies are pandas 3.1.2, NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2 and openpyxl 3.1.5; [requirements.txt](requirements.txt) pins all resolved runtime dependencies. Tests use standard-library `unittest`.

Download and check the workbook as described above. From the repository root in PowerShell, recreate the single project environment and install dependencies. The first command clears only `.venv/`:

```powershell
py -3.14 -m venv --clear .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
```

Use the environment's Python to run dependency checks, tests and the pipeline:

```powershell
$env:PATH = (Join-Path (Get-Location) '.venv/Scripts') + ';' + $env:PATH
python --version
python -m pip check
python -m unittest discover -s tests -p "test_project.py"
python run_pipeline.py
git diff --exit-code -- results/
```

`run_pipeline.py` regenerates the four CSVs and three PNGs listed below and exits nonzero if calculation-blocking findings remain. No credentials or secret environment variables are required. Without the downloaded workbook, five source-dependent tests are skipped; synthetic tests remain runnable, and the pipeline reports unavailable inputs and exits nonzero.

All 36 tests passed after a clean reinstall, and `pip check` reported no broken requirements. Numerical checks include constant 121.1 °C exposure with a nonzero initial timestamp, and hours `[0, 1/60, 3/60]` with temperatures `[121.1, 111.1, 121.1]`, yielding hand-calculated cumulative F₀ `[0, 0.55, 1.65]` minutes. Tests also cover source traceability, cumulative nondecrease/endpoints, tied minima, withheld results, descriptive statistics, linear quartiles, SD denominators, zero-mean CV and plot values.

The clean reinstall reproduced all four CSVs and three PNGs byte for byte. Plotted-data checks covered 112 temperature/cumulative curves and 56 final-F₀ points; descriptive statistics and channel denominators reconciled with eligible probe results.

## Repository and outputs

Public repository: [chenyue-lu/steam-sterilization-study](https://github.com/chenyue-lu/steam-sterilization-study), default branch `main`.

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

The original workbook, local instruction files, environment, caches and local-only data remain excluded from Git. Source data are obtained from the cited Mendeley dataset.

## Assumptions and limitations

Temperature units remain assumed °C and are consequential to the exponential lethal-rate model. Channel roles, locations and physical correspondence across configurations are unknown; matching IDs do not establish matched probe positions or product-interior measurements. The lowest calculated F₀ among recorded channels is not a proven product cold spot. Calibration, instruments, acquisition dates and detailed operating conditions are undocumented; file properties do not establish experiment dates or data authorship.

The records cover unequal observed windows. Their zero-based elapsed axes do not establish a shared physical process origin, so a supplementary common-window comparison is not justified. Full-window results are retained without truncation, extrapolation or bridging missing coverage; unobserved exposure cannot be assumed zero. Whole-cycle completeness is unknown. Undocumented recipes, pressure, loads/products and initial conditions prevent isolating rack geometry as the cause of differences or claiming consistent superiority.

There is one supplied record per configuration; complete, independent cycle status is unverified. Even if each record represents one cycle, only one cycle per configuration is available. Probes and repeated observations are not independent cycle replicates; channel variation does not estimate cycle repeatability. Therefore **rack-level statistical significance cannot be determined from the available experimental design.** No rack-level test, inferential confidence interval, probe/time-point resampling or nonparametric substitute is reported. This is an unavailable test, not a nonsignificant result or evidence of no difference.

Retained review warnings have unresolved causes; calculation eligibility does not establish measurement validity. These industrial canned-food records are not pharmaceutical manufacturing or qualification evidence. The analysis supports no process-acceptance, sterility or compliance conclusions.
