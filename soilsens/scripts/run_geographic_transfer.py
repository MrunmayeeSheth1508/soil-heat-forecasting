"""Geographic transfer evaluation using genuinely excluded USCRN stations (V4 Section 15.6 / Priority 1.4).

Protocol:
  - Hold out 6 geographically and climatically diverse USCRN stations completely from Scaler fitting, training (2012-2016),
    and validation/early-stopping (2017), under the strictly chronological PURGED split rules:
      1. AL_Fairhope_3_NE   (Gulf Coast humid subtropical)
      2. AZ_Elgin_5_S       (Semiarid Southwest grassland)
      3. CA_Merced_23_WSW   (Mediterranean Central Valley)
      4. NE_Lincoln_8_ENE   (Midwest continental)
      5. RI_Kingston_1_W    (Northeast coastal temperate)
      6. TX_Muleshoe_19_S   (Southern High Plains semiarid)
  - Fit Scaler, purged GRU_V3 (hidden=64, <=45 epochs, patience=7, seed=20260001), and purged LGBM_V3 on the remaining 33 stations ONLY.
  - Evaluate out-of-sample on the 6 excluded stations over 2018-2021 (`eval_all` daily 08:00 issues and `eval_spell` heat-spell issues)
    on the identical common mask against:
      * persistence (station-local causal persistence)
      * in-sample-station purged models (`GRU_V3[purged, 39-station]`, `LGBM_V3[purged, 39-station]`) to quantify the exact
        geographic transfer penalty (held-out MAE minus 39-station MAE).

Outputs:
  - soilsens/results/forecast/geographic_transfer/geo_transfer_by_station_depth.csv
  - soilsens/results/forecast/geographic_transfer/geo_transfer_summary.csv
  - soilsens/models/purged/gru_V3_geoholdout33.pt
  - soilsens/models/purged/lgbm_V3_geoholdout33.pkl
"""
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from soilsens.src.data.loader import DEPTHS_CM, available_stations      # noqa: E402
from soilsens.src.forecasting import baselines as B, data as D, train as TR   # noqa: E402

HELDOUT = [
    "AL_Fairhope_3_NE",
    "AZ_Elgin_5_S",
    "CA_Merced_23_WSW",
    "NE_Lincoln_8_ENE",
    "RI_Kingston_1_W",
    "TX_Muleshoe_19_S",
]
OUT = ROOT / "soilsens" / "results" / "forecast" / "geographic_transfer"
MDIR = ROOT / "soilsens" / "models" / "purged"
PRES = ROOT / "soilsens" / "results" / "forecast" / "purged"
PCACHE = ROOT / "soilsens" / "models" / "cache_purged"


def _persist_sm0(st: D.StationArrays, ii: np.ndarray) -> np.ndarray:
    ser = pd.DataFrame(st.SM).ffill(limit=24).to_numpy()
    return ser[ii].astype(np.float32)


def build_split(station_objs, sc: D.Scaler, years, stride_days: int, purge_end=None):
    parts = []
    for s in station_objs:
        ii = D.issue_indices(s, years, stride_days=stride_days)
        if purge_end is not None:
            ii = ii[(s.index[ii] + pd.Timedelta(hours=D.HORIZON)) < purge_end]
        if not len(ii):
            continue
        b = D.build(s, ii, sc, "V3")
        b["SM0_persist"] = _persist_sm0(s, ii)
        b["station"] = np.full(len(ii), s.name, dtype=object)
        b["time"] = s.index[ii].astype(str).to_numpy()
        parts.append(b)
    keys = parts[0].keys()
    return {k: np.concatenate([p[k] for p in parts], axis=0) for k in keys}


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    MDIR.mkdir(parents=True, exist_ok=True)
    all_names = sorted(available_stations())
    train_names = [s for s in all_names if s not in HELDOUT]
    assert len(train_names) == 33 and len(HELDOUT) == 6
    print(f"Loading 33 training stations and 6 held-out stations ({HELDOUT})...", flush=True)
    tr_objs = [D.load_arrays(s) for s in train_names]
    ho_objs = [D.load_arrays(s) for s in HELDOUT]

    # Fit scaler ONLY on the 33 training stations in 2012-2015 purged (< 2016-01-01)
    sc33 = D.Scaler.fit(tr_objs, (2012, 2015), purge_end=pd.Timestamp("2016-01-01"))
    tr_set = build_split(tr_objs, sc33, (2012, 2015), stride_days=2, purge_end=pd.Timestamp("2016-01-01"))
    va_set = build_split(tr_objs, sc33, (2016, 2017), stride_days=2, purge_end=pd.Timestamp("2018-01-01"))
    print(f"33-station purged train={len(tr_set['yT'])}, val={len(va_set['yT'])} built in {time.time()-t0:.1f}s", flush=True)

    # Match the exact 2018-2021 evaluation issues for the 6 held-out stations from cache_purged
    sets_39 = {"train": tr_set, "val": va_set}

    # 1. Train LGBM_V3 on 33 stations
    t_lgb = time.time()
    lgbm33, nf = B.fit_lgbm("V3", sets_39, sc33, n_estimators=400, seed=20260001)
    with open(MDIR / "lgbm_V3_geoholdout33.pkl", "wb") as fh:
        pickle.dump({"models": lgbm33, "n_feat": nf, "variant": "V3", "scaler": sc33, "heldout_stations": HELDOUT}, fh)
    print(f"LGBM_V3 (33-station) trained in {time.time()-t_lgb:.1f}s", flush=True)

    # 2. Train GRU_V3 on 33 stations
    t_gru = time.time()
    import torch
    torch.set_num_threads(2)
    torch.manual_seed(20260001); np.random.seed(20260001)
    gru33, hist, nf_g = TR.train_gru("V3", sets_39, sc33, epochs=45, patience=7, hidden=64, seed=20260001)
    torch.save({"state_dict": gru33.state_dict(), "n_feat": nf_g, "variant": "V3", "hidden": 64,
                "features": D.feature_names("V3"), "seed": 20260001, "scaler": sc33,
                "heldout_stations": HELDOUT, "history": hist}, MDIR / "gru_V3_geoholdout33.pt")
    print(f"GRU_V3 (33-station) trained ({len(hist)} epochs) in {time.time()-t_gru:.1f}s", flush=True)

    # 3. Evaluate on exact eval_all and eval_spell held-out issues
    ho_map = {s.name: s for s in ho_objs}
    rows_detail = []
    rows_sum = []
    for split in ("eval_all", "eval_spell"):
        ref = dict(np.load(PCACHE / f"{split}.npz", allow_pickle=True))
        sel = np.isin(ref["station"], HELDOUT)
        stations_sel = ref["station"][sel]
        times_sel = pd.to_datetime(ref["time"][sel])
        yT_ref, yM_ref = ref["yT"][sel], ref["yM"][sel]
        mT_ref = ref["mT"][sel].astype(bool)
        sm0_ref = ref["SM0_persist"][sel]
        mM_ref = (ref["mM"][sel] & np.isfinite(sm0_ref)[:, None, :]).astype(bool)

        # Build X for those exact (station, time) pairs using sc33
        X_ho = np.zeros(( int(sel.sum()), D.HIST, nf ), dtype=np.float32)
        for stn in HELDOUT:
            loc = np.where(stations_sel == stn)[0]
            if not len(loc):
                continue
            sobj = ho_map[stn]
            ii = sobj.index.get_indexer(times_sel[loc])
            assert (ii >= 0).all()
            b_st = D.build(sobj, ii, sc33, "V3")
            X_ho[loc] = b_st["X"][:, :, :nf]

        b_ho = {"X": X_ho}
        pT_gru33, pM_gru33 = TR.predict(gru33, b_ho, sc33, nf_g)
        pT_lgb33, pM_lgb33 = B.predict_lgbm(lgbm33, b_ho, nf)

        g39 = np.load(PRES / f"pred_gru_V3_{split}.npz")
        l39 = np.load(PRES / f"pred_lgbm_V3_{split}.npz")
        preds = {
            "persistence": (np.zeros_like(yT_ref), np.repeat(np.nan_to_num(sm0_ref)[:, None, :], 72, 1)),
            "GRU_V3 [39-station in-network]": (g39["dT"][sel], g39["M"][sel]),
            "GRU_V3 [33-station held-out transfer]": (pT_gru33, pM_gru33),
            "LGBM_V3 [39-station in-network]": (l39["dT"][sel], l39["M"][sel]),
            "LGBM_V3 [33-station held-out transfer]": (pT_lgb33, pM_lgb33),
        }

        for mname, (pdT, pM) in preds.items():
            for var, y, m, p in (("temperature", yT_ref, mT_ref, pdT), ("moisture", yM_ref, mM_ref, pM)):
                err = np.where(m, p - y, np.nan)
                x_all = err[np.isfinite(err)]
                rows_sum.append(dict(eval_set=split, model=mname, variable=var, n_issues=int(sel.sum()),
                                     n_valid_cells=len(x_all), MAE=float(np.abs(x_all).mean()),
                                     RMSE=float(np.sqrt((x_all ** 2).mean())), bias=float(x_all.mean())))
                for stn in HELDOUT:
                    ms = stations_sel == stn
                    for di, dep in enumerate(DEPTHS_CM):
                        xs = err[ms, :, di]; xs = xs[np.isfinite(xs)]
                        if len(xs):
                            rows_detail.append(dict(eval_set=split, station=stn, depth_cm=dep, model=mname, variable=var,
                                                    n_issues=int(ms.sum()), n_valid_cells=len(xs),
                                                    MAE=float(np.abs(xs).mean()), RMSE=float(np.sqrt((xs ** 2).mean())),
                                                    bias=float(xs.mean())))

    df_sum = pd.DataFrame(rows_sum)
    df_sum.to_csv(OUT / "geo_transfer_summary.csv", index=False, float_format="%.5f")
    pd.DataFrame(rows_detail).to_csv(OUT / "geo_transfer_by_station_depth.csv", index=False, float_format="%.5f")
    print(df_sum.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
