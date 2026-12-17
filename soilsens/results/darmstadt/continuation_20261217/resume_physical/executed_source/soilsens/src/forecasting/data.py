"""
forecasting/data.py - issue/window construction for the environmental forecasting models.

Contract (per issue, issue hour = 08:00 local standard time):
  inputs : hours -167..0 inclusive (168 h)
  outputs: hours +1..+72 for temperature and volumetric moisture at 5/10/20/50/100 cm  (720 scalars)
  temperature target = T(issue+h) - T(issue)   (restored to absolute for reporting; needs a valid issue-time T)
  moisture target    = absolute volumetric moisture (no issue-time transform, so no hidden moisture input)

Input variants (strictly nested; excluded descendants are never built):
  V1 temperature history + common non-moisture context (air T, solar, RH, calendar)
  V2 V1 + rainfall history
  V3 V2 + current moisture context (trailing 24 h mean per depth, one value + validity flag per depth)
  V4 V3 + moisture history (hourly moisture channels + masks)
Causal filling only: forward-fill (limit FFILL_H) over the station series, then zero + mask flag. Targets are never filled.
Scaling statistics come from the training period only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ..data.loader import DEPTHS_CM, load_station_all_years, available_stations

HIST = 168
HORIZON = 72
ISSUE_HOUR = 8
FFILL_H = 6
VARIANTS = ("V1", "V2", "V3", "V4")
ST_COLS = [f"ST_{d}cm" for d in DEPTHS_CM]
SM_COLS = [f"SM_{d}cm" for d in DEPTHS_CM]
CTX_COLS = ["Tair_C", "solar_Wm2", "RH_pct"]


@dataclass
class StationArrays:
    name: str
    index: pd.DatetimeIndex
    ST: np.ndarray      # (N,5) raw, NaN gaps
    SM: np.ndarray
    P: np.ndarray       # (N,)
    CTX: np.ndarray     # (N,3)


def load_arrays(station: str) -> StationArrays:
    df = load_station_all_years(station)
    return StationArrays(station, df.index, df[ST_COLS].to_numpy(float), df[SM_COLS].to_numpy(float),
                         df["P_mm"].to_numpy(float), df[CTX_COLS].to_numpy(float))


def _ffill(a: np.ndarray, limit: int) -> np.ndarray:
    """causal forward fill along axis 0 with a maximum run length."""
    return pd.DataFrame(a).ffill(limit=limit).to_numpy()


def _age(a: np.ndarray, cap: int = 24) -> np.ndarray:
    """hours since last valid observation (0 where valid), causal, capped."""
    valid = np.isfinite(a)
    out = np.zeros(a.shape, float)
    cnt = np.full(a.shape[1:], cap, float)
    for i in range(a.shape[0]):
        cnt = np.where(valid[i], 0.0, np.minimum(cnt + 1, cap))
        out[i] = cnt
    return out


def issue_indices(st: StationArrays, years: Tuple[int, int], stride_days: int = 1,
                  issues: Optional[pd.DatetimeIndex] = None) -> np.ndarray:
    """integer positions of issue hours inside the station index (needs full history and horizon)."""
    idx = st.index
    if issues is None:
        cand = np.where((idx.hour == ISSUE_HOUR) & (idx.year >= years[0]) & (idx.year <= years[1]))[0]
        cand = cand[::stride_days]
    else:
        pos = idx.get_indexer(issues)
        cand = pos[pos >= 0]
    return cand[(cand >= HIST - 1) & (cand + HORIZON < len(idx))]


@dataclass
class Scaler:
    st_mu: np.ndarray; st_sd: np.ndarray
    sm_mu: np.ndarray; sm_sd: np.ndarray
    ctx_mu: np.ndarray; ctx_sd: np.ndarray
    p_sd: float
    dT_sd: np.ndarray            # per depth, std of 72 h temperature change (train)
    sm_t_sd: np.ndarray          # per depth, std of moisture target (train)

    @staticmethod
    def fit(stations: List[StationArrays], years: Tuple[int, int], purge_end: "Optional[pd.Timestamp]" = None) -> "Scaler":
        def pool(get):
            vals = []
            for s in stations:
                m = (s.index.year >= years[0]) & (s.index.year <= years[1])
                vals.append(get(s)[m])
            return np.vstack(vals) if vals[0].ndim == 2 else np.concatenate(vals)
        st, sm, ctx, p = pool(lambda s: s.ST), pool(lambda s: s.SM), pool(lambda s: s.CTX), pool(lambda s: s.P)
        dT = []
        for s in stations:
            ii = issue_indices(s, years, stride_days=3)
            if purge_end is not None:          # purged protocol: the 24 h change must lie inside the training period
                ii = ii[(s.index[ii] + pd.Timedelta(hours=24)) < purge_end]
            if len(ii):
                dT.append(s.ST[ii + 24] - s.ST[ii])
        dT = np.vstack(dT)
        f = lambda x, ax=0: (np.nanmean(x, ax), np.nanstd(x, ax) + 1e-6)
        return Scaler(*f(st), *f(sm), *f(ctx), float(np.nanstd(p) + 1e-6), f(dT)[1], f(sm)[1])


def feature_names(variant: str) -> List[str]:
    n = [f"ST{d}" for d in DEPTHS_CM] + [f"STmask{d}" for d in DEPTHS_CM] + [f"STage{d}" for d in DEPTHS_CM]
    n += CTX_COLS + [f"{c}_mask" for c in CTX_COLS] + ["hod_sin", "hod_cos", "doy_sin", "doy_cos"]
    if variant in ("V2", "V3", "V4"):
        n += ["P", "P_mask"]
    if variant in ("V3", "V4"):
        n += [f"SMctx{d}" for d in DEPTHS_CM] + [f"SMctx_mask{d}" for d in DEPTHS_CM]
    if variant == "V4":
        n += [f"SM{d}" for d in DEPTHS_CM] + [f"SMmask{d}" for d in DEPTHS_CM]
    return n


def build(st: StationArrays, ii: np.ndarray, sc: Scaler, variant: str):
    """returns X (n,168,F) float32, targets/masks. Uses only data at or before each issue for X."""
    assert variant in VARIANTS
    N = len(st.index)
    ST_f = _ffill(st.ST, FFILL_H); SM_f = _ffill(st.SM, FFILL_H)
    CTX_f = _ffill(st.CTX, FFILL_H); P_f = st.P.copy()
    ST_age = _age(st.ST) / 24.0
    ST_z = np.nan_to_num((ST_f - sc.st_mu) / sc.st_sd); ST_m = np.isfinite(ST_f).astype(float)
    CTX_z = np.nan_to_num((CTX_f - sc.ctx_mu) / sc.ctx_sd); CTX_m = np.isfinite(CTX_f).astype(float)
    hod = st.index.hour.to_numpy(); doy = st.index.dayofyear.to_numpy()
    cal = np.stack([np.sin(2 * np.pi * hod / 24), np.cos(2 * np.pi * hod / 24),
                    np.sin(2 * np.pi * doy / 366), np.cos(2 * np.pi * doy / 366)], 1)
    chans = [ST_z, ST_m, ST_age, CTX_z, CTX_m, cal]
    if variant != "V1":
        P_m = np.isfinite(P_f).astype(float)
        chans += [np.nan_to_num(P_f / sc.p_sd)[:, None], P_m[:, None]]
    full = np.concatenate(chans, 1)
    SM_z = np.nan_to_num((SM_f - sc.sm_mu) / sc.sm_sd); SM_m = np.isfinite(SM_f).astype(float)
    sm_ctx = None
    if variant in ("V3", "V4"):
        ser = pd.DataFrame(st.SM)
        mean24 = ser.rolling(24, min_periods=12).mean().to_numpy()      # trailing 24 h (<= t), causal
        sm_ctx = (np.nan_to_num((mean24 - sc.sm_mu) / sc.sm_sd), np.isfinite(mean24).astype(float))
    off = np.arange(-HIST + 1, 1)
    X = np.empty((len(ii), HIST, 0), np.float32)
    parts = [full[ii[:, None] + off[None, :]]]
    if sm_ctx is not None:
        z, m = sm_ctx
        parts.append(np.repeat(np.concatenate([z[ii], m[ii]], 1)[:, None, :], HIST, 1))
    if variant == "V4":
        parts.append(np.concatenate([SM_z, SM_m], 1)[ii[:, None] + off[None, :]])
    X = np.concatenate(parts, 2).astype(np.float32)
    ho = np.arange(1, HORIZON + 1)
    fut = ii[:, None] + ho[None, :]
    T0 = st.ST[ii]                                              # (n,5) issue-time raw T (no fill)
    yT_raw = st.ST[fut]                                         # (n,72,5)
    yT = yT_raw - T0[:, None, :]
    mT = np.isfinite(yT) & np.isfinite(T0)[:, None, :]
    yM = st.SM[fut]; mM = np.isfinite(yM)
    return dict(X=X, yT=np.nan_to_num(yT).astype(np.float32), mT=mT, yM=np.nan_to_num(yM).astype(np.float32), mM=mM,
                T0=np.nan_to_num(T0), T0_ok=np.isfinite(T0), SM0=st.SM[ii], idx=ii)
