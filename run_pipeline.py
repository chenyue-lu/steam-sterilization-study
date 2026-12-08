"""Single entry point: python run_pipeline.py."""

from steam_study import config
from steam_study.data import assess_inputs


def main():
    records, findings, summaries = assess_inputs()
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    findings.to_csv(config.QUALITY_FINDINGS_PATH, index=False, lineterminator="\n")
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
    print("Celsius is assumed and unconfirmed; attribution/reuse unresolved. No F0 calculated.")
    return 1 if len(blockers) else 0


if __name__ == "__main__":
    raise SystemExit(main())
