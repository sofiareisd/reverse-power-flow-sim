# Data

- `porto_pv_hourly.csv`: hourly output of 1 kWp of solar panels in Porto, 2023 (PVGIS).
- `porto_load_hourly.csv`: hourly consumption of postal code 4250 in Porto, Nov 2022 to Sep 2023 (E-Redes Open Data).

The E-Redes data is the total of the whole postal code, so only the shape of the curve is used, scaled to 2,900 kWh per year per house.

Both files can be downloaded again with `python src/fetch_porto_data.py`.
