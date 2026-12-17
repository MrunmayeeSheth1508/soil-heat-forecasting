"""
cross_section_thermal_solver.py - transient two-dimensional cross-section cable-ground model.

    C_v dT/dt = div( k grad T ) + q            (per metre of cable, Cartesian x (lateral), y (depth below grade, downward))

What it represents (and the radial foundation could not):
  * the ground SURFACE (y = 0) as a boundary with a prescribed temperature series
  * finite rectangular backfill/bedding and native soil, each with its own material and its own LOCAL moisture state
  * the real position of EVERY cable (trefoils, neighbouring circuits) so mutual heating emerges from the field, not from a formula
  * circular ducts: wall ring and interior (air-effective or grout) resolved on the grid
  * fixed-temperature regions (used to isolate the cable/duct interior by imposing a MEASURED pipe temperature) and heat bodies
    (used to isolate the external ground by imposing a heat flow)
Cable layers (conductor, insulation, shield, jacket) are a 1-D radial chain per cable (same finite-volume discretisation as
radial_thermal_solver.py) coupled to the ground cells that fall inside the cable's outer circle ("footprint cells", treated as an
isothermal, almost massless surface so the cable's mass is counted once, in the chain).

Background rule (unchanged): the BACKGROUND (undisturbed) environment enters ONLY through the domain boundaries and the initial
profile. It is never applied at the cable surface and never overwrites a local cell. Backfill and native cells keep their own
temperature; moisture is a local scenario/measurement per region. NO moisture transport; no dry-out output.

Numerics: finite volume on a graded Cartesian grid, harmonic-mean interface conductances (temperature and heat-flow continuity
at material interfaces), Backward Euler, sparse LU factorised once (constant matrix), Picard iteration only on the temperature-
dependent conductor loss. Heat capacity of porous materials = rho_dry*c_s + theta*rho_w*c_w evaluated at a fixed reference
temperature (c_s temperature dependence neglected; stated limitation). The discrete energy balance (stored + heat leaving through
boundaries and fixed cells = generated) is exact by construction and reported as a residual.

Limitations kept explicit: the cable footprint is the set of grid cells whose centres lie inside the outer circle (area approximates
the circle); surface coupling to air is a prescribed surface temperature, not a heat-transfer coefficient; no convection in air
ducts (effective conductivity is an assumed parameter); one native-soil moisture value, not a profile; no moisture transport.
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.sparse.linalg import splu

import radial_thermal_solver as R

val = R.val
RHO_W, C_W = R.RHO_W, R.C_W
T_CAP_REF = 30.0     # degC at which solid specific heat of porous materials is evaluated (fixed so the matrix is constant)


# ----------------------------------------------------------------------------------------------- grid
def graded_edges(lo, hi, fine_intervals, h_fine, h_max, slope=0.25):
    """edges with spacing h_fine inside/at 'fine_intervals' growing by 'slope' x distance, capped at h_max."""
    edges = [lo]
    x = lo
    while x < hi - 1e-12:
        if fine_intervals:
            d = min(0.0 if a <= x <= b else min(abs(x - a), abs(x - b)) for a, b in fine_intervals)
        else:
            d = 1e9
        h = min(h_max, h_fine + slope * d)
        x = min(x + h, hi)
        edges.append(x)
    if len(edges) > 3 and edges[-1] - edges[-2] < 0.3 * (edges[-2] - edges[-3]):
        edges.pop(-2)
    return np.array(edges)


class Grid:
    def __init__(self, xe, ye):
        self.xe, self.ye = xe, ye
        self.xc, self.yc = 0.5 * (xe[:-1] + xe[1:]), 0.5 * (ye[:-1] + ye[1:])
        self.dx, self.dy = np.diff(xe), np.diff(ye)
        self.Nx, self.Ny = len(self.dx), len(self.dy)
        self.X, self.Y = np.meshgrid(self.xc, self.yc)          # (Ny, Nx)
        self.DX, self.DY = np.meshgrid(self.dx, self.dy)
        self.N = self.Nx * self.Ny

    def idx(self):
        return np.arange(self.N).reshape(self.Ny, self.Nx)


# ----------------------------------------------------------------------------------------------- model assembly
class Model:
    """Container for the assembled 2D cross-section model.

    Attributes are set by build_model() via __dict__.update().
    The step-by-step interface below exposes a clean, stable API so that external
    scripts (evaluate_mf_iii_coupled.py, matched_comparison.py) do not reach into
    private attributes.

    Public attributes (read-only after build_model()):
        grid                  -- Grid object (xc, yc, Nx, Ny, ...)
        region_array          -- (Ny, Nx) str array of region labels
        cable_footprint_mask  -- (Ny, Nx) bool: True where any cable footprint lies

    State attributes (mutable during stepping):
        T         -- (Ntot,) current temperature vector; set by initialise() or thermal_step()
        T_initial -- (Ntot,) temperature at t0; set by initialise()
    """

    # ------------------------------------------------------------------ convenience properties
    @property
    def grid(self):
        """Grid object -- xc/yc cell-centres, dx/dy spacings, Nx/Ny dimensions."""
        return self.g

    @property
    def region_array(self):
        """(Ny, Nx) string array of region labels (native, backfill, cable:id, ...)."""
        return self.region

    @property
    def cable_footprint_mask(self):
        """(Ny, Nx) bool mask: True for cells inside any cable's outer circle."""
        if not hasattr(self, "_allfoot"):
            af = np.zeros((self.g.Ny, self.g.Nx), bool)
            for m in self.foot:
                af |= m
            self._allfoot = af
        return self._allfoot

    # ------------------------------------------------------------------ state initialisation
    def initialise(self, t0: float) -> "np.ndarray":
        """Set T and T_initial from the background profile at time t0 (hours).

        Returns the initial temperature vector (Ntot,).
        """
        T = initial_state(self, t0)
        self.T = T.copy()
        self.T_initial = T.copy()
        return self.T

    # ------------------------------------------------------------------ conductivity update
    def update_properties(self, theta_field: "np.ndarray", dry_policy: str = "error") -> None:
        """Recompute conductivity k AND bulk heat capacity Cv of every ground cell from a new LOCAL moisture field,
        then RE-ASSEMBLE the conductance matrix and capacity vector (the previous implementation changed self.k only,
        so the stored matrix, and hence the temperature solve, never saw the change).

        theta_field : (Ny, Nx) volumetric moisture (m3/m3). Only backfill/native cells use it; cable footprints keep
                      their isothermal surface treatment; duct cells keep their constant properties.
        dry_policy  : "error" (default) -> a theta outside the measured conductivity curve or inside an unsampled gap
                      raises ValueError (never interpolated silently); other values are passed through unchanged
                      because the curve guard is a property of the material configuration.
        Background rule: pass only locally measured/evolved moisture, never the background profile.
        """
        g = self.g
        mats = self.cfg["materials"]
        new_k = self.k.copy()
        new_Cv = self.Cv.copy()
        cache = {}
        for i in range(g.Ny):
            for j in range(g.Nx):
                kind = str(self.region[i, j]).split(":")[0]
                if kind not in ("backfill", "native"):
                    continue
                m_ref = self.mat[i, j]
                th = round(float(theta_field[i, j]), 6)
                key = (m_ref, th)
                if key not in cache:
                    M = mats[m_ref]
                    need = (M.get("conductivity", {}).get("type") != "constant"
                            or M.get("heat_capacity", {}).get("type") != "constant_volumetric")
                    cache[key] = (R.conductivity(M, th), R.heat_capacity(M, th, T_CAP_REF)) if need else (new_k[i, j], new_Cv[i, j])
                new_k[i, j], new_Cv[i, j] = cache[key]
        new_k[self.cable_footprint_mask] = 1.0e3
        new_Cv[self.cable_footprint_mask] = 1.0
        self.k, self.Cv = new_k, new_Cv
        T_keep = self.T.copy() if hasattr(self, "T") else None
        T0_keep = self.T_initial.copy() if hasattr(self, "T_initial") else None
        _assemble(self)                      # rebuilds K, C, factorisation cache
        if T_keep is not None:
            self.T = T_keep
            self.T_initial = T0_keep

    def update_k_from_theta(self, theta_field: "np.ndarray") -> None:
        """Backward-compatible name. Now a real update (k and Cv, matrix re-assembled)."""
        self.update_properties(theta_field)

    # ------------------------------------------------------------------ single time step
    def thermal_step(
        self,
        I: float,
        t_old: float,
        t_new: float,
        dt_s: "float | None" = None,
        picard: int = 4,
        C_prev: "np.ndarray | None" = None,
        S_extra: "np.ndarray | None" = None,
    ) -> "np.ndarray":
        """Advance the temperature field from t_old to t_new for a constant current I.

        Parameters
        ----------
        I      : cable current (A).  Scaled per cable by cable load_scale.
        t_old  : start of step (hours).
        t_new  : end of step (hours).
        dt_s   : time step (seconds).  Defaults to (t_new - t_old) * 3600.
        picard : Picard iterations for temperature-dependent conductor loss.
        C_prev : capacity vector that belongs to the OLD temperature (enthalpy form: (C_new T_new - C_prev T_old)/dt).
                 Defaults to the current capacity (valid only when moisture did not change during the step).
        S_extra: extra heat source per node (W per metre of cable route), e.g. liquid-borne enthalpy and latent heat
                 supplied by the moisture solver. Must be zero at fixed nodes.

        Returns
        -------
        T_new : (Ntot,) updated temperature vector (also stored in self.T).

        Background rule: Dirichlet-profile boundary values are evaluated from
        cfg["background"] at t_new -- this is the ONLY path by which background
        conditions enter the domain.  self.T interior cells are never overwritten
        by background values.

        Raises
        ------
        RuntimeError if self.T has not been set (call initialise() first).
        RuntimeError if Picard iteration does not converge.
        """
        if not hasattr(self, "T"):
            raise RuntimeError("Call model.initialise(t0) before thermal_step().")
        g = self.g
        if dt_s is None:
            dt_s = (t_new - t_old) * 3600.0

        lu = _lu(self, dt_s)
        free = self.free
        scales = [float(c.get("load_scale", 1.0)) for c in self.cfg["cables"]]
        Ic = [I * s for s in scales]
        cond_w = [
            ch["area"][ch["is_cond"]] / ch["area"][ch["is_cond"]].sum()
            for ch in self.chains
        ]
        TD_new = _fixed_values(self, t_new) if len(self.fixed_idx) else np.zeros(0)
        bnd = _bnd_rhs(self, t_new)
        fixed_rhs = (-(self.K_FD @ TD_new)) if self.K_FD is not None else 0.0

        Tn = self.T.copy()
        Tf = Tn[free].copy()
        converged = False
        for _ in range(picard):
            Tc = [
                float((Tn[ch["idx"][ch["is_cond"]]] * w).sum())
                for ch, w in zip(self.chains, cond_w)
            ]
            S, _gen = _sources(self, Ic, Tc, 0.5 * (t_old + t_new))
            if S_extra is not None:
                S = S + S_extra
            Cold = self.C if C_prev is None else C_prev
            rhs = (Cold[free] / dt_s) * self.T[free] + S[free] + bnd[free] + fixed_rhs
            Tf = lu.solve(rhs)
            last_res = float(np.max(np.abs(Tf - Tn[free])))
            if last_res < 1e-8:
                converged = True
                Tn[free] = Tf
                if len(self.fixed_idx):
                    Tn[self.fixed_idx] = TD_new
                break
            Tn[free] = Tf
            if len(self.fixed_idx):
                Tn[self.fixed_idx] = TD_new

        if not converged:
            residual = last_res
            raise RuntimeError(
                f"thermal_step: Picard iteration did not converge at t={t_new:.3f} h "
                f"(I={I:.1f} A, max_residual={residual:.2e}). "
                "Reduce dt_s or increase picard."
            )

        Tc=[float((Tn[ch["idx"][ch["is_cond"]]]*w).sum()) for ch,w in zip(self.chains,cond_w)]
        final_source,_=_sources(self,Ic,Tc,0.5*(t_old+t_new))
        if S_extra is not None:final_source=final_source+S_extra
        Cold=self.C if C_prev is None else C_prev
        residual=self.C*Tn-Cold*self.T-dt_s*(final_source+bnd-self.K@Tn)
        scale=np.maximum.reduce([np.abs(Cold*self.T),np.abs(dt_s*final_source),np.ones(self.Ntot)])
        if np.any(np.abs(residual[free])>np.maximum(1e-5,1e-9*scale[free])):
            raise RuntimeError("thermal_step: local energy residual exceeds tolerance")
        self.thermal_diagnostics=dict(local_energy_residual_max_J_per_m=float(np.abs(residual[free]).max()),
                                      energy_residual_J_per_m=float(residual[free].sum()))
        self.T = Tn
        return self.T

    # ------------------------------------------------------------------ conductor temperature
    def conductor_temperatures(self) -> dict:
        """Return {cable_id: T_conductor_C} from the current self.T.

        Uses conductivity-weighted average of conductor-layer nodes.
        """
        if not hasattr(self, "T"):
            raise RuntimeError("Call initialise() before conductor_temperatures().")
        out = {}
        for ch in self.chains:
            w = ch["area"][ch["is_cond"]] / ch["area"][ch["is_cond"]].sum()
            out[ch["cable"]["cable_id"]] = float(
                (self.T[ch["idx"][ch["is_cond"]]] * w).sum()
            )
        return out

    def surface_temperatures(self):
        """Physical outer-jacket mean temperatures, before contact/footprint corrections."""
        if hasattr(self,"angular_sectors"):
            from soilsens.src.physics.angular_cable import sector_surface_temperatures
            values=sector_surface_temperatures(self,self.T)
            return {ch["cable"]["cable_id"]:float(np.mean(t)) for ch,t in zip(self.chains,values)}
        out={}
        for ch in self.chains:
            q=ch["G_surf"]*(self.T[ch["idx"][-1]]-self.T[:self.g.N][ch["foot"].ravel()].mean())
            out[ch["cable"]["cable_id"]]=float(self.T[ch["idx"][-1]]-q/ch["G_surf_raw"])
        return out

    def conductor_hotspot_temperatures(self):
        """Maximum physical conductor-node T; optional angular assessment observable."""
        return {ch["cable"]["cable_id"]:float(self.T[ch["idx"][ch["is_cond"]]].max()) for ch in self.chains}

    # ------------------------------------------------------------------ temperature field on grid
    def T_field(self) -> "np.ndarray":
        """Return the ground temperature as a (Ny, Nx) array from self.T."""
        if not hasattr(self, "T"):
            raise RuntimeError("Call initialise() before T_field().")
        if hasattr(self,"angular_sectors"):
            from soilsens.src.physics.angular_cable import paint_field
            return paint_field(self,self.T)
        return self.T[: self.g.N].reshape(self.g.Ny, self.g.Nx)



def _display_field(m,T):
    if hasattr(m,"angular_sectors"):
        from soilsens.src.physics.angular_cable import paint_field
        return paint_field(m,T)
    return T[:m.g.N].reshape(m.g.Ny,m.g.Nx)


def _series_at(s, t):
    return R._series_lin(t, s)


# Cable footprints are painted on a Cartesian grid, so their area (and hence the radius at which the ground starts) is snapped to the
# cell size: r_eff = sqrt(A_cells / pi) differs from the true outer radius r_s (large at coarse cells, and non-monotone in the mesh).
# With FOOTPRINT_AREA_CORRECTION the missing/extra radial conduction resistance ln(r_eff/r_s)/(2 pi k_ring) between the cable surface and
# the isothermal footprint is added to G_surf (series), so the ground sees the cable at its true radius to first order.  Default OFF
# (historical behaviour, kept for reproducibility); the CoupledModel switches it on explicitly.
FOOTPRINT_AREA_CORRECTION = False


def build_model(cfg, refine=1.0, footprint_correction=None, angular_sectors=None):
    footprint_correction = FOOTPRINT_AREA_CORRECTION if footprint_correction is None else bool(footprint_correction)
    R.validate_config(cfg)
    if "cross_section_2d" not in cfg["solver_support"]:
        raise NotImplementedError(f"case {cfg['case_id']}: cross_section_2d not in solver_support {cfg['solver_support']}")
    if cfg.get("status") == "schema_example_only":
        raise NotImplementedError("schema_example_only configuration must not be run")
    cs = cfg["domain"].get("cross_section")
    if cs is None:
        raise R.ConfigError("domain.cross_section required for the 2D solver")
    mats = cfg["materials"]; inst = cfg["installation"]; ls = cfg["local_state"]
    x0, x1, H = val(cs["x_min_m"]), val(cs["x_max_m"]), val(cs["depth_max_m"])
    hf, hm = cs["h_fine_m"] / refine, cs["h_max_m"]
    hmy = float(cs.get("h_max_y_m", hm))
    if not np.isfinite(hmy) or hmy <= 0:
        raise R.ConfigError("h_max_y_m must be positive and finite")
    # geometry objects
    ducts = {d["duct_id"]: d for d in inst.get("ducts", [])}
    fine_x, fine_y = [], []
    cable_pos = []
    for cab in cfg["cables"]:
        pos = cab["position"]
        if pos["depth_reference"] != "cable_axis_below_grade":
            raise R.ConfigError("2D solver needs depth_reference = cable_axis_below_grade for every cable")
        cable_pos.append((val(pos["x_m"]), val(pos["depth_m"])))
    for did, d in ducts.items():
        cx, cy = val(d["centre_x_m"]), val(d["centre_depth_m"]); ro = val(d["inner_diameter_m"]) / 2 + val(d["wall_m"])
        fine_x.append((cx - ro - 0.01, cx + ro + 0.01)); fine_y.append((cy - ro - 0.01, cy + ro + 0.01))
    for (cx, cy), cab in zip(cable_pos, cfg["cables"]):
        rs = val(cfg["cable_types"][cab["cable_type"]]["layers"][-1]["r_outer_m"])
        fine_x.append((cx - rs - 0.01, cx + rs + 0.01)); fine_y.append((cy - rs - 0.01, cy + rs + 0.01))
    for i, (cab, (cx, cy)) in enumerate(zip(cfg["cables"], cable_pos)):
        rs = val(cfg["cable_types"][cab["cable_type"]]["layers"][-1]["r_outer_m"])
        if cx-rs < x0 or cx+rs > x1 or cy-rs < 0 or cy+rs > H:
            raise R.ConfigError(f"cable {cab['cable_id']} lies outside the domain")
        if cab.get("duct_ref"):
            duct = ducts[cab["duct_ref"]]
            distance = math.hypot(cx-val(duct["centre_x_m"]), cy-val(duct["centre_depth_m"]))
            if distance+rs > val(duct["inner_diameter_m"])/2+1e-10:
                raise R.ConfigError(f"cable {cab['cable_id']} does not fit inside its duct")
        for j in range(i):
            other = cfg["cables"][j]
            rr = val(cfg["cable_types"][other["cable_type"]]["layers"][-1]["r_outer_m"])
            if math.hypot(cx-cable_pos[j][0],cy-cable_pos[j][1]) < rs+rr-1e-10:
                raise R.ConfigError(f"cables {other['cable_id']} and {cab['cable_id']} overlap")
    for hb in inst.get("heat_bodies", []):
        cx, cy, rr = val(hb["centre_x_m"]), val(hb["centre_depth_m"]), val(hb["radius_m"])
        fine_x.append((cx - rr - 0.01, cx + rr + 0.01)); fine_y.append((cy - rr - 0.01, cy + rr + 0.01))
    xe = graded_edges(x0, x1, fine_x, hf, hm); ye = graded_edges(0.0, H, fine_y, hf, hmy)
    if "h_max_y_m" in cs:
        # The legacy edge generator merges a short last cell. Respect an
        # explicitly requested strict vertical cap without changing old grids.
        ye = np.concatenate([np.linspace(left, right, max(1, int(np.ceil((right-left)/hmy-1e-10)))+1)[:-1]
                             for left,right in zip(ye[:-1],ye[1:])] + [np.array([ye[-1]])])
    g = Grid(xe, ye)
    # material assignment per ground cell (priority: footprints > duct wall > duct interior > backfill rectangle > native)
    mat = np.empty((g.Ny, g.Nx), dtype=object)
    region = np.empty((g.Ny, g.Nx), dtype=object)
    mat[:] = inst["native_soil"]["material_ref"]; region[:] = "native"
    bf = inst["backfill"]
    if bf["shape"] == "rectangle":
        bx, bw = val(bf.get("centre_offset_m", {"value": 0.0})), val(bf["width_m"])
        top = val(bf["top_depth_m"]) if "top_depth_m" in bf else 0.0
        inb = (g.X >= bx - bw / 2) & (g.X <= bx + bw / 2) & (g.Y >= top) & (g.Y <= top + val(bf["height_m"]))
        mat[inb] = bf["material_ref"]; region[inb] = "backfill"
    elif bf["shape"] == "circle_equivalent":
        raise NotImplementedError("circle_equivalent backfill is a radial approximation; give a rectangle for the 2D solver")
    wall_cells = {}
    for did, d in ducts.items():
        cx, cy = val(d["centre_x_m"]), val(d["centre_depth_m"]); ri = val(d["inner_diameter_m"]) / 2; ro = ri + val(d["wall_m"])
        dist = np.hypot(g.X - cx, g.Y - cy)
        inside = dist < ri; wall = (dist >= ri) & (dist <= ro)
        mat[inside] = d["interior_material_ref"]; region[inside] = f"duct_interior:{did}"
        mat[wall] = d["wall_material_ref"]; region[wall] = f"duct_wall:{did}"
        wall_cells[did] = (wall, dist, ro, ri)
    # fixed-temperature regions and heat bodies
    fixed = np.zeros((g.Ny, g.Nx), bool); fixed_T = {}
    for fr in inst.get("fixed_temperature_regions", []):
        dist = np.hypot(g.X - val(fr["centre_x_m"]), g.Y - val(fr["centre_depth_m"]))
        m = dist > val(fr["radius_m"])
        fixed |= m; fixed_T[fr["name"]] = (m, fr["temperature_C"])
    bodies = []
    for hb in inst.get("heat_bodies", []):
        dist = np.hypot(g.X - val(hb["centre_x_m"]), g.Y - val(hb["centre_depth_m"]))
        m = dist <= val(hb["radius_m"])
        mat[m] = hb["material_ref"]; region[m] = f"heat_body:{hb['name']}"
        bodies.append((hb["name"], m, hb["power_W_per_m"]))
    # cable footprints (the region map before footprints are painted is kept: a cable starts in the local state of what surrounds it)
    region_base = region.copy()
    foot = []
    for ci, (cab, (cx, cy)) in enumerate(zip(cfg["cables"], cable_pos)):
        ct = cfg["cable_types"][cab["cable_type"]]
        rs = val(ct["layers"][-1]["r_outer_m"])
        m = (np.hypot(g.X - cx, g.Y - cy) <= rs) & ~fixed
        if m.sum() < 3:
            raise R.ConfigError(f"cable {cab['cable_id']}: footprint has {m.sum()} cells; refine the grid")
        if any(np.any(m & previous) for previous in foot):
            raise R.ConfigError("Cable voxel footprints overlap; refine the grid")
        foot.append(m); region[m] = f"cable:{cab['cable_id']}"
    # cell properties
    th = {"backfill": float(val(ls["backfill"]["theta"])), "native": float(val(ls["native_near"]["theta"]))}
    k = np.empty((g.Ny, g.Nx)); Cv = np.empty((g.Ny, g.Nx))
    cache = {}
    for key in set(map(tuple, np.stack([mat.ravel(), region.ravel()], 1))):
        m_ref, reg = key
        reg_kind = reg.split(":")[0]
        if reg_kind == "cable":
            sel_m = (mat == m_ref) & (region == reg)
            base_kinds = [r.split(":")[0] for r in np.unique(region_base[sel_m])]
            theta = next((th[bk] for bk in base_kinds if bk in th), th.get("backfill"))
        elif reg_kind in th:
            theta = th[reg_kind]
        else:
            theta = th.get("backfill") if mats[m_ref].get("conductivity", {}).get("type") == "measured_curve" else None
        M = mats[m_ref]
        ck = (m_ref, theta)
        if ck not in cache:
            cache[ck] = (R.conductivity(M, theta), R.heat_capacity(M, theta, T_CAP_REF))
        sel = (mat == m_ref) & (region == reg)
        k[sel], Cv[sel] = cache[ck]
    allfoot = np.zeros((g.Ny, g.Nx), bool)
    for m in foot:
        allfoot |= m
    k[allfoot] = 1.0e3; Cv[allfoot] = 1.0          # isothermal, almost massless surface; the cable mass is in the chain
    # chains
    chains = []
    off = g.N
    for ci, cab in enumerate(cfg["cables"]):
        ct = cfg["cable_types"][cab["cable_type"]]
        contact = cab.get("thermal_contact", {})
        R_contact = float(val(contact.get("resistance_K_m_per_W", 0.0)))
        if not math.isfinite(R_contact) or R_contact < 0.0:
            raise R.ConfigError("Cable contact resistance must be finite and nonnegative (K m/W)")
        mats_c = cfg["materials"]
        rin = [0.0]; rout = [val(ct["layers"][0]["r_inner_m"])]; mref = [ct["conductor"]["material_ref"]]; nn = [3]
        for L in ct["layers"]:
            rin.append(val(L["r_inner_m"])); rout.append(val(L["r_outer_m"])); mref.append(L["material_ref"]); nn.append(3)
        nodes_r, areas, ks, Cs, isc = [], [], [], [], []
        edges_all = []
        for a, b, mr, n in zip(rin, rout, mref, nn):
            e = np.linspace(a, b, n + 1) if a == 0.0 else np.geomspace(a, b, n + 1)
            for u, v in zip(e[:-1], e[1:]):
                nodes_r.append(v / math.sqrt(2) if u == 0.0 else math.sqrt(u * v)); edges_all.append((u, v))
                areas.append(math.pi * (v * v - u * u)); ks.append(R.conductivity(mats_c[mr], None)); Cs.append(R.heat_capacity(mats_c[mr], None) * areas[-1])
                isc.append(a == 0.0)
        nodes_r, areas, ks, Cs, isc = map(np.array, (nodes_r, areas, ks, Cs, isc))
        n_c = len(nodes_r)
        Gc = np.zeros(n_c - 1)
        for i in range(n_c - 1):
            rf = edges_all[i][1]
            Gc[i] = 2 * math.pi / (math.log(rf / nodes_r[i]) / ks[i] + math.log(nodes_r[i + 1] / rf) / ks[i + 1])
        r_s = edges_all[-1][1]
        G_surf = 2 * math.pi * ks[-1] / math.log(r_s / nodes_r[-1])
        G_surf_raw = G_surf; r_eff = math.sqrt(float((g.DX * g.DY)[foot[ci]].sum()) / math.pi); R_corr = 0.0
        if footprint_correction:
            from scipy.ndimage import binary_dilation
            ring = binary_dilation(foot[ci], iterations=1) & ~allfoot & ~fixed
            k_ring = float(k[ring].mean()) if ring.any() else float(k[~allfoot].mean())
            R_corr = math.log(r_eff / r_s) / (2 * math.pi * k_ring)
            if 1.0 / G_surf + R_corr > 0:
                G_surf = 1.0 / (1.0 / G_surf + R_corr)
            else:
                R_corr = 0.0
        chains.append(dict(cable=cab, ct=ct, idx=np.arange(off, off + n_c), G=Gc, G_surf=G_surf, C=Cs, area=areas, is_cond=isc, foot=foot[ci], n=n_c,
                           radial_nodes_m=nodes_r.copy(), radial_edges_m=np.asarray(edges_all), radial_conductivity_W_mK=ks.copy(), G_surf_raw=G_surf_raw, r_eff_m=r_eff, r_s_m=r_s, R_contact=R_contact, R_footprint_corr=R_corr, footprint_correction=footprint_correction))
        off += n_c
    Ntot = off
    mdl = Model()
    mdl.__dict__.update(dict(cfg=cfg, g=g, mat=mat, region=region, k=k, Cv=Cv, fixed=fixed, fixed_T=fixed_T, bodies=bodies, foot=foot,
                             chains=chains, Ntot=Ntot, theta=th, region_base=region_base, ducts=ducts, wall_cells=wall_cells, cs=cs))
    if angular_sectors is not None:
        from soilsens.src.physics.angular_cable import activate
        activate(mdl,angular_sectors)
    _assemble(mdl)
    return mdl


def _assemble(m):
    # Recompute geometry corrections whenever moisture changes the ring conductivity.
    from scipy.ndimage import binary_dilation
    for ch in m.chains:
        correction=0.
        if ch.get("footprint_correction",False):
            ring=binary_dilation(ch["foot"]) & ~m.cable_footprint_mask & ~m.fixed
            conductivity=float(m.k[ring].mean()) if ring.any() else float(m.k[~m.cable_footprint_mask].mean())
            correction=math.log(ch["r_eff_m"]/ch["r_s_m"])/(2*math.pi*conductivity)
            if 1/ch["G_surf_raw"]+correction<=0:
                raise R.ConfigError("Footprint correction gives nonpositive resistance; refine geometry")
        ch["R_footprint_corr"]=correction
        ch["G_surf"]=1/(1/ch["G_surf_raw"]+correction+ch.get("R_contact",0.))

    g = m.g; k = m.k
    if hasattr(m,"angular_sectors"):m.Cv[m.cable_footprint_mask]=0.
    ID = g.idx()
    rows, cols, vals = [], [], []
    # horizontal links
    GxL = g.DY[:, :-1] / (g.DX[:, :-1] / (2 * k[:, :-1]) + g.DX[:, 1:] / (2 * k[:, 1:]))
    if hasattr(m,"angular_sectors"):
        GxL=np.where(m.cable_footprint_mask[:,:-1]|m.cable_footprint_mask[:,1:],0.,GxL)
    a, b = ID[:, :-1].ravel(), ID[:, 1:].ravel(); gv = GxL.ravel()
    rows += [a, b, a, b]; cols += [a, b, b, a]; vals += [gv, gv, -gv, -gv]
    GyL = g.DX[:-1, :] / (g.DY[:-1, :] / (2 * k[:-1, :]) + g.DY[1:, :] / (2 * k[1:, :]))
    if hasattr(m,"angular_sectors"):
        GyL=np.where(m.cable_footprint_mask[:-1,:]|m.cable_footprint_mask[1:,:],0.,GyL)
    a, b = ID[:-1, :].ravel(), ID[1:, :].ravel(); gv = GyL.ravel()
    rows += [a, b, a, b]; cols += [a, b, b, a]; vals += [gv, gv, -gv, -gv]
    # boundary conductances to Dirichlet-profile boundaries
    bnd = {}
    cs = m.cs
    side_G = {"top": 2 * k[0, :] * g.dx / g.dy[0], "bottom": 2 * k[-1, :] * g.dx / g.dy[-1],
              "left": 2 * k[:, 0] * g.dy / g.dx[0], "right": 2 * k[:, -1] * g.dy / g.dx[-1]}
    side_cells = {"top": ID[0, :], "bottom": ID[-1, :], "left": ID[:, 0], "right": ID[:, -1]}
    side_xy = {"top": (g.xc, np.zeros(g.Nx)), "bottom": (g.xc, np.full(g.Nx, g.ye[-1])), "left": (np.full(g.Ny, g.xe[0]), g.yc), "right": (np.full(g.Ny, g.xe[-1]), g.yc)}
    bdiag = np.zeros(g.N)
    m.bnd = []
    for side in ("top", "bottom", "left", "right"):
        if cs[side] == "dirichlet_profile":
            cells = side_cells[side]; Gv = side_G[side]
            ok = ~m.fixed.ravel()[cells]
            np.add.at(bdiag, cells[ok], Gv[ok])
            m.bnd.append((side, cells[ok], Gv[ok], side_xy[side][0][ok], side_xy[side][1][ok]))
    rows.append(np.arange(g.N)); cols.append(np.arange(g.N)); vals.append(bdiag)
    # cable chains: the optional polar network has the same physical layer data.
    if hasattr(m,"angular_sectors"):
        from soilsens.src.physics.angular_cable import append_links
        append_links(m,rows,cols,vals)
    for ch in m.chains:
        if hasattr(m,"angular_sectors"):continue
        ii = ch["idx"]
        for i in range(ch["n"] - 1):
            G = ch["G"][i]; a_, b_ = ii[i], ii[i + 1]
            rows += [np.array([a_]), np.array([b_]), np.array([a_]), np.array([b_])]; cols += [np.array([a_]), np.array([b_]), np.array([b_]), np.array([a_])]
            vals += [np.array([G]), np.array([G]), np.array([-G]), np.array([-G])]
        fc = ID[ch["foot"]].ravel(); gs = ch["G_surf"] / len(fc); last = ii[-1]
        rows += [np.full(len(fc), last), fc, np.full(len(fc), last), fc]; cols += [np.full(len(fc), last), fc, fc, np.full(len(fc), last)]
        vals += [np.full(len(fc), gs), np.full(len(fc), gs), np.full(len(fc), -gs), np.full(len(fc), -gs)]
    r_, c_, v_ = np.concatenate(rows), np.concatenate(cols), np.concatenate(vals)
    K = sp.coo_matrix((v_, (r_, c_)), shape=(m.Ntot, m.Ntot)).tocsr()
    Cvec = np.zeros(m.Ntot)
    Cvec[:g.N] = (m.Cv * g.DX * g.DY).ravel()
    for ch in m.chains:
        Cvec[ch["idx"]] = ch["C"]
    fixed_idx = np.where(np.r_[m.fixed.ravel(), np.zeros(m.Ntot - g.N, bool)])[0]
    free_idx = np.setdiff1d(np.arange(m.Ntot), fixed_idx)
    m.K, m.C, m.free, m.fixed_idx = K, Cvec, free_idx, fixed_idx
    m.K_FF = K[free_idx][:, free_idx].tocsc()
    m.K_FD = K[free_idx][:, fixed_idx].tocsc() if len(fixed_idx) else None
    m.Gsum_FD = -np.asarray(m.K_FD.sum(axis=1)).ravel() if m.K_FD is not None else np.zeros(len(free_idx))
    m.pos_in_free = -np.ones(m.Ntot, int); m.pos_in_free[free_idx] = np.arange(len(free_idx))
    m._lu = {}


# ----------------------------------------------------------------------------------------------- background and sources
def background_T(cfg, y, t):
    """undisturbed background temperature at depth y (scalar or array) and time t, linear in depth between profile depths."""
    bg = cfg["background"]
    if "temperature_profile" in bg:
        p = bg["temperature_profile"]
        d = np.asarray(p["depths_m"], float); tt = np.asarray(p["t_h"], float); V = np.asarray(p["values"], float)
        vals = np.array([np.interp(t, tt, V[i]) for i in range(len(d))])
        return np.interp(y, d, vals)
    return np.full_like(np.asarray(y, float), float(R._series_lin(t, bg["temperature"])))


def _bnd_rhs(m, t):
    b = np.zeros(m.Ntot)
    for side, cells, Gv, xs, ys in m.bnd:
        b[cells] += Gv * background_T(m.cfg, ys, t)
    return b


def _fixed_values(m, t):
    T = np.zeros(m.Ntot)
    g = m.g
    for name, (mask, ser) in m.fixed_T.items():
        T[np.where(mask.ravel())[0]] = float(R._series_lin(t, ser))
    return T[m.fixed_idx]


def _sources(m, I_by_cable, Tc_by_cable, t):
    S = np.zeros(m.Ntot); gen = 0.0
    g = m.g
    for ch, I, Tc in zip(m.chains, I_by_cable, Tc_by_cable):
        S_c = _chain_source(ch, I, Tc)
        S[ch["idx"]] += S_c; gen += S_c.sum()
    for name, mask, ser in m.bodies:
        P = float(R._series_lin(t, ser))
        cells = np.where(mask.ravel())[0]
        w = (g.DX * g.DY).ravel()[cells]; S[cells] += P * w / w.sum(); gen += P
    return S, gen


def _chain_source(ch, I, Tc):
    ct = ch["ct"]
    qc = R.conductor_loss_per_m(ct, I, Tc)
    lam1 = float(val(ct["losses"].get("screen_loss_factor_lambda1", {"value": 0.0})))
    qd = float(val(ct["losses"]["dielectric_W_per_m"]))
    if lam1 != 0.0 or qd != 0.0:
        raise NotImplementedError("2D solver: screen and dielectric losses need a layer assignment; keep them zero until specified")
    S = np.zeros(ch["n"])
    isc = ch["is_cond"]
    S[isc] = qc * ch["area"][isc] / ch["area"][isc].sum()
    return S


# ----------------------------------------------------------------------------------------------- simulation
class _RefinedThermalSolve:
    """Reuse a nearby-duration LU as a preconditioner, solving the ACTUAL system.

    No rounded-duration matrix is accepted as the physical equation. Residual
    corrections use the requested duration; a fresh exact LU is the fallback.
    """
    def __init__(self,factor,capacity_rate,conductance):
        self.factor=factor;self.capacity_rate=capacity_rate;self.conductance=conductance
        self.absolute_conductance=abs(conductance)

    def solve(self,rhs):
        value=self.factor.solve(rhs)
        for _ in range(4):
            residual=rhs-self.capacity_rate*value-self.conductance@value
            backward_scale=np.abs(rhs)+np.abs(self.capacity_rate*value)+self.absolute_conductance@np.abs(value)
            tolerance=8*np.finfo(float).eps*backward_scale+1e-13*max(float(np.max(np.abs(rhs))),1.)
            if np.all(np.abs(residual)<=tolerance):
                return value
            value+=self.factor.solve(residual)
        exact=(sp.diags(self.capacity_rate)+self.conductance).tocsc()
        return splu(exact).solve(rhs)


def _lu(m, dt_s):
    if not np.isfinite(dt_s) or dt_s<=0:
        raise ValueError("Positive finite thermal timestep required")
    # Tiny steps have exact keys. Ordinary nearby steps may SHARE ONLY A
    # PRECONDITIONER; their RHS/matrix/energy equations retain exact durations.
    key=float(dt_s) if dt_s<1e-3 else round(float(dt_s),6)
    if key not in m._lu:
        A=(sp.diags(m.C[m.free]/dt_s)+m.K_FF).tocsc()
        if len(m._lu)>=8:m._lu.pop(next(iter(m._lu)))
        m._lu[key]=(float(dt_s),splu(A))
    cached_dt,factor=m._lu[key]
    if cached_dt==dt_s:return factor
    return _RefinedThermalSolve(factor,m.C[m.free]/dt_s,m.K_FF)


def initial_state(m, t0):
    g = m.g
    T = np.zeros(m.Ntot)
    T[:g.N] = background_T(m.cfg, g.Y, t0).ravel()
    ls = m.cfg["local_state"]
    ref_depth = float(val(m.cfg["installation"]["burial"]["depth_m"]))
    bg_ref = float(background_T(m.cfg, ref_depth, t0))
    for reg, key in (("backfill", "backfill"), ("native", "native_near")):
        off = float(val(ls[key]["T_initial_C"])) - bg_ref
        sel = (m.region_base == reg).ravel()
        T[:g.N][sel] += off
    for ch in m.chains:
        T[ch["idx"]] = T[:g.N][np.where(ch["foot"].ravel())[0]].mean()
    for ii in range(len(m.fixed_idx)):
        pass
    T[m.fixed_idx] = _fixed_values(m, t0) if len(m.fixed_idx) else T[m.fixed_idx]
    return T


def region_masks(m):
    g = m.g
    out = {}
    for rname in sorted(set(m.region.ravel())):
        out[rname] = np.where((m.region == rname).ravel())[0]
    return out


def probe_value(m, p, T):
    g = m.g
    if p["kind"] == "point":
        i = int(np.argmin(np.abs(g.xc - p["x_m"]))); j = int(np.argmin(np.abs(g.yc - p["depth_m"])))
        return float(T[j * g.Nx + i])
    if p["kind"] == "column_x":
        i = int(np.argmin(np.abs(g.xc - p["x_m"]))); j = int(np.argmin(np.abs(g.yc - p["depth_m"])))
        return float(T[j * g.Nx + i])
    wall, dist, ro, ri = m.wall_cells[p["duct_id"]]
    if p["kind"] == "duct_wall_mean":
        sel = wall.ravel()
    else:  # outer ring: wall cells within one fine cell of the outer radius
        sel = (wall & (dist >= ro - 1.5 * m.cs["h_fine_m"])).ravel()
        if sel.sum() == 0:
            sel = wall.ravel()
    return float(T[:g.N][sel].mean())


def simulate(cfg, dt_s=600.0, refine=1.0, future_current_A=None, include_history=False, picard=40, model=None):
    m = model or build_model(cfg, refine)
    g = m.g
    hist = cfg["loading"]["previous"]["current_A"]; fut = cfg["loading"]["future"]["current_A"]
    t_hist0, t0, t_end = float(hist["t_h"][0]), float(fut["t_h"][0]), float(fut["t_h"][-1])
    if t_hist0 >= t0:
        raise R.ConfigError("previous loading must start before the assessment window")
    warnings = []
    if len(m.chains) and (t0 - t_hist0) < 72.0:
        warnings.append(f"previous-load history is only {t0 - t_hist0:.0f} h")
    T = initial_state(m, t_hist0)
    lu = _lu(m, dt_s)
    free = m.free; Gsum = m.Gsum_FD
    bg=cfg["background"]
    bg_times=bg["temperature_profile"]["t_h"] if "temperature_profile" in bg else bg["temperature"]["t_h"]
    t_grid=R.event_time_grid(t_hist0,t_end,dt_s,list(hist["t_h"])+list(fut["t_h"])+list(bg_times))
    probes = cfg.get("probes", [])
    rows = []
    gen_cum = out_cum = stored_cum = 0.0
    gen_a0 = out_a0 = stored_a0 = None
    scales = [float(c.get("load_scale", 1.0)) for c in cfg["cables"]]
    foot_flat = [np.where(ch["foot"].ravel())[0] for ch in m.chains]
    cond_w = [ch["area"][ch["is_cond"]] / ch["area"][ch["is_cond"]].sum() for ch in m.chains]
    for n in range(1, len(t_grid)):
        t_old, t_new = t_grid[n - 1], t_grid[n]; tm = 0.5 * (t_old + t_new)
        step_s=(t_new-t_old)*3600.
        lu=_lu(m,step_s)
        if tm < t0:
            Ibase = float(R._series_hold(tm, hist))
        else:
            Ibase = float(R._series_hold(tm, fut)) if future_current_A is None else float(future_current_A)
        Ic = [Ibase * s for s in scales]
        TD_new = _fixed_values(m, t_new) if len(m.fixed_idx) else np.zeros(0)
        bnd = _bnd_rhs(m, t_new)
        fixed_rhs = (-(m.K_FD @ TD_new)) if m.K_FD is not None else 0.0
        Tn = T.copy()
        done = False
        for _ in range(picard):
            Tc = [float((Tn[ch["idx"][ch["is_cond"]]] * w).sum()) for ch, w in zip(m.chains, cond_w)]
            S, gen = _sources(m, Ic, Tc, tm)
            rhs = (m.C[free] / step_s) * T[free] + S[free] + bnd[free] + fixed_rhs
            Tf = lu.solve(rhs)
            done = np.max(np.abs(Tf - Tn[free])) < 1e-8
            Tn[free] = Tf
            if len(m.fixed_idx):
                Tn[m.fixed_idx] = TD_new
            if done:
                break
        if not done:
            raise RuntimeError(f"simulate: Picard iteration did not converge at t={t_new:g} h")
        Tc = [float((Tn[ch["idx"][ch["is_cond"]]] * w).sum()) for ch, w in zip(m.chains, cond_w)]
        S, gen = _sources(m, Ic, Tc, tm)
        equation_residual=m.C*(Tn-T)-step_s*(S+bnd-m.K@Tn)
        energy_scale=np.maximum.reduce([np.abs(m.C*T),np.abs(step_s*S),np.ones(m.Ntot)])
        if np.any(np.abs(equation_residual[free])>np.maximum(1e-5,1e-9*energy_scale[free])):
            raise RuntimeError(f"simulate: local energy residual exceeds tolerance at t={t_new:g} h")
        # heat leaving: Dirichlet-profile boundaries + fixed cells
        out_b = 0.0
        for side, cells, Gv, xs, ys in m.bnd:
            out_b += float((Gv * (Tn[cells] - background_T(cfg, ys, t_new))).sum())
        out_f = float(Gsum @ Tn[free] - (-(m.K_FD @ TD_new)).sum()) if m.K_FD is not None else 0.0
        out = out_b + out_f
        dE = float((m.C * (Tn - T))[free].sum())
        gen_cum += gen * step_s; out_cum += out * step_s; stored_cum += dE
        in_window = t_new >= t0 - 1e-9
        if in_window and gen_a0 is None:
            gen_a0, out_a0, stored_a0 = gen_cum, out_cum, stored_cum
        T = Tn
        if in_window or include_history:
            rec = dict(t_h=t_new, I_A=Ibase, heat_generated_W_per_m=gen, heat_out_boundaries_W_per_m=out_b, heat_out_fixed_cells_W_per_m=out_f)
            for ch, tc in zip(m.chains, Tc):
                rec[f"T_conductor_{ch['cable']['cable_id']}_C"] = tc
                rec[f"T_surface_{ch['cable']['cable_id']}_C"] = float(_display_field(m,T)[ch['foot']].mean())
            for p in probes:
                rec[f"probe_{p['name']}_C"] = probe_value(m, p, T)
            rec["T_background_at_burial_C"] = float(background_T(cfg, float(val(cfg["installation"]["burial"]["depth_m"])), t_new))
            if gen_a0 is not None:
                rec["energy_balance_residual_J_per_m"] = (gen_cum - gen_a0) - (stored_cum - stored_a0) - (out_cum - out_a0)
                rec["stored_dE_total_J_per_m"] = stored_cum - stored_a0
            rows.append(rec)
    df = pd.DataFrame(rows)
    df.attrs.update(dict(case_id=cfg["case_id"], warnings=warnings, solver="cross_section_2d (thermal only)",
                         moisture="scenario/measured local states; moisture transport NOT implemented; no dry-out time is computed",
                         grid=dict(Nx=g.Nx, Ny=g.Ny, cells=g.N, nodes=m.Ntot), total_generated_J_per_m=gen_cum, total_stored_J_per_m=stored_cum,
                         total_out_J_per_m=out_cum, theta=m.theta))
    return df


def steady_state(cfg, currents_A, refine=1.0, picard=60, model=None, t_ref=0.0):
    """steady solution at constant currents (one per cable) with boundaries evaluated at t_ref."""
    m = model or build_model(cfg, refine)
    g = m.g
    free = m.free
    A = m.K_FF.tocsc()
    lu = splu(A)
    TD = _fixed_values(m, t_ref) if len(m.fixed_idx) else np.zeros(0)
    bnd = _bnd_rhs(m, t_ref)
    fixed_rhs = (-(m.K_FD @ TD)) if m.K_FD is not None else 0.0
    T = initial_state(m, t_ref)
    cond_w = [ch["area"][ch["is_cond"]] / ch["area"][ch["is_cond"]].sum() for ch in m.chains]
    done = False
    for _ in range(picard):
        Tc = [float((T[ch["idx"][ch["is_cond"]]] * w).sum()) for ch, w in zip(m.chains, cond_w)]
        S, gen = _sources(m, currents_A, Tc, t_ref)
        Tf = lu.solve(S[free] + bnd[free] + fixed_rhs)
        done = np.max(np.abs(Tf - T[free])) < 1e-9
        T[free] = Tf
        if len(m.fixed_idx):
            T[m.fixed_idx] = TD
        if done:
            break
    if not done:
        raise RuntimeError("steady_state: Picard iteration did not converge")
    return T, m
