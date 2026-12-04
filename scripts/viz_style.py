"""Shared figure style. Every final figure is saved with save_final(): PNG + SVG + the plotted numbers as CSV."""
from pathlib import Path
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FIG, DATA = ROOT / "figures/final", ROOT / "figures/data"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
ACCENT, SUPPORT, NEUTRAL = "#c8102e", "#257de0", "#9c9c9c"   # one accent per chart; grey for context


def apply_style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 14, "axes.titlesize": 18, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "text.color": TEXT, "axes.labelcolor": MUTED, "axes.edgecolor": GRID,
        "axes.spines.top": False, "axes.spines.right": False, "grid.color": GRID,
        "figure.facecolor": "white", "savefig.dpi": 200, "savefig.bbox": "tight", "svg.fonttype": "none",
    })


def save_final(fig, name, data):
    """data: DataFrame of plotted values; include n and CI columns where they exist."""
    FIG.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png")
    fig.savefig(FIG / f"{name}.svg")
    data.to_csv(DATA / f"{name}.csv", index=False, encoding="utf-8-sig")
