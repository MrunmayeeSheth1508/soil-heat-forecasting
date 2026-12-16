"""Common-mask forecast evaluation (temperature AND moisture), original and purged protocols.

Common mask (identical for every model, so no model is scored on cells another cannot be scored on):
  temperature : target valid (mT; requires a valid issue-time reading) 
  moisture    : target valid (mM) AND a valid causal persistence reference exists (SM0_persist finite, last reading within 24 h)
Cells outside the mask are EXCLUDED (never scored as zero error); issues with no valid cell for a (variable, depth) contribute nothing.
Metrics: MAE / RMSE / bias by depth, lead window (1-24, 25-48, 49-72), cumulative-to-24/48/72 h, all pooled over valid cells.
Paired differences (model vs persistence, V-variant vs V1) use per-issue mean absolute error and a cluster bootstrap over station-month blocks
(2000 resamples, seed 42) to respect temporal and spatial dependence. Seed variability = SD over the three multiseed GRUs.
The RECON diagnostic uses information a deployed forecast does not have and is NOT a competitor here.
Usage: python evaluate_common_mask.py [eval_all|eval_spell]   -> soilsens/results/forecast/common_mask/<set>_*.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "soilsens" / "results" / "forecast"
CACHE = ROOT / "soilsens" / "models" / "cache"
PCACHE = ROOT / "soilsens" / "models" / "cache_purged"
OUT = RES / "common_mask"; OUT.mkdir(parents=True, exist_ok=True)
SET = sys.argv[1] if len(sys.argv) > 1 else "eval_all"
DEPTHS = [5, 10, 20, 50, 100]
WINDOWS = {"1-24": (0, 24), "25-48": (24, 48), "49-72": (48, 72), "1-72": (0, 72)}
VARIANTS = ["V1", "V2", "V3", "V4"]

e = dict(np.load(CACHE / f"{SET}.npz", allow_pickle=True))
pe = dict(np.load(PCACHE / f"{SET}.npz", allow_pickle=True))
assert (e["station"] == pe["station"]).all() and (e["time"] == pe["time"]).all(), "purged and original evaluation sets differ"
yT, yM = e["yT"], e["yM"]
mT = e["mT"]
sm0 = e["SM0_persist"]
mM = e["mM"] & np.isfinite(sm0)[:, None, :]
print(f"{SET}: {len(yT)} issues | valid temperature cells {mT.mean():.3f} | valid moisture cells (with persistence ref) {mM.mean():.3f}", flush=True)

P = {}
P["persistence"] = (np.zeros_like(yT), np.repeat(np.nan_to_num(sm0)[:, None, :], 72, 1))
for v in VARIANTS:
    f = RES / f"pred_gru_{v}_{SET}.npz"
    if f.exists():
        d = np.load(f); P[f"GRU_{v}[orig-1seed]"] = (d["dT"], d["M"])
    seeds = [np.load(x) for x in sorted((RES / "multiseed").glob(f"pred_gru_{v}_s*_{SET}.npz"))]
    for i, d in enumerate(seeds):
        P[f"GRU_{v}[s{i+1}]"] = (d["dT"], d["M"])
    if seeds:
        P[f"GRU_{v}[3-seed ens]"] = (np.mean([d["dT"] for d in seeds], 0), np.mean([d["M"] for d in seeds], 0))
    f = RES / f"pred_lgbm_{v}_{SET}.npz"
    if f.exists():
        d = np.load(f); P[f"LGBM_{v}"] = (d["dT"], d["M"])
    f = RES / "purged" / f"pred_gru_{v}_{SET}.npz"
    if f.exists():
        d = np.load(f); P[f"GRU_{v}[purged]"] = (d["dT"], d["M"])
    f = RES / "purged" / f"pred_lgbm_{v}_{SET}.npz"
    if f.exists():
        d = np.load(f); P[f"LGBM_{v}[purged]"] = (d["dT"], d["M"])
print(len(P), "models:", list(P), flush=True)

rows = []
cum_rows = []
for name, (pdT, pM) in P.items():
    for var, y, m, pred in (("temperature", yT, mT, pdT), ("moisture", yM, mM, pM)):
        err = np.where(m, pred - y, np.nan)
        for di, d in enumerate(DEPTHS):
            for wn, (a, b) in WINDOWS.items():
                x = err[:, a:b, di]; x = x[np.isfinite(x)]
                if len(x):
                    rows.append(dict(model=name, variable=var, depth_cm=d, lead_h=wn, n_valid=len(x), MAE=np.abs(x).mean(), RMSE=np.sqrt((x ** 2).mean()), bias=x.mean()))
            for h in (24, 48, 72):
                x = err[:, :h, di]; x = x[np.isfinite(x)]
                if len(x):
                    cum_rows.append(dict(model=name, variable=var, depth_cm=d, cumulative_to_h=h, n_valid=len(x), MAE=np.abs(x).mean()))
tab = pd.DataFrame(rows)
tab.to_csv(OUT / f"{SET}_metrics_by_depth_lead.csv", index=False, float_format="%.5f")
pd.DataFrame(cum_rows).to_csv(OUT / f"{SET}_cumulative_mae.csv", index=False, float_format="%.5f")

# overall (all depths, leads 1-72) pooled MAE per model/variable
ov = tab[tab.lead_h == "1-72"].groupby(["model", "variable"]).apply(lambda g: pd.Series(dict(n_valid=g.n_valid.sum(), MAE=(g.MAE * g.n_valid).sum() / g.n_valid.sum(),
                                                                                              RMSE=np.sqrt((g.RMSE ** 2 * g.n_valid).sum() / g.n_valid.sum()))), include_groups=False).reset_index()
ov.to_csv(OUT / f"{SET}_overall.csv", index=False, float_format="%.5f")
piv = ov.pivot(index="model", columns="variable", values="MAE")
print(piv.round(4).to_string())

# seed variability
sv = []
for v in VARIANTS:
    for var in ("temperature", "moisture"):
        x = [ov[(ov.model == f"GRU_{v}[s{i}]") & (ov.variable == var)].MAE.values for i in (1, 2, 3)]
        x = [a[0] for a in x if len(a)]
        if len(x) == 3:
            sv.append(dict(variant=v, variable=var, mean_MAE=np.mean(x), sd_across_seeds=np.std(x, ddof=1), min=min(x), max=max(x)))
pd.DataFrame(sv).to_csv(OUT / f"{SET}_seed_variability.csv", index=False, float_format="%.5f")

# paired comparisons with cluster bootstrap
t = pd.to_datetime(e["time"]); cl = (pd.Series(e["station"]).astype(str) + "_" + t.strftime("%Y-%m")).values
uc, ci = np.unique(cl, return_inverse=True)


def issue_mae(name, var, di):
    pdT, pM = P[name]
    y, m, pred = (yT, mT, pdT) if var == "temperature" else (yM, mM, pM)
    err = np.abs(np.where(m[:, :, di], pred[:, :, di] - y[:, :, di], np.nan))
    cnt = np.isfinite(err).sum(1)
    s = np.nansum(err, 1)
    return s, cnt        # sums and counts per issue (issues with cnt==0 never contribute)


def paired(a, b, var, di, n=2000, seed=42):
    sa, ca = issue_mae(a, var, di); sb, cb = issue_mae(b, var, di)
    ok = (ca > 0) & (cb > 0) & (ca == cb)
    # difference of pooled MAE: (sum_b - sum_a)/count, resampling station-month clusters
    ds = np.where(ok, sb - sa, 0.0); cn = np.where(ok, ca, 0)
    S = np.bincount(ci, ds, minlength=len(uc)); N = np.bincount(ci, cn, minlength=len(uc))
    rng = np.random.default_rng(seed)
    stat = S.sum() / N.sum()
    bs = []
    for _ in range(n):
        k = rng.integers(0, len(uc), len(uc))
        bs.append(S[k].sum() / N[k].sum())
    lo, hi = np.quantile(bs, [0.025, 0.975])
    return stat, lo, hi, int(ok.sum()), int(N.sum())


pairs = []
for var in ("temperature", "moisture"):
    for di, d in enumerate(DEPTHS):
        for v in VARIANTS:
            for a, b, lab in ((f"GRU_{v}[3-seed ens]", "persistence", "persistence minus GRU ens"), (f"LGBM_{v}", "persistence", "persistence minus LGBM"),
                              (f"GRU_{v}[purged]", "persistence", "persistence minus GRU purged"), (f"LGBM_{v}[purged]", "persistence", "persistence minus LGBM purged"),
                              (f"GRU_{v}[purged]", f"GRU_{v}[3-seed ens]", "original ens minus purged"), (f"GRU_{v}[3-seed ens]", f"LGBM_{v}", "LGBM minus GRU ens"),
                              (f"GRU_{v}[purged]", f"LGBM_{v}[purged]", "LGBM purged minus GRU purged")):
                if a in P and b in P:
                    s, lo, hi, ni, nc = paired(a, b, var, di)
                    pairs.append(dict(variable=var, depth_cm=d, variant=v, comparison=lab, model_a=a, model_b=b, mean_diff_b_minus_a=s, ci_low=lo, ci_high=hi, n_issues=ni, n_cells=nc))
        for v in VARIANTS[1:]:
            for fam, tag in (("3-seed ens", "ens"), ("purged", "purged")):
                a, b = f"GRU_{v}[{fam}]", f"GRU_V1[{fam}]"
                if a in P and b in P:
                    s, lo, hi, ni, nc = paired(a, b, var, di)
                    pairs.append(dict(variable=var, depth_cm=d, variant=v, comparison=f"V1 minus Vk (ablation, GRU {tag})", model_a=a, model_b=b, mean_diff_b_minus_a=s, ci_low=lo, ci_high=hi, n_issues=ni, n_cells=nc))
        for (v_prev, v_cur, step_name) in (("V1", "V2", "rainfall (V1 minus V2)"), ("V2", "V3", "current moisture (V2 minus V3)"), ("V3", "V4", "moisture history (V3 minus V4)")):
            for prefix, suffix, tag in (("GRU", "[purged]", "GRU purged"), ("LGBM", "[purged]", "LGBM purged"), ("GRU", "[3-seed ens]", "GRU ens"), ("LGBM", "", "LGBM orig")):
                a, b = f"{prefix}_{v_cur}{suffix}", f"{prefix}_{v_prev}{suffix}"
                if a in P and b in P:
                    s, lo, hi, ni, nc = paired(a, b, var, di)
                    pairs.append(dict(variable=var, depth_cm=d, variant=f"{v_cur}_vs_{v_prev}", comparison=f"stepwise {step_name} [{tag}]", model_a=a, model_b=b, mean_diff_b_minus_a=s, ci_low=lo, ci_high=hi, n_issues=ni, n_cells=nc))
pd.DataFrame(pairs).to_csv(OUT / f"{SET}_paired_differences.csv", index=False, float_format="%.5f")

# station-level performance (Priority 1.4) for primary models
st_arr = pd.Series(e["station"]).astype(str).values
uniq_st = np.unique(st_arr)
st_rows = []
KEY_MODELS = [k for k in ("persistence", "GRU_V1[purged]", "GRU_V2[purged]", "GRU_V3[purged]", "GRU_V4[purged]",
                          "LGBM_V1[purged]", "LGBM_V2[purged]", "LGBM_V3[purged]", "LGBM_V4[purged]",
                          "GRU_V3[3-seed ens]", "GRU_V4[3-seed ens]") if k in P]
for name in KEY_MODELS:
    pdT, pM = P[name]
    for var, y, m, pred in (("temperature", yT, mT, pdT), ("moisture", yM, mM, pM)):
        err = np.where(m, pred - y, np.nan)
        for stn in uniq_st:
            sel = st_arr == stn
            for di, d in enumerate(DEPTHS):
                x = err[sel, :, di]; x = x[np.isfinite(x)]
                if len(x):
                    st_rows.append(dict(station=stn, model=name, variable=var, depth_cm=d, n_valid=len(x),
                                        MAE=float(np.abs(x).mean()), RMSE=float(np.sqrt((x ** 2).mean())), bias=float(x.mean())))
pd.DataFrame(st_rows).to_csv(OUT / f"{SET}_by_station.csv", index=False, float_format="%.5f")
print("written", OUT)
