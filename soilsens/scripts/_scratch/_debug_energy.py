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
m = C.CoupledModel(cfg, {"backfill_FBF": "fbf", "native_sand": "sand"}, {"fbf": fbf, "sand": sand}, far_head=far,
                   theta_native0=lambda Y: env.theta_at(Y.ravel(), env.t_h[0]).reshape(Y.shape), backfill_init="equilibrium")
m.initialise(-96.0)
T_old = m.th.T_field().copy()
res = m.hy.step(3600.0, T_old, -95.0)
S = res.heat_source_W_per_m
print("hydro: its", res.iterations, "|S| max %.3e W/m  sum %.3e" % (np.abs(S).max(), S.sum()), "nan?", np.isnan(S).any())
i, j = np.unravel_index(np.argmax(np.abs(S)), S.shape)
print("worst cell", i, j, m.kinds[i, j], "S", S[i, j], "T", T_old[i, j], "theta0", m.theta0[i, j], "theta", m.hy.theta[i, j])
print("balance sum", m.hy.balance_total_m3_per_s(), "max", np.abs(m.hy.balance).max())
