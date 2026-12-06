"""Shared chart style for notebooks and report figures (static matplotlib PNGs).

Palette: validated reference categorical slots (scripts/validate_palette.js, light mode,
all-pairs PASS for the first three slots). Slots 2-3 sit below 3:1 contrast on white, so
every chart carries direct labels or a legend plus a printed table in the notebook.
"""
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

from src.config import REPO_ROOT

FIG_DIR = REPO_ROOT / "reports" / "figures"

SPOTIFY = "#257de0"   # slot 1 blue
YOUTUBE = "#f47230"   # slot 2 orange
THIRD = "#00b894"     # slot 3 aqua
CATEGORICAL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
# Genre charts use slots 3-8 (validated as their own adjacent set) so no genre is
# confused with the platform colours.
GENRE = ["#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
OTHER = "#b4b4b4"     # folded "Other" / de-emphasised marks
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
ORANGE_RAMP = ["#fde3d3", "#fbc4a3", "#f8a370", "#f47230", "#d95a1c", "#b04612", "#82330c"]
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"


def apply_style():
    mpl.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
        "font.family": "DejaVu Sans", "font.size": 10,
        "text.color": TEXT, "axes.labelcolor": TEXT_2, "xtick.color": TEXT_2, "ytick.color": TEXT_2,
        "axes.edgecolor": GRID, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.axisbelow": True,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 26,
        "axes.prop_cycle": mpl.cycler(color=CATEGORICAL),
        "lines.linewidth": 1.8, "lines.markersize": 6,
        "legend.frameon": False, "legend.fontsize": 9,
        "xtick.major.size": 0, "ytick.major.size": 0,
    })


def subtitle(ax, text):
    """Grey one-line explanation under the bold title."""
    ax.annotate(text, xy=(0, 1), xycoords="axes fraction", xytext=(0, 7), textcoords="offset points",
                fontsize=9, color=TEXT_2, va="bottom")


def source_note(fig, text="Source: personal Spotify Extended Streaming History + Google Takeout. Times in WAT (UTC+1).", y=-0.02):
    fig.text(0.01, y, text, fontsize=7.5, color=TEXT_2, ha="left", va="top")


def save(fig, name):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    path = FIG_DIR / (name + ".png")
    fig.savefig(path)
    return Path("reports/figures") / path.name
