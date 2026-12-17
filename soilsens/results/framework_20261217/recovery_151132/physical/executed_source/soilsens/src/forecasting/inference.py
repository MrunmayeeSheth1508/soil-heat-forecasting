"""
forecasting/inference.py - load saved GRU weights and forecast one (station, issue). No training happens here.
Models: 'persistence', 'GRU_V1'..'GRU_V4' (weights in soilsens/models/gru_<variant>.pt, scaler in models/cache/scaler.pkl).
The result always carries the preceding 168 h of observations, the 72 h forecast, and (clearly separate) the recorded
future for retrospective evaluation. The recorded future is never an input.
"""
from __future__ import annotations

import pickle
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

from ..data.loader import DEPTHS_CM
from . import data as D

MODELS = Path(__file__).resolve().parents[2] / "models"
_cache: Dict[str, object] = {}


def _scaler(purged=False) -> D.Scaler:
    key="sc_purged" if purged else "sc"
    if key not in _cache:
        _cache[key] = pickle.load(open(MODELS / ("cache_purged" if purged else "cache") / "scaler.pkl", "rb"))
    return _cache[key]


def _gru(variant: str):
    import torch
    from .train import make_model
    if variant not in _cache:
        ck = torch.load(MODELS / f"gru_{variant}.pt", map_location="cpu", weights_only=False)
        m = make_model(ck["n_feat"], ck["hidden"]); m.load_state_dict(ck["state_dict"]); m.eval()
        _cache[variant] = (m, ck)
    return _cache[variant]


SEEDS = (20260001, 20260002, 20260003)


def _gru_seed(variant: str, seed: int):
    import torch
    from .train import make_model
    key = f"{variant}_s{seed}"
    if key not in _cache:
        ck = torch.load(MODELS / "multiseed" / f"gru_{variant}_s{seed}.pt", map_location="cpu", weights_only=False)
        m = make_model(ck["n_feat"], ck["hidden"]); m.load_state_dict(ck["state_dict"]); m.eval()
        _cache[key] = (m, ck)
    return _cache[key]


def _lgbm(variant: str):
    key = f"lgbm_{variant}"
    if key not in _cache:
        _cache[key] = pickle.load(open(MODELS / "lgbm" / f"lgbm_{variant}.pkl", "rb"))
    return _cache[key]


def available_models():
    """Explicit model identifiers (all are saved checkpoints; nothing is trained here):
    persistence | GRU_V1..V4 (original 18-epoch checkpoints) | GRUs_V<k>_s<seed> (multiseed, <=60 epochs) |
    GRUens_V<k> (mean of the three multiseed GRUs) | LGBM_V<k> (anchor-lead LightGBM)."""
    out = ["persistence"]
    out += [f"GRU_{v}" for v in D.VARIANTS if (MODELS / f"gru_{v}.pt").exists()]
    for v in D.VARIANTS:
        out += [f"GRUs_{v}_s{s}" for s in SEEDS if (MODELS / "multiseed" / f"gru_{v}_s{s}.pt").exists()]
        if all((MODELS / "multiseed" / f"gru_{v}_s{s}.pt").exists() for s in SEEDS):
            out.append(f"GRUens_{v}")
        if (MODELS / "lgbm" / f"lgbm_{v}.pkl").exists():
            out.append(f"LGBM_{v}")
    out += [f"GRUp_{v}" for v in D.VARIANTS if (MODELS/"purged"/f"gru_{v}.pt").exists()]
    out += [f"LGBMp_{v}" for v in D.VARIANTS if (MODELS/"purged"/f"lgbm_{v}.pkl").exists()]
    if (MODELS/"verified/registry.json").exists():out += [f"GRUr_{v}" for v in D.VARIANTS]
    out += ["STAT_DIURNAL","COND_GLOBAL"]
    return out


def _gru_purged(variant: str):
    import torch
    from .train import make_model
    key = f"purged_{variant}"
    if key not in _cache:
        ck = torch.load(MODELS / "purged" / f"gru_{variant}.pt", map_location="cpu", weights_only=False)
        m = make_model(ck["n_feat"], ck["hidden"]); m.load_state_dict(ck["state_dict"]); m.eval()
        _cache[key] = (m, ck)
    return _cache[key]


def checkpoint_family(model: str) -> str:
    """Label used in every result table: 'purged_corrected' (strict chronological target windows) or 'unpurged_historical'."""
    base = model.split("+")[0]
    if base.startswith("GRUr_"):return "purged_replicated_v2"
    if base in ("STAT_DIURNAL","COND_GLOBAL"):return "development_only_operational_baseline"
    if base.startswith("GRUp_") or base.startswith("LGBMp_"):
        return "purged_corrected"
    if base == "persistence":
        return "none"
    return "unpurged_historical"


def forecast_issue(station: str, issue, model: str = "GRU_V3") -> dict:
    """model ids: persistence | GRU_V<k> | GRUs_V<k>_s<seed> | GRUens_V<k> | LGBM_V<k> (historical, unpurged) | GRUp_V<k> | LGBMp_V<k> (purged,
    corrected) | any of the learned ids + '+PM' = learned TEMPERATURE forecast with PERSISTENCE moisture (controlled comparison)."""
    if model.endswith("+VM"):
        from .registered_models import moisture_blend,manifest
        f=forecast_issue(station,issue,model[:-3]);p=forecast_issue(station,issue,"persistence")
        f["fc_M"]=moisture_blend(model[:-3],f["fc_M"],p["fc_M"]);f["model"]=model
        f["model_provenance"]=manifest(model)
        return f
    if model.endswith("+PM"):
        f = forecast_issue(station, issue, model[:-3]); g = forecast_issue(station, issue, "persistence")
        f["fc_M"] = g["fc_M"]; f["model"] = model
        return f
    issue = pd.Timestamp(issue)
    st = D.load_arrays(station)
    ii = D.issue_indices(st, (2012, 2021), issues=pd.DatetimeIndex([issue]))
    if len(ii) != 1:
        raise ValueError(f"{station} {issue}: no complete 168 h history + 72 h horizon in the archive")
    i = int(ii[0])
    sc = _scaler(purged=checkpoint_family(model) in ("purged_corrected","purged_replicated_v2"))
    b = D.build(st, ii, sc, "V4")
    T0 = st.ST[i]
    if model == "persistence":
        dT = np.zeros((D.HORIZON, 5), np.float32)
        last_sm = pd.DataFrame(st.SM).ffill(limit=24).to_numpy()[i]
        M = np.repeat(last_sm[None, :], D.HORIZON, 0)
    elif model in ("STAT_DIURNAL","COND_GLOBAL"):
        from .operational_baselines import harmonic,conduction
        if model=="STAT_DIURNAL":predicted=harmonic(st.ST[max(0,i-167):i+1])
        else:predicted,baseline_metadata=conduction(st.ST[max(0,i-167):i+1])
        dT=predicted-T0[None,:]
        last_sm=pd.DataFrame(st.SM).ffill(limit=24).to_numpy()[i]
        M=np.repeat(last_sm[None,:],D.HORIZON,0)
    elif model.startswith("GRUr_"):
        from .registered_models import replicated_forecast
        dT,M=replicated_forecast(model,b,sc)
    elif model.startswith("GRU_"):
        import torch
        v = model.split("_")[1]
        net, ck = _gru(v)
        nf = ck["n_feat"]
        with torch.no_grad():
            pT, pM = net(torch.from_numpy(np.ascontiguousarray(b["X"][:, :, :nf])))
        dT = pT.numpy()[0] * sc.dT_sd[None, :]
        M = pM.numpy()[0] * sc.sm_sd[None, :] + sc.sm_mu[None, :]
    elif model.startswith("GRUs_") or model.startswith("GRUens_"):
        import torch
        parts = model.split("_")
        v = parts[1]
        seeds = (int(parts[2][1:]),) if model.startswith("GRUs_") else SEEDS
        dTs, Ms = [], []
        for sd in seeds:
            net, ck = _gru_seed(v, sd)
            with torch.no_grad():
                pT, pM = net(torch.from_numpy(np.ascontiguousarray(b["X"][:, :, :ck["n_feat"]])))
            dTs.append(pT.numpy()[0] * sc.dT_sd[None, :]); Ms.append(pM.numpy()[0] * sc.sm_sd[None, :] + sc.sm_mu[None, :])
        dT, M = np.mean(dTs, 0), np.mean(Ms, 0)
    elif model.startswith("GRUp_"):
        import torch
        net, ck = _gru_purged(model.split("_")[1])
        with torch.no_grad():
            pT, pM = net(torch.from_numpy(np.ascontiguousarray(b["X"][:, :, :ck["n_feat"]])))
        dT = pT.numpy()[0] * sc.dT_sd[None, :]
        M = pM.numpy()[0] * sc.sm_sd[None, :] + sc.sm_mu[None, :]
    elif model.startswith("LGBMp_"):
        from . import baselines as BL
        pk = pickle.load(open(MODELS / "purged" / f"lgbm_{model.split('_')[1]}.pkl", "rb"))
        pT, pM = BL.predict_lgbm(pk["models"], b, pk["nf"])
        dT = pT[0]; M = pM[0]
    elif model.startswith("LGBM_"):
        from . import baselines as BL
        v = model.split("_")[1]
        pk = _lgbm(v)
        pT, pM = BL.predict_lgbm(pk["models"], b, pk["nf"])
        dT = pT[0]; M = pM[0]            # LightGBM was fitted on PHYSICAL targets (deg C change, m3/m3): no rescaling (a double rescale was a bug fixed 2026-12-17)
    else:
        raise ValueError(f"unknown model {model}; available: {available_models()}")
    T = T0[None, :] + dT                              # NaN where no valid issue-time temperature
    hist_idx = np.arange(i - D.HIST + 1, i + 1); fut_idx = np.arange(i + 1, i + D.HORIZON + 1)
    return dict(station=station, issue=issue, model=model, depths_cm=DEPTHS_CM,
                hist_time=st.index[hist_idx], hist_T=st.ST[hist_idx], hist_M=st.SM[hist_idx], hist_P=st.P[hist_idx],
                fut_time=st.index[fut_idx], fc_T=T.astype(float), fc_M=M.astype(float),
                recorded_T=st.ST[fut_idx], recorded_M=st.SM[fut_idx], recorded_P=st.P[fut_idx], baseline_metadata=locals().get("baseline_metadata"))
