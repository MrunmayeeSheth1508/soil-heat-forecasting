"""Regression tests for the hydraulic tables: bounded capacity (no vertical retention plateaus), exact inverse, exact Jacobian ingredients."""
import numpy as np
import pytest

from soilsens.src.physics import hydro as H

MATS = {"sand": ("DARM_SAND", 0.391), "silt": ("DARM_SILT", 0.356), "loam": ("DARM_LOAM", 0.364), "fbf": ("DARM_FBF", 0.404)}


@pytest.mark.parametrize("name", list(MATS))
def test_capacity_is_bounded_and_positive(name):
    m = H.HydraulicMaterial(name, *MATS[name])
    C = m.C_of(m.psi_tab[:-60])
    assert np.all(C > 0)
    assert C.max() < 1000.0, f"{name}: dtheta/dpsi up to {C.max():.3g} 1/m would stall Newton (plateau in the measured envelope)"


@pytest.mark.parametrize("name", list(MATS))
def test_psi_of_is_the_exact_inverse_of_theta_of(name):
    m = H.HydraulicMaterial(name, *MATS[name])
    th = np.linspace(m.th_tab[5], m.th_tab[-70], 200)
    assert np.max(np.abs(m.theta_of(m.psi_of(th)) - th)) < 1e-9


@pytest.mark.parametrize("name", list(MATS))
def test_dK_matches_finite_difference(name):
    m = H.HydraulicMaterial(name, *MATS[name])
    th = np.linspace(m.th_tab[20], m.th_tab[-80], 50); h = 1e-7
    fd = (m.K_of(th + h) - m.K_of(th - h)) / (2 * h)
    ok = np.abs(m.dK_of(th) - fd) <= 1e-4 * np.maximum(np.abs(fd), 1e-12) + 1e-14
    assert ok.mean() > 0.95
