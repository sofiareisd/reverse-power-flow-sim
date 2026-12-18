# Reverse Power Flow Simulator

Quasi-static time-series analysis of reverse power flow and voltage rise in a residential low-voltage (LV) feeder in **Porto, Portugal**, with high rooftop PV penetration. The project quantifies the PV hosting capacity of the feeder and compares mitigation options: battery energy storage (BESS), reactive power control Q(U), active power curtailment, PV-aligned EV charging and shared community storage.

**Interactive dashboard:** [`dashboard.html`](dashboard.html) (download and open in a browser). Live version: *add your GitHub Pages link here*.

## Contents

- [Background](#background)
- [Network model and data](#network-model-and-data)
- [Results](#results)
- [Conclusions](#conclusions)
- [Interactive dashboard](#interactive-dashboard)
- [How to run](#how-to-run)
- [Validation with PowerWorld](#validation-with-powerworld)
- [Assumptions and limitations](#assumptions-and-limitations)
- [Project structure](#project-structure)
- [Author, license and data sources](#author-license-and-data-sources)

## Background

LV distribution networks were designed for unidirectional power flow, from the MV network through the MV/LV secondary substation to the consumers. With high PV penetration, local generation exceeds local demand around midday and the surplus flows upstream through the LV cables and the transformer into the MV network (**reverse power flow**).

The main consequence is a **voltage rise** along the feeder, approximately ΔU ≈ (R·P + X·Q) / U, which accumulates towards the feeder end. When the voltage exceeds the EN 50160 limit of **1.10 pu (253 V)**, PV inverters trip and customer equipment is stressed. Reverse power flow also changes the thermal loading of cables and transformers and the assumptions behind protection settings.

## Network model and data

```
 MV network (20 kV, 1.02 pu)
      │
 [MV/LV transformer 250 kVA, 20/0.4 kV, uk = 6 %]
      │
 LV busbar ──●──────●──────●── ... ──●   NAYY 4x50 SE, 12 × 40 m
             B1     B2     B3        B12  (one prosumer per bus: load + rooftop PV)
```

| Item | Value |
|---|---|
| Solver | pandapower AC power flow (Newton-Raphson), balanced positive-sequence model, 24 hourly snapshots per scenario |
| Feeder | 12 buses, 40 m segments of NAYY 4x50 SE (R' = 0.642 Ω/km, X' = 0.083 Ω/km, I<sub>r</sub> = 142 A) |
| Loads | Constant PQ, Q = 0.2·P; 2,900 kWh/year per household, ±30 % scaling and ±1 h shift for diversity |
| PV | Unity power factor; 6 kWp per household in the base case |
| Solar data | [PVGIS](https://re.jrc.ec.europa.eu/pvg_tools/en/) hourly output of 1 kWp in Porto (41.15° N, 8.61° W), 30° tilt, south, 14 % losses, 2023. The clear-sky day of each month (maximum daily yield) is the representative day |
| Load data | [E-Redes Open Data](https://e-redes.opendatasoft.com/), hourly consumption of postal code 4250 (Porto), Nov 2022 to Sep 2023 (October interpolated); normalised shape |
| Limits | EN 50160: 0.90 ≤ U ≤ 1.10 pu; cable loading ≤ 100 % I<sub>r</sub>; transformer loading ≤ 100 % S<sub>n</sub> |

## Results

### 1. Reverse power flow in the base case
`src/01_base_day.py` · 12 × 6 kWp

![Power flow](results/01_power_flow.png)

| Indicator (clear-sky July day) | Value |
|---|---|
| Reverse power flow duration | 12 h/day (08:00 to 19:00) |
| Peak reverse power at the transformer | 52.2 kW |
| Energy exported to MV | 400 kWh/day |
| U<sub>max</sub> (feeder end) | 1.075 pu (247.3 V) |
| Maximum transformer loading | 20.4 % |

Reverse power flow occurs in every month (8 h/day in December, 12 h/day from April to August), with the highest peak in May (56.3 kW, U<sub>max</sub> = 1.080 pu).

![Voltage](results/01_voltage.png)

### 2. PV hosting capacity
`src/02_hosting_capacity.py` · 0 to 12 PV systems × 2 to 12 kWp, two cable sections

![Hosting capacity](results/02_hosting_capacity.png)

| Cable | Hosting capacity | U<sub>max</sub> worst case (12 × 12 kWp) |
|---|---|---|
| NAYY 4x50 SE | ≈ 100 kWp (≈ 8.3 kWp per household) | 260.0 V (1.130 pu) |
| NAYY 4x150 SE | ≥ 144 kWp (no violation in the tested range) | 244.1 V (1.061 pu) |

The binding constraint is **overvoltage**: at the hosting limit, cable loading is still ≈ 73 % and transformer loading below 40 %. With R/X ≈ 7.7, the voltage rise is dominated by the resistive term, so increasing the conductor cross-section is very effective (but involves civil works).

### 3. Voltage mitigation strategies
`src/03_solutions.py` · 12 × 10 kWp (U<sub>max</sub> = 1.113 pu without mitigation)

![Solutions](results/03_solutions.png)

| Strategy | U<sub>max</sub> (pu) | U<sub>max</sub> (V) | Compliant | Peak export (kW) | PV curtailed (kWh/day) | Losses (kWh/day) |
|---|---|---|---|---|---|---|
| No mitigation | 1.113 | 255.9 | No | 87.7 | 0 | 55.5 |
| Rule-based BESS (10 kWh / 5 kW) | 1.113 | 255.9 | No | 87.7 | 0 | 50.6 |
| Forecast-based BESS (10 kWh / 5 kW) | 1.084 | 249.4 | Yes | 61.6 | 0 | 43.5 |
| Q(U) control, EN 50549-1 type | 1.101 | 253.2 | No (marginal) | 86.7 | 0 | 60.4 |
| Export limit, 50 % of P<sub>n</sub> | 1.081 | 248.7 | Yes | 57.7 | 151.3 | 41.4 |

- **Rule-based BESS** charges with the first PV surplus and reaches full state of charge before the PV peak, so it has no effect on U<sub>max</sub>.
- **Forecast-based BESS** (peak shaving above a threshold derived from the day-ahead PV profile) keeps the feeder compliant without curtailment.
- **Q(U) control** (Q = 0 below 1.05 pu, linear to cos φ = 0.90 underexcited at 1.09 pu) is limited by the high R/X ratio of LV cables and increases losses.
- **Export limitation** is effective but curtails ≈ 20 % of the daily PV yield.

### 4. EV charging
`src/04_electric_cars.py` · 0 to 12 EVs, 12 kWh/day each

![Electric cars](results/04_electric_cars.png)

| Case (winter, 12 EVs) | U<sub>min</sub> | Max cable loading |
|---|---|---|
| Uncoordinated, 7.4 kW from 19:00 | 0.898 pu (206.6 V) | 105.8 % |
| PV-aligned, 2 kW from 10:00 to 16:00 | 1.013 pu | 24.0 % |

Uncoordinated charging coincides with the evening residential peak and causes undervoltage and thermal overload of the first cable segment at full penetration. PV-aligned charging shifts demand into the reverse-flow window, absorbs local PV surplus and reduces both U<sub>max</sub> and cable loading.

### 5. Energy community storage
`src/05_energy_community.py` · 12 × 10 kWp, 60 kWh of storage in total (collective self-consumption, Decreto-Lei 15/2022)

![Energy community](results/05_energy_community.png)

| Configuration | U<sub>max</sub> (pu) | Compliant | Self-sufficiency | Losses (kWh/day) |
|---|---|---|---|---|
| No storage | 1.113 | No | 64.0 % | 55.5 |
| Distributed BESS, 12 × 5 kWh | 1.095 | Yes | 79.1 % | 49.1 |
| Community BESS at the LV busbar | 1.112 | No | 79.1 % | 55.0 |
| Community BESS at the feeder end | 1.095 | Yes | 79.1 % | 47.1 |

All storage configurations provide the same energy benefit, but the network impact depends on the **point of connection**: a BESS at the secondary substation busbar only relieves the transformer, while at the feeder end it absorbs the surplus where the voltage rise accumulates.

## Conclusions

1. **Reverse power flow is the normal operating condition** of a PV-rich LV feeder in Porto, not an exception: with 6 kWp per household it occurs 8 to 12 h/day all year round.
2. **Overvoltage, not thermal loading, limits PV integration.** The 4x50 mm² feeder reaches 1.10 pu at ≈ 100 kWp while cables and transformer are far from their ratings.
3. **Control strategy matters more than equipment.** The same battery is ineffective with a rule-based strategy and effective with forecast-based peak shaving. Q(U) control has limited effect in LV networks because of their high R/X ratio, and export limitation wastes ≈ 20 % of the PV yield.
4. **EVs are the opposite problem and part of the solution.** Uncoordinated evening charging leads to undervoltage and cable overload; PV-aligned charging uses the local surplus and relieves the network.
5. **Location of shared storage is decisive.** A community battery only mitigates voltage rise when connected towards the feeder end.

## Interactive dashboard

[`dashboard.html`](dashboard.html) is a single, self-contained page (works offline):

- **About the project**: problem statement, how to use the dashboard, feeder schematic and summary of the tests.
- **Overview**: bus compliance status, KPIs, transformer active power, daily energy balance, single-line diagram with bus voltages and segment loading (hour slider), voltage envelope and seasonal view. Selectors for the representative day of each month and the PV size per household (6, 8, 10, 12 kWp).
- **Hosting capacity**, **Voltage mitigation**, **EV charging**, **Energy community** and **Methodology** pages.

All values are computed in Python (`src/make_dashboard.py`) and embedded in the page; charts are rendered with Plotly.js using `src/dashboard_template.html`.

## How to run

Requires Python 3.10 or newer.

```bash
git clone https://github.com/sofiareisd/reverse-power-flow-sim.git
cd reverse-power-flow-sim
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/fetch_porto_data.py     # optional: data is already in data/
python src/run_all.py              # scenarios 1-5, figures and tables in results/ (~2 min)
python src/make_dashboard.py       # builds dashboard.html (~1-2 min)
```

Main parameters: `src/common.py` (number of households, PV size), `src/grid.py` (cable type, segment length, transformer, MV voltage) and the top of each scenario script (battery size, export limit, EV charging power).

## Validation with PowerWorld

[`docs/powerworld_validation.md`](docs/powerworld_validation.md) contains the network data (per unit on a 1 MVA base) and the loads for the critical snapshot (14:00, clear-sky July day) to rebuild the feeder in PowerWorld Simulator, together with the pandapower bus voltages for comparison.

## Assumptions and limitations

- **Balanced three-phase model.** Single-phase connections and neutral-point shift are not represented; real overvoltages are likely higher and the hosting capacity lower.
- **Hourly resolution.** Sub-hourly PV variability (cloud transients) and short load peaks are not captured.
- **Aggregated load data.** The postal-code profile includes non-residential customers and is smoothed by aggregation; individual evening peaks (relevant for the EV analysis) are underestimated. Official ERSE residential load profiles or stochastic household models would improve this.
- **Representative days.** Clear-sky days are used (worst case for overvoltage), not a full-year simulation.
- **No on-load tap changer** at the secondary substation; fixed MV voltage of 1.02 pu.

## Project structure

```
reverse-power-flow-sim/
├── src/
│   ├── grid.py                 # network model and 24 h power-flow engine
│   ├── profiles.py             # PV and load profiles (real data or synthetic fallback)
│   ├── devices.py              # BESS, export limitation, EV charging models
│   ├── common.py               # shared settings and plot style
│   ├── 01_base_day.py          # reverse power flow, base case
│   ├── 02_hosting_capacity.py  # hosting capacity
│   ├── 03_solutions.py         # voltage mitigation strategies
│   ├── 04_electric_cars.py     # EV charging impact
│   ├── 05_energy_community.py  # community vs distributed storage
│   ├── run_all.py              # runs scenarios 1-5
│   ├── fetch_porto_data.py     # downloads PVGIS and E-Redes data
│   ├── make_dashboard.py       # simulations for the dashboard and HTML build
│   └── dashboard_template.html # dashboard layout and charts
├── data/                       # Porto PV and load data
├── docs/                       # PowerWorld validation data
├── results/                    # figures and CSV tables
├── dashboard.html              # interactive dashboard
├── requirements.txt
├── LICENSE
└── README.md
```

## Author, license and data sources

**Author:** Sofia Reis Domingues

**License:** code released under the [MIT License](LICENSE).

**Data:**
- Solar irradiation and PV output: PVGIS © European Union, Joint Research Centre.
- Electricity consumption: E-Redes Open Data, *Consumos horários por código postal*.
