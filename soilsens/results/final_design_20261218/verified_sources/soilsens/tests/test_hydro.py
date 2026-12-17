"""Verification of the implicit water-transport module (separate from any experimental-agreement claim)."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from soilsens.src.physics import hydro as H   # noqa: E402

FBF = H.HydraulicMaterial("fbf", "DARM_FBF", 0.404)
SAND = H.HydraulicMaterial("sand", "DARM_SAND", 0.391)
MATS = {"fbf": FBF, "sand": SAND}


def grid(nx=3, ny=24, dx=0.02, dy=0.02, names=None, theta=0.2, **kw):
    dxs, dys = np.full(nx, dx), np.full(ny, dy)
    ye = np.r_[0.0, np.cumsum(dys)]
    mn = names if names is not None else np.full((ny, nx), "sand", dtype=object)
    th = np.full((ny, nx), theta) if np.isscalar(theta) else theta
    return H.HydroGrid(dxs, dys, ye, mn, MATS, th, **kw)


def test_retention_follows_the_measured_curve_and_continuation_quality_is_reported():
    import local_moisture_transport as LMT
    for M in MATS.values():
        c = LMT._load_curves(M.dataset_id)
        inside = (c["retention_theta"] > M.th_tab[0] + 1e-3) & (c["retention_theta"] < M.th_tab[-1] - 1e-3) & (c["retention_psi_m"] < 0)
        pred = np.log10(-M.psi_of(c["retention_theta"][inside]))
        meas = np.log10(-c["retention_psi_m"][inside])
        assert np.median(np.abs(pred - meas)) < 0.15          # table is the measured curve, not a poor global fit
        assert np.isfinite(M.fit_rms_log10_suction)           # K-continuation fit quality is stored, not hidden
        assert np.all(np.diff(M.psi_tab) > 0)                 # strictly monotone
        assert np.all(M.K_tab > 0) and M.K_of(M.th_tab[-1]) > M.K_of(M.th_tab[0])


def test_hydrostatic_column_stays_in_equilibrium_with_gravity():
    g = grid(nx=2, ny=30, theta=0.2, vapour=False, vapour_storage=False)
    # equilibrium: head psi - y = const, bottom boundary holds the equilibrium head
    h0, yc = -0.9, g.yc
    psi = h0 + yc[:, None] * np.ones((1, 2))
    th = SAND.theta_of(psi)
    g.theta = th.copy(); g.u = SAND.psi_of(th)
    g.bnd["bottom"] = ("head", lambda y, t: np.full_like(y, h0 + g.ye[-1]))
    T = np.full((g.Ny, g.Nx), 15.0)
    th0 = g.theta.copy()
    for k in range(24):
        g.step(3600.0, T, k + 1.0)
    assert np.max(np.abs(g.theta - th0)) < 2e-3


def test_equal_moisture_across_two_materials_is_not_equilibrium_but_equal_head_is():
    names = np.full((10, 4), "sand", dtype=object); names[:, :2] = "fbf"
    T = np.full((10, 4), 15.0)
    th = np.full((10, 4), 0.20)
    g = grid(nx=4, ny=10, names=names, theta=th, vapour=False, gravity=False)
    left0 = g.mean_theta("fbf")
    for k in range(6):
        g.step(1800.0, T, 0.5 * (k + 1))
    assert g.mean_theta("fbf") - left0 > 0.01               # equal theta -> the finer FBF draws water from the sand
    # equal pressure head across the interface -> no flow, although the moisture contents differ
    psi_f = FBF.psi_of(0.385)
    th2 = np.where(names == "fbf", 0.385, SAND.theta_of(np.full(names.shape, psi_f)))
    assert abs(th2[0, 0] - th2[0, 3]) > 0.2
    g2 = grid(nx=4, ny=10, names=names, theta=th2, vapour=False, gravity=False)
    ref = g2.theta.copy()
    for k in range(6):
        g2.step(1800.0, T, 0.5 * (k + 1))
    assert np.max(np.abs(g2.theta - ref)) < 5e-4


def test_closed_domain_conserves_water_to_round_off_even_with_vapour_and_thermal_gradient():
    names = np.full((16, 6), "sand", dtype=object); names[:8, :] = "fbf"
    th = np.where(names == "fbf", 0.25, 0.08)
    g = grid(nx=6, ny=16, names=names, theta=th, vapour=True, vapour_storage=True, thermal_liquid=True)
    T = np.tile(np.linspace(60.0, 20.0, 16)[:, None], (1, 6))
    g.temperature = T.copy()
    g.temperature = T.copy()
    w0 = g.total_water_m3_per_m()
    for k in range(48):
        r = g.step(3600.0, T, k + 1.0)
        assert r.mass_residual_rel < 1e-6
    rel = abs(g.total_water_m3_per_m() - w0) / w0
    assert rel < 1e-8        # full liquid-plus-vapour storage, at the actual temperature


def test_head_boundary_inflow_equals_stored_change():
    g = grid(nx=3, ny=20, theta=0.10, vapour=False, vapour_storage=False, gravity=False)
    wet = SAND.psi_of(0.25)
    g.bnd["left"] = ("head", lambda y, t: np.full_like(y, wet))
    T = np.full((20, 3), 15.0)
    w0 = g.total_water_m3_per_m(); inflow = 0.0
    for k in range(12):
        r = g.step(1800.0, T, (k + 1) * 0.5); inflow += r.boundary_inflow_m3_per_m
    assert inflow > 0
    assert abs((g.total_water_m3_per_m() - w0) - inflow) / inflow < 1e-3


def test_thermal_vapour_moves_water_from_hot_to_cold_and_cools_the_source_cell():
    g = grid(nx=3, ny=20, theta=0.06, vapour=True, vapour_storage=True)
    T = np.tile(np.linspace(80.0, 20.0, 20)[:, None], (1, 3))

    def vapour_mass():
        return float(((g.phi - g.theta) * SAND.rho_v(g.theta, T) * g.V).sum())
    v0 = vapour_mass()
    r = g.step(3600.0, T, 1.0)
    S = r.heat_source_W_per_m
    assert S[0].sum() < 0.0                      # evaporating hot end loses latent heat
    assert S[1:3].sum() > S[0].sum()
    # the net phase change of a closed domain equals the change of the vapour reservoir (mass bookkeeping)
    assert abs(r.evaporation_kg_per_m - (vapour_mass() - v0)) < 1e-3 * max(abs(vapour_mass() - v0), 1e-12) + 1e-12
    for k in range(23):
        g.step(3600.0, T, k + 2.0)
    assert g.theta[0].mean() < 0.06 - 0.01       # hot end dried
    assert g.theta[5:15].mean() > 0.06           # water redistributed to the cooler soil


def test_cable_and_duct_cells_are_impermeable_and_theta_is_not_clipped():
    names = np.full((8, 5), "sand", dtype=object); names[3:5, 2] = None
    g = grid(nx=5, ny=8, names=names, theta=0.15, vapour=False)
    assert not g.active[3, 2]
    with pytest.raises(H.InvalidMoistureState):
        grid(nx=3, ny=4, theta=0.50)            # above porosity: refused, never clipped
    with pytest.raises(H.InvalidMoistureState):
        grid(nx=3, ny=4, theta=0.0005)


def test_energy_source_signs_evaporation_cools_condensation_heats():
    g = grid(nx=3, ny=14, theta=0.05, vapour=True, vapour_storage=True)
    T = np.tile(np.linspace(70.0, 20.0, 14)[:, None], (1, 3))
    r = g.step(3600.0, T, 1.0)
    S = r.heat_source_W_per_m
    assert S[:3].mean() < S[-3:].mean()
