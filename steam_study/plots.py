"""Figures drawn exclusively from exported exposure-profile quantities."""

import os
from textwrap import fill

import numpy as np

from . import config
from .analysis import CALCULATED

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
