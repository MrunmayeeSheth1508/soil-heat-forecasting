"""one-off patch: replace the Picard iteration in HydroGrid._substep by Newton with analytic Jacobian + backtracking."""
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "src" / "physics" / "hydro.py"
s = P.read_text(encoding="utf-8").replace("\r\n", "\n")
a = s.index("    def _substep(self, dt, T, t_h, tol, max_iter):")
b = s.index("        # ---- diagnostics: fluxes, mass balance, energy source")
new = '''    def _newton_system(self, u, T, m_n, vap_rhs, t_h, dt, jac=True):
        """Residual R(u) (and Jacobian) of the implicit mixed-form step. Returns (R, J|None, fields, scale)."""
        theta = self.theta_of_psi(u)
        K_l, K_v, Cm, m_k, f = self._fields(theta, u, T)
        K_eff = K_l + K_v
        V = self.V.ravel(); act = self.active.ravel()
        grav = 1.0 if self.gravity else 0.0
        ur, ff = u.ravel(), f.ravel()
        R = V * (m_k.ravel() - m_n.ravel()) / dt - vap_rhs
        rows, cols, vals = [], [], []
        diag = V * Cm.ravel() / dt
        if jac:
            dK = self._by_mat(lambda M, mm: np.interp(theta[mm], M.th_tab, M.dK_tab)) * self._by_mat(lambda M, mm: M.C_of(u[mm]))
            dKr = dK.ravel()
        Kr = K_eff.ravel()
        for kind in ("x", "y"):
            Gf = self._face_G(K_eff, kind)
            if kind == "x":
                a, b, d1, d2, A, dyy = self.xa, self.xb, self.x_d1, self.x_d2, self.x_A, np.zeros(len(self.xa))
            else:
                a, b, d1, d2, A, dyy = self.ya, self.yb, self.y_d1, self.y_d2, self.y_A, self.y_dy
            h = (ff[b] * ur[b] - ff[a] * ur[a]) - grav * dyy
            q = Gf * h                                           # inflow to a from b
            np.add.at(R, a, -q); np.add.at(R, b, q)
            if jac:
                dGa = Gf ** 2 * d1 / (2.0 * A * np.maximum(Kr[a], 1e-30) ** 2) * dKr[a]
                dGb = Gf ** 2 * d2 / (2.0 * A * np.maximum(Kr[b], 1e-30) ** 2) * dKr[b]
                np.add.at(diag, a, Gf * ff[a] - dGa * h)
                np.add.at(diag, b, Gf * ff[b] + dGb * h)
                rows += [a, b]; cols += [b, a]
                vals += [-(dGb * h + Gf * ff[b]), -(-dGa * h + Gf * ff[a])]
        bd, br, binfo = self._bc_terms(t_h, K_eff, f)
        R += bd * ur - br
        if jac:
            diag += bd
            for side, inf in binfo.items():
                if inf[0] == "head":
                    _, cells, Gb, psi_b, dyb = inf
                    dGb_ = Gb * dKr[cells] / np.maximum(Kr[cells], 1e-30)
                    diag[cells] += -dGb_ * (psi_b - ff[cells] * ur[cells] - grav * dyb)
        R[~act] = 0.0
        scale = max(float(np.abs(V * (m_k.ravel() - m_n.ravel()) / dt)[act].max()), float(np.abs(br).max()), 1e-18)
        J = None
        if jac:
            diag = np.where(act, diag, 1.0)
            rows.append(np.arange(self.N)); cols.append(np.arange(self.N)); vals.append(diag)
            J = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(self.N, self.N)).tocsc()
        return R, J, scale

    def _substep(self, dt, T, t_h, tol, max_iter):
        theta_n, u_n = self.theta.copy(), self.u.copy()
        _, _, _, m_n, _ = self._fields(theta_n, u_n, T)
        act = self.active.ravel()
        V = self.V.ravel()
        Tr = T.ravel()
        grav = 1.0 if self.gravity else 0.0
        # lagged thermal vapour flux (explicit): divergence as a water-equivalent source
        vap_rhs = np.zeros(self.N)
        if self.vapour:
            DvT = self._by_mat(lambda M, m: M.D_vT(theta_n[m], T[m])).ravel()
            for kind in ("x", "y"):
                if kind == "x":
                    a, b, d1, d2, A = self.xa, self.xb, self.x_d1, self.x_d2, self.x_A
                else:
                    a, b, d1, d2, A = self.ya, self.yb, self.y_d1, self.y_d2, self.y_A
                Dh = 2.0 * A / (d1 / np.maximum(DvT[a], 1e-30) + d2 / np.maximum(DvT[b], 1e-30))   # kg/(s K) conductance
                inflow_a = Dh * (Tr[b] - Tr[a]) / RHO_W            # vapour flows down the temperature gradient: into a from hot b
                np.add.at(vap_rhs, a, inflow_a)
                np.add.at(vap_rhs, b, -inflow_a)
        u = u_n.copy()
        theta = theta_n.copy()
        self.last_trace = []
        lo = min(M.psi_tab[0] for M in self.materials.values()); hi = max(M.psi_max for M in self.materials.values())
        R, J, scale = self._newton_system(u, T, m_n, vap_rhs, t_h, dt)
        r0 = float(np.abs(R).max()) / scale
        for it in range(1, max_iter + 1):
            du = splu(J).solve(-R).reshape(self.Ny, self.Nx)
            du = np.where(self.active, du, 0.0)
            alpha, accepted = 1.0, False
            for _bt in range(12):
                u_try = np.clip(u + alpha * du, lo, hi)
                R_try, _, _ = self._newton_system(u_try, T, m_n, vap_rhs, t_h, dt, jac=False)
                r_try = float(np.abs(R_try).max()) / scale
                if r_try < (1.0 - 1e-4 * alpha) * r0 or r_try < 1e-11:
                    accepted = True
                    break
                alpha *= 0.5
            if not accepted:
                u_try = np.clip(u + alpha * du, lo, hi); R_try, _, _ = self._newton_system(u_try, T, m_n, vap_rhs, t_h, dt, jac=False)
                r_try = float(np.abs(R_try).max()) / scale
            theta_try = self.theta_of_psi(u_try)
            err = float(np.max(np.abs(theta_try - theta)[self.active]))
            u, theta = u_try, theta_try
            self.last_trace.append((it, err, r_try, alpha))
            self.last_resvec = R_try / scale
            if r_try < 1e-10 or (alpha >= 1.0 and err < tol):
                break
            R, J, scale = self._newton_system(u, T, m_n, vap_rhs, t_h, dt)
            r0 = float(np.abs(R).max()) / scale
        else:
            raise HydroConvergenceError(f"Newton did not converge (max dtheta {err:.2e}, scaled residual {r_try:.2e})")
'''
s = s[:a] + new + s[b:]
P.write_text(s, encoding="utf-8")
print("patched", P)
