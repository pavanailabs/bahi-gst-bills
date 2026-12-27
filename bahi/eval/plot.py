"""The risk-coverage plot: how the error rate grows as more fields are accepted unseen."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402

# Colour says who read the page, line style says whether our checks were used.
STYLE = {
    "bahi": ("#257de0", "-", "o"),
    "patram_single_pass_checked": ("#257de0", (0, (1, 1.5)), "^"),
    "patram_single_pass": ("#257de0", (0, (4, 2)), "s"),
    "ocr_rules_checked": ("#f47230", "-", "o"),
    "ocr_rules": ("#f47230", (0, (4, 2)), "s"),
}
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"


MIN_FIELDS = 20       # an error rate over fewer accepted fields is noise; risk_coverage.json has every point


def _legend(label: str, point: dict | None) -> str:
    return f"{label}: accepts {point['coverage']:.0%}, {point['risk']:.1%} of them wrong" if point else label


def risk_coverage_plot(target: dict, path: Path) -> None:
    from .tables import LABELS

    fig, ax = plt.subplots(figsize=(8, 6), dpi=160)
    for system, (colour, line, marker) in STYLE.items():
        x = target["systems"][system]
        curve, point = x["risk_coverage"]["present"]["curve"], x["risk_coverage"]["present"]["operating_point"]
        n = x["reading"]["present_accuracy"].den
        shown = [p for p in curve if p["coverage"] * n >= MIN_FIELDS]
        ax.plot([100 * p["coverage"] for p in shown], [100 * p["risk"] for p in shown],
                color=colour, linestyle=line, linewidth=2)
        if point:
            ax.plot(100 * point["coverage"], 100 * point["risk"], marker, color=colour, markersize=10,
                    markeredgecolor="white", markeredgewidth=2, clip_on=False, zorder=5)
        ax.plot([], [], color=colour, linestyle=line, marker=marker, linewidth=2, markersize=7,
                label=_legend(LABELS[system], point))
    ax.set_xlim(0, 100)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Fields accepted without a person looking (% of printed, legible fields)", color=MUTED)
    ax.set_ylabel("Accepted fields that are wrong (%)", color=MUTED)
    ax.set_title(f"Errors that slip through as more fields are accepted, {target['bills']} bills",
                 loc="left", color=INK, fontsize=12)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0)
    fig.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.07, 0.0), fontsize=9, labelcolor=INK, handlelength=4,
               title="Lines take the most trusted fields first. Marks show the policy in use.", title_fontsize=9,
               alignment="left")
    fig.tight_layout(rect=(0, 0.23, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)
