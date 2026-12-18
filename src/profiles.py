"""
Daily profiles (24 values, one per hour) for solar production and household
consumption.

If real Porto data exists in the data/ folder (created by fetch_porto_data.py)
it is used. Otherwise smooth "synthetic" curves are used, shaped for Porto
(latitude 41 N, Portuguese summer time).
"""

from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PV_FILE = DATA_DIR / "porto_pv_hourly.csv"        # from PVGIS
LOAD_FILE = DATA_DIR / "porto_load_hourly.csv"    # from E-Redes open data

HOURS = np.arange(24)


# ---------------------------------------------------------------------------
# Synthetic curves (used when there is no real data)
# ---------------------------------------------------------------------------
def _synthetic_pv(season):
    """Fraction of the panel's peak power, clear day in Porto (local time)."""
    if season == "summer":   # sunrise ~6:15, sunset ~21:05, solar noon ~13:40
        sunrise, sunset, peak = 6.3, 21.0, 0.85
    else:                    # winter: sunrise ~8:00, sunset ~17:15
        sunrise, sunset, peak = 8.0, 17.2, 0.55
    p = np.sin(np.pi * (HOURS + 0.5 - sunrise) / (sunset - sunrise))
    return peak * np.clip(p, 0, None)


def _synthetic_load(season):
    """Fraction of a home's peak consumption: night base, morning, evening."""
    base = 0.15
    morning = 0.35 * np.exp(-((HOURS - 7.5) ** 2) / 2)
    evening = 0.85 * np.exp(-((HOURS - 20.0) ** 2) / 4)
    lunch = 0.15 * np.exp(-((HOURS - 13.0) ** 2) / 1.5)
    p = base + morning + evening + lunch
    if season == "winter":
        p = p * 1.25
    return np.clip(p, 0, 1)


# ---------------------------------------------------------------------------
# Real data (if downloaded)
# ---------------------------------------------------------------------------
def _month(season):
    """'summer' -> July, 'winter' -> January, or a month number 1..12."""
    if isinstance(season, (int, np.integer)):
        return int(season)
    return 7 if season == "summer" else 1


def _real_day(file, column, season):
    """Average daily shape (24 values) of one month.
    If the month is missing in the data, average the months before and after."""
    df = pd.read_csv(file, parse_dates=["time"])
    month = _month(season)
    sel = df[df.time.dt.month == month]
    if sel.empty:
        before, after = (month - 2) % 12 + 1, month % 12 + 1
        sel = df[df.time.dt.month.isin([before, after])]
    return sel.groupby(sel.time.dt.hour)[column].mean().reindex(HOURS).to_numpy()


def solar(season="summer"):
    """Solar output per kWp installed (kW/kWp), hour by hour."""
    if PV_FILE.exists():
        # For PV we take the *sunniest* day of the month, not the average:
        # voltage problems happen on the best days.
        df = pd.read_csv(PV_FILE, parse_dates=["time"])
        df = df[df.time.dt.month == _month(season)]
        daily = df.groupby(df.time.dt.date)["pv_kw_per_kwp"].sum()
        best = daily.idxmax()
        day = df[df.time.dt.date == best]
        return day.set_index(day.time.dt.hour)["pv_kw_per_kwp"].reindex(HOURS).fillna(0).to_numpy()
    return _synthetic_pv(_synthetic_season(season))


ANNUAL_KWH = 2900  # typical Portuguese home, about 8 kWh per day


def load(season="summer", home_peak_kw=3.0):
    """Consumption of one home, in kW, hour by hour.

    Real data: the E-Redes curve is the sum of thousands of customers, so we
    keep its *shape* and scale it so that one home uses ANNUAL_KWH per year.
    Synthetic: a curve that peaks at home_peak_kw in the evening."""
    if LOAD_FILE.exists():
        df = pd.read_csv(LOAD_FILE, parse_dates=["time"])
        yearly_mean = df["load"].mean()
        shape = _real_day(LOAD_FILE, "load", season) / yearly_mean
        return shape * ANNUAL_KWH / 8760
    return _synthetic_load(_synthetic_season(season)) * home_peak_kw


def _synthetic_season(season):
    return "summer" if 4 <= _month(season) <= 9 else "winter"


def data_source():
    return {
        "solar": "PVGIS (real, Porto)" if PV_FILE.exists() else "synthetic curve",
        "load": "E-Redes open data (real, Porto)" if LOAD_FILE.exists() else "synthetic curve",
    }
