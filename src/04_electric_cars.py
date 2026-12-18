"""
Scenario 4 - Electric cars
==========================
Solar pushes the voltage UP at midday. Electric cars charging when people
get home pull it DOWN in the evening. What happens as more neighbours buy
an electric car?

  - "Dumb" charging : plug in at 19h, charge at 7.4 kW until full
  - "Smart" charging: the car charges at midday from the street's own solar
                      (e.g. on weekends or for people working from home)

Run:  python src/04_electric_cars.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c
import devices
import grid

CAR_ENERGY_KWH = 12.0    # about 80 km of driving per day
SHARES = [0, 3, 6, 9, 12]  # number of homes with an electric car


def main():
    print("Scenario 4: electric cars")
    rows, hourly = [], {}
    for season in ["summer", "winter"]:
        load, pv = c.street_profiles(season)
        for n_ev in SHARES:
            homes = np.round(np.linspace(0, c.N_HOMES - 1, n_ev)).astype(int) if n_ev else []
            for mode, kw, start in [("dumb (19h, 7.4 kW)", 7.4, 19), ("smart (10h-16h, 2 kW)", 2.0, 10)]:
                if n_ev == 0 and mode.startswith("smart"):
                    continue
                ev = devices.electric_cars(c.N_HOMES, homes, CAR_ENERGY_KWH, kw, start)
                df = grid.run_day(grid.build_network(c.N_HOMES), load + ev, pv)
                s = grid.summary(df)
                rows.append({"season": season, "cars": n_ev,
                             "charging": "none" if n_ev == 0 else mode, **s})
                hourly[(season, n_ev, mode)] = df
    res = pd.DataFrame(rows)
    res.to_csv(c.RESULTS / "04_electric_cars.csv", index=False)
    print(res[["season", "cars", "charging", "min_voltage_V", "max_voltage_V",
               "max_cable_loading_pct", "voltage_ok"]].to_string(index=False))

    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    for ax, season in zip(axes, ["summer", "winter"]):
        ax.plot(hourly[(season, 0, "dumb (19h, 7.4 kW)")].v_min_pu * 230, color=c.LGREY,
                lw=2, label="No cars")
        ax.plot(hourly[(season, 12, "dumb (19h, 7.4 kW)")].v_min_pu * 230, color=c.GREY,
                lw=2.5, label="12 cars, charging at 19h")
        ax.plot(hourly[(season, 12, "smart (10h-16h, 2 kW)")].v_min_pu * 230, color=c.G1,
                lw=2.5, label="12 cars, charging at midday")
        ax.plot(hourly[(season, 12, "smart (10h-16h, 2 kW)")].v_max_pu * 230, color=c.G1,
                lw=1.2, ls=":", label="(highest voltage, midday charging)")
        c.voltage_axes(ax, f"{season.capitalize()}: lowest voltage on the street")
        ax.set_ylim(195, 260)
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("Electric cars: evening charging pulls the voltage down")
    c.save(fig, "04_electric_cars.png")


if __name__ == "__main__":
    main()
