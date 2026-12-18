"""
Simple models of devices that change how much each home takes or gives:
batteries, export limits and electric cars. All work hour by hour (kW = kWh
in one hour).
"""

import numpy as np


def battery(surplus_kw, capacity_kwh, power_kw, efficiency=0.95):
    """Rule-based battery: charge with any solar surplus, discharge to cover
    any deficit. Starts the day empty.

    surplus_kw: array(24) = solar - consumption (positive = extra solar)
    Returns battery power per hour (+ = charging, - = discharging) and the
    state of charge.
    """
    soc = 0.0
    p = np.zeros(24)
    soc_hist = np.zeros(24)
    for h in range(24):
        if surplus_kw[h] > 0:  # extra sun -> charge
            p[h] = min(surplus_kw[h], power_kw, (capacity_kwh - soc) / efficiency)
            soc += p[h] * efficiency
        else:                  # not enough sun -> discharge
            p[h] = -min(-surplus_kw[h], power_kw, soc)
            soc += p[h]
        soc_hist[h] = soc
    return p, soc_hist


def homes_with_batteries(load_kw, pv_kw, capacity_kwh=5.0, power_kw=2.5):
    """Each home has its own battery. Returns (load, pv) seen by the grid."""
    new_load = load_kw.copy()
    new_pv = pv_kw.copy()
    for i in range(load_kw.shape[1]):
        p, _ = battery(pv_kw[:, i] - load_kw[:, i], capacity_kwh, power_kw)
        # charging = extra consumption, discharging = less consumption
        new_load[:, i] = load_kw[:, i] + p
    return new_load, new_pv


def export_limit(load_kw, pv_kw, limit_kw):
    """Inverter never sends more than limit_kw to the street.
    Returns (pv actually produced, kWh thrown away)."""
    max_pv = load_kw + limit_kw
    used = np.minimum(pv_kw, max_pv)
    return used, float((pv_kw - used).sum())


def electric_cars(n_homes, homes_with_ev, energy_kwh=10.0, power_kw=7.4,
                  start_hour=19):
    """Each car arrives at start_hour and charges energy_kwh at power_kw."""
    ev = np.zeros((24, n_homes))
    for i in homes_with_ev:
        remaining = energy_kwh
        h = start_hour
        while remaining > 1e-9:
            e = min(power_kw, remaining)
            ev[h % 24, i] += e
            remaining -= e
            h += 1
    return ev


def smart_battery(surplus_kw, capacity_kwh, power_kw, efficiency=0.95):
    """'Smart' battery that knows the solar forecast: it waits and only
    stores the *top* of the solar peak (the part above a threshold), so it is
    still empty when the midday peak arrives. Discharges in the evening."""
    # Find the threshold so that the energy above it just fills the battery
    lo, hi = 0.0, max(surplus_kw.max(), 0.0)
    for _ in range(40):
        thr = (lo + hi) / 2
        energy = np.minimum(np.clip(surplus_kw - thr, 0, None), power_kw).sum() * efficiency
        lo, hi = (lo, thr) if energy < capacity_kwh else (thr, hi)
    thr = hi
    soc, p = 0.0, np.zeros(24)
    for h in range(24):
        if surplus_kw[h] > thr:
            p[h] = min(surplus_kw[h] - thr, power_kw, (capacity_kwh - soc) / efficiency)
            soc += p[h] * efficiency
        elif surplus_kw[h] < 0:
            p[h] = -min(-surplus_kw[h], power_kw, soc)
            soc += p[h]
    return p


def homes_with_smart_batteries(load_kw, pv_kw, capacity_kwh=5.0, power_kw=2.5):
    new_load = load_kw.copy()
    for i in range(load_kw.shape[1]):
        new_load[:, i] = load_kw[:, i] + smart_battery(
            pv_kw[:, i] - load_kw[:, i], capacity_kwh, power_kw)
    return new_load, pv_kw.copy()
