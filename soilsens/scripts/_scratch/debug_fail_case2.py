import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting")
import numpy as np
from soilsens.src.forecasting.inference import forecast_issue
from soilsens.src.physics import environment as E, coupled as C
from soilsens.src.assessment import coupled_service as S

stn, iss = sys.argv[1], sys.argv[2]
kw = {}
if len(sys.argv) > 3:
    kw = eval(sys.argv[3])
fc = forecast_issue(stn, iss, "persistence")
env = E.build_environment(fc, "persistence")
cfg, hmap = S.build_case(env, prior_A=250.0, future_A=250.0, T_limit_C=90.0)
m, flags, sf = S.make_model(env, cfg, hmap, **kw)
m.initialise(-96.0)
for k in range(96):
    th0 = m.hy.theta.copy(); u0 = m.hy.u.copy()
    try:
        m.step(250.0, 1.0)
    except Exception as e:
        print("FAIL step", k, repr(e))
        m.hy.theta, m.hy.u = th0, u0
        T = m.th.T_field().copy()
        for ns in (1, 8, 128):
            m.hy.theta, m.hy.u = th0.copy(), u0.copy()
            try:
                for s_ in range(ns):
                    m.hy._substep(3600.0 / ns, T, m.t_h + 1, 1e-8, 30)
                print("n_sub", ns, "OK")
            except Exception as e2:
                print("n_sub", ns, "fails at sub", s_, repr(e2))
                for tr in m.hy.last_trace[-5:]:
                    print("   it, err, r, alpha", tr)
                th = m.hy.theta
                print("   theta range", th[m.ground].min(), th[m.ground].max(), "u range", m.hy.u[m.ground].min(), m.hy.u[m.ground].max())
                rv = np.abs(m.hy.last_resvec).reshape(m.g.Ny, m.g.Nx)
                i, j = np.unravel_index(np.argmax(rv), rv.shape)
                print("   max resid cell", i, j, "x", round(m.g.xc[j], 3), "y", round(m.g.yc[i], 3), m.kinds[i, j], "theta", round(th[i, j], 4), "T", round(T[i, j], 1))
        break
else:
    print("OK")
