"""
Scenario 5 - Energy community (autoconsumo coletivo)
====================================================
In Portugal, neighbours can form an energy community and share their solar
(Decreto-Lei 15/2022). Here the 12 homes (10 kWp each) share ONE big
community battery instead of each buying their own.

We compare:
  1. No storage
  2. 12 home batteries of 5 kWh (smart charging)
  3. One 60 kWh community battery at the transformer (start of the street)
  4. One 60 kWh community battery at the end of the street

Same total storage in 2, 3 and 4. Does it matter where the battery is?

Run:  python src/05_energy_community.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c
import devices
import grid

PV_KWP = 10.0
HOME_BATT_KWH, HOME_BATT_KW = 5.0, 2.5
COMM_BATT_KWH, COMM_BATT_KW = 12 * HOME_BATT_KWH, 12 * HOME_BATT_KW


def self_sufficiency(df, consumption_kwh):
    """Share of the homes' consumption NOT bought from the grid outside."""
    imported = df.transformer_kw.clip(lower=0).sum()
    return 100 * (1 - imported / consumption_kwh)


def main():
    print("Scenario 5: energy community")
    load, pv = c.street_profiles("summer", pv_kwp=PV_KWP)
    results = {}

    results["1. No storage"] = grid.run_day(grid.build_network(c.N_HOMES), load, pv)

    h_load, h_pv = devices.homes_with_smart_batteries(load, pv, HOME_BATT_KWH, HOME_BATT_KW)
    results["2. 12 home batteries (5 kWh each)"] = grid.run_day(
        grid.build_network(c.N_HOMES), h_load, h_pv)

    # The community battery sees the surplus of the whole street
    street_surplus = (pv - load).sum(axis=1)
    p_comm = devices.smart_battery(street_surplus, COMM_BATT_KWH, COMM_BATT_KW)
    for label, where in [("3. Community battery at transformer", "Transformer LV"),
                         ("4. Community battery at end of street", f"Home {c.N_HOMES}")]:
        net = grid.build_network(c.N_HOMES)
        bus = net.bus.index[net.bus.name == where][0]
        results[label] = grid.run_day(net, load, pv, extra_kw={bus: p_comm})

    rows = []
    for i, (name, df) in enumerate(results.items(), 1):
        df.round(4).to_csv(c.RESULTS / f"05_{i}_hourly.csv")
        s = grid.summary(df)
        rows.append({"option": name, "self_sufficiency_pct": round(self_sufficiency(df, load.sum()), 1),
                     "exported_kwh": round(float(-df.transformer_kw.clip(upper=0).sum()), 1),
                     **s})
    table = pd.DataFrame(rows).set_index("option")
    table.to_csv(c.RESULTS / "05_energy_community.csv")
    print(table[["self_sufficiency_pct", "exported_kwh", "max_voltage_V", "voltage_ok",
                 "max_cable_loading_pct"]].to_string())

    fig, axes = plt.subplots(1, 2, figsize=(14, 5), gridspec_kw={"width_ratios": [1.4, 1]})
    for (name, df), st in zip(results.items(), ["-", "--", "-.", "-"]):
        axes[0].plot(df.index, df.v_max_pu * 230, st, lw=2.2, label=name)
    c.voltage_axes(axes[0], "Highest voltage on the street")
    axes[0].set_ylim(225, 262)
    axes[0].legend(fontsize=8, loc="lower center")

    names = [n.split(". ", 1)[1].replace(" (5 kWh each)", "") for n in table.index]
    bars = axes[1].barh(names, table.self_sufficiency_pct, color=[c.LGREY, c.G3, c.G2, c.G1])
    axes[1].bar_label(bars, fmt="%.0f %%", padding=3)
    axes[1].invert_yaxis()
    axes[1].set_xlim(0, 100)
    axes[1].set_xlabel("Self-sufficiency of the street (%)")
    axes[1].set_title("How much of the street's energy is its own solar")
    fig.suptitle("Energy community: one shared battery vs. many home batteries")
    c.save(fig, "05_energy_community.png")


if __name__ == "__main__":
    main()
