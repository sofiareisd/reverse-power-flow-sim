"""
The neighbourhood grid and the 24-hour simulation engine.

Every scenario script (01_..., 02_..., ...) uses these two functions:
    build_network(...)  -> creates the street
    run_day(net, ...)   -> solves the grid for each hour and returns a table
"""

import numpy as np
import pandapower as pp
import pandas as pd

# Typical values for a street in a Portuguese city
TRANSFORMER = "0.25 MVA 20/0.4 kV"
CABLE_TYPE = "NAYY 4x50 SE"
DISTANCE_BETWEEN_HOMES_KM = 0.04     # 40 m between homes
MV_VOLTAGE_PU = 1.02                 # operators keep MV a bit above nominal
V_MAX_PU = 1.10                      # +10 % (253 V) upper limit, EN 50160
V_MIN_PU = 0.90                      # -10 % (207 V) lower limit
NOMINAL_V = 230                      # phase-to-neutral volts


def build_network(n_homes=12, cable_type=CABLE_TYPE,
                  distance_km=DISTANCE_BETWEEN_HOMES_KM):
    """MV grid -> transformer -> one street with n_homes in a row."""
    net = pp.create_empty_network(name="Porto LV street")
    mv = pp.create_bus(net, vn_kv=20.0, name="MV grid")
    lv = pp.create_bus(net, vn_kv=0.4, name="Transformer LV")
    pp.create_ext_grid(net, mv, vm_pu=MV_VOLTAGE_PU)
    pp.create_transformer(net, mv, lv, std_type=TRANSFORMER, name="Transformer")

    prev = lv
    for i in range(1, n_homes + 1):
        bus = pp.create_bus(net, vn_kv=0.4, name=f"Home {i}")
        pp.create_line(net, prev, bus, length_km=distance_km,
                       std_type=cable_type, name=f"Cable {i}")
        pp.create_load(net, bus, p_mw=0.0, name=f"Home {i}")
        prev = bus
    return net


def home_buses(net):
    return net.bus.index[net.bus.name.str.startswith("Home")].to_numpy()


def run_day(net, load_kw, pv_kw, pv_q_controller=None, extra_kw=None):
    """Solve the grid for 24 hours.

    load_kw  : array (24, n_homes) consumption of each home, kW
    pv_kw    : array (24, n_homes) solar *injected* by each home, kW
               (already after batteries / curtailment)
    pv_q_controller : optional function(voltage_pu) -> fraction of PV size
               used as reactive power (Volt/VAr control)
    extra_kw : optional dict {bus_index: array(24)} for extra devices,
               positive = consumption (e.g. a community battery charging)

    Returns a DataFrame with one row per hour.
    """
    buses = home_buses(net)
    n = len(buses)
    net.sgen.drop(net.sgen.index, inplace=True)
    pv_idx = [pp.create_sgen(net, b, p_mw=0.0, type="PV") for b in buses]
    extra_idx = {}
    for b in (extra_kw or {}):
        extra_idx[b] = pp.create_load(net, b, p_mw=0.0, name="extra")
    home_loads = net.load.index[net.load.name.str.startswith("Home")]

    rows = []
    for h in range(24):
        net.load.loc[home_loads, "p_mw"] = load_kw[h] / 1000
        net.load.loc[home_loads, "q_mvar"] = load_kw[h] / 1000 * 0.2
        net.sgen.loc[pv_idx, "p_mw"] = pv_kw[h] / 1000
        net.sgen.loc[pv_idx, "q_mvar"] = 0.0
        for b, idx in extra_idx.items():
            net.load.at[idx, "p_mw"] = extra_kw[b][h] / 1000
        pp.runpp(net, numba=False)

        if pv_q_controller is not None:
            # Inverters measure their voltage and absorb reactive power.
            # A few iterations until the grid and the inverters agree.
            for _ in range(15):
                v = net.res_bus.vm_pu.loc[buses].to_numpy()
                size_mw = np.maximum(pv_kw[h], 1e-9) / 1000
                q_target = -pv_q_controller(v) * size_mw   # negative = absorb
                q_target[pv_kw[h] <= 0] = 0.0
                q_old = net.sgen.loc[pv_idx, "q_mvar"].to_numpy()
                net.sgen.loc[pv_idx, "q_mvar"] = 0.5 * q_old + 0.5 * q_target
                pp.runpp(net, numba=False)
                if np.abs(q_old - q_target).max() < 1e-6:
                    break

        v = net.res_bus.vm_pu.loc[buses]
        rows.append({
            "hour": h,
            "load_kw": load_kw[h].sum() + sum(e[h] for e in (extra_kw or {}).values()),
            "pv_kw": pv_kw[h].sum(),
            # + = power into the street (normal), - = back to the grid (reverse)
            "transformer_kw": -net.res_trafo.p_lv_mw.iloc[0] * 1000,
            "transformer_loading_pct": net.res_trafo.loading_percent.iloc[0],
            "v_max_pu": v.max(),
            "v_min_pu": v.min(),
            "v_last_home_pu": v.iloc[-1],
            "max_cable_loading_pct": net.res_line.loading_percent.max(),
            "losses_kw": (net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum()) * 1000,
            "pv_q_kvar": net.res_sgen.q_mvar.sum() * 1000,
        })
    return pd.DataFrame(rows).set_index("hour")


def summary(df):
    """A few key numbers from a run_day table."""
    rev = df.transformer_kw < 0
    return {
        "reverse_flow_hours": int(rev.sum()),
        "max_export_kw": round(float(-df.transformer_kw.min()), 1) if rev.any() else 0.0,
        "max_import_kw": round(float(df.transformer_kw.max()), 1),
        "max_voltage_V": round(float(df.v_max_pu.max() * NOMINAL_V), 1),
        "min_voltage_V": round(float(df.v_min_pu.min() * NOMINAL_V), 1),
        "max_cable_loading_pct": round(float(df.max_cable_loading_pct.max()), 1),
        "max_transformer_loading_pct": round(float(df.transformer_loading_pct.max()), 1),
        "voltage_ok": bool(df.v_max_pu.max() <= V_MAX_PU and df.v_min_pu.min() >= V_MIN_PU),
        "losses_kwh": round(float(df.losses_kw.sum()), 1),
    }
