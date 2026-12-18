"""
Scenario 2 - Hosting capacity
=============================
How much solar can the street take before something breaks?

We try every combination of
  - how many homes have solar (0 to all 12)
  - how big each installation is (2 to 12 kWp)
on a sunny summer day, and check the highest voltage, cable and transformer
loading. Then we repeat with a thicker cable to see if that solves it.

Run:  python src/02_hosting_capacity.py      (takes about a minute)
"""

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd

import common as c
import grid

# green = fine, amber = close to the limit, red = above 253 V
CMAP = LinearSegmentedColormap.from_list("traffic", [
    (0, c.G4), (0.45, c.G3), (0.62, "#f3e3a3"), (0.72, c.WARN), (0.76, c.BAD), (1, "#922b21")])

PV_SIZES = [2, 4, 6, 8, 10, 12]                    # kWp per home
SHARE_OF_HOMES = list(range(0, c.N_HOMES + 1, 2))  # number of homes with PV
CABLES = {"NAYY 4x50 SE (thin)": "NAYY 4x50 SE",
          "NAYY 4x150 SE (thick)": "NAYY 4x150 SE"}


def main():
    print("Scenario 2: hosting capacity")
    rows = []
    for cable_name, cable in CABLES.items():
        for n_pv in SHARE_OF_HOMES:
            for kwp in PV_SIZES:
                # Solar homes are spread along the street
                pv_homes = np.round(np.linspace(0, c.N_HOMES - 1, n_pv)).astype(int) if n_pv else []
                load, pv = c.street_profiles("summer", homes_with_pv=pv_homes, pv_kwp=kwp)
                df = grid.run_day(grid.build_network(c.N_HOMES, cable_type=cable), load, pv)
                s = grid.summary(df)
                rows.append({"cable": cable_name, "homes_with_pv": n_pv, "kwp_per_home": kwp,
                             "total_pv_kwp": n_pv * kwp, **s})
    res = pd.DataFrame(rows)
    res.to_csv(c.RESULTS / "02_hosting_capacity.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, cable_name in zip(axes, CABLES):
        t = res[res.cable == cable_name].pivot(index="homes_with_pv", columns="kwp_per_home",
                                                values="max_voltage_V")
        im = ax.imshow(t.values, origin="lower", cmap=CMAP, vmin=230, vmax=262, aspect="auto")
        for i in range(t.shape[0]):
            for j in range(t.shape[1]):
                v = t.values[i, j]
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8,
                        fontweight="bold" if v > 253 else "normal")
        ax.set_xticks(range(len(t.columns)), [f"{k}" for k in t.columns])
        ax.set_yticks(range(len(t.index)), t.index)
        ax.set_xlabel("Solar size per home (kWp)")
        ax.set_ylabel("Homes with solar (out of 12)")
        ax.set_title(cable_name)
        ok = res[(res.cable == cable_name) & (res.max_voltage_V <= 253)
                 & (res.max_cable_loading_pct <= 100) & (res.max_transformer_loading_pct <= 100)]
        hc = ok.total_pv_kwp.max()
        tested_max = res.total_pv_kwp.max()
        note = " (every case tested was OK)" if hc == tested_max else ""
        print(f"  {cable_name}: hosting capacity ~ {hc} kWp in total{note}")
    fig.colorbar(im, ax=axes, label="Highest voltage of the day (V)  |  limit 253 V")
    fig.suptitle("Hosting capacity: highest voltage on a sunny summer day")
    fig.savefig(c.RESULTS / "02_hosting_capacity.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("  saved results/02_hosting_capacity.png")


if __name__ == "__main__":
    main()
