"""Empirical forecast prediction-interval calibration and out-of-sample coverage evaluation (V4 Section 15.7 & Priority 5).

Method:
  - Calibrate signed residual quantiles q_{alpha/2}, q_{1-alpha/2} of r = y - y_hat on the STRICTLY PURGED 2017 validation split
    (`cache_purged/val.npz` + `results/forecast/purged/pred_*_val.npz`), separately for each (model, variable, depth, lead hour 1..72).
  - Evaluate out-of-sample empirical coverage and mean interval width on:
      (a) `eval_all` (2018-2021 daily 08:00 issues, n=17,999), and
      (b) `eval_spell` (2018-2021 heat-spell issues, n=727 / 716 common),
    using the exact common valid-target masks (never scoring missing targets).
  - Nominal levels evaluated: 50%, 80%, 90%.
  - Models evaluated: GRUp_V1..V4, LGBMp_V1..V4, GRUp_V3+PM (GRU V3 temperature + persistence moisture), and persistence.

Outputs:
  - soilsens/results/forecast/uncertainty/interval_coverage_by_depth.csv
  - soilsens/results/forecast/uncertainty/interval_coverage_by_lead_window.csv
  - soilsens/results/forecast/uncertainty/interval_coverage_overall.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PCACHE = ROOT / "soilsens" / "models" / "cache_purged"
PRES = ROOT / "soilsens" / "results" / "forecast" / "purged"
OUT = ROOT / "soilsens" / "results" / "forecast" / "uncertainty"
OUT.mkdir(parents=True, exist_ok=True)

DEPTHS = [5, 10, 20, 50, 100]
LEVELS = [0.50, 0.80, 0.90]
WINDOWS = {"1-24": (0, 24), "25-48": (24, 48), "49-72": (48, 72), "1-72": (0, 72)}


def load_split(name):
    d = dict(np.load(PCACHE / f"{name}.npz", allow_pickle=True))
    sm0 = d["SM0_persist"]
    mT = d["mT"].astype(bool)
    mM = (d["mM"] & np.isfinite(sm0)[:, None, :]).astype(bool)
    return d["yT"], d["yM"], mT, mM, sm0


yT_va, yM_va, mT_va, mM_va, sm0_va = load_split("val")
pers_T_va = np.zeros_like(yT_va)
pers_M_va = np.repeat(np.nan_to_num(sm0_va)[:, None, :], 72, 1)

MODELS = {"persistence": lambda split, sm0: (np.zeros((len(sm0), 72, 5), np.float32), np.repeat(np.nan_to_num(sm0)[:, None, :], 72, 1))}
for v in ("V1", "V2", "V3", "V4"):
    MODELS[f"GRU_{v}[purged]"] = (lambda v_=v: lambda split, sm0: (np.load(PRES / f"pred_gru_{v_}_{split}.npz")["dT"],
                                                                   np.load(PRES / f"pred_gru_{v_}_{split}.npz")["M"]))()
    MODELS[f"LGBM_{v}[purged]"] = (lambda v_=v: lambda split, sm0: (np.load(PRES / f"pred_lgbm_{v_}_{split}.npz")["dT"],
                                                                    np.load(PRES / f"pred_lgbm_{v_}_{split}.npz")["M"]))()
MODELS["GRU_V3+PM[purged]"] = lambda split, sm0: (np.load(PRES / f"pred_gru_V3_{split}.npz")["dT"],
                                                  np.repeat(np.nan_to_num(sm0)[:, None, :], 72, 1))

# Fit empirical residual quantiles on purged val (2017): shape (2, 72, 5) per (model, var, level)
quantiles = {}
for mname, loader_fn in MODELS.items():
    pT_va, pM_va = loader_fn("val", sm0_va)
    for var, y_va, m_va, p_va in (("temperature", yT_va, mT_va, pT_va), ("moisture", yM_va, mM_va, pM_va)):
        res = np.where(m_va, y_va - p_va, np.nan)   # (n_val, 72, 5)
        for lv in LEVELS:
            alpha = 1.0 - lv
            q_lo = np.nanquantile(res, alpha / 2.0, axis=0)      # (72, 5)
            q_hi = np.nanquantile(res, 1.0 - alpha / 2.0, axis=0)
            quantiles[(mname, var, lv)] = (q_lo, q_hi)

rows_depth = []
rows_win = []
rows_ov = []

for split in ("eval_all", "eval_spell"):
    yT, yM, mT, mM, sm0 = load_split(split)
    for mname, loader_fn in MODELS.items():
        pT, pM = loader_fn(split, sm0)
        for var, y, m, p in (("temperature", yT, mT, pT), ("moisture", yM, mM, pM)):
            res = y - p
            for lv in LEVELS:
                q_lo, q_hi = quantiles[(mname, var, lv)]
                inside = (res >= q_lo[None, :, :]) & (res <= q_hi[None, :, :])
                width = (q_hi - q_lo)                                # (72, 5)
                # overall across all depths & leads
                n_all = int(m.sum())
                cov_all = float(inside[m].mean())
                w_all = float(np.broadcast_to(width[None, :, :], m.shape)[m].mean())
                rows_ov.append(dict(eval_set=split, model=mname, variable=var, nominal_coverage=lv,
                                    empirical_coverage=cov_all, coverage_error=cov_all - lv,
                                    mean_interval_width=w_all, n_valid_cells=n_all))
                for di, dep in enumerate(DEPTHS):
                    md = m[:, :, di]
                    nd = int(md.sum())
                    if nd:
                        cov_d = float(inside[:, :, di][md].mean())
                        wd = float(np.broadcast_to(width[:, di][None, :], md.shape)[md].mean())
                        rows_depth.append(dict(eval_set=split, model=mname, variable=var, depth_cm=dep,
                                               nominal_coverage=lv, empirical_coverage=cov_d,
                                               coverage_error=cov_d - lv, mean_interval_width=wd, n_valid_cells=nd))
                    for wn, (a, b) in WINDOWS.items():
                        mw = m[:, a:b, di]
                        nw = int(mw.sum())
                        if nw:
                            cov_w = float(inside[:, a:b, di][mw].mean())
                            ww = float(np.broadcast_to(width[a:b, di][None, :], mw.shape)[mw].mean())
                            rows_win.append(dict(eval_set=split, model=mname, variable=var, depth_cm=dep, lead_window_h=wn,
                                                 nominal_coverage=lv, empirical_coverage=cov_w,
                                                 coverage_error=cov_w - lv, mean_interval_width=ww, n_valid_cells=nw))

df_ov = pd.DataFrame(rows_ov)
df_ov.to_csv(OUT / "interval_coverage_overall.csv", index=False, float_format="%.5f")
pd.DataFrame(rows_depth).to_csv(OUT / "interval_coverage_by_depth.csv", index=False, float_format="%.5f")
pd.DataFrame(rows_win).to_csv(OUT / "interval_coverage_by_lead_window.csv", index=False, float_format="%.5f")
show = df_ov[(df_ov.eval_set == "eval_all") & (df_ov.model.isin(["persistence", "GRU_V3[purged]", "GRU_V4[purged]", "GRU_V3+PM[purged]", "LGBM_V3[purged]", "LGBM_V4[purged]"]))]
print(show.round(4).to_string(index=False))
