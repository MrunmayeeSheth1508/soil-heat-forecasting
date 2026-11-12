"""scripts: fit LightGBM, score every model on eval_all and eval_spell, write results/forecast tables."""
import sys, time, pickle
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from soilsens.src.forecasting import data as D, train as TR, baselines as B
from soilsens.src.evaluation import forecast_eval as FE

RES = TR.RES
sets, sc = TR.load_sets()
tabs, leads, preds = [], [], {}
for split in ("eval_all", "eval_spell"):
    b = sets[split]
    dT0, M0, ok = B.persistence(b)
    mM0 = b["mM"] & ok[:, None, :]
    preds[(split, "persistence")] = (dT0, M0, b["mT"], mM0)

models_done = {}
for v in D.VARIANTS:
    t0 = time.time()
    gm = RES / f"pred_gru_{v}_eval_all.npz"
    for split in ("eval_all", "eval_spell"):
        z = np.load(RES / f"pred_gru_{v}_{split}.npz")
        preds[(split, f"GRU_{v}")] = (z["dT"], z["M"], sets[split]["mT"], sets[split]["mM"])
    models, nf = B.fit_lgbm(v, sets, sc)
    for split in ("eval_all", "eval_spell"):
        pT, pM = B.predict_lgbm(models, sets[split], nf)
        preds[(split, f"LGBM_{v}")] = (pT, pM, sets[split]["mT"], sets[split]["mM"])
    print(v, "lgbm done", round(time.time() - t0), "s", flush=True)

for (split, name), (pT, pM, mT, mM) in preds.items():
    b = sets[split]
    eT = FE.errors(pT, b["yT"], mT); eM = FE.errors(pM, b["yM"], mM)
    tabs += [FE.score_table(name, split, "temperature", eT), FE.score_table(name, split, "moisture", eM)]
    leads += [FE.by_lead(name, split, "temperature", eT), FE.by_lead(name, split, "moisture", eM)]
pd.concat(tabs).to_csv(RES / "forecast_scores_expanded.csv", index=False)
pd.concat(leads).to_csv(RES / "forecast_scores_by_lead.csv", index=False)

# paired differences vs persistence and between variants (eval_all, h1_72), station-block bootstrap
rows = []
for split in ("eval_all",):
    b = sets[split]; st = b["station"]
    def err(name, kind):
        pT, pM, mT, mM = preds[(split, name)]
        return FE.errors(pT, b["yT"], mT) if kind == "temperature" else FE.errors(pM, b["yM"], mM)
    pairs = [("GRU_V1", "persistence"), ("GRU_V2", "GRU_V1"), ("GRU_V3", "GRU_V2"), ("GRU_V4", "GRU_V3"),
             ("GRU_V1", "LGBM_V1"), ("GRU_V4", "LGBM_V4")]
    for A, Bn in pairs:
        for kind in ("temperature", "moisture"):
            eA, eB = err(A, kind), err(Bn, kind)
            for d, dep in enumerate(D.DEPTHS_CM):
                r = FE.paired_diff(eA, eB, st, d); rows.append(dict(A=A, B=Bn, variable=kind, depth_cm=dep, **r))
pd.DataFrame(rows).to_csv(RES / "forecast_paired_differences.csv", index=False)
print("scores written")
