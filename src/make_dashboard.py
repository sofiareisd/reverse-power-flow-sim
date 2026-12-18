"""
Build the interactive dashboard (dashboard.html).

Python does all the engineering: it runs the power-flow simulations with
pandapower and stores every result in a JSON block inside the HTML page.
The page then draws the charts with Plotly.js. Everything is in one file,
so it works offline and can be published with GitHub Pages.

Run:  python src/run_all.py           (scenario results, ~2 min)
      python src/make_dashboard.py    (~1 min)
"""

import json
from pathlib import Path

import numpy as np
import pandapower as pp
import pandas as pd
from plotly.offline import get_plotlyjs

import common as c
import devices
import grid
import profiles

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dashboard.html"
TEMPLATE = Path(__file__).resolve().parent / "dashboard_template.html"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
V_BASE = 230.0
PV_SIZES = [6, 8, 10, 12]          # kWp per household, selectable in the Overview


def r(x, n=3):
    """Round numpy arrays / floats for a compact JSON."""
    return np.round(np.asarray(x, dtype=float), n).tolist()


def simulate_detailed(load, pv):
    """24 h power flow, keeping the voltage of every bus and the loading of
    every cable segment (needed for the single-line diagram)."""
    net = grid.build_network(c.N_HOMES)
    lv = net.bus.index[net.bus.name == "Transformer LV"][0]
    buses = [lv] + list(grid.home_buses(net))
    sg = [pp.create_sgen(net, b, p_mw=0.0, type="PV") for b in grid.home_buses(net)]
    out = {k: [] for k in ["v", "line", "p_trafo", "q_trafo", "trafo_load", "losses"]}
    for h in range(24):
        net.load["p_mw"] = load[h] / 1000
        net.load["q_mvar"] = load[h] / 1000 * 0.2
        net.sgen.loc[sg, "p_mw"] = pv[h] / 1000
        pp.runpp(net, numba=False)
        out["v"].append(r(net.res_bus.vm_pu.loc[buses], 4))
        out["line"].append(r(net.res_line.loading_percent, 1))
        out["p_trafo"].append(round(-net.res_trafo.p_lv_mw.iloc[0] * 1000, 2))
        out["q_trafo"].append(round(-net.res_trafo.q_lv_mvar.iloc[0] * 1000, 2))
        out["trafo_load"].append(round(net.res_trafo.loading_percent.iloc[0], 1))
        out["losses"].append(round((net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum()) * 1000, 3))
    return out


def month_block(m, kwp=c.PV_KWP):
    load, pv = c.street_profiles(m, pv_kwp=kwp)
    d = simulate_detailed(load, pv)
    p = np.array(d["p_trafo"])
    v = np.array(d["v"])
    pv_t, load_t = pv.sum(axis=1), load.sum(axis=1)
    self_cons = np.minimum(pv, load).sum()           # each home uses its own PV first
    community = np.minimum(pv_t, load_t).sum()       # surplus used by neighbours
    d.update({
        "month": MONTHS[m - 1],
        "load": r(load_t, 2), "pv": r(pv_t, 2),
        "kpi": {
            "reverse_h": int((p < 0).sum()),
            "p_export_max": round(float(-p.min()), 1) if (p < 0).any() else 0.0,
            "v_max_pu": round(float(v.max()), 4),
            "v_min_pu": round(float(v.min()), 4),
            "trafo_load_max": round(float(max(d["trafo_load"])), 1),
            "line_load_max": round(float(np.max(d["line"])), 1),
            "e_pv": round(float(pv.sum()), 1), "e_load": round(float(load.sum()), 1),
            "e_export": round(float(-p.clip(max=0).sum()), 1),
            "e_import": round(float(p.clip(min=0).sum()), 1),
            "e_self": round(float(self_cons), 1), "e_shared": round(float(community - self_cons), 1),
            "losses": round(float(sum(d["losses"])), 1),
            "worst_hour": int(v.max(axis=1).argmax()),
        },
    })
    return d


def ev_block():
    shares = [0, 3, 6, 9, 12]
    out = {"shares": shares, "cases": {}}
    for season in ["summer", "winter"]:
        load, pv = c.street_profiles(season)
        for n in shares:
            homes = np.round(np.linspace(0, c.N_HOMES - 1, n)).astype(int) if n else []
            for mode, kw, start in [("uncoordinated", 7.4, 19), ("pv_aligned", 2.0, 10)]:
                ev = devices.electric_cars(c.N_HOMES, homes, 12.0, kw, start)
                df = grid.run_day(grid.build_network(c.N_HOMES), load + ev, pv)
                out["cases"][f"{season}|{n}|{mode}"] = {
                    "v_min": r(df.v_min_pu, 4), "v_max": r(df.v_max_pu, 4),
                    "line": r(df.max_cable_loading_pct, 1), "trafo": r(df.transformer_loading_pct, 1),
                    "p": r(df.transformer_kw, 2), "ev_kw": r(ev.sum(axis=1), 1)}
    return out


def table_block(csv):
    df = pd.read_csv(c.RESULTS / csv)
    return json.loads(df.to_json(orient="records"))


def main():
    print("Building dashboard...  data:", profiles.data_source())
    scen = {str(k): [month_block(m, k) for m in range(1, 13)] for k in PV_SIZES}
    print(f"  {12 * len(PV_SIZES)} representative days simulated (12 months x {len(PV_SIZES)} PV sizes)")
    data = {
        "meta": {"n_homes": c.N_HOMES, "pv_kwp": c.PV_KWP, "v_base": V_BASE,
                 "cable": grid.CABLE_TYPE, "trafo": grid.TRANSFORMER,
                 "dist_m": round(grid.DISTANCE_BETWEEN_HOMES_KM * 1000),
                 "v_mv_pu": grid.MV_VOLTAGE_PU, "source": profiles.data_source()},
        "pv_sizes": PV_SIZES,
        "scen": scen,
        "hosting": table_block("02_hosting_capacity.csv"),
        "mitigation": {
            "summary": table_block("03_solutions_summary.csv"),
            "hourly": [table_block(f"03_{i}_hourly.csv") for i in range(1, 6)]},
        "ev": ev_block(),
        "community": {
            "summary": table_block("05_energy_community.csv"),
            "hourly": [table_block(f"05_{i}_hourly.csv") for i in range(1, 5)]},
    }
    print("  EV cases simulated")
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("/*PLOTLY_JS*/", get_plotlyjs())
    page = page.replace("/*DATA_JSON*/", "const DATA = " + json.dumps(data, separators=(",", ":")) + ";")
    OUT.write_text(page, encoding="utf-8")
    print(f"  saved {OUT.name} ({OUT.stat().st_size / 1e6:.1f} MB). Open it in your browser.")


if __name__ == "__main__":
    main()
