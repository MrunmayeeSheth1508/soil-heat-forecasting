import sys, warnings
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
for k in range(91):
    m.step(250.0, 1.0)
hy = m.hy
T = m.th.T_field().copy()
theta_n, u_n = hy.theta.copy(), hy.u.copy()
_, _, _, m_n, _ = hy._fields(theta_n, u_n, T)
vap = hy._vapour_rhs(theta_n, T)
R, J, sc = hy._newton_system(u_n, T, m_n, vap, m.t_h + 1, 3600.0)
sand = hy.materials["sand"]
i, j = 12, 0
print("cell", i, j, "theta_n", theta_n[i, j], "u_n", u_n[i, j], "T", T[i, j], "active", hy.active[i, j], "mat", hy.mat_names[i, j] if hasattr(hy, "mat_names") else None)
print("psi_of(theta)", sand.psi_of(np.array([theta_n[i, j]])), "theta_of(psi)", sand.theta_of(np.array([u_n[i, j]])), "phi", sand.phi, "th_tab max", sand.th_tab.max(), "psi_tab max", sand.psi_tab.max())
print("D_air", sand.D_air(T[i, j], theta_n[i, j]), "rho_vs", H.rho_vs(T[i, j]) if (H := __import__("soilsens.src.physics.hydro", fromlist=["x"])) else None)
print("K_vapour_iso", sand.K_vapour_iso(np.array([theta_n[i, j]]), np.array([T[i, j]])), "D_vT", sand.D_vT(np.array([theta_n[i, j]]), np.array([T[i, j]])), "rho_v", sand.rho_v(np.array([theta_n[i, j]]), np.array([T[i, j]])))
th_ = hy.theta_of_psi(u_n)
K_l, K_v, Cm, m_k, f = hy._fields(th_, u_n, T)
for nm, a in (("theta_of_psi", th_), ("K_l", K_l), ("K_v", K_v), ("Cm", Cm), ("m_k", m_k), ("f", f), ("vap", vap.reshape(hy.Ny, hy.Nx)), ("m_n", m_n)):
    bad = np.argwhere(~np.isfinite(a))
    print(nm, "nonfinite", len(bad), bad[:3].tolist())
dK = hy._by_mat(lambda M, mm: M.dK_of(th_[mm]))
print("dK nonfinite", int((~np.isfinite(dK)).sum()), "C_of nonfinite", int((~np.isfinite(hy._by_mat(lambda M, mm: M.C_of(u_n[mm])))).sum()))
for nm_, mt in hy.materials.items():
    print(nm_, "logK tab nonfinite", int((~np.isfinite(np.log10(np.maximum(mt.K_tab, 1e-300)))).sum()), "K_tab min", mt.K_tab.min(), "max", mt.K_tab.max())
print("R nan", np.isnan(R).any(), "J nan", np.isnan(J.data).any(), "J inf", np.isinf(J.data).any(), "scale", sc)
d = np.asarray(abs(J).sum(1)).ravel()
print("zero rows", int((d == 0).sum()), "min |row|", d[hy.active.ravel()].min())
diag = J.diagonal()
bad = np.where(~np.isfinite(diag) | (diag == 0))[0]
print("bad diag cells", [(divmod(int(b), hy.Nx), m.kinds[divmod(int(b), hy.Nx)], float(theta_n.ravel()[b])) for b in bad[:6]])
print("K range", hy._by_mat(lambda M_, mm: M_.K_of(theta_n[mm])).min(), "max", hy._by_mat(lambda M_, mm: M_.K_of(theta_n[mm])).max())
print("theta range", theta_n[m.ground].min(), theta_n[m.ground].max(), "u range", u_n[m.ground].min(), u_n[m.ground].max())
