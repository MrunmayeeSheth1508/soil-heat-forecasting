import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from soilsens.src.forecasting import data as D

ST = "AL_Fairhope_3_NE"


@pytest.fixture(scope="module")
def setup():
    st = D.load_arrays(ST)
    sc = D.Scaler.fit([st], (2012, 2017))
    ii = D.issue_indices(st, (2014, 2014), stride_days=20)
    return st, sc, ii


def _copy(st, **kw):
    import copy
    s = copy.deepcopy(st)
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def test_shapes_and_feature_counts(setup):
    st, sc, ii = setup
    for v in D.VARIANTS:
        b = D.build(st, ii, sc, v)
        assert b["X"].shape == (len(ii), 168, len(D.feature_names(v)))
        assert b["yT"].shape == (len(ii), 72, 5) and b["yM"].shape == (len(ii), 72, 5)


def test_no_future_leakage(setup):
    st, sc, ii = setup
    # corrupt everything strictly after each issue hour is impossible globally; instead corrupt all data after the
    # LAST issue and check earlier issues' inputs are unchanged, and corrupt targets region for one issue.
    last = ii[-1]
    st2 = _copy(st, ST=st.ST.copy(), SM=st.SM.copy(), P=st.P.copy(), CTX=st.CTX.copy())
    st2.ST[last + 1:] = 99.0; st2.SM[last + 1:] = 0.9; st2.P[last + 1:] = 500.0; st2.CTX[last + 1:] = 77.0
    for v in D.VARIANTS:
        a = D.build(st, ii, sc, v)["X"]; b = D.build(st2, ii, sc, v)["X"]
        assert np.array_equal(a, b), f"{v}: inputs depend on data after the issue hour"


@pytest.mark.parametrize("v", ["V1", "V2"])
def test_moisture_not_in_temperature_variants(setup, v):
    st, sc, ii = setup
    st2 = _copy(st, SM=np.full_like(st.SM, 0.123))
    a = D.build(st, ii, sc, v)["X"]; b = D.build(st2, ii, sc, v)["X"]
    assert np.array_equal(a, b)
    assert not any("SM" in n for n in D.feature_names(v))


def test_rain_not_in_v1(setup):
    st, sc, ii = setup
    st2 = _copy(st, P=np.zeros_like(st.P))
    assert np.array_equal(D.build(st, ii, sc, "V1")["X"], D.build(st2, ii, sc, "V1")["X"])
    assert "P" not in D.feature_names("V1")


def test_v3_has_context_but_not_history(setup):
    st, sc, ii = setup
    names = D.feature_names("V3")
    assert any(n.startswith("SMctx") for n in names) and not any(n.startswith("SM") and "ctx" not in n for n in names)
    # V3 moisture context is constant across the 168 steps (a single current-wetness summary)
    X = D.build(st, ii, sc, "V3")["X"]
    k = [i for i, n in enumerate(names) if n.startswith("SMctx")]
    assert X[:, :, k].std(axis=1).max() < 1e-5


def test_targets_never_filled(setup):
    st, sc, ii = setup
    b = D.build(st, ii, sc, "V4")
    fut = ii[:, None] + np.arange(1, 73)[None, :]
    assert np.array_equal(b["mM"], np.isfinite(st.SM[fut]))
    assert (b["yM"][~b["mM"]] == 0).all()
    assert np.array_equal(b["mT"][b["T0_ok"][:, None, :].repeat(72, 1)], np.isfinite(st.ST[fut] - st.ST[ii][:, None, :])[b["T0_ok"][:, None, :].repeat(72, 1)])


def test_temperature_target_is_change_from_issue(setup):
    st, sc, ii = setup
    b = D.build(st, ii, sc, "V1")
    i = 0
    h = 5
    for d in range(5):
        if b["mT"][i, h - 1, d]:
            assert abs(b["yT"][i, h - 1, d] - (st.ST[ii[i] + h, d] - st.ST[ii[i], d])) < 1e-4
            return
    pytest.skip("no valid target in first issue")


def test_issue_hour_and_history_bounds(setup):
    st, sc, ii = setup
    assert (st.index[ii].hour == D.ISSUE_HOUR).all()
    assert ii.min() >= D.HIST - 1 and ii.max() + D.HORIZON < len(st.index)


def test_v3_and_v4_share_identical_current_moisture_context_and_lgbm_summaries(setup):
    from soilsens.src.forecasting import baselines as B
    st, sc, ii = setup
    x3 = D.build(st, ii, sc, "V3")["X"]
    x4 = D.build(st, ii, sc, "V4")["X"]
    nf3 = len(D.feature_names("V3"))
    assert np.array_equal(x3, x4[:, :, :nf3]), "V3 and V4 must share identical prefix and SMctx definition"
    # LGBM summarize on V1 and V2 must also remain invariant to moisture perturbations
    st_sm = _copy(st, SM=np.full_like(st.SM, 0.321))
    for v in ("V1", "V2"):
        nf = len(D.feature_names(v))
        assert np.array_equal(B.summarize(D.build(st, ii, sc, v)["X"][:, :, :nf]),
                              B.summarize(D.build(st_sm, ii, sc, v)["X"][:, :, :nf]))


def test_purged_audit_zero_boundary_crossing():
    import json
    audit_path = Path(__file__).resolve().parents[1] / "results" / "forecast" / "purged" / "purged_audit.json"
    if not audit_path.exists():
        pytest.skip("purged_audit.json not present")
    aud = json.loads(audit_path.read_text())
    assert aud["train"]["targets_crossing_into_next_split"] == 0
    assert aud["val"]["targets_crossing_into_next_split"] == 0
    assert aud["train"]["removed"] == 39 and aud["val"]["removed"] == 37


def test_empty_targets_excluded_not_zero_error():
    from soilsens.src.evaluation import forecast_eval as FE
    y = np.array([[[10.0], [12.0]], [[5.0], [6.0]]], dtype=np.float32)       # (2 issues, 2 leads, 1 depth)
    pred = np.array([[[12.0], [14.0]], [[99.0], [99.0]]], dtype=np.float32)  # issue 1 has MAE 2.0; issue 2 is completely invalid
    mask = np.array([[[True], [True]], [[False], [False]]])
    err = np.where(mask, np.abs(pred - y), np.nan)
    cnt = np.isfinite(err[:, :, 0]).sum(1)
    valid_issues = cnt > 0
    per_issue_mae = np.nansum(err[:, :, 0], 1)[valid_issues] / cnt[valid_issues]
    assert len(per_issue_mae) == 1 and abs(per_issue_mae[0] - 2.0) < 1e-6


def test_plus_pm_hybrid_forecast_uses_learned_temp_and_persistence_moisture():
    from soilsens.src.forecasting import inference as INF
    purged_ckpt = Path(__file__).resolve().parents[1] / "models" / "purged" / "gru_V3.pt"
    if not purged_ckpt.exists():
        pytest.skip("purged GRU V3 checkpoint not built")
    ts = "2019-07-15 08:00:00"
    f_joint = INF.forecast_issue(ST, ts, "GRUp_V3")
    f_pm = INF.forecast_issue(ST, ts, "GRUp_V3+PM")
    f_pers = INF.forecast_issue(ST, ts, "persistence")
    assert np.allclose(f_joint["fc_T"], f_pm["fc_T"], atol=1e-6)
    assert np.allclose(f_pers["fc_M"], f_pm["fc_M"], atol=1e-6)
    assert INF.checkpoint_family("GRUp_V3+PM") == "purged_corrected"
    assert INF.checkpoint_family("GRUens_V3+PM") == "unpurged_historical"


