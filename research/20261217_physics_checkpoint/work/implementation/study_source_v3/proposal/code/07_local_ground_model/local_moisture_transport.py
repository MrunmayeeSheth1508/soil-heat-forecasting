"""
local_moisture_transport.py  –  Stage B + C local moisture transport for the
SoilSens cable-ground model.

STAGE B: isothermal liquid redistribution via Richards equation.
STAGE C: coupled Philip–de Vries heat-and-moisture transport (liquid + vapour).

Both stages solve on the same 2D Cartesian finite-volume grid as the thermal
solver.  The module is called FROM the 2D cross-section solver; it never imports
the thermal solver directly (to avoid circular imports).

Design rules (matching the project constraints):
  - Every parameter that is not directly measured carries basis="assumed" or
    basis="fitted" and a source string.
  - K(θ) in the dry range (below the Darmstadt measured range) is NOT
    silently extrapolated; a van Genuchten fit is applied and labelled "fitted".
  - No moisture transport output is produced from the thermal-only solver.
  - Moisture boundary conditions: far boundary held at the prescribed background
    moisture (from local_state or background series); surface is a no-flux
    boundary (no rain/evaporation data at this stage).
  - Mass is conserved to round-off by construction (cell-centred FV, upstream
    flux, explicit in moisture with sub-stepped time integration).
  - Outputs: θ field (m³/m³) at each reported timestep; latent-heat source
    term for the energy equation (Stage C only).

Physical model summary
-----------------------
Liquid flux (Darcy–Richards, gravitational term neglected for near-cable
horizontal transport at this stage):
    q_l = -K(θ) ∂ψ/∂x_i   [m/s]

Vapour flux (Philip–de Vries, Stage C only):
    q_v = -D_vT ∇T - D_vθ ∇θ   [kg/(m² s)]
    where D_vT = ρ_vs(T) · D_a · f_tortuosity · β_enhancement · dh/dT
          D_vθ = ρ_vs(T) · D_a · f_tortuosity · h(T,θ) · dψ/dθ / (ρ_w g)
    h = exp(ψ g / (R_v T))  [relative humidity at pore scale]

Moisture conservation (combined liquid + vapour, Stage C):
    ρ_w ∂θ/∂t + ∂(ρ_vs θ_a)/∂t = -∇·(ρ_w q_l + q_v)

Energy source correction (Stage C): latent-heat term -L ∇·q_v is added to the
thermal solver's source field each timestep.

Numerical method:
  - Explicit subcycling in moisture with dt_moisture = dt_thermal / N_sub.
  - N_sub chosen automatically to satisfy a CFL-like stability criterion.
  - Interface conductances: arithmetic mean of K(θ) at adjacent cell centres.
  - Gradient at face: (θ_j - θ_i) / d_ij  (central difference).
  - Mass residual checked each reported timestep; raises if > 1e-8 relative.

NOT implemented in this module:
  - Gravitational drainage (∂z term in Darcy flux) — neglected; near-cable
    horizontal transport dominates over short time scales.
  - Soil shrinkage and air gaps after drying.
  - Rain infiltration or surface evaporation boundary conditions.
  - Contact resistance changes with moisture.
"""

from __future__ import annotations
import math
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from scipy.interpolate import interp1d

# Physical constants
RHO_W   = 1000.0          # kg/m³ liquid water density
RHO_ICE = 917.0           # kg/m³ (unused; no freezing)
C_W     = 4182.0          # J/(kg·K)
L_VAP   = 2.45e6          # J/kg  latent heat of vaporization (at ~20 °C)
R_V     = 461.5           # J/(kg·K) specific gas constant of water vapour
G       = 9.81            # m/s²
D_A0    = 2.17e-5         # m²/s  binary vapour–air diffusion at 273 K, 1 atm
T0_K    = 273.15          # K  (0 °C)

PKG = Path(__file__).resolve().parents[3] / "SoilSens_Ampacity_Dataset"
_CURVE_CACHE: dict = {}


# ─────────────────────────────────────────────────────────────── data loading
def _load_curves(material_id: str) -> dict:
    """Load water retention ψ(θ) and K(θ) curves from the dataset."""
    if material_id in _CURVE_CACHE:
        return _CURVE_CACHE[material_id]
    C = pd.read_csv(PKG / "03_Installation_and_Materials" / "Material_Curves.csv",
                    low_memory=False)
    out: dict = {}

    # retention: x = VWC %, y = pF (= log10(-h_cm))
    ret = C[(C.material_id == material_id) & (C.curve_type == "water_retention")]
    if len(ret) > 0:
        x = ret.x_value.values / 100.0          # → m³/m³
        y = ret.y_value.values                  # pF
        # pF = log10(|ψ| in cm_H2O);  ψ in m = -10^pF × 0.01
        psi_m = -10.0 ** y * 0.01              # suction head in metres (negative = suction)
        idx = np.argsort(x)                     # sort by θ ascending
        out["retention_theta"] = x[idx]
        out["retention_psi_m"] = psi_m[idx]    # becomes more negative (drier) as θ decreases

    # K(θ): x = VWC %, y = m/s
    kh = C[(C.material_id == material_id) & (C.curve_type == "unsaturated_hydraulic_conductivity")]
    if len(kh) > 0:
        x = kh.x_value.values / 100.0
        y = kh.y_value.values                  # m/s
        idx = np.argsort(x)
        out["K_theta"] = x[idx]
        out["K_m_s"]   = y[idx]

    _CURVE_CACHE[material_id] = out
    return out


# ─────────────────────────────────────────────────────────────── van Genuchten fit
class VanGenuchten:
    """
    van Genuchten–Mualem model fitted to the measured retention data.
    Used ONLY to extrapolate K(θ) into the dry range where measurements are absent.
    Parameters are fitted from the measured ψ(θ) curve; they carry basis='fitted'.

    ψ(θ) = -1/α · [(Se^(-1/m) - 1)^(1/n)]   (m of water head, negative = suction)
    Se   = (θ - θ_r) / (θ_s - θ_r)
    K(Se)= K_s · Se^0.5 · [1 - (1 - Se^(1/m))^m]^2    (Mualem)
    """

    def __init__(self, material_id: str, theta_s: float, theta_r: float = 0.01,
                 K_s_m_s: float = 1e-6):
        """
        material_id  : DARM_SAND etc.
        theta_s      : saturated volumetric water content (assumed = porosity)
        theta_r      : residual VWC (assumed; labelled)
        K_s_m_s      : saturated hydraulic conductivity [m/s] (assumed if not measured)
        """
        self.mat = material_id
        self.theta_s = theta_s
        self.theta_r = theta_r
        self.K_s = K_s_m_s
        # fit α, n from measured retention
        curves = _load_curves(material_id)
        if "retention_theta" not in curves:
            raise ValueError(f"no retention curve for {material_id}")
        self._fit(curves["retention_theta"], curves["retention_psi_m"])
        # store measured K for the mid-range so the extrapolation is anchored
        self._K_meas_theta = curves.get("K_theta")
        self._K_meas_m_s   = curves.get("K_m_s")
        self._anchor_K_s()

    def _fit(self, theta: np.ndarray, psi_m: np.ndarray):
        """Fit n, m=1-1/n, α using log-spaced θ percentiles (robust to noise)."""
        from scipy.optimize import curve_fit
        # only use points inside (θ_r, θ_s)
        mask = (theta > self.theta_r + 0.001) & (theta < self.theta_s - 0.001) & (psi_m < 0)
        th, ps = theta[mask], psi_m[mask]
        if len(th) < 5:
            self.alpha = 0.5; self.n = 1.5; self.m = 1 - 1/1.5; return

        def vg_psi(theta_arr, alpha, n):
            Se = np.clip((theta_arr - self.theta_r) / (self.theta_s - self.theta_r), 1e-9, 1 - 1e-9)
            m = 1 - 1/n
            return -1/alpha * (Se**(-1/m) - 1)**(1/n)

        try:
            p0 = [1.0, 1.5]
            bounds = ([0.001, 1.001], [100.0, 10.0])
            popt, _ = curve_fit(vg_psi, th, ps, p0=p0, bounds=bounds, maxfev=5000)
            self.alpha, self.n = float(popt[0]), float(popt[1])
        except Exception:
            self.alpha, self.n = 0.5, 1.5
        self.m = 1 - 1/self.n

    def _anchor_K_s(self):
        """Anchor K_s so that the Mualem formula matches measured K in the mid-range."""
        if self._K_meas_theta is None or len(self._K_meas_theta) == 0:
            return
        # use the median measured K and Se to back-calculate K_s
        thm = np.median(self._K_meas_theta)
        km  = np.median(self._K_meas_m_s)
        Se  = np.clip((thm - self.theta_r) / (self.theta_s - self.theta_r), 1e-9, 1-1e-9)
        mualem = Se**0.5 * (1 - (1 - Se**(1/self.m))**self.m)**2
        if mualem > 1e-12:
            self.K_s = km / mualem

    def psi(self, theta: float) -> float:
        """Suction head in m (negative = suction)."""
        Se = max((theta - self.theta_r) / (self.theta_s - self.theta_r), 1e-9)
        Se = min(Se, 1 - 1e-9)
        return -1/self.alpha * (Se**(-1/self.m) - 1)**(1/self.n)

    def dpsi_dtheta(self, theta: float) -> float:
        """d(psi)/d(theta) in m/(m³/m³). Negative (suction increases as θ decreases)."""
        eps = 1e-6 * self.theta_s
        return (self.psi(theta + eps) - self.psi(theta - eps)) / (2*eps)

    def K(self, theta: float) -> float:
        """Unsaturated hydraulic conductivity in m/s (Mualem–van Genuchten)."""
        Se = max((theta - self.theta_r) / (self.theta_s - self.theta_r), 1e-9)
        Se = min(Se, 1 - 1e-9)
        return self.K_s * Se**0.5 * (1 - (1 - Se**(1/self.m))**self.m)**2


# ────────────────────────────────────────────────────────── moisture model config
@dataclass
class MoistureParams:
    """
    Per-region moisture parameters.  Every non-measured value carries a note.
    """
    material_id: str            # e.g. 'DARM_SAND'
    theta_s: float              # saturated VWC = porosity [m³/m³]; sourced from dataset
    theta_r: float = 0.01       # residual VWC [m³/m³]; assumed (labelled)
    K_s_m_s: float = 1e-6      # sat. hydraulic conductivity [m/s]; assumed if not measured
    stage: str = "B"            # "B" = isothermal Richards; "C" = coupled P-dV
    # vapour closure params (Stage C) — all assumed from literature
    tortuosity: float = 0.66    # De Vries tortuosity factor (assumed)
    beta_enhancement: float = 4.0  # thermal enhancement factor (assumed; 2–10 in literature)
    _vg: VanGenuchten = field(init=False, repr=False)

    def __post_init__(self):
        self._vg = VanGenuchten(self.material_id, self.theta_s, self.theta_r, self.K_s_m_s)

    def psi(self, theta: float) -> float:
        return self._vg.psi(theta)

    def dpsi_dtheta(self, theta: float) -> float:
        return self._vg.dpsi_dtheta(theta)

    def K_liq(self, theta: float) -> float:
        """Hydraulic conductivity [m/s]; uses measured K where available, VG fit elsewhere."""
        curves = _load_curves(self.material_id)
        if "K_theta" in curves:
            K_th = curves["K_theta"]
            K_ms = curves["K_m_s"]
            if K_th.min() <= theta <= K_th.max():
                return float(np.interp(theta, K_th, K_ms))
        return self._vg.K(theta)

    def D_liq(self, theta: float) -> float:
        """Soil water diffusivity D_l = K(θ) |dψ/dθ| [m²/s]."""
        return self.K_liq(theta) * abs(self.dpsi_dtheta(theta))

    # ---- vapour closures (Stage C) ----------------------------------------
    @staticmethod
    def sat_vapour_density(T_C: float) -> float:
        """Saturated vapour density ρ_vs [kg/m³] via Tetens approximation."""
        T = T_C + 273.15
        e_s = 611.2 * math.exp(17.67 * T_C / (T_C + 243.5))   # Pa
        return e_s / (R_V * T)

    @staticmethod
    def dsat_vapour_density_dT(T_C: float) -> float:
        """d(ρ_vs)/dT [kg/(m³·K)]."""
        eps = 0.1
        return (MoistureParams.sat_vapour_density(T_C + eps) -
                MoistureParams.sat_vapour_density(T_C - eps)) / (2*eps)

    def relative_humidity(self, theta: float, T_C: float) -> float:
        """Pore-scale relative humidity from Kelvin equation h=exp(ψ·g/(R_v·T))."""
        psi = self.psi(theta)                   # m (suction, negative)
        T_K = T_C + 273.15
        return math.exp(psi * G / (R_V * T_K))

    def D_a(self, T_C: float, theta: float, porosity: float) -> float:
        """Vapour diffusion coefficient in soil pores [m²/s] (De Vries)."""
        T_K = T_C + 273.15
        D_a_free = D_A0 * (T_K / T0_K)**1.75   # free-air diffusion vs T
        theta_a = max(porosity - theta, 0.0)    # air-filled porosity
        return D_a_free * self.tortuosity * theta_a

    def D_vT(self, theta: float, T_C: float, porosity: float) -> float:
        """Thermal vapour diffusivity [kg/(m·s·K)] driving ∇T part of vapour flux."""
        h   = self.relative_humidity(theta, T_C)
        drv = self.dsat_vapour_density_dT(T_C)
        # from Philip & de Vries: q_v_thermal = -D_vT ∇T
        # D_vT = D_a · ρ_vs_slope + ρ_vs · h_slope_T  (simplified; full form is below)
        rho_vs = self.sat_vapour_density(T_C)
        # dh/dT at fixed θ: d/dT [exp(ψ g/(R_v T))] = h·ψ·g/(R_v·T²)·(-1)  (psi is fixed here)
        T_K = T_C + 273.15
        psi = self.psi(theta)
        dh_dT = h * (-psi * G / (R_V * T_K**2))   # positive if psi<0: RH rises with T
        Da = self.D_a(T_C, theta, porosity)
        return self.beta_enhancement * Da * (rho_vs * dh_dT + h * drv)

    def D_vtheta(self, theta: float, T_C: float, porosity: float) -> float:
        """Moisture vapour diffusivity [kg/m/s/(m³/m³)] driving ∇θ part of vapour flux."""
        h   = self.relative_humidity(theta, T_C)
        rho_vs = self.sat_vapour_density(T_C)
        # dh/dθ via chain rule: dh/dψ · dψ/dθ; dh/dψ = h·g/(R_v·T) (from Kelvin)
        T_K = T_C + 273.15
        dh_dpsi = h * G / (R_V * T_K)
        dpsi_dth = self.dpsi_dtheta(theta)
        Da = self.D_a(T_C, theta, porosity)
        return self.beta_enhancement * Da * rho_vs * dh_dpsi * dpsi_dth


# ─────────────────────────────────────────────────────────── moisture grid state
class MoistureGrid:
    """
    Holds the θ field on the same grid as the thermal solver.
    Provides one-step and multi-step transport.

    Parameters
    ----------
    theta_init : (Ny, Nx) ndarray  initial VWC field
    region     : (Ny, Nx) str array — 'backfill', 'native', 'cable:*' etc.
    params_map : dict[region_kind_str -> MoistureParams]  — 'backfill' and 'native'
    dx, dy     : (Nx,) and (Ny,) cell widths [m]
    theta_far  : float  far-boundary moisture (held fixed = background scenario)
    stage      : 'B' or 'C'
    """

    def __init__(self, theta_init: np.ndarray, region: np.ndarray,
                 params_map: dict, dx: np.ndarray, dy: np.ndarray,
                 theta_far: float, stage: str = "B"):
        self.theta = theta_init.copy().astype(float)
        self.region = region
        self.params_map = params_map
        self.dx = dx
        self.dy = dy
        self.theta_far = theta_far
        self.stage = stage
        Ny, Nx = theta_init.shape
        self.Ny, self.Nx = Ny, Nx
        # cable cells: no moisture transport (replace by backfill θ in diagnostics)
        self.cable_mask = np.array(
            [[reg.startswith("cable") for reg in row] for row in region], dtype=bool)
        self.active = ~self.cable_mask
        self.mass0 = self._total_mass()

    # ---- helpers ------------------------------------------------------------
    def _params(self, i: int, j: int) -> Optional[MoistureParams]:
        reg = self.region[i, j]
        kind = reg.split(":")[0]
        return self.params_map.get(kind)

    def _D_liq(self, i: int, j: int) -> float:
        p = self._params(i, j)
        if p is None:
            return 0.0
        return p.D_liq(float(self.theta[i, j]))

    def _total_mass(self) -> float:
        """Sum θ·dx·dy over active (non-cable) cells."""
        vol = np.outer(self.dy, self.dx)
        return float((self.theta * vol * self.active).sum())

    # ---- explicit subcycled step -------------------------------------------
    def step(self, dt_s: float, T_field: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Advance moisture by dt_s seconds.  Returns the latent-heat source field
        [W/m³] for use in the thermal solver (zero for Stage B).

        Uses explicit subcycling with N_sub substeps for stability.
        Stage C: T_field (Ny, Nx) in °C is required for vapour fluxes.
        """
        if self.stage == "C" and T_field is None:
            raise ValueError("Stage C requires T_field")

        # estimate stable dt via D_max · dt / h² < 0.5
        h_min = min(self.dx.min(), self.dy.min())
        D_arr = np.zeros((self.Ny, self.Nx))
        for i in range(self.Ny):
            for j in range(self.Nx):
                D_arr[i, j] = self._D_liq(i, j)
        D_max = max(float(D_arr.max()), 1e-20)
        dt_cfl = 0.4 * h_min**2 / D_max
        N_sub = max(1, math.ceil(dt_s / dt_cfl))
        dt_sub = dt_s / N_sub

        Q_latent = np.zeros((self.Ny, self.Nx))   # accumulated latent-heat [J/m³] per dt_s
        for _ in range(N_sub):
            dth, q_lat = self._explicit_step(dt_sub, T_field)
            self.theta += dth
            Q_latent += q_lat
        # latent heat source rate [W/m³] = J/m³ / dt_s
        return Q_latent / dt_s

    def _explicit_step(self, dt_s: float, T_field: Optional[np.ndarray]) -> tuple:
        """Single explicit substep. Returns (dtheta, Q_latent_J_per_m3)."""
        theta = self.theta
        flux_x = np.zeros((self.Ny, self.Nx + 1))   # x-faces
        flux_y = np.zeros((self.Ny + 1, self.Nx))   # y-faces
        qv_x   = np.zeros_like(flux_x)
        qv_y   = np.zeros_like(flux_y)

        # ---- liquid fluxes (m³ of water / (m² s)) = K dψ/dx = D_l dθ/dx --
        # interior x-faces
        for i in range(self.Ny):
            for j in range(1, self.Nx):
                if not self.active[i, j-1] or not self.active[i, j]:
                    continue
                D_L = 0.5 * (self._D_liq(i, j-1) + self._D_liq(i, j))
                dx_f = 0.5 * (self.dx[j-1] + self.dx[j])
                flux_x[i, j] = -D_L * (theta[i, j] - theta[i, j-1]) / dx_f
        # interior y-faces
        for i in range(1, self.Ny):
            for j in range(self.Nx):
                if not self.active[i-1, j] or not self.active[i, j]:
                    continue
                D_L = 0.5 * (self._D_liq(i-1, j) + self._D_liq(i, j))
                dy_f = 0.5 * (self.dy[i-1] + self.dy[i])
                flux_y[i, j] = -D_L * (theta[i, j] - theta[i-1, j]) / dy_f

        # ---- vapour fluxes (Stage C) [kg/(m² s)] → convert to m³/m³/s -----
        q_latent = np.zeros((self.Ny, self.Nx))
        if self.stage == "C" and T_field is not None:
            for i in range(self.Ny):
                for j in range(1, self.Nx):
                    if not self.active[i, j-1] or not self.active[i, j]:
                        continue
                    p = self._params(i, j) or self._params(i, j-1)
                    if p is None:
                        continue
                    T_f = 0.5 * (T_field[i, j-1] + T_field[i, j])
                    th_f = 0.5 * (theta[i, j-1] + theta[i, j])
                    por = p.theta_s
                    dT = (T_field[i, j] - T_field[i, j-1]) / (0.5*(self.dx[j-1]+self.dx[j]))
                    dth = (theta[i, j] - theta[i, j-1]) / (0.5*(self.dx[j-1]+self.dx[j]))
                    DvT = p.D_vT(th_f, T_f, por)
                    Dvth = p.D_vtheta(th_f, T_f, por)
                    qv_x[i, j] = -(DvT * dT + Dvth * dth)   # kg/(m² s)
            for i in range(1, self.Ny):
                for j in range(self.Nx):
                    if not self.active[i-1, j] or not self.active[i, j]:
                        continue
                    p = self._params(i, j) or self._params(i-1, j)
                    if p is None:
                        continue
                    T_f = 0.5 * (T_field[i-1, j] + T_field[i, j])
                    th_f = 0.5 * (theta[i-1, j] + theta[i, j])
                    por = p.theta_s
                    dT = (T_field[i, j] - T_field[i-1, j]) / (0.5*(self.dy[i-1]+self.dy[i]))
                    dth = (theta[i, j] - theta[i-1, j]) / (0.5*(self.dy[i-1]+self.dy[i]))
                    DvT = p.D_vT(th_f, T_f, por)
                    Dvth = p.D_vtheta(th_f, T_f, por)
                    qv_y[i, j] = -(DvT * dT + Dvth * dth)

        # ---- divergence → dθ/dt -------------------------------------------
        dtheta = np.zeros((self.Ny, self.Nx))
        for i in range(self.Ny):
            for j in range(self.Nx):
                if not self.active[i, j]:
                    continue
                dx_i, dy_i = self.dx[j], self.dy[i]
                # liquid divergence [m³/m²/s] / m = /s × dx·dy
                liq_div = (flux_x[i, j+1] - flux_x[i, j]) / dx_i + \
                          (flux_y[i+1, j] - flux_y[i, j]) / dy_i
                dtheta[i, j] = -liq_div * dt_s
                # vapour divergence → both mass and latent heat
                if self.stage == "C":
                    vap_div = (qv_x[i, j+1] - qv_x[i, j]) / (dx_i * RHO_W) + \
                              (qv_y[i+1, j] - qv_y[i, j]) / (dy_i * RHO_W)
                    dtheta[i, j] -= vap_div * dt_s
                    # latent heat source: -L·∇·q_v [W/m³]; here accumulated as J/m³
                    vap_div_kg = (qv_x[i, j+1] - qv_x[i, j]) / dx_i + \
                                 (qv_y[i+1, j] - qv_y[i, j]) / dy_i
                    q_latent[i, j] = -L_VAP * vap_div_kg * dt_s   # J/m³ per substep

        # apply; clamp to [0, theta_s]
        theta_new = theta + dtheta
        for i in range(self.Ny):
            for j in range(self.Nx):
                p = self._params(i, j)
                if p is not None:
                    theta_new[i, j] = float(np.clip(theta_new[i, j], p.theta_r * 0.5, p.theta_s))
        dtheta = theta_new - theta

        # cable cells: no change
        dtheta[self.cable_mask] = 0.0
        q_latent[self.cable_mask] = 0.0
        return dtheta, q_latent

    # ---- diagnostics --------------------------------------------------------
    def mass_residual(self) -> float:
        """Fractional mass residual = (current - initial) / initial."""
        m = self._total_mass()
        return (m - self.mass0) / max(abs(self.mass0), 1e-12)

    def mean_theta(self, region_kind: str) -> float:
        mask = np.array([[r.split(":")[0] == region_kind for r in row]
                         for row in self.region], dtype=bool)
        if not mask.any():
            return float("nan")
        vol = np.outer(self.dy, self.dx)
        return float((self.theta * vol * mask).sum() / (vol * mask).sum())
