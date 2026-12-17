"""
reconstruct_darmstadt.py - Darmstadt reconstruction with the 2D cross-section model, using ONLY Darmstadt's own measurements.

Staged, as requested:
  Stage 1  cable/duct INTERNAL rise: the MEASURED protection-pipe temperature is imposed outside the duct wall (fixed-temperature
           region) and the measured current drives the cables; predicted conductor temperature is compared with the measured one
  Stage 2  EXTERNAL heat transfer: the measured conductor temperature and current give the heat flow (3 q'), injected in the duct
           interior; the predicted pipe-wall temperature is compared with the measured pipe temperature
  Stage 3  COMPLETE transient: cables + duct + native ground, background from Darmstadt weather
Config IV (single trefoil in direct-buried bedding, stage 3 only, per bedding).

Everything not measured is a labelled assumption or scenario (see ASSUMPTIONS in the output). USCRN is not used here.
Not reconstructed: MF_III (config II): the second trefoil's position is only in the paper's figures.
Run from proposal/:  python code/07_local_ground_model/reconstruct_darmstadt.py [--quick]
"""
import copy
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import radial_thermal_solver as R           # noqa: E402
import cross_section_thermal_solver as X    # noqa: E402
from make_examples import sn, ser, darmstadt_trefoil, pge_example  # noqa: E402

PROPOSAL = HERE.parents[1]
PKG = PROPOSAL.parent / "SoilSens_Ampacity_Dataset"
OUT = PROPOSAL / "results" / "darmstadt_reconstruction_2d"
OUT.mkdir(parents=True, exist_ok=True)
DT_S = 900.0
DAR = "Verschaffel-Drefke et al. 2021 (TUdatalib-665)"
R_S = 0.017                                   # MV150 outer radius (paper Table 1, ~34 mm OD)
DUCT_ID, DUCT_WALL = 0.1476, 0.0048
RI, RO = DUCT_ID / 2, DUCT_ID / 2 + DUCT_WALL
DUCT_CENTRE_DEPTH = 0.75 - RO                 # lower OUTER edge at 0.75 m (paper Sec 2.1.2)

ASSUMPTIONS = [
    "ambient surface temperature = Darmstadt air temperature (no heat-transfer coefficient, no radiation)",
    "undisturbed depth profile = piecewise linear between air temperature (0 m), measured soil temperature at 0.8 m, and the mean of that measurement at the bottom boundary",
    "cable positions inside the duct: trefoil resting on the duct bottom (primary) or concentric (sensitivity); not published",
    "duct interior air: effective conductivity from conduction in parallel with linearised radiation over a concentric annulus (0.16 W/mK); natural convection omitted",
    "grout conductivity 2.5 W/mK (paper text 'around 2.5'); sensitivity 1.0",
    "pipe sensor taken as the mean of the outer ring of the duct wall (sensor angular position unknown)",
    "native-sand moisture is NOT measured in the duct sheet: scenarios from the MF_III sand sensors of another run (undisturbed 0.122, near-cable 0.049)",
    "MF_IV: no moisture sensors; scenarios from MF_III sensors of the same bedding (a different run); previous load = the first measured current held for 30 days (the paper states the starting state was not steady)",
    "domain depth 3 m, bottom temperature constant at the mean 0.8 m soil temperature; duct spacing and trench geometry unknown, so a single duct in a wide homogeneous sand",
    "MV150 insulation outer radius 14.5 mm and conductor radius 6.9 mm are inferred from the paper's thicknesses; polymer resistivities 3.5 K m/W and heat capacities are assumed",
]


# ------------------------------------------------------------------------------------------ data
def load():
    T = pd.read_csv(PKG / "02_Electricity_and_Cables" / "Experimental_Temperatures.csv", low_memory=False)
    L = pd.read_csv(PKG / "02_Electricity_and_Cables" / "Experimental_Loading.csv", low_memory=False)
    W = pd.read_csv(PKG / "01_Soil_and_Climate" / "Darmstadt_Experiment_Weather.csv", low_memory=False)
    M = pd.read_csv(PKG / "01_Soil_and_Climate" / "Darmstadt_Soil_Moisture.csv", low_memory=False)
    return T, L, W, M


def ser_of(df, sid, col):
    s = df[df.sensor_id == sid][["elapsed_time_h", col]].dropna().sort_values("elapsed_time_h")
    assert len(s) > 0, sid
    return s.elapsed_time_h.values, s[col].values


def weather(W, exp, var):
    s = W[(W.experiment_id == exp) & (W.variable == var)][["elapsed_time_h", "value"]].dropna().sort_values("elapsed_time_h")
    return s.elapsed_time_h.values, s.value.values


def thin(t, v, step_h):
    """block-average a series to step_h to keep configurations small (documented)."""
    b = np.floor((t - t[0]) / step_h).astype(int)
    df = pd.DataFrame({"b": b, "t": t, "v": v}).groupby("b").mean()
    return df.t.values, df.v.values


# ------------------------------------------------------------------------------------------ materials
def sand_like(name, curve_id, rho_dry, cs20, cs70, kind="native_soil"):
    return {"kind": kind, "conductivity": {"type": "measured_curve", "dataset_material_id": curve_id, "curve_type": "thermal_conductivity_dryout", "gap_policy": "interpolate_labelled"},
            "heat_capacity": {"type": "bulk_porous", "dry_bulk_density_kg_per_m3": sn(rho_dry, "kg/m3", "sourced", f"{DAR} Basic Bedding Properties ({name})"),
                              "solid_specific_heat_20C_J_per_kgK": sn(cs20, "J/kgK", "sourced", f"{DAR} specific heat 20 C"),
                              "solid_specific_heat_70C_J_per_kgK": sn(cs70, "J/kgK", "sourced", f"{DAR} specific heat 70 C")}}


def const(kind, k, Cv, note):
    return {"kind": kind, "conductivity": {"type": "constant", "k_W_per_mK": sn(k, "W/mK", "assumed", note)},
            "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(Cv, "J/m3K", "assumed", note)}}


def k_air_effective():
    d_b = R_S * 2 * (1 + 2 / math.sqrt(3))
    sigma, eps, Tm = 5.67e-8, 0.9, 333.0
    eps_eff = 1.0 / (1.0 / eps + (d_b / DUCT_ID) * (1.0 / eps - 1.0))
    Rc = math.log(DUCT_ID / d_b) / (2 * math.pi * 0.026)
    Rr = 1.0 / (4 * sigma * eps_eff * Tm ** 3 * math.pi * d_b)
    Ra = 1.0 / (1.0 / Rc + 1.0 / Rr)
    return math.log(DUCT_ID / d_b) / (2 * math.pi * Ra)


MATS = {
    "aluminium": const("conductor", 237.0, 2.43e6, "aluminium"),
    "XLPE": const("insulation", 1 / 3.5, 2.4e6, "polymer, 3.5 K m/W"), "PE": const("insulation", 1 / 3.5, 2.3e6, "polymer, 3.5 K m/W"),
    "PVC_duct": const("duct", 1 / 4.8, 2.0e6, "480 C cm/W as earlier code"),
    "duct_air": const("air", k_air_effective(), 1.2e3, "effective conduction+radiation, concentric annulus"),
    "duct_grout": const("backfill", 2.5, 2.0e6, "paper text 'around 2.5 W/mK'; heat capacity assumed"),
    "body": const("conductor", 1000.0, 1.0e3, "lumped duct-interior heat body (stage 2): isothermal, almost massless"),
    "sand": sand_like("sand", "DARM_SAND", 1620.0, 740.0, 860.0),
    "silt": sand_like("silt", "DARM_SILT", 1720.0, 770.0, 870.0, "backfill"),
    "loam": sand_like("loam", "DARM_LOAM", 1750.0, 800.0, 890.0, "backfill"),
    "fbf": sand_like("fluidized backfill", "DARM_FBF", 1640.0, 750.0, 890.0, "backfill"),
}


def base_cfg(case_id, cables, ct, background_profile, loading_prev, loading_fut, xlim, H, sides, top, bottom, h_fine, probes, native_theta, backfill_theta,
             backfill_rect, native_mat="sand", ducts=None, fixed=None, bodies=None, burial=0.67):
    c = pge_example()
    c.update({"case_id": case_id, "status": "runnable", "case_kind": "experimental_reconstruction", "solver_support": ["cross_section_2d"],
              "description": "Darmstadt reconstruction with the 2D cross-section model using Darmstadt's own measurements."})
    c["cable_types"] = {"MV150": ct} if ct else {}
    c["cables"] = cables
    c["materials"] = copy.deepcopy(MATS)
    c["installation"] = {"burial": {"depth_m": sn(burial, "m", "derived", "cable-axis depth reference"), "reference": "axis below grade"},
                         "ducts": ducts or [], "backfill": backfill_rect, "native_soil": {"material_ref": native_mat},
                         "surface": {"condition": "isothermal_background", "note": "air temperature imposed as the surface temperature (assumed)"}}
    if fixed:
        c["installation"]["fixed_temperature_regions"] = fixed
    if bodies:
        c["installation"]["heat_bodies"] = bodies
    c["domain"] = {"far_boundary": "cross_section_boundaries", "rationale": "boundaries at 3 m below grade and several metres sideways, or adiabatic where a symmetry or decoupling plate applies; see the assumption list",
                   "cross_section": {"x_min_m": sn(xlim[0], "m", "assumed", "domain"), "x_max_m": sn(xlim[1], "m", "assumed", "domain"), "depth_max_m": sn(H, "m", "assumed", "domain"),
                                     "top": top, "bottom": bottom, "left": sides, "right": sides, "h_fine_m": h_fine, "h_max_m": 0.25,
                                     "boundary_rationale": "documented in ASSUMPTIONS; boundaries are far from the cables or adiabatic by symmetry/decoupling"}}
    c["background"] = {"temperature_profile": background_profile,
                       "applied_at": {"location": "far_boundary_and_surface", "depth_m": sn(burial, "m", "derived", "cable depth"),
                                      "rationale": "air temperature at the surface, measured soil temperature at 0.8 m depth and a constant bottom value define the undisturbed profile; applied at the domain boundary only, never at a cable or duct"}}
    c["local_state"] = {"backfill": {"T_initial_C": sn(float(np.interp(burial, background_profile["depths_m"], [v[0] for v in background_profile["values"]])), "C", "scenario", "start from the background"),
                                     "theta": sn(backfill_theta, "m3/m3", "scenario", "scenario, not measured at these cables"), "state_label": "scenario"},
                        "native_near": {"T_initial_C": sn(float(np.interp(burial, background_profile["depths_m"], [v[0] for v in background_profile["values"]])), "C", "scenario", "start from the background"),
                                        "theta": sn(native_theta, "m3/m3", "scenario", "scenario, not measured at these cables"), "state_label": "scenario"},
                        "moisture_transport": "not_implemented"}
    c["loading"] = {"previous": loading_prev, "future": loading_fut}
    c["probes"] = probes
    return c


def current_series(t, I, unit="A"):
    return {"current_A": ser(t.tolist(), I.tolist(), unit, "measured", f"{DAR} measured current"), "basis": "measured", "source": DAR}


def cable_entries(ids, positions, duct_ref, circuit):
    return [{"cable_id": i, "cable_type": "MV150", "circuit": circuit, "phase": "single-phase loop", "duct_ref": duct_ref, "load_scale": 1.0,
             "position": {"x_m": sn(x, "m", "assumed", "position inside duct/bedding (not published)"), "depth_m": sn(y, "m", "assumed", "position inside duct/bedding (not published)"),
                          "depth_reference": "cable_axis_below_grade"}} for i, (x, y) in zip(ids, positions)]


def bundle_positions(cx, cy, mode):
    r = R_S
    if mode == "concentric":
        circ = 2 * r / math.sqrt(3)
        return [(cx, cy - circ), (cx - r, cy + circ / 2), (cx + r, cy + circ / 2)]
    y_low = cy + math.sqrt((RI - r) ** 2 - r ** 2)
    return [(cx, y_low - math.sqrt(3) * r), (cx - r, y_low), (cx + r, y_low)]


def duct_def(interior):
    return [{"duct_id": "D", "inner_diameter_m": sn(DUCT_ID, "m", "sourced", f"{DAR} Sec 2.1.2"), "wall_m": sn(DUCT_WALL, "m", "sourced", f"{DAR} Sec 2.1.2"),
             "wall_material_ref": "PVC_duct", "interior": "air_effective_conduction_radiation" if interior == "duct_air" else "grout", "interior_material_ref": interior,
             "centre_x_m": sn(0.0, "m", "assumed", "duct on the domain axis"), "centre_depth_m": sn(DUCT_CENTRE_DEPTH, "m", "derived", "lower outer edge 0.75 m minus outer radius")}]


# ------------------------------------------------------------------------------------------ scoring
def quasi_steady(t, I, T, window_h=24.0, irel=0.03, dT=0.5, dTrange=1.0, max_gap=1.0, min_span=23.5):
    idx = pd.to_timedelta(t, unit="h")
    Is, Ts = pd.Series(I, index=idx), pd.Series(T, index=idx)
    w = f"{int(window_h)}h"
    rel = (Is.rolling(w).std() / Is.rolling(w).mean().abs()).values
    trange = (Ts.rolling(w).max() - Ts.rolling(w).min()).values
    maxgap = pd.Series(np.r_[np.nan, np.diff(t)], index=idx).rolling(w).max().values
    span = t - pd.Series(t, index=idx).rolling(w).min().values
    back = Ts.reindex(idx - pd.Timedelta(hours=window_h), method="nearest", tolerance=pd.Timedelta(minutes=15)).values
    return (rel < irel) & (trange < dTrange) & (maxgap <= max_gap) & (span >= min_span) & (np.abs(Ts.values - back) < dT) & (I > 50)


def score(label, model_t, model_y, meas_t, meas_y, meas_I):
    ym = np.interp(meas_t, model_t, model_y)
    d = ym - meas_y
    out = []
    qs = quasi_steady(meas_t, meas_I, meas_y)
    for sname, m in (("all loaded rows (I>50 A)", meas_I > 50), ("quasi-steady rows", qs)):
        if m.sum() < 5:
            out.append(dict(run=label, subset=sname, n=int(m.sum()))); continue
        e = d[m]
        out.append(dict(run=label, subset=sname, n=int(m.sum()), n_loaded=int((meas_I > 50).sum()), signed_bias_C=float(e.mean()), MAE_C=float(np.abs(e).mean()),
                        RMSE_C=float(np.sqrt((e ** 2).mean())), P90_abs_C=float(np.quantile(np.abs(e), 0.9)), mean_meas_C=float(meas_y[m].mean()), mean_model_C=float(ym[m].mean())))
    return out, ym


# ------------------------------------------------------------------------------------------ SF duct experiment
def sf_runs(quick=False):
    T, L, W, M = load()
    exp = "SF_V_VI"
    ta_t, ta_v = weather(W, exp, "air_temperature_C" if False else "air_temperature_C")
    s8_t, s8_v = weather(W, exp, "soil_temperature_0p8m_C")
    ct = darmstadt_trefoil()["cable_types"]["MV150"]
    th_und = float(M[M.sensor_id == "MF_III_CL_VWC_sand_undisturbed"].volumetric_water_content_pct.mean() / 100)
    th_dry = float(M[M.sensor_id == "MF_III_CL_VWC_sand"].volumetric_water_content_pct.mean() / 100)
    results, series_out = [], {}
    t_end_global = None
    for cfg_name, load_id, cond_id, pipe_id, interior, interior_k_sens in [
            ("V", "SF_V_VI_LOAD_V", "SF_V_VI_config_V_conductor", "SF_V_VI_config_V_protection_pipe", "duct_air", None),
            ("VI", "SF_V_VI_LOAD_VI", "SF_V_VI_config_VI_conductor", "SF_V_VI_config_VI_protection_pipe", "duct_grout", 1.0)]:
        tI, I = ser_of(L, load_id, "electrical_load_A")
        tC, Cm = ser_of(T, cond_id, "temperature_C")
        tP, Pm = ser_of(T, pipe_id, "temperature_C")
        tI_s, I_s = thin(tI, I, DT_S / 3600.0)
        t0, t1 = float(tI_s[0]), float(tI_s[-1])
        # background profile: air (0 m), measured 0.8 m, constant bottom (3 m) = mean of the 0.8 m series
        grid_t = np.arange(t0 - 1.0, t1 + 1.5, 0.5)
        air = np.interp(grid_t, ta_t, ta_v); s08 = np.interp(grid_t, s8_t, s8_v); bot = np.full_like(grid_t, float(s8_v.mean()))
        prof = {"depths_m": [0.0, 0.8, 3.0], "t_h": grid_t.tolist(), "values": [air.tolist(), s08.tolist(), bot.tolist()], "unit": "C", "basis": "measured",
                "source": f"{DAR} weather block (air, soil 0.8 m); bottom constant = mean (assumed)"}
        fut = current_series(tI_s, np.maximum(I_s, 0.0))
        prev = {"current_A": ser([t0 - 2.0, t0], [0.0, 0.0], "A", "assumed", "experiment starts at zero load (first rows are zero-load noise)"), "basis": "scenario", "source": "assumed"}
        # measured series at the model time step for stages 1 and 2
        pipe_s_t, pipe_s_v = thin(tP, Pm, DT_S / 3600.0)
        probes = [{"name": "pipe_outer_ring", "kind": "duct_wall_outer_ring_mean", "duct_id": "D"}]
        variants = [("bottom", None)]
        k_variants = [None] if interior_k_sens is None else [None, interior_k_sens]
        # ---------------- stage 1: internal only (measured pipe temperature imposed)
        for placement in ("bottom", "concentric"):
            for kv in k_variants:
                if quick and (placement == "concentric" or kv is not None):
                    continue
                MAT = None
                c = None
                pos = bundle_positions(0.0, DUCT_CENTRE_DEPTH, placement)
                cabs = cable_entries(["C1", "C2", "C3"], pos, "D", f"SF_{cfg_name}")
                fixed = [{"name": "pipe_boundary", "kind": "outside_circle", "centre_x_m": sn(0.0, "m", "assumed", "duct axis"), "centre_depth_m": sn(DUCT_CENTRE_DEPTH, "m", "derived", "duct axis"),
                          "radius_m": sn(RO, "m", "sourced", "duct outer radius"), "temperature_C": ser(pipe_s_t.tolist(), pipe_s_v.tolist(), "C", "measured", f"{DAR} protection pipe sensor")}]
                prof1 = {"depths_m": [0.0, 3.0], "t_h": [t0 - 3.0, t1 + 2.0], "values": [[float(pipe_s_v[0])] * 2, [float(pipe_s_v[0])] * 2], "unit": "C", "basis": "assumed", "source": "initial uniform at the first pipe reading"}
                bf = {"shape": "rectangle", "width_m": sn(0.3, "m", "assumed", "unused"), "height_m": sn(0.3, "m", "assumed", "unused"), "centre_offset_m": sn(0.0, "m", "assumed", "unused"),
                      "top_depth_m": sn(0.0, "m", "assumed", "unused"), "material_ref": "sand"}
                c = base_cfg(f"SF_{cfg_name}_stage1_{placement}", cabs, ct, prof1, prev, fut, (-0.15, 0.15), DUCT_CENTRE_DEPTH + 0.15, "adiabatic", "adiabatic", "adiabatic", 0.0025,
                             [], 0.12, 0.12, bf, ducts=duct_def(interior), fixed=fixed, burial=DUCT_CENTRE_DEPTH)
                if kv is not None:
                    c["materials"]["duct_grout"]["conductivity"]["k_W_per_mK"]["value"] = kv
                t_run = time.time()
                df = X.simulate(c, dt_s=DT_S)
                lab = f"stage1_internal | SF {cfg_name} | bundle {placement}" + ("" if kv is None else f" | grout k={kv}") + ("" if interior == "duct_grout" else f" | air k_eff={MATS['duct_air']['conductivity']['k_W_per_mK']['value']:.2f}")
                cond_col = df[[col for col in df.columns if col.startswith("T_conductor_")]].mean(axis=1)
                sc, ym = score(lab, df.t_h.values, cond_col.values, tC, Cm, np.interp(tC, tI, np.maximum(I, 0)))
                results += sc
                series_out[lab] = (df.t_h.values, cond_col.values)
                print(f"[{lab}] {time.time()-t_run:.0f}s  loaded-row bias {sc[0].get('signed_bias_C', float('nan')):+.2f} C  MAE {sc[0].get('MAE_C', float('nan')):.2f}", flush=True)
        # ---------------- stage 2 & 3: external and complete (native sand scenarios)
        for th_lab, th in (("undisturbed sand theta=%.3f" % th_und, th_und), ("near-cable sand theta=%.3f" % th_dry, th_dry)):
            bf = {"shape": "rectangle", "width_m": sn(60.0, "m", "assumed", "whole domain"), "height_m": sn(3.0, "m", "assumed", "whole domain"), "centre_offset_m": sn(0.0, "m", "assumed", "whole domain"),
                  "top_depth_m": sn(0.0, "m", "assumed", "whole domain"), "material_ref": "sand"}
            # stage 2: heat body with the heat flow derived from MEASURED conductor temperature and current
            q_t = tI_s
            Tc_at = np.interp(q_t, tC, Cm)
            P = np.array([3 * R.conductor_loss_per_m(ct, float(max(i, 0.0)), float(tc)) for i, tc in zip(I_s, Tc_at)])
            body = [{"name": "duct_interior", "centre_x_m": sn(0.0, "m", "assumed", "duct axis"), "centre_depth_m": sn(DUCT_CENTRE_DEPTH, "m", "derived", "duct axis"), "radius_m": sn(RI, "m", "sourced", "duct inner radius"),
                     "material_ref": "body", "power_W_per_m": ser(q_t.tolist(), P.tolist(), "W/m", "derived", "3 x conductor loss from measured current and measured conductor temperature")}]
            c2 = base_cfg(f"SF_{cfg_name}_stage2", [], None, prof, prev, fut, (-3.0, 3.0), 3.0, "dirichlet_profile", "dirichlet_profile", "dirichlet_profile", 0.0025, probes, th, th, bf,
                          ducts=duct_def(interior), bodies=body, burial=DUCT_CENTRE_DEPTH)
            for key in ("body",):
                pass
            t_run = time.time()
            df2 = X.simulate(c2, dt_s=DT_S)
            lab2 = f"stage2_external | SF {cfg_name} | {th_lab}"
            sc, ym = score(lab2, df2.t_h.values, df2["probe_pipe_outer_ring_C"].values, tP, Pm, np.interp(tP, tI, np.maximum(I, 0)))
            results += sc
            series_out[lab2] = (df2.t_h.values, df2["probe_pipe_outer_ring_C"].values)
            print(f"[{lab2}] {time.time()-t_run:.0f}s  loaded-row bias {sc[0].get('signed_bias_C', float('nan')):+.2f} C  MAE {sc[0].get('MAE_C', float('nan')):.2f}", flush=True)
            # stage 3
            for placement in (("bottom",) if quick else ("bottom", "concentric")):
                if placement == "concentric" and th != th_und:
                    continue
                pos = bundle_positions(0.0, DUCT_CENTRE_DEPTH, placement)
                cabs = cable_entries(["C1", "C2", "C3"], pos, "D", f"SF_{cfg_name}")
                c3 = base_cfg(f"SF_{cfg_name}_stage3_{placement}", cabs, ct, prof, prev, fut, (-3.0, 3.0), 3.0, "dirichlet_profile", "dirichlet_profile", "dirichlet_profile", 0.0025, probes, th, th, bf,
                              ducts=duct_def(interior), burial=DUCT_CENTRE_DEPTH)
                t_run = time.time()
                df3 = X.simulate(c3, dt_s=DT_S)
                cond_col = df3[[col for col in df3.columns if col.startswith("T_conductor_")]].mean(axis=1)
                lab3 = f"stage3_complete | SF {cfg_name} | bundle {placement} | {th_lab}"
                sc_c, _ = score(lab3 + " | CONDUCTOR", df3.t_h.values, cond_col.values, tC, Cm, np.interp(tC, tI, np.maximum(I, 0)))
                sc_p, _ = score(lab3 + " | PIPE", df3.t_h.values, df3["probe_pipe_outer_ring_C"].values, tP, Pm, np.interp(tP, tI, np.maximum(I, 0)))
                results += sc_c + sc_p
                series_out[lab3 + " | CONDUCTOR"] = (df3.t_h.values, cond_col.values)
                series_out[lab3 + " | PIPE"] = (df3.t_h.values, df3["probe_pipe_outer_ring_C"].values)
                print(f"[{lab3}] {time.time()-t_run:.0f}s  cond bias {sc_c[0].get('signed_bias_C', float('nan')):+.2f} MAE {sc_c[0].get('MAE_C', float('nan')):.2f} | pipe bias {sc_p[0].get('signed_bias_C', float('nan')):+.2f} MAE {sc_p[0].get('MAE_C', float('nan')):.2f}  resid {df3.energy_balance_residual_J_per_m.abs().max()/df3.attrs['total_generated_J_per_m']:.1e}", flush=True)
        results_df = pd.DataFrame(results)
        results_df.to_csv(OUT / "reconstruction_summary_partial.csv", index=False, float_format="%.3f")
        # plot for the primary stage 3 run
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            prim = [k for k in series_out if k.startswith(f"stage3_complete | SF {cfg_name} | bundle bottom") and f"theta={th_dry:.3f}" in k]
            fig, ax = plt.subplots(3, 1, figsize=(12, 9), sharex=True)
            ax[0].plot(tI, I, lw=0.6); ax[0].set_ylabel("measured current (A)"); ax[0].set_title(f"Darmstadt duct config {cfg_name}: stage 3 complete 2D model vs measurements (labelled scenarios, see summary)")
            ax[1].plot(tC, Cm, "k", lw=0.8, label="measured conductor")
            ax[2].plot(tP, Pm, "k", lw=0.8, label="measured pipe")
            for k in series_out:
                if k.startswith(f"stage3_complete | SF {cfg_name} | bundle bottom"):
                    tt, yy = series_out[k]
                    (ax[1] if "CONDUCTOR" in k else ax[2]).plot(tt, yy, lw=0.9, label=k.split("|")[-2].strip() + " " + k.split("|")[-1].strip() if False else k.split("| ")[-2] + k.split("| ")[-1][:0])
            ax[1].legend(fontsize=7); ax[2].legend(fontsize=7); ax[1].set_ylabel("conductor (C)"); ax[2].set_ylabel("pipe (C)"); ax[2].set_xlabel("elapsed time (h)")
            fig.tight_layout(); fig.savefig(OUT / f"sf_{cfg_name}_stage3_timeseries.png", dpi=110); plt.close(fig)
        except Exception as e:
            print("plot failed", e)
    return pd.DataFrame(results), series_out


# ------------------------------------------------------------------------------------------ MF_IV config IV trefoil
def mf_iv_runs(quick=False):
    T, L, W, M = load()
    exp = "MF_IV_CL"
    ta_t, ta_v = weather(W, exp, "air_temperature_C")
    s8_t, s8_v = weather(W, exp, "soil_temperature_0p8m_C")
    ct = darmstadt_trefoil()["cable_types"]["MV150"]
    tI, I = ser_of(L, "MF_IV_CL_LOAD_IV", "electrical_load_A")
    tI_s, I_s = thin(tI, I, DT_S / 3600.0)
    t0, t1 = float(tI_s[0]), float(tI_s[-1])
    grid_t = np.arange(t0 - 1.0, t1 + 1.5, 0.5)
    prof = {"depths_m": [0.0, 0.8, 3.0], "t_h": grid_t.tolist(), "values": [np.interp(grid_t, ta_t, ta_v).tolist(), np.interp(grid_t, s8_t, s8_v).tolist(), [float(s8_v.mean())] * len(grid_t)],
            "unit": "C", "basis": "measured", "source": f"{DAR} weather block; bottom constant = mean (assumed)"}
    fut = current_series(tI_s, I_s)
    prev = {"current_A": ser([t0 - 720.0, t0], [float(I_s[0])] * 2, "A", "assumed", "first measured current held for 30 days (starting state not steady per the paper)"), "basis": "scenario", "source": "assumed"}
    h = math.sqrt(3) / 2 * 2 * R_S
    pos = [(0.0, 0.633 - h), (-R_S, 0.633), (R_S, 0.633)]
    results, series_out = [], {}
    sand_und = float(M[M.sensor_id == "MF_III_CL_VWC_sand_undisturbed"].volumetric_water_content_pct.median() / 100)
    scen = {"silt": [("undisturbed", None), ("dense-curve lower edge", 0.128)], "sand": [("undisturbed", None), ("near-cable (inside curve gap, interpolated)", None)],
            "loam": [("undisturbed", None), ("dense-curve lower edge", 0.190)], "fbf": [("curve median", 0.26), ("dense-curve lower edge", 0.134)]}
    for bed in (("silt", "sand", "loam", "fbf") if not quick else ("silt",)):
        tC, Cm = ser_of(T, f"MF_IV_CL_conductor_{'fluidized_backfill' if bed == 'fbf' else bed}", "temperature_C")
        if bed != "fbf":
            und = float(M[M.sensor_id == f"MF_III_CL_VWC_{bed}_undisturbed"].volumetric_water_content_pct.median() / 100)
            nc = float(M[M.sensor_id == f"MF_III_CL_VWC_{bed}"].volumetric_water_content_pct.median() / 100)
        for slab, th in scen[bed][:(1 if quick else 2)]:
            if th is None:
                th = und if slab == "undisturbed" else nc
            cabs = cable_entries(["C1", "C2", "C3"], pos, None, "IV")
            rect = {"shape": "rectangle", "width_m": sn(3.5, "m", "sourced", f"{DAR}: four sections of 3.5 m"), "height_m": sn(2.5, "m", "sourced", f"{DAR}: bedding replaced up to 2.5 m"),
                    "centre_offset_m": sn(0.0, "m", "assumed", "bedding fills the section"), "top_depth_m": sn(0.0, "m", "assumed", "from grade"), "material_ref": bed}
            c = base_cfg(f"MF_IV_{bed}", cabs, ct, prof, prev, fut, (-1.75, 1.75), 3.0, "adiabatic", "dirichlet_profile", "dirichlet_profile", 0.004, [], sand_und, th, rect, native_mat="sand",
                         burial=0.623)
            t_run = time.time()
            df = X.simulate(c, dt_s=DT_S)
            cond_col = df[[col for col in df.columns if col.startswith("T_conductor_")]].mean(axis=1)
            lab = f"stage3_complete | MF_IV {bed} | {slab}, theta={th:.3f}"
            sc, _ = score(lab, df.t_h.values, cond_col.values, tC, Cm, np.interp(tC, tI, I))
            results += sc
            series_out[lab] = (df.t_h.values, cond_col.values)
            print(f"[{lab}] {time.time()-t_run:.0f}s bias {sc[0].get('signed_bias_C', float('nan')):+.2f} MAE {sc[0].get('MAE_C', float('nan')):.2f}  resid {df.energy_balance_residual_J_per_m.abs().max()/df.attrs['total_generated_J_per_m']:.1e}", flush=True)
        pd.DataFrame(results).to_csv(OUT / "reconstruction_summary_partial_mf_iv.csv", index=False, float_format="%.3f")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(4, 1, figsize=(12, 11), sharex=True)
        for a_, bed in zip(ax, ("silt", "sand", "loam", "fbf")):
            if bed not in [k.split("|")[1].strip().split(" ")[1] for k in series_out]:
                continue
            tC, Cm = ser_of(T, f"MF_IV_CL_conductor_{'fluidized_backfill' if bed == 'fbf' else bed}", "temperature_C")
            a_.plot(tC, Cm, "k", lw=0.9, label="measured")
            for k, (tt, yy) in series_out.items():
                if f"MF_IV {bed} " in k:
                    a_.plot(tt, yy, lw=0.9, label=k.split("| ")[-1])
            a_.set_ylabel(f"{bed} conductor (C)"); a_.legend(fontsize=7)
        ax[-1].set_xlabel("elapsed time (h)"); fig.suptitle("Darmstadt config IV (single trefoil): stage 3 complete 2D model vs measured conductor temperatures (moisture = labelled scenarios)")
        fig.tight_layout(); fig.savefig(OUT / "mf_iv_stage3_timeseries.png", dpi=110); plt.close(fig)
    except Exception as e:
        print("plot failed", e)
    return pd.DataFrame(results), series_out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    quick = "--quick" in sys.argv
    which = [a for a in sys.argv[1:] if not a.startswith("--")]
    parts = []
    if not which or "sf" in which:
        d, _ = sf_runs(quick); parts.append(d)
    if not which or "mf" in which:
        d, _ = mf_iv_runs(quick); parts.append(d)
    allr = pd.concat(parts, ignore_index=True)
    allr.to_csv(OUT / "reconstruction_summary.csv", index=False, float_format="%.3f")
    (OUT / "ASSUMPTIONS.txt").write_text("\n".join(f"- {a}" for a in ASSUMPTIONS), encoding="utf-8")
    pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 110); pd.set_option("display.max_rows", 300)
    print(allr[allr.subset == "all loaded rows (I>50 A)"][["run", "n", "signed_bias_C", "MAE_C", "RMSE_C", "P90_abs_C", "mean_meas_C", "mean_model_C"]].round(2).to_string(index=False))
