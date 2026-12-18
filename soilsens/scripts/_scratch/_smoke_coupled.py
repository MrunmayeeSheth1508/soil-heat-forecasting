import sys, time
sys.path.insert(0, ".")
import numpy as np, pandas as pd
from soilsens.src.forecasting.inference import forecast_issue
from soilsens.src.physics import environment as E, installation as INS, hydro as H, coupled as C

import pandas as pd; _a = pd.read_csv("soilsens/results/coupled/case_admissibility.csv"); _a = _a[_a.admissible]; _r = _a[_a.station=="AL_Fairhope_3_NE"].iloc[3]; st, issue = _r.station, _r.issue; print("case", st, issue)
fc = forecast_issue(st, issue, "persistence")
env = E.build_environment(fc, "persistence")
print("theta profile at t0 (5 depths):", np.round(env.theta[:, 0], 3), " T:", np.round(env.T[:, 0], 1))
depths, Tp = env.T_profile()
cfg = INS.build_cfg2d(env.t_h, Tp, depths, arrangement="single_ducted", h_fine_m=0.010, h_max_m=0.40)
fbf = H.HydraulicMaterial("fbf", "DARM_FBF", 0.404); sand = H.HydraulicMaterial("sand", "DARM_SAND", 0.391)
cnt = {}
far = E.far_head_function(env, sand, cnt)
t = time.time()
m = C.CoupledModel(cfg, {"backfill_FBF": "fbf", "native_sand": "sand"}, {"fbf": fbf, "sand": sand}, far_head=far,
                   theta_native0=lambda Y: env.theta_at(Y.ravel(), env.t_h[0]).reshape(Y.shape),
                   backfill_init="equilibrium")
print("grid", m.g.Nx, "x", m.g.Ny, " build %.1fs" % (time.time() - t))
print("initial bf theta mean %.3f  native mean %.3f" % (m.theta0[m.kinds == "backfill"].mean(), m.theta0[m.kinds == "native"].mean()))
t = time.time()
snap, warm = C.warm_up(m, 250.0)
print("warm-up 96 steps: %.1fs  Tcond at t0 %.2f" % (time.time() - t, warm[-1]["T_conductor_max_C"]))
print("theta near cable start/end warm:", warm[0]["theta_near_cable_mean"], warm[-1]["theta_near_cable_mean"], "bf", warm[0]["theta_backfill_mean"], warm[-1]["theta_backfill_mean"])
t = time.time()
pk, rows = C.peak_for(m, snap, lambda t_: 500.0, record=True)
print("72 steps: %.1fs peak %.2f" % (time.time() - t, pk), "counter", cnt)
print("theta near cable end", rows[-1]["theta_near_cable_mean"], "native", rows[0]["theta_native_mean"], rows[-1]["theta_native_mean"])

