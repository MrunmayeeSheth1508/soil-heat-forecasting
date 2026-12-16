"""Event-identical comparison of learned forecasters against the ORIGINAL physical/statistical benchmark hierarchy.

Population: the 716 original relative-heat-spell validation issues (inventory split 'val', flags init_ok & past_ok & out20_ok & out50_ok,
99 date clusters across 38 stations). Baseline per-event MAEs and biases (B1 persistence, B2 seasonal climatology + anomaly,
C1 global-alpha conduction, C2 recent-fit conduction [primary 20 cm comparator], C3 station-alpha conduction, and RECON diagnostic
oracle) come directly from results/06_forecast_benchmark/forecast_scores.csv (produced by scripts/08_forecast_benchmark/56_forecast_scores.py).

B1-C3 have the original T20/T50 target contract and are never represented as 5-depth temperature-and-moisture forecasters.
RECON uses observed FUTURE 5 cm and 100 cm boundary temperatures and is strictly a physics/information diagnostic oracle, never an
operational competitor. Later observed rainfall (rain72_ge10) is used strictly as an evaluation stratum, never as a forecast input.

Paired difference = baseline MAE - model MAE (positive = model is better). Interval: 2000 date-cluster bootstrap resamples, seed 42.
Both historical unpurged and corrected purged checkpoints are evaluated and explicitly labelled via `checkpoint_family`.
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
key = pd.DataFrame({"station": es["station"], "issue": pd.to_datetime(es["time"]), "row": np.arange(len(es["station"]))})
base = pd.read_csv(ROOT / "results" / "06_forecast_benchmark" / "forecast_scores.csv")
base["issue"] = pd.to_datetime(base["issue"])
inv = L.load_issue_inventory(); inv["issue"] = pd.to_datetime(inv["issue"])
pop = inv[(inv.split == "val") & inv.init_ok & inv.past_ok & inv.out20_ok & inv.out50_ok][["station", "issue"]]
base = base.merge(pop, on=["station", "issue"])
meta_cols = ["station", "issue", "cluster", "mayseps", "dry_at_issue", "nonfreezing_past", "rain72_ge10"]
score_cols = [c for c in base.columns if c.endswith("_mae") and "_h1_" in c] + [c for c in base.columns if c.endswith("_bias") and "_h1_" in c]
ev = key.merge(base[meta_cols + score_cols], on=["station", "issue"]).sort_values(["station", "issue"]).reset_index(drop=True)
print(f"original-population issues: {len(pop)} | matched with learned predictions & baseline scores: {len(ev)} | clusters: {ev.cluster.nunique()} | stations: {ev.station.nunique()}")


def per_event_stats(dT, depth_idx, horizon=72):
    yT = es["yT"][ev.row.values][:, :horizon, depth_idx]
    mT = es["mT"][ev.row.values][:, :horizon, depth_idx]
    cnt = mT.sum(1)
    assert (cnt > 0).all(), "empty target event encountered in 716 benchmark population"
    err = (dT[ev.row.values][:, :horizon, depth_idx] - yT) * mT
    mae = np.abs(err).sum(1) / cnt
    rmse = np.sqrt((err ** 2).sum(1) / cnt)
    bias = err.sum(1) / cnt
    return mae, rmse, bias


def boot(diff, clusters, n=2000, seed=42):
    rng = np.random.RandomState(seed)
    cl = np.unique(clusters)
    if len(cl) < 2:
        return np.nan, np.nan
    idx = {c: np.where(clusters == c)[0] for c in cl}
    m = np.array([diff[np.concatenate([idx[c] for c in rng.choice(cl, len(cl))])].mean() for _ in range(n)])
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


models = []  # (name, checkpoint_family, variant, arch, list_of_dT_arrays)
for v in ("V1", "V2", "V3", "V4"):
    fp = RES / "purged" / f"pred_gru_{v}_eval_spell.npz"
    if fp.exists():
        models.append((f"GRU_{v} [purged]", "purged_corrected", v, "GRU", [np.load(fp)["dT"]]))
    lp = RES / "purged" / f"pred_lgbm_{v}_eval_spell.npz"
    if lp.exists():
        models.append((f"LGBM_{v} [purged]", "purged_corrected", v, "LGBM", [np.load(lp)["dT"]]))
    f0 = RES / f"pred_gru_{v}_eval_spell.npz"
    if f0.exists():
        models.append((f"GRU_{v} (original, 18-epoch cap, 1 seed)", "unpurged_historical", v, "GRU_orig18", [np.load(f0)["dT"]]))
    ms = sorted((RES / "multiseed").glob(f"pred_gru_{v}_s*_eval_spell.npz"))
    if ms:
        models.append((f"GRU_{v} (multi-seed, <=60 epochs)", "unpurged_historical", v, "GRU_ens3", [np.load(f)["dT"] for f in ms]))
    lg = RES / f"pred_lgbm_{v}_eval_spell.npz"
    if lg.exists():
        models.append((f"LGBM_{v}", "unpurged_historical", v, "LGBM_unpurged", [np.load(lg)["dT"]]))

DEPTH_SPECS = (
    ("20 cm", 2, ["B1_T20", "B2_T20", "C1_T20", "C2_T20", "C3_T20", "RECON_T20"]),
    ("50 cm", 3, ["B1_T50", "B2_T50", "C1_T50", "C2_T50", "C3_T50", "RECON_T50"]),
)

# 1. Full 72 h comparison & 24/48/72 h cumulative comparison
rows_72 = []
rows_cum = []
for h in (24, 48, 72):
    for dname, di, bcols in DEPTH_SPECS:
        for mname, fam, var, arch, preds in models:
            stats = [per_event_stats(p, di, horizon=h) for p in preds]
            seed_pop_means = [s[0].mean() for s in stats]
            mae = np.mean([s[0] for s in stats], axis=0)
            rmse = np.mean([s[1] for s in stats], axis=0)
            bias = np.mean([s[2] for s in stats], axis=0)
            for bc in bcols:
                bmae = ev[f"{bc}_h1_{h}_mae"].values
                bbias = ev[f"{bc}_h1_{h}_bias"].values
                diff = bmae - mae
                lo, hi = boot(diff, ev.cluster.values)
                rec = dict(
                    depth=dname, horizon_h=h, model=mname, checkpoint_family=fam, variant=var, arch=arch,
                    baseline=bc.split("_")[0],
                    is_diagnostic_oracle=bool(bc.startswith("RECON")),
                    n_events=len(ev), n_clusters=int(ev.cluster.nunique()),
                    model_mean_MAE=float(mae.mean()), baseline_mean_MAE=float(bmae.mean()),
                    model_median_MAE=float(np.median(mae)), baseline_median_MAE=float(np.median(bmae)),
                    model_mean_RMSE=float(rmse.mean()),
                    model_mean_bias=float(bias.mean()), baseline_mean_bias=float(bbias.mean()),
                    mean_diff_baseline_minus_model=float(diff.mean()),
                    median_diff_baseline_minus_model=float(np.median(diff)),
                    ci95_low=lo, ci95_high=hi,
                    share_events_model_better=float((diff > 0).mean()),
                    n_seeds=len(preds),
                    seed_sd_of_population_mean=float(np.std(seed_pop_means, ddof=1)) if len(preds) > 1 else np.nan,
                    note="RECON uses observed FUTURE boundaries (diagnostic oracle, not a competitor)" if bc.startswith("RECON") else "",
                )
                rows_cum.append(rec)
                if h == 72:
                    rows_72.append(rec)

out72 = pd.DataFrame(rows_72)
out72.to_csv(RES / "identical_event_vs_baselines.csv", index=False)
pd.DataFrame(rows_cum).to_csv(RES / "identical_event_cumulative_24_48_72.csv", index=False)

# 2. Stepwise V1->V2->V3->V4 ablations on the 716 events
ab_rows = []
by_arch_var = {(arch, fam, var): (mname, preds) for (mname, fam, var, arch, preds) in models}
for dname, di, _ in DEPTH_SPECS:
    for (arch, fam) in (("GRU", "purged_corrected"), ("LGBM", "purged_corrected"), ("GRU_ens3", "unpurged_historical"), ("LGBM_unpurged", "unpurged_historical")):
        for (vp, vc, label) in (("V1", "V2", "rainfall (V1 minus V2)"), ("V2", "V3", "current moisture (V2 minus V3)"),
                                ("V3", "V4", "moisture history (V3 minus V4)"), ("V1", "V3", "rain+current_SM (V1 minus V3)"),
                                ("V1", "V4", "all_hydro (V1 minus V4)")):
            if (arch, fam, vp) not in by_arch_var or (arch, fam, vc) not in by_arch_var:
                continue
            np_name, p_prev = by_arch_var[(arch, fam, vp)]
            nc_name, p_cur = by_arch_var[(arch, fam, vc)]
            mae_prev = np.mean([per_event_stats(p, di, 72)[0] for p in p_prev], axis=0)
            mae_cur = np.mean([per_event_stats(p, di, 72)[0] for p in p_cur], axis=0)
            diff = mae_prev - mae_cur   # positive = added inputs reduced error
            lo, hi = boot(diff, ev.cluster.values)
            ab_rows.append(dict(
                depth=dname, arch=arch, checkpoint_family=fam, contrast=label,
                model_prev=np_name, model_cur=nc_name, n_events=len(ev), n_clusters=int(ev.cluster.nunique()),
                prev_mean_MAE=float(mae_prev.mean()), cur_mean_MAE=float(mae_cur.mean()),
                prev_median_MAE=float(np.median(mae_prev)), cur_median_MAE=float(np.median(mae_cur)),
                mean_diff_prev_minus_cur=float(diff.mean()), ci95_low=lo, ci95_high=hi,
                share_events_improved=float((diff > 0).mean()),
            ))
pd.DataFrame(ab_rows).to_csv(RES / "identical_event_stepwise_ablations.csv", index=False)

# 3. Stratified performance across V4 evaluation strata (mayseps, dry_at_issue, nonfreezing_past, rain72_ge10)
STRATA = [
    ("all", np.ones(len(ev), dtype=bool), "full 716-event validation benchmark"),
    ("warm_season_may_sep", ev["mayseps"].astype(bool).values, "issue in May-Sep"),
    ("cool_season_oct_apr", ~ev["mayseps"].astype(bool).values, "issue in Oct-Apr"),
    ("dry_at_issue", ev["dry_at_issue"].astype(bool).values, "10 cm moisture at issue below station dev-period 40th percentile"),
    ("non_dry_at_issue", ~ev["dry_at_issue"].astype(bool).values, "10 cm moisture at issue >= dev 40th percentile or unflagged"),
    ("nonfreezing_past", ev["nonfreezing_past"].astype(bool).values, "no sub-zero soil temperature in 168 h past window"),
    ("rain72_ge10_eval_stratum", ev["rain72_ge10"].astype(bool).values, "EVALUATION STRATUM ONLY (never forecast input): >=10 mm observed rain in 1-72 h"),
    ("rain72_lt10_eval_stratum", ~ev["rain72_ge10"].astype(bool).values, "EVALUATION STRATUM ONLY (never forecast input): <10 mm observed rain in 1-72 h"),
]
strata_rows = []
for dname, di, bcols in DEPTH_SPECS:
    # add baselines as direct entries in strata summary
    for bc in bcols:
        bname = bc.split("_")[0]
        bmae = ev[f"{bc}_h1_72_mae"].values
        bbias = ev[f"{bc}_h1_72_bias"].values
        for sname, mask, snote in STRATA:
            if mask.sum() == 0:
                continue
            strata_rows.append(dict(
                stratum=sname, stratum_note=snote, depth=dname, model=bname,
                checkpoint_family="diagnostic_oracle" if bname == "RECON" else "physical_or_statistical_baseline",
                n_events=int(mask.sum()), n_clusters=int(ev.cluster.values[mask].size and pd.Series(ev.cluster.values[mask]).nunique()),
                mean_MAE=float(bmae[mask].mean()), median_MAE=float(np.median(bmae[mask])),
                mean_bias=float(bbias[mask].mean()),
                diff_vs_primary_comparator=np.nan, ci95_low=np.nan, ci95_high=np.nan,
            ))
    prim_col = "C2_T20_h1_72_mae" if di == 2 else "B1_T50_h1_72_mae"
    pmae_all = ev[prim_col].values
    for mname, fam, var, arch, preds in models:
        stats = [per_event_stats(p, di, 72) for p in preds]
        mae = np.mean([s[0] for s in stats], axis=0)
        bias = np.mean([s[2] for s in stats], axis=0)
        for sname, mask, snote in STRATA:
            if mask.sum() == 0:
                continue
            diff = pmae_all[mask] - mae[mask]
            lo, hi = boot(diff, ev.cluster.values[mask])
            strata_rows.append(dict(
                stratum=sname, stratum_note=snote, depth=dname, model=mname,
                checkpoint_family=fam,
                n_events=int(mask.sum()), n_clusters=int(pd.Series(ev.cluster.values[mask]).nunique()),
                mean_MAE=float(mae[mask].mean()), median_MAE=float(np.median(mae[mask])),
                mean_bias=float(bias[mask].mean()),
                diff_vs_primary_comparator=float(diff.mean()), ci95_low=lo, ci95_high=hi,
            ))
pd.DataFrame(strata_rows).to_csv(RES / "identical_event_strata.csv", index=False)

# 4. Station-level table across the 38 validation stations
st_rows = []
for dname, di, bcols in DEPTH_SPECS:
    prim_col = "C2_T20_h1_72_mae" if di == 2 else "B1_T50_h1_72_mae"
    for stn, grp in ev.groupby("station"):
        idx_s = grp.index.values
        for bc in ("B1", "B2", "C2", "RECON"):
            col = f"{bc}_{'T20' if di == 2 else 'T50'}_h1_72_mae"
            st_rows.append(dict(station=stn, depth=dname, model=bc, checkpoint_family="diagnostic_oracle" if bc == "RECON" else "baseline",
                                n_events=len(idx_s), mean_MAE=float(ev.loc[idx_s, col].mean()), median_MAE=float(ev.loc[idx_s, col].median())))
        for mname, fam, var, arch, preds in models:
            if fam != "purged_corrected" and arch != "GRU_ens3":
                continue
            mae = np.mean([per_event_stats(p, di, 72)[0] for p in preds], axis=0)
            st_rows.append(dict(station=stn, depth=dname, model=mname, checkpoint_family=fam,
                                n_events=len(idx_s), mean_MAE=float(mae[idx_s].mean()), median_MAE=float(np.median(mae[idx_s]))))
pd.DataFrame(st_rows).to_csv(RES / "identical_event_by_station.csv", index=False)

show = out72[(out72.checkpoint_family == "purged_corrected") & (out72.baseline.isin(["B1", "B2", "C2", "RECON"]))][
    ["depth", "model", "baseline", "model_mean_MAE", "baseline_mean_MAE", "model_median_MAE", "baseline_median_MAE", "mean_diff_baseline_minus_model", "ci95_low", "ci95_high"]
]
print(show.round(3).to_string(index=False))
