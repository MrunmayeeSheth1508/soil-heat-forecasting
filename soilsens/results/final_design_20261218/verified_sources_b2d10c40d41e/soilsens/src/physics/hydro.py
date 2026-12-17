"""physics/hydro.py - implicit, conservative liquid + vapour water transport for the SoilSens local ground model.

Replaces the earlier explicit module (proposal/code/07_local_ground_model/local_moisture_transport.py), which had no gravity,
stored but never applied its far-boundary moisture, clamped theta after every step (so lost water) and used Python loops.
That module is kept as history; its material relations (van Genuchten fit to the Darmstadt retention curve, measured K in the
measured range) are re-used here through tables.

Formulation (water-equivalent volumes per metre of route; depth y positive downward):
    dm/dt = -div(q_l + q_v) + B
    q_l = -K_l grad(f(T) psi - y)
    q_v = -K_v grad(psi) - D_vT grad(T)/rho_w
    m = theta_storage + max(phi-theta_storage,0)*rho_v/rho_w (optional vapour storage)
Faces use separately harmonic phase conductances: phase conversion is assigned to cells,
with each phase flux continuous across its two half-cell resistances. Thermal vapour flux
is lagged. A damped mixed-form Newton solve accepts local/global mass residuals.
Positive-pressure theta is water-equivalent compressible storage, not pore occupancy.

Heat coupling is conservative face transport, liquid rho_w*c_w*T_donor*q_l and vapour
rho_w*h_v(T_donor)*q_v, minus the change in stored vapour enthalpy. h_v uses liquid water
at 0 C as reference. No local phase source is added on top of these face/storage terms.
See soilsens/docs/PHYSICS_CORRECTIONS.md for the state equations and splitting.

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


class HydroWorkLimit(HydroError):
    """Finite computational budget exhausted; no physical infeasibility claim."""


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


# Enthalpy reference: liquid water at 0 C. L_VAP is the latent heat at 20 C.
C_VAP = 1850.0  # J/(kg K), declared constant vapour specific heat approximation
H_VAP_REF = L_VAP + (C_W-C_VAP)*20.0

def vapour_specific_enthalpy(T_C):
    return H_VAP_REF + C_VAP*np.asarray(T_C,float)

# ---------------------------------------------------------------------------------------------- material
class HydraulicMaterial:
    """Retention psi(theta) and unsaturated conductivity K(theta) as monotone tables, plus vapour closures.

    dataset_id : Darmstadt material id with a measured retention curve (DARM_FBF, DARM_SAND, DARM_SILT, DARM_LOAM).
    Every number not read from the dataset is listed in `assumptions`. The van Genuchten fit is only used to
    continue K into the dry range and its quality is stored (fit_rms_log10_suction), not hidden.
    """

    def __init__(self, name, dataset_id, theta_s, theta_r=0.001, K_s=None, tortuosity=0.66, beta_thermal=4.0, n_tab=600,
                 psi_sat_m=-0.01, specific_storage=1e-4, psi_max_pos=20.0, K_scale=1.0, dry_endpoint_head_m=None, liquid_viscosity=False, stefan=False, pressure_Pa=101325., mobility_reference_C=20.):
        from scipy.optimize import least_squares
        self.liquid_viscosity=bool(liquid_viscosity);self.stefan=bool(stefan)
        self.pressure_Pa=float(pressure_Pa);self.mobility_reference_C=float(mobility_reference_C)
        if not np.isfinite(self.pressure_Pa) or self.pressure_Pa<=0.:raise ValueError("Positive gas pressure required")
        if not 0.<=self.mobility_reference_C<=60.:raise ValueError("Invalid hydraulic measurement reference temperature")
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
        if not ft.success or not np.isfinite(ft.x).all() or not np.isfinite(ft.fun).all():
            raise HydroError(f"Hydraulic continuation fit failed for {dataset_id}: {ft.message}")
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
            anchor_lo = np.log10(ky[0]) - np.log10(np.maximum(K_vg(lo),1e-300)); anchor_hi = np.log10(ky[-1]) - np.log10(np.maximum(K_vg(hi),1e-300))
            logK = np.where(th < lo, np.log10(np.maximum(K_vg(th),1e-300)) + anchor_lo, np.where(th > hi, np.log10(np.maximum(K_vg(th),1e-300)) + anchor_hi, inside))
            self.measured_K_range = (float(lo), float(hi))
        else:
            Ks = K_s or 1e-6
            logK = np.log10(Ks * K_vg(th)); self.measured_K_range = None
        self.K_tab = 10.0 ** np.maximum(logK, -22) * float(K_scale)     # K_scale: sensitivity multiplier on unsaturated hydraulic conductivity
        self.K_scale = float(K_scale)
        self.dK_tab = np.gradient(self.K_tab, self.th_tab)
        self.measured_retention_range = (float(r_th.min()), float(r_th.max()))
        # Optional explicitly assumed adsorptive dry tail. Measured/retained
        # nodes and their existing K values are preserved; only the interval
        # below the original numerical endpoint is extended. This is not a PDI
        # fit or an identified dry film conductivity. h0=-1e5 m is the customary
        # oven-dry scale pF=7 (Peters 2013, doi:10.1002/wrcr.20548).
        self.dry_endpoint_head_m = None if dry_endpoint_head_m is None else float(dry_endpoint_head_m)
        if self.dry_endpoint_head_m is not None:
            h0=self.dry_endpoint_head_m
            if not np.isfinite(h0) or h0>=self.psi_tab[0]:
                raise ValueError("Dry endpoint head must be finite and drier than the retained curve")
            dry_theta=np.geomspace(1e-8,self.th_tab[0],80)[:-1]
            log_head=np.log10(-h0)+(np.log10(-self.psi_tab[0])-np.log10(-h0))*dry_theta/self.th_tab[0]
            self.psi_tab=np.r_[-10.**log_head,self.psi_tab]
            self.K_tab=np.r_[np.full(len(dry_theta),self.K_tab[0]),self.K_tab]
            self.th_tab=np.r_[dry_theta,self.th_tab]
            self.C_tab=np.gradient(self.th_tab,self.psi_tab)
            self.dK_tab=np.gradient(self.K_tab,self.th_tab)
        self.assumptions = {
            "theta_s": "published Darmstadt porosity (V4 section 16.7)", "theta_r": "assumed 0.001 (explicit default)",
            "retention": "measured Darmstadt curve used directly (monotone envelope); log-linear to psi_sat in any unsampled wet interval "
                         f"(psi_sat={psi_sat_m} m, assumed)",
            "K_range": "measured K interpolated in log units inside the measured range; Mualem-van Genuchten continuation anchored "
                       "to the measured end points outside it (assumption)",
            "tortuosity": "assumed 0.66 (De Vries)", "beta_thermal": "assumed 4 (thermal vapour enhancement), not fitted",
            "pore_connectivity": "0.5 (Mualem), assumed"}

        if self.liquid_viscosity:self.assumptions["liquid_viscosity"]="Incompressible viscosity-only K(T)/K(Tref), mu=2.414e-5*10**(247.8/(T_C+133.15)); reference="+str(self.mobility_reference_C)+" C"
        if self.stefan:self.assumptions["stefan"]="Stagnant noncondensable air correction p/(p-pv), gas pressure="+str(self.pressure_Pa)+" Pa"
        if self.dry_endpoint_head_m is not None:
            self.assumptions["dry_endpoint"] = f"Unmeasured log-head adsorptive continuation below original endpoint to theta=1e-8 at h={self.dry_endpoint_head_m} m; original capillary K floor retained; not a film-flow fit"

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
        diffusivity=D_A0 * (TK / 273.15) ** 1.75 * self.tortuosity * np.maximum(self.phi - theta, 0.0)
        if self.stefan:
            pv=self.rho_v(theta,T_C)*R_V*TK
            if np.any(pv>=self.pressure_Pa):raise InvalidMoistureState("Vapour pressure reaches prescribed gas pressure")
            diffusivity=diffusivity/(1.-pv/self.pressure_Pa)
        return diffusivity

    def liquid_mobility(self,T_C):
        """Viscosity-only incompressible-water K(T)/K(Tref), not a fitted scale.

        mu=2.414e-5*10**(247.8/(T_C+133.15)) Pa s; constant density
        is retained consistently with the conserved water-equivalent storage.
        """
        if not self.liquid_viscosity:return np.ones_like(np.asarray(T_C,float))
        return 10.**(247.8/(self.mobility_reference_C+133.15)-247.8/(np.asarray(T_C,float)+133.15))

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


class CassSaitoMaterial(HydraulicMaterial):
    """Cass et al. 1984 / Saito et al. 2006 Eq.19; clay is an explicit input.

    doi:10.2136/sssaj1984.03615995004800010005x
    doi:10.2136/vzj2006.0007. No coefficient is fitted to cable temperatures.
    """
    def __init__(self,*args,clay_fraction,**kwargs):
        if not np.isfinite(clay_fraction) or not 0.<clay_fraction<=1.:raise ValueError('Clay mass fraction must lie in (0,1]')
        self.clay_fraction=float(clay_fraction)
        super().__init__(*args,**kwargs)
        self.assumptions['thermal_enhancement']=f'Cass/Saito Eq.19; clay fraction={self.clay_fraction}; supplied scenario/property, not inferred from temperature error'
    def enhancement(self,theta):
        saturation=np.clip(np.asarray(theta,float)/self.phi,0.,1.)
        return 9.5+3*saturation-8.5*np.exp(-((1+2.6/np.sqrt(self.clay_fraction))*saturation)**4)
    def D_vT(self,theta,T_C):
        TK=np.asarray(T_C,float)+273.15;psi=self.psi_of(theta)
        humidity=np.exp(psi*G/(R_V*TK));derivative=humidity*(-psi*G/(R_V*TK**2))
        return self.enhancement(theta)*self.D_air(T_C,theta)*(rho_vs(T_C)*derivative+humidity*drho_vs_dT(T_C))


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
                 vapour=True, vapour_storage=True, thermal_liquid=False, gravity=True, max_dtheta_iter=0.01, thermal_liquid_gain=None, liquid_face="harmonic"):
        if thermal_liquid_gain is not None and (not np.isfinite(thermal_liquid_gain) or thermal_liquid_gain < 0.):
            raise ValueError("Thermal liquid gain must be finite and nonnegative")
        if liquid_face not in ("harmonic","integral"):raise ValueError("Unknown liquid face mobility")
        self.liquid_face=liquid_face
        self.thermal_liquid_gain=thermal_liquid_gain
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
        self.temperature = None

    # --- helpers
    def _validate_theta(self, th, where):
        for nm, M in self.materials.items():
            v = th[self._mask[nm]]
            lower=0.0 if M.dry_endpoint_head_m is not None else M.theta_r
            if v.size and (v.min() <= lower or v.max() >= M.theta_s):
                raise InvalidMoistureState(f"{where}: theta of {nm} must lie strictly inside (lower={lower}, theta_s={M.theta_s}); "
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
        K_l = self._by_mat(lambda M, m: M.K_of(theta[m])*(M.liquid_mobility(T[m]) if M.liquid_viscosity else 1.))
        C_th = self._by_mat(lambda M, m: M.C_of(u[m]))
        TK = T + 273.15
        # u is already the pressure-head iterate and theta=theta_of(u).
        # Reuse it in the Kelvin law instead of numerically inverting theta
        # several times per residual/Jacobian. Equations and custom material
        # overrides are preserved; only redundant inverse work is removed.
        if self.vapour:
            kelvin_density=rho_vs(T)*np.exp(u*G/(R_V*TK))
            def vapour_conductivity(M,m):
                if getattr(M.K_vapour_iso,"__func__",None) is HydraulicMaterial.K_vapour_iso:
                    return M.D_air(T[m],theta[m])*kelvin_density[m]*G/(R_V*TK[m])/RHO_W
                return M.K_vapour_iso(theta[m],T[m])
            K_v=self._by_mat(vapour_conductivity)
        else:
            K_v=np.zeros_like(K_l)
        if self.vapour and self.vapour_storage:
            def vapour_density(M,m):
                if getattr(M.rho_v,"__func__",None) is HydraulicMaterial.rho_v:
                    return kelvin_density[m]
                return M.rho_v(theta[m],T[m])
            rv=self._by_mat(vapour_density)
            air = np.maximum(self.phi-theta,0.)
            m_tot = theta + air*rv/RHO_W
            Cm = (1 - np.where(theta < self.phi, rv/RHO_W, 0.)) * C_th + air * (rv/RHO_W) * G/(R_V*TK)
        else:
            m_tot, Cm = theta.copy(), C_th
        f = surface_tension_ratio(T) if self.thermal_liquid and self.thermal_liquid_gain is None else np.ones_like(T)
        return K_l, K_v, Cm, m_tot, f

    def _liquid_factors(self, T_a, T_b, f_a, f_b):
        """Face integral of grad(h)+h*GwT/gamma25*dgamma/dT*grad(T).

        Saito 2006 Eq10/11; gain 7 is published for sand, not fitted here.
        Head is the reference-temperature retention potential. The cross term
        uses centred face head and the exact quadratic surface-tension change.
        No gain multiplies the ordinary head gradient. Old option is preserved.
        """
        if self.thermal_liquid_gain is None:return f_a,f_b
        def gamma(T):return 75.6-.1425*T-2.38e-4*T*T
        tau=self.thermal_liquid_gain*(gamma(T_b)-gamma(T_a))/gamma(25.)
        if np.any(np.abs(tau)>=2.):
            raise HydroError("Thermal liquid cross gradient requires finer spatial resolution")
        return 1.-tau/2.,1.+tau/2.

    def _face_G(self, K, kind):
        Kf = K.ravel()
        if kind == "x":
            a, b, d1, d2, A = self.xa, self.xb, self.x_d1, self.x_d2, self.x_A
        else:
            a, b, d1, d2, A = self.ya, self.yb, self.y_d1, self.y_d2, self.y_A
        return 2.0 * A / (d1 / np.maximum(Kf[a], 1e-30) + d2 / np.maximum(Kf[b], 1e-30))

    def _liquid_face_coefficients(self, K, u, T, kind, dK=None):
        a,b,d1,d2,A=self._face_geometry(kind)
        Gf=self._face_G(K,kind);kf=K.ravel()
        da=db=None
        if dK is not None:
            dk=dK.ravel()
            da=Gf**2*d1/(2*A*np.maximum(kf[a],1e-30)**2)*dk[a]
            db=Gf**2*d2/(2*A*np.maximum(kf[b],1e-30)**2)*dk[b]
        if self.liquid_face=="harmonic":return Gf,da,db
        from .integral_conductivity import integral_mean
        names=self.mat_names.ravel();ur=u.ravel();tr=T.ravel()
        for name,M in self.materials.items():
            mask=(names[a]==name)&(names[b]==name)
            if not mask.any():continue
            mean,der_a,der_b=integral_mean(M,ur[a[mask]],ur[b[mask]])
            scale=2*A[mask]/(d1[mask]+d2[mask])*M.liquid_mobility((tr[a[mask]]+tr[b[mask]])/2.)
            Gf[mask]=scale*mean
            if dK is not None:da[mask]=scale*der_a;db[mask]=scale*der_b
        # Different-material half-cells retain separate harmonic resistances.
        return Gf,da,db

    # --- boundary heads
    def vapour_water(self, theta, T):
        if not (self.vapour and self.vapour_storage):
            return np.zeros_like(theta)
        rv = self._by_mat(lambda M, m: M.rho_v(theta[m], T[m]))
        return np.maximum(self.phi-theta, 0.)*rv/RHO_W

    def water_content(self, theta, T):
        return theta + self.vapour_water(theta, np.asarray(T, float))

    def vapour_enthalpy(self, theta, T):
        """Stored vapour energy density, referenced to liquid water at 0 C."""
        return RHO_W*self.vapour_water(theta, T)*vapour_specific_enthalpy(T)

    def theta_at_mass(self, mass, T, guess=None):
        """Invert total water at fixed T; bounded iterates, never clipped accepted mass."""
        theta = self.theta.copy() if guess is None else guess.copy()
        for _ in range(24):
            u = self.psi_of_theta(theta)
            C = self._by_mat(lambda M, m: M.C_of(u[m]))
            rv = self._by_mat(lambda M, m: M.rho_v(theta[m], T[m]))/RHO_W
            air = np.maximum(self.phi-theta, 0.)
            slope = 1.-np.where(theta<self.phi, rv, 0.) + air*rv*G/(R_V*(T+273.15))/np.maximum(C, 1e-30)
            error = self.water_content(theta,T)-mass
            if np.max(np.abs(error[self.active])) < 2e-13:
                return theta
            theta -= np.where(self.active, error/np.maximum(slope,1e-12),0.)
            for name,M in self.materials.items():
                mask=self._mask[name]
                if np.any((theta[mask]<M.th_tab[0]) | (theta[mask]>M.theta_max)):
                    raise InvalidMoistureState("Phase equilibrium lies outside the hydraulic support")
        raise HydroConvergenceError("Local phase mass equilibrium did not converge")

    def _phase_coefficients(self, theta, u, T):
        Kl, Kv, Cm, mass, f = self._fields(theta,u,T)
        C = self._by_mat(lambda M,m: M.C_of(u[m]))
        dKl = self._by_mat(lambda M,m: M.dK_of(theta[m])*(M.liquid_mobility(T[m]) if M.liquid_viscosity else 1.))*C
        air = np.maximum(self.phi-theta,0.)
        dKv = np.where(air>0., Kv*(G/(R_V*(T+273.15))-C/np.maximum(air,1e-30)),0.)
        if self.vapour and any(M.stefan for M in self.materials.values()):
            pv=rho_vs(T)*np.exp(u*G/(R_V*(T+273.15)))*R_V*(T+273.15)
            correction=self._by_mat(lambda M,m: pv[m]/(M.pressure_Pa-pv[m])*G/(R_V*(T[m]+273.15)) if M.stefan else np.zeros(np.count_nonzero(m)))
            dKv+=Kv*correction
        return Kl,Kv,Cm,mass,f,dKl,dKv

    def _bc_terms(self, t_h, K_l, f, K_v=None, T=None, u=None):
        """Separate liquid/vapour conductances and explicit boundary enthalpy data.

        A head callback may expose .temperature(y,t). Otherwise incoming water
        is explicitly assumed at receiving-cell temperature (reported in diag).
        """
        diag,rhs=np.zeros(self.N),np.zeros(self.N)
        info={};ID=np.arange(self.N).reshape(self.Ny,self.Nx)
        kl=K_l.ravel();kv=np.zeros(self.N) if K_v is None else K_v.ravel()
        ff=f.ravel();Tr=np.full(self.N,20.) if T is None else T.ravel()
        for side,spec in self.bnd.items():
            if spec[0]=="closed":continue
            if side=="left":cells,d,A,yb=ID[:,0],self.dx[0],self.dy,self.yc
            elif side=="right":cells,d,A,yb=ID[:,-1],self.dx[-1],self.dy,self.yc
            elif side=="bottom":cells,d,A,yb=ID[-1,:],self.dy[-1],self.dx,np.full(self.Nx,self.ye[-1])
            else:cells,d,A,yb=ID[0,:],self.dy[0],self.dx,np.zeros(self.Nx)
            ok=self.active.ravel()[cells];cells,A,yb=cells[ok],np.asarray(A)[ok],np.asarray(yb)[ok]
            if not len(cells):continue
            if spec[0]=="head":
                ub=np.broadcast_to(np.asarray(spec[1](yb,t_h),float),cells.shape)
                temp_fn=getattr(spec[1],"temperature",None)
                Tb=np.broadcast_to(np.asarray(temp_fn(yb,t_h),float),cells.shape) if temp_fn else Tr[cells]
                fb=(ff[cells] if T is None and temp_fn is None else surface_tension_ratio(Tb)) if self.thermal_liquid else np.ones_like(Tb)
                fa,fb=self._liquid_factors(Tr[cells],Tb,ff[cells],fb)
                Gl,Gv=2*kl[cells]*A/d,2*kv[cells]*A/d
                dGl=None
                if self.liquid_face=="integral":
                    from .integral_conductivity import integral_mean
                    dGl=np.zeros_like(Gl);current=(self.u if u is None else u).ravel()
                    for name,M in self.materials.items():
                        mask=self.mat_names.ravel()[cells]==name
                        if not mask.any():continue
                        mean,derivative,_=integral_mean(M,current[cells[mask]],ub[mask])
                        scale=2*A[mask]/d*M.liquid_mobility((Tr[cells[mask]]+Tb[mask])/2.)
                        Gl[mask]=scale*mean;dGl[mask]=scale*derivative
                dy=(yb-self.Y.ravel()[cells])*(1. if self.gravity else 0.)
                diag[cells]+=Gl*fa+Gv
                rhs[cells]+=Gl*(fb*ub-dy)+Gv*ub
                info[side]=dict(kind="head",cells=cells,Gl=Gl,Gv=Gv,ub=ub,fa=fa,fb=fb,dy=dy,
                                Tin=Tb,assumed_temperature=temp_fn is None,dGl_du=dGl)
            elif spec[0]=="flux" and side=="top":
                owner=getattr(spec[1],"__self__",None)
                if owner is not None and hasattr(owner,"exchange"):
                    inf,ev=owner.exchange(t_h)
                    ql,qv=inf*A,-ev*A
                    Tin=owner.water_temperature(t_h,Tr[cells])
                    # Local fluxes stay local; scalar depth ledgers integrate physical face areas.
                    def area_mean(value):
                        return float(np.dot(np.broadcast_to(np.asarray(value,float),A.shape),A)/A.sum())
                    info[side]=dict(kind="surface",cells=cells,ql=ql,qv=qv,Tin=Tin,
                                    infiltration_m_s=area_mean(inf),evaporation_m_s=area_mean(ev),runoff_m_s=area_mean(owner.runoff_rate(t_h)))
                    rhs[cells]+=ql+qv
                else:
                    ql=float(spec[1](t_h))*A
                    info[side]=dict(kind="flux",cells=cells,ql=ql,qv=np.zeros_like(ql),Tin=Tr[cells],assumed_temperature=True)
                    rhs[cells]+=ql
            else:raise HydroError(f"unsupported boundary {side}:{spec[0]}")
        return diag,rhs,info

    def _vapour_face_flux(self, theta_n, T, kind):
        a,b,d1,d2,A=self._face_geometry(kind)
        if not self.vapour:return np.zeros(len(a))
        D=self._by_mat(lambda M,m:M.D_vT(theta_n[m],T[m])).ravel()
        Dh=2*A/(d1/np.maximum(D[a],1e-30)+d2/np.maximum(D[b],1e-30))
        return Dh*(T.ravel()[b]-T.ravel()[a])/RHO_W

    def _face_geometry(self,kind):
        if kind=="x":return self.xa,self.xb,self.x_d1,self.x_d2,self.x_A
        return self.ya,self.yb,self.y_d1,self.y_d2,self.y_A

    def _vapour_rhs(self,theta_n,T):
        out=np.zeros(self.N)
        for kind in ("x","y"):
            a,b,*_=self._face_geometry(kind)
            q=self._vapour_face_flux(theta_n,T,kind)
            np.add.at(out,a,q);np.add.at(out,b,-q)
        return out

    def _newton_system(self,u,T,m_n,vap_rhs,t_h,dt,jac=True):
        remaining=getattr(self,"_work_remaining",None)
        if remaining is not None:
            if remaining<=0:raise HydroWorkLimit("Hydraulic Newton-system evaluation budget exhausted across nested retries")
            self._work_remaining=remaining-1
        theta=self.theta_of_psi(u)
        Kl,Kv,Cm,mass,f,dKl,dKv=self._phase_coefficients(theta,u,T)
        V=self.V.ravel();active=self.active.ravel();ur=u.ravel();ff=f.ravel()
        residual=V*(mass.ravel()-m_n.ravel())/dt-vap_rhs-self.balance
        absflux=np.abs(vap_rhs).copy();diag=V*Cm.ravel()/dt
        rows,cols,vals=[],[],[]
        for kind in ("x","y"):
            a,b,d1,d2,A=self._face_geometry(kind)
            dy=self.y_dy if kind=="y" and self.gravity else np.zeros(len(a))
            la,lb=self._liquid_factors(T.ravel()[a],T.ravel()[b],ff[a],ff[b])
            Gl,dal,dbl=self._liquid_face_coefficients(Kl,u,T,kind,dKl if jac else None)
            for K,dK,fa,fb,gravity,pre in [(Kl,dKl,la,lb,dy,(Gl,dal,dbl)),(Kv,dKv,np.ones(len(a)),np.ones(len(a)),np.zeros(len(a)),None)]:
                Gf=self._face_G(K,kind) if pre is None else pre[0];kf=K.ravel();dk=dK.ravel()
                head=fb*ur[b]-fa*ur[a]-gravity;q=Gf*head
                np.add.at(residual,a,-q);np.add.at(residual,b,q)
                np.add.at(absflux,a,np.abs(q));np.add.at(absflux,b,np.abs(q))
                if jac:
                    if pre is None:
                        da=Gf**2*d1/(2*A*np.maximum(kf[a],1e-30)**2)*dk[a]
                        db=Gf**2*d2/(2*A*np.maximum(kf[b],1e-30)**2)*dk[b]
                    else:da,db=pre[1],pre[2]
                    np.add.at(diag,a,Gf*fa-da*head);np.add.at(diag,b,Gf*fb+db*head)
                    rows.extend([a,b]);cols.extend([b,a]);vals.extend([-db*head-Gf*fb,da*head-Gf*fa])
        bd,br,info=self._bc_terms(t_h,Kl,f,Kv,T,u)
        residual+=bd*ur-br
        if jac:
            diag+=bd
            for inf in info.values():
                if inf["kind"]!="head":continue
                cells=inf["cells"]
                hl=inf["fb"]*inf["ub"]-inf["fa"]*ur[cells]-inf["dy"]
                hv=inf["ub"]-ur[cells]
                if inf.get("dGl_du") is None:diag[cells]-=inf["Gl"]*dKl.ravel()[cells]/np.maximum(Kl.ravel()[cells],1e-30)*hl
                else:diag[cells]-=inf["dGl_du"]*hl
                diag[cells]-=inf["Gv"]*dKv.ravel()[cells]/np.maximum(Kv.ravel()[cells],1e-30)*hv
        residual[~active]=0.
        scale=max(float(np.abs(V*(mass.ravel()-m_n.ravel())/dt)[active].max()),
                  float(absflux[active].max()),float(np.abs(br).max()),float(np.abs(self.balance).max()),1e-16)
        J=None
        if jac:
            rows.append(np.arange(self.N));cols.append(np.arange(self.N));vals.append(np.where(active,diag,1.))
            J=sp.coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(self.N,self.N)).tocsc()
        return residual,J,scale

    def _substep(self,dt,T,t_h,tol,max_iter,T_previous=None):
        theta_n,u_n=self.theta.copy(),self.u.copy()
        Told=T if T_previous is None else T_previous
        m_n=self.water_content(theta_n,Told)
        vap_rhs=self._vapour_rhs(theta_n,T)
        active=self.active.ravel();V=self.V.ravel();Tr=T.ravel()
        u=u_n.copy();theta=theta_n.copy();self.last_trace=[]
        lo=min(M.psi_tab[0] for M in self.materials.values());hi=max(M.psi_max for M in self.materials.values())
        # A relative flux residual alone is unattainable when all physical
        # rates approach roundoff. Use tighter physical-volume tolerances than
        # final mass acceptance, without weakening any non-negligible flux.
        old_cell_mass=np.abs(m_n.ravel()*V)
        local_tolerance=np.maximum(1e-16,1e-12*old_cell_mass[active])
        global_tolerance=max(1e-15,1e-12*float(old_cell_mass[active].sum()))
        def physical_residual_small(residual):
            volume=residual[active]*dt
            return np.all(np.abs(volume)<=local_tolerance) and abs(float(volume.sum()))<=global_tolerance
        for it in range(1,max_iter+1):
            R,J,scale=self._newton_system(u,T,m_n,vap_rhs,t_h,dt)
            r0=float(np.max(np.abs(R)))/scale
            if r0<1e-10 or physical_residual_small(R):
                self.last_resvec=R/scale;break
            try:du=splu(J).solve(-R).reshape(self.Ny,self.Nx)
            except RuntimeError as e:raise HydroConvergenceError(f"singular Newton Jacobian ({e})") from e
            du=np.where(self.active,du,0.)
            if np.max(np.abs(du))<1e-9 and r0<1e-7:
                self.last_resvec=R/scale;break
            alpha=1.
            for _ in range(16):
                trial=np.clip(u+alpha*du,lo,hi)
                Rt,_,_=self._newton_system(trial,T,m_n,vap_rhs,t_h,dt,False)
                rt=float(np.max(np.abs(Rt)))/scale
                if rt<(1-1e-4*alpha)*r0 or rt<1e-10:break
                alpha*=.5
            theta_try=self.theta_of_psi(trial)
            error=float(np.max(np.abs(theta_try-theta)[self.active]))
            u,theta=trial,theta_try
            self.last_trace.append((it,error,rt,alpha));self.last_resvec=Rt/scale
            if rt<1e-10 or physical_residual_small(Rt) or (error<tol and rt<1e-7):break
        else:raise HydroConvergenceError(f"Newton did not converge (scaled residual {rt:.3e})")
        theta=self.theta_of_psi(u)
        Kl,Kv,_,mass,f=self._fields(theta,u,T)
        inflow=np.zeros(self.N);liq_in=np.zeros(self.N);heat=np.zeros(self.N);ff=f.ravel();ur=u.ravel()
        for kind in ("x","y"):
            a,b,*_=self._face_geometry(kind)
            dy=self.y_dy if kind=="y" and self.gravity else np.zeros(len(a))
            fa,fb=self._liquid_factors(Tr[a],Tr[b],ff[a],ff[b])
            ql=self._liquid_face_coefficients(Kl,u,T,kind)[0]*(fb*ur[b]-fa*ur[a]-dy)
            qv=self._face_G(Kv,kind)*(ur[b]-ur[a])+self._vapour_face_flux(theta_n,T,kind)
            enthalpy=RHO_W*(C_W*np.where(ql>0,Tr[b],Tr[a])*ql
                            +vapour_specific_enthalpy(np.where(qv>0,Tr[b],Tr[a]))*qv)
            np.add.at(inflow,a,ql+qv);np.add.at(inflow,b,-ql-qv)
            np.add.at(liq_in,a,ql);np.add.at(liq_in,b,-ql)
            np.add.at(heat,a,enthalpy);np.add.at(heat,b,-enthalpy)
        _,_,info=self._bc_terms(t_h,Kl,f,Kv,T,u)
        bflow,bheat=0.,0.;surf={};assumed=False
        for inf in info.values():
            cells=inf["cells"]
            if inf["kind"]=="head":
                ql=inf["Gl"]*(inf["fb"]*inf["ub"]-inf["fa"]*ur[cells]-inf["dy"])
                qv=inf["Gv"]*(inf["ub"]-ur[cells])
            else:ql,qv=inf["ql"],inf["qv"]
            Tin=inf["Tin"]
            hb=RHO_W*(C_W*np.where(ql>0,Tin,Tr[cells])*ql
                       +vapour_specific_enthalpy(np.where(qv>0,Tin,Tr[cells]))*qv)
            np.add.at(inflow,cells,ql+qv);np.add.at(liq_in,cells,ql);np.add.at(heat,cells,hb)
            bflow+=float(np.sum(ql+qv));bheat+=float(np.sum(hb));assumed|=inf.get("assumed_temperature",False)
            if inf["kind"]=="surface":
                surf={out:inf[key]*dt for key,out in [("infiltration_m_s","infiltrated_depth_m"),("evaporation_m_s","evaporated_depth_m"),("runoff_m_s","runoff_depth_m")]}
        balance_heat=RHO_W*C_W*Tr*self.balance
        vap_dE=(self.vapour_enthalpy(theta,T)-self.vapour_enthalpy(theta_n,Told)).ravel()*V
        heat+=balance_heat-vap_dE/dt
        dm=(mass-m_n).ravel()*V
        local_mass=dm-dt*(inflow+self.balance)
        mass_abs=abs(float(local_mass[active].sum()))
        denom=max(float(np.sum(mass.ravel()[active]*V[active])),1e-12)
        if mass_abs/denom>1e-8 or np.max(np.abs(local_mass[active]))>max(1e-12,denom*1e-9):
            raise HydroConvergenceError("Water residual exceeds the local/global acceptance tolerance")
        EV=RHO_W*(liq_in+self.balance-(theta-theta_n).ravel()*V/dt)
        self.theta,self.u=theta,u
        k_exposure=retention_exposure=0
        for name,material in self.materials.items():
            values=theta[self._mask[name]]
            if material.measured_K_range is not None:
                lower,upper=material.measured_K_range
                k_exposure+=int(((values<lower)|(values>upper)).sum())
            lower,upper=material.measured_retention_range
            retention_exposure+=int(((values<lower)|(values>upper)).sum())
        diag=dict(extrapolated_K_cell_seconds=k_exposure*dt,extrapolated_retention_cell_seconds=retention_exposure*dt,
                  mass_residual_m3_per_m=mass_abs,local_mass_residual_max_m3_per_m=float(np.abs(local_mass[active]).max()),
                  boundary_heat_J_per_m=bheat*dt,balance_heat_J_per_m=float(balance_heat[active].sum())*dt,
                  vapour_storage_change_J_per_m=float(vap_dE[active].sum()),
                  boundary_temperature_assumed_local=assumed,**surf)
        return dict(S=np.where(self.active,heat.reshape(self.Ny,self.Nx),0.),its=it,res=mass_abs/denom,
                    bflow=bflow,evap=float(EV[active].sum()),diag=diag)

    def step(self,dt_s,T_field,t_new_h,max_depth=7,tol_theta=1e-8,max_iter=30):
        if dt_s<=0:raise ValueError("Positive hydraulic timestep required")
        theta0,u0=self.theta.copy(),self.u.copy();T=np.asarray(T_field,float)
        previous=None if self.temperature is None else self.temperature.copy()
        for depth in range(max_depth+1):
            self.theta,self.u=theta0.copy(),u0.copy()
            S_acc=np.zeros_like(self.theta);tot_its,tot_res,tot_b,tot_e=0,0.,0.,0.;diag={}
            times=np.linspace(t_new_h-dt_s/3600,t_new_h,2**depth+1)
            events=[]
            for spec in self.bnd.values():
                owner=getattr(spec[1],"__self__",None) if len(spec)>1 else None
                if owner is not None and hasattr(owner,"t_h"):events.extend(owner.t_h)
            times=np.unique(np.r_[times,[t for t in events if times[0]<t<times[-1]]])
            try:
                for i,(a,b) in enumerate(zip(times[:-1],times[1:])):
                    dt=(b-a)*3600
                    r=self._substep(dt,T,b,tol_theta,max_iter,previous if i==0 else T)
                    S_acc+=r["S"]*dt;tot_its+=r["its"];tot_res=max(tot_res,r["res"])
                    tot_b+=r["bflow"]*dt;tot_e+=r["evap"]*dt
                    for key,value in r["diag"].items():
                        if isinstance(value,bool):diag[key]=diag.get(key,False) or value
                        elif "max_" in key:diag[key]=max(diag.get(key,0.),value)
                        else:diag[key]=diag.get(key,0.)+value
                self.total_boundary_inflow+=tot_b;self.temperature=T.copy()
                return StepResult(self.theta.copy(),S_acc/dt_s,tot_res,tot_its,len(times)-1,tot_b,tot_e,diag)
            except HydroConvergenceError:pass
            except Exception:
                self.theta,self.u=theta0,u0;self.temperature=previous
                raise
        self.theta,self.u=theta0,u0;self.temperature=previous
        raise HydroConvergenceError(f"water step did not converge after {max_depth} halvings (dt={dt_s} s)")

    def set_balance(self,T_field,t_h):
        """Declared maintained background: report gross exchange as well as net."""
        self.balance=np.zeros(self.N);T=np.asarray(T_field,float)
        m0=self.water_content(self.theta,T)
        R,_,_=self._newton_system(self.u,T,m0,self._vapour_rhs(self.theta,T),t_h,1.,False)
        self.balance=np.where(self.active.ravel(),R,0.);self.balanced=True
        self.temperature=T.copy()

    def balance_total_m3_per_s(self):
        return float(self.balance[self.active.ravel()].sum())

    def balance_gross_m3_per_s(self):
        return float(np.abs(self.balance[self.active.ravel()]).sum())

    def liquid_water_m3_per_m(self):
        return float((self.theta*self.V)[self.active].sum())

    def total_water_m3_per_m(self,T_field=None):
        T=self.temperature if T_field is None else np.asarray(T_field,float)
        if T is None:
            if self.vapour and self.vapour_storage:
                raise ValueError("Temperature is required for total liquid-plus-vapour water")
            return self.liquid_water_m3_per_m()
        return float((self.water_content(self.theta,T)*self.V)[self.active].sum())

    def mean_theta_mask(self, mask):
        m = np.asarray(mask, bool) & self.active
        return float((self.theta * self.V)[m].sum() / self.V[m].sum())

    def mean_theta(self, material=None):
        m = self._mask[material] if material else self.active
        return float((self.theta * self.V)[m].sum() / self.V[m].sum())
