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

from . import hydro as H                        # noqa: E402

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


class CoupledModel:
    def __init__(self, cfg: dict, hydraulic_map: dict, hydraulic_materials: dict, *, refine=1.0, transport=True, vapour=True,
                 vapour_storage=True, thermal_liquid=False, gravity=True, far_head=None, top_flux=None, theta0=None,
                 theta_native0=None, backfill_init="scenario", surface=None, balanced=True, k_scale=1.0, footprint_correction=True):
        """hydraulic_map: config material id -> name in hydraulic_materials (HydraulicMaterial).
        surface: optional physics.surface.SurfaceWater; None keeps the top boundary CLOSED (the V4 reduced baseline)."""
        self.surface = surface
        self.balanced = balanced
        if surface is not None:
            top_flux = surface.flux
        self.cfg = cfg
        X2D.FOOTPRINT_AREA_CORRECTION = bool(footprint_correction)
        self.footprint_correction = bool(footprint_correction)
        self.th = X2D.build_model(cfg, refine)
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
                              vapour_storage=vapour_storage, thermal_liquid=thermal_liquid, gravity=gravity)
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
        if self.transport and self.balanced:
            self.hy.set_balance(self.th.T_field(), float(t0_h))

    def snapshot(self) -> Snapshot:
        return Snapshot(self.th.T.copy(), self.hy.theta.copy(), self.hy.u.copy(), self.t_h, self.hy.total_boundary_inflow)

    def restore(self, s: Snapshot):
        self.hy.theta, self.hy.u = s.theta.copy(), s.u.copy()
        self.hy.total_boundary_inflow = s.water_in
        self.th.T = s.T.copy()
        self.t_h = s.t_h
        self._apply_props(self.hy.theta)

    # ------------------------------------------------------------------ stepping
    def step(self, I, dt_h=1.0, _max_split=64):
        """One coupled step. If the water solver does not converge or the explicit liquid-enthalpy coupling makes the temperature field
        unphysical (found with large hydraulic conductivity: T below -200 C at a boundary cell), the step is rolled back and repeated with
        2, 4, ... coupled sub-steps (standard time-step halving of the sequential coupling)."""
        snap = self.snapshot()
        n = 1
        while True:
            try:
                d = None
                for _ in range(n):
                    d = self._step_once(I, dt_h / n)
                    self._check_physical()
                return d
            except (H.HydroError, CoupledInstability, RuntimeError) as e:
                if isinstance(e, DryRangeUnsupported):
                    raise
                self.restore(snap)
                n *= 2
                if n > _max_split:
                    raise CoupledInstability(f"coupled step failed even with {n // 2} sub-steps: {e!r}")

    def _check_physical(self):
        T = self.th.T
        if not np.all(np.isfinite(T)) or T.min() < -60.0 or T.max() > 500.0:
            raise CoupledInstability(f"non-physical temperature field (min {np.nanmin(T):.1f}, max {np.nanmax(T):.1f} C)")

    def _step_once(self, I, dt_h=1.0):
        t_old, t_new = self.t_h, self.t_h + dt_h
        dt_s = dt_h * 3600.0
        th = self.th
        if self.transport:
            T_old = th.T_field().copy()
            C_old = th.C.copy()
            r = self.hy.step(dt_s, T_old, t_new)
            if self.surface is not None:
                self.surface.account(t_new, dt_s)
            self._apply_props(self.hy.theta)
            S = np.zeros(th.Ntot); S[: self.g.N] = r.heat_source_W_per_m.ravel()
            th.thermal_step(I, t_old, t_new, dt_s, picard=14, C_prev=C_old, S_extra=S)
            diag = dict(mass_residual=r.mass_residual_rel, iters=r.iterations, substeps=r.substeps)
        else:
            th.thermal_step(I, t_old, t_new, dt_s, picard=14)
            diag = {}
        self.t_h = t_new
        return diag

    def record(self):
        Tc = self.th.conductor_temperatures()
        loc = np.array(list(Tc.values()))
        row = dict(t_h=self.t_h, T_conductor_max_C=float(loc.max()), T_conductor_mean_C=float(loc.mean()))
        for cid, v in Tc.items():
            row[f"T_{cid}_C"] = v
        hy = self.hy
        row["theta_backfill_mean"] = hy.mean_theta_mask(self.kinds == "backfill") if (self.kinds == "backfill").any() else np.nan
        near = self.near_cable_mask()
        row["theta_near_cable_mean"] = float((hy.theta * hy.V)[near].sum() / hy.V[near].sum()) if near.any() else np.nan
        row["theta_native_mean"] = hy.mean_theta_mask(self.kinds == "native")
        return row

    def near_cable_mask(self, radius_m=0.12):
        g = self.g
        foot = self.th.cable_footprint_mask
        if not foot.any():
            return np.zeros_like(foot)
        yy, xx = np.where(foot)
        cx, cy = g.xc[xx].mean(), g.yc[yy].mean()
        return self.ground & (np.hypot(g.X - cx, g.Y - cy) <= radius_m)

    def run(self, I_fn, t_start, t_end, dt_h=1.0, record=True, fields_every_h=None, stop_above=None):
        """Advance from the current state. I_fn(t_mid_h) -> A. Returns list of records (and 2D field snapshots)."""
        rows, fields = [], []
        n = int(round((t_end - t_start) / dt_h))
        assert abs(self.t_h - t_start) < 1e-9, "state time does not match t_start"
        if record:
            rows.append(self.record())
        for k in range(n):
            self.step(I_fn(self.t_h + 0.5 * dt_h), dt_h)
            if record:
                rows.append(self.record())
                if stop_above is not None and rows[-1]["T_conductor_max_C"] > stop_above:
                    break          # the limit is already violated: the exact peak is not needed to classify this candidate
            if fields_every_h and (k + 1) % int(round(fields_every_h / dt_h)) == 0:
                fields.append((self.t_h, self.th.T_field().copy(), self.hy.theta.copy()))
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


def find_current_limit(model: CoupledModel, T_limit_C, prior_A, *, shape_fn=None, I_guess=400.0, tol_A=0.5, horizon_h=72.0,
                       dt_h=1.0, verify_dt_h=0.25, max_expand=8, n_bisect=14):
    """Whole-horizon limit for the COUPLED model.
    shape_fn(t_h) -> relative load shape (None = constant); the result is I* (constant) or the multiplier gamma on that shape.
    Returns a dict with explicit status; never a number from a failed or unbracketed search."""
    t0 = time.time()
    out = dict(T_limit_C=T_limit_C, mode="multiplier" if shape_fn else "constant_current", status="ok", evaluations=0)
    scale = (lambda g_: (lambda t: g_ * shape_fn(t))) if shape_fn else (lambda g_: (lambda t: g_))
    try:
        snap, warm = warm_up(model, prior_A, dt_h=dt_h)
    except DryRangeUnsupported as e:
        return {**out, "status": "dry_range_unsupported_during_prior_load", "error": str(e)}
    except CoupledInstability as e:
        # the prior-load warm-up diverged: if the last accepted state already exceeds the limit the initial state is infeasible by
        # construction (not a numerical failure); otherwise report a genuine solver failure
        try:
            t_last = max(model.th.conductor_temperatures().values())
        except Exception:
            t_last = float("nan")
        if t_last > T_limit_C:
            return {**out, "status": "infeasible_initial_state_exceeds_limit", "T_conductor_last_accepted_C": float(t_last),
                    "error": f"prior-load warm-up diverged above the limit ({e})"}
        return {**out, "status": "infeasible_prior_load_diverged", "error": repr(e),
                "note": "no converged thermal state exists under the declared prior load (thermal runaway of the temperature-dependent loss); not a rating"}
    except Exception as e:
        return {**out, "status": "solver_failure", "error": repr(e)}
    T_cond0 = warm[-1]["T_conductor_max_C"]
    out["T_conductor_at_issue_C"] = T_cond0
    if T_cond0 > T_limit_C:
        return {**out, "status": "infeasible_initial_state_exceeds_limit"}

    cache = {}

    def peak(x, dt=dt_h):
        key = (round(x, 6), dt)
        if key in cache:
            return cache[key]
        out["evaluations"] += 1
        try:
            p = peak_for(model, snap, scale(x), horizon_h, dt, stop_above=T_limit_C + 0.5)
        except DryRangeUnsupported as e:
            cache[key] = ("dry", str(e)); return cache[key]
        except (RuntimeError, ArithmeticError, ValueError) as e:
            # no convergence at this candidate: conservatively treated as NOT feasible, and reported
            out.setdefault("unresolved_candidates", []).append(dict(x=float(x), dt_h=dt, error=repr(e)))
            cache[key] = ("fail", repr(e)); return cache[key]
        cache[key] = p
        return p
    try:
        p0 = peak(0.0)
        if isinstance(p0, tuple) and p0[0] == "fail":
            return {**out, "status": "solver_failure", "error": p0[1]}
        if isinstance(p0, tuple):
            return {**out, "status": "dry_range_unsupported", "error": p0[1]}
        if p0 > T_limit_C:
            return {**out, "status": "infeasible_even_without_loading", "peak_at_zero_C": p0}
        lo, hi = 0.0, float(I_guess)
        for _ in range(max_expand):
            ph = peak(hi)
            if isinstance(ph, tuple) and ph[0] == "fail":
                break
            if isinstance(ph, tuple):
                out.update(status="dry_range_unsupported_at_candidate", error=ph[1], candidate=hi); break
            if ph > T_limit_C:
                break
            lo, hi = hi, hi * 1.6
        else:
            return {**out, "status": "no_upper_bracket", "highest_feasible_tested": lo}
        if out["status"] != "ok":
            return out
        for _ in range(n_bisect):
            if hi - lo <= tol_A:
                break
            mid = 0.5 * (lo + hi)
            pm = peak(mid)
            if isinstance(pm, tuple) or pm > T_limit_C:
                hi = mid
            else:
                lo = mid
        # monotonicity probe (response must not decrease with load over the searched interval)
        xs = np.linspace(0.0, hi, 6)
        ps = [peak(float(x)) for x in xs]
        feas = [p for p in ps if not isinstance(p, tuple) and p <= T_limit_C]          # only exact (non-truncated) peaks are comparable
        if len(feas) > 1 and np.any(np.diff(feas) < -0.05):
            out["status"] = "nonmonotone_response"
        x_star = lo
        # refine in time: the dt used in the search may miss between-step peaks; re-run the candidate at verify_dt_h
        pk_ref = peak(x_star, verify_dt_h)
        shrink = 0
        while not isinstance(pk_ref, tuple) and pk_ref > T_limit_C + 1e-6 and shrink < 6:
            x_star *= max(0.5, (T_limit_C - T_cond0) / max(pk_ref - T_cond0, 1e-6)) * 0.999
            pk_ref = peak(x_star, verify_dt_h); shrink += 1
        plus = peak(x_star + 1.0)
        if isinstance(pk_ref, tuple) and out["status"] == "ok":
            out["status"] = "ok_refined_dt_unresolved"   # limit holds at dt=1 h; the 0.25 h check did not converge
        pk_c, rows = peak_for(model, snap, scale(x_star), horizon_h, dt_h, record=True)
        i_pk = int(np.argmax([r["T_conductor_max_C"] for r in rows]))
        out.update(
            I_star_A=x_star if not shape_fn else None, multiplier=x_star if shape_fn else None,
            peak_C=pk_c, peak_refined_C=None if isinstance(pk_ref, tuple) else pk_ref,
            t_peak_h=rows[i_pk]["t_h"], min_margin_C=T_limit_C - pk_c,
            verification=dict(plus_1_exceeds=bool(not isinstance(plus, tuple) and plus > T_limit_C),
                              peak_plus_1_C=None if isinstance(plus, tuple) else plus, refinement_shrinks=shrink,
                              satisfies_limit_refined=bool(not isinstance(pk_ref, tuple) and pk_ref <= T_limit_C + 1e-6)),
            trajectory=rows, warm_up_rows=warm)
    except DryRangeUnsupported as e:
        out.update(status="dry_range_unsupported", error=str(e))
    except Exception as e:
        out.update(status="solver_failure", error=repr(e))
    out["runtime_s"] = round(time.time() - t0, 1)
    out["scope"] = COUPLED_SCOPE
    return out
