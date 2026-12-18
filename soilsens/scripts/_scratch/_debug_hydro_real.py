import sys, time
sys.path.insert(0, ".")
import numpy as np, pandas as pd
from soilsens.src.forecasting.inference import forecast_issue
from soilsens.src.physics import environment as E, installation as INS, hydro as H, coupled as C

a = pd.read_csv("soilsens/results/coupled/case_admissibility.csv"); a = a[a.admissible]; r = a[a.station == "AL_Fairhope_3_NE"].iloc[3]
fc = forecast_issue(r.station, r.issue, "persistence"); env = E.build_environment(fc, "persistence")
depths, Tp = env.T_profile()
cfg = INS.build_cfg2d(env.t_h, Tp, depths, arrangement="single_ducted", h_fine_m=0.010, h_max_m=0.40)
fbf = H.HydraulicMaterial("fbf", "DARM_FBF", 0.404); sand = H.HydraulicMaterial("sand", "DARM_SAND", 0.391)
far = E.far_head_function(env, sand, {})
for label, kw in (("closed boundaries, no gravity", dict(far_head=None, gravity=False)), ("closed boundaries, gravity", dict(far_head=None, gravity=True)),
                  ("far head + gravity", dict(far_head=far, gravity=True))):
    m = C.CoupledModel(cfg, {"backfill_FBF": "fbf", "native_sand": "sand"}, {"fbf": fbf, "sand": sand},
                       theta_native0=lambda Y: env.theta_at(Y.ravel(), env.t_h[0]).reshape(Y.shape), backfill_init="equilibrium", **kw)
    m.initialise(-96.0)
    T = m.th.T_field()
    t = time.time()
    try:
        res = m.hy.step(3600.0, T, -95.0)
        print(label, "OK its", res.iterations, "sub", res.substeps, "dtheta max %.4f" % np.abs(m.hy.theta - m.theta0).max(), "%.2fs" % (time.time() - t))
    except Exception as e:
        tr = m.hy.last_trace
        print(label, "FAIL", str(e)[:80], "trace tail:", [(i, f"{a_:.1e}", f"{b_:.1e}", f"{c_:.2f}") for i, a_, b_, c_ in tr[-4:]])
