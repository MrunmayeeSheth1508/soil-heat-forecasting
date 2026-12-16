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
t0 = time.time()
for k in range(96):
    try:
        dg = m.step(250.0, 1.0)
        if dg and (dg['iters'] > 30 or dg['substeps'] > 1): print('  step', k, 't', m.t_h, 'iters', dg['iters'], 'sub', dg['substeps'], 'mass_res %.1e' % dg['mass_residual'])
    except Exception as e:
        print("step", k, "t", m.t_h, "FAIL", type(e).__name__, str(e)[:90])
        tr = m.hy.last_trace
        print("trace tail", [(i, f"{a_:.1e}", f"{b_:.1e}", f"{c_:.3f}") for i, a_, b_, c_ in tr[-3:]])
        rv = m.hy.last_resvec.reshape(m.g.Ny, m.g.Nx)
        ii, jj = np.unravel_index(np.argmax(np.abs(rv)), rv.shape)
        print("worst cell", ii, jj, m.kinds[ii, jj], "y=%.3f x=%.3f" % (m.g.yc[ii], m.g.xc[jj]), "res %.3f" % rv[ii, jj], "theta %.4f u %.2f" % (m.hy.theta[ii, jj], m.hy.u[ii, jj]),
              "T %.1f" % m.th.T_field()[ii, jj])
        break
    if k % 12 == 0:
        print("step", k, "ok  Tcond %.2f  theta_near %.4f" % (m.th.conductor_temperatures()["C1"], m.record()["theta_near_cable_mean"]), "%.1fs" % (time.time() - t0))

