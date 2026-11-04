"""
validate_v2.py - corrected Darmstadt validation (quasi-steady, explicit sensor mapping).

Replaces the mapping logic of validate_mf_iii.py / validate_sf_v_vi.py / validate_mf_iv.py.
The OLD scripts and their saved results are kept untouched as evidence of the earlier state.

What changed (each item fixes a finding in V4_CLARIFICATION_RESPONSE.md):
  * sensors are chosen by explicit sensor_id from the cleaned dataset package, never "first column containing ..."
  * every sensor used is printed (mean / min / max) and asserted to match its bedding
  * moisture is converted % -> m3/m3 and range-checked; no silent clipping; no 0.20 fallback
  * conductivity comes from the MEASURED lab curve of the same bedding (thermal_conductivity_dryout), not Johansen defaults
  * each configuration uses its OWN current (SF: LOAD_V for V, LOAD_VI for VI)
  * duct centre depth = lower outer edge - OD/2
  * MV150 loss model from the paper (open screen, <20 V): conductor loss only, skin+proximity from paper Table 3,
    jacket (T3) and insulation (T1) resistances included; resistance at the actual conductor temperature
  * trefoil earth resistance from line-source superposition with images (Kennelly) at explicit inferred coordinates
  * duct interior is represented (air: bounded; grout: conduction), not a pipe-wall proxy
  * quasi-steady rows only (constant current and small temperature drift over 24 h), selected BEFORE comparing
  * outputs include the effective soil resistivity the measurement would require, to compare with the lab curve

Known remaining limitations (also written into the summary):
  * quasi-steady, not transient; no thermal capacitance
  * config II has two trefoils; spacing is only in the paper's figures, so the second trefoil's mutual heating is NOT included
  * trefoil coordinates, conductor diameter (18 mm incl. semiconducting layers) and PE/XLPE resistivities are inferred or assumed
  * moisture is measured ~10 cm from the cables, not at the cable surface
  * undisturbed 0.8 m soil temperature is used as ambient
Run from the proposal/ directory:  python code/03_darmstadt_validation_v2/validate_v2.py
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
PROPOSAL = HERE.parents[2]
PKG = PROPOSAL.parent / "SoilSens_Ampacity_Dataset"
OUT = PROPOSAL / "results" / "darmstadt_validation_v2"
OUT.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------- constants (source in comment)
R20_OHM_PER_M = 0.206e-3        # MV150 Al, paper Table 1 (0.206 ohm/km at 20 C)
ALPHA_AL = 0.00403              # 1/K, aluminium, standard value [assumed]
Y_C = (0.22 + 0.11) / 97.02     # skin + proximity as fraction of conductor loss, paper Table 3 (MV150)
D_COND = 0.018                  # m, 34 - 2*2.5 - 2*5.5 mm, includes semiconducting layers [inferred]
D_INS = 0.029                   # m, diameter over insulation = 34 - 2*2.5 mm [inferred]
D_CABLE = 0.034                 # m, paper Table 1 (approximate)
RHO_XLPE = 3.5                  # K m/W [assumed, N-M Table 6 value used in earlier code]
RHO_PE = 3.5                    # K m/W jacket [assumed]
RHO_PVC_DUCT = 4.8              # K m/W [assumed, as in earlier code: 480 C cm/W]
K_AIR = 0.026                   # W/(m K)
K_GROUT = 2.5                   # W/(m K), paper Sec 2.1.2 ("around 2.5")
DUCT_ID, DUCT_WALL = 0.1476, 0.0048
DUCT_OD = DUCT_ID + 2 * DUCT_WALL
DUCT_LOWER_EDGE = 0.75          # m, lower outer edge of duct to surface (paper Sec 2.1.2)
DUCT_CENTRE = DUCT_LOWER_EDGE - DUCT_OD / 2          # CORRECTED sign (old code added OD/2)
T1 = RHO_XLPE / (2 * np.pi) * np.log(D_INS / D_COND)  # insulation, K m/W
T3 = RHO_PE / (2 * np.pi) * np.log(D_CABLE / D_INS)   # jacket, K m/W

# trefoil coordinates (lateral x, depth y) in metres, inferred from the paper's Fig 2 reading:
# bundle underside 0.650 m -> two lower cable centres 0.633 m, upper 0.604 m
_h = np.sqrt(3) / 2 * D_CABLE
TREFOIL = np.array([[-D_CABLE / 2, 0.633], [D_CABLE / 2, 0.633], [0.0, 0.633 - _h]])


def trefoil_G(coords=TREFOIL, d=D_CABLE):
    """Geometry factor G (dimensionless/2pi) so that surface temperature rise of cable i = q' * rho * G_i.
    Kennelly superposition with isothermal-surface images; identical cables, equal loss q'."""
    n = len(coords)
    G = np.zeros(n)
    for i in range(n):
        s = 0.0
        for j in range(n):
            if i == j:
                s += np.log(2 * coords[i, 1] / (d / 2))
            else:
                dx = coords[i, 0] - coords[j, 0]
                r = np.hypot(dx, coords[i, 1] - coords[j, 1])
                rp = np.hypot(dx, coords[i, 1] + coords[j, 1])
                s += np.log(rp / r)
        G[i] = s / (2 * np.pi)
    return G


G_TREFOIL = trefoil_G()
G_MEAN = float(G_TREFOIL.mean())


def q_prime(I, Tc):
    """conductor heat per metre of ONE cable, W/m (open screen, <20 V: no screen/dielectric loss)."""
    return I ** 2 * R20_OHM_PER_M * (1 + ALPHA_AL * (Tc - 20.0)) * (1 + Y_C)


# ----------------------------------------------------------------------------- data access with checks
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
    SENSOR_LOG.append(dict(sensor_id=sensor_id, n=len(s), mean=round(s.v.mean(), 2), min=round(s.v.min(), 2),
                           max=round(s.v.max(), 2)))


def lambda_curve(C, material_id):
    c = C[(C.material_id == material_id) & (C.curve_type == "thermal_conductivity_dryout")]
    assert len(c) > 0
    assert (c.x_unit == "%").all(), "moisture axis must be volumetric percent"
    x = c.x_value.values / 100.0                      # % -> m3/m3 (explicit)
    y = c.y_value.values                              # W/(m K)
    assert x.min() >= 0 and x.max() < 0.7, "moisture fraction out of range after conversion"
    assert 0.05 < np.nanmin(y) and np.nanmax(y) < 6, "conductivity out of plausible W/(m K) range"
    g = pd.DataFrame({"x": np.round(x * 200) / 200, "y": y}).groupby("x").y.median()
    return g.index.values, g.values


def lam_at(curve, theta):
    """interpolate measured conductivity; returns (lambda, in_range_flag). No clipping of theta is hidden:
    out-of-range values are flagged and evaluated at the nearest curve end."""
    xs, ys = curve
    theta = np.asarray(theta, float)
    inr = (theta >= xs.min()) & (theta <= xs.max())
    return np.interp(theta, xs, ys), inr


def align(cable, other, tol_h):
    a = cable.sort_values("elapsed_time_h")
    b = other.sort_values("elapsed_time_h")
    return pd.merge_asof(a, b, on="elapsed_time_h", direction="nearest", tolerance=tol_h)


def quasi_steady(df, tcol, icol, window_h=24.0, irel=0.03, dT=0.5):
    """Rule fixed BEFORE comparing: current relative std < 3 % over 24 h and measured temperature drift < 0.5 C / 24 h."""
    idx = pd.to_timedelta(df.elapsed_time_h.values, unit="h")
    I = pd.Series(df[icol].values, index=idx)
    T = pd.Series(df[tcol].values, index=idx)
    w = f"{int(window_h)}h"
    rel = I.rolling(w).std() / I.rolling(w).mean().abs()
    back = T.reindex(idx - pd.Timedelta(hours=window_h), method="nearest", tolerance=pd.Timedelta(minutes=15))
    drift = (T.values - back.values)
    ok = (rel.values < irel) & (np.abs(drift) < dT) & (df[icol].values > 50)
    return ok


# ----------------------------------------------------------------------------- models (vectorised)
def cond_from_sheath(I, Ts, iters=30):
    """conductor temperature consistent with its own loss: Tc = Ts + q'(Tc) * T1."""
    Tc = Ts.copy()
    for _ in range(iters):
        Tc = Ts + q_prime(I, Tc) * T1
    return Tc


def sheath_model(I, ta, rho, iters=60):
    """sheath temperature of a trefoil cable (mean over the three cables), quasi-steady.
    Ts = ta + q'(Tc) * (rho*G + T3) with Tc = Ts + q'(Tc)*T1 solved consistently."""
    Ts = ta.copy()
    for _ in range(iters):
        Tc = cond_from_sheath(I, Ts)
        Ts = ta + q_prime(I, Tc) * (rho * G_MEAN + T3)
    return Ts


def conductor_model(I, ta, rho, iters=40):
    Tc = ta.copy()
    for _ in range(iters):
        q = q_prime(I, Tc)
        Tc = ta + q * (rho * G_MEAN + T1 + T3)
    return Tc


def rho_eff_from_sheath(I, ta, Ts):
    Tc = cond_from_sheath(I, Ts)
    q = q_prime(I, Tc)
    return ((Ts - ta) / q - T3) / G_MEAN


def rho_eff_from_conductor(I, ta, Tc):
    q = q_prime(I, Tc)
    return ((Tc - ta) / q - T1 - T3) / G_MEAN


def stats(model, meas):
    d = model - meas
    return dict(n=int(len(d)), mean_signed_C=float(d.mean()), MAE_C=float(d.abs().mean()),
                RMSE_C=float(np.sqrt((d ** 2).mean())), mean_meas_C=float(meas.mean()), mean_model_C=float(model.mean()),
                mean_pct=float((100 * d / meas).mean()))


# ----------------------------------------------------------------------------- self tests
def run_tests():
    # 1 zero current returns ambient
    ta = np.array([10.0, 15.0])
    assert np.allclose(sheath_model(np.zeros(2), ta, 1.0), ta), "zero load must return ambient"
    assert np.allclose(conductor_model(np.zeros(2), ta, 1.0), ta)
    # 2 monotonic in current and in resistivity
    I = np.array([100., 200., 300.])
    t = conductor_model(I, np.full(3, 10.0), 1.0)
    assert np.all(np.diff(t) > 0)
    assert conductor_model(np.array([250.]), np.array([10.]), 2.0) > conductor_model(np.array([250.]), np.array([10.]), 1.0)
    # 3 single-cable Kennelly limit equals ln(2L/r)/2pi
    g1 = trefoil_G(np.array([[0.0, 0.8]]))[0]
    assert abs(g1 - np.log(2 * 0.8 / (D_CABLE / 2)) / (2 * np.pi)) < 1e-12
    # 4 round trip of effective resistivity
    ta = np.array([12.0]); I = np.array([280.0])
    Ts = sheath_model(I, ta, 1.3)
    assert abs(rho_eff_from_sheath(I, ta, Ts)[0] - 1.3) < 1e-6
    Tc = conductor_model(I, ta, 0.9)
    assert abs(rho_eff_from_conductor(I, ta, Tc)[0] - 0.9) < 1e-6
    # 5 duct centre depth sign
    assert abs(DUCT_CENTRE - (0.75 - 0.0786)) < 1e-4 and DUCT_CENTRE < DUCT_LOWER_EDGE
    # 6 unit conversion guard
    try:
        lambda_curve(pd.DataFrame({"material_id": ["X"], "curve_type": ["thermal_conductivity_dryout"],
                                   "x_unit": ["%"], "x_value": [3000.0], "y_value": [1.0]}), "X")
        raise SystemExit("unit guard failed to trigger")
    except AssertionError:
        pass
    # 7 cross-check of the trefoil earth-resistance geometry factor against the IEC 60287-2-1 touching-trefoil expression
    #   T4 = (1.5/pi) * rho * (ln(2u) - 0.630),  u = 2L/De   (formula recalled from the standard; agreement within 10 % required)
    L_c = float(TREFOIL[:, 1].mean()); u = 2 * L_c / D_CABLE
    g_iec = 1.5 / np.pi * (np.log(2 * u) - 0.630)
    assert abs(G_MEAN / g_iec - 1) < 0.10, f"trefoil G {G_MEAN:.3f} vs IEC-form {g_iec:.3f}"
    print("[tests] all passed  (T1=%.4f T3=%.4f G_mean=%.4f vs IEC-form %.4f K m/W)" % (T1, T3, G_MEAN, g_iec))


# ----------------------------------------------------------------------------- experiments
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
        df = align(df, V.rename(columns={"v": "vwc_pct"}), 0.26)      # VWC every 30 min
        df = align(df, ta, 0.51).dropna(subset=["I", "Ts", "vwc_pct", "ta"])
        df["theta"] = df.vwc_pct / 100.0                               # % -> m3/m3
        df["qs"] = quasi_steady(df, "Ts", "I")
        curve = lambda_curve(C, mat)
        lam, inr = lam_at(curve, df.theta.values)
        df["rho_curve"] = 1.0 / lam
        df["in_curve_range"] = inr
        df["Ts_model"] = sheath_model(df.I.values, df.ta.values, df.rho_curve.values)
        df["rho_eff"] = rho_eff_from_sheath(df.I.values, df.ta.values, df.Ts.values)
        df.to_csv(OUT / f"mf_iii_{bed}.csv", index=False)
        for lab, m in [("all rows I>50 A", df.I > 50), ("quasi-steady", df.qs)]:
            d = df[m]
            if len(d) < 5:
                rows.append(dict(case=f"MF_III config II sheath {bed}", subset=lab, n=len(d))); continue
            r = dict(case=f"MF_III config II sheath {bed}", subset=lab, **stats(d.Ts_model, d.Ts),
                     mean_theta=d.theta.mean(), mean_rho_curve_Ccm_W=100 * d.rho_curve.mean(),
                     rho_eff_median_Ccm_W=100 * d.rho_eff.median(), frac_theta_outside_curve=float((~d.in_curve_range).mean()))
            rows.append(r)


def run_mf_iv(T, L, M, W, C, rows):
    for exp, load_id in [("MF_IV_CL", "MF_IV_CL_LOAD_IV")]:
        cur = series(L, load_id, "electrical_load_A").rename(columns={"v": "I"}); log_sensor(load_id, cur.rename(columns={"I": "v"}), "LOAD_IV")
        ta = weather(W, exp, "soil_temperature_0p8m_C")
        for bed, mat, vwc_bed in [("silt", "DARM_SILT", "silt"), ("sand", "DARM_SAND", "sand"), ("loam", "DARM_LOAM", "loam"),
                                  ("fluidized_backfill", "DARM_FBF", None)]:
            sid = f"{exp}_conductor_{bed}"
            Tc = series(T, sid, "temperature_C"); log_sensor(sid, Tc, bed)
            df = align(cur, Tc.rename(columns={"v": "Tc"}), 0.05)
            df = align(df, ta, 0.51).dropna(subset=["I", "Tc", "ta"])
            df["qs"] = quasi_steady(df, "Tc", "I")
            curve = lambda_curve(C, mat)
            xs, ys = curve
            scen = []   # (label, theta)  - none of these is measured at the MF_IV cables; all are labelled scenarios
            if vwc_bed:
                nc = series(M, f"MF_III_CL_VWC_{vwc_bed}", "volumetric_water_content_pct").v.median() / 100.0
                und = series(M, f"MF_III_CL_VWC_{vwc_bed}_undisturbed", "volumetric_water_content_pct").v.median() / 100.0
                scen += [("undisturbed-bedding moisture (MF_III sensor, different run)", und),
                         ("near-cable moisture (MF_III sensor, different run)", nc)]
            else:
                scen += [("curve median", float(np.median(xs)))]
            scen += [("dry end of lab curve (5th pct of curve range)", float(np.percentile(xs, 5)))]
            df["rho_eff"] = rho_eff_from_conductor(df.I.values, df.ta.values, df.Tc.values)
            for k, (slab, th) in enumerate(scen):
                lam_s, inr = lam_at(curve, np.array([th])); rho_s = 1 / lam_s[0]
                df[f"Tc_model_{k}"] = conductor_model(df.I.values, df.ta.values, np.full(len(df), rho_s))
            df.to_csv(OUT / f"mf_iv_{bed}.csv", index=False)
            for lab, m in [("all rows I>50 A", df.I > 50), ("quasi-steady", df.qs)]:
                d = df[m]
                if len(d) < 5:
                    rows.append(dict(case=f"MF_IV conductor {bed}", subset=lab, n=len(d))); continue
                for k, (slab, th) in enumerate(scen):
                    lam_s, _ = lam_at(curve, np.array([th])); rho_s = 1 / lam_s[0]
                    rows.append(dict(case=f"MF_IV conductor {bed} [{slab}, theta={th:.3f}, rho={100*rho_s:.0f}]", subset=lab,
                                     **stats(d[f"Tc_model_{k}"], d.Tc), scenario_theta=th, scenario_rho_Ccm_W=100 * rho_s,
                                     rho_eff_median_Ccm_W=100 * d.rho_eff.median()))


def run_sf(T, L, M, W, C, rows):
    exp = "SF_V_VI"
    ta = weather(W, exp, "soil_temperature_0p8m_C")
    curve = lambda_curve(C, "DARM_SAND")
    # native-sand moisture is NOT measured in this sheet: three labelled scenarios from the sand sensors of MF_III
    sc = {"undisturbed-sand mean": series(M, "MF_III_CL_VWC_sand_undisturbed", "volumetric_water_content_pct").v.mean() / 100,
          "near-cable dried sand mean": series(M, "MF_III_CL_VWC_sand", "volumetric_water_content_pct").v.mean() / 100}
    Rw = RHO_PVC_DUCT / (2 * np.pi) * np.log(DUCT_OD / DUCT_ID)
    ln_g = np.log(2 * DUCT_CENTRE / DUCT_OD) / (2 * np.pi)           # ground: rho * ln_g per W/m of bundle heat
    bundle_d = D_CABLE * (1 + 2 / np.sqrt(3))                        # circumscribed circle of touching trefoil
    R_air_cond = np.log(DUCT_ID / bundle_d) / (2 * np.pi * K_AIR)    # conduction only, no radiation/convection
    # radiation between bundle surface and duct wall, linearised at ~60 C, emissivities 0.9 [assumed]:
    sigma, eps, Tm = 5.67e-8, 0.9, 333.0
    eps_eff = 1.0 / (1.0 / eps + (bundle_d / DUCT_ID) * (1.0 / eps - 1.0))
    h_rad = 4 * sigma * eps_eff * Tm ** 3                            # W/(m2 K)
    R_rad = 1.0 / (h_rad * np.pi * bundle_d)                         # K m/W
    # conduction and radiation act in parallel; natural convection is NOT included (so this still OVER-states R_air)
    R_air = 1.0 / (1.0 / R_air_cond + 1.0 / R_rad)
    R_grout = np.log(DUCT_ID / bundle_d) / (2 * np.pi * K_GROUT)
    for cfg, load_id, cond_id, pipe_id, interiors in [
        ("V", "SF_V_VI_LOAD_V", "SF_V_VI_config_V_conductor", "SF_V_VI_config_V_protection_pipe",
         {"air: no interior resistance (lower bound)": 0.0, "air: conduction+radiation, no convection (upper bound)": R_air}),
        ("VI", "SF_V_VI_LOAD_VI", "SF_V_VI_config_VI_conductor", "SF_V_VI_config_VI_protection_pipe",
         {"grout, conduction": R_grout})]:
        cur = series(L, load_id, "electrical_load_A").rename(columns={"v": "I"}); log_sensor(load_id, cur.rename(columns={"I": "v"}), "LOAD_" + cfg)
        Tc = series(T, cond_id, "temperature_C"); log_sensor(cond_id, Tc, f"config_{cfg}_conductor")
        Tp = series(T, pipe_id, "temperature_C"); log_sensor(pipe_id, Tp, f"config_{cfg}_protection_pipe")
        df = align(cur, Tc.rename(columns={"v": "Tc"}), 0.03)
        df = align(df, Tp.rename(columns={"v": "Tp"}), 0.03)
        df = align(df, ta, 0.51).dropna(subset=["I", "Tc", "Tp", "ta"])
        df["qs"] = quasi_steady(df, "Tc", "I")
        # effective ground resistivity from the PIPE-SURFACE temperature (independent of the duct interior)
        qb = 3 * q_prime(df.I.values, df.Tc.values)
        df["rho_eff_from_pipe"] = (df.Tp.values - df.ta.values) / qb / ln_g
        for iname, Rint in interiors.items():
            rho_eff = ((df.Tc.values - df.ta.values - q_prime(df.I.values, df.Tc.values) * (T1 + T3)) / qb - Rw - Rint) / ln_g
            df[f"rho_eff_ground[{iname}]"] = rho_eff
        for sname, th in sc.items():
            lam, inr = lam_at(curve, np.array([th]))
            rho = 1 / lam[0]
            for iname, Rint in interiors.items():
                Tcm = df.ta.values.copy()
                for _ in range(40):
                    q = q_prime(df.I.values, Tcm)
                    Tcm = df.ta.values + 3 * q * (rho * ln_g + Rw + Rint) + q * (T1 + T3)
                df[f"Tc_model[{sname}|{iname}]"] = Tcm
                df[f"Tpipe_model[{sname}]"] = df.ta.values + 3 * q_prime(df.I.values, Tcm) * rho * ln_g
        df.to_csv(OUT / f"sf_{cfg}.csv", index=False)
        for lab, m in [("all rows I>50 A", df.I > 50), ("quasi-steady", df.qs)]:
            d = df[m]
            if len(d) < 5:
                rows.append(dict(case=f"SF config {cfg}", subset=lab, n=len(d))); continue
            for sname, th in sc.items():
                lam, _ = lam_at(curve, np.array([th])); rho = 1 / lam[0]
                for iname in interiors:
                    rows.append(dict(case=f"SF {cfg} conductor [sand {sname}, theta={th:.3f}, rho={100*rho:.0f} C cm/W | {iname}]",
                                     subset=lab, **stats(d[f"Tc_model[{sname}|{iname}]"], d.Tc),
                                     rho_eff_median_Ccm_W=100 * d[f"rho_eff_ground[{iname}]"].median()))
                rows.append(dict(case=f"SF {cfg} PIPE SURFACE [sand {sname}, rho={100*rho:.0f} C cm/W]", subset=lab,
                                 **stats(d[f"Tpipe_model[{sname}]"], d.Tp), rho_eff_median_Ccm_W=100 * d.rho_eff_from_pipe.median()))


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
    pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 95); pd.set_option("display.max_rows", 200)
    print("\n== sensors actually used (explicit IDs) ==")
    print(pd.DataFrame(SENSOR_LOG).to_string(index=False))
    cols = [c for c in ["case", "subset", "n", "mean_signed_C", "MAE_C", "RMSE_C", "mean_meas_C", "mean_model_C", "rho_eff_median_Ccm_W"] if c in summ.columns]
    print("\n== summary (negative signed error = model colder than measurement) ==")
    print(summ[cols].round(2).to_string(index=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
