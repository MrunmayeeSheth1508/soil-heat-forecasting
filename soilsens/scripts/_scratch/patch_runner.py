p = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\experiments\coupled\run_matched.py'
s = open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
s = s.replace('\r\n', '\n')
a = '''def work(spec):'''
b = '''_RES = {}


def residual_pool(variant="V3", seed=20260001):
    """Development (2016-2017 validation) residual trajectories: observed minus forecast (what must be ADDED to a forecast to give the
    recorded outcome), complete 72 h x 5 depth temperature AND moisture trajectories only (temporal and cross-depth dependence kept)."""
    import numpy as np
    key = (variant, seed)
    if key not in _RES:
        cache = ROOT / "soilsens" / "models" / "cache"
        v = np.load(cache / "val.npz", allow_pickle=True)
        yT, yM, mT, mM, T0 = v["yT"], v["yM"], v["mT"], v["mM"], v["T0"]
        pr = np.load(ROOT / "soilsens" / "results" / "forecast" / "multiseed" / f"pred_gru_{variant}_s{seed}_val.npz")
        complete = mT.all((1, 2)) & mM.all((1, 2))
        idx = np.where(complete)[0]
        _RES[key] = (yT[idx] - pr["dT"][idx], yM[idx] - pr["M"][idx], idx, int(complete.sum()), len(yT))
    return _RES[key]


def work(spec):'''
assert a in s
s = s.replace(a, b, 1)
c = '''        o = assess_coupled('''
d = '''        env_override = None
        if spec.get("residual") is not None:
            import numpy as np
            from soilsens.src.forecasting.inference import forecast_issue
            from soilsens.src.physics import environment as E
            rT, rM, _, _, _ = residual_pool()
            j = int(np.random.default_rng(spec["residual"]["seed"]).integers(len(rT)))
            env_override = E.with_residual(E.build_environment(forecast_issue(spec["station"], spec["issue"], spec.get("model", "GRUens_V3")), "trained_forecast"), rT[j], rM[j])
        o = assess_coupled('''
assert c in s
s = s.replace(c, d, 1)
e = "dt_h=spec.get(\"dt_h\", 1.0), tag=spec[\"id\"], **kw)"
assert e in s
s = s.replace(e, "dt_h=spec.get(\"dt_h\", 1.0), tag=spec[\"id\"], env_override=env_override, **kw)", 1)
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))
print("patched")
