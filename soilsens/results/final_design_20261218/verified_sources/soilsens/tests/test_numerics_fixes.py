"""Regression tests for the corrections made on 2026-12-17: cable-footprint area correction, singular-Jacobian handling, unresolved search
candidates, and loss/conductivity hooks."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "proposal" / "code" / "07_local_ground_model"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cross_section_thermal_solver as X                      # noqa: E402
from soilsens.src.physics import coupled as C, hydro as H     # noqa: E402
from test_coupled import small_cfg, HMAP, SAND                # noqa: E402


def conductor_after(refine, corr, hours=24, I=450.0):
    cfg = small_cfg(h_fine=0.012)
    m = C.CoupledModel(cfg, HMAP, {"sand": SAND}, transport=False, refine=refine, footprint_correction=corr)
    m.initialise(-hours)
    for k in range(hours):
        m.step(I, 1.0)
    return float(np.mean(list(m.th.conductor_temperatures().values())))


def test_footprint_correction_reduces_mesh_dependence():
    meshes = (0.8, 1.0, 1.3, 1.7)
    off = [conductor_after(r, False) for r in meshes]
    on = [conductor_after(r, True) for r in meshes]
    assert np.ptp(on) < np.ptp(off), (off, on)


def test_footprint_correction_bookkeeping_is_consistent():
    cfg = small_cfg(h_fine=0.012)
    m = C.CoupledModel(cfg, HMAP, {"sand": SAND}, transport=False, footprint_correction=True)
    for ch in m.th.chains:
        assert ch["r_eff_m"] > 0 and ch["G_surf"] > 0
        # the corrected conductance must equal the series combination of the raw one and the stored resistance
        assert abs(1.0 / ch["G_surf"] - (1.0 / ch["G_surf_raw"] + ch["R_footprint_corr"])) < 1e-9
    off = C.CoupledModel(cfg, HMAP, {"sand": SAND}, transport=False, footprint_correction=False)
    for ch in off.th.chains:
        assert ch["R_footprint_corr"] == 0.0 and ch["G_surf"] == ch["G_surf_raw"]


def test_singular_jacobian_becomes_substep_halving_not_a_crash(monkeypatch):
    import soilsens.src.physics.hydro as HH
    real = HH.splu
    calls = {"n": 0}

    def flaky(J):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("Factor is exactly singular")
        return real(J)
    monkeypatch.setattr(HH, "splu", flaky)
    m = C.CoupledModel(small_cfg(), HMAP, {"sand": SAND}, transport=True, balanced=False)
    m.initialise(-2.0)
    m.step(300.0, 1.0)                                  # must not raise: the failed attempt is retried with smaller sub-steps
    assert calls["n"] > 1


def test_search_records_unresolved_candidates_and_remains_bracketed(monkeypatch):
    m = C.CoupledModel(small_cfg(), HMAP, {"sand": SAND}, transport=False)
    real = C.peak_for

    def failing(model, snap, I_fn, *a, **k):
        if I_fn(0.0) > 800.0:                           # far above the limit: the Picard iteration fails
            raise RuntimeError("thermal_step: Picard iteration did not converge")
        return real(model, snap, I_fn, *a, **k)
    monkeypatch.setattr(C, "peak_for", failing)
    out = C.find_current_limit(m, 60.0, 100.0, I_guess=900.0)
    assert out["status"].startswith("ok"), out.get("error")
    assert out["I_star_A"] > 0
    assert out["verification"]["plus_1_exceeds"]
    assert out.get("unresolved_candidates"), "candidates that failed to converge must be reported, not hidden"
    assert min(u["x"] for u in out["unresolved_candidates"]) > out["I_star_A"]


def test_k_scale_and_field_multiplier_change_the_solution():
    base = conductor_after(1.0, True, hours=12)
    cfg = small_cfg(h_fine=0.012)
    m = C.CoupledModel(cfg, HMAP, {"sand": SAND}, transport=False, k_scale=0.7, footprint_correction=True)
    m.initialise(-12.0)
    for k in range(12):
        m.step(450.0, 1.0)
    assert float(np.mean(list(m.th.conductor_temperatures().values()))) > base + 0.5


def test_water_mass_is_conserved_in_a_closed_domain_with_heating():
    m = C.CoupledModel(small_cfg(), HMAP, {"sand": SAND}, transport=True, vapour=True)
    m.initialise(-48.0)
    w0 = m.hy.total_water_m3_per_m()
    for k in range(48):
        m.step(450.0, 1.0)
    w1 = m.hy.total_water_m3_per_m()
    bal = m.hy.balance_total_m3_per_s() * 48 * 3600.0           # the declared balancing source (zero for a balanced closed background)
    assert abs((w1 - w0) - bal) < 1e-6 * abs(w0) + 1e-9
