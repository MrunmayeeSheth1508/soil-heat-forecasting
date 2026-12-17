"""
physics/adapter.py - the single explicit mapping from environmental series to cable-model inputs.

Rules enforced here:
  * Background temperature enters ONLY as the far-boundary series of the local model (and as the initial profile).
    It is never written into a local backfill/native cell state.
  * Depth interpolation is linear between measured USCRN depths (5,10,20,50,100 cm). A burial depth outside
    [5,100] cm is refused (no silent extrapolation).
  * Modes are labelled. 'observed_future' is a retrospective diagnostic, never a forecast.
  * Forecast background MOISTURE is not applied to any local cell (local moisture is a prescribed scenario in the
    thermal-only radial model; transport is not enabled for this path). It is carried for display only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..data.loader import DEPTHS_CM

MODES = ("fixed_reference", "persistence", "trained_forecast", "observed_future")
MODE_LABEL = {"fixed_reference": "Fixed environmental reference (declared)",
              "persistence": "Persistence forecast (hold issue-time ground temperature)",
              "trained_forecast": "Trained ML forecast",
              "observed_future": "Subsequently observed (retrospective diagnostic - NOT a forecast)"}
PRE_H = 96          # prior-loading history length used by the reference installation (h)


class UnsupportedDepth(ValueError):
    pass


def interp_depth(values_by_depth: np.ndarray, burial_depth_m: float) -> np.ndarray:
    """values_by_depth: (T, 5) at DEPTHS_CM -> (T,) at burial depth. NaN rows stay NaN."""
    z = burial_depth_m * 100.0
    if z < DEPTHS_CM[0] or z > DEPTHS_CM[-1]:
        raise UnsupportedDepth(f"burial depth {burial_depth_m:.3f} m is outside the measured USCRN range "
                               f"[{DEPTHS_CM[0]/100:.2f}, {DEPTHS_CM[-1]/100:.2f}] m; extrapolation is not supported")
    v = np.asarray(values_by_depth, float)
    out = np.full(v.shape[0], np.nan)
    ok = np.isfinite(v).all(1)
    for t in np.where(ok)[0]:
        out[t] = np.interp(z, DEPTHS_CM, v[t])
    return out


def background_series(fc: dict, mode: str, burial_depth_m: float, fixed_value_C: float = 25.0, horizon_h: int = 72):
    """Return (t_h, T_C, provenance) with t_h = 0 at the issue; -PRE_H..0 observed, 0..horizon_h per mode."""
    if mode not in MODES:
        raise ValueError(mode)
    hist = interp_depth(fc["hist_T"], burial_depth_m)[-(PRE_H + 1):]            # hours -96..0 (observed)
    if np.isnan(hist).any():
        raise ValueError("observed ground temperature has gaps inside the prior-loading window; cannot initialise")
    t_hist = np.arange(-PRE_H, 1, dtype=float)
    if mode == "fixed_reference":
        fut = np.full(horizon_h, fixed_value_C); hist = np.full_like(hist, fixed_value_C)
        prov = f"declared constant {fixed_value_C} C (scenario); not a measurement or forecast"
    elif mode == "observed_future":
        fut = interp_depth(fc["recorded_T"], burial_depth_m)[:horizon_h]
        prov = "recorded future observations (retrospective diagnostic only)"
    else:
        fut = interp_depth(fc["fc_T"], burial_depth_m)[:horizon_h]
        prov = f"{fc['model']} forecast issued {pd.Timestamp(fc['issue'])}"
    if np.isnan(fut).any():
        raise ValueError(f"{mode}: forecast/observation has missing values at burial depth (issue-time temperature invalid)")
    return np.concatenate([t_hist, np.arange(1, horizon_h + 1, dtype=float)]), np.concatenate([hist, fut]), prov
