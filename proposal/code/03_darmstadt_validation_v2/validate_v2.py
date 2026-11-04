"""
validate_v2.py (revision 1) - corrected Darmstadt validation, quasi-steady, explicit sensor mapping.

Revision 1 responds to an independent review of revision 0 (kept as validate_v2_rev0_first_run.py; its outputs stay in
results/darmstadt_validation_v2/). Revision 1 writes to results/darmstadt_validation_v2_rev1/.

Changes in revision 1
  * quasi-steady filter now REQUIRES coverage: the 24 h window must span >= 23.5 h, contain no data gap > 1 h, current
    relative std < 3 %, measured temperature range inside the window < 1.0 C (not just the endpoint difference),
    |drift over 24 h| < 0.5 C, and (where moisture is used) no invalid-moisture row inside the window
  * invalid moisture is EXCLUDED from observation-driven scores: theta <= 0, theta outside the lab-curve range, or theta inside a
    gap of the lab curve (neighbouring curve points > 2 percentage points apart, where interpolation would be invention)
  * every summary row reports MAE, RMSE, 90th-percentile absolute error and the share of loaded rows used
  * "dry end" scenario is split into the lower edge of the dense part of the curve and the actual driest curve point; scenarios
    that fall inside a curve gap are labelled
  * duct diagnostic: measured pipe temperature is used as a boundary to isolate the cable-to-pipe interior
  * rho_eff is documented as an INFERRED EFFECTIVE parameter that absorbs every model error, not a measured resistivity
  * the IEC trefoil expression is marked as recalled and unverified against the standard text

Known remaining limitations
  quasi-steady (no thermal capacitance); config II has two trefoils and the second is NOT modelled; coordinates, conductor
  diameter, XLPE/PE resistivities, emissivity are inferred/assumed; moisture sensors sit ~10 cm from the cables; MF_IV and SF have
  no moisture sensors; ambient is the undisturbed 0.8 m soil temperature; natural convection in the air duct is omitted.
Run from proposal/:  python code/03_darmstadt_validation_v2/validate_v2.py
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
PROPOSAL = HERE.parents[2]
PKG = PROPOSAL.parent / "SoilSens_Ampacity_Dataset"
OUT = PROPOSAL / "results" / "darmstadt_validation_v2_rev1"
OUT.mkdir(parents=True, exist_ok=True)

R20_OHM_PER_M = 0.206e-3        # MV150 Al, paper Table 1
ALPHA_AL = 0.00403              # 1/K aluminium [assumed standard value]
Y_C = (0.22 + 0.11) / 97.02     # skin + proximity share of conductor loss, paper Table 3 (MV150)
D_COND = 0.018                  # m [inferred: 34 - 2*2.5 - 2*5.5 mm, includes semiconducting layers]
D_INS = 0.029                   # m [inferred: 34 - 2*2.5 mm]
D_CABLE = 0.034                 # m paper Table 1 (approximate)
RHO_XLPE = 3.5                  # K m/W [assumed]
RHO_PE = 3.5                    # K m/W [assumed]
RHO_PVC_DUCT = 4.8              # K m/W [assumed]
K_AIR = 0.026                   # W/(m K)
K_GROUT = 2.5                   # W/(m K) paper Sec 2.1.2 ("around 2.5")
DUCT_ID, DUCT_WALL = 0.1476, 0.0048
DUCT_OD = DUCT_ID + 2 * DUCT_WALL
DUCT_LOWER_EDGE = 0.75          # m, paper Sec 2.1.2
DUCT_CENTRE = DUCT_LOWER_EDGE - DUCT_OD / 2
T1 = RHO_XLPE / (2 * np.pi) * np.log(D_INS / D_COND)
T3 = RHO_PE / (2 * np.pi) * np.log(D_CABLE / D_INS)
GAP_PTS = 0.02                  # curve gap threshold: 2 percentage points of moisture (as a fraction)

_h = np.sqrt(3) / 2 * D_CABLE
TREFOIL = np.array([[-D_CABLE / 2, 0.633], [D_CABLE / 2, 0.633], [0.0, 0.633 - _h]])   # inferred from Fig 2 reading


def trefoil_G(coords=TREFOIL, d=D_CABLE):
    n = len(coords)
    G = np.zeros(n)
    for i in range(n):
        s = 0.0
        for j in range(n):
            if i == j:
                s += np.log(2 * coords[i, 1] / (d / 2))
            else:
                dx = coords[i, 0] - coords[j, 0]
                s += np.log(np.hypot(dx, coords[i, 1] + coords[j, 1]) / np.hypot(dx, coords[i, 1] - coords[j, 1]))
        G[i] = s / (2 * np.pi)
    return G


G_MEAN = float(trefoil_G().mean())


def q_prime(I, Tc):
    """heat per metre of ONE cable (open screen, < 20 V: conductor loss only), W/m."""
    return I ** 2 * R20_OHM_PER_M * (1 + ALPHA_AL * (Tc - 20.0)) * (1 + Y_C)


def load_tables():
    T = pd.read_csv(PKG / "02_Electricity_and_Cables" / "Experimental_Temperatures.csv", low_memory=False)
    L = pd.read_csv(PKG / "02_Electricity_and_Cables" / "Experimental_Loading.csv", low_memory=False)
    M = pd.read_csv(PKG / "01_Soil_and_Climate" / "Darmstadt_Soil_Moisture.csv", low_memory=False)
    W = pd.read_csv(PKG / "01_Soil_and_Climate" / "Darmstadt_Experiment_Weather.csv", low_memory=False)
    C = pd.read_csv(PKG / "03_Installation_and_Materials" / "Material_Curves.csv", low_memory=False)
    return T, L, M, W, C


def series(df, sensor_id, valcol):
    s = df[df.sensor_id == sensor_id][["elapsed_time_h", valcol]].dropna().sort_values("elapsed_time_h")
    assert len(s) > 0, f"no rows for sensor {sensor_id}"
    return s.rename(columns={valcol: "v"}).reset_index(drop=True)


def weather(W, exp, var):
    s = W[(W.experiment_id == exp) & (W.variable == var)][["elapsed_time_h", "value"]].dropna().sort_values("elapsed_time_h")
    assert len(s) > 0, f"no weather {var} for {exp}"
    return s.rename(columns={"value": "ta"}).reset_index(drop=True)


SENSOR_LOG = []


def log_sensor(sensor_id, s, expect_fragment):
    assert expect_fragment in sensor_id, f"{sensor_id} does not contain {expect_fragment}"
    SENSOR_LOG.append(dict(sensor_id=sensor_id, n=len(s), mean=round(s.v.mean(), 2), min=round(s.v.min(), 2), max=round(s.v.max(), 2)))


def lambda_curve(C, material_id):
    c = C[(C.material_id == material_id) & (C.curve_type == "thermal_conductivity_dryout")]
    assert len(c) > 0
    assert (c.x_unit == "%").all(), "moisture axis must be volumetric percent"
    x = c.x_value.values / 100.0
    y = c.y_value.values
    assert x.min() >= 0 and x.max() < 0.7, "moisture fraction out of range after conversion"
    assert 0.05 < np.nanmin(y) and np.nanmax(y) < 6, "conductivity out of plausible W/(m K) range"
    g = pd.DataFrame({"x": np.round(x * 200) / 200, "y": y}).groupby("x").y.median()
    # also keep the exact driest point (binning above rounds it to 0)
    dry_x, dry_y = float(x.min()), float(y[np.argmin(x)])
    xs = np.r_[dry_x, g.index.values[g.index.values > dry_x]]
    ys = np.r_[dry_y, g.values[g.index.values > dry_x]]
    return xs, ys


def lam_at(curve, theta):
    """interpolate the measured curve. Returns lambda and an 'inside curve range' flag. Evaluation outside the range uses the
    nearest end value ONLY so arrays stay defined; callers must exclude those rows from observation-driven scores."""
    xs, ys = curve
    theta = np.asarray(theta, float)
    inr = (theta >= xs.min()) & (theta <= xs.max())
    return np.interp(theta, xs, ys), inr


def in_curve_gap(curve, theta):
    """True where theta lies between two curve points more than GAP_PTS apart (interpolation would be invented)."""
    xs, _ = curve
    theta = np.asarray(theta, float)
    j = np.clip(np.searchsorted(xs, theta), 1, len(xs) - 1)
    inside = (theta >= xs.min()) & (theta <= xs.max())
    return inside & ((xs[j] - xs[j - 1]) > GAP_PTS) & (theta > xs[j - 1]) & (theta < xs[j])


def align(cable, other, tol_h):
    return pd.merge_asof(cable.sort_values("elapsed_time_h"), other.sort_values("elapsed_time_h"),
                         on="elapsed_time_h", direction="nearest", tolerance=tol_h)


def quasi_steady(df, tcol, icol, bad=None, window_h=24.0, irel=0.03, dT=0.5, dTrange=1.0, max_gap_h=1.0, min_span_h=23.5):
    """Rule fixed before comparing; requires coverage (span, max gap), steadiness THROUGHOUT the window (current, temperature
    range) and the endpoint drift, and optionally that no flagged-bad row lies in the window."""
    t = df.elapsed_time_h.values
    idx = pd.to_timedelta(t, unit="h")
    I = pd.Series(df[icol].values, index=idx)
    T = pd.Series(df[tcol].values, index=idx)
    w = f"{int(window_h)}h"
    rel = (I.rolling(w).std() / I.rolling(w).mean().abs()).values
    trange = (T.rolling(w).max() - T.rolling(w).min()).values
    maxgap = pd.Series(np.r_[np.nan, np.diff(t)], index=idx).rolling(w).max().values
    span = t - pd.Series(t, index=idx).rolling(w).min().values
    back = T.reindex(idx - pd.Timedelta(hours=window_h), method="nearest", tolerance=pd.Timedelta(minutes=15)).values
    drift = T.values - back
    ok = (rel < irel) & (trange < dTrange) & (maxgap <= max_gap_h) & (span >= min_span_h) & (np.abs(drift) < dT) & (df[icol].values > 50)
    if bad is not None:
        ok &= (pd.Series(np.asarray(bad, float), index=idx).rolling(w).max().values == 0)
    return ok


def cond_from_sheath(I, Ts, iters=30):
    Tc = Ts.copy()
    for _ in range(iters):
        Tc = Ts + q_prime(I, Tc) * T1
    return Tc


def sheath_model(I, ta, rho, iters=60):
    Ts = ta.copy()
    for _ in range(iters):
        Ts = ta + q_prime(I, cond_from_sheath(I, Ts)) * (rho * G_MEAN + T3)
    return Ts


def conductor_model(I, ta, rho, iters=40):
    Tc = ta.copy()
    for _ in range(iters):
        Tc = ta + q_prime(I, Tc) * (rho * G_MEAN + T1 + T3)
    return Tc


def rho_eff_from_sheath(I, ta, Ts):
    """INFERRED EFFECTIVE resistivity: the value that would make this model reproduce the measurement. It absorbs every model
    error (neighbour heating, geometry, ambient, transients, material assumptions); it is not a measured resistivity."""
    q = q_prime(I, cond_from_sheath(I, Ts))
    return ((Ts - ta) / q - T3) / G_MEAN


def rho_eff_from_conductor(I, ta, Tc):
    return ((Tc - ta) / q_prime(I, Tc) - T1 - T3) / G_MEAN


def stats(model, meas):
    d = np.asarray(model, float) - np.asarray(meas, float)
    return dict(n=int(len(d)), mean_signed_C=float(d.mean()), MAE_C=float(np.abs(d).mean()),
                RMSE_C=float(np.sqrt((d ** 2).mean())), P90_abs_err_C=float(np.quantile(np.abs(d), 0.9)),
                mean_meas_C=float(np.mean(meas)), mean_model_C=float(np.mean(model)))


def run_tests():
    ta = np.array([10.0, 15.0])
    assert np.allclose(sheath_model(np.zeros(2), ta, 1.0), ta)
    assert np.allclose(conductor_model(np.zeros(2), ta, 1.0), ta)
    t = conductor_model(np.array([100., 200., 300.]), np.full(3, 10.0), 1.0)
    assert np.all(np.diff(t) > 0)
    assert conductor_model(np.array([250.]), np.array([10.]), 2.0) > conductor_model(np.array([250.]), np.array([10.]), 1.0)
    g1 = trefoil_G(np.array([[0.0, 0.8]]))[0]
    assert abs(g1 - np.log(2 * 0.8 / (D_CABLE / 2)) / (2 * np.pi)) < 1e-12
    ta = np.array([12.0]); I = np.array([280.0])
    assert abs(rho_eff_from_sheath(I, ta, sheath_model(I, ta, 1.3))[0] - 1.3) < 1e-6
    assert abs(rho_eff_from_conductor(I, ta, conductor_model(I, ta, 0.9))[0] - 0.9) < 1e-6
    assert abs(DUCT_CENTRE - (0.75 - 0.0786)) < 1e-4 and DUCT_CENTRE < DUCT_LOWER_EDGE
    try:
        lambda_curve(pd.DataFrame({"material_id": ["X"], "curve_type": ["thermal_conductivity_dryout"],
                                   "x_unit": ["%"], "x_value": [3000.0], "y_value": [1.0]}), "X")
        raise SystemExit("unit guard failed to trigger")
    except AssertionError:
        pass
    # quasi-steady coverage test: a window with a 3 h gap must be rejected, an equal gap-free window accepted
    tt = np.arange(0, 60, 1 / 6.0)
    d = pd.DataFrame({"elapsed_time_h": tt, "I": 300.0, "T": 50.0})
    assert quasi_steady(d, "T", "I")[-1]
    d2 = d[~((d.elapsed_time_h > 50) & (d.elapsed_time_h < 53))].reset_index(drop=True)
    assert not quasi_steady(d2, "T", "I")[np.where(d2.elapsed_time_h.values > 53.2)[0][0]], "gap must reject window"
    d3 = d.copy(); d3.loc[(d3.elapsed_time_h > 40) & (d3.elapsed_time_h < 41), "T"] = 53.0     # excursion inside the window, same endpoints
    assert not quasi_steady(d3, "T", "I")[np.where(d3.elapsed_time_h.values > 59)[0][0]], "inner excursion must reject window"
    # curve gap detector
    cv = (np.array([0.0004, 0.18, 0.19, 0.2]), np.array([0.4, 1.0, 1.1, 1.2]))
    assert in_curve_gap(cv, [0.05])[0] and not in_curve_gap(cv, [0.185])[0]
    # IEC touching-trefoil expression T4=(1.5/pi) rho (ln 2u - 0.630): recalled from the standard, NOT verified against its text;
    # used only as a plausibility cross-check of the superposition geometry factor (tolerance 10 %).
    Lc = float(TREFOIL[:, 1].mean()); u = 2 * Lc / D_CABLE
    g_iec = 1.5 / np.pi * (np.log(2 * u) - 0.630)
    assert abs(G_MEAN / g_iec - 1) < 0.10
    print("[tests] all passed (T1=%.4f T3=%.4f G_mean=%.4f; recalled-IEC-form %.4f, unverified)" % (T1, T3, G_MEAN, g_iec))


def subsets(df, extra_ok=None):
    loaded = df.I > 50
    out = [("all loaded rows" + (", valid moisture only" if extra_ok is not None else ""), loaded & (extra_ok if extra_ok is not None else True)),
           ("quasi-steady" + (", valid moisture only" if extra_ok is not None else ""), df.qs & (extra_ok if extra_ok is not None else True))]
    return out, int(loaded.sum())


def run_mf_iii(T, L, M, W, C, rows):
    exp = "MF_III_CL"
    cur = series(L, "MF_III_CL_LOAD_II", "electrical_load_A").rename(columns={"v": "I"})
    ta = weather(W, exp, "soil_temperature_0p8m_C")
    log_sensor("MF_III_CL_LOAD_II", cur.rename(columns={"I": "v"}), "LOAD_II")
    for bed, mat in [("silt", "DARM_SILT"), ("sand", "DARM_SAND"), ("loam", "DARM_LOAM")]:
        sid, vid = f"MF_III_CL_sheath_{bed}", f"MF_III_CL_VWC_{bed}"
        Ts = series(T, sid, "temperature_C"); log_sensor(sid, Ts, bed)
        V = series(M, vid, "volumetric_water_content_pct"); log_sensor(vid, V, bed)
        df = align(cur, Ts.rename(columns={"v": "Ts"}), 0.05)
        df = align(df, V.rename(columns={"v": "vwc_pct"}), 0.26)
        df = align(df, ta, 0.51).dropna(subset=["I", "Ts", "vwc_pct", "ta"]).reset_index(drop=True)
        df["theta"] = df.vwc_pct / 100.0
        curve = lambda_curve(C, mat)
        lam, inr = lam_at(curve, df.theta.values)
        df["in_curve_range"] = inr
        df["in_curve_gap"] = in_curve_gap(curve, df.theta.values)
        df["valid_moisture"] = (df.theta > 0) & df.in_curve_range & ~df.in_curve_gap
        df["qs"] = quasi_steady(df, "Ts", "I", bad=~df.valid_moisture.values)
        df["rho_curve"] = 1.0 / lam
        df["Ts_model"] = sheath_model(df.I.values, df.ta.values, df.rho_curve.values)
        df["rho_eff_inferred"] = rho_eff_from_sheath(df.I.values, df.ta.values, df.Ts.values)
        df.to_csv(OUT / f"mf_iii_{bed}.csv", index=False)
        subs, nloaded = subsets(df, extra_ok=df.valid_moisture.values)
        for lab, m in subs:
            d = df[m]
            base = dict(case=f"MF_III config II sheath {bed}", subset=lab, n_loaded=nloaded,
                        n_invalid_moisture_in_loaded=int(((df.I > 50) & ~df.valid_moisture).sum()))
            if len(d) < 5:
                rows.append({**base, "n": len(d)}); continue
            rows.append({**base, **stats(d.Ts_model, d.Ts), "share_of_loaded": len(d) / nloaded, "mean_theta": d.theta.mean(),
                         "mean_rho_curve_Ccm_W": 100 * d.rho_curve.mean(), "rho_eff_inferred_median_Ccm_W": 100 * d.rho_eff_inferred.median()})


def mf_iv_scenarios(M, vwc_bed, curve):
    xs, _ = curve
    scen = []
    if vwc_bed:
        und = series(M, f"MF_III_CL_VWC_{vwc_bed}_undisturbed", "volumetric_water_content_pct").v.median() / 100.0
        nc = series(M, f"MF_III_CL_VWC_{vwc_bed}", "volumetric_water_content_pct").v.median() / 100.0
        scen += [("undisturbed-bedding moisture, MF_III sensor of another run", und), ("near-cable moisture, MF_III sensor of another run", nc)]
    else:
        scen += [("curve median", float(np.median(xs)))]
    dense = xs[xs > xs.min()]
    scen += [("lower edge of the dense part of the lab curve (5th pct of points; NOT the driest point)", float(np.percentile(dense, 5))),
             ("driest point of the lab curve (isolated point; a large gap separates it from the next)", float(xs.min()))]
    return scen


def run_mf_iv(T, L, M, W, C, rows):
    exp, load_id = "MF_IV_CL", "MF_IV_CL_LOAD_IV"
    cur = series(L, load_id, "electrical_load_A").rename(columns={"v": "I"}); log_sensor(load_id, cur.rename(columns={"I": "v"}), "LOAD_IV")
    ta = weather(W, exp, "soil_temperature_0p8m_C")
    for bed, mat, vwc_bed in [("silt", "DARM_SILT", "silt"), ("sand", "DARM_SAND", "sand"), ("loam", "DARM_LOAM", "loam"),
                              ("fluidized_backfill", "DARM_FBF", None)]:
        sid = f"{exp}_conductor_{bed}"
        Tc = series(T, sid, "temperature_C"); log_sensor(sid, Tc, bed)
        df = align(cur, Tc.rename(columns={"v": "Tc"}), 0.05)
        df = align(df, ta, 0.51).dropna(subset=["I", "Tc", "ta"]).reset_index(drop=True)
        df["qs"] = quasi_steady(df, "Tc", "I")
        curve = lambda_curve(C, mat)
        df["rho_eff_inferred"] = rho_eff_from_conductor(df.I.values, df.ta.values, df.Tc.values)
        scen = mf_iv_scenarios(M, vwc_bed, curve)
        for k, (slab, th) in enumerate(scen):
            lam_s, _ = lam_at(curve, np.array([th]))
            df[f"Tc_model_{k}"] = conductor_model(df.I.values, df.ta.values, np.full(len(df), 1 / lam_s[0]))
        df.to_csv(OUT / f"mf_iv_{bed}.csv", index=False)
        subs, nloaded = subsets(df)
        for lab, m in subs:
            d = df[m]
            if len(d) < 5:
                rows.append(dict(case=f"MF_IV conductor {bed}", subset=lab, n=len(d), n_loaded=nloaded)); continue
            for k, (slab, th) in enumerate(scen):
                lam_s, _ = lam_at(curve, np.array([th])); gap = bool(in_curve_gap(curve, np.array([th]))[0])
                rows.append(dict(case=f"MF_IV conductor {bed} [{slab}; theta={th:.3f}; rho={100/lam_s[0]:.0f}{'; INSIDE CURVE GAP' if gap else ''}]",
                                 subset=lab, n_loaded=nloaded, share_of_loaded=len(d) / nloaded, **stats(d[f"Tc_model_{k}"], d.Tc),
                                 scenario_theta=th, scenario_rho_Ccm_W=100 / lam_s[0],
                                 rho_eff_inferred_median_Ccm_W=100 * d.rho_eff_inferred.median()))


def run_sf(T, L, M, W, C, rows):
    exp = "SF_V_VI"
    ta = weather(W, exp, "soil_temperature_0p8m_C")
    curve = lambda_curve(C, "DARM_SAND")
    sc = {"undisturbed-sand mean": series(M, "MF_III_CL_VWC_sand_undisturbed", "volumetric_water_content_pct").v.mean() / 100,
          "near-cable dried sand mean": series(M, "MF_III_CL_VWC_sand", "volumetric_water_content_pct").v.mean() / 100}
    Rw = RHO_PVC_DUCT / (2 * np.pi) * np.log(DUCT_OD / DUCT_ID)
    ln_g = np.log(2 * DUCT_CENTRE / DUCT_OD) / (2 * np.pi)
    bundle_d = D_CABLE * (1 + 2 / np.sqrt(3))
    R_air_cond = np.log(DUCT_ID / bundle_d) / (2 * np.pi * K_AIR)
    sigma, eps, Tm = 5.67e-8, 0.9, 333.0
    eps_eff = 1.0 / (1.0 / eps + (bundle_d / DUCT_ID) * (1.0 / eps - 1.0))
    R_rad = 1.0 / (4 * sigma * eps_eff * Tm ** 3 * np.pi * bundle_d)
    R_air = 1.0 / (1.0 / R_air_cond + 1.0 / R_rad)          # conduction || radiation, natural convection omitted
    R_grout = np.log(DUCT_ID / bundle_d) / (2 * np.pi * K_GROUT)
    for cfg, load_id, cond_id, pipe_id, interiors in [
        ("V", "SF_V_VI_LOAD_V", "SF_V_VI_config_V_conductor", "SF_V_VI_config_V_protection_pipe",
         {"air: no interior resistance (lower bound)": 0.0, "air: conduction+radiation, no convection (upper bound)": R_air}),
        ("VI", "SF_V_VI_LOAD_VI", "SF_V_VI_config_VI_conductor", "SF_V_VI_config_VI_protection_pipe", {"grout, conduction": R_grout})]:
        cur = series(L, load_id, "electrical_load_A").rename(columns={"v": "I"}); log_sensor(load_id, cur.rename(columns={"I": "v"}), "LOAD_" + cfg)
        Tc = series(T, cond_id, "temperature_C"); log_sensor(cond_id, Tc, f"config_{cfg}_conductor")
        Tp = series(T, pipe_id, "temperature_C"); log_sensor(pipe_id, Tp, f"config_{cfg}_protection_pipe")
        df = align(cur, Tc.rename(columns={"v": "Tc"}), 0.03)
        df = align(df, Tp.rename(columns={"v": "Tp"}), 0.03)
        df = align(df, ta, 0.51).dropna(subset=["I", "Tc", "Tp", "ta"]).reset_index(drop=True)
        df["qs"] = quasi_steady(df, "Tc", "I")
        q = q_prime(df.I.values, df.Tc.values)
        qb = 3 * q
        df["rho_eff_from_pipe_inferred"] = (df.Tp.values - df.ta.values) / qb / ln_g
        df["internal_rise_meas"] = df.Tc.values - df.Tp.values
        df["R_interior_eff_inferred"] = ((df.internal_rise_meas.values - q * (T1 + T3)) / qb) - Rw      # bundle->pipe inner wall
        for sname, th in sc.items():
            lam, _ = lam_at(curve, np.array([th])); rho = 1 / lam[0]
            for iname, Rint in interiors.items():
                Tcm = df.ta.values.copy()
                for _ in range(40):
                    qq = q_prime(df.I.values, Tcm)
                    Tcm = df.ta.values + 3 * qq * (rho * ln_g + Rw + Rint) + qq * (T1 + T3)
                df[f"Tc_model[{sname}|{iname}]"] = Tcm
            df[f"Tpipe_model[{sname}]"] = df.ta.values + qb * rho * ln_g
        for iname, Rint in interiors.items():                       # internal-only diagnostic: measured pipe temperature as boundary
            df[f"Tc_from_measured_pipe[{iname}]"] = df.Tp.values + qb * (Rw + Rint) + q * (T1 + T3)
        df.to_csv(OUT / f"sf_{cfg}.csv", index=False)
        subs, nloaded = subsets(df)
        for lab, m in subs:
            d = df[m]
            if len(d) < 5:
                rows.append(dict(case=f"SF config {cfg}", subset=lab, n=len(d), n_loaded=nloaded)); continue
            share = len(d) / nloaded
            for sname, th in sc.items():
                lam, _ = lam_at(curve, np.array([th])); rho = 1 / lam[0]; gap = bool(in_curve_gap(curve, np.array([th]))[0])
                tag = f"sand {sname}, theta={th:.3f}, rho={100*rho:.0f}{'; INSIDE CURVE GAP' if gap else ''}"
                for iname in interiors:
                    rows.append(dict(case=f"SF {cfg} conductor [{tag} | {iname}]", subset=lab, n_loaded=nloaded, share_of_loaded=share,
                                     **stats(d[f"Tc_model[{sname}|{iname}]"], d.Tc)))
                rows.append(dict(case=f"SF {cfg} PIPE SURFACE [{tag}]", subset=lab, n_loaded=nloaded, share_of_loaded=share,
                                 **stats(d[f"Tpipe_model[{sname}]"], d.Tp), rho_eff_inferred_median_Ccm_W=100 * d.rho_eff_from_pipe_inferred.median()))
            for iname, Rint in interiors.items():
                rows.append(dict(case=f"SF {cfg} INTERNAL ONLY (measured pipe T as boundary) [{iname}; model R_int={Rint:.3f} K m/W]",
                                 subset=lab, n_loaded=nloaded, share_of_loaded=share, **stats(d[f"Tc_from_measured_pipe[{iname}]"], d.Tc),
                                 measured_internal_rise_C=float(d.internal_rise_meas.mean()),
                                 R_interior_eff_inferred_median_Kmperw=float(d.R_interior_eff_inferred.median()), R_interior_model_Kmperw=Rint))


def main():
    run_tests()
    T, L, M, W, C = load_tables()
    rows = []
    run_mf_iii(T, L, M, W, C, rows)
    run_mf_iv(T, L, M, W, C, rows)
    run_sf(T, L, M, W, C, rows)
    pd.DataFrame(SENSOR_LOG).to_csv(OUT / "sensors_used.csv", index=False)
    summ = pd.DataFrame(rows)
    summ.to_csv(OUT / "validation_v2_summary.csv", index=False, float_format="%.3f")
    pd.set_option("display.width", 300); pd.set_option("display.max_colwidth", 140); pd.set_option("display.max_rows", 300)
    print("\n== sensors used ==")
    print(pd.DataFrame(SENSOR_LOG).to_string(index=False))
    cols = [c for c in ["case", "subset", "n", "n_loaded", "mean_signed_C", "MAE_C", "RMSE_C", "P90_abs_err_C", "mean_meas_C", "mean_model_C"] if c in summ.columns]
    print("\n== summary (negative signed error = model colder than measurement) ==")
    print(summ[summ.subset.str.startswith("quasi")][cols].round(1).to_string(index=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
