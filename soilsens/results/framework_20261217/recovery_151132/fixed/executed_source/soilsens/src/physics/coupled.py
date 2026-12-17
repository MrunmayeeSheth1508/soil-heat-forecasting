"""physics/coupled.py - coupled heat + water model on the 2D cross-section, and the whole-horizon current search for it.

Sequence per step (first-order sequential coupling, as in V4 section 16.7):
    1. water step with the OLD temperature field  -> new local theta, liquid-borne enthalpy, latent heat source
    2. new theta -> new conductivity and bulk heat capacity (matrix RE-ASSEMBLED; capacity change is enthalpy-consistent)
    3. thermal step with C_prev (old capacity), electrical heat, water/latent source
Background conditions enter only through (a) the initial profile, (b) the temperature boundary, (c) the hydraulic head
boundary on the sides/bottom and, optionally, (d) a surface flux. Local cell states are never overwritten.

Scope statement carried into every result (see COUPLED_SCOPE): reduced model; closed surface unless a surface model is
enabled; no soil shrinkage / contact-resistance change; thermal-liquid effect optional; proxy hydraulic parameters for the
native soil. This is a calculated assessment under those assumptions, not a measured rating.
"""
from __future__ import annotations

import copy
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

PHYS = Path(__file__).resolve().parents[3] / "proposal" / "code" / "07_local_ground_model"
if str(PHYS) not in sys.path:
    sys.path.insert(0, str(PHYS))
import cross_section_thermal_solver as X2D      # noqa: E402
import radial_thermal_solver as R               # noqa: E402

from . import angular_cable as ANG
from . import hydro as H                        # noqa: E402

FORMULATION_VERSION = "conservative_phase_enthalpy_v5_owned_materials"
TRANSACTION_CONTRACT_VERSION = "all_exits_restore_v2"
NUMERICAL_EXECUTION_VERSION = "bounded_nested_newton_v1"
T_CAP_REF = X2D.T_CAP_REF
COUPLED_SCOPE = ("reduced coupled heat-liquid-vapour model on the 2D cross-section; first-order sequential coupling; surface is closed "
                 "unless a surface model is enabled; no shrinkage or moisture-dependent contact resistance; native-soil hydraulic "
                 "parameters are a declared proxy; calculated under stated assumptions, not a measured or certified rating")


class CoupledInstability(RuntimeError):
    """The sequential heat-water coupling produced a non-physical state."""


class DryRangeUnsupported(RuntimeError):
    """Local moisture left the range over which the material's measured conductivity curve is defined (or entered a gap)."""


class PropertyTables:
    """k(theta) and Cv(theta) per material from the configured relations, evaluated vectorised. Gaps / out-of-range -> invalid."""

    def __init__(self, materials: dict, phi_max=0.6, n=1500):
        self.th = np.linspace(0.0005, phi_max, n)
        if any(M.get("conductivity",{}).get("dry_extension")=="constant_to_zero" for M in materials.values()):
            self.th=np.r_[np.geomspace(1e-8,self.th[0],40)[:-1],self.th]
        n=len(self.th)
        self.k, self.C, self.ok = {}, {}, {}
        for name, M in materials.items():
            needs = M.get("conductivity", {}).get("type") != "constant" or M.get("heat_capacity", {}).get("type") != "constant_volumetric"
            if not needs:
                continue
            k = np.full(n, np.nan); C = np.full(n, np.nan)
            for i, t in enumerate(self.th):
                try:
                    k[i] = R.conductivity(M, float(t)); C[i] = R.heat_capacity(M, float(t), T_CAP_REF)
                except (ValueError, R.ConfigError):
                    pass
            valid = np.isfinite(k)
            ok = valid.copy(); ok[1:] &= valid[:-1]; ok[:-1] &= valid[1:]
            self.k[name] = np.where(valid, k, np.interp(self.th, self.th[valid], k[valid]) if valid.any() else 0.0)
            self.C[name] = np.where(np.isfinite(C), C, np.interp(self.th, self.th[valid], C[valid]) if valid.any() else 0.0)
            self.ok[name] = ok

    def evaluate(self, name, theta):
        i = np.clip(np.searchsorted(self.th, theta), 1, len(self.th) - 1)
        bad = ~(self.ok[name][i] & self.ok[name][i - 1]) | (theta < self.th[0]) | (theta > self.th[-1])
        return np.interp(theta, self.th, self.k[name]), np.interp(theta, self.th, self.C[name]), bad


@dataclass
class Snapshot:
    T: np.ndarray
    theta: np.ndarray
    u: np.ndarray
    t_h: float
    water_in: float
    surface_state: dict | None = None
    diagnostics: dict = None


class CoupledModel:
    def __init__(self, cfg: dict, hydraulic_map: dict, hydraulic_materials: dict, *, refine=1.0, transport=True, vapour=True,
                 vapour_storage=True, thermal_liquid=False, gravity=True, far_head=None, top_flux=None, theta0=None,
                 theta_native0=None, backfill_init="scenario", surface=None, balanced=True, k_scale=1.0, footprint_correction=True, conductivity_convention="as_measured", property_reference_C=20., thermal_liquid_gain=None, liquid_face="harmonic", angular_sectors=None):
        """hydraulic_map: config material id -> name in hydraulic_materials (HydraulicMaterial).
        surface: optional physics.surface.SurfaceWater; None keeps the top boundary CLOSED (the V4 reduced baseline)."""
        # Own mutable constitutive state: cached material factories may be shared
        # by callers, while experiment-specific coefficients belong to one model.
        hydraulic_materials=copy.deepcopy(hydraulic_materials)
        if conductivity_convention not in ("as_measured","conductive_reference"):
            raise ValueError("Unknown conductivity measurement convention")
        if not np.isfinite(property_reference_C) or not 0.<=property_reference_C<=60.:
            raise ValueError("Property measurement reference must be between 0 and 60 C")
        self.conductivity_convention=conductivity_convention
        self.property_reference_C=float(property_reference_C)
        self.physical_options={} if conductivity_convention=="as_measured" else dict(conductivity_convention=conductivity_convention,property_reference_C=self.property_reference_C)
        if thermal_liquid_gain is not None:self.physical_options["thermal_liquid_gain"]=float(thermal_liquid_gain)
        if liquid_face!="harmonic":self.physical_options["liquid_face"]=liquid_face
        if angular_sectors is not None:self.physical_options["cable_angular_sectors"]=int(angular_sectors)
        self.surface = surface
        self.balanced = balanced
        if surface is not None:
            top_flux = surface.flux
        self.cfg = cfg
        self.footprint_correction = bool(footprint_correction)
        self.th = X2D.build_model(cfg, refine, footprint_correction=footprint_correction,angular_sectors=angular_sectors)
        self.k_scale = float(k_scale)          # sensitivity: uniform multiplier on ground thermal conductivity (1.0 = as configured)
        self._k_base = self.th.k.copy()
        self.transport = transport
        g = self.th.g
        self.g = g
        kinds = np.array([[str(r).split(":")[0] for r in row] for row in self.th.region])
        self.ground = (kinds == "backfill") | (kinds == "native")
        self.kinds = kinds
        names = np.full((g.Ny, g.Nx), None, dtype=object)
        for i in range(g.Ny):
            for j in range(g.Nx):
                if self.ground[i, j]:
                    ref = self.th.mat[i, j]
                    if ref not in hydraulic_map:
                        raise KeyError(f"no hydraulic material mapped for configuration material {ref!r}")
                    names[i, j] = hydraulic_map[ref]
        self.hmat = hydraulic_materials
        self.tables = PropertyTables(cfg["materials"])
        ls = cfg["local_state"]
        th_bf = float(R.val(ls["backfill"]["theta"])); th_ns = float(R.val(ls["native_near"]["theta"]))
        th0 = np.zeros((g.Ny, g.Nx))
        nat = kinds == "native"; bf = kinds == "backfill"
        if theta_native0 is not None:
            th0[nat] = np.broadcast_to(np.asarray(theta_native0(g.Y) if callable(theta_native0) else theta_native0), (g.Ny, g.Nx))[nat]
        else:
            th0[nat] = th_ns
        if backfill_init == "equilibrium":                      # equal pressure head with the native soil of the same row
            for nm in {names[i, j] for i, j in zip(*np.where(bf))}:
                m = bf & (np.vectorize(lambda x: x == nm)(names))
                row_psi = np.zeros((g.Ny, g.Nx))
                for nn in {names[i, j] for i, j in zip(*np.where(nat))}:
                    mm = nat & (np.vectorize(lambda x: x == nn)(names))
                    row_psi[mm] = self.hmat[nn].psi_of(th0[mm])
                # nearest native value in the same row
                for i in range(g.Ny):
                    nj = np.where(nat[i])[0]
                    if len(nj) and (m[i]).any():
                        row_psi[i, m[i]] = np.interp(np.where(m[i])[0], nj, row_psi[i, nj])
                th0[m] = self.hmat[nm].theta_of(row_psi[m])
        else:
            th0[bf] = th_bf
        self.theta0 = th0
        self.hy = H.HydroGrid(g.dx, g.dy, g.ye, names, hydraulic_materials, th0, boundaries=None, vapour=vapour,
                              vapour_storage=vapour_storage, thermal_liquid=thermal_liquid, gravity=gravity, thermal_liquid_gain=thermal_liquid_gain, liquid_face=liquid_face)
        self.far_head = far_head
        self.top_flux = top_flux
        self._set_boundaries()
        self._apply_props(th0)
        self.t_h = None
        self.dry_events = []

    # ------------------------------------------------------------------ properties
    def _apply_props(self, theta):
        th = self.th
        k, Cv = self._k_base.copy(), th.Cv.copy()
        mats = self.cfg["materials"]
        for nm in {self.th.mat[i, j] for i, j in zip(*np.where(self.ground))}:
            if nm not in self.tables.ok:
                continue
            sel = self.ground & (th.mat == nm)
            th_eval = np.minimum(theta[sel], self.hy.phi[sel])       # pressurised cells (theta slightly above porosity) are saturated for conductivity
            kk, cc, bad = self.tables.evaluate(nm, th_eval)
            if bad.any():
                raise DryRangeUnsupported(f"material {nm}: theta in [{th_eval[bad].min():.4f}, {th_eval[bad].max():.4f}] is outside "
                                          f"the measured conductivity curve or inside an unsampled gap (not interpolated)")
            cc += H.RHO_W*H.C_W*np.maximum(theta[sel]-self.hy.phi[sel],0.)
            if self.conductivity_convention=="conductive_reference" and mats[nm].get("conductivity",{}).get("type")=="measured_curve":
                material=self.hmat[self.hy.mat_names[sel][0]]
                ref=self.property_reference_C
                latent=H.vapour_specific_enthalpy(ref)-H.C_W*ref
                correction=latent*material.D_vT(th_eval,np.full_like(th_eval,ref))
                if np.any(kk-correction<=0.):
                    raise DryRangeUnsupported("Measured apparent conductivity cannot support the specified vapour decomposition")
                kk=kk-correction
            k[sel], Cv[sel] = kk, cc
        k[self.ground] = k[self.ground] * self.k_scale
        if getattr(self, "k_field_mult", None) is not None:      # diagnostic hypothesis tests: spatially varying conductivity multiplier (e.g. a dry crust)
            k = k * self.k_field_mult
        k[th.cable_footprint_mask] = 1.0e3; Cv[th.cable_footprint_mask] = 1.0
        T_keep, T0_keep = (th.T.copy() if hasattr(th, "T") else None), (th.T_initial.copy() if hasattr(th, "T_initial") else None)
        th.k, th.Cv = k, Cv
        X2D._assemble(th)
        if T_keep is not None:
            th.T, th.T_initial = T_keep, T0_keep

    def _set_boundaries(self):
        b = {}
        if self.far_head is not None and self.transport:
            for side in ("left", "right", "bottom"):
                b[side] = ("head", self.far_head)
        if self.top_flux is not None and self.transport:
            b["top"] = ("flux", self.top_flux)
        for s in ("left", "right", "bottom", "top"):
            self.hy.bnd[s] = b.get(s, ("closed",))

    # ------------------------------------------------------------------ state
    def initialise(self, t0_h):
        self.th.initialise(t0_h)
        self.t_h = float(t0_h)
        self.hy.theta = self.theta0.copy(); self.hy.u = self.hy.psi_of_theta(self.theta0)
        self.hy.total_boundary_inflow = 0.0
        self.hy.balance = np.zeros(self.hy.N); self.hy.balanced = False
        self._apply_props(self.theta0)
        self.hy.temperature=self.th.T_field().copy()
        if self.surface is not None:
            self.surface.reset()
        if self.transport and self.balanced:
            self.hy.set_balance(self.th.T_field(), float(t0_h))

    def snapshot(self) -> Snapshot:
        return Snapshot(self.th.T.copy(), self.hy.theta.copy(), self.hy.u.copy(), self.t_h, self.hy.total_boundary_inflow,
                        self.surface.snapshot() if self.surface else None, copy.deepcopy(getattr(self, "last_diagnostics", {})))

    def restore(self, s: Snapshot):
        self.hy.theta, self.hy.u = s.theta.copy(), s.u.copy()
        self.hy.total_boundary_inflow = s.water_in
        if self.surface is not None and s.surface_state is not None:
            self.surface.restore(s.surface_state)
        self.last_diagnostics = copy.deepcopy(s.diagnostics or {})
        self.th.T = s.T.copy()
        self.hy.temperature=self.th.T_field().copy()
        self.t_h = s.t_h
        self._apply_props(self.hy.theta)

    # ------------------------------------------------------------------ stepping
    def step(self, I, dt_h=1.0, _max_split=64, max_hydraulic_evaluations=4096):
        """One coupled step. If the water solver does not converge or the explicit liquid-enthalpy coupling makes the temperature field
        unphysical (found with large hydraulic conductivity: T below -200 C at a boundary cell), the step is rolled back and repeated with
        2, 4, ... coupled sub-steps (standard time-step halving of the sequential coupling)."""
        if max_hydraulic_evaluations is not None and (not isinstance(max_hydraulic_evaluations,int) or max_hydraulic_evaluations<1):
            raise ValueError("Hydraulic evaluation budget must be a positive integer or None")
        snap = self.snapshot()
        self.hy._work_remaining=max_hydraulic_evaluations
        n = 1
        while True:
            try:
                d = None
                accepted = []
                diagnostics = []
                for _ in range(n):
                    d = self._step_once(I, dt_h / n)
                    self._check_physical()
                    self.last_diagnostics = d
                    accepted.append(self.record())
                    diagnostics.append(d)
                self.accepted_records = accepted
                aggregate={"coupled_substeps":n}
                for item in diagnostics:
                    for key,value in item.items():
                        if isinstance(value,bool):aggregate[key]=aggregate.get(key,False) or value
                        elif key in ("total_water_m3_per_m","balance_gross_m3_per_s"):aggregate[key]=value
                        elif "residual" in key:aggregate[key]=max(abs(aggregate.get(key,0.)),abs(value))
                        else:aggregate[key]=aggregate.get(key,0.)+value
                self.last_diagnostics=aggregate
                self.hy._work_remaining=None
                return self.last_diagnostics
            except (H.HydroError, CoupledInstability, RuntimeError) as e:
                self.restore(snap)
                if isinstance(e, (DryRangeUnsupported,H.HydroWorkLimit)):
                    self.hy._work_remaining=None
                    raise
                n *= 2
                if n > _max_split:
                    self.hy._work_remaining=None
                    raise CoupledInstability(f"coupled step failed even with {n // 2} sub-steps: {e!r}")
            except BaseException:
                # Nonretryable guards and cancellation must also leave an accepted state.
                self.restore(snap)
                self.hy._work_remaining=None
                raise

    def _check_physical(self):
        T = self.th.T
        if self.transport and (self.th.T_field()[self.hy.active].min()<0. or self.th.T_field()[self.hy.active].max()>95.):
            raise CoupledInstability("Unfrozen, sub-boiling soil model supports active ground temperatures from 0 to 95 C")
        if not np.all(np.isfinite(T)) or T.min() < -60.0 or T.max() > 500.0:
            raise CoupledInstability(f"non-physical temperature field (min {np.nanmin(T):.1f}, max {np.nanmax(T):.1f} C)")

    def _capacity_field(self,theta):
        C=self.th.Cv.copy()
        for name in self.tables.ok:
            sel=self.ground & (self.th.mat==name)
            if not sel.any():continue
            value=np.minimum(theta[sel],self.hy.phi[sel])
            _,cc,bad=self.tables.evaluate(name,value)
            if bad.any():raise DryRangeUnsupported(f"material {name}: phase state outside thermal property support")
            # theta above phi represents compressible water mass, not negative air.
            cc+=H.RHO_W*H.C_W*np.maximum(theta[sel]-self.hy.phi[sel],0.)
            C[sel]=cc
        return C

    def _equilibrate_phase(self,mass,energy):
        """Local conservative reaction split after spatial heat/water transport.

        Solve m(theta,T)=target and Cv(theta)*T+Hv(theta,T)=target per
        active cell. No face flux occurs in this phase-equilibrium update.
        """
        hy=self.hy;T=self.th.T_field().copy();theta=hy.theta.copy()
        for _ in range(32):
            theta=hy.theta_at_mass(mass,T,theta)
            C=self._capacity_field(theta)
            update=np.divide(energy-hy.vapour_enthalpy(theta,T),C,out=T.copy(),where=hy.active)
            new=np.where(hy.active,update,T)
            if np.max(np.abs(new[hy.active]-T[hy.active]))<1e-10:
                T=new
                theta=hy.theta_at_mass(mass,T,theta)
                break
            T=new
        else:raise CoupledInstability("Local mass/enthalpy phase equilibrium did not converge")
        hy.theta=theta;hy.u=hy.psi_of_theta(theta);hy.temperature=T.copy()
        self.th.T[:self.g.N]=T.ravel()
        self._apply_props(theta)
        error=(self.th.Cv*T+hy.vapour_enthalpy(theta,T))-energy
        return float(np.max(np.abs(error[hy.active])))

    def _step_once(self,I,dt_h=1.0):
        t_old,t_new=self.t_h,self.t_h+dt_h;dt_s=dt_h*3600.;th=self.th
        T_before=th.T.copy();C_before=th.C.copy();T_old=th.T_field().copy()
        Hv_before=self.hy.vapour_enthalpy(self.hy.theta,T_old) if self.transport else np.zeros_like(T_old)
        E_before=float((C_before*T_before)[th.free].sum())+float((Hv_before*self.hy.V)[self.hy.active].sum())
        water_before=self.hy.total_water_m3_per_m(T_old)
        extra=np.zeros(th.Ntot);r=None
        if self.transport:
            r=self.hy.step(dt_s,T_old,t_new)
            self._apply_props(self.hy.theta)
            extra[:self.g.N]=r.heat_source_W_per_m.ravel()
            if self.surface is not None:self.surface.account_accepted(r.diag)
        th.thermal_step(I,t_old,t_new,dt_s,picard=40,C_prev=C_before,S_extra=extra)
        # Independently account heat entering free cells through prescribed thermal boundaries.
        scales=[float(c.get("load_scale",1.)) for c in self.cfg["cables"]]
        Tc=list(th.conductor_temperatures().values())
        source,_=X2D._sources(th,[I*s for s in scales],Tc,.5*(t_old+t_new))
        boundary_rate=-th.K@th.T+X2D._bnd_rhs(th,t_new)
        expected_vector=dt_s*(source+boundary_rate+extra)
        before_vector=C_before*T_before
        before_vector[:self.g.N]+=(Hv_before*self.hy.V).ravel()
        if self.transport:
            Hv_transport=self.hy.vapour_enthalpy(self.hy.theta,T_old)
            expected_vector[:self.g.N]+=((Hv_transport-Hv_before)*self.hy.V).ravel()
        expected=dt_s*float((source+boundary_rate)[th.free].sum())
        projection=0.
        if self.transport:
            expected+=r.diag["boundary_heat_J_per_m"]+r.diag["balance_heat_J_per_m"]
            mass=self.hy.water_content(self.hy.theta,T_old)
            energy=th.Cv*th.T_field()+self.hy.vapour_enthalpy(self.hy.theta,T_old)
            if self.hy.vapour and self.hy.vapour_storage:
                projection=self._equilibrate_phase(mass,energy)
            self.hy.temperature=th.T_field().copy()
        Hv_after=self.hy.vapour_enthalpy(self.hy.theta,th.T_field()) if self.transport else np.zeros_like(T_old)
        E_after=float((th.C*th.T)[th.free].sum())+float((Hv_after*self.hy.V)[self.hy.active].sum())
        after_vector=th.C*th.T
        after_vector[:self.g.N]+=(Hv_after*self.hy.V).ravel()
        residual_vector=after_vector-before_vector-expected_vector
        local_scale=np.maximum.reduce([np.abs(before_vector),np.abs(expected_vector),np.ones(th.Ntot)])
        if np.any(np.abs(residual_vector[th.free])>np.maximum(1e-5,1e-9*local_scale[th.free])):
            raise CoupledInstability("Local coupled energy residual exceeds acceptance tolerance")
        defect=E_after-E_before-expected
        scale=max(abs(E_before),abs(expected),1.)
        if abs(defect)>max(1e-5,1e-9*scale):
            raise CoupledInstability(f"Coupled energy residual {defect:g} J/m exceeds acceptance tolerance")
        diag=dict(mass_residual=0. if r is None else r.mass_residual_rel,
                  iters=0 if r is None else r.iterations,substeps=0 if r is None else r.substeps,
                  energy_residual_J_per_m=defect,energy_residual_rel=abs(defect)/scale,
                  local_energy_residual_max_J_per_m=float(np.abs(residual_vector[th.free]).max()),
                  phase_energy_residual_max_J_per_m3=projection,
                  total_water_m3_per_m=self.hy.total_water_m3_per_m(th.T_field()),
                  total_water_change_m3_per_m=self.hy.total_water_m3_per_m(th.T_field())-water_before,
                  balance_gross_m3_per_s=self.hy.balance_gross_m3_per_s())
        dry_cells=gap_cells=0
        for name,material in self.cfg["materials"].items():
            closure=material.get("conductivity",{})
            if closure.get("dry_extension")=="constant_to_zero":
                lower=R.measured_curve(closure["dataset_material_id"])[0][0]
                dry_cells+=int(((self.th.mat==name)&self.ground&(self.hy.theta<lower)).sum())
            if closure.get("type")=="measured_curve" and closure.get("gap_policy")=="interpolate_labelled":
                xs,_=R.measured_curve(closure["dataset_material_id"])
                theta=self.hy.theta[(self.th.mat==name)&self.ground]
                j=np.clip(np.searchsorted(xs,theta),1,len(xs)-1)
                gap_cells+=int(((theta>xs[j-1])&(theta<xs[j])&(np.diff(xs)[j-1]>R.GAP_PTS)).sum())
        diag["thermal_interpolated_gap_cell_seconds"]=gap_cells*dt_s
        diag["thermal_dry_extension_cell_seconds"]=dry_cells*dt_s
        if r is not None:diag.update(r.diag)
        self.t_h=t_new
        return diag

    def record(self):
        Tc = self.th.conductor_temperatures()
        loc = np.array(list(Tc.values()))
        hotspot=max(self.th.conductor_hotspot_temperatures().values()) if hasattr(self.th,"angular_sectors") else float(loc.max())
        row = dict(t_h=self.t_h, T_conductor_max_C=hotspot, T_conductor_mean_C=float(loc.mean()))
        for cid, v in Tc.items():
            row[f"T_{cid}_C"] = v
        hy = self.hy
        row["theta_backfill_mean"] = hy.mean_theta_mask(self.kinds == "backfill") if (self.kinds == "backfill").any() else np.nan
        near = self.near_cable_mask()
        row["theta_near_cable_mean"] = float((hy.theta * hy.V)[near].sum() / hy.V[near].sum()) if near.any() else np.nan
        row["theta_native_mean"] = hy.mean_theta_mask(self.kinds == "native")
        row.update(getattr(self,"last_diagnostics",{}))
        return row

    def near_cable_mask(self, radius_m=0.12):
        g = self.g
        foot = self.th.cable_footprint_mask
        if not foot.any():
            return np.zeros_like(foot)
        near = np.zeros_like(foot)
        for cable in self.cfg["cables"]:
            cx, cy = R.val(cable["position"]["x_m"]), R.val(cable["position"]["depth_m"])
            near |= np.hypot(g.X-cx, g.Y-cy) <= radius_m
        return self.ground & near

    def run(self, I_fn, t_start, t_end, dt_h=1.0, record=True, fields_every_h=None, stop_above=None, step_callback=None):
        """Advance from the current state. I_fn(t_mid_h) -> A. Returns list of records (and 2D field snapshots)."""
        rows, fields = [], []
        if dt_h <= 0 or t_end < t_start:
            raise ValueError("Positive dt_h and ordered times are required")
        assert abs(self.t_h-t_start)<1e-9, "state time does not match t_start"
        if record:
            rows.append(self.record())
        next_field = t_start + fields_every_h if fields_every_h else float("inf")
        events = sorted(t for t in getattr(I_fn, "events_h", ()) if t_start < t < t_end)
        while self.t_h < t_end-1e-10:
            boundary = next((t for t in events if t > self.t_h+1e-10), t_end)
            end = min(self.t_h+dt_h, t_end, boundary)
            start = self.t_h
            self.step(I_fn(0.5*(start+end)), end-start)
            if record:
                rows.extend(self.accepted_records)
                if step_callback is not None:step_callback(self,rows)
                if stop_above is not None and max(r["T_conductor_max_C"] for r in self.accepted_records)>stop_above:
                    break
            if self.t_h >= next_field-1e-10:
                fields.append((self.t_h, self.th.T_field().copy(), self.hy.theta.copy()))
                next_field += fields_every_h
        return rows, fields


# ---------------------------------------------------------------------------------------------- whole-horizon search
def warm_up(model: CoupledModel, prior_A, t0=-96.0, t1=0.0, dt_h=1.0):
    model.initialise(t0)
    rows, _ = model.run(lambda t: prior_A, t0, t1, dt_h)
    return model.snapshot(), rows


def peak_for(model: CoupledModel, snap: Snapshot, I_fn, horizon_h=72.0, dt_h=1.0, record=False, stop_above=None):
    model.restore(snap)
    rows, fields = model.run(I_fn, snap.t_h, snap.t_h + horizon_h, dt_h, record=True, fields_every_h=None, stop_above=stop_above)
    pk = max(r["T_conductor_max_C"] for r in rows)
    return (pk, rows) if record else pk


def find_current_limit(model: CoupledModel, T_limit_C, prior_A, *, shape_fn=None, I_guess=400.0, tol_A=0.5,
                       tol_multiplier=0.001, horizon_h=72.0, pre_h=96.0, dt_h=1.0, verify_dt_h=0.25,
                       max_expand=8, n_bisect=24, checkpoint_store=None):
    """Resolve feasible AND thermally exceeded brackets at both timesteps.

    Numerical failures never establish a thermal upper bound. Values marked
    highest_feasible_tested are lower bounds, not successful maximum ratings.
    """
    started = time.time()
    out = dict(T_limit_C=T_limit_C, mode="multiplier" if shape_fn else "constant_current",
               status="solver_failure", evaluations=0, scope=COUPLED_SCOPE)
    if min(dt_h, verify_dt_h, pre_h, horizon_h, I_guess, tol_A, tol_multiplier) <= 0:
        raise ValueError("Search durations, increments, initial guess and tolerances must be positive")
    if checkpoint_store is not None:
        if shape_fn is not None and not getattr(shape_fn,"spec",None):raise ValueError("Persistent search needs an explicit load-shape spec")
        checkpoint_store.bind(model,dict(T_limit_C=T_limit_C,prior_A=prior_A,shape=getattr(shape_fn,"spec",None),I_guess=I_guess,
            tol_A=tol_A,tol_multiplier=tol_multiplier,horizon_h=horizon_h,pre_h=pre_h,dt_h=dt_h,verify_dt_h=verify_dt_h,max_expand=max_expand,n_bisect=n_bisect))
    execute_peak=peak_for if checkpoint_store is None else checkpoint_store.peak_for
    execute_warm=warm_up if checkpoint_store is None else checkpoint_store.warm_up
    tolerance = tol_multiplier if shape_fn else tol_A
    def scale(x):
        def current(t):
            value = x * (shape_fn(t) if shape_fn else 1.0)
            if not np.isfinite(value) or value < 0:
                raise ValueError("Load shape must be finite and nonnegative")
            return value
        current.search_multiplier = x
        current.events_h = getattr(shape_fn, "events_h", ())
        return current
    cache, snapshots, warm_rows = {}, {}, {}
    try:
        for dt in dict.fromkeys([dt_h, verify_dt_h]):
            snapshots[dt], warm_rows[dt] = execute_warm(model, prior_A, t0=-float(pre_h), dt_h=dt)
            initial = warm_rows[dt][-1]["T_conductor_max_C"]
            if initial > T_limit_C:
                return {**out, "status": "infeasible_initial_state_exceeds_limit", "T_conductor_at_issue_C": initial}
        out["T_conductor_at_issue_C"] = warm_rows[verify_dt_h][-1]["T_conductor_max_C"]
    except H.HydroWorkLimit as e:
        return {**out,"status":"prior_load_work_budget_exceeded","error":str(e)}
    except DryRangeUnsupported as e:
        return {**out, "status": "dry_range_unsupported_during_prior_load", "error": str(e)}
    except Exception as e:
        return {**out, "status": "prior_load_solver_failure", "error": repr(e),
                "note": "Numerical failure does not establish physical runaway or infeasibility."}

    def peak(x, dt):
        key = (float(x), float(dt))
        if key not in cache:
            out["evaluations"] += 1
            try:
                cache[key] = execute_peak(model, snapshots[dt], scale(x), horizon_h, dt,
                                      stop_above=T_limit_C + 0.5)
            except (RuntimeError, ArithmeticError, ValueError) as e:
                cache[key] = ("dry" if isinstance(e, DryRangeUnsupported) else "fail", repr(e))
                out.setdefault("unresolved_candidates", []).append(dict(x=float(x), dt_h=dt, error=repr(e),failure_class="work_budget_exceeded" if isinstance(e,H.HydroWorkLimit) else "numerical_or_physical_refusal"))
        return cache[key]

    def solve_bracket(dt, guess):
        p0 = peak(0.0, dt)
        if isinstance(p0, tuple):
            return None, "dry_range_unsupported" if p0[0] == "dry" else "solver_failure"
        if p0 > T_limit_C:
            return None, "infeasible_even_without_loading"
        lo, upper, hot = 0.0, float(guess), None
        for _ in range(max_expand):
            p = peak(upper, dt)
            if isinstance(p, tuple):
                break
            if p > T_limit_C:
                hot = upper
                break
            lo, upper = upper, upper * 1.6
        else:
            out["highest_feasible_tested"] = lo
            return None, "no_upper_bracket"
        # An unresolved ceiling can be searched below, but is never a hot bound.
        for _ in range(n_bisect):
            if upper - lo <= tolerance:
                break
            mid = 0.5 * (lo + upper)
            p = peak(mid, dt)
            if isinstance(p, tuple):
                upper = mid
            elif p > T_limit_C:
                upper = hot = mid
            else:
                lo = mid
        if hot is None or hot - lo > tolerance:
            out.update(highest_feasible_tested=lo, unresolved_ceiling=upper)
            return None, "unresolved_thermal_bracket"
        points = sorted((x, v) for (x, d), v in cache.items() if d == dt and not isinstance(v, tuple) and v <= T_limit_C)
        if len(points) > 1 and np.any(np.diff([v for x, v in points]) < -0.05):
            return None, "nonmonotone_response"
        return (lo, hot), "ok"

    try:
        coarse, status = solve_bracket(dt_h, I_guess)
        if status != "ok":
            return {**out, "status": status}
        refined, status = solve_bracket(verify_dt_h, coarse[1])
        if status != "ok":
            return {**out, "status": "refined_" + status}
        candidate = min(refined[0],coarse[0])
        max_shape = max(float(shape_fn(t)) for t in np.unique(np.r_[np.linspace(0,horizon_h,289),[t for t in getattr(shape_fn,"events_h",()) if 0<=t<=horizon_h]])) if shape_fn else 1.
        plus = peak(candidate+1./max(max_shape,1e-12),verify_dt_h)
        refined_peak=peak(candidate,verify_dt_h)
        coarse_peak=peak(candidate,dt_h)
        if isinstance(coarse_peak,tuple) or coarse_peak>T_limit_C+1e-6:
            return {**out,"status":"coarse_candidate_unresolved_or_infeasible"}
        plus_coarse=peak(candidate+1./max(max_shape,1e-12),dt_h)
        # Replay the accepted trajectory LAST so counters/state belong to it, not a probe.
        pk, rows = execute_peak(model, snapshots[verify_dt_h], scale(candidate), horizon_h, verify_dt_h, record=True)
        if not np.isfinite(pk) or pk > T_limit_C + 1e-6:
            return {**out, "status": "refined_limit_violation", "peak_refined_C": pk}
        max_shape = max(float(shape_fn(t)) for t in np.unique(np.r_[np.linspace(0,horizon_h,289),[t for t in getattr(shape_fn,"events_h",()) if 0<=t<=horizon_h]])) if shape_fn else 1.0
        if coarse_peak>pk and dt_h!=verify_dt_h:
            pk,rows=execute_peak(model,snapshots[dt_h],scale(candidate),horizon_h,dt_h,record=True)
            accepted_dt=dt_h
        else:accepted_dt=verify_dt_h
        index = int(np.argmax([r["T_conductor_max_C"] for r in rows]))
        out.update(status="ok", I_star_A=None if shape_fn else candidate,
                   multiplier=candidate if shape_fn else None, peak_C=pk, peak_refined_C=refined_peak,
                   peak_coarse_C=coarse_peak, min_margin_C=T_limit_C-pk,
                   t_peak_h=rows[index]["t_h"], trajectory=rows, warm_up_rows=warm_rows[verify_dt_h],
                   thermal_bracket=[candidate,min(coarse[1],refined[1])], refined_thermal_bracket=list(refined), coarse_thermal_bracket=list(coarse),
                   current_timestep_difference=refined[0]-coarse[0], verified_dt_h=verify_dt_h, accepted_trajectory_dt_h=accepted_dt,
                   verification=dict(satisfies_limit_refined=True, resolved_thermal_upper_bracket=True,
                       plus_1_exceeds=bool((not isinstance(plus, tuple) and plus>T_limit_C) or (not isinstance(plus_coarse,tuple) and plus_coarse>T_limit_C)),
                       peak_plus_1_C=None if isinstance(plus, tuple) else plus, refinement_shrinks=0))
    except DryRangeUnsupported as e:
        out.update(status="dry_range_unsupported", error=str(e))
    except Exception as e:
        out.update(status="solver_failure", error=repr(e))
    out["runtime_s"] = round(time.time()-started, 1)
    return out
