import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, r"C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting")
import numpy as np
from soilsens.src.forecasting.inference import forecast_issue
from soilsens.src.physics import environment as E
from soilsens.src.assessment import coupled_service as S

stn, iss = sys.argv[1], sys.argv[2]
fc = forecast_issue(stn, iss, "persistence")
env = E.build_environment(fc, "persistence")
cfg, hmap = S.build_case(env, prior_A=250.0, future_A=250.0, T_limit_C=90.0)
m, flags, sf = S.make_model(env, cfg, hmap)
m.initialise(-96.0)
for k in range(13):
    m.step(250.0, 1.0)
hy = m.hy
T = m.th.T_field().copy()
theta_n, u_n = hy.theta.copy(), hy.u.copy()
_, _, _, m_n, _ = hy._fields(theta_n, u_n, T)
vap = hy._vapour_rhs(theta_n, T)
dt = 3600.0
u = u_n.copy()
R, J, sc = hy._newton_system(u, T, m_n, vap, m.t_h + 1, dt)
print("scale", sc, "|R|/scale at u_n", np.abs(R).max() / sc)
# finite difference Jacobian check on a few columns
N = hy.N
rng = np.random.default_rng(0)
cols = [int(np.argmax(np.abs(R))), 46, 100, 800, 1500]
bad = []
for c in cols:
    d = np.zeros(N); h = 1e-6; d[c] = h
    Rp, _, _ = hy._newton_system(u + d.reshape(u.shape), T, m_n, vap, m.t_h + 1, dt, jac=False)
    Rm, _, _ = hy._newton_system(u - d.reshape(u.shape), T, m_n, vap, m.t_h + 1, dt, jac=False)
    fd = (Rp - Rm) / (2 * h)
    ja = np.asarray(J[:, c].todense()).ravel()
    rel = np.abs(fd - ja).max() / max(np.abs(fd).max(), 1e-30)
    i, j = divmod(c, hy.Nx)
    print("col", c, "cell", i, j, "kind", m.kinds[i, j], "theta", round(theta_n[i, j], 4), "u", round(u[i, j], 4), "rel jac err", rel)
from scipy.sparse.linalg import splu
du = splu(J).solve(-R)
print("linear solve resid", np.abs(J @ du + R).max() / sc, "|du|max", np.abs(du).max(), "argmax", divmod(int(np.argmax(np.abs(du))), hy.Nx))
lo = min(M.psi_tab[0] for M in hy.materials.values()); hi = max(M.psi_max for M in hy.materials.values())
for a in (1, .5, .25, .125, 1/16, 1/64, 1/256, 1e-3, 1e-4, 0):
    Rt, _, _ = hy._newton_system(np.clip(u + a * du.reshape(u.shape), lo, hi), T, m_n, vap, m.t_h + 1, dt, jac=False)
    print("alpha", a, "r", np.abs(Rt).max() / sc, "at", divmod(int(np.argmax(np.abs(Rt))), hy.Nx))
# linearised prediction of R at alpha=1
print("R+J du at alpha=1 predicted ~0; second order check: ||d2||", )
# cells where theta table slope C is tiny
Cm = hy._by_mat(lambda M, mm: M.C_of(u[mm]))
print("C_of min/max over ground", Cm[m.ground].min(), Cm[m.ground].max())

errs = []
for c in range(0, N, 7):
    if not hy.active.ravel()[c]:
        continue
    d = np.zeros(N); h = 1e-6; d[c] = h
    Rp, _, _ = hy._newton_system(u + d.reshape(u.shape), T, m_n, vap, m.t_h + 1, dt, jac=False)
    Rm, _, _ = hy._newton_system(u - d.reshape(u.shape), T, m_n, vap, m.t_h + 1, dt, jac=False)
    fd = (Rp - Rm) / (2 * h); ja = np.asarray(J[:, c].todense()).ravel()
    errs.append((np.abs(fd - ja).max() / max(np.abs(fd).max(), 1e-30), c))
errs.sort(reverse=True)
for e, c in errs[:8]:
    i, j = divmod(c, hy.Nx)
    print("worst col", c, (i, j), m.kinds[i, j], "theta", round(theta_n[i, j], 4), "rel err", e)
