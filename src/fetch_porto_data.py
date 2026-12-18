"""
Download real data for Porto into the data/ folder.

  - Solar: hourly production of 1 kWp of panels in Porto, from PVGIS
    (European Commission, Joint Research Centre). Free, no account needed.
  - Consumption: hourly electricity consumption of postal code 4250 (Porto,
    Ramalde / Paranhos area), from E-Redes open data. Of all Porto postal
    codes, 4250 is the one whose daily shape looks most residential
    (evening peak at least as high as midday).

Once the files exist, every scenario uses them automatically instead of the
synthetic curves.

Run:  python src/fetch_porto_data.py
"""

import json
import urllib.parse
import urllib.request

import pandas as pd

from profiles import DATA_DIR, LOAD_FILE, PV_FILE

PORTO_LAT, PORTO_LON = 41.15, -8.61
YEAR = 2023

PVGIS_URL = (
    "https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?"
    f"lat={PORTO_LAT}&lon={PORTO_LON}&startyear={YEAR}&endyear={YEAR}"
    "&pvcalculation=1&peakpower=1&loss=14&angle=30&aspect=0&outputformat=json"
)


def fetch_pvgis():
    print("Downloading solar data for Porto from PVGIS...")
    with urllib.request.urlopen(PVGIS_URL, timeout=60) as r:
        data = json.load(r)
    df = pd.DataFrame(data["outputs"]["hourly"])
    # PVGIS time is UTC, like "20230101:0010" -> convert to Portuguese time
    t = pd.to_datetime(df["time"], format="%Y%m%d:%H%M", utc=True)
    df["time"] = t.dt.floor("h").dt.tz_convert("Europe/Lisbon").dt.tz_localize(None)
    df["pv_kw_per_kwp"] = df["P"] / 1000  # W for 1 kWp -> kW per kWp
    out = df[["time", "pv_kw_per_kwp"]].groupby("time", as_index=False).mean()
    DATA_DIR.mkdir(exist_ok=True)
    out.to_csv(PV_FILE, index=False)
    print(f"  saved {PV_FILE.name}: {len(out)} hours, "
          f"{out.pv_kw_per_kwp.sum():.0f} kWh per kWp in {YEAR}")


EREDES_URL = (
    "https://e-redes.opendatasoft.com/api/explore/v2.1/catalog/datasets/"
    "consumos_horario_codigo_postal/exports/csv"
)
POSTAL_CODE = "4250"


def fetch_eredes():
    print(f"Downloading hourly consumption of postal code {POSTAL_CODE} from E-Redes...")
    query = urllib.parse.urlencode({
        "select": "dt_consumo,hr_consumo,consumo",
        "where": f"codigo_postal='{POSTAL_CODE}'",
        "delimiter": ",",
    })
    df = pd.read_csv(f"{EREDES_URL}?{query}")
    # dt_consumo + hr_consumo are already in Portuguese local time
    day = pd.to_datetime(df["dt_consumo"].str[:10])
    df["time"] = day + pd.to_timedelta(df["hr_consumo"].str[:2].astype(int), unit="h")
    out = (df.rename(columns={"consumo": "load"})[["time", "load"]]
             .groupby("time", as_index=False).sum().sort_values("time"))
    out.to_csv(LOAD_FILE, index=False)
    print(f"  saved {LOAD_FILE.name}: {len(out)} hours, "
          f"from {out.time.min():%Y-%m-%d} to {out.time.max():%Y-%m-%d}")


if __name__ == "__main__":
    fetch_pvgis()
    fetch_eredes()
