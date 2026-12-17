"""Regression test: every served model must reproduce the stored evaluation prediction for the same issue (catches unit/scale bugs such as the
LightGBM double-rescaling found on 2026-12-17)."""
import numpy as np
import pandas as pd
import pytest

from soilsens.src.forecasting import inference as I
from soilsens.src.forecasting import train as T

MODELS = [m for m in ("GRU_V3", "GRUs_V3_s20260001", "LGBM_V3") if m in I.available_models()]


@pytest.fixture(scope="module")
def eval_set():
    e = dict(np.load(T.CACHE / "eval_all.npz", allow_pickle=True))
    return e


@pytest.mark.parametrize("model", MODELS)
def test_served_forecast_matches_stored_prediction(model, eval_set):
    res = T.RES
    stored = {"GRU_V3": res / "pred_gru_V3_eval_all.npz", "GRUs_V3_s20260001": res / "multiseed" / "pred_gru_V3_s20260001_eval_all.npz",
              "LGBM_V3": res / "pred_lgbm_V3_eval_all.npz"}[model]
    p = np.load(stored)
    for j in (3, 2000, 9000):
        st, t = str(eval_set["station"][j]), pd.Timestamp(eval_set["time"][j])
        f = I.forecast_issue(st, t, model)
        dT = f["fc_T"] - eval_set["T0"][j][None, :]
        ok = eval_set["mT"][j]
        assert np.nanmax(np.abs(dT - p["dT"][j])[ok]) < 5e-3, (model, j)
        okm = eval_set["mM"][j]
        assert np.nanmax(np.abs(f["fc_M"] - p["M"][j])[okm]) < 5e-4, (model, j)
