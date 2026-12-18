# Data

Created by `python src/fetch_porto_data.py`. If these files are deleted, the
scenarios fall back to synthetic curves.

| File | What | Source |
|---|---|---|
| `porto_pv_hourly.csv` | Hourly output of 1 kWp of solar panels in Porto (41.15 N, 8.61 W), 30° tilt facing south, 14 % losses, year 2023. Local time. | [PVGIS](https://re.jrc.ec.europa.eu/pvg_tools/en/), © European Union, JRC |
| `porto_load_hourly.csv` | Hourly electricity consumption of postal code 4250 (Porto), Nov 2022 to Sep 2023, kWh. Local time. | [E-Redes Open Data](https://e-redes.opendatasoft.com/explore/dataset/consumos_horario_codigo_postal/), consumption per postal code |

Note: the E-Redes values are the **sum of all customers** in the postal code
(homes, but also shops and services). We only use the *shape* of the curve and
scale it to a typical home (2,900 kWh per year).
