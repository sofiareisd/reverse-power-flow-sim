"""Shared settings and helpers for all scenario scripts."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import profiles

# --------- settings you can change ----------
N_HOMES = 12            # homes on the street
HOME_PEAK_KW = 3.0      # evening peak of one home (kW), synthetic curve only
PV_KWP = 6.0            # solar panel size per home (kW peak)
# --------------------------------------------

RESULTS = Path(__file__).resolve().parent.parent / "results"
RESULTS.mkdir(exist_ok=True)

# Palette: greens and greys. Red / amber are only used for limits and warnings.
DARK, G1, G2, G3, G4 = "#1b4332", "#2d6a4f", "#52b788", "#95d5b2", "#d8f3dc"
GREY, LGREY = "#6b7280", "#b8bec6"
OK, WARN, BAD = "#40916c", "#e0a526", "#c0392b"
COLORS = {"load": GREY, "pv": G2, "grid": DARK,
          "reverse": G3, "volt": DARK, "limit": BAD}

plt.rcParams.update({
    "axes.prop_cycle": plt.cycler(color=[DARK, G2, GREY, G3, LGREY]),
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#9ca3af", "axes.titleweight": "bold",
    "axes.titlecolor": DARK, "text.color": "#1f2937", "axes.labelcolor": "#374151",
    "xtick.color": "#4b5563", "ytick.color": "#4b5563",
    "legend.frameon": False, "grid.color": "#e5e7eb",
})


def street_profiles(season="summer", homes_with_pv=None, pv_kwp=PV_KWP,
                    n_homes=N_HOMES, seed=1):
    """Consumption and solar of every home (arrays 24 x n_homes, in kW).
    Homes are not identical: each one gets a slightly different size and a
    small time shift, like real neighbours."""
    rng = np.random.default_rng(seed)
    base_load = profiles.load(season, HOME_PEAK_KW)
    load = np.zeros((24, n_homes))
    for i in range(n_homes):
        scale = rng.uniform(0.7, 1.3)
        shift = rng.integers(-1, 2)
        load[:, i] = np.roll(base_load, shift) * scale
    pv = np.zeros((24, n_homes))
    if homes_with_pv is None:
        homes_with_pv = range(n_homes)
    for i in homes_with_pv:
        pv[:, i] = profiles.solar(season) * pv_kwp
    return load, pv


def voltage_axes(ax, title):
    ax.axhline(230, color="grey", lw=1, label="Nominal 230 V")
    ax.axhline(253, color=COLORS["limit"], ls="--", lw=1, label="Limits 253 V / 207 V")
    ax.axhline(207, color=COLORS["limit"], ls="--", lw=1)
    ax.set_xlabel("Hour of the day")
    ax.set_ylabel("Voltage (V)")
    ax.set_xticks(range(0, 24, 2))
    ax.set_title(title)
    ax.grid(alpha=0.3)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(RESULTS / name, dpi=150)
    plt.close(fig)
    print(f"  saved results/{name}")
