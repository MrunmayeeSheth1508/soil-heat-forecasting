"""
Verification tests for the radial multilayer-cylinder foundation.   Run from proposal/:  python -m pytest code/07_local_ground_model -q

What these establish: internal consistency and agreement with analytic solutions for the stated simplified problem.
What they do NOT establish: experimental accuracy, IEC compliance, or validity of the radial approximation for real trenches.
"""
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import scipy.special as sp

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0] / "01_cable_thermal_model"))
import radial_thermal_solver as S  # noqa: E402
from make_examples import sn, ser, pge_example  # noqa: E402


def mat_const(kind, k, Cv):
    return {"kind": kind, "conductivity": {"type": "constant", "k_W_per_mK": sn(k, "W/mK", "assumed", "test")},
            "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(Cv, "J/m3K", "assumed", "test")}}


def simple_cfg(a=0.002, r1=0.02, r2=0.30, R_far=3.0, k_c=1e6, k1=0.5, kb=1.5, kn=1.0, Cv=2.0e6, I=300.0, bg=15.0, alpha=0.0,
               q_target=None, hist_h=96.0, fut_h=72.0, uniform=False):
    """concentric test problem: conductor | insulation(k1) | backfill(kb) | native(kn) | far boundary."""
    if uniform:
        k1 = kb = kn
    R_dc = (q_target / I ** 2) if q_target else 1e-4
    cfg = pge_example()
    cfg["case_id"] = "test"
    cfg["cable_types"] = {"T": {"construction": "single_core_MV", "n_conductors": 1,
        "conductor": {"material_ref": "cond", "area_m2": sn(math.pi * a * a, "m2", "derived", "test"), "R_dc_ref_ohm_per_m": sn(R_dc, "ohm/m", "assumed", "test"),
                      "T_ref_C": sn(20.0, "C", "assumed", "test"), "alpha_per_K": sn(alpha, "1/K", "assumed", "test")},
        "layers": [{"name": "insulation", "r_inner_m": sn(a, "m", "assumed", "test"), "r_outer_m": sn(r1, "m", "assumed", "test"), "material_ref": "ins"}],
        "T_max_C": sn(90.0, "C", "assumed", "test"),
        "losses": {"skin_proximity_factor_Y": sn(0.0, "-", "assumed", "test"), "screen_loss_factor_lambda1": sn(0.0, "-", "assumed", "test"),
                   "dielectric_W_per_m": sn(0.0, "W/m", "assumed", "test")}}}
    cfg["cables"][0]["cable_type"] = "T"; cfg["cables"][0]["duct_ref"] = None
    cfg["materials"] = {"cond": mat_const("conductor", k_c, Cv), "ins": mat_const("insulation", k1, Cv),
                        "bf": mat_const("backfill", kb, Cv), "nat": mat_const("native_soil", kn, Cv)}
    cfg["installation"]["ducts"] = []
    cfg["installation"]["backfill"]["outer_radius_m"] = sn(r2, "m", "assumed", "test"); cfg["installation"]["backfill"]["material_ref"] = "bf"
    cfg["installation"]["native_soil"]["material_ref"] = "nat"
    cfg["domain"]["far_radius_m"] = sn(R_far, "m", "assumed", "test")
    cfg["background"]["temperature"] = ser([-hist_h, fut_h + 1.0], [bg, bg], "C", "scenario", "test")
    cfg["local_state"]["backfill"]["T_initial_C"] = sn(bg, "C", "scenario", "test")
    cfg["local_state"]["native_near"]["T_initial_C"] = sn(bg, "C", "scenario", "test")
    cfg["loading"]["previous"]["current_A"] = ser([-hist_h, 0.0], [I, I], "A", "scenario", "test")
    cfg["loading"]["future"]["current_A"] = ser([0.0, fut_h], [I, I], "A", "scenario", "test")
    return cfg


# ------------------------------------------------------------------------------------------ steady state
def test_cylindrical_steady_state_resistance_matches_analytic():
    a, r1, r2, R = 0.002, 0.02, 0.30, 3.0
    k1, kb, kn = 0.5, 1.5, 1.0
    cfg = simple_cfg(a, r1, r2, R, k1=k1, kb=kb, kn=kn, I=300.0, q_target=25.0)
    T, g, q = S.steady_state(cfg, 300.0, 15.0)
    cond = g["rid"] == 0
    w = g["area"][cond] / g["area"][cond].sum()
    dT_num = (T[cond] * w).sum() - 15.0
    dT_an = q / (2 * math.pi) * (math.log(r1 / a) / k1 + math.log(r2 / r1) / kb + math.log(R / r2) / kn)
    assert abs(q - 25.0) < 1e-9
    assert abs(dT_num / dT_an - 1) < 2e-3, (dT_num, dT_an)


def test_interface_heat_flow_continuity_in_steady_state():
    cfg = simple_cfg(q_target=25.0, I=300.0)
    T, g, q = S.steady_state(cfg, 300.0, 15.0)
    first_out = np.where(g["rid"] > 0)[0][0]
    Q = g["G"] * (T[:-1] - T[1:])
    assert np.all(np.abs(Q[first_out:] / q - 1) < 1e-9), "heat flow must be identical across every interface outside the source"


def test_uniform_material_limit_logarithmic_profile():
    cfg = simple_cfg(uniform=True, k_c=1.0, kn=1.3, q_target=30.0, I=300.0)
    T, g, q = S.steady_state(cfg, 300.0, 15.0)
    k = 1.3
    for i in range(g["N"] // 2, g["N"] - 1, 7):               # source-free cells: T = T_b + q/(2 pi k) ln(R/r)
        r = g["r_node"][i]
        assert abs((T[i] - 15.0) - q / (2 * math.pi * k) * math.log(3.0 / r)) < 1e-6


# ------------------------------------------------------------------------------------------ transient
def test_energy_conservation_exact_to_round_off():
    cfg = pge_example()
    cfg["loading"]["future"]["current_A"] = ser([0.0, 24.0, 48.0, 72.0], [150.0, 450.0, 200.0, 300.0], "A", "scenario", "test")
    df = S.simulate(cfg, dt_s=600.0)
    scale = df.attrs["total_generated_J_per_m"]
    assert df.energy_balance_residual_J_per_m.abs().max() / scale < 1e-9
    # and stored energy actually moved
    assert abs(df.stored_dE_total_J_per_m.iloc[-1]) > 0


def test_transient_matches_infinite_line_source_solution():
    """homogeneous medium, tiny source, far boundary beyond reach.
    Line source at the cylinder surface: T(a,t) = q/(4 pi k) E1(a^2/(4 alpha t)).
    The solver reports the VOLUME-MEAN conductor temperature of a uniformly heated solid cylinder, which exceeds the surface value by
    exactly q/(8 pi k) (parabolic internal profile), so that term is added to the analytic reference."""
    k, Cv, a = 1.2, 2.0e6, 0.002
    alpha = k / Cv
    q = 20.0
    cfg = simple_cfg(a=a, r1=0.01, r2=0.5, R_far=40.0, uniform=True, k_c=k, kn=k, Cv=Cv, q_target=q, I=100.0, hist_h=0.5, fut_h=240.0)
    cfg["loading"]["previous"]["current_A"] = ser([-0.5, 0.0], [0.0, 0.0], "A", "scenario", "test")      # start cold: no history load
    df = S.simulate(cfg, dt_s=300.0, refine=2)
    for t_h in (24.0, 72.0, 168.0, 240.0):
        t = t_h * 3600.0
        an = q / (4 * math.pi * k) * sp.exp1(a * a / (4 * alpha * t)) + q / (8 * math.pi * k)
        num = float(df.loc[(df.t_h - t_h).abs().idxmin(), "T_conductor_C"]) - 15.0
        assert abs(num / an - 1) < 0.01, (t_h, num, an)


def test_time_step_convergence_is_first_order():
    cfg = pge_example()
    cfg["loading"]["future"]["current_A"] = ser([0.0, 24.0], [450.0, 450.0], "A", "scenario", "test")
    peaks = []
    for dt in (2400.0, 1200.0, 600.0, 300.0):
        df = S.simulate(cfg, dt_s=dt)
        peaks.append(float(df.loc[(df.t_h - 24.0).abs().idxmin(), "T_conductor_C"]))
    e1 = abs(peaks[0] - peaks[3]); e2 = abs(peaks[1] - peaks[3]); e3 = abs(peaks[2] - peaks[3])
    assert e1 > e2 > e3
    # first-order Backward Euler measured against the dt = 300 s reference: e(dt) ~ c (dt - 300)
    assert abs(e1 / e2 - (2400 - 300) / (1200 - 300)) < 0.15 * (2400 - 300) / (1200 - 300), (peaks, e1 / e2)
    assert abs(e2 / e3 - (1200 - 300) / (600 - 300)) < 0.15 * 3.0, (peaks, e2 / e3)
    assert abs(peaks[2] - peaks[3]) < 0.02


def test_mesh_convergence():
    cfg = pge_example()
    cfg["loading"]["future"]["current_A"] = ser([0.0, 72.0], [450.0, 450.0], "A", "scenario", "test")
    T1 = S.simulate(cfg, dt_s=600.0, refine=1).T_conductor_C.iloc[-1]
    T2 = S.simulate(cfg, dt_s=600.0, refine=2).T_conductor_C.iloc[-1]
    T3 = S.simulate(cfg, dt_s=600.0, refine=3).T_conductor_C.iloc[-1]
    assert abs(T2 - T3) < abs(T1 - T2) or abs(T1 - T2) < 5e-3
    assert abs(T2 - T3) < 0.05


# ------------------------------------------------------------------------------------------ zero load and state separation
def test_zero_load_returns_background_exactly():
    cfg = pge_example()
    cfg["loading"]["previous"]["current_A"] = ser([-96.0, 0.0], [0.0, 0.0], "A", "scenario", "test")
    cfg["loading"]["future"]["current_A"] = ser([0.0, 72.0], [0.0, 0.0], "A", "scenario", "test")
    df = S.simulate(cfg)
    assert (df.T_conductor_C - 15.0).abs().max() < 1e-9
    assert (df.T_backfill_C - 15.0).abs().max() < 1e-9


def test_local_initial_state_relaxes_toward_background_without_overshoot():
    cfg = pge_example()
    cfg["local_state"]["native_near"]["T_initial_C"] = sn(25.0, "C", "scenario", "test")
    cfg["loading"]["previous"]["current_A"] = ser([-96.0, 0.0], [0.0, 0.0], "A", "scenario", "test")
    cfg["loading"]["future"]["current_A"] = ser([0.0, 72.0], [0.0, 0.0], "A", "scenario", "test")
    df = S.simulate(cfg, include_history=True)
    x = df.T_native_soil_near_C
    assert x.iloc[0] < 25.0 and x.iloc[-1] > 15.0 and np.all(np.diff(x.values) <= 1e-9)


def test_background_moisture_series_does_not_change_local_cells():
    """the point of the correction: the background moisture series is NOT assigned to backfill or nearby native soil."""
    cfg = pge_example()
    a = S.simulate(cfg)
    cfg2 = copy.deepcopy(cfg)
    cfg2["background"]["moisture"] = ser([0.0, 400.0], [0.05, 0.05], "m3/m3", "scenario", "test")
    b = S.simulate(cfg2)
    assert np.allclose(a.T_conductor_C.values, b.T_conductor_C.values, atol=1e-12)
    cfg3 = copy.deepcopy(cfg)
    cfg3["local_state"]["backfill"]["theta"] = sn(0.13, "m3/m3", "scenario", "test")
    c = S.simulate(cfg3)
    assert (c.T_conductor_C.max() - a.T_conductor_C.max()) > 0.2, "the LOCAL backfill moisture must matter"


def test_background_temperature_enters_only_through_the_far_boundary():
    cfg = pge_example()
    cfg["loading"]["previous"]["current_A"] = ser([-96.0, 0.0], [0.0, 0.0], "A", "scenario", "test")
    cfg["loading"]["future"]["current_A"] = ser([0.0, 72.0], [0.0, 0.0], "A", "scenario", "test")
    cfg["background"]["temperature"] = ser([0.0, 400.0], [15.0, 25.0], "C", "scenario", "step in the background")
    cfg["local_state"]["backfill"]["T_initial_C"] = sn(15.0, "C", "scenario", "test")
    df = S.simulate(cfg, include_history=False)
    assert df.T_native_soil_near_C.iloc[0] < df.T_background_C.iloc[0] + 1.0   # native soil lags the boundary
    assert df.T_conductor_C.iloc[0] < df.T_background_C.iloc[-1]               # conductor not instantly at the new background


def test_background_cannot_be_applied_at_cable_surface():
    cfg = pge_example()
    cfg["background"]["applied_at"]["location"] = "cable_surface"
    with pytest.raises(Exception):
        S.validate_config(cfg)


# ------------------------------------------------------------------------------------------ materials and guards
def test_bulk_porous_heat_capacity_basis_not_grain_basis():
    cfg = pge_example()
    m = cfg["materials"]["backfill_FBF"]
    th = 0.26
    got = S.heat_capacity(m, th, 20.0)
    assert abs(got - (1640.0 * 750.0 + th * 1000.0 * 4182.0)) < 1e-6
    assert abs(got - 2.0625e6) > 1e5, "grain-density based value 2.0625e6 must not be used as the bulk capacity"


def test_moisture_curve_gap_and_range_are_not_interpolated_silently():
    cfg = pge_example()
    m = cfg["materials"]["backfill_FBF"]
    with pytest.raises(ValueError):
        S.conductivity(m, 0.05)          # inside the gap between the driest point and 12 %
    with pytest.raises(ValueError):
        S.conductivity(m, 0.60)          # beyond the measured range
    assert S.conductivity(m, 0.26) > 0
    with pytest.raises(ValueError):
        S.johansen_k(0.5, 0.4, 1550.0, 0.5, True)   # theta above porosity: no silent clipping


def test_unsupported_geometries_are_refused():
    ex = HERE / "examples" / "example_darmstadt_config_IV_trefoil_direct_buried.json"
    cfg = S.load_config(ex)
    with pytest.raises(NotImplementedError):
        S.simulate(cfg)
    cfg2 = pge_example()
    cfg2["installation"]["backfill"]["shape"] = "rectangle"
    with pytest.raises(NotImplementedError):
        S.simulate(cfg2)


def test_no_dry_out_outputs_and_scenario_labelling():
    df = S.simulate(pge_example())
    assert not any("dry" in c.lower() for c in df.columns)
    assert "NOT implemented" in df.attrs["moisture"] and "no dry-out time" in df.attrs["moisture"]


# ------------------------------------------------------------------------------------------ link to the earlier shortcut
def test_homogeneous_steady_state_equals_corrected_image_source_resistance():
    """with backfill k = native k and R_far = 2L, the radial steady resistance equals rho/(2 pi) ln(2L/r_o) = ln(4L/D_e)."""
    cfg = pge_example()
    cfg["materials"]["backfill_FBF"] = copy.deepcopy(cfg["materials"]["native_sand"])
    cfg["installation"]["backfill"]["material_ref"] = "native_sand"
    cfg["local_state"]["backfill"]["theta"] = copy.deepcopy(cfg["local_state"]["native_near"]["theta"])
    T, g, q = S.steady_state(cfg, 250.0, 15.0)
    cond = g["rid"] == 0
    w = g["area"][cond] / g["area"][cond].sum()
    dT = (T[cond] * w).sum() - 15.0
    kn = [R for R in g["regions"] if R["kind"] == "native"][0]["k"]
    L = S.val(cfg["installation"]["burial"]["depth_m"])
    r_do = [R for R in g["regions"] if R["name"] == "duct_wall"][0]["r_out"]
    R_layers = 0.0
    for R in g["regions"][1:-1]:
        if R["kind"] in ("cable_layer", "duct_interior", "duct_wall", "backfill"):
            R_layers += math.log(R["r_out"] / R["r_in"]) / (2 * math.pi * R["k"])
    R_e_correct = math.log(2 * L / g["regions"][-2]["r_out"]) / (2 * math.pi * kn)    # from the backfill radius outwards
    assert abs(dT / (q * (R_layers + R_e_correct)) - 1) < 5e-3


def test_old_earth_resistance_formula_is_low_by_ln2():
    """documents a defect in code/01_cable_thermal_model/neher_mcgrath.py: T_soil uses ln(2L/De) where the image-source /
    IEC 60287-2-1 form is ln(u + sqrt(u^2-1)), u = 2L/De  (about ln(4L/De))."""
    import neher_mcgrath as nm
    rho, L, De = 90.0, 0.81915, 0.1143
    old = nm.T_soil(rho, L, De, n_cables=1)
    u = 2 * L / De
    iec = rho * 0.01 / (2 * math.pi) * math.log(u + math.sqrt(u * u - 1))
    assert iec > old
    assert abs((iec - old) - rho * 0.01 / (2 * math.pi) * math.log(2.0)) < 0.01 * (iec - old)   # difference is rho*ln2/(2 pi) to <1 %
    assert (iec - old) > 0.09          # K m/W: about 5 % of the total chain resistance for the reference installation


# ------------------------------------------------------------------------------------------ current search
def test_current_search_is_monotone_and_respects_the_limit():
    cfg = pge_example()
    r = S.max_constant_current(cfg, 90.0, dt_s=1800.0, tol_A=0.1)
    assert r["feasible"] and r["monotone_ok"]
    pk_at, _ = S.peak_conductor_temperature(cfg, r["I_star_A"], dt_s=1800.0)
    pk_hi, _ = S.peak_conductor_temperature(cfg, r["I_star_A"] * 1.01, dt_s=1800.0)
    assert pk_at <= 90.0 + 1e-6 and pk_hi > 90.0


def test_infeasible_initial_state_is_reported_not_rated():
    cfg = pge_example()
    r = S.max_constant_current(cfg, 14.0, dt_s=1800.0)       # limit below the background temperature
    assert r["feasible"] is False and r["I_star_A"] is None
