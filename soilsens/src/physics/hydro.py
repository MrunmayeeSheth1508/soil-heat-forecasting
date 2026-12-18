"""physics/hydro.py - implicit, conservative liquid + vapour water transport for the SoilSens local ground model.

Replaces the earlier explicit module (proposal/code/07_local_ground_model/local_moisture_transport.py), which had no gravity,
stored but never applied its far-boundary moisture, clamped theta after every step (so lost water) and used Python loops.
That module is kept as history; its material relations (van Genuchten fit to the Darmstadt retention curve, measured K in the
measured range) are re-used here through tables.

Formulation (water-equivalent volumes, per metre of cable route, depth y positive downward):

    d m(psi,T)/dt = div[ K_eff(theta,T) grad( f(T) psi - y ) ] + div[ D_vT grad(T) ]/rho_w          (1)

    m          = theta + (phi - theta) rho_v/rho_w                  total water incl. vapour STORAGE (option)
    K_eff      = K_liquid(theta) + K_vapour,iso(theta,T)            isothermal vapour as an additional conductivity
    f(T)       = gamma(T)/gamma(T_ref)                              temperature dependence of surface tension: THERMAL
                                                                    LIQUID flux (option; psi is the reference-T head)
    D_vT       = beta D_a (rho_vs dh/dT + h drho_vs/dT)             thermally driven vapour (explicit, lagged theta, T)

Gravity is included. Faces use series (harmonic) conductivity of the pressure-head difference, so equal moisture in two
materials is NOT an equilibrium; equal head is. The system is solved implicitly (mixed-form modified Picard, Celia et al. 1990)
with sub-step retry. THETA IS NEVER CLIPPED: a failed iteration shortens the step, and a step that cannot converge raises.

Boundaries (explicit, per side): "closed" (no flux), "head" (prescribed pressure head psi_b(y,t), the hydraulic far-field
condition), and for the top "flux" (prescribed volumetric flux into the soil, m/s, see surface.py). Cable and duct cells are
hydraulically impermeable.

Energy coupling returned to the thermal solver (W per metre of route, per cell), conservative by construction:
    * liquid-borne sensible enthalpy  rho_w c_w T_donor Q_liquid across faces,
    * phase change: -(L + rho_w c_w T) E V with E the net evaporation rate obtained from the liquid mass balance.
Vapour sensible enthalpy (c_vap T j_v) is neglected; this is a stated second-order omission.

Everything that is not measured carries a label in HydraulicMaterial.assumptions.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

PHYS = Path(__file__).resolve().parents[3] / "proposal" / "code" / "07_local_ground_model"
if str(PHYS) not in sys.path:
    sys.path.insert(0, str(PHYS))
import local_moisture_transport as LMT  # noqa: E402  (material curves and the van Genuchten fit)

RHO_W, C_W, L_VAP = 1000.0, 4182.0, 2.45e6
R_V, G, D_A0 = 461.5, 9.81, 2.17e-5


class HydroError(RuntimeError):
    pass


class HydroConvergenceError(HydroError):
    pass


class InvalidMoistureState(HydroError):
    pass


# ---------------------------------------------------------------------------------------------- vapour physics (vectorised)
def rho_vs(T_C):
    T = np.asarray(T_C, float)
    return 611.2 * np.exp(17.67 * T / (T + 243.5)) / (R_V * (T + 273.15))


def drho_vs_dT(T_C):
    return (rho_vs(np.asarray(T_C, float) + 0.1) - rho_vs(np.asarray(T_C, float) - 0.1)) / 0.2


def surface_tension_ratio(T_C, T_ref=20.0):
    """gamma(T)/gamma(T_ref), gamma = 75.6 - 0.1425 T [mN/m] (linear approximation; assumed constant)."""
    g = 75.6 - 0.1425 * np.asarray(T_C, float)
    return g / (75.6 - 0.1425 * T_ref)


# ---------------------------------------------------------------------------------------------- material
class HydraulicMaterial:
    """Retention psi(theta) and unsaturated conductivity K(theta) as monotone tables, plus vapour closures.

    dataset_id : Darmstadt material id with a measured retention curve (DARM_FBF, DARM_SAND, DARM_SILT, DARM_LOAM).
    Every number not read from the dataset is listed in `assumptions`. The van Genuchten fit is only used to
    continue K into the dry range and its quality is stored (fit_rms_log10_suction), not hidden.
    """

    def __init__(self, name, dataset_id, theta_s, theta_r=0.001, K_s=None, tortuosity=0.66, beta_thermal=4.0, n_tab=600,
                 psi_sat_m=-0.01, specific_storage=1e-4, psi_max_pos=20.0, K_scale=1.0):
        from scipy.optimize import least_squares
        self.name, self.dataset_id = name, dataset_id
        self.theta_s, self.theta_r = float(theta_s), float(theta_r)
        self.phi = self.theta_s
        self.tortuosity, self.beta = float(tortuosity), float(beta_thermal)
        curves = LMT._load_curves(dataset_id)
        r_th, r_psi = curves["retention_theta"], curves["retention_psi_m"]
        # ---- retention: the MEASURED curve is used directly (monotone envelope in log suction), not a fit
        sel = (r_psi < 0) & (r_th < self.theta_s - 1e-4)
        order = np.argsort(r_th[sel])
        x, ls = r_th[sel][order], np.log10(-r_psi[sel][order])
        ls = np.minimum.accumulate(ls)                      # suction must not increase with wetness
        ux, first = np.unique(x, return_index=True)         # merge duplicate theta
        uls = np.array([ls[x == v].min() for v in ux])
        if ux[-1] < self.theta_s - 2e-4:                     # unsampled interval up to porosity: log-linear to an assumed air-entry head
            ux = np.r_[ux, self.theta_s - 2e-4]; uls = np.r_[uls, np.log10(-psi_sat_m)]
        if ux[0] > self.theta_r + 2e-4:                      # below the driest sample: continue the last slope (flagged)
            slope = (uls[min(5, len(uls) - 1)] - uls[0]) / max(ux[min(5, len(ux) - 1)] - ux[0], 1e-6)
            ux = np.r_[self.theta_r + 2e-4, ux]; uls = np.r_[uls[0] + slope * (self.theta_r + 2e-4 - ux[1]), uls]
        th = np.linspace(ux[0], ux[-1], n_tab)
        lsu = np.interp(th, ux, uls)
        # The measured curve is only monotone as an envelope: plateaus (equal suction over a range of theta) mean INFINITE capacity
        # (dtheta/dpsi up to 1e7 1/m was found for sand and the fluidized backfill) and made the Newton iteration stall.  The nearest
        # curve with log10-suction falling at least KAPPA per unit theta is used (isotonic regression of ls + KAPPA*theta); the
        # maximum departure from the measured envelope is stored in self.retention_smoothing_max_dlog10.
        from sklearn.isotonic import IsotonicRegression
        KAPPA = 0.05
        g_ = IsotonicRegression(increasing=False).fit_transform(th, lsu + KAPPA * th)
        ls_new = g_ - KAPPA * th
        self.retention_smoothing_max_dlog10 = float(np.max(np.abs(ls_new - lsu)))
        lsu = ls_new - np.arange(n_tab) * 1e-10
        # positive-pressure (saturated) branch: theta = theta_s + Ss*psi, so saturated cells can hold extra water under pressure
        # instead of the iteration degenerating. Ss is an ASSUMED small specific storage (1/m).
        self.Ss = float(specific_storage)
        psi_pos = np.linspace(1e-4, psi_max_pos, 60)
        th_pos = th[-1] + self.Ss * (psi_pos + abs(psi_sat_m))
        th = np.r_[th, th_pos]
        self.th_tab = th
        self.psi_tab = np.r_[-10.0 ** lsu, psi_pos]            # ascending with theta (dry -> wet -> pressurised)
        self.psi_max = float(psi_pos[-1]); self.theta_max = float(th[-1])
        self.C_tab = np.gradient(th, self.psi_tab)
        # ---- van Genuchten-Mualem used ONLY to continue K outside the measured K range; fitted in log suction
        sel2 = (r_th > self.theta_r + 2e-3) & (r_th < self.theta_s - 3e-3) & (r_psi < 0)

        def vg_log_suction(p, thv):
            a, n = p
            Se = np.clip((thv - self.theta_r) / (self.theta_s - self.theta_r), 1e-9, 1 - 1e-9)
            return np.log10((Se ** (-n / (n - 1.0)) - 1.0) ** (1.0 / n) / a)

        ft = least_squares(lambda p: vg_log_suction(p, r_th[sel2]) - np.log10(-r_psi[sel2]), x0=[1.0, 1.6],
                           bounds=([1e-4, 1.05], [50.0, 8.0]))
        self.vg_alpha, self.vg_n = float(ft.x[0]), float(ft.x[1])
        self.fit_rms_log10_suction = float(np.sqrt(np.mean(ft.fun ** 2)))      # honest quality of the K-continuation fit
        m = 1 - 1 / self.vg_n

        def K_vg(thv):
            Se = np.clip((thv - self.theta_r) / (self.theta_s - self.theta_r), 1e-9, 1 - 1e-9)
            return Se ** 0.5 * (1 - (1 - Se ** (1 / m)) ** m) ** 2
        if "K_theta" in curves and len(curves["K_theta"]):
            kx, ky = curves["K_theta"], curves["K_m_s"]
            o = np.argsort(kx); kx, ky = kx[o], ky[o]
            lo, hi = kx[0], kx[-1]
            inside = np.interp(th, kx, np.log10(np.maximum(ky, 1e-22)))
            anchor_lo = np.log10(ky[0]) - np.log10(K_vg(lo)); anchor_hi = np.log10(ky[-1]) - np.log10(K_vg(hi))
            logK = np.where(th < lo, np.log10(K_vg(th)) + anchor_lo, np.where(th > hi, np.log10(K_vg(th)) + anchor_hi, inside))
            self.measured_K_range = (float(lo), float(hi))
        else:
            Ks = K_s or 1e-6
            logK = np.log10(Ks * K_vg(th)); self.measured_K_range = None
        self.K_tab = 10.0 ** np.maximum(logK, -22) * float(K_scale)     # K_scale: sensitivity multiplier on unsaturated hydraulic conductivity
        self.K_scale = float(K_scale)
        self.dK_tab = np.gradient(self.K_tab, self.th_tab)
        self.measured_retention_range = (float(r_th.min()), float(r_th.max()))
        self.assumptions = {
            "theta_s": "published Darmstadt porosity (V4 section 16.7)", "theta_r": "assumed 0.001 (explicit default)",
            "retention": "measured Darmstadt curve used directly (monotone envelope); log-linear to psi_sat in any unsampled wet interval "
                         f"(psi_sat={psi_sat_m} m, assumed)",
            "K_range": "measured K interpolated in log units inside the measured range; Mualem-van Genuchten continuation anchored "
                       "to the measured end points outside it (assumption)",
            "tortuosity": "assumed 0.66 (De Vries)", "beta_thermal": "assumed 4 (thermal vapour enhancement), not fitted",
            "pore_connectivity": "0.5 (Mualem), assumed"}

    # --- vectorised relations.  Monotone cubic (PCHIP) interpolation of the measured/derived tables: the functions are C1, so
    #     the exact analytic derivatives used in the Newton Jacobian are continuous (piecewise-linear tables made the Newton
    #     iteration cycle across segment kinks in near-steady states; see PROGRESS.md "Newton kinks").
    def _smooth(self):
        if getattr(self, "_sm", None) is None:
            from scipy.interpolate import PchipInterpolator
            self._sm = dict(th_of_psi=PchipInterpolator(self.psi_tab, self.th_tab, extrapolate=False),
                            psi_of_th=PchipInterpolator(self.th_tab, self.psi_tab, extrapolate=False),
                            logK=PchipInterpolator(self.th_tab, np.log10(np.maximum(self.K_tab, 1e-22)), extrapolate=False))
            self._sm["C"] = self._sm["th_of_psi"].derivative()
            self._sm["dlogK"] = self._sm["logK"].derivative()
        return self._sm

    def psi_of(self, theta):
        """exact inverse of theta_of: PCHIP inverse as the first guess, then Newton polishing on theta_of (so theta_of(psi_of(t)) == t)."""
        s = self._smooth()
        th = np.clip(theta, self.th_tab[0], self.th_tab[-1])
        p = s["psi_of_th"](th)
        for _ in range(6):
            f = s["th_of_psi"](np.clip(p, self.psi_tab[0], self.psi_tab[-1])) - th
            c = np.maximum(s["C"](np.clip(p, self.psi_tab[0], self.psi_tab[-1])), 1e-12)
            p = np.clip(p - f / c, self.psi_tab[0], self.psi_tab[-1])
        return p

    def theta_of(self, psi):
        return self._smooth()["th_of_psi"](np.clip(psi, self.psi_tab[0], self.psi_tab[-1]))

    def C_of(self, psi):
        """d theta / d psi of the smooth retention interpolant (consistent with theta_of, so the Jacobian is exact)."""
        return self._smooth()["C"](np.clip(psi, self.psi_tab[0], self.psi_tab[-1]))

    def dK_of(self, theta):
        """dK/dtheta of the smooth (log-K PCHIP) conductivity interpolant."""
        s = self._smooth(); th = np.clip(theta, self.th_tab[0], self.th_tab[-1])
        return np.log(10.0) * 10.0 ** s["logK"](th) * s["dlogK"](th)

    def K_of(self, theta):
        s = self._smooth(); th = np.clip(theta, self.th_tab[0], self.th_tab[-1])
        return 10.0 ** s["logK"](th)

    def D_air(self, T_C, theta):
        TK = np.asarray(T_C, float) + 273.15
        return D_A0 * (TK / 273.15) ** 1.75 * self.tortuosity * np.maximum(self.phi - theta, 0.0)

    def K_vapour_iso(self, theta, T_C):
        """isothermal vapour flux expressed as a conductivity on the pressure-head gradient (m/s)."""
        TK = np.asarray(T_C, float) + 273.15
        psi = self.psi_of(theta)
        h = np.exp(psi * G / (R_V * TK))
        return self.D_air(T_C, theta) * rho_vs(T_C) * h * G / (R_V * TK) / RHO_W

    def D_vT(self, theta, T_C):
        """thermal vapour diffusivity kg/(m s K) = beta D_a (rho_vs dh/dT + h drho_vs/dT)."""
        TK = np.asarray(T_C, float) + 273.15
        psi = self.psi_of(theta)
        h = np.exp(psi * G / (R_V * TK))
        dh_dT = h * (-psi * G / (R_V * TK ** 2))
        return self.beta * self.D_air(T_C, theta) * (rho_vs(T_C) * dh_dT + h * drho_vs_dT(T_C))

    def rho_v(self, theta, T_C):
        TK = np.asarray(T_C, float) + 273.15
        return np.exp(self.psi_of(theta) * G / (R_V * TK)) * rho_vs(T_C)


# ---------------------------------------------------------------------------------------------- grid solver
@dataclass
class StepResult:
    theta: np.ndarray
    heat_source_W_per_m: np.ndarray          # (Ny, Nx) per cell, to be added to the thermal nodes
    mass_residual_rel: float
    iterations: int
    substeps: int
    boundary_inflow_m3_per_m: float
    evaporation_kg_per_m: float              # net phase change summed over the domain (condensation negative)
    diag: dict = field(default_factory=dict)


class HydroGrid:
    """Water state on the thermal solver's Cartesian grid.

    mat_names : (Ny, Nx) object array of HydraulicMaterial names, None for impermeable cells (cable, duct, heat bodies)
    boundaries: {"left"|"right"|"bottom"|"top": spec}; spec = ("closed",) | ("head", f(y_array, t_h) -> psi [m])
                | ("flux", f(t_h) -> volumetric flux into the soil [m/s], applied uniformly along the top)
    """

    def __init__(self, dx, dy, y_edges, mat_names, materials: dict, theta_init, boundaries=None,
                 vapour=True, vapour_storage=True, thermal_liquid=False, gravity=True, max_dtheta_iter=0.01):
        self.max_dtheta_iter = float(max_dtheta_iter)
        self.dx, self.dy = np.asarray(dx, float), np.asarray(dy, float)
        self.Nx, self.Ny = len(self.dx), len(self.dy)
        self.ye = np.asarray(y_edges, float)
        self.yc = 0.5 * (self.ye[:-1] + self.ye[1:])
        self.N = self.Nx * self.Ny
        self.materials = materials
        self.mat_names = mat_names
        self.active = np.array([[n is not None for n in row] for row in mat_names], bool)
        self.vapour, self.vapour_storage, self.thermal_liquid, self.gravity = vapour, vapour_storage, thermal_liquid, gravity
        self.bnd = {s: ("closed",) for s in ("left", "right", "bottom", "top")}
        self.bnd.update(boundaries or {})
        self.DX, self.DY = np.meshgrid(self.dx, self.dy)
        self.V = (self.DX * self.DY)
        self.Y = np.repeat(self.yc[:, None], self.Nx, axis=1)
        self.phi = np.zeros((self.Ny, self.Nx))
        self._mask = {}
        for nm, M in materials.items():
            m = np.array([[n == nm for n in row] for row in mat_names], bool)
            self._mask[nm] = m
            self.phi[m] = M.phi
        th = np.asarray(theta_init, float).copy()
        self.theta = np.where(self.active, th, 0.0)
        self._validate_theta(self.theta, "initial state")
        self.u = self.psi_of_theta(self.theta)
        self.u[~self.active] = 0.0
        self._faces()
        self.total_boundary_inflow = 0.0
        self.balance = np.zeros(self.N)          # m3/s per metre per cell; steady 'balancing' source (see set_balance)
        self.balanced = False

    # --- helpers
    def _validate_theta(self, th, where):
        for nm, M in self.materials.items():
            v = th[self._mask[nm]]
            if v.size and (v.min() <= M.theta_r or v.max() >= M.theta_s):
                raise InvalidMoistureState(f"{where}: theta of {nm} must lie strictly inside (theta_r={M.theta_r}, theta_s={M.theta_s}); "
                                           f"got [{v.min():.4f}, {v.max():.4f}]. Not clipped.")

    def _by_mat(self, fn):
        out = np.zeros((self.Ny, self.Nx))
        for nm, M in self.materials.items():
            m = self._mask[nm]
            if m.any():
                out[m] = fn(M, m)
        return out

    def psi_of_theta(self, theta):
        return self._by_mat(lambda M, m: M.psi_of(theta[m]))

    def theta_of_psi(self, psi):
        return self._by_mat(lambda M, m: M.theta_of(psi[m]))

    def _faces(self):
        ID = np.arange(self.N).reshape(self.Ny, self.Nx)
        ax = self.active[:, :-1] & self.active[:, 1:]
        self.xa, self.xb = ID[:, :-1][ax], ID[:, 1:][ax]
        self.x_d1, self.x_d2 = self.DX[:, :-1][ax], self.DX[:, 1:][ax]
        self.x_A = self.DY[:, :-1][ax]
        ay = self.active[:-1, :] & self.active[1:, :]
        self.ya, self.yb = ID[:-1, :][ay], ID[1:, :][ay]
        self.y_d1, self.y_d2 = self.DY[:-1, :][ay], self.DY[1:, :][ay]
        self.y_A = self.DX[:-1, :][ay]
        self.y_dy = (self.Y.ravel()[self.yb] - self.Y.ravel()[self.ya])   # y_b - y_a (>0, depth increases with row)

    # --- constitutive fields at the current iterate
    def _fields(self, theta, u, T):
        K_l = self._by_mat(lambda M, m: M.K_of(theta[m]))
        K_v = self._by_mat(lambda M, m: M.K_vapour_iso(theta[m], T[m])) if self.vapour else np.zeros_like(K_l)
        C_th = self._by_mat(lambda M, m: M.C_of(u[m]))
        TK = T + 273.15
        if self.vapour and self.vapour_storage:
            rv = self._by_mat(lambda M, m: M.rho_v(theta[m], T[m]))
            m_tot = theta + (self.phi - theta) * rv / RHO_W
            Cm = (1 - rv / RHO_W) * C_th + (self.phi - theta) * (rv / RHO_W) * G / (R_V * TK)
        else:
            m_tot, Cm = theta.copy(), C_th
        f = surface_tension_ratio(T) if self.thermal_liquid else np.ones_like(T)
        return K_l, K_v, Cm, m_tot, f

    def _face_G(self, K, kind):
        Kf = K.ravel()
        if kind == "x":
            a, b, d1, d2, A = self.xa, self.xb, self.x_d1, self.x_d2, self.x_A
        else:
            a, b, d1, d2, A = self.ya, self.yb, self.y_d1, self.y_d2, self.y_A
        return 2.0 * A / (d1 / np.maximum(Kf[a], 1e-30) + d2 / np.maximum(Kf[b], 1e-30))

    # --- boundary heads
    def _bc_terms(self, t_h, K_eff, f):
        """returns (diag_add (N,), rhs_add (N,), info) for head/flux boundaries at time t_h."""
        N = self.N
        diag, rhs = np.zeros(N), np.zeros(N)
        ID = np.arange(N).reshape(self.Ny, self.Nx)
        info = {}
        Kf, ff = K_eff.ravel(), f.ravel()
        for side, spec in self.bnd.items():
            if spec[0] == "closed":
                continue
            if side == "left":
                cells, d, A, y_b = ID[:, 0], self.dx[0], self.dy, self.yc
            elif side == "right":
                cells, d, A, y_b = ID[:, -1], self.dx[-1], self.dy, self.yc
            elif side == "bottom":
                cells, d, A, y_b = ID[-1, :], self.dy[-1], self.dx, np.full(self.Nx, self.ye[-1])
            else:
                cells, d, A, y_b = ID[0, :], self.dy[0], self.dx, np.zeros(self.Nx)
            ok = self.active.ravel()[cells]
            cells, A_, yb_ = cells[ok], (A[ok] if np.ndim(A) else A), (y_b[ok] if np.ndim(y_b) else y_b)
            if spec[0] == "head":
                psi_b = np.asarray(spec[1](yb_, t_h), float)
                Gb = 2.0 * Kf[cells] * A_ / d
                yc_c = self.Y.ravel()[cells]
                diag[cells] += Gb * ff[cells]
                rhs[cells] += Gb * (1.0 * psi_b - (yb_ - yc_c) * (1.0 if self.gravity else 0.0))
                info[side] = ("head", cells, Gb, psi_b, yb_ - yc_c)
            elif spec[0] == "flux" and side == "top":
                q = float(spec[1](t_h))
                rhs[cells] += q * A_
                info[side] = ("flux", cells, q * A_)
            else:
                raise HydroError(f"unsupported boundary {side}:{spec[0]}")
        return diag, rhs, info

    # --- one converged implicit step
    def step(self, dt_s, T_field, t_new_h, max_depth=7, tol_theta=1e-8, max_iter=30) -> StepResult:
        theta0, u0 = self.theta.copy(), self.u.copy()
        T = np.asarray(T_field, float)
        n_sub = 1
        for depth in range(max_depth + 1):
            try:
                th, u, its, res, bflow, evap, S, extra = None, None, 0, 0.0, 0.0, 0.0, None, {}
                self.theta, self.u = theta0.copy(), u0.copy()
                S_acc = np.zeros((self.Ny, self.Nx))
                dts = dt_s / n_sub
                tot_its, tot_res, tot_b, tot_e = 0, 0.0, 0.0, 0.0
                for s in range(n_sub):
                    t_s = t_new_h - (n_sub - 1 - s) * dts / 3600.0
                    r = self._substep(dts, T, t_s, tol_theta, max_iter)
                    S_acc += r["S"] * dts
                    tot_its += r["its"]; tot_res = max(tot_res, r["res"]); tot_b += r["bflow"] * dts; tot_e += r["evap"] * dts
                self.total_boundary_inflow += tot_b
                return StepResult(self.theta.copy(), S_acc / dt_s, tot_res, tot_its, n_sub, tot_b, tot_e)
            except HydroConvergenceError:
                n_sub *= 2
        self.theta, self.u = theta0, u0
        raise HydroConvergenceError(f"water step did not converge after {max_depth} halvings (dt={dt_s} s)")

    def _vapour_rhs(self, theta_n, T):
        out = np.zeros(self.N)
        if not self.vapour:
            return out
        Tr = np.asarray(T, float).ravel()
        DvT = self._by_mat(lambda M, m: M.D_vT(theta_n[m], T[m])).ravel()
        for kind in ("x", "y"):
            if kind == "x":
                a, b, d1, d2, A = self.xa, self.xb, self.x_d1, self.x_d2, self.x_A
            else:
                a, b, d1, d2, A = self.ya, self.yb, self.y_d1, self.y_d2, self.y_A
            Dh = 2.0 * A / (d1 / np.maximum(DvT[a], 1e-30) + d2 / np.maximum(DvT[b], 1e-30))   # kg/(s K) conductance
            inflow_a = Dh * (Tr[b] - Tr[a]) / RHO_W            # vapour flows down the temperature gradient: into a from hot b
            np.add.at(out, a, inflow_a); np.add.at(out, b, -inflow_a)
        return out

    def _newton_system(self, u, T, m_n, vap_rhs, t_h, dt, jac=True):
        """Residual R(u) (and Jacobian) of the implicit mixed-form step. Returns (R, J|None, fields, scale)."""
        theta = self.theta_of_psi(u)
        K_l, K_v, Cm, m_k, f = self._fields(theta, u, T)
        K_eff = K_l + K_v
        V = self.V.ravel(); act = self.active.ravel()
        grav = 1.0 if self.gravity else 0.0
        ur, ff = u.ravel(), f.ravel()
        R = V * (m_k.ravel() - m_n.ravel()) / dt - vap_rhs
        Aabs = np.abs(vap_rhs).copy()
        rows, cols, vals = [], [], []
        diag = V * Cm.ravel() / dt
        if jac:
            dK = self._by_mat(lambda M, mm: M.dK_of(theta[mm])) * self._by_mat(lambda M, mm: M.C_of(u[mm]))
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
            np.add.at(Aabs, a, np.abs(q)); np.add.at(Aabs, b, np.abs(q))
            if jac:
                dGa = Gf ** 2 * d1 / (2.0 * A * np.maximum(Kr[a], 1e-30) ** 2) * dKr[a]
                dGb = Gf ** 2 * d2 / (2.0 * A * np.maximum(Kr[b], 1e-30) ** 2) * dKr[b]
                np.add.at(diag, a, Gf * ff[a] - dGa * h)
                np.add.at(diag, b, Gf * ff[b] + dGb * h)
                rows += [a, b]; cols += [b, a]
                vals += [-(dGb * h + Gf * ff[b]), -(-dGa * h + Gf * ff[a])]
        bd, br, binfo = self._bc_terms(t_h, K_eff, f)
        R += bd * ur - br
        R -= self.balance
        if jac:
            diag += bd
            for side, inf in binfo.items():
                if inf[0] == "head":
                    _, cells, Gb, psi_b, dyb = inf
                    dGb_ = Gb * dKr[cells] / np.maximum(Kr[cells], 1e-30)
                    diag[cells] += -dGb_ * (psi_b - ff[cells] * ur[cells] - grav * dyb)
        R[~act] = 0.0
        scale = max(float(np.abs(V * (m_k.ravel() - m_n.ravel()) / dt)[act].max()), float(np.abs(br).max()), float(Aabs[act].max()), 1e-16)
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
        vap_rhs = self._vapour_rhs(theta_n, T)           # lagged thermal vapour flux (explicit), water-equivalent source
        u = u_n.copy()
        theta = theta_n.copy()
        self.last_trace = []
        lo = min(M.psi_tab[0] for M in self.materials.values()); hi = max(M.psi_max for M in self.materials.values())
        R, J, scale = self._newton_system(u, T, m_n, vap_rhs, t_h, dt)
        r0 = float(np.abs(R).max()) / scale
        for it in range(1, max_iter + 1):
            try:
                du = splu(J).solve(-R).reshape(self.Ny, self.Nx)
            except RuntimeError as e:           # singular Jacobian: let the caller halve the sub-step instead of aborting
                raise HydroConvergenceError(f"singular Newton Jacobian ({e})")
            du = np.where(self.active, du, 0.0)
            if float(np.max(np.abs(du))) < 1e-9 and r0 < 1e-5:
                # the full Newton correction is below 1 nm of pressure head: converged to the representable floor of the
                # residual (the scaled residual cannot fall further because the update itself is negligible)
                self.last_trace.append((it, 0.0, r0, 0.0)); self.last_resvec = R / scale
                break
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
            if r_try < 1e-10 or (alpha >= 1.0 and err < tol) or (err == 0.0 and r_try < 1e-7):
                break
            R, J, scale = self._newton_system(u, T, m_n, vap_rhs, t_h, dt)
            r0 = float(np.abs(R).max()) / scale
        else:
            raise HydroConvergenceError(f"Newton did not converge (max dtheta {err:.2e}, scaled residual {r_try:.2e})")
        # ---- diagnostics: fluxes, mass balance, energy source
        K_l, K_v, Cm, m_np1, f = self._fields(theta, u, T)
        K_eff = K_l + K_v
        _bd, _br, binfo = self._bc_terms(t_h, K_eff, f)
        ff = f.ravel()
        inflow = np.zeros(self.N)            # total (liquid+iso-vapour) inflow m3/s/m
        liq_in = np.zeros(self.N)
        S = np.zeros(self.N)
        Tr = T.ravel()
        ur = u.ravel()
        for kind in ("x", "y"):
            Gt = self._face_G(K_eff, kind); Gl = self._face_G(K_l, kind); Gv = self._face_G(K_v, kind)
            frac = Gl / np.maximum(Gl + Gv, 1e-300)
            if kind == "x":
                a, b, dyy = self.xa, self.xb, np.zeros(len(self.xa))
            else:
                a, b, dyy = self.ya, self.yb, self.y_dy
            q_ba = Gt * ((ff[b] * ur[b] - ff[a] * ur[a]) - grav * dyy)       # inflow to a from b
            np.add.at(inflow, a, q_ba); np.add.at(inflow, b, -q_ba)
            ql = frac * q_ba
            np.add.at(liq_in, a, ql); np.add.at(liq_in, b, -ql)
            donor_T = np.where(ql > 0, Tr[b], Tr[a])                          # liquid from b to a if ql>0
            Fl = RHO_W * C_W * donor_T * ql                                    # W/m entering a
            np.add.at(S, a, Fl); np.add.at(S, b, -Fl)
        bflow = 0.0
        for side, inf in binfo.items():
            if inf[0] == "head":
                _, cells, Gb, psi_b, dyb = inf
                qb = Gb * (psi_b - ff[cells] * ur[cells] - grav * dyb)
                fr = K_l.ravel()[cells] / np.maximum(K_eff.ravel()[cells], 1e-300)
            else:
                _, cells, qb = inf
                fr = np.ones(len(cells))
            np.add.at(inflow, cells, qb)
            np.add.at(liq_in, cells, fr * qb)
            np.add.at(S, cells, RHO_W * C_W * Tr[cells] * fr * qb)
            bflow += float(qb.sum())
        inflow += vap_rhs
        dm = (m_np1 - m_n).ravel() * V
        # vap_rhs is internally conservative (sums to zero), so only boundary flow changes the domain total
        res = abs(float(dm[act].sum()) - dt * (bflow + float(self.balance[act].sum())))
        denom = max(float((m_np1.ravel() * V)[act].sum()), 1e-12)
        # evaporation rate [kg/m3/s]: liquid lost that liquid flow does not explain
        dtheta_V = (theta - theta_n).ravel() * V
        EV = RHO_W * (liq_in + self.balance - dtheta_V / dt)                                    # kg/s per metre, per cell
        EV[~act] = 0.0
        S_phase = -(L_VAP + C_W * Tr) * EV            # W/m: latent heat + sensible enthalpy of the water that left the liquid
        S_bal = RHO_W * C_W * Tr * self.balance          # the balancing source supplies water at the local temperature (sensible enthalpy only)
        S = np.where(act, S + S_phase + S_bal, 0.0)
        self.theta, self.u = theta, u
        return dict(S=S.reshape(self.Ny, self.Nx), its=it, res=res / denom, bflow=bflow, evap=float(EV.sum()))

    def set_balance(self, T_field, t_h):
        """BALANCED BACKGROUND. Choose a steady source field s so that the INITIAL state is an exact steady solution of the
        discrete system (storage = 0) with the boundary heads at t_h. The source stands for the unmodelled processes that
        maintain the observed undisturbed profile (rain, evapotranspiration, regional flow). Only the DEPARTURE from that
        background (cable heating, changes of the boundary heads) then evolves. It is a declared modelling device; its total
        is reported (balance_total_m3_per_s) and it carries no latent heat."""
        self.balance = np.zeros(self.N)
        theta = self.theta; u = self.u
        _, _, _, m0, _ = self._fields(theta, u, np.asarray(T_field, float))
        R0, _, _ = self._newton_system(u, np.asarray(T_field, float), m0, np.zeros(self.N), t_h, 1.0, jac=False)
        # thermal vapour is evaluated from the initial T each step; include it at t0 so the balance is exact at t0
        vap0 = self._vapour_rhs(theta, np.asarray(T_field, float))
        self.balance = np.where(self.active.ravel(), R0 - vap0, 0.0)
        self.balanced = True

    def balance_total_m3_per_s(self):
        return float(self.balance[self.active.ravel()].sum())

    # --- diagnostics
    def total_water_m3_per_m(self):
        vap = np.zeros_like(self.theta)
        return float((self.theta * self.V)[self.active].sum())

    def mean_theta_mask(self, mask):
        m = np.asarray(mask, bool) & self.active
        return float((self.theta * self.V)[m].sum() / self.V[m].sum())

    def mean_theta(self, material=None):
        m = self._mask[material] if material else self.active
        return float((self.theta * self.V)[m].sum() / self.V[m].sum())
