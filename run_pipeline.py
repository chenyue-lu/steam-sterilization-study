"""Single entry point: python run_pipeline.py."""

import pandas as pd

from steam_study import config
from steam_study.analysis import analyze_records
from steam_study.data import assess_inputs
from steam_study.plots import save_f0_comparison, save_figures


def main():
    records, findings, summaries = assess_inputs()
    profiles, probes, record_summary, calculation_findings = analyze_records(records, findings)
    if len(calculation_findings):
        findings = pd.concat([findings, calculation_findings], ignore_index=True)
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    findings.to_csv(config.QUALITY_FINDINGS_PATH, index=False, lineterminator="\n")
    for table, path in ((profiles, config.EXPOSURE_PROFILES_PATH),
                        (probes, config.PROBE_SUMMARY_PATH), (record_summary, config.RECORD_SUMMARY_PATH)):
        table.to_csv(path, index=False, lineterminator="\n")
    # Reload the numerical export so figures use exactly the saved plotting source.
    saved_profiles = pd.read_csv(config.EXPOSURE_PROFILES_PATH, converters={
        name: lambda value: float(value) if value else float("nan")
        for name in ("elapsed_minutes", "temperature_assumed_c", "lethal_rate", "cumulative_f0_minutes")
    })
    save_figures(saved_profiles, probes, record_summary)
    save_f0_comparison(probes, record_summary)
    for summary in summaries:
        print(f"{summary['worksheet']}: {summary['observations']} observations, "
              f"{summary['channels']} channels, {summary['start_hours']} to "
              f"{summary['end_hours']} hours; "
              f"{len(summary['blocked_channels'])} channels with structural blockers.")
    blockers = findings[findings["blocks_calculation"] == True]
    warnings = findings[findings["severity"] == "warning"]
    print(f"Loaded {len(records)}/{len(config.RECORDS)} records. "
          f"Blocking findings: {len(blockers)}. Review warnings: {len(warnings)}.")
    print(f"Findings: {config.QUALITY_FINDINGS_PATH.relative_to(config.PROJECT_ROOT)}")
    minimum_console_label = config.MINIMUM_LABEL.replace("₀", "0")
    for item in record_summary.to_dict("records"):
        print(f"{item['worksheet']}: {item['calculable_channels']} calculable channels; "
              f"{minimum_console_label}: {item['minimum_channel_ids'] or 'unavailable'}; "
              f"F0={item['minimum_f0_minutes']:.9g} minutes.")
    print("Celsius is assumed and unconfirmed; attribution/reuse unresolved. Modeled exposure over observed windows only.")
    print(config.RACK_TESTING_DECISION)
    return 1 if len(blockers) else 0


if __name__ == "__main__":
    raise SystemExit(main())
