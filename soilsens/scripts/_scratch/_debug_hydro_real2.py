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
m = C.CoupledModel(cfg, {"backfill_FBF": "fbf", "native_sand": "sand"}, {"fbf": fbf, "sand": sand}, far_head=None, gravity=True,
                   theta_native0=lambda Y: env.theta_at(Y.ravel(), env.t_h[0]).reshape(Y.shape), backfill_init="equilibrium")
m.initialise(-96.0)
T = m.th.T_field()
try:
    m.hy.step(3600.0, T, -95.0, max_depth=0)
except Exception as e:
    print("fail:", str(e)[:100])
rv = m.hy.last_resvec.reshape(m.g.Ny, m.g.Nx)
i, j = np.unravel_index(np.argmax(np.abs(rv)), rv.shape)
print("worst cell row", i, "col", j, "y=%.3f x=%.3f" % (m.g.yc[i], m.g.xc[j]), "res", rv[i, j], "material", m.hy.mat_names[i, j], "kind", m.kinds[i, j])
print("theta0 %.4f theta now %.4f  u now %.3f  (theta_r=%.4f)" % (m.theta0[i, j], m.hy.theta[i, j], m.hy.u[i, j], 0.001))
big = np.argsort(np.abs(rv).ravel())[-8:]
for k in big:
    ii, jj = np.unravel_index(k, rv.shape)
    print("  cell", ii, jj, "kind", m.kinds[ii, jj], "res %.2f" % rv[ii, jj], "theta0 %.3f now %.3f u %.2f" % (m.theta0[ii, jj], m.hy.theta[ii, jj], m.hy.u[ii, jj]))
print("native theta column at far left:", np.round(m.theta0[::4, 0], 3))
print("native u0 column:", np.round(m.hy.psi_of_theta(m.theta0)[::4, 0], 2))
