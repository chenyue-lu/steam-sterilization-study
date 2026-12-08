"""Figures drawn exclusively from exported exposure-profile quantities."""

import os
from textwrap import fill

import numpy as np

from . import config
from .analysis import CALCULATED, eligible_final_probes

# Keep the font cache inside the single ignored environment; support headless runs.
os.environ.setdefault("MPLCONFIGDIR", str(config.MATPLOTLIB_CACHE_DIR))
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D


def create_figures(profiles, probe_summary, record_summary):
    """Keep unequal windows and withheld channels visible on shared axes."""
    colors = plt.get_cmap("tab20").colors
    styles = {channel: {"color": colors[i % 20], "linestyle": "-" if i < 20 else "--"}
              for i, channel in enumerate(config.CHANNEL_IDS)}
    finite_times = profiles["elapsed_minutes"].to_numpy(dtype=float)
    finite_times = finite_times[np.isfinite(finite_times)]
    lower = min(0.0, float(finite_times.min())) if finite_times.size else 0.0
    upper = max(lower + 1.0, float(finite_times.max())) if finite_times.size else 1.0
    figures = {}
    for key, value_column, title, ylabel in (
        ("temperature", "temperature_assumed_c", "Observed temperature profiles", "Temperature (assumed °C)"),
        ("cumulative", "cumulative_f0_minutes", "Cumulative modeled F₀", "Cumulative F₀ (minutes)"),
    ):
        fig, axes = plt.subplots(1, 2, figsize=(16, 10), sharex=True, sharey=True)
        fig.subplots_adjust(left=0.065, right=0.985, top=0.82, bottom=0.39, wspace=0.12)
        fig.suptitle(title, fontsize=19, y=0.97)
        fig.text(0.5, 0.925, "Separate probe profiles over each observed window • Celsius assumed, unconfirmed",
                 ha="center", fontsize=11)
        for ax, (record, mapping) in zip(axes, config.RECORDS.items()):
            summary = record_summary.loc[record_summary["record"] == record].iloc[0]
            probes = probe_summary[probe_summary["record"] == record]
            count = 0
            for item in probes.to_dict("records"):
                channel = item["channel"]
                series = profiles[(profiles["record"] == record) & (profiles["channel"] == channel)]
                if series.empty or not summary["time_axis_valid"]:
                    continue
                if key == "cumulative" and item["calculation_status"] != CALCULATED:
                    continue
                is_minimum = bool(item["is_minimum"]) if item["calculation_status"] == CALCULATED else False
                ax.plot(series["elapsed_minutes"], series[value_column], label=channel,
                        linewidth=2.5 if key == "cumulative" and is_minimum else 1.0,
                        alpha=0.95 if is_minimum else 0.8, **styles[channel])
                count += 1
            if not count:
                ax.text(0.5, 0.5, "No calculable profiles" if key == "cumulative" else "No valid time axis / record unavailable",
                        transform=ax.transAxes, ha="center", va="center")
            start, end = summary["start_minutes"], summary["end_minutes"]
            coverage = f"{start:g}–{end:g} min" if np.isfinite([start, end]).all() else "coverage unavailable"
            if summary["time_axis_valid"]:
                if end < upper:
                    ax.axvspan(end, upper, facecolor="0.95", hatch="//", edgecolor="0.82", linewidth=0)
                if start > lower:
                    ax.axvspan(lower, start, facecolor="0.95", hatch="//", edgecolor="0.82", linewidth=0)
            ax.set_title(f"{mapping['worksheet']}\nObserved {coverage}; {int(summary['calculable_channels'])}/"
                         f"{len(config.CHANNEL_IDS)} channels calculable", fontsize=12, pad=12)
            ax.set_xlim(lower, upper)
            ax.set_xlabel("Elapsed time (minutes)")
            ax.grid(alpha=0.2)
            ax.spines[["top", "right"]].set_visible(False)
            omitted = summary["withheld_or_unavailable_channel_ids"]
            caption = f"{int(summary['temperature_change_flags'])} temperature-change flags retained; no source corrections."
            if key == "cumulative" and summary["calculable_channels"]:
                minimum_ids = "; ".join(summary["minimum_channel_ids"].split(";"))
                caption += f"\n{config.MINIMUM_LABEL}:\n" + fill(
                    f"{minimum_ids} (F₀ = {summary['minimum_f0_minutes']:.6g} min).",
                    width=70, break_long_words=False)
            if omitted:
                caption += "\n" + fill("F₀ withheld/unavailable: " + "; ".join(omitted.split(";")),
                                        width=70, break_long_words=False)
            else:
                caption += "\nAll recorded channels accounted for; observed windows only."
            ax.text(0, -0.2, caption, transform=ax.transAxes, va="top", fontsize=9)
        axes[0].set_ylabel(ylabel)
        if key == "cumulative":
            axes[0].set_ylim(bottom=0)
        handles = [Line2D([0], [0], label=channel, linewidth=1.7, **styles[channel]) for channel in config.CHANNEL_IDS]
        fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.06), ncol=7,
                   frameon=False, fontsize=9, title="Original channel IDs; matching IDs do not establish matching physical positions")
        fig.text(0.5, 0.018,
                 f"Tref = {config.REFERENCE_TEMPERATURE_C:g} °C; z = {config.Z_C:g} °C. "
                 "Unknown probe roles and operating comparability. Modeled exposure, no acceptance conclusions.\n"
                 "Hatching marks time outside observed coverage; gaps and withheld channels are not interpolated.",
                 ha="center", fontsize=9)
        figures[key] = fig
    return figures


def save_figures(profiles, probe_summary, record_summary):
    figures = create_figures(profiles, probe_summary, record_summary)
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    try:
        figures["temperature"].savefig(config.TEMPERATURE_FIGURE_PATH, dpi=180)
        figures["cumulative"].savefig(config.CUMULATIVE_FIGURE_PATH, dpi=180)
    finally:
        for figure in figures.values():
            plt.close(figure)


def create_f0_comparison(probe_summary, record_summary):
    """Individual channel values and a descriptive median/IQR/min–max box."""
    fig, axes = plt.subplots(1, 2, figsize=(15, 11), sharex=True)
    fig.subplots_adjust(left=0.10, right=0.98, top=0.82, bottom=0.23, wspace=0.22)
    fig.suptitle("Calculated F₀ by recorded channel", fontsize=19, y=0.97)
    fig.text(0.5, 0.93, "Original full observed windows • Unequal durations • Celsius assumed, unconfirmed",
             ha="center", fontsize=11)
    fig.text(0.5, 0.895, "Channel IDs do not establish matched physical positions; processing conditions are unknown.",
             ha="center", fontsize=10)
    all_values = [item["final_f0_minutes"] for item in eligible_final_probes(probe_summary.to_dict("records"))]
    lower, upper = (min(all_values), max(all_values)) if all_values else (0.0, 1.0)
    padding = max((upper - lower) * 0.08, abs(lower) * 0.01, 0.05)
    for ax, (record, mapping), color in zip(axes, config.RECORDS.items(), ("#0072B2", "#D55E00")):
        summary = record_summary.loc[record_summary["record"] == record].iloc[0]
        probes = probe_summary[probe_summary["record"] == record].to_dict("records")
        included = eligible_final_probes(probes)
        by_channel = {item["channel"]: item for item in included}
        for i, item in enumerate(probes):
            if item["channel"] in by_channel:
                minimum = bool(item["is_minimum"])
                ax.scatter(item["final_f0_minutes"], i, s=55 if minimum else 26,
                           marker="D" if minimum else "o", color="black" if minimum else color, zorder=3)
            else:
                ax.text(0.025, i, "F₀ unavailable", transform=ax.get_yaxis_transform(),
                        va="center", fontsize=8, color="0.45")
        if included:
            ax.bxp([{"med": summary["median_f0_minutes"], "q1": summary["q1_f0_minutes"],
                     "q3": summary["q3_f0_minutes"], "whislo": summary["minimum_f0_minutes"],
                     "whishi": summary["maximum_f0_minutes"], "fliers": []}],
                   positions=[-2], widths=1.0, orientation="horizontal", manage_ticks=False,
                   showfliers=False, patch_artist=True, boxprops={"facecolor": color, "alpha": 0.25},
                   medianprops={"color": "black", "linewidth": 2})
        else:
            ax.text(0.025, -2, "No eligible results", transform=ax.get_yaxis_transform(), va="center", fontsize=9)
        ax.set_yticks([-2, *range(len(probes))], ["Summary", *[
            item["channel"] if item["recorded"] else item["channel"] + " (unavailable)" for item in probes]])
        ax.set_ylim(len(probes) - 0.25, -3.5)
        ax.set_xlim(lower - padding, upper + padding)
        ax.set_xlabel("Final calculated F₀ over observed window (minutes)")
        ax.grid(axis="x", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
        start, end = summary["start_minutes"], summary["end_minutes"]
        coverage = f"{start:g}–{end:g} min" if np.isfinite([start, end]).all() else "unavailable"
        excluded = summary["descriptive_excluded_channels"]
        excluded_text = str(int(excluded)) if np.isfinite(excluded) else "unknown"
        ax.set_title(f"{mapping['worksheet']}\nObserved {coverage}; {len(included)} included / {excluded_text} excluded", fontsize=12, pad=12)
        sd = f"{summary['sd_f0_minutes']:.6g} min" if np.isfinite(summary["sd_f0_minutes"]) else "unavailable (n < 2)"
        cv = f"{summary['cv_f0_percent']:.6g}%" if np.isfinite(summary["cv_f0_percent"]) else "unavailable (n < 2 or mean = 0)"
        caption = f"Channel SD: {sd}; CV: {cv}."
        if included:
            ids = "; ".join(summary["minimum_channel_ids"].split(";"))
            caption += "\n" + config.MINIMUM_LABEL + ":\n" + fill(ids + f" = {summary['minimum_f0_minutes']:.6g} min", width=65)
        if summary["withheld_or_unavailable_channel_ids"]:
            caption += "\nWithheld/unavailable channels are shown without a point."
        ax.text(0, -0.095, caption, transform=ax.transAxes, va="top", fontsize=9)
    axes[0].set_ylabel("Original channel ID")
    fig.legend(handles=[Line2D([0], [0], marker="o", linestyle="none", color="0.4", label="Eligible channel"),
                        Line2D([0], [0], marker="D", linestyle="none", color="black", label="Recorded minimum (all ties retained)")],
               loc="lower center", bbox_to_anchor=(0.5, 0.066), ncol=2, frameon=False, fontsize=10)
    fig.text(0.5, 0.05, "Box: linear Q1–Q3; center: median; whiskers: minimum–maximum. No standard errors or confidence intervals.",
             ha="center", fontsize=9)
    fig.text(0.5, 0.023, config.RACK_TESTING_DECISION + "\nDescriptive channel variation, not cycle repeatability or evidence of no difference.",
             ha="center", fontsize=9)
    return fig


def save_f0_comparison(probe_summary, record_summary):
    figure = create_f0_comparison(probe_summary, record_summary)
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    try:
        figure.savefig(config.F0_COMPARISON_FIGURE_PATH, dpi=180)
    finally:
        plt.close(figure)
