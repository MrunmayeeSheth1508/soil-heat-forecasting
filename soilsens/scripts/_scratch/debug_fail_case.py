import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting")
import numpy as np
from soilsens.src.forecasting.inference import forecast_issue
from soilsens.src.physics import environment as E, coupled as C
from soilsens.src.assessment import coupled_service as S

stn, iss = sys.argv[1], sys.argv[2]
fc = forecast_issue(stn, iss, "persistence")
env = E.build_environment(fc, "persistence")
print("theta profile at t0:", np.round(env.theta_at(np.array([0.05, 0.1, 0.2, 0.5, 1.0]), env.t_h[0]), 3), env.flags)
cfg, hmap = S.build_case(env, prior_A=250.0, future_A=250.0, T_limit_C=90.0)
m, flags, sf = S.make_model(env, cfg, hmap)
print("flags", flags, "grid", m.g.Nx, m.g.Ny)
m.initialise(-96.0)
print("theta bf mean", m.hy.mean_theta_mask(m.kinds == "backfill"), "native", m.hy.mean_theta_mask(m.kinds == "native"))
for k in range(96):
    try:
        d = m.step(250.0, 1.0)
    except Exception as e:
        print("FAIL at step", k, "t", m.t_h, repr(e))
        th = m.hy.theta
        print("theta range", th[m.ground].min(), th[m.ground].max())
        break
    if k < 3 or k % 24 == 0:
        print(k, d)
else:
    print("warm-up OK")
