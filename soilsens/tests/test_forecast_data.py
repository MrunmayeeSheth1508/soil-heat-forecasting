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

