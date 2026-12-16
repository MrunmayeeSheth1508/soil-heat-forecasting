"""Fit the LightGBM comparator (documented anchor-lead adaptation), SAVE the models and the predictions.

The evaluation script fitted LightGBM but never persisted it, so the comparator could not be used for inference or for the
event-identical and uncertainty analyses. Same settings and seed as evaluate_forecasts.py (so scores reproduce).
Outputs: soilsens/models/lgbm/lgbm_<V>.pkl and soilsens/results/forecast/pred_lgbm_<V>_{val,eval_all,eval_spell}.npz
"""
import pickle
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from soilsens.src.forecasting import baselines as B, data as D, train as T   # noqa: E402

OUT = ROOT / "soilsens" / "models" / "lgbm"; OUT.mkdir(parents=True, exist_ok=True)
RES = ROOT / "soilsens" / "results" / "forecast"
sets, sc = T.load_sets()
for v in (sys.argv[1:] or list(D.VARIANTS)):
    t0 = time.time()
    models, nf = B.fit_lgbm(v, sets, sc)
    pickle.dump(dict(models=models, nf=nf, variant=v, anchors=B.ANCHORS, seed=20260001, n_estimators=400,
                     note="one regressor per (variable, depth, anchor lead); linear interpolation across lead (declared adaptation of the 720-regressor design)"),
                open(OUT / f"lgbm_{v}.pkl", "wb"))
    for nm in ("val", "eval_all", "eval_spell"):
        pT, pM = B.predict_lgbm(models, sets[nm], nf)
        np.savez_compressed(RES / f"pred_lgbm_{v}_{nm}.npz", dT=pT, M=pM)
    print(v, "saved", round((time.time() - t0) / 60, 1), "min", flush=True)
print("LGBM DONE", flush=True)
