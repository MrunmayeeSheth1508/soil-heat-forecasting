"""
evaluation/forecast_eval.py - MAE / RMSE / bias by depth, variable and lead, cumulative windows, paired differences.
All scoring uses the target validity masks only; missing targets are never imputed. Paired uncertainty is a station-block
bootstrap (resamples whole stations, which respects dependence between overlapping issues at the same station).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..data.loader import DEPTHS_CM

WINDOWS = {"h1_24": (0, 24), "h25_48": (24, 48), "h49_72": (48, 72), "h1_72": (0, 72)}


def errors(pred: np.ndarray, truth: np.ndarray, mask: np.ndarray) -> np.ndarray:
    e = pred - truth
    return np.where(mask, e, np.nan)


def score_table(model: str, split: str, kind: str, e: np.ndarray) -> pd.DataFrame:
    rows = []
    for d, dep in enumerate(DEPTHS_CM):
        for w, (a, b) in WINDOWS.items():
            x = e[:, a:b, d]
            x = x[np.isfinite(x)]
            if len(x) == 0:
                continue
            rows.append(dict(model=model, split=split, variable=kind, depth_cm=dep, window=w, n=len(x),
                             MAE=float(np.abs(x).mean()), RMSE=float(np.sqrt((x ** 2).mean())), bias=float(x.mean())))
    return pd.DataFrame(rows)


def by_lead(model: str, split: str, kind: str, e: np.ndarray) -> pd.DataFrame:
    rows = []
    for d, dep in enumerate(DEPTHS_CM):
        for h in range(e.shape[1]):
            x = e[:, h, d]; x = x[np.isfinite(x)]
            if len(x):
                rows.append(dict(model=model, split=split, variable=kind, depth_cm=dep, lead_h=h + 1, n=len(x),
                                 MAE=float(np.abs(x).mean()), bias=float(x.mean())))
    return pd.DataFrame(rows)


def paired_diff(eA: np.ndarray, eB: np.ndarray, stations: np.ndarray, depth: int, window=(0, 72), nboot=500, seed=0):
    """mean(|eB|) - mean(|eA|) on identical valid cells; positive = A better. Station-block bootstrap 95% CI."""
    a, b = window
    xa = np.abs(eA[:, a:b, depth]); xb = np.abs(eB[:, a:b, depth])
    ok = np.isfinite(xa) & np.isfinite(xb)
    ust = np.unique(stations)
    per = {s: (np.nansum(np.where(ok[stations == s], xb[stations == s] - xa[stations == s], 0)), ok[stations == s].sum())
           for s in ust}
    tot = sum(v[0] for v in per.values()); n = sum(v[1] for v in per.values())
    if n == 0:
        return dict(diff=np.nan, lo=np.nan, hi=np.nan, n=0)
    rng = np.random.default_rng(seed); bs = []
    for _ in range(nboot):
        pick = rng.choice(ust, len(ust))
        s_ = sum(per[p][0] for p in pick); n_ = sum(per[p][1] for p in pick)
        bs.append(s_ / max(n_, 1))
    return dict(diff=tot / n, lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)), n=int(n))
