"""Darmstadt MF_III configuration II same-run evaluation with the NEW hydrothermal solver (soilsens.src.physics.coupled).

Same-run inputs only: current MF_III_CL_LOAD_II (both energised MV trefoils carry it), weather block MF_III_CL, sheath-temperature
targets MF_III_CL_sheath_<bed>, moisture MF_III_CL_VWC_<bed> (near cable) and _undisturbed.  Nothing from MF_IV is used.

Declared (NOT published) geometry / state assumptions, all printed into the result files:
  - two trefoils side by side, 70 mm clear gap, apex up, lower cable axes at 0.623 m below grade;
  - bedding section 3.5 m wide x 2.5 m high (as the experiment's bedding sections), native sand below, domain to 3.0 m depth;
  - top temperature = measured air temperature, bottom = mean measured 0.8 m soil temperature, sides adiabatic (symmetry);
  - water boundaries closed (V4 reconstruction), initial moisture = mean of the first 24 h of the same bedding's undisturbed sensor;
  - 96 h warm-up at the first measured current;  scoring window hours 24..648 of the experiment;
  - sheath temperature = insulation/jacket interface of the cable chain (mean of the two adjacent nodes), averaged over the six cables;
  - moisture probe = cells within 3 cm of the point midway between the trefoils at cable-axis depth (sensor placement is "about 10 cm
    from the trefoils, between them"; exact position unpublished).
Modes: thermal_only (moisture fixed at its initial value), liquid (Richards + gravity), liquid_vapour (liquid + vapour diffusion + storage).
No parameter is tuned.  The V4 synthesis' reported MAE (silt 11.86, sand 21.48, loam 30.23 C) belongs to code that is not in this
repository; it is quoted for comparison only and is NOT reproduced here.
Usage: python mf_iii_coupled.py [--beds sand,silt,loam] [--modes thermal_only,liquid,liquid_vapour] [--end 648] [--dt 0.25]
          [--hfine 0.006] [--tag name]      (resumable: finished (bed, mode, tag) rows are skipped)
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "proposal" / "code" / "07_local_ground_model"))
import reconstruct_darmstadt as D                      # noqa: E402
from make_examples import sn, darmstadt_trefoil        # noqa: E402
from soilsens.src.physics import coupled as C          # noqa: E402
from soilsens.src.assessment.coupled_service import hyd  # noqa: E402

OUT = ROOT / "soilsens" / "results" / "darmstadt"
OUT.mkdir(parents=True, exist_ok=True)
AXIS_DEPTH = 0.623
CLEAR_GAP = 0.07
SECTION_W, BED_H, DOMAIN_H = 3.5, 2.5, 3.0
WARM_H = 96.0
THETA_INIT = "undisturbed"
# --- diagnostic hypothesis parameters (all default to the base model). They are fitted ONLY in hypothesis_tests.py on a calibration window.
FOOTPRINT_CORR = True   # cable-footprint area correction (base2 and earlier results were produced with it OFF)
PRESCRIBE_MOISTURE = False   # DIAGNOSTIC ONLY: drive ground conductivity near the cables with the MEASURED same-run moisture (no transport, no free parameter)
PRESCRIBE_R = 0.10          # m from any cable surface: zone that takes the measured near-cable (about 10 cm) sensor value
CONTACT_R = 0.0     # K m/W, extra series thermal resistance between the cable surface and the ground
LOSS_MULT = 1.0     # multiplier on all heat generation (1 = conductor losses only, as the base model)
DRY_MULT = 1.0      # multiplier on ground conductivity inside DRY_R of a cable (dry crust)
DRY_R = 0.05        # m, radius of that annulus beyond the cable outer surface
CAL_END_H = 336.0   # calibration window 24..CAL_END_H, validation window CAL_END_H..end
OVERRIDABLE = ("AXIS_DEPTH", "CLEAR_GAP", "SECTION_W", "BED_H", "DOMAIN_H", "WARM_H", "CONTACT_R", "LOSS_MULT", "DRY_MULT", "DRY_R", "CAL_END_H")


def trefoil_positions(cx, axis):
    r = D.R_S
    return [(cx, axis - np.sqrt(3.0) * r), (cx - r, axis), (cx + r, axis)]


def build(bed, t_start, t_end, h_fine, dt_h):
    T, L, W, M = D.load()
    ta_t, ta_v = D.weather(W, "MF_III_CL", "air_temperature_C")
    s8_t, s8_v = D.weather(W, "MF_III_CL", "soil_temperature_0p8m_C")
    tI, I = D.ser_of(L, "MF_III_CL_LOAD_II", "electrical_load_A")
    tI_s, I_s = D.thin(tI, np.maximum(I, 0.0), dt_h)
    m = (tI_s >= t_start - 1e-9) & (tI_s <= t_end + 1.0)
    tI_s, I_s = tI_s[m], I_s[m]
    th_und = float(M[(M.sensor_id == f"MF_III_CL_VWC_{bed}_undisturbed") & (M.elapsed_time_h <= 24)].volumetric_water_content_pct.mean() / 100)
    if THETA_INIT == "near":     # sensitivity: start the bedding at the near-cable sensor's first-day mean instead of the undisturbed sensor
        th_und = float(M[(M.sensor_id == f"MF_III_CL_VWC_{bed}") & (M.elapsed_time_h <= 24)].volumetric_water_content_pct.mean() / 100)
    sand_und = float(M[(M.sensor_id == "MF_III_CL_VWC_sand_undisturbed") & (M.elapsed_time_h <= 24)].volumetric_water_content_pct.mean() / 100)
    grid_t = np.arange(t_start - WARM_H - 2.0, t_end + 2.0, 0.5)
    prof = {"depths_m": [0.0, 0.8, 3.0], "t_h": grid_t.tolist(),
            "values": [np.interp(grid_t, ta_t, ta_v).tolist(), np.interp(grid_t, s8_t, s8_v).tolist(), [float(s8_v.mean())] * len(grid_t)],
            "unit": "C", "basis": "measured", "source": "MF_III_CL weather block; bottom constant = mean 0.8 m soil temperature (assumed)"}
    I0 = float(I_s[0])
    prev = {"current_A": D.ser([t_start - WARM_H - 2.0, t_start], [I0, I0], "A", "assumed", "first measured current of the same run"), "basis": "scenario", "source": "assumed"}
    fut = D.current_series(tI_s, I_s)
    half = 0.5 * (4 * D.R_S + CLEAR_GAP)
    pos = trefoil_positions(-half, AXIS_DEPTH) + trefoil_positions(+half, AXIS_DEPTH)
    cabs = D.cable_entries([f"C{i+1}" for i in range(6)], pos, None, "II")
    ct = darmstadt_trefoil()["cable_types"]["MV150"]
    rect = {"shape": "rectangle", "width_m": sn(SECTION_W, "m", "sourced", "Darmstadt bedding section width"), "height_m": sn(BED_H, "m", "sourced", "bedding replaced to 2.5 m"),
            "centre_offset_m": sn(0.0, "m", "assumed", "section centred"), "top_depth_m": sn(0.0, "m", "assumed", "from grade"), "material_ref": bed}
    cfg = D.base_cfg(f"MF_III_II_{bed}", cabs, ct, prof, prev, fut, (-SECTION_W / 2, SECTION_W / 2), DOMAIN_H, "adiabatic", "dirichlet_profile", "dirichlet_profile",
                     h_fine, [], sand_und, th_und, rect, native_mat="sand", burial=AXIS_DEPTH)
    cfg["domain"]["cross_section"]["h_max_m"] = 0.25
    meta = dict(theta_initial_bed=th_und, theta_initial_native=sand_und, positions=pos, current_first_A=I0)
    return cfg, tI_s, I_s, meta, (T, M)


def sheath_mean(model):
    th = model.th
    vals = []
    for ch in th.chains:
        i5, i6 = ch["idx"][5], ch["idx"][6]
        vals.append(0.5 * (th.T[i5] + th.T[i6]))
    return float(np.mean(vals))


def run_one(bed, mode, t_end, dt_h, h_fine, tag):
    t0 = time.time()
    t_start = 0.0
    cfg, tI, I, meta, (T, M) = build(bed, t_start, t_end, h_fine, dt_h)
    kw = dict(thermal_only=dict(transport=False, vapour=False), liquid=dict(transport=True, vapour=False, vapour_storage=False),
              liquid_vapour=dict(transport=True, vapour=True, vapour_storage=True))[mode]
    hm = {bed: bed, "sand": "sand"}
    mats = {n: hyd(n) for n in set(hm.values())}
    model = C.CoupledModel(cfg, hm, mats, refine=1.0, thermal_liquid=False, gravity=True, far_head=None, backfill_init="scenario", balanced=True, footprint_correction=FOOTPRINT_CORR, **kw)
    g = model.g
    if CONTACT_R > 0:
        for ch in model.th.chains:
            ch["G_surf"] = 1.0 / (1.0 / ch["G_surf"] + CONTACT_R)
    if DRY_MULT != 1.0:
        near = np.zeros((g.Ny, g.Nx), bool)
        for cx_, cy_ in [(float(c["position"]["x_m"]["value"]), float(c["position"]["depth_m"]["value"])) for c in cfg["cables"]]:
            near |= np.hypot(g.X - cx_, g.Y - cy_) <= D.R_S + DRY_R
        mult = np.ones((g.Ny, g.Nx)); mult[near & model.ground] = DRY_MULT
        model.k_field_mult = mult
    px, py = 0.0, AXIS_DEPTH
    probe = (np.hypot(g.X - px, g.Y - py) <= 0.03) & model.ground
    if not probe.any():
        d = np.hypot(g.X - px, g.Y - py); d[~model.ground] = 9; probe = d <= d.min() + 1e-9
    if PRESCRIBE_MOISTURE:
        tm_, mv_ = D.ser_of(M, f"MF_III_CL_VWC_{bed}", "volumetric_water_content_pct"); mv_ = mv_ / 100.0
        zone = np.zeros((g.Ny, g.Nx), bool)
        for c_ in cfg["cables"]:
            zone |= np.hypot(g.X - float(c_["position"]["x_m"]["value"]), g.Y - float(c_["position"]["depth_m"]["value"])) <= D.R_S + PRESCRIBE_R
        zone &= model.ground
        okc = model.tables.ok[bed]; th_valid = model.tables.th[okc]
        th_lo, th_hi = float(th_valid.min()), float(th_valid.max())
        clipped_hours = [0, 0]
    I_fn = lambda t: float(np.interp(t, tI, I)) * float(np.sqrt(LOSS_MULT))
    model.initialise(t_start - WARM_H)
    rows = []
    status = "ok"; err = None
    try:
        n = int(round((t_end + WARM_H) / dt_h))
        for k in range(n):
            if PRESCRIBE_MOISTURE:
                th_t = float(np.interp(max(model.t_h, 0.0), tm_, mv_))
                th_c = min(max(th_t, th_lo), th_hi); clipped_hours[0] += int(th_c != th_t); clipped_hours[1] += 1
                fld = model.theta0.copy(); fld[zone] = th_c
                model._apply_props(fld)
            model.step(I_fn(model.t_h + 0.5 * dt_h) if model.t_h >= t_start else I[0] * float(np.sqrt(LOSS_MULT)), dt_h)
            if model.t_h >= t_start - 1e-9:
                th_p = float((model.hy.theta[probe]).mean()) if model.transport else float(model.hy.theta[probe].mean())
                rows.append((model.t_h, sheath_mean(model), th_p, float(np.mean(list(model.th.conductor_temperatures().values())))))
    except Exception as e:                                       # keep the failure, do not hide it
        status, err = "failed", repr(e)
    res = pd.DataFrame(rows, columns=["t_h", "T_sheath_model_C", "theta_probe_model", "T_conductor_model_C"])
    runtime = time.time() - t0
    pres_info = dict(prescribed_fraction_clipped=(clipped_hours[0] / max(clipped_hours[1], 1)), prescribed_valid_range=[th_lo, th_hi]) if PRESCRIBE_MOISTURE else {}
    summ = dict(bed=bed, mode=mode, tag=tag, status=status, error=err, runtime_s=round(runtime, 1), dt_h=dt_h, h_fine_m=h_fine, t_end_h=t_end,
                n_cells=int(g.N), CONTACT_R=CONTACT_R, LOSS_MULT=LOSS_MULT, DRY_MULT=DRY_MULT, DRY_R=DRY_R, AXIS_DEPTH=AXIS_DEPTH, CLEAR_GAP=CLEAR_GAP, SECTION_W=SECTION_W, BED_H=BED_H, DOMAIN_H=DOMAIN_H, WARM_H=WARM_H, theta_init=THETA_INIT, footprint_corr=FOOTPRINT_CORR, prescribe_moisture=PRESCRIBE_MOISTURE, **pres_info, **{k: v for k, v in meta.items() if k.startswith("theta")}, current_first_A=meta["current_first_A"])
    if len(res):
        ts, sv = D.ser_of(T, f"MF_III_CL_sheath_{bed}", "temperature_C")
        sel = (ts >= 24.0) & (ts <= min(t_end, res.t_h.max()))
        ym = np.interp(ts[sel], res.t_h, res.T_sheath_model_C)
        e = ym - sv[sel]
        summ.update(n_scored=int(sel.sum()), sheath_bias_C=float(e.mean()), sheath_MAE_C=float(np.abs(e).mean()), sheath_RMSE_C=float(np.sqrt((e ** 2).mean())),
                    sheath_P90_abs_C=float(np.quantile(np.abs(e), 0.9)),
                    sheath_MAE_cal_C=float(np.abs(e[ts[sel] <= CAL_END_H]).mean()), sheath_bias_cal_C=float(e[ts[sel] <= CAL_END_H].mean()),
                    sheath_MAE_val_C=float(np.abs(e[ts[sel] > CAL_END_H]).mean()), sheath_bias_val_C=float(e[ts[sel] > CAL_END_H].mean()), measured_sheath_mean_C=float(sv[sel].mean()), model_sheath_mean_C=float(ym.mean()),
                    measured_sheath_max_C=float(sv[sel].max()), model_sheath_max_C=float(ym.max()))
        tm, mv = D.ser_of(M, f"MF_III_CL_VWC_{bed}", "volumetric_water_content_pct")
        mv = mv / 100.0
        sm = (tm >= 24.0) & (tm <= min(t_end, res.t_h.max()))
        if sm.any():
            thm = np.interp(tm[sm], res.t_h, res.theta_probe_model)
            summ.update(moisture_bias=float((thm - mv[sm]).mean()), moisture_MAE=float(np.abs(thm - mv[sm]).mean()), measured_theta_first_day=float(mv[(tm >= 0) & (tm <= 24)].mean()),
                        measured_theta_end=float(mv[sm][-48:].mean()), model_theta_probe_start=float(res.theta_probe_model.iloc[0]), model_theta_probe_end=float(res.theta_probe_model.iloc[-1]),
                        measured_drying_drop=float(mv[(tm >= 0) & (tm <= 24)].mean() - mv[sm][-48:].mean()), model_drying_drop=float(res.theta_probe_model.iloc[0] - res.theta_probe_model.iloc[-1]))
        res.to_csv(OUT / f"mf_iii_series_{bed}_{mode}_{tag}.csv", index=False, float_format="%.4f")
    return summ


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--beds", default="sand,silt,loam"); ap.add_argument("--modes", default="thermal_only,liquid,liquid_vapour")
    ap.add_argument("--end", type=float, default=648.0); ap.add_argument("--dt", type=float, default=0.25)
    ap.add_argument("--hfine", type=float, default=0.006); ap.add_argument("--tag", default="base")
    ap.add_argument("--set", action="append", default=[], help="override a declared constant, e.g. --set CLEAR_GAP=0.03")
    ap.add_argument("--no-footprint-corr", action="store_true")
    ap.add_argument("--prescribe-moisture", action="store_true")
    ap.add_argument("--theta-init", default="undisturbed", choices=["undisturbed", "near"])
    a = ap.parse_args()
    for kv in a.set:
        k, v = kv.split("="); assert k in OVERRIDABLE, k; globals()[k] = float(v)
    globals()["THETA_INIT"] = a.theta_init
    globals()["FOOTPRINT_CORR"] = not a.no_footprint_corr
    globals()["PRESCRIBE_MOISTURE"] = a.prescribe_moisture
    f = OUT / f"mf_iii_summary_{a.tag}.csv"
    done = pd.read_csv(f) if f.exists() else pd.DataFrame()
    for bed in a.beds.split(","):
        for mode in a.modes.split(","):
            if len(done) and ((done.bed == bed) & (done["mode"] == mode)).any():
                print("skip", bed, mode); continue
            s = run_one(bed, mode, a.end, a.dt, a.hfine, a.tag)
            print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()}), flush=True)
            done = pd.concat([done, pd.DataFrame([s])], ignore_index=True)
            done.to_csv(f, index=False)
