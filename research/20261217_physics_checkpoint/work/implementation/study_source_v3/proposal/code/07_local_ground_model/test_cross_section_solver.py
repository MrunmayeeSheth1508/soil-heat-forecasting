"""
Verification tests for the 2D cross-section solver.   Run from proposal/:  python -m pytest code/07_local_ground_model -q

They establish internal consistency and agreement with analytic solutions for the stated problems. They do NOT establish
experimental accuracy.
"""
import copy
import math
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import radial_thermal_solver as R  # noqa: E402
import cross_section_thermal_solver as X  # noqa: E402
from make_examples import sn, ser, pge_example  # noqa: E402


def mat_const(kind, k, Cv):
    return {"kind": kind, "conductivity": {"type": "constant", "k_W_per_mK": sn(k, "W/mK", "assumed", "test")},
            "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(Cv, "J/m3K", "assumed", "test")}}


def cfg2d(cables_xy=((0.0, 1.0),), k_soil=1.2, k_ins=0.4, Cv=2.0e6, X_half=40.0, H=40.0, h_fine=0.003, h_max=2.0, I=300.0, q=25.0, Rdc=None,
          sides="dirichlet_profile", bottom="dirichlet_profile", rc=0.005, rs=0.017, hist_h=96.0, fut_h=72.0, bg=15.0):
    c = pge_example()
    c["case_id"] = "test2d"; c["status"] = "runnable"; c["solver_support"] = ["cross_section_2d"]
    c["cable_types"] = {"T": {"construction": "single_core_MV", "n_conductors": 1,
        "conductor": {"material_ref": "cond", "area_m2": sn(math.pi * rc * rc, "m2", "derived", "test"), "R_dc_ref_ohm_per_m": sn(Rdc if Rdc is not None else q / I ** 2, "ohm/m", "assumed", "test"),
                      "T_ref_C": sn(20.0, "C", "assumed", "test"), "alpha_per_K": sn(0.0, "1/K", "assumed", "test")},
        "layers": [{"name": "insulation", "r_inner_m": sn(rc, "m", "assumed", "test"), "r_outer_m": sn(rs, "m", "assumed", "test"), "material_ref": "ins"}],
        "T_max_C": sn(90.0, "C", "assumed", "test"),
        "losses": {"skin_proximity_factor_Y": sn(0.0, "-", "assumed", "test"), "screen_loss_factor_lambda1": sn(0.0, "-", "assumed", "test"), "dielectric_W_per_m": sn(0.0, "W/m", "assumed", "test")}}}
    c["cables"] = [{"cable_id": f"C{i+1}", "cable_type": "T", "circuit": "A", "phase": "x", "duct_ref": None, "load_scale": 1.0,
                    "position": {"x_m": sn(x, "m", "assumed", "test"), "depth_m": sn(y, "m", "assumed", "test"), "depth_reference": "cable_axis_below_grade"}}
                   for i, (x, y) in enumerate(cables_xy)]
    c["materials"] = {"cond": mat_const("conductor", 1e4, Cv), "ins": mat_const("insulation", k_ins, Cv), "soil": mat_const("native_soil", k_soil, Cv),
                      "soil2": mat_const("backfill", k_soil, Cv)}
    inst = c["installation"]
    inst["ducts"] = []
    inst["burial"] = {"depth_m": sn(cables_xy[0][1], "m", "assumed", "test"), "reference": "cable axis"}
    inst["backfill"] = {"shape": "rectangle", "width_m": sn(2 * X_half, "m", "assumed", "test"), "height_m": sn(H, "m", "assumed", "test"),
                        "centre_offset_m": sn(0.0, "m", "assumed", "test"), "top_depth_m": sn(0.0, "m", "assumed", "test"), "material_ref": "soil2"}
    inst["native_soil"]["material_ref"] = "soil"
    c["domain"] = {"far_boundary": "cross_section_boundaries", "rationale": "test domain with boundaries far from the source; the surface is isothermal",
                   "cross_section": {"x_min_m": sn(-X_half, "m", "assumed", "test"), "x_max_m": sn(X_half, "m", "assumed", "test"), "depth_max_m": sn(H, "m", "assumed", "test"),
                                     "top": "dirichlet_profile", "bottom": bottom, "left": sides, "right": sides, "h_fine_m": h_fine, "h_max_m": h_max,
                                     "boundary_rationale": "test boundaries chosen far from the source or adiabatic by symmetry"}}
    c["background"]["temperature"] = ser([-hist_h, fut_h + 1.0], [bg, bg], "C", "scenario", "test")
    c["background"].pop("moisture", None)
    c["local_state"]["backfill"]["T_initial_C"] = sn(bg, "C", "scenario", "test"); c["local_state"]["native_near"]["T_initial_C"] = sn(bg, "C", "scenario", "test")
    c["loading"]["previous"]["current_A"] = ser([-hist_h, 0.0], [I, I], "A", "scenario", "test")
    c["loading"]["future"]["current_A"] = ser([0.0, fut_h], [I, I], "A", "scenario", "test")
    return c


def cond_dT(T, m, i=0):
    ch = m.chains[i]
    w = ch["area"][ch["is_cond"]] / ch["area"][ch["is_cond"]].sum()
    return float((T[ch["idx"][ch["is_cond"]]] * w).sum())


# ------------------------------------------------------------------------------------- steady state against analytic solutions
def test_single_cable_matches_image_source_solution():
    q, k, kins, L, rs, rc = 25.0, 1.2, 0.4, 1.0, 0.017, 0.005
    c = cfg2d(((0.0, L),), k_soil=k, k_ins=kins, q=q, I=300.0, rs=rs, rc=rc)
    T, m = X.steady_state(c, [300.0])
    dT = cond_dT(T, m) - 15.0
    R_int = math.log(rs / rc) / (2 * math.pi * kins) + 1.0 / (8 * math.pi * 1e4) * 0      # conductor k huge
    R_ground = math.log(4 * L / (2 * rs)) / (2 * math.pi * k)                              # ln(2L/r_s)
    an = q * (R_int + R_ground)
    assert abs(dT / an - 1) < 0.02, (dT, an)


def test_mutual_heating_matches_kennelly_superposition():
    q, k, kins, L, rs, rc, d = 25.0, 1.2, 0.4, 1.0, 0.017, 0.005, 0.20
    c = cfg2d(((-d / 2, L), (d / 2, L)), k_soil=k, k_ins=kins, q=q, I=300.0, rs=rs, rc=rc)
    T, m = X.steady_state(c, [300.0, 300.0])
    dT = cond_dT(T, m, 0) - 15.0
    rho = 1 / k
    ground = q * rho / (2 * math.pi) * (math.log(2 * L / rs) + math.log(math.hypot(d, 2 * L) / d))
    an = q * math.log(rs / rc) / (2 * math.pi * kins) + ground
    assert abs(dT / an - 1) < 0.03, (dT, an)
    c1 = cfg2d(((0.0, L),), k_soil=k, k_ins=kins, q=q, I=300.0, rs=rs, rc=rc)
    T1, m1 = X.steady_state(c1, [300.0])
    assert dT > cond_dT(T1, m1) - 15.0 + 1.0, "a neighbouring cable must add heating"


def test_series_resistance_of_horizontal_layers_and_interface_continuity():
    k1, k2, H = 0.8, 2.0, 2.0
    c = cfg2d(((0.0, 0.5),), k_soil=1.0, X_half=1.0, H=H, h_fine=0.05, h_max=0.1, sides="adiabatic")
    c["cables"] = []; c["cable_types"] = {}
    c["materials"]["soil2"] = mat_const("backfill", k1, 2e6); c["materials"]["soil"] = mat_const("native_soil", k2, 2e6)
    c["installation"]["backfill"]["height_m"] = sn(0.9, "m", "assumed", "test")
    c["domain"]["cross_section"]["x_min_m"] = sn(-1.0, "m", "assumed", "test"); c["domain"]["cross_section"]["x_max_m"] = sn(1.0, "m", "assumed", "test")
    c["background"]["temperature_profile"] = {"depths_m": [0.0, H], "t_h": [-100.0, 100.0], "values": [[20.0, 20.0], [10.0, 10.0]], "unit": "C", "basis": "scenario", "source": "test"}
    T, m = X.steady_state(c, [])
    g = m.g
    j_if = int(np.where(m.region[:, 0] == "backfill")[0].max())            # last backfill row; interface at the next edge
    y_if = g.ye[j_if + 1]
    flux = 10.0 / (y_if / k1 + (H - y_if) / k2)
    col = T[:g.N].reshape(g.Ny, g.Nx)[:, g.Nx // 2]
    exp = np.where(g.yc < y_if, 20.0 - flux * g.yc / k1, 20.0 - flux * y_if / k1 - flux * (g.yc - y_if) / k2)
    assert np.max(np.abs(col - exp)) < 1e-6
    # heat flow identical on both sides of the interface
    q1 = k1 * (col[j_if - 1] - col[j_if]) / (g.yc[j_if] - g.yc[j_if - 1])
    q2 = k2 * (col[j_if + 2] - col[j_if + 3]) / (g.yc[j_if + 3] - g.yc[j_if + 2])
    assert abs(q1 / q2 - 1) < 1e-6


def test_duct_wall_and_interior_resistance_against_series_formula():
    k_air, k_wall, rc, rs = 0.16, 0.2083, 0.005, 0.017
    ri, ro, R_fix = 0.0503, 0.0571, 0.0575
    q = 20.0
    c = cfg2d(((0.0, 0.7),), k_soil=1.0, k_ins=0.3, q=q, I=300.0, rs=rs, rc=rc, X_half=0.15, H=1.2, h_fine=0.0015, h_max=0.02, sides="adiabatic", bottom="adiabatic")
    c["installation"]["ducts"] = [{"duct_id": "D", "inner_diameter_m": sn(2 * ri, "m", "assumed", "test"), "wall_m": sn(ro - ri, "m", "assumed", "test"), "wall_material_ref": "wall",
                                   "interior": "air_effective_conduction_radiation", "interior_material_ref": "air", "centre_x_m": sn(0.0, "m", "assumed", "test"), "centre_depth_m": sn(0.7, "m", "assumed", "test")}]
    c["materials"]["wall"] = mat_const("duct", k_wall, 2e6); c["materials"]["air"] = mat_const("air", k_air, 1.2e3)
    c["installation"]["fixed_temperature_regions"] = [{"name": "outside", "kind": "outside_circle", "centre_x_m": sn(0.0, "m", "assumed", "test"), "centre_depth_m": sn(0.7, "m", "assumed", "test"),
                                                       "radius_m": sn(R_fix, "m", "assumed", "test"), "temperature_C": ser([-200.0, 200.0], [15.0, 15.0], "C", "scenario", "test")}]
    c["domain"]["cross_section"]["top"] = "adiabatic"
    T, m = X.steady_state(c, [300.0])
    dT = cond_dT(T, m) - 15.0
    an = q * (math.log(rs / rc) / (2 * math.pi * 0.3) + math.log(ri / rs) / (2 * math.pi * k_air) + math.log(ro / ri) / (2 * math.pi * k_wall) + math.log(R_fix / ro) / (2 * math.pi * k_wall) * 0)
    assert abs(dT / an - 1) < 0.06, (dT, an)


def test_heat_body_with_fixed_outer_temperature_matches_logarithmic_solution():
    q, k, rb, Rf = 30.0, 1.3, 0.05, 0.40
    c = cfg2d(((0.0, 1.0),), k_soil=k, X_half=0.6, H=2.0, h_fine=0.004, h_max=0.05, sides="adiabatic", bottom="adiabatic")
    c["cables"] = []; c["cable_types"] = {}
    c["materials"]["body"] = mat_const("conductor", 1e4, 1e6)
    c["installation"]["heat_bodies"] = [{"name": "b", "centre_x_m": sn(0.0, "m", "assumed", "test"), "centre_depth_m": sn(1.0, "m", "assumed", "test"), "radius_m": sn(rb, "m", "assumed", "test"),
                                         "material_ref": "body", "power_W_per_m": ser([-200.0, 200.0], [q, q], "W/m", "scenario", "test")}]
    c["installation"]["fixed_temperature_regions"] = [{"name": "out", "kind": "outside_circle", "centre_x_m": sn(0.0, "m", "assumed", "test"), "centre_depth_m": sn(1.0, "m", "assumed", "test"),
                                                       "radius_m": sn(Rf, "m", "assumed", "test"), "temperature_C": ser([-200.0, 200.0], [15.0, 15.0], "C", "scenario", "test")}]
    c["domain"]["cross_section"]["top"] = "adiabatic"
    T, m = X.steady_state(c, [])
    g = m.g
    body = (np.hypot(g.X - 0.0, g.Y - 1.0) <= rb).ravel()
    dT = float(T[:g.N][body].mean()) - 15.0
    an = q / (2 * math.pi * k) * math.log(Rf / rb) + q / (8 * math.pi * 1e4)
    assert abs(dT / an - 1) < 0.04, (dT, an)


# ------------------------------------------------------------------------------------- transient properties
def test_energy_conservation_exact_to_round_off():
    c = cfg2d(((0.0, 1.0),), X_half=6.0, H=6.0, h_max=0.5, I=300.0)
    c["loading"]["future"]["current_A"] = ser([0.0, 24.0, 48.0, 72.0], [100.0, 500.0, 200.0, 350.0], "A", "scenario", "test")
    df = X.simulate(c, dt_s=1800.0)
    assert df.energy_balance_residual_J_per_m.abs().max() / df.attrs["total_generated_J_per_m"] < 1e-9
    assert abs(df.stored_dE_total_J_per_m.iloc[-1]) > 0


def test_zero_load_keeps_uniform_and_linear_backgrounds_unchanged():
    c = cfg2d(((0.0, 1.0),), X_half=3.0, H=4.0, h_max=0.5, I=300.0)       # rated I only sets R_dc; the applied current below is zero
    c["loading"]["previous"]["current_A"] = ser([-96.0, 0.0], [0.0, 0.0], "A", "scenario", "test")
    c["loading"]["future"]["current_A"] = ser([0.0, 48.0], [0.0, 0.0], "A", "scenario", "test")
    df = X.simulate(c, dt_s=1800.0)
    assert (df["T_conductor_C1_C"] - 15.0).abs().max() < 1e-9
    c["domain"]["cross_section"]["left"] = "adiabatic"; c["domain"]["cross_section"]["right"] = "adiabatic"
    c["background"]["temperature_profile"] = {"depths_m": [0.0, 4.0], "t_h": [-100.0, 100.0], "values": [[10.0, 10.0], [18.0, 18.0]], "unit": "C", "basis": "scenario", "source": "test"}
    m = X.build_model(c)
    # local initial states equal to the background at cable depth (12 C) so nothing is relaxing; a different local initial
    # state is a deliberate feature and would (correctly) relax toward the background
    c["local_state"]["backfill"]["T_initial_C"] = sn(12.0, "C", "scenario", "test"); c["local_state"]["native_near"]["T_initial_C"] = sn(12.0, "C", "scenario", "test")
    m = X.build_model(c)
    df2 = X.simulate(c, dt_s=1800.0, model=m, include_history=True)
    expected = float(X.background_T(c, m.g.Y[m.foot[0]], 0.0).mean())      # mean over the actual footprint cells (their mean depth is not exactly 1.000 m)
    # tolerance 3e-4 K: the nearly isothermal cable footprint is a high-conductivity inclusion in a temperature gradient and
    # slightly short-circuits it (observed 5e-5 K); the uniform-background case above is exact to 1e-9
    assert abs(df2.T_conductor_C1_C.iloc[-1] - expected) < 3e-4
    # converse: a different local initial state does NOT stay equal to the background at the start
    c["local_state"]["backfill"]["T_initial_C"] = sn(20.0, "C", "scenario", "test")     # the backfill rectangle covers this whole test domain
    m3 = X.build_model(c)
    df3 = X.simulate(c, dt_s=1800.0, model=m3, include_history=True)
    assert df3.T_conductor_C1_C.iloc[0] > expected + 0.5 and df3.T_conductor_C1_C.iloc[-1] < df3.T_conductor_C1_C.iloc[0]


def test_time_step_convergence_first_order():
    c = cfg2d(((0.0, 1.0),), X_half=6.0, H=6.0, h_max=0.5, I=300.0)
    c["loading"]["previous"]["current_A"] = ser([-1.0, 0.0], [0.0, 0.0], "A", "scenario", "test")
    c["loading"]["future"]["current_A"] = ser([0.0, 24.0], [450.0, 450.0], "A", "scenario", "test")
    p = []
    for dt in (3600.0, 1800.0, 900.0, 450.0):
        df = X.simulate(c, dt_s=dt)
        p.append(float(df.loc[(df.t_h - 24.0).abs().idxmin(), "T_conductor_C1_C"]))
    e = [abs(x - p[3]) for x in p[:3]]
    assert e[0] > e[1] > e[2]
    assert abs(e[0] / e[1] - (3600 - 450) / (1800 - 450)) < 0.25 * 2.33 and abs(e[1] / e[2] - (1800 - 450) / (900 - 450)) < 0.25 * 3.0, (p, e)


def test_mesh_convergence():
    c = cfg2d(((0.0, 1.0),), I=300.0)
    vals = []
    for ref in (1.0, 1.5, 2.0):
        T, m = X.steady_state(c, [300.0], refine=ref)
        vals.append(cond_dT(T, m))
    assert abs(vals[2] - vals[1]) <= abs(vals[1] - vals[0]) + 1e-9
    assert abs(vals[2] - vals[1]) / (vals[2] - 15.0) < 0.01


def test_local_moisture_matters_and_background_moisture_does_not():
    c = pge_to_2d()
    base = X.steady_state(c, [300.0])
    T0 = cond_dT(base[0], base[1])
    c2 = copy.deepcopy(c)
    c2["background"]["moisture"] = ser([-200.0, 200.0], [0.02, 0.02], "m3/m3", "scenario", "test")
    T1 = cond_dT(*X.steady_state(c2, [300.0]))
    assert abs(T1 - T0) < 1e-9
    c3 = copy.deepcopy(c)
    c3["local_state"]["native_near"]["theta"] = sn(0.12, "m3/m3", "scenario", "test")
    T2 = cond_dT(*X.steady_state(c3, [300.0]))
    assert abs(T2 - T0) > 0.05


def pge_to_2d():
    """the PG&E-style reference with a rectangular trench instead of the radial approximation."""
    c = pge_example()
    c["case_id"] = "pge_2d"; c["status"] = "runnable"; c["solver_support"] = ["cross_section_2d"]
    L = R.val(c["installation"]["burial"]["depth_m"])
    d = c["installation"]["ducts"][0]
    d["centre_x_m"] = sn(0.0, "m", "assumed", "single cable on the axis"); d["centre_depth_m"] = sn(L, "m", "derived", "cover + duct OD/2")
    c["cables"][0]["position"]["x_m"] = sn(0.0, "m", "assumed", "axis")
    c["installation"]["backfill"] = {"shape": "rectangle", "width_m": sn(0.6, "m", "assumed", "trench width placeholder"), "height_m": sn(0.9, "m", "assumed", "trench height placeholder"),
                                     "centre_offset_m": sn(0.0, "m", "assumed", "placeholder"), "top_depth_m": sn(0.45, "m", "assumed", "placeholder"), "material_ref": "backfill_FBF"}
    c["domain"] = {"far_boundary": "cross_section_boundaries", "rationale": "boundaries chosen far from the trench; surface isothermal at the background",
                   "cross_section": {"x_min_m": sn(-4.0, "m", "assumed", "test"), "x_max_m": sn(4.0, "m", "assumed", "test"), "depth_max_m": sn(5.0, "m", "assumed", "test"),
                                     "top": "dirichlet_profile", "bottom": "dirichlet_profile", "left": "dirichlet_profile", "right": "dirichlet_profile", "h_fine_m": 0.004, "h_max_m": 0.5,
                                     "boundary_rationale": "test boundaries chosen far from the trench in this test"}}
    return c


def test_two_dimensional_trench_runs_and_differs_from_radial_approximation():
    c = pge_to_2d()
    T, m = X.steady_state(c, [300.0])
    dT2 = cond_dT(T, m) - 15.0
    cr = pge_example()
    Tr, gr, qr = R.steady_state(cr, 300.0, 15.0)
    cond = gr["rid"] == 0
    dTr = float((Tr[cond] * gr["area"][cond] / gr["area"][cond].sum()).sum()) - 15.0
    assert dT2 > 5.0 and dTr > 5.0
    assert abs(dT2 / dTr - 1) < 0.25, (dT2, dTr)   # same physics in a different geometry: same order, not identical


# ------------------------------------------------------------------------------------- guards
def test_guards():
    ex = HERE / "examples" / "example_darmstadt_config_IV_trefoil_direct_buried.json"
    cfg = R.load_config(ex)
    with pytest.raises(NotImplementedError):
        X.build_model(cfg)                                   # schema_example_only
    c = cfg2d()
    c["installation"]["backfill"] = {"shape": "circle_equivalent", "outer_radius_m": sn(0.3, "m", "assumed", "test"), "material_ref": "soil2"}
    with pytest.raises(NotImplementedError):
        X.build_model(c)
    c = cfg2d(); c["cables"][0]["position"]["depth_reference"] = "cover_to_conduit_top"
    with pytest.raises(R.ConfigError):
        X.build_model(c)
    c = cfg2d(); c["background"]["applied_at"]["location"] = "cable_surface"
    with pytest.raises(Exception):
        R.validate_config(c)
    c = cfg2d(h_fine=0.05)
    with pytest.raises(R.ConfigError):
        X.build_model(c)                                     # footprint of a 17 mm cable cannot be resolved by 50 mm cells
    df = X.simulate(cfg2d(X_half=4.0, H=4.0, h_max=0.5))
    assert not any("dry" in col.lower() for col in df.columns) and "no dry-out time" in df.attrs["moisture"]


