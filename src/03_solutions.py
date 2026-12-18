"""
Scenario 3 - How to fix the voltage rise
========================================
All 12 homes now have a big 10 kWp solar system, and the voltage goes above
the 253 V limit. We compare four ways of dealing with it:

  1. Do nothing
  2. Home batteries    - store solar surplus as soon as there is any
  3. Smart batteries   - wait for the midday peak before charging
  4. Volt/VAr control  - inverters absorb reactive power when voltage is high
  5. Export limit      - inverters never send more than 50 % of their size

Run:  python src/03_solutions.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c
import devices
import grid

PV_KWP = 10.0
BATTERY_KWH, BATTERY_KW = 10.0, 5.0
EXPORT_LIMIT_KW = 0.5 * PV_KWP


def volt_var(v_pu):
    """Q(U) curve, like the ones in the European standard EN 50549-1:
    no reactive power below 1.05 pu, then more and more, up to 48 % of the
    inverter size (power factor 0.9) at 1.09 pu."""
    return np.clip((v_pu - 1.05) / (1.09 - 1.05), 0, 1) * 0.48


def main():
    print("Scenario 3: solutions")
    load, pv = c.street_profiles("summer", pv_kwp=PV_KWP)
    net = lambda: grid.build_network(c.N_HOMES)

    results, extra = {}, {}
    results["1. Do nothing"] = grid.run_day(net(), load, pv)

    b_load, b_pv = devices.homes_with_batteries(load, pv, BATTERY_KWH, BATTERY_KW)
    results[f"2. Home batteries ({BATTERY_KWH:.0f} kWh)"] = grid.run_day(net(), b_load, b_pv)

    s_load, s_pv = devices.homes_with_smart_batteries(load, pv, BATTERY_KWH, BATTERY_KW)
    results[f"3. Smart batteries ({BATTERY_KWH:.0f} kWh)"] = grid.run_day(net(), s_load, s_pv)

    results["4. Volt/VAr control"] = grid.run_day(net(), load, pv, pv_q_controller=volt_var)

    lim_pv, lost = devices.export_limit(load, pv, EXPORT_LIMIT_KW)
    name = f"5. Export limit ({EXPORT_LIMIT_KW:.0f} kW)"
    results[name] = grid.run_day(net(), load, lim_pv)
    extra[name] = lost

    rows = []
    for name, df in results.items():
        s = grid.summary(df)
        s["solar_thrown_away_kwh"] = round(extra.get(name, 0.0), 1)
        s["exported_kwh"] = round(float(-df.transformer_kw.clip(upper=0).sum()), 1)
        rows.append({"solution": name, **s})
        df.round(3).to_csv(c.RESULTS / f"03_{name[:2].strip('. ')}_hourly.csv")
    table = pd.DataFrame(rows).set_index("solution")
    table.to_csv(c.RESULTS / "03_solutions_summary.csv")
    print(table[["max_voltage_V", "voltage_ok", "max_export_kw", "solar_thrown_away_kwh",
                 "losses_kwh"]].to_string())

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    styles = ["-", "--", "-", "-.", ":"]
    colors = [c.LGREY, c.GREY, c.DARK, c.G2, c.G1]
    for (name, df), st, col in zip(results.items(), styles, colors):
        axes[0].plot(df.index, df.v_max_pu * 230, st, color=col, lw=2.2, label=name)
        axes[1].plot(df.index, df.transformer_kw, st, color=col, lw=2.2, label=name)
    c.voltage_axes(axes[0], "Highest voltage on the street")
    axes[0].set_ylim(200, 265)
    axes[0].legend(fontsize=8, loc="lower center")
    axes[1].axhline(0, color="grey", lw=1)
    axes[1].set_title("Power through the transformer (negative = reverse flow)")
    axes[1].set_xlabel("Hour of the day")
    axes[1].set_ylabel("Power (kW)")
    axes[1].set_xticks(range(0, 24, 2))
    axes[1].grid(alpha=0.3)
    fig.suptitle(f"12 homes x {PV_KWP:.0f} kWp: comparing solutions")
    c.save(fig, "03_solutions.png")


if __name__ == "__main__":
    main()
