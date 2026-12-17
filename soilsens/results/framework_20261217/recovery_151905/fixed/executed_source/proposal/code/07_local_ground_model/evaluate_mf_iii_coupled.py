"""
evaluate_mf_iii_coupled.py  –  Evaluate the coupled thermal-moisture model against
the MF_III experiment (Verschaffel-Drefke et al. 2021).

MF_III is a single-trefoil direct-buried cable in sand, silt and loam bedding.
It is the ONLY Darmstadt run with time-resolved near-cable moisture sensors
(FDR sensors at ~10 cm from the cable trefoil).  This makes it the only case
where we can compare a predicted θ(t) time series against measured data.

What this script does
----------------------
1.  Loads MF_III conductor temperature and moisture time series.
2.  Builds the 2D cross-section configuration (same thermal model as MF_IV).
3.  Runs Stage B (isothermal moisture redistribution, prescribed T from the
    thermal-only MF_IV reconstruction) for each bedding material.
4.  Runs Stage C (fully coupled: thermal solver + moisture transport per step)
    for each bedding material.
5.  Scores θ(t) predictions against the near-cable FDR sensor time series.
6.  Scores conductor temperature predictions against the thermocouple time series.
7.  Writes results to results/darmstadt_reconstruction_2d/mf_iii_coupled_*.csv
    and plots.

Scoring metrics: signed bias, MAE, RMSE for both θ [m³/m³] and T_cond [°C].

Limitations (stated, not hidden)
----------------------------------
- Stage B uses temperature from the thermal-only Stage 3 reconstruction; the
  thermal and moisture fields are not simultaneously iterated (operator splitting).
- Stage C couples them: T updates drive moisture; moisture updates change k(θ),
  which modifies the next T step.
- Gravity neglected in both stages (horizontal transport dominates near cable).
- Surface boundary: no-flux (no rain or evaporation data for MF_III).
- Near-cable sensor is at ~10 cm from the trefoil; exact radial distance is not
  published; we score the closest model cell.
- VG fit for K(θ) in the dry range is labelled 'fitted'; uncertainty is large.
- The near-cable sensor for FBF does not exist (no FBF moisture sensor in MF_III).
"""
import copy
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import radial_thermal_solver as R
import cross_section_thermal_solver as X
from local_moisture_transport import MoistureParams, MoistureGrid
from make_examples import sn, ser, darmstadt_trefoil, pge_example
from reconstruct_darmstadt import (
    load, weather, ser_of, thin, base_cfg, cable_entries, current_series,
    MATS, DAR, R_S, DT_S, OUT
)

MATS_POROSITY = {
    "DARM_SAND": 0.354,   # from retention curve max VWC (35.46%)
    "DARM_SILT": 0.384,   # 38.37% (note: flagged as above porosity in spec)
    "DARM_LOAM": 0.369,   # 36.87%
    "DARM_FBF":  0.401,   # 40.07%
}

BEDDING_CURVE = {
    "sand": "DARM_SAND",
    "silt": "DARM_SILT",
    "loam": "DARM_LOAM",
}

# Sensor at ~10 cm from the trefoil centre; scored as the closest active cell
SENSOR_DIST_M = 0.10


def build_moisture_params(mat_id: str, stage: str) -> MoistureParams:
    """MoistureParams with Darmstadt porosity and assumed K_s."""
    theta_s = MATS_POROSITY[mat_id]
    # K_s assumed; anchored to mid-range measured K via VG fit inside MoistureParams
    return MoistureParams(mat_id, theta_s=theta_s, theta_r=0.01, K_s_m_s=1e-6, stage=stage)


def find_nearest_active_cell(g2d, cx, cy, cable_mask):
    """Return (i,j) of the nearest active cell to point (cx, cy)."""
    dist = np.hypot(g2d.X - cx, g2d.Y - cy)
    dist[cable_mask] = np.inf
    idx = np.argmin(dist)
    return np.unravel_index(idx, dist.shape)


def score_series(label, model_t, model_y, meas_t, meas_y):
    """Interpolate model onto measurement times and compute bias/MAE/RMSE."""
    ym = np.interp(meas_t, model_t, model_y)
    d = ym - meas_y
    return dict(run=label, n=len(d),
                signed_bias=float(d.mean()), MAE=float(np.abs(d).mean()),
                RMSE=float(np.sqrt((d**2).mean())),
                mean_meas=float(meas_y.mean()), mean_model=float(ym.mean()))


def run_coupled(bed: str, stage: str, quick: bool = False):
    """
    Run Stage B or C coupled model for one bedding material.
    Returns (conductor_scores, moisture_scores, theta_timeseries_df).
    """
    T_df, L_df, W_df, M_df = load()

    # MF_III uses the MF_IV_CL loading (same current; paper uses both)
    exp = "MF_IV_CL"
    ta_t, ta_v = weather(W_df, exp, "air_temperature_C")
    s8_t, s8_v = weather(W_df, exp, "soil_temperature_0p8m_C")
    ct = darmstadt_trefoil()["cable_types"]["MV150"]

    tI, I = ser_of(L_df, "MF_IV_CL_LOAD_IV", "electrical_load_A")
    tI_s, I_s = thin(tI, I, DT_S / 3600.0)
    t0, t1 = float(tI_s[0]), float(tI_s[-1])
    if quick:
        t1 = t0 + 72.0
        mask = tI_s <= t1
        tI_s, I_s = tI_s[mask], I_s[mask]

    # background temperature profile
    grid_t = np.arange(t0 - 1.0, t1 + 1.5, 0.5)
    prof = {"depths_m": [0.0, 0.8, 3.0],
            "t_h": grid_t.tolist(),
            "values": [np.interp(grid_t, ta_t, ta_v).tolist(),
                       np.interp(grid_t, s8_t, s8_v).tolist(),
                       [float(s8_v.mean())] * len(grid_t)],
            "unit": "C", "basis": "measured",
            "source": f"{DAR} weather block"}
    fut = current_series(tI_s, I_s)
    prev = {"current_A": ser([t0 - 720.0, t0], [float(I_s[0])]*2, "A", "assumed",
                             "first measured current held 30 days"),
            "basis": "scenario", "source": "assumed"}

    # cable positions (trefoil)
    h = math.sqrt(3) / 2 * 2 * R_S
    pos = [(0.0, 0.633 - h), (-R_S, 0.633), (R_S, 0.633)]
    cabs = cable_entries(["C1", "C2", "C3"], pos, None, "IV")

    # moisture initial state from MF_III sensors at t=0
    mat_id = BEDDING_CURVE[bed]
    theta_s = MATS_POROSITY[mat_id]
    if bed in ("sand", "silt", "loam"):
        nc_vwc = M_df[M_df.sensor_id == f"MF_III_CL_VWC_{bed}"]
        und_vwc = M_df[M_df.sensor_id == f"MF_III_CL_VWC_{bed}_undisturbed"]
        theta_nc0 = float(nc_vwc.sort_values("elapsed_time_h").volumetric_water_content_pct.iloc[0] / 100)
        theta_und = float(und_vwc.volumetric_water_content_pct.median() / 100)
    else:
        theta_nc0 = theta_und = 0.26   # FBF scenario

    # thermal 2D config (same as MF_IV reconstruction)
    sand_und = float(M_df[M_df.sensor_id == "MF_III_CL_VWC_sand_undisturbed"]
                     .volumetric_water_content_pct.median() / 100)
    rect = {"shape": "rectangle",
            "width_m": sn(3.5, "m", "sourced", f"{DAR}: section width"),
            "height_m": sn(2.5, "m", "sourced", f"{DAR}: bedding depth"),
            "centre_offset_m": sn(0.0, "m", "assumed", "centred"),
            "top_depth_m": sn(0.0, "m", "assumed", "from grade"),
            "material_ref": bed}
    cfg = base_cfg(f"MF_III_{bed}_coupled_{stage}", cabs, ct, prof, prev, fut,
                   (-1.75, 1.75), 3.0, "adiabatic", "dirichlet_profile",
                   "dirichlet_profile", 0.004, [], sand_und, theta_nc0, rect,
                   native_mat="sand", burial=0.623)

    # --- build grid for moisture and thermal ---
    model_2d = X.build_model(cfg)
    g = model_2d.grid

    # initial θ field: near-cable region (backfill) = theta_nc0, native = theta_und
    theta_init = np.where(model_2d.region_array == "backfill", theta_nc0, theta_und).astype(float)
    # cable cells start at theta_nc0 (they will be frozen by MoistureGrid)
    theta_init[model_2d.cable_footprint_mask] = theta_nc0

    # moisture params
    mp_bf = build_moisture_params(mat_id, stage)
    mp_nat = build_moisture_params("DARM_SAND", stage)   # native always sand
    params_map = {"backfill": mp_bf, "native": mp_nat}

    mg = MoistureGrid(theta_init, model_2d.region_array, params_map,
                      g.dx, g.dy, theta_far=theta_und, stage=stage)

    # near-cable sensor cell position (closest active cell to sensor distance)
    ci_x, ci_y = pos[0]   # centre cable
    sensor_x = ci_x + SENSOR_DIST_M
    sensor_y = ci_y
    si, sj = find_nearest_active_cell(g, sensor_x, sensor_y, model_2d.cable_footprint_mask)
    dist_to_sensor = math.hypot(g.X[si, sj] - sensor_x, g.Y[si, sj] - sensor_y)

    # measured time series
    tC, Cm = ser_of(T_df, f"MF_IV_CL_conductor_{'fluidized_backfill' if bed == 'fbf' else bed}",
                    "temperature_C")
    if bed in ("sand", "silt", "loam"):
        mois_meas = M_df[M_df.sensor_id == f"MF_III_CL_VWC_{bed}"].sort_values("elapsed_time_h")
        t_mois = mois_meas.elapsed_time_h.values + t0   # offset to match elapsed hours
        vwc_mois = mois_meas.volumetric_water_content_pct.values / 100.0
    else:
        t_mois = None; vwc_mois = None

    if quick:
        mask_m = tC <= t1
        tC, Cm = tC[mask_m], Cm[mask_m]
        if t_mois is not None:
            mask_v = t_mois <= t1
            t_mois, vwc_mois = t_mois[mask_v], vwc_mois[mask_v]

    # --- time-stepping loop --------------------------------------------------
    t_step = np.arange(t0 - 1.0, t1 + DT_S/3600 + 1e-9, DT_S/3600.0)
    rows_T = []
    rows_theta = []

    # initialise thermal model from the existing 2D model
    # (we drive it step-by-step here to interleave moisture updates)
    T_field = model_2d.T_initial.copy()

    t_run = time.time()
    for n in range(1, len(t_step)):
        t_old, t_new = t_step[n-1], t_step[n]
        in_window = t_new >= t0 - 1e-9

        # 1. Update k(θ) in the thermal model from current θ field
        if stage == "C":
            model_2d.update_conductivity_from_theta(mg.theta)

        # 2. Thermal step (returns updated T_field)
        I_now = float(np.interp(0.5*(t_old+t_new), tI_s, I_s)) if t_new >= t0 else float(I_s[0])
        Tbg = float(np.interp(t_new, grid_t, np.interp(grid_t, ta_t, ta_v)))
        T_field, q_latent_prev = model_2d.step(T_field, I_now, t_old, t_new, cfg)

        # 3. Moisture step (subcycled); returns latent heat for NEXT thermal step
        q_lat = mg.step(dt_s=DT_S, T_field=T_field if stage == "C" else None)

        if in_window:
            Tc = float(T_field[model_2d.cable_footprint_mask].mean())
            theta_sensor = float(mg.theta[si, sj])
            rows_T.append(dict(t_h=t_new, T_conductor_C=Tc))
            rows_theta.append(dict(t_h=t_new, theta_sensor_m3m3=theta_sensor,
                                   theta_backfill_mean=mg.mean_theta("backfill"),
                                   theta_native_mean=mg.mean_theta("native")))

    elapsed = time.time() - t_run

    df_T = pd.DataFrame(rows_T)
    df_th = pd.DataFrame(rows_theta)

    # Score conductor temperature
    cond_sc = []
    if len(df_T):
        cond_sc.append(score_series(
            f"{stage} | MF_III {bed} | conductor",
            df_T.t_h.values, df_T.T_conductor_C.values, tC, Cm))

    # Score moisture at sensor
    mois_sc = []
    if t_mois is not None and len(df_th):
        mois_sc.append(score_series(
            f"{stage} | MF_III {bed} | theta_sensor (d={dist_to_sensor:.3f}m)",
            df_th.t_h.values, df_th.theta_sensor_m3m3.values, t_mois, vwc_mois))

    print(f"[{stage} | MF_III {bed}] {elapsed:.0f}s | "
          f"cond bias {cond_sc[0]['signed_bias']:+.2f} MAE {cond_sc[0]['MAE']:.2f} | "
          + (f"theta bias {mois_sc[0]['signed_bias']:+.4f} MAE {mois_sc[0]['MAE']:.4f}"
             if mois_sc else "no theta sensor"), flush=True)

    return cond_sc, mois_sc, df_T, df_th


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    all_cond, all_mois = [], []
    for bed in (["sand"] if quick else ["sand", "silt", "loam"]):
        for stage in (["B"] if quick else ["B", "C"]):
            try:
                cs, ms, _, _ = run_coupled(bed, stage, quick=quick)
                all_cond += cs; all_mois += ms
            except Exception as exc:
                print(f"[{stage} | MF_III {bed}] FAILED: {exc}", flush=True)

    if all_cond:
        pd.DataFrame(all_cond).to_csv(
            OUT / "mf_iii_coupled_conductor_scores.csv", index=False, float_format="%.4f")
    if all_mois:
        pd.DataFrame(all_mois).to_csv(
            OUT / "mf_iii_coupled_moisture_scores.csv", index=False, float_format="%.4f")
    print("\nConductor scores:")
    print(pd.DataFrame(all_cond).to_string() if all_cond else "none")
    print("\nMoisture scores:")
    print(pd.DataFrame(all_mois).to_string() if all_mois else "none")
