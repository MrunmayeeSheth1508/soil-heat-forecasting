"""Multi-seed, longer-budget GRU training (does NOT overwrite the original weights).

Purpose (V4 15.6 'report seed variability separately'; the original V2-V4 runs hit the 18-epoch cap):
  * three seeds per variant, epochs up to 60, patience 8, early stopping on the 2016-2017 validation split only;
  * each run records whether it stopped early (converged by the stated rule) or hit the epoch cap;
  * predictions on eval_all / eval_spell are saved for the paired, seed-aware evaluation.
Outputs: soilsens/models/multiseed/gru_<V>_s<seed>.pt, soilsens/results/forecast/multiseed/*.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import torch                                          # noqa: E402
from soilsens.src.forecasting import train as T       # noqa: E402
from soilsens.src.forecasting import data as D        # noqa: E402

SEEDS = [20260001, 20260002, 20260003]
EPOCHS, PATIENCE = 60, 8
OUT_M = ROOT / "soilsens" / "models" / "multiseed"
OUT_R = ROOT / "soilsens" / "results" / "forecast" / "multiseed"
OUT_M.mkdir(parents=True, exist_ok=True); OUT_R.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(8)

variants = sys.argv[1:] or ["V1", "V2", "V3", "V4"]
sets, sc = T.load_sets()
summary_path = OUT_R / "multiseed_summary.csv"
rows = pd.read_csv(summary_path).to_dict("records") if summary_path.exists() else []
done = {(r["variant"], r["seed"]) for r in rows}
for seed in SEEDS:
    for v in variants:
        if (v, seed) in done:
            continue
        t0 = time.time()
        model, hist, nf = T.train_gru(v, sets, sc, epochs=EPOCHS, patience=PATIENCE, seed=seed)
        n_ep = len(hist)
        best_ep = int(np.argmin([h["val_loss"] for h in hist])) + 1
        hit_cap = n_ep >= EPOCHS
        torch.save({"state_dict": model.state_dict(), "n_feat": nf, "variant": v, "hidden": 64, "features": D.feature_names(v),
                    "seed": seed, "torch": torch.__version__, "epochs_cap": EPOCHS, "patience": PATIENCE}, OUT_M / f"gru_{v}_s{seed}.pt")
        pd.DataFrame(hist).to_csv(OUT_R / f"learning_curve_gru_{v}_s{seed}.csv", index=False)
        for nm in ("eval_all", "eval_spell"):
            pT, pM = T.predict(model, sets[nm], sc, nf)
            np.savez_compressed(OUT_R / f"pred_gru_{v}_s{seed}_{nm}.npz", dT=pT, M=pM)
        # validation prediction too (development residual trajectories for the uncertainty analysis)
        pT, pM = T.predict(model, sets["val"], sc, nf)
        np.savez_compressed(OUT_R / f"pred_gru_{v}_s{seed}_val.npz", dT=pT, M=pM)
        rows.append(dict(variant=v, seed=seed, epochs_run=n_ep, best_epoch=best_ep, hit_epoch_cap=hit_cap,
                         best_val_loss=min(h["val_loss"] for h in hist), final_val_T=hist[best_ep - 1]["val_T"],
                         final_val_M=hist[best_ep - 1]["val_M"], minutes=round((time.time() - t0) / 60, 1)))
        pd.DataFrame(rows).to_csv(summary_path, index=False)
        print(f"[{v} s{seed}] epochs {n_ep} best {best_ep} cap={hit_cap} {rows[-1]['minutes']} min", flush=True)
print("ALL DONE", flush=True)
