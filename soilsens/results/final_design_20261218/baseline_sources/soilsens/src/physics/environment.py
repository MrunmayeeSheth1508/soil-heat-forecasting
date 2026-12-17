"""physics/environment.py - forecast (or declared, or observed) environment for the LOCAL model: temperature AND moisture AND rain.

Extends physics/adapter.py (which handled only the temperature at burial depth) to the full depth profile and, new, to the
hydraulic side. Rules (V4 sections 16.1, 16.4, 22.4):
  * Background enters ONLY as initial profile and boundary conditions; it never overwrites a local cell state.
  * Depth interpolation is linear between the measured depths 5,10,20,50,100 cm. Below 100 cm the 100 cm value is held; this
    deeper-boundary assumption is declared in the provenance (it is not a measurement).
  * Missing temperature or moisture inside a window that the model needs is an ERROR, never filled.
  * Future measured rain is NOT an input to a forecast assessment: no weather-forecast product exists in this project, so the
    future rain of forecast modes is zero and labelled "unavailable", not "dry". Only the retrospective diagnostic mode
    ('observed_future') may use recorded future rain, and it is labelled as such.
  * Moisture above the proxy porosity is flagged (counted) and, where a head is needed, limited to saturation; never silent.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..data.loader import DEPTHS_CM
from . import hydro as H
from .adapter import MODES, PRE_H

DEPTHS_M = [d / 100.0 for d in DEPTHS_CM]


@dataclass
class Environment:
    t_h: np.ndarray                  # -PRE_H .. horizon (hourly)
    T: np.ndarray                    # (5, nt) total temperature, C
    theta: np.ndarray                # (5, nt) volumetric moisture, m3/m3
    rain_mm_h: np.ndarray            # (nt,) hour-ending rain; 0 where future rain is unavailable
    mode: str
    provenance: dict = field(default_factory=dict)
    flags: dict = field(default_factory=dict)

    def T_profile(self):
        return DEPTHS_M, self.T.tolist()

    def T_at(self,y,t):
        col=np.array([np.interp(t,self.t_h,self.T[i]) for i in range(5)])
        return np.interp(y,DEPTHS_M,col)

    def theta_at(self, y, t):
        """theta(y, t) with linear interpolation in depth (held beyond the sensors) and in time."""
        y = np.atleast_1d(np.asarray(y, float))
        col = np.array([np.interp(t, self.t_h, self.theta[i]) for i in range(5)])
        return np.interp(y, DEPTHS_M, col)


def _require(a, what):
    if not np.isfinite(a).all():
        raise ValueError(f"environment: {what} has missing values inside the required window; no filling is applied")
    return a


def fixed_reference_theta(station: str, _cache={}) -> np.ndarray:
    """Declared fixed moisture reference: station development-period (2012-2017) median per depth. Not tuned to any outcome."""
    if station not in _cache:
        from ..forecasting import data as D
        st = D.load_arrays(station)
        dev = st.SM[(st.index.year >= 2012) & (st.index.year <= 2017)]
        med = np.nanmedian(dev, axis=0)
        if not np.isfinite(med).all():
            raise ValueError(f"{station}: development-period moisture median unavailable at some depth")
        _cache[station] = med
    return _cache[station]


def fixed_reference_climatology(station: str, month: int, _cache={}):
    """Declared fixed environmental reference for the MATCHED comparison: station DEVELOPMENT-period (2012-2017) median soil temperature and
    moisture per depth for the calendar month of the issue. Past-only information, declared before any outcome is seen, not tuned."""
    key = (station, month)
    if key not in _cache:
        from ..forecasting import data as D
        st = D.load_arrays(station)
        m = (st.index.year <= 2017) & (st.index.month == month)
        Tm, Mm = np.nanmedian(st.ST[m], axis=0), np.nanmedian(st.SM[m], axis=0)
        if not (np.isfinite(Tm).all() and np.isfinite(Mm).all()):
            raise ValueError(f"{station}: development-period climatology for month {month} unavailable at some depth")
        _cache[key] = (Tm, Mm)
    return _cache[key]


def build_environment(fc: dict, mode: str, fixed_T_C: float = 25.0, horizon_h: int = 72, pre_h: int = PRE_H,
                      fixed_kind: str = "climatology") -> Environment:
    if mode not in MODES:
        raise ValueError(mode)
    if not isinstance(pre_h,int) or pre_h<1 or pre_h+1>len(fc["hist_T"]):
        raise ValueError("Declared warm-up requires available complete hourly history")
    t_h = np.arange(-pre_h, horizon_h + 1, dtype=float)
    hT = _require(np.asarray(fc["hist_T"], float)[-(pre_h + 1):], "observed temperature history").T          # (5, pre_h+1)
    # moisture history: non-positive readings are invalid (flagged source data, never reset to zero); CAUSAL forward fill with a
    # 24 h limit over the full 168 h history is allowed (V4 15.3) and every filled hour is counted in the flags.
    hM_full = np.asarray(fc["hist_M"], float).copy()
    hM_full[hM_full <= 0.0] = np.nan
    n_invalid = int(np.isnan(hM_full[-(pre_h + 1):]).sum())
    filled = pd.DataFrame(hM_full).ffill(limit=24).to_numpy()
    hM = filled[-(pre_h + 1):].T
    n_filled = int(np.isnan(hM_full[-(pre_h + 1):]).sum() - np.isnan(filled[-(pre_h + 1):]).sum())
    hP = np.asarray(fc["hist_P"], float)[-(pre_h + 1):]
    prov, flags = {}, {"moisture_hours_invalid_or_missing_in_window": n_invalid, "moisture_hours_causally_filled": n_filled}
    if mode == "fixed_reference" and fixed_kind == "climatology":
        # MATCHED comparison: the observed history is kept (identical local initial state in every mode); only the FUTURE background is replaced
        Tm, Mm = fixed_reference_climatology(fc["station"], pd.Timestamp(fc["issue"]).month)
        fT = np.repeat(Tm[:, None], horizon_h, 1); fM = np.repeat(Mm[:, None], horizon_h, 1)
        prov["temperature"] = "future = station development-period (2012-2017) median for the issue month, per depth (declared fixed reference); history observed"
        prov["moisture"] = "future = same climatology for moisture; history observed"
    elif mode == "fixed_reference":
        fT = np.full((5, horizon_h), fixed_T_C); hT = np.full_like(hT, fixed_T_C)
        ref = fixed_reference_theta(fc["station"]); hM = np.repeat(ref[:, None], pre_h + 1, 1); fM = np.repeat(ref[:, None], horizon_h, 1)
        prov["temperature"] = f"declared constant {fixed_T_C} C (scenario)"
        prov["moisture"] = "station development-period (2012-2017) median per depth (declared reference)"
    elif mode == "observed_future":
        fT = _require(np.asarray(fc["recorded_T"], float)[:horizon_h], "recorded future temperature").T
        fM = np.asarray(fc["recorded_M"], float)[:horizon_h].T
        prov["temperature"] = prov["moisture"] = "recorded future observations (RETROSPECTIVE DIAGNOSTIC, not a forecast)"
    else:
        fT = _require(np.asarray(fc["fc_T"], float)[:horizon_h], f"{mode} temperature forecast").T
        fM = np.asarray(fc["fc_M"], float)[:horizon_h].T
        prov["temperature"] = prov["moisture"] = f"{fc['model']} forecast issued {pd.Timestamp(fc['issue'])}"
    # moisture: the whole used window must be finite; flag and refuse rather than fill
    M = np.concatenate([hM, fM], axis=1)
    if not np.isfinite(M).all():
        bad = [DEPTHS_CM[i] for i in range(5) if not np.isfinite(M[i]).all()]
        raise ValueError(f"environment: moisture missing at depth(s) {bad} cm inside the required window ({mode}); case unsupported")
    T = np.concatenate([hT, fT], axis=1)
    # rain
    if np.isnan(hP).any():
        flags["missing_rain_hours"] = int(np.isnan(hP).sum())
    rain = np.zeros(len(t_h))
    rain[:pre_h + 1] = np.nan_to_num(hP, nan=0.0)
    if mode == "observed_future":
        rP = np.asarray(fc["recorded_P"], float)[:horizon_h]
        flags["missing_future_rain_hours"] = int(np.isnan(rP).sum())
        rain[pre_h + 1:] = np.nan_to_num(rP, nan=0.0)
        prov["rain"] = "recorded future rain (retrospective diagnostic)"
    else:
        prov["rain"] = "past observed rain only; future rain UNAVAILABLE (no weather-forecast input) and set to 0, which is not a dry forecast"
    prov["deeper_than_100cm"] = "held at the 100 cm value (declared boundary assumption, not a measurement)"
    return Environment(t_h=t_h, T=T, theta=M, rain_mm_h=rain, mode=mode, provenance=prov, flags=flags)


class MaterialEnvironmentIncompatible(ValueError):
    """Observed/forecast water state is outside the declared proxy support."""


def validate_material_environment(env,material):
    lower=float(material.th_tab[0]);upper=float(material.theta_s)
    invalid=(~np.isfinite(env.theta)) | (env.theta<lower) | (env.theta>upper)
    if invalid.any():
        depth,time_index=np.argwhere(invalid)[0]
        raise MaterialEnvironmentIncompatible(
            f"{int(invalid.sum())} environmental water values incompatible with {material.name}: "
            f"theta={env.theta[depth,time_index]:.8g}, supported [{lower:.8g},{upper:.8g}], "
            f"depth={DEPTHS_CM[depth]}cm, relative time={env.t_h[time_index]:g}h. "
            "No observation was clipped; station-specific material/calibration evidence is required.")


def far_head_function(env: Environment, material: "H.HydraulicMaterial", counter: dict, policy="strict"):

    """psi_b(y, t) for the native soil from the background moisture profile via the material retention curve."""
    if policy not in ("strict","legacy_clip_labelled"):raise ValueError("Unknown moisture admissibility policy")
    if policy=="strict":validate_material_environment(env,material)
    lo,hi=(float(material.th_tab[0]),material.theta_s) if policy=="strict" else (material.theta_r+3e-4,material.theta_s-3e-4)

    def f(y, t):
        th = env.theta_at(y, t)
        counter["above_porosity"] = counter.get("above_porosity", 0) + int((th >= hi).sum())
        counter["below_residual"] = counter.get("below_residual", 0) + int((th <= lo).sum())
        return material.psi_of(np.clip(th, lo, hi))
    f.temperature = env.T_at
    return f


def apply_scenario(env: Environment, dT: float = 0.0, theta_scale: float = 1.0) -> Environment:
    """DECLARED climate scenario applied to the whole environment (history and future): uniform temperature offset and a moisture scale.
    It is a what-if, not a prediction; the provenance records it."""
    import copy
    e = copy.deepcopy(env)
    e.T = e.T + float(dT)
    e.theta = e.theta * float(theta_scale)
    e.provenance = dict(e.provenance, scenario=f"declared scenario: temperature {dT:+.1f} C, moisture x{theta_scale:.2f} (what-if, NOT a forecast)")
    return e


def with_residual(env: Environment, dT: np.ndarray, dM: np.ndarray) -> Environment:
    """Add one complete 72 h x 5 depth error trajectory (temperature, moisture) to the FUTURE part of a forecast environment, keeping the
    cross-depth and temporal dependence of the residual together (V4 15.7). dT, dM: (72, 5)."""
    import copy
    e = copy.deepcopy(env)
    k = e.t_h > 0
    n = int(k.sum())
    if dT.shape != (n, 5) or dM.shape != (n, 5):
        raise ValueError(f"residual trajectory must be ({n}, 5)")
    e.T[:, k] = e.T[:, k] + dT.T
    e.theta[:, k] = e.theta[:, k] + dM.T
    e.provenance = dict(e.provenance, residual="development residual trajectory added to the forecast (uncertainty propagation)")
    return e
