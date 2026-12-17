"""Verification of the coupled model, the environment adapter rules and the whole-horizon search for the coupled solver."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "proposal" / "code" / "07_local_ground_model"))

import cross_section_thermal_solver as X          # noqa: E402
from test_cross_section_solver import cfg2d       # noqa: E402  (the solver suite's own fixture)
from soilsens.src.physics import coupled as C, hydro as H, environment as E, surface as SF   # noqa: E402

SAND = H.HydraulicMaterial("sand", "DARM_SAND", 0.391)
FBF = H.HydraulicMaterial("fbf", "DARM_FBF", 0.404)
HMAP = {"soil": "sand", "soil2": "sand"}


def small_cfg(**kw):
    kw.setdefault("X_half", 2.0); kw.setdefault("H", 2.5); kw.setdefault("h_fine", 0.01); kw.setdefault("h_max", 0.5)
    kw.setdefault("hist_h", 96.0); kw.setdefault("fut_h", 72.0); kw.setdefault("rs", 0.017); kw.setdefault("rc", 0.005)
    c = cfg2d(((0.0, 1.0),), k_soil=1.2, k_ins=0.4, Cv=2.0e6, I=300.0, q=25.0, bg=15.0, **kw)
    c["installation"]["backfill"]["width_m"]["value"] = 0.6; c["installation"]["backfill"]["height_m"]["value"] = 0.6
    c["installation"]["backfill"]["top_depth_m"]["value"] = 0.7
    c["local_state"]["backfill"]["theta"]["value"] = 0.2; c["local_state"]["native_near"]["theta"]["value"] = 0.15
    return c


def model(transport=True, **kw):
    return C.CoupledModel(small_cfg(), HMAP, {"sand": SAND}, transport=transport, **kw)


# ---------------------------------------------------------------------------------------- the solver bug that was fixed
def test_property_update_actually_changes_the_temperature_solution():
    """Regression: update_k_from_theta used to change self.k only, so the stored matrix (and every result) ignored it."""
    cfg = small_cfg()
    import copy as _copy, radial_thermal_solver as _R
    from make_examples import pge_example as _pge
    native = _R.load_config(_pge())["materials"]["native_sand"]          # moisture-dependent Johansen conductivity + bulk capacity
    for key in ("soil", "soil2"):
        cfg["materials"][key] = _copy.deepcopy(native)
        cfg["materials"][key]["kind"] = "native_soil" if key == "soil" else "backfill"
    m = X.build_model(cfg)
    g = m.g
    m.initialise(-96.0)
    for k in range(48):
        m.thermal_step(300.0, -96.0 + k, -95.0 + k, 3600.0)
    wet_T = m.conductor_temperatures()["C1"]
    m.initialise(-96.0)
    ground = np.array([[str(r).split(":")[0] in ("backfill", "native") for r in row] for row in m.region])
    dry = np.where(ground, 0.04, 0.0)
    k_before = float(m.k[ground].mean())
    m.update_properties(dry)
    assert float(m.k[ground].mean()) < 0.5 * k_before            # conductivity really dropped ...
    for k in range(48):
        m.thermal_step(300.0, -96.0 + k, -95.0 + k, 3600.0)
    assert m.conductor_temperatures()["C1"] > wet_T + 2.0       # ... and the temperature solution responds


# ---------------------------------------------------------------------------------------- environment rules
def fake_fc(n_hist=168, n_fut=72, miss_depth=None):
    t = np.arange(n_hist)
    base_T = 15.0 + 0.0 * t[:, None] + np.array([0, -0.5, -1, -2, -3])[None, :]
    M = np.full((n_hist, 5), 0.2)
    if miss_depth is not None:
        M[:, miss_depth] = np.nan
    return dict(station="NE_Lincoln_8_ENE", model="GRU_V3", issue="2018-05-08 08:00", hist_T=base_T, hist_M=M, hist_P=np.zeros(n_hist),
                fc_T=np.full((n_fut, 5), 15.0), fc_M=np.full((n_fut, 5), 0.2), recorded_T=np.full((n_fut, 5), 16.0),
                recorded_M=np.full((n_fut, 5), 0.21), recorded_P=np.full(n_fut, 3.0))


def test_future_measured_rain_is_never_input_to_a_forecast_mode():
    fc = fake_fc()
    for mode in ("persistence", "trained_forecast"):
        env = E.build_environment(fc, mode)
        assert env.rain_mm_h[env.t_h > 0].sum() == 0.0
        assert "UNAVAILABLE" in env.provenance["rain"]
    diag = E.build_environment(fc, "observed_future")
    assert diag.rain_mm_h[diag.t_h > 0].sum() > 0 and "retrospective" in diag.provenance["rain"]


def test_missing_moisture_is_an_error_not_a_fill():
    with pytest.raises(ValueError, match="moisture missing"):
        E.build_environment(fake_fc(miss_depth=2), "persistence")


def test_background_profile_is_held_below_the_deepest_sensor_and_flagged():
    env = E.build_environment(fake_fc(), "persistence")
    assert "held at the 100 cm value" in env.provenance["deeper_than_100cm"]
    assert np.allclose(env.theta_at([1.5, 2.0], 0.0), env.theta_at([1.0], 0.0)[0])


# ---------------------------------------------------------------------------------------- coupled model behaviour
def test_dry_range_below_the_measured_curve_is_refused_not_interpolated():
    cfg = small_cfg()
    cfg["installation"]["backfill"]["material_ref"] = "soil2"
    from make_examples import pge_example
    import radial_thermal_solver as R
    base = R.load_config(pge_example())
    cfg["materials"]["fbfm"] = base["materials"]["backfill_FBF"]
    cfg["installation"]["backfill"]["material_ref"] = "fbfm"
    cfg["local_state"]["backfill"]["theta"]["value"] = 0.2
    with pytest.raises(C.DryRangeUnsupported):
        C.CoupledModel(cfg, {"soil": "sand", "fbfm": "fbf"}, {"sand": SAND, "fbf": FBF}, transport=True,
                       theta_native0=None).initialise(-96.0) if False else _force_dry(cfg)


def _force_dry(cfg):
    m = C.CoupledModel(cfg, {"soil": "sand", "fbfm": "fbf"}, {"sand": SAND, "fbf": FBF}, transport=True)
    th = m.theta0.copy(); th[m.kinds == "backfill"] = 0.06           # below the measured FBF conductivity curve (gap/outside)
    m._apply_props(th)


def test_local_cell_state_is_not_overwritten_by_the_background():
    m = model(transport=True)
    m.initialise(-96.0)
    m.run(lambda t: 600.0, -96.0, -90.0, 1.0)
    T = m.th.T_field()
    assert T.max() > 25.0                      # cable heating shows near the source while the background is 15 C
    assert abs(T[0, 0] - 15.0) < 0.5           # and the far corner stays at the declared background


def test_current_search_matches_an_independent_evaluation_with_the_solvers_own_simulate():
    limit = 40.0
    res = C.find_current_limit(model(transport=False), limit, prior_A=150.0, I_guess=300.0, tol_A=0.25)
    assert res["status"] == "ok", res.get("error")
    I = res["I_star_A"]
    cfg = small_cfg()
    cfg["loading"]["previous"]["current_A"]["values"] = [150.0, 150.0]
    df = X.simulate(cfg, dt_s=3600.0, future_current_A=I)
    assert df["T_conductor_C1_C"].max() <= limit + 0.05           # independent run: at I* the limit holds ...
    df2 = X.simulate(cfg, dt_s=3600.0, future_current_A=I + 2.0)
    assert df2["T_conductor_C1_C"].max() > limit - 0.2             # ... and just above it, it is (about) reached
    assert res["verification"]["plus_1_exceeds"]


def test_search_reports_explicit_statuses():
    m = model(transport=False)
    # an absurd prior load: either the warm-up exceeds the limit or no converged state exists (thermal runaway); both are explicit
    # infeasible statuses and never a rating
    assert C.find_current_limit(m, 40.0, prior_A=5000.0)["status"] in ("infeasible_initial_state_exceeds_limit", "prior_load_solver_failure")
    assert C.find_current_limit(m, 1.0e6, prior_A=100.0, max_expand=2)["status"] == "no_upper_bracket"
    assert C.find_current_limit(m, 10.0, prior_A=0.0)["status"] == "infeasible_initial_state_exceeds_limit"
    cfg = small_cfg()                                            # background that warms during the horizon (reaches the cable slightly)
    cfg["background"]["temperature"]["t_h"] = [-96.0, 0.0, 6.0, 73.0]; cfg["background"]["temperature"]["values"] = [15.0, 15.0, 60.0, 60.0]
    warm = C.CoupledModel(cfg, HMAP, {"sand": SAND}, transport=False)
    assert C.find_current_limit(warm, 15.0005, prior_A=0.0)["status"] == "infeasible_even_without_loading"


def test_load_shape_multiplier_search_scales_linearly_in_the_constant_case():
    m = model(transport=False)
    a = C.find_current_limit(m, 40.0, prior_A=150.0, I_guess=300.0, tol_A=0.25)
    b = C.find_current_limit(m, 40.0, prior_A=150.0, shape_fn=lambda t: 200.0, I_guess=1.5, tol_A=0.002)
    assert a["status"] == b["status"] == "ok"
    assert abs(b["multiplier"] * 200.0 - a["I_star_A"]) / a["I_star_A"] < 0.01


def test_surface_rain_is_capacity_limited_and_runoff_is_counted():
    names = np.full((10, 3), "sand", dtype=object)
    th = np.full((10, 3), 0.08)
    dxs, dys = np.full(3, 0.02), np.full(10, 0.02)
    g = H.HydroGrid(dxs, dys, np.r_[0.0, np.cumsum(dys)], names, {"sand": SAND}, th, vapour=False, gravity=False)
    sf = SF.SurfaceWater(np.array([0.0, 100.0]), np.array([1.0, 1.0]), SAND, lambda: float(g.theta[0].mean()))
    g.bnd["top"] = ("flux", sf.flux)
    T = np.full((10, 3), 15.0)
    w0 = g.total_water_m3_per_m()
    for k in range(6):
        g.step(3600.0, T, k + 1.0); sf.account(k + 1.0, 3600.0)
    gained = g.total_water_m3_per_m() - w0
    expected = 6 * 1e-3 * 0.06                                       # 1 mm/h x 6 h over a 6 cm wide column
    assert abs(gained - expected) / expected < 0.02
    assert sf.runoff_m == 0.0 and sf.infiltrated_m > 0
