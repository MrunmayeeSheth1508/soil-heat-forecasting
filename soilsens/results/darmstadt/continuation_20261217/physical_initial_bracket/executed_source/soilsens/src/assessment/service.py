"""
assessment/service.py - forecast-informed whole-horizon ampacity assessment on the radial reference installation.

Pipeline: forecast (or declared/observed series) -> adapter -> radial transient model (thermal-only; local moisture is the
declared scenario) -> guarded whole-horizon constant-current search -> independent verification -> saved run.
Scope stated in every result: thermal-only radial model of a single PG&E reference cable in a 4 in duct; background moisture
is not used by any local cell; no moisture-transport output.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

PHYS = Path(__file__).resolve().parents[3] / "proposal" / "code" / "07_local_ground_model"
if str(PHYS) not in sys.path:
    sys.path.insert(0, str(PHYS))
import radial_thermal_solver as R      # noqa: E402
import make_examples as MX             # noqa: E402

from ..forecasting.inference import forecast_issue                  # noqa: E402
from ..physics.adapter import background_series, MODE_LABEL, PRE_H  # noqa: E402

RUNS = Path(__file__).resolve().parents[2] / "results" / "runs"
DB = RUNS / "registry.sqlite"
HORIZON_H = 72

INSTALLATIONS = {
    "PGE_ref_30in": dict(label="PG&E reference single cable, 4 in Sch 40 PVC duct, 30 in cover, circle-equivalent backfill",
                         solver="radial_single_cable", builder=MX.pge_example),
}


def build_cfg(inst_id: str, t_h, T_bg, provenance: str, prior_A: float = 250.0, future_A: float = 250.0):
    cfg = copy.deepcopy(INSTALLATIONS[inst_id]["builder"]())
    cfg["case_id"] = f"{inst_id}_forecast_informed"
    t = [float(x) for x in t_h]; v = [float(x) for x in T_bg]
    cfg["background"]["temperature"] = MX.ser(t, v, "C", "scenario", provenance)
    for key in ("backfill", "native_near"):
        cfg["local_state"][key]["T_initial_C"] = MX.sn(v[0], "C", "scenario",
                                                      "set equal to the background at the start of the previous-load history")
    cfg["loading"]["previous"]["current_A"] = MX.ser([-float(PRE_H), 0.0], [prior_A, prior_A], "A", "scenario",
                                                    "declared prior loading for the assessment")
    cfg["loading"]["future"]["current_A"] = MX.ser([0.0, float(HORIZON_H)], [future_A, future_A], "A", "scenario",
                                                  "proposed constant loading")
    return cfg


def _traj(cfg, I):
    df = R.simulate(cfg, future_current_A=I, include_history=False)
    return df


def assess(station: str, issue, mode: str, model: str = "GRU_V3", inst_id: str = "PGE_ref_30in",
           T_limit_C: float = 90.0, prior_A: float = 250.0, proposed_A: float = 250.0, fixed_value_C: float = 25.0,
           save: bool = True) -> dict:
    t0 = time.time()
    inst = INSTALLATIONS[inst_id]
    burial = float(R.val(R.load_config(inst["builder"]())["installation"]["burial"]["depth_m"]))
    fc = forecast_issue(station, issue, model if mode == "trained_forecast" else "persistence")
    t_h, T_bg, prov = background_series(fc, mode, burial, fixed_value_C, HORIZON_H)
    cfg = build_cfg(inst_id, t_h, T_bg, prov, prior_A, proposed_A)
    out = dict(station=station, issue=str(pd.Timestamp(issue)), mode=mode, mode_label=MODE_LABEL[mode], model=model if mode == "trained_forecast" else None,
               installation=inst_id, installation_label=inst["label"], burial_depth_m=burial, T_limit_C=T_limit_C,
               prior_A=prior_A, proposed_A=proposed_A, background_provenance=prov,
               scope="thermal-only radial model; local moisture is a declared scenario; forecast moisture is not applied to any local cell",
               status="ok")
    try:
        search = R.max_constant_current(cfg, T_limit_C)
    except Exception as e:                                           # preserve failures, never show an old number
        out.update(status="solver_failure", error=repr(e)); return _finish(out, cfg, None, None, t_h, T_bg, save, t0)
    out["search"] = search
    traj_prop = _traj(cfg, proposed_A)
    out["proposed"] = dict(peak_C=float(traj_prop["T_conductor_C"].max()),
                           t_peak_h=float(traj_prop.loc[traj_prop["T_conductor_C"].idxmax(), "t_h"]),
                           min_margin_C=float(T_limit_C - traj_prop["T_conductor_C"].max()))
    traj_lim = None
    if search.get("feasible"):
        I = float(search["I_star_A"])
        traj_lim = _traj(cfg, I)
        pk = float(traj_lim["T_conductor_C"].max())
        above = float(_traj(cfg, I + 1.0)["T_conductor_C"].max())     # independent verification of the bracket
        out["verification"] = dict(peak_at_I_star_C=pk, peak_at_I_star_plus_1A_C=above,
                                   satisfies_limit=bool(pk <= T_limit_C + 1e-6), plus_1A_exceeds=bool(above > T_limit_C),
                                   max_step_C=float(traj_lim["T_conductor_C"].diff().abs().max()))
        out["I_star_A"] = I
        out["limit_peak_C"] = pk
        out["t_peak_h"] = float(traj_lim.loc[traj_lim["T_conductor_C"].idxmax(), "t_h"])
        out["min_margin_C"] = float(T_limit_C - pk)
    else:
        out["status"] = "infeasible_or_unreliable"
    return _finish(out, cfg, traj_prop, traj_lim, t_h, T_bg, save, t0)


def _finish(out, cfg, traj_prop, traj_lim, t_h, T_bg, save, t0):
    out["runtime_s"] = round(time.time() - t0, 1)
    out["config_hash"] = hashlib.sha1(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:12]
    if save:
        RUNS.mkdir(parents=True, exist_ok=True)
        rid = f"{pd.Timestamp.now():%Y%m%d_%H%M%S}_{out['config_hash']}"
        d = RUNS / rid; d.mkdir()
        json.dump(cfg, open(d / "config.json", "w"), indent=1, default=str)
        json.dump(out, open(d / "result.json", "w"), indent=1, default=str)
        pd.DataFrame(dict(t_h=t_h, T_background_C=T_bg)).to_csv(d / "background_series.csv", index=False)
        if traj_prop is not None: traj_prop.to_csv(d / "trajectory_proposed.csv", index=False)
        if traj_lim is not None: traj_lim.to_csv(d / "trajectory_at_limit.csv", index=False)
        con = sqlite3.connect(DB)
        con.execute("create table if not exists runs(run_id text primary key, created text, station text, issue text, mode text,"
                    " model text, installation text, I_star_A real, status text, config_hash text)")
        con.execute("insert into runs values (?,?,?,?,?,?,?,?,?,?)",
                    (rid, str(pd.Timestamp.now()), out["station"], out["issue"], out["mode"], out["model"], out["installation"],
                     out.get("I_star_A"), out["status"], out["config_hash"]))
        con.commit(); con.close()
        out["run_id"] = rid
    return out
