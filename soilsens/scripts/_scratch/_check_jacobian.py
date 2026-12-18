import sys
sys.path.insert(0, ".")
import numpy as np
from soilsens.tests.test_hydro import grid, FBF, SAND, H

names = np.full((5, 3), "sand", dtype=object); names[:, 0] = "fbf"
th = np.array([[0.3, 0.2, 0.18]] * 5) + np.linspace(0, 0.04, 5)[:, None]
for grav in (False, True):
    g = grid(nx=3, ny=5, names=names, theta=th, vapour=True, vapour_storage=True, gravity=grav)
    g.bnd["left"] = ("closed",)
    g.bnd["right"] = ("head", lambda y, t: np.full_like(y, -0.8))
    T = np.full((5, 3), 20.0) + np.linspace(0, 10, 5)[:, None]
    u = g.u.copy() + 0.01 * np.random.RandomState(1).randn(*g.u.shape)
    theta_n = g.theta.copy(); _, _, _, m_n, _ = g._fields(theta_n, g.u, T)
    vap = np.zeros(g.N)
    R, J, sc = g._newton_system(u, T, m_n, vap, 1.0, 600.0)
    Jn = np.zeros((g.N, g.N)); eps = 1e-6
    for k in range(g.N):
        up = u.copy().ravel(); up[k] += eps
        Rp, _, _ = g._newton_system(up.reshape(u.shape), T, m_n, vap, 1.0, 600.0, jac=False)
        um = u.copy().ravel(); um[k] -= eps
        Rm, _, _ = g._newton_system(um.reshape(u.shape), T, m_n, vap, 1.0, 600.0, jac=False)
        Jn[:, k] = (Rp - Rm) / (2 * eps)
    Ja = J.toarray()
    err = np.abs(Ja - Jn); rel = err.max() / np.abs(Jn).max()
    i, j = np.unravel_index(np.argmax(err), err.shape)
    print("gravity", grav, "max rel err %.2e" % rel, "worst (row,col)", (i, j), "analytic %.3e numeric %.3e" % (Ja[i, j], Jn[i, j]))
    print("  diag rel err max %.2e   offdiag rel err max %.2e" % (np.abs(np.diag(Ja - Jn)).max() / np.abs(np.diag(Jn)).max(),
                                                             (np.abs(Ja - Jn) - np.diag(np.abs(np.diag(Ja - Jn)))).max() / np.abs(Jn).max()))
