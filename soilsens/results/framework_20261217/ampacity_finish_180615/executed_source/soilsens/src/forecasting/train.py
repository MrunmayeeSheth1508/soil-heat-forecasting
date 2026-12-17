"""
forecasting/train.py - dataset assembly, compact GRU training and evaluation for the four input variants.

Splits (chronological, no later-period information in tuning):
  train      issues 2012-2015  (daily 08:00, stride TRAIN_STRIDE)
  val        issues 2016-2017  (early stopping / model selection only)
  eval_all   issues 2018-2021  (daily 08:00, stride EVAL_STRIDE)     -> retrospective evaluation
  eval_spell the heat-spell issues of results/06_forecast_benchmark/issue_inventory.csv with split == 'val'
Scaling statistics come from the train years only. The final model is the early-stopped model fitted on 2012-2015
(it is not refitted on 2016-2017; stated in the report).
Static station-property features are NOT included in this version (documented limitation).

CLI:  python -m soilsens.src.forecasting.train build | gru V1 V2 V3 V4 | report
"""
from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

from ..data.loader import available_stations, load_issue_inventory, DEPTHS_CM
from . import data as D

ROOT = Path(__file__).resolve().parents[2]            # soilsens/
CACHE = ROOT / "models" / "cache"
CACHE_PURGED = ROOT / "models" / "cache_purged"      # strict chronological target-window separation (see scripts/build_purged_cache.py)
MODELS = ROOT / "models"
RES = ROOT / "results" / "forecast"
TRAIN_Y, VAL_Y, EVAL_Y = (2012, 2015), (2016, 2017), (2018, 2021)
TRAIN_STRIDE, EVAL_STRIDE = 4, 3
SEED = 20260001


def _assemble(stations: Dict[str, D.StationArrays], sc: D.Scaler, years, stride, issues=None, end_before=None):
    parts = []
    for name, st in stations.items():
        if issues is not None:
            iss = pd.DatetimeIndex(issues[issues["station"] == name]["issue"])
            ii = D.issue_indices(st, years, issues=iss)
        else:
            ii = D.issue_indices(st, years, stride_days=stride)
        if end_before is not None:            # purged protocol: the whole 72 h target window must end before the next split begins
            ii = ii[(st.index[ii] + pd.Timedelta(hours=D.HORIZON)) < end_before]
        if len(ii) == 0:
            continue
        b = D.build(st, ii, sc, "V4")
        b["station"] = np.array([name] * len(ii)); b["time"] = st.index[ii].to_numpy()
        keep = b["mT"].any((1, 2)) | b["mM"].any((1, 2))
        parts.append({k: v[keep] for k, v in b.items()})
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def build_all(purge=False, cache=None):
    CACHE_ = cache or (CACHE_PURGED if purge else CACHE)
    CACHE_.mkdir(parents=True, exist_ok=True)
    stations = {s: D.load_arrays(s) for s in available_stations()}
    sc = D.Scaler.fit(list(stations.values()), TRAIN_Y, purge_end=pd.Timestamp("2016-01-01") if purge else None)
    inv = load_issue_inventory()
    inv_val = inv[inv["split"] == "val"]
    sets = {"train": _assemble(stations, sc, TRAIN_Y, TRAIN_STRIDE, end_before=pd.Timestamp("2016-01-01") if purge else None),
            "val": _assemble(stations, sc, VAL_Y, TRAIN_STRIDE, end_before=pd.Timestamp("2018-01-01") if purge else None),
            "eval_all": _assemble(stations, sc, EVAL_Y, EVAL_STRIDE),
            "eval_spell": _assemble(stations, sc, EVAL_Y, 1, issues=inv_val)}
    # causal moisture persistence reference (last valid reading within trailing 24 h, no future data)
    for nm, s in sets.items():
        pm = []
        for name, t in zip(s["station"], s["time"]):
            pass
        s["SM0_persist"] = _persist_sm(stations, s)
    pickle.dump(sc, open(CACHE_ / "scaler.pkl", "wb"))
    for nm, s in sets.items():
        np.savez_compressed(CACHE_ / f"{nm}.npz", **s)
        print(nm, {k: v.shape for k, v in s.items() if k in ("X", "yT", "yM")}, flush=True)
    json.dump({"train_years": TRAIN_Y, "val_years": VAL_Y, "eval_years": EVAL_Y, "train_stride": TRAIN_STRIDE,
               "eval_stride": EVAL_STRIDE, "n": {k: int(len(v["idx"])) for k, v in sets.items()},
               "stations": len(stations), "issue_hour_LST": D.ISSUE_HOUR, "hist": D.HIST, "horizon": D.HORIZON},
              open(CACHE_ / "build_info.json", "w"), indent=1)


def _persist_sm(stations, s):
    out = np.full((len(s["idx"]), 5), np.nan, np.float32)
    for name in np.unique(s["station"]):
        st = stations[name]; m = s["station"] == name
        ff = pd.DataFrame(st.SM).ffill(limit=24).to_numpy()
        out[m] = ff[s["idx"][m]]
    return out


def load_sets(cache=None):
    c = cache or CACHE
    return {nm: dict(np.load(c / f"{nm}.npz", allow_pickle=True)) for nm in ("train", "val", "eval_all", "eval_spell")}, \
        pickle.load(open(c / "scaler.pkl", "rb"))


# ------------------------------------------------------------------------------------------------ model
def make_model(n_feat: int, hidden: int = 64, dropout: float = 0.1):
    import torch
    import torch.nn as nn

    class GRUForecaster(nn.Module):
        def __init__(self):
            super().__init__()
            self.gru = nn.GRU(n_feat, hidden, batch_first=True)
            self.drop = nn.Dropout(dropout)
            self.head_T = nn.Linear(hidden, D.HORIZON * 5)
            self.head_M = nn.Linear(hidden, D.HORIZON * 5)

        def forward(self, x):
            _, h = self.gru(x)
            h = self.drop(h[-1])
            return (self.head_T(h).view(-1, D.HORIZON, 5), self.head_M(h).view(-1, D.HORIZON, 5))
    return GRUForecaster()


def _norm_targets(b, sc: D.Scaler):
    yT = b["yT"] / sc.dT_sd[None, None, :]
    yM = (b["yM"] - sc.sm_mu[None, None, :]) / sc.sm_sd[None, None, :]
    return yT.astype(np.float32), yM.astype(np.float32)


def _loss(pT, pM, yT, yM, mT, mM):
    import torch
    lt = (torch.abs(pT - yT) * mT).sum() / mT.sum().clamp(min=1)
    lm = (torch.abs(pM - yM) * mM).sum() / mM.sum().clamp(min=1)
    return lt + lm, lt, lm


def train_gru(variant: str, sets, sc, hidden=64, lr=2e-3, dropout=0.1, epochs=18, patience=4, bs=256, seed=SEED):
    import torch
    torch.manual_seed(seed); np.random.seed(seed)
    nf = len(D.feature_names(variant))
    t = lambda a: torch.from_numpy(np.ascontiguousarray(a))
    def prep(b):
        yT, yM = _norm_targets(b, sc)
        return t(b["X"][:, :, :nf]), t(yT), t(yM), t(b["mT"].astype(np.float32)), t(b["mM"].astype(np.float32))
    tr, va = prep(sets["train"]), prep(sets["val"])
    model = make_model(nf, hidden, dropout)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    best, bad, hist, state = 1e9, 0, [], None
    n = len(tr[0])
    for ep in range(epochs):
        t0 = time.time(); model.train(); perm = torch.randperm(n); tl = 0.0
        for i in range(0, n, bs):
            j = perm[i:i + bs]
            pT, pM = model(tr[0][j])
            loss, _, _ = _loss(pT, pM, tr[1][j], tr[2][j], tr[3][j], tr[4][j])
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
            tl += float(loss) * len(j)
        model.eval()
        with torch.no_grad():
            vl = vt = vm = 0.0
            for i in range(0, len(va[0]), 1024):
                pT, pM = model(va[0][i:i + 1024])
                l, a, b_ = _loss(pT, pM, va[1][i:i + 1024], va[2][i:i + 1024], va[3][i:i + 1024], va[4][i:i + 1024])
                w = len(va[0][i:i + 1024]); vl += float(l) * w; vt += float(a) * w; vm += float(b_) * w
        vl, vt, vm = vl / len(va[0]), vt / len(va[0]), vm / len(va[0])
        hist.append(dict(epoch=ep + 1, train_loss=tl / n, val_loss=vl, val_T=vt, val_M=vm, sec=time.time() - t0))
        print(f"[{variant}] ep{ep+1} train {tl/n:.4f} val {vl:.4f} (T {vt:.4f} M {vm:.4f}) {time.time()-t0:.0f}s", flush=True)
        if vl < best - 1e-4:
            best, bad = vl, 0; state = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                break
    model.load_state_dict(state)
    return model, hist, nf


def predict(model, b, sc, nf):
    import torch
    model.eval(); out_T, out_M = [], []
    with torch.no_grad():
        for i in range(0, len(b["X"]), 1024):
            pT, pM = model(torch.from_numpy(np.ascontiguousarray(b["X"][i:i + 1024, :, :nf])))
            out_T.append(pT.numpy()); out_M.append(pM.numpy())
    pT = np.concatenate(out_T) * sc.dT_sd[None, None, :]                       # temperature change
    pM = np.concatenate(out_M) * sc.sm_sd[None, None, :] + sc.sm_mu[None, None, :]
    return pT.astype(np.float32), pM.astype(np.float32)


def run_variant(variant: str):
    sets, sc = load_sets()
    MODELS.mkdir(exist_ok=True); RES.mkdir(parents=True, exist_ok=True)
    model, hist, nf = train_gru(variant, sets, sc)
    import torch
    torch.save({"state_dict": model.state_dict(), "n_feat": nf, "variant": variant, "hidden": 64,
                "features": D.feature_names(variant), "seed": SEED, "torch": torch.__version__}, MODELS / f"gru_{variant}.pt")
    pd.DataFrame(hist).to_csv(RES / f"learning_curve_gru_{variant}.csv", index=False)
    for nm in ("eval_all", "eval_spell"):
        pT, pM = predict(model, sets[nm], sc, nf)
        np.savez_compressed(RES / f"pred_gru_{variant}_{nm}.npz", dT=pT, M=pM)
    print(f"[{variant}] done", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "build":
        build_all()
    elif cmd == "gru":
        for v in sys.argv[2:]:
            run_variant(v)
