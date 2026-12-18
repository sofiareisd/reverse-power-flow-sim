# Reverse Power Flow Simulator

Simulation of a residential low-voltage feeder in Porto with rooftop solar panels. The goal is to see when power flows backwards through the transformer (from the houses to the MV grid), how much the voltage rises along the street, and what can be done about it.

The simulation is done in Python with pandapower. Solar data comes from PVGIS and consumption data from E-Redes Open Data.

Interactive dashboard: [dashboard.html](dashboard.html) (download and open in a browser).
Live version: https://sofiareisd.github.io/reverse-power-flow-sim/dashboard.html

## The network

12 houses connected along one LV cable (NAYY 4x50, 40 m between houses), fed by a 250 kVA 20/0.4 kV transformer. Each house has its own consumption profile and, in the base case, 6 kWp of solar panels.

Each scenario simulates one day with 24 hourly power flows. Voltages are checked against the EN 50160 limits (207 V to 253 V, or 0.90 to 1.10 pu).

## Results

### 1. Base case

![Power flow](results/01_power_flow.png)

On a sunny July day, power flows back to the MV grid for 12 hours (8:00 to 19:00), with a peak of 52 kW. The last house reaches 247 V, still below the 253 V limit. Even in December there are 8 hours of reverse flow.

![Voltage](results/01_voltage.png)

### 2. Hosting capacity

![Hosting capacity](results/02_hosting_capacity.png)

How much solar fits before the voltage goes over 253 V. With the original cable (4x50) the limit is about 100 kWp in total (around 8 kWp per house). With a thicker cable (4x150) there are no problems even at 12 kWp per house. The limiting factor is always the voltage, not the cable or transformer loading.

### 3. Solutions for overvoltage

![Solutions](results/03_solutions.png)

With 10 kWp per house the voltage reaches 256 V. I compared four solutions:

| Solution | Max voltage | Within limits? |
|---|---|---|
| None | 256 V | No |
| Battery, simple control | 256 V | No |
| Battery, forecast-based control | 249 V | Yes |
| Reactive power control Q(U) | 253 V | Borderline |
| Export limit (50 % of PV power) | 249 V | Yes, but loses 20 % of the solar energy |

The simple battery fills up in the morning, before the solar peak, so it does nothing when it is actually needed. The same battery with a smarter schedule solves the problem.

### 4. Electric cars

![Electric cars](results/04_electric_cars.png)

In winter, if all 12 houses charge their car at 19:00 with 7.4 kW, the voltage drops below 207 V and the first cable section is overloaded (106 %). If they charge slowly during the day (2 kW, 10:00 to 16:00), there are no problems and the cars use the local solar surplus.

### 5. Energy community

![Energy community](results/05_energy_community.png)

Same total battery capacity (60 kWh), placed in different ways. Self-sufficiency of the street goes from 64 % to 79 % in all cases, but the voltage only stays within limits if the batteries are in the houses or the shared battery is at the end of the street. A shared battery next to the transformer does not help the voltage.

## Conclusions

- Reverse power flow happens every day of the year with 6 kWp per house.
- Voltage is the first limit to be reached, long before the cable or transformer are full.
- How a battery is controlled matters as much as its size.
- Electric cars can cause problems in the evening but help if charged during the day.
- A shared battery only helps the voltage if it is placed at the end of the feeder.

## Dashboard

The dashboard has a page for each scenario, plus an overview where you can choose the month and the PV size per house and see the voltage along the street hour by hour. Everything is in a single HTML file, so it also works offline.

## How to run

```
pip install -r requirements.txt
python src/run_all.py
python src/make_dashboard.py
```

`run_all.py` creates the figures and tables in `results/`, and `make_dashboard.py` creates `dashboard.html`. The data is already in `data/`, but it can be downloaded again with `python src/fetch_porto_data.py`.

## Validation with PowerWorld

The network data needed to rebuild the 14:00 case in PowerWorld is in [docs/powerworld_validation.md](docs/powerworld_validation.md).

## Limitations

- Balanced three-phase model. Real houses are often single-phase, which would make the voltage problems worse.
- Hourly time steps, so fast changes from clouds are not captured.
- The consumption profile is from a whole postal code, so it is smoother than a real house.
- Only sunny days are simulated (worst case), not the whole year.

## Folders

- `src/`: Python code
- `data/`: Porto solar and consumption data
- `results/`: figures and tables
- `docs/`: PowerWorld data

## Author

Sofia Reis Domingues

License: MIT. Data: PVGIS © European Union, JRC; E-Redes Open Data.
