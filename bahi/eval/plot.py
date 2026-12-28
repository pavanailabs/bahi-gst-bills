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


def _legend(label: str, point: dict | None, small: bool) -> str:
    of_them = "" if small else " of them"
    return f"{label}: accepts {point['coverage']:.0%}, {point['risk']:.1%}{of_them} wrong" if point else label


def risk_coverage_plot(target: dict, path: Path, small: bool = False) -> None:
    """``small`` is drawn at the size it is printed in the write-up, so that its text stays readable."""
    from .tables import LABELS

    text, line_width, mark = (6.5, 1.2, 5) if small else (9, 2, 10)
    fig, ax = plt.subplots(figsize=(3.6, 3.1), dpi=300) if small else plt.subplots(figsize=(8, 6), dpi=160)
    for system, (colour, line, marker) in STYLE.items():
        x = target["systems"][system]
        curve, point = x["risk_coverage"]["present"]["curve"], x["risk_coverage"]["present"]["operating_point"]
        n = x["reading"]["present_accuracy"].den
        shown = [p for p in curve if p["coverage"] * n >= MIN_FIELDS]
        ax.plot([100 * p["coverage"] for p in shown], [100 * p["risk"] for p in shown],
                color=colour, linestyle=line, linewidth=line_width)
        if point:
            ax.plot(100 * point["coverage"], 100 * point["risk"], marker, color=colour, markersize=mark,
                    markeredgecolor="white", markeredgewidth=mark / 5, clip_on=False, zorder=5)
        ax.plot([], [], color=colour, linestyle=line, marker=marker, linewidth=line_width, markersize=0.7 * mark,
                label=_legend(LABELS[system], point, small))
    ax.set_xlim(0, 100)
    ax.set_ylim(bottom=0)
    size = {"fontsize": text} if small else {}
    ax.set_xlabel("Fields accepted without a person looking (% of printed, legible fields)", color=MUTED, **size)
    ax.set_ylabel("Accepted fields that are wrong (%)", color=MUTED, **size)
    title = "Errors that slip through as more fields are accepted"
    ax.set_title(title if small else f"{title}, {target['bills']} bills", loc="left", color=INK, fontsize=7.5 if small else 12)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0, **({"labelsize": text} if small else {}))
    fig.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.07, 0.0), fontsize=text, labelcolor=INK, handlelength=3.4 if small else 4,
               title="Lines take the most trusted fields first. Marks show the policy in use.", title_fontsize=text,
               alignment="left")
    fig.tight_layout(rect=(0, 0.27 if small else 0.23, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)
