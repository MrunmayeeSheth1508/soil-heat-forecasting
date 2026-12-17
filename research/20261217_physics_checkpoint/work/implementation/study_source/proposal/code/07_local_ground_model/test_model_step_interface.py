"""
Tests for the Model step-by-step interface added to cross_section_thermal_solver.py.

Run from the solver directory:
    python -m pytest test_model_step_interface.py -v

Six tests cover the public API: initialise, thermal_step, conductor_temperatures,
T_field, update_k_from_theta, and properties (grid, region_array, cable_footprint_mask).
The cfg2d() helper from test_cross_section_solver.py is reused so the config
satisfies the full JSON-schema validation.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import radial_thermal_solver as R
import cross_section_thermal_solver as C
from make_examples import sn, ser, pge_example  # sn / ser helpers used by cfg2d


# ---------------------------------------------------------------------------
# Reuse the cfg2d helper from test_cross_section_solver.py
# ---------------------------------------------------------------------------
from test_cross_section_solver import cfg2d, mat_const


@pytest.fixture(scope="module")
def built_model():
    """Build a small single-cable 2D model for interface tests."""
    cfg = cfg2d(
        cables_xy=((0.0, 0.9),),
        k_soil=1.2, k_ins=0.4,
        Cv=2.0e6,
        X_half=4.0, H=4.0,       # small domain for fast tests
        h_fine=0.008, h_max=0.4, # h_fine must be < cable outer radius (~0.017 m)
        I=400.0, bg=20.0,
        hist_h=24.0, fut_h=24.0,
    )
    return C.build_model(cfg, refine=1.0)


# ---------------------------------------------------------------------------
# Test 1: properties exist and have correct shapes/types
# ---------------------------------------------------------------------------
def test_properties(built_model):
    m = built_model
    g = m.grid
    assert hasattr(g, "Nx") and hasattr(g, "Ny"), "grid must have Nx, Ny"
    assert m.region_array.shape == (g.Ny, g.Nx), (
        f"region_array shape {m.region_array.shape} != ({g.Ny},{g.Nx})"
    )
    assert m.cable_footprint_mask.shape == (g.Ny, g.Nx), (
        f"cable_footprint_mask shape {m.cable_footprint_mask.shape} != ({g.Ny},{g.Nx})"
    )
    assert m.cable_footprint_mask.dtype == bool, "cable_footprint_mask must be bool"
    assert m.cable_footprint_mask.any(), "no footprint cells found"


# ---------------------------------------------------------------------------
# Test 2: initialise sets T and T_initial; both equal at t0
# ---------------------------------------------------------------------------
def test_initialise(built_model):
    m = built_model
    T = m.initialise(t0=0.0)
    assert hasattr(m, "T"), "m.T not set after initialise()"
    assert hasattr(m, "T_initial"), "m.T_initial not set after initialise()"
    assert T.shape == (m.Ntot,), f"T shape {T.shape} != ({m.Ntot},)"
    np.testing.assert_array_equal(m.T, m.T_initial)


# ---------------------------------------------------------------------------
# Test 3: thermal_step raises RuntimeError before initialise()
# ---------------------------------------------------------------------------
def test_thermal_step_requires_initialise():
    cfg = cfg2d(
        cables_xy=((0.0, 0.9),),
        k_soil=1.2, k_ins=0.4, Cv=2.0e6,
        X_half=4.0, H=4.0, h_fine=0.008, h_max=0.4,
        I=400.0, bg=20.0, hist_h=24.0, fut_h=24.0,
    )
    m = C.build_model(cfg, refine=1.0)
    # do NOT call initialise
    with pytest.raises(RuntimeError, match="initialise"):
        m.thermal_step(I=400.0, t_old=0.0, t_new=1.0)


# ---------------------------------------------------------------------------
# Test 4: thermal_step advances T; conductor heats up under load
# ---------------------------------------------------------------------------
def test_thermal_step_heats_conductor(built_model):
    m = built_model
    m.initialise(t0=0.0)
    T0_cond = m.conductor_temperatures()["C1"]

    dt_s = 3600.0
    for step in range(6):
        m.thermal_step(I=400.0, t_old=float(step), t_new=float(step + 1), dt_s=dt_s)

    T6_cond = m.conductor_temperatures()["C1"]
    assert T6_cond > T0_cond + 1.0, (
        f"Conductor temperature did not rise meaningfully: {T0_cond:.2f} -> {T6_cond:.2f} °C"
    )


# ---------------------------------------------------------------------------
# Test 5: T_field returns correct shape; footprint cells are warm under load
# ---------------------------------------------------------------------------
def test_T_field_shape_and_footprint(built_model):
    m = built_model
    m.initialise(t0=0.0)
    for step in range(4):
        m.thermal_step(I=500.0, t_old=float(step), t_new=float(step + 1), dt_s=3600.0)

    Tf = m.T_field()
    g = m.grid
    assert Tf.shape == (g.Ny, g.Nx), f"T_field shape {Tf.shape} != ({g.Ny},{g.Nx})"
    fp_mean = Tf[m.cable_footprint_mask].mean()
    bg_T = 20.0
    assert fp_mean > bg_T + 0.5, (
        f"Footprint cells not appreciably warmer than background: {fp_mean:.2f} vs {bg_T}"
    )


# ---------------------------------------------------------------------------
# Test 6: update_k_from_theta invalidates LU cache; re-step does not raise
# ---------------------------------------------------------------------------
def test_update_k_from_theta_invalidates_cache(built_model):
    m = built_model
    m.initialise(t0=0.0)
    m.thermal_step(I=300.0, t_old=0.0, t_new=1.0, dt_s=3600.0)
    assert len(m._lu) > 0, "LU cache should be populated after thermal_step"

    g = m.grid
    theta_field = np.full((g.Ny, g.Nx), 0.15)
    m.update_k_from_theta(theta_field)
    assert len(m._lu) == 0, "LU cache should be cleared after update_k_from_theta"

    # step again — must refactorise and not raise
    m.thermal_step(I=300.0, t_old=1.0, t_new=2.0, dt_s=3600.0)
