"""Matplotlib chart rendering for the React dashboard."""
from __future__ import annotations

import base64
from io import BytesIO
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


BACKGROUND = "#0b2738"
GRID = "#1b414d"
TEXT = "#dce9ee"
MUTED = "#7798a1"
TEAL = "#3f8f83"
MINT = "#5de1b2"
GOLD = "#f3b759"
RED = "#f26668"


def _as_data_uri(fig) -> str:
    buffer = BytesIO()
    fig.savefig(
        buffer, format="png", dpi=130, bbox_inches="tight",
        facecolor=fig.get_facecolor(), transparent=False,
    )
    plt.close(fig)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def comparison_chart(comparison: dict[str, Any]) -> str:
    fig, ax = plt.subplots(figsize=(6.4, 2.5), constrained_layout=True)
    fig.patch.set_facecolor(BACKGROUND)
    ax.set_facecolor(BACKGROUND)

    bins = comparison["bins"]
    values = [item["value"] for item in bins]
    counts = [item["count"] for item in bins]
    if len(values) > 1:
        width = (values[-1] - values[0]) / max(len(values), 1) * 0.72
    else:
        width = max(abs(values[0]) * 0.04, 0.5)
    ax.bar(values, counts, width=width, color=TEAL, alpha=0.95, edgecolor="none")
    ax.axvline(comparison["average"], color=GOLD, linestyle=(0, (4, 3)), linewidth=1.8, label="Cohort average")
    ax.axvline(comparison["userValue"], color=MINT, linewidth=2.0, label="You")
    ax.set_xlim(comparison["minimum"], comparison["maximum"])
    ax.set_ylabel("Reference records", color=MUTED, fontsize=8)
    ax.set_xlabel(comparison["unit"], color=MUTED, fontsize=8)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="y", color=GRID, linestyle="--", linewidth=0.7)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(GRID)
    ax.legend(
        facecolor=BACKGROUND, edgecolor=GRID, labelcolor=TEXT,
        fontsize=8, loc="upper right", framealpha=1,
    )
    return _as_data_uri(fig)