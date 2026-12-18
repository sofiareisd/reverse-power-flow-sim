"""
Scenario 1 - A normal day on the street
=======================================
12 homes, all with 6 kWp of solar. One summer day and one winter day.
When does power flow backwards, and how high does the voltage get?

Run:  python src/01_base_day.py
"""

import matplotlib.pyplot as plt

import common as c
import grid
import profiles


def main():
    print("Scenario 1: base day  |  data:", profiles.data_source())
    fig_p, axes_p = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    fig_v, ax_v = plt.subplots(figsize=(10, 5))

    for ax, season in zip(axes_p, ["summer", "winter"]):
        load, pv = c.street_profiles(season)
        df = grid.run_day(grid.build_network(c.N_HOMES), load, pv)
        df.round(3).to_csv(c.RESULTS / f"01_base_day_{season}.csv")
        print(f"  {season}: {grid.summary(df)}")

        ax.plot(df.index, df.load_kw, color=c.COLORS["load"], lw=2, label="Consumption (all homes)")
        ax.plot(df.index, df.pv_kw, color=c.COLORS["pv"], lw=2, label="Solar production (all homes)")
        ax.plot(df.index, df.transformer_kw, color=c.COLORS["grid"], lw=2.5, label="Power through transformer")
        ax.axhline(0, color="grey", lw=1)
        ax.fill_between(df.index, df.transformer_kw, 0, where=df.transformer_kw < 0,
                        color=c.COLORS["reverse"], alpha=0.5, label="Reverse power flow")
        ax.set_title(f"{season.capitalize()} day in Porto")
        ax.set_xlabel("Hour of the day")
        ax.set_xticks(range(0, 24, 2))
        ax.grid(alpha=0.3)

        style = "-" if season == "summer" else ":"
        ax_v.plot(df.index, df.v_last_home_pu * 230, style, color=c.COLORS["volt"], lw=2.5,
                  label=f"Last home, {season}")

    axes_p[0].set_ylabel("Power (kW)")
    axes_p[0].legend(loc="upper left", fontsize=8)
    fig_p.suptitle("When does power flow backwards to the grid?")
    c.save(fig_p, "01_power_flow.png")

    c.voltage_axes(ax_v, "Voltage at the end of the street")
    ax_v.legend(loc="lower left")
    c.save(fig_v, "01_voltage.png")


if __name__ == "__main__":
    main()
