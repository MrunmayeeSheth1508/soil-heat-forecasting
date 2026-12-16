import sys, warnings, traceback
warnings.filterwarnings("ignore")
sys.path.insert(0, r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting")
import numpy as np
from soilsens.src.forecasting.inference import forecast_issue
from soilsens.src.physics import environment as E
from soilsens.src.assessment import coupled_service as S
fc = forecast_issue("OK_Goodwell_2_SE", "2018-05-29 08:00:00", "GRUens_V3")
env = E.build_environment(fc, "trained_forecast")
cfg, hmap = S.build_case(env, prior_A=250.0, future_A=250.0, T_limit_C=90.0)
m, flags, sf = S.make_model(env, cfg, hmap, K_scale=10.0)
m.initialise(-96.0)
try:
    for k in range(96):
        m.step(250.0, 1.0)
    print("warm-up ok")
except Exception:
    print("failed at step", k, "t", m.t_h); traceback.print_exc()
    hy = m.hy
    print("theta nan?", np.isnan(hy.theta).any(), "u nan?", np.isnan(hy.u).any(), "T nan", np.isnan(m.th.T).any())
    th = hy.theta[m.ground]; print("theta range", th.min(), th.max())
