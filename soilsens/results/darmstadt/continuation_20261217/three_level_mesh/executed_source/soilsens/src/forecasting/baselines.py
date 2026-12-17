"""
forecasting/baselines.py - persistence references and the LightGBM comparator.

Persistence: temperature change = 0 (hold issue-time T); moisture = last valid reading within the trailing 24 h.
LightGBM computational adaptation (declared): 720 direct models per variant are impractical, so one model is fitted per
(variable, depth) at anchor leads ANCHORS and predictions are linearly interpolated across lead. Inputs are
window summaries (last value, 24 h mean, 168 h mean, 24 h change) of exactly the same channels the GRU variant receives,
cut at the same issue hour. Fitted on the train years only; early stopping uses the validation years only.
"""
from __future__ import annotations

import numpy as np

from . import data as D
from .train import load_sets

ANCHORS = [1, 6, 12, 24, 36, 48, 60, 72]


def summarize(X: np.ndarray) -> np.ndarray:
    last = X[:, -1, :]
    m24 = X[:, -24:, :].mean(1)
    m168 = X.mean(1)
    d24 = X[:, -1, :] - X[:, -25, :]
    return np.concatenate([last, m24, m168, d24], 1)


def persistence(b):
    dT = np.zeros_like(b["yT"])
    M = np.repeat(b["SM0_persist"][:, None, :], D.HORIZON, 1)
    M = np.where(np.isfinite(M), M, np.nanmean(b["SM0_persist"]))   # fallback only affects scoring where no recent reading exists
    return dT, M.astype(np.float32), np.isfinite(b["SM0_persist"])


def fit_lgbm(variant: str, sets, sc, n_estimators=400, seed=20260001):
    import lightgbm as lgb
    nf = len(D.feature_names(variant))
    Xtr = summarize(sets["train"]["X"][:, :, :nf]); Xva = summarize(sets["val"]["X"][:, :, :nf])
    models = {}
    for kind, y, m in (("T", "yT", "mT"), ("M", "yM", "mM")):
        for d in range(5):
            for h in ANCHORS:
                mt = sets["train"][m][:, h - 1, d]; mv = sets["val"][m][:, h - 1, d]
                if mt.sum() < 50:
                    continue
                reg = lgb.LGBMRegressor(n_estimators=n_estimators, learning_rate=0.05, num_leaves=31, subsample=0.8,
                                        subsample_freq=1, colsample_bytree=0.8, min_child_samples=30, random_state=seed,
                                        verbose=-1, n_jobs=4)
                reg.fit(Xtr[mt], sets["train"][y][mt, h - 1, d], eval_set=[(Xva[mv], sets["val"][y][mv, h - 1, d])],
                        callbacks=[lgb.early_stopping(30, verbose=False)])
                models[(kind, d, h)] = reg
    return models, nf


def predict_lgbm(models, b, nf):
    Xs = summarize(b["X"][:, :, :nf]); n = len(Xs)
    out = {"T": np.zeros((n, D.HORIZON, 5), np.float32), "M": np.zeros((n, D.HORIZON, 5), np.float32)}
    for kind in ("T", "M"):
        for d in range(5):
            anc = [h for h in ANCHORS if (kind, d, h) in models]
            P = np.stack([models[(kind, d, h)].predict(Xs) for h in anc], 1)
            for i in range(n):
                out[kind][i, :, d] = np.interp(np.arange(1, D.HORIZON + 1), anc, P[i])
    return out["T"], out["M"]
