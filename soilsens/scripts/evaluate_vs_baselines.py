"""Event-identical comparison of the learned forecasters against the ORIGINAL physical/statistical baselines.

Population: the original relative-heat-spell issues (inventory split 'val', flags init_ok & past_ok & out20_ok & out50_ok) that are also
present in eval_spell. Baseline per-event MAEs (B1 persistence, B2 seasonal, C1-C3 conduction, RECON oracle) come from the ORIGINAL
results/06_forecast_benchmark/forecast_scores.csv and are not recomputed. Learned-model per-event MAEs are recomputed from saved
predictions on the same events, hours 1-72, masked exactly like the baselines' coverage rule (valid targets only).

Paired difference = baseline MAE - model MAE (positive = the model is better). Interval: 2000 date-cluster bootstrap resamples, seed 42
(the original protocol). Seed variability is reported separately: for the multi-seed GRU runs the per-event MAE is averaged over seeds for
the population statistic and the spread of the population mean across seeds is reported.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from soilsens.src.data import loader as L                      # noqa: E402
from soilsens.src.forecasting import train as TR               # noqa: E402

RES = ROOT / "soilsens" / "results" / "forecast"
sets, sc = TR.load_sets()
es = sets["eval_spell"]
key = pd.DataFrame({"station": es["station"], "issue": pd.to_datetime(es["time"])})
base = pd.read_csv(ROOT / "results" / "06_forecast_benchmark" / "forecast_scores.csv"); base["issue"] = pd.to_datetime(base["issue"])
inv = L.load_issue_inventory(); inv["issue"] = pd.to_datetime(inv["issue"])
pop = inv[(inv.split == "val") & inv.init_ok & inv.past_ok & inv.out20_ok & inv.out50_ok][["station", "issue"]]
base = base.merge(pop, on=["station", "issue"])
key["row"] = np.arange(len(key))
ev = key.merge(base[["station", "issue", "cluster"] + [c for c in base.columns if c.endswith("_h1_72_mae")]], on=["station", "issue"])
print("original-population issues:", len(pop), "| with a learned-model prediction and baseline scores:", len(ev))


def per_event_mae(dT, depth_idx):
    yT, mT = es["yT"][ev.row.values][:, :, depth_idx], es["mT"][ev.row.values][:, :, depth_idx]
    e = np.abs(dT[ev.row.values][:, :, depth_idx] - yT) * mT
    return e.sum(1) / np.maximum(mT.sum(1), 1)


def boot(diff, clusters, n=2000, seed=42):
    rng = np.random.RandomState(seed)
    cl = np.unique(clusters); idx = {c: np.where(clusters == c)[0] for c in cl}
    m = np.array([diff[np.concatenate([idx[c] for c in rng.choice(cl, len(cl))])].mean() for _ in range(n)])
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


models = {}
for v in ("V1", "V2", "V3", "V4"):
    models[f"GRU_{v} (original, 18-epoch cap, 1 seed)"] = [np.load(RES / f"pred_gru_{v}_eval_spell.npz")["dT"]]
    ms = sorted((RES / "multiseed").glob(f"pred_gru_{v}_s*_eval_spell.npz"))
    if ms:
        models[f"GRU_{v} (multi-seed, <=60 epochs)"] = [np.load(f)["dT"] for f in ms]
    lg = RES / f"pred_lgbm_{v}_eval_spell.npz"
    if lg.exists():
        models[f"LGBM_{v}"] = [np.load(lg)["dT"]]
rows = []
for dname, di, bcols in (("20 cm", 2, ["B1_T20", "B2_T20", "C1_T20", "C2_T20", "C3_T20", "RECON_T20"]), ("50 cm", 3, ["B1_T50", "B2_T50", "C1_T50", "C2_T50", "C3_T50", "RECON_T50"])):
    for mname, preds in models.items():
        seed_pop_means = [per_event_mae(p, di).mean() for p in preds]
        mae = np.mean([per_event_mae(p, di) for p in preds], axis=0)             # seed-averaged per-event MAE
        for bc in bcols:
            bmae = ev[f"{bc}_h1_72_mae"].values
            diff = bmae - mae
            lo, hi = boot(diff, ev.cluster.values)
            rows.append(dict(depth=dname, model=mname, baseline=bc.split("_")[0], n_events=len(ev), n_clusters=int(ev.cluster.nunique()),
                             model_mean_MAE=float(mae.mean()), baseline_mean_MAE=float(bmae.mean()), model_median_MAE=float(np.median(mae)),
                             baseline_median_MAE=float(np.median(bmae)), mean_diff_baseline_minus_model=float(diff.mean()), ci95_low=lo, ci95_high=hi,
                             share_events_model_better=float((diff > 0).mean()), n_seeds=len(preds),
                             seed_sd_of_population_mean=float(np.std(seed_pop_means)) if len(preds) > 1 else np.nan,
                             note="RECON uses observed FUTURE boundaries (diagnostic oracle, not a competitor)" if bc.startswith("RECON") else ""))
out = pd.DataFrame(rows)
out.to_csv(RES / "identical_event_vs_baselines.csv", index=False)
show = out[out.baseline.isin(["B1", "C2"])][["depth", "model", "baseline", "n_events", "model_mean_MAE", "baseline_mean_MAE", "mean_diff_baseline_minus_model", "ci95_low", "ci95_high"]]
print(show.round(3).to_string(index=False))
