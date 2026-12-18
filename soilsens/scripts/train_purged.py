"""Strict-chronology (purged) protocol: rebuild the datasets so that NO training target window reaches into the validation years and NO
validation target window reaches into the retrospective-evaluation period (scaler statistics included), re-fit the GRUs and LightGBM,
and save everything under purged paths.  The original checkpoints/results are untouched (historical versions).
Usage: python train_purged.py build | audit | gru [V1 V2 ...] | lgbm [V1 ...]      (gru/lgbm resumable)
Outputs: soilsens/models/cache_purged/, soilsens/models/purged/, soilsens/results/forecast/purged/"""
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from soilsens.src.forecasting import train as T, data as D, baselines as B   # noqa: E402

OUT_M = ROOT / "soilsens" / "models" / "purged"; OUT_R = ROOT / "soilsens" / "results" / "forecast" / "purged"
OUT_M.mkdir(parents=True, exist_ok=True); OUT_R.mkdir(parents=True, exist_ok=True)
SEED, EPOCHS, PATIENCE = 20260001, 60, 8
cmd = sys.argv[1]

if cmd == "build":
    T.build_all(purge=True)
elif cmd == "audit":
    sets, sc = T.load_sets(T.CACHE_PURGED)
    out = {}
    for nm, nxt in (("train", "2016-01-01"), ("val", "2018-01-01")):
        t = pd.to_datetime(sets[nm]["time"]); end = t + pd.Timedelta(hours=D.HORIZON)
        out[nm] = dict(n=int(len(t)), last_issue=str(t.max()), targets_crossing_into_next_split=int((end >= pd.Timestamp(nxt)).sum()))
    old, _ = T.load_sets()
    for nm in ("train", "val", "eval_all", "eval_spell"):
        out.setdefault(nm, {})["n_original"] = int(len(old[nm]["idx"])); out[nm]["n_purged"] = int(len(sets[nm]["idx"]))
        out[nm]["removed"] = out[nm]["n_original"] - out[nm]["n_purged"]
    out["scaler_changed"] = {k: float(np.max(np.abs(np.asarray(getattr(sc, k)) - np.asarray(getattr(pickle.load(open(T.CACHE / 'scaler.pkl', 'rb')), k))))) for k in ("st_mu", "sm_mu", "dT_sd", "sm_sd")}
    json.dump(out, open(OUT_R / "purged_audit.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
elif cmd == "gru":
    import torch
    torch.set_num_threads(6)
    sets, sc = T.load_sets(T.CACHE_PURGED)
    sp = OUT_R / "purged_gru_summary.csv"
    rows = pd.read_csv(sp).to_dict("records") if sp.exists() else []
    done = {r["variant"] for r in rows}
    for v in (sys.argv[2:] or ["V1", "V2", "V3", "V4"]):
        if v in done:
            continue
        t0 = time.time()
        model, hist, nf = T.train_gru(v, sets, sc, epochs=EPOCHS, patience=PATIENCE, seed=SEED)
        best = int(np.argmin([h["val_loss"] for h in hist])) + 1
        torch.save({"state_dict": model.state_dict(), "n_feat": nf, "variant": v, "hidden": 64, "features": D.feature_names(v), "seed": SEED,
                    "protocol": "purged", "epochs_cap": EPOCHS, "patience": PATIENCE}, OUT_M / f"gru_{v}.pt")
        pd.DataFrame(hist).to_csv(OUT_R / f"learning_curve_gru_{v}.csv", index=False)
        for nm in ("val", "eval_all", "eval_spell"):
            pT, pM = T.predict(model, sets[nm], sc, nf)
            np.savez_compressed(OUT_R / f"pred_gru_{v}_{nm}.npz", dT=pT, M=pM)
        rows.append(dict(variant=v, epochs_run=len(hist), best_epoch=best, hit_epoch_cap=len(hist) >= EPOCHS, best_val_loss=min(h["val_loss"] for h in hist),
                         minutes=round((time.time() - t0) / 60, 1)))
        pd.DataFrame(rows).to_csv(sp, index=False)
        print(rows[-1], flush=True)
elif cmd == "lgbm":
    sets, sc = T.load_sets(T.CACHE_PURGED)
    for v in (sys.argv[2:] or ["V1", "V2", "V3", "V4"]):
        if (OUT_M / f"lgbm_{v}.pkl").exists():
            continue
        t0 = time.time()
        models, nf = B.fit_lgbm(v, sets, sc)
        pickle.dump(dict(models=models, nf=nf, variant=v, anchors=B.ANCHORS, protocol="purged"), open(OUT_M / f"lgbm_{v}.pkl", "wb"))
        for nm in ("val", "eval_all", "eval_spell"):
            pT, pM = B.predict_lgbm(models, sets[nm], nf)
            np.savez_compressed(OUT_R / f"pred_lgbm_{v}_{nm}.npz", dT=pT, M=pM)
        print(v, "lgbm saved", round((time.time() - t0) / 60, 1), "min", flush=True)
    print("LGBM DONE")
