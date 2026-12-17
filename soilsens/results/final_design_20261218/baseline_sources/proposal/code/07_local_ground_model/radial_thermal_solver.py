"""
radial_thermal_solver.py - transient multilayer-cylinder cable-ground model (single long cable).

THE SINGLE-CABLE RADIAL FOUNDATION.  It is NOT yet a representation of the ground surface, rectangular trenches, trefoil
geometry or neighbouring circuits; configurations needing those are refused (use the planned cross_section_2d solver).

Model (per metre of cable, axisymmetric):
    C_v(r,t) dT/dt = (1/r) d/dr ( r k(r,t) dT/dr ) + q_v(r,t)
Regions, from the axis outwards (each its own material, its own heat capacity, its own temperature):
    conductor -> insulation/shield/jacket (cable layers) -> [duct interior -> duct wall] -> BACKFILL -> NEARBY NATIVE SOIL -> far boundary

Background and local-state rules
---------------------------------
Background (undisturbed environment) temperature is applied ONLY at the far boundary r = R_far (Dirichlet, time-varying).
It never directly overwrites a local cell.  Local moisture is currently a FIXED prescribed scenario; local temperature
evolves through heat conduction.  In the intended final coupling, background conditions influence local states through heat
and water transport -- not by overwriting them.  That transport is not yet implemented; the current stage is thermal-only.

R_far is a steady-resistance approximation
-------------------------------------------
Setting R_far to any finite radius approximates a particular steady-state radial thermal resistance and places a Dirichlet
condition at that circle.  This does NOT establish the correct transient far-field behaviour, make the circular boundary
equivalent to the actual ground surface, or guarantee that cable heating is negligible at that radius.  The 2D
cross-section solver handles the actual geometry (rectangular trench, ground surface, mutual cable heating).

Numerics: finite volume, log-spaced cells, node at the geometric centre of a cell, conductance between neighbouring nodes
    G = 2*pi / ( ln(r_face/r_i)/k_i + ln(r_j/r_face)/k_j )
so the interface carries the same heat flow from both sides (flux continuity) and temperature is continuous there.
Backward-Euler in time with Picard iteration for the temperature-dependent conductor loss. The discrete energy balance
(stored energy + heat leaving the far boundary = heat generated) is exact by construction and reported as a residual.
Small residuals establish discrete conservation; they do not exclude mesh errors, incorrect boundaries, source placement or
geometry errors.  Accuracy under mesh and time-step refinement should be verified separately.

What this model does NOT do (kept explicit):
  * no moisture transport: moisture values are labelled scenarios; NO dry-out time or thermal-runaway output is produced
  * no ground surface / air coupling, no neighbouring cables, no trench shape (radial far radius stands in for them)
  * conductor-loss only unless the config gives a screen-loss factor and dielectric loss
  * bulk volumetric heat capacity of porous materials = rho_dry*c_solid(T) + theta*rho_w*c_w (grain-density based
    'volumetric' values from the source tables are NOT used)

Run self-tests:  python -m pytest code/07_local_ground_model -q     (from proposal/)
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import solve_banded
import jsonschema

HERE = Path(__file__).resolve()
PROPOSAL = HERE.parents[2]
PKG = PROPOSAL.parent / "SoilSens_Ampacity_Dataset"
SCHEMA = json.loads(HERE.with_name("installation_schema.json").read_text(encoding="utf-8"))
RHO_W, C_W = 1000.0, 4182.0
GAP_PTS = 0.02


# ----------------------------------------------------------------------------------------------- configuration
def val(x):
    return x["value"] if isinstance(x, dict) and "value" in x else x


class ConfigError(ValueError):
    pass


def validate_config(cfg):
    """schema validation + semantic rules (no silent defaults, background only at the far boundary)."""
    jsonschema.Draft202012Validator(SCHEMA).validate(cfg)
    mats = cfg["materials"]
    for t, ct in cfg["cable_types"].items():
        for L in ct["layers"]:
            if L["material_ref"] not in mats:
                raise ConfigError(f"layer material {L['material_ref']} undefined")
        if ct["conductor"]["material_ref"] not in mats:
            raise ConfigError("conductor material undefined")
        prev = None
        for L in ct["layers"]:
            if prev is not None and abs(val(L["r_inner_m"]) - prev) > 1e-9:
                raise ConfigError(f"cable layers of {t} are not contiguous at {L['name']}")
            if val(L["r_outer_m"]) <= val(L["r_inner_m"]):
                raise ConfigError("layer with non-positive thickness")
            prev = val(L["r_outer_m"])
    for key in ("material_ref",):
        for ref in (cfg["installation"]["backfill"][key], cfg["installation"]["native_soil"][key]):
            if ref not in mats:
                raise ConfigError(f"material {ref} undefined")
    if cfg["background"]["applied_at"]["location"] not in ("far_boundary", "far_boundary_and_surface"):
        raise ConfigError("background may only be applied at the domain boundary")
    return True


def load_config(path_or_dict):
    cfg = path_or_dict if isinstance(path_or_dict, dict) else json.loads(Path(path_or_dict).read_text(encoding="utf-8"))
    validate_config(cfg)
    return cfg


# ----------------------------------------------------------------------------------------------- materials
_CURVE_CACHE = {}


def measured_curve(dataset_material_id):
    if dataset_material_id in _CURVE_CACHE:
        return _CURVE_CACHE[dataset_material_id]
    C = pd.read_csv(PKG / "03_Installation_and_Materials" / "Material_Curves.csv", low_memory=False)
    c = C[(C.material_id == dataset_material_id) & (C.curve_type == "thermal_conductivity_dryout")]
    if len(c) == 0:
        raise ConfigError(f"no thermal conductivity curve for {dataset_material_id}")
    assert (c.x_unit == "%").all(), "moisture axis must be volumetric percent"
    x = c.x_value.values / 100.0
    y = c.y_value.values
    if not (x.min() >= 0 and x.max() < 0.7):
        raise ConfigError("moisture fraction out of range after % -> m3/m3")
    g = pd.DataFrame({"x": np.round(x * 200) / 200, "y": y}).groupby("x").y.median()
    dry_x, dry_y = float(x.min()), float(y[np.argmin(x)])
    xs = np.r_[dry_x, g.index.values[g.index.values > dry_x]]
    ys = np.r_[dry_y, g.values[g.index.values > dry_x]]
    _CURVE_CACHE[dataset_material_id] = (xs, ys)
    return xs, ys


def curve_gap_at(curve, theta):
    xs, _ = curve
    j = int(np.clip(np.searchsorted(xs, theta), 1, len(xs) - 1))
    return (xs.min() <= theta <= xs.max()) and (xs[j] - xs[j - 1] > GAP_PTS) and (xs[j - 1] < theta < xs[j])


def johansen_k(theta, porosity, rho_dry, q, coarse):
    """unfrozen mineral-soil Johansen/Dai approximation with the V4 constants (no silent clipping of theta)."""
    if not (0.0 < theta <= porosity):
        raise ValueError(f"theta={theta} outside (0, porosity={porosity}]; no silent clipping")
    k_dry = (0.135 * rho_dry + 64.7) / (2700.0 - 0.947 * rho_dry)
    k_o = 2.0 if q > 0.2 else 3.0
    k_s = 8.8 ** q * k_o ** (1 - q)
    k_sat = k_s ** (1 - porosity) * 0.57 ** porosity
    Sr = theta / porosity
    if coarse:
        Ke = 0.7 * math.log10(Sr) + 1.0 if Sr > 0.05 else 0.0
    else:
        Ke = math.log10(Sr) + 1.0 if Sr > 0.1 else 0.0
    return k_dry + max(Ke, 0.0) * (k_sat - k_dry)


def conductivity(mat, theta=None):
    c = mat["conductivity"]
    if c["type"] == "constant":
        return float(val(c["k_W_per_mK"]))
    if theta is None:
        raise ConfigError("moisture-dependent material needs a local theta (scenario or measured)")
    if c["type"] == "measured_curve":
        curve = measured_curve(c["dataset_material_id"])
        xs, ys = curve
        extension=c.get("dry_extension")
        if extension not in (None,"constant_to_zero"):
            raise ConfigError("Unknown dry thermal conductivity extension")
        if extension=="constant_to_zero" and 0.<=theta<xs.min():
            return float(ys[0])  # declared finite dry-matrix limit; theta is not clipped
        if not (xs.min() <= theta <= xs.max()):
            raise ValueError(f"theta={theta:.4f} outside the measured curve range [{xs.min():.4f}, {xs.max():.4f}]")
        if c["gap_policy"] == "error" and curve_gap_at(curve, theta):
            raise ValueError(f"theta={theta:.4f} lies in a gap of the measured curve of {c['dataset_material_id']}; not interpolated")
        return float(np.interp(theta, xs, ys))
    if c["type"] == "johansen_approximation":
        return johansen_k(theta, float(val(c["porosity"])), float(val(c["dry_bulk_density_kg_per_m3"])),
                          float(val(c["quartz_proxy"])), bool(c.get("coarse", True)))
    raise ConfigError(f"unknown conductivity type {c['type']}")


def heat_capacity(mat, theta=None, T_C=20.0):
    h = mat["heat_capacity"]
    if h["type"] == "constant_volumetric":
        return float(val(h["Cv_J_per_m3K"]))
    if theta is None:
        raise ConfigError("bulk porous heat capacity needs theta")
    cs20 = float(val(h["solid_specific_heat_20C_J_per_kgK"]))
    cs70 = float(val(h["solid_specific_heat_70C_J_per_kgK"]))
    cs = cs20 + (cs70 - cs20) * np.clip((np.asarray(T_C) - 20.0) / 50.0, 0.0, 1.0)
    return float(val(h["dry_bulk_density_kg_per_m3"])) * cs + theta * RHO_W * C_W      # BULK basis


def material_enthalpy(mat,theta,T_C):
    """Integral of Cv(T,theta)dT, referenced to 0 C (fixed local moisture)."""
    T=np.asarray(T_C,float);h=mat["heat_capacity"]
    if h["type"]=="constant_volumetric":
        return float(val(h["Cv_J_per_m3K"]))*T
    rho=float(val(h["dry_bulk_density_kg_per_m3"]))
    c0=float(val(h["solid_specific_heat_20C_J_per_kgK"]))
    slope=(float(val(h["solid_specific_heat_70C_J_per_kgK"]))-c0)/50.
    d=np.clip(T-20.,0.,50.)
    integral=.5*d*d+50.*np.maximum(T-70.,0.)
    return (rho*c0+theta*RHO_W*C_W)*T+rho*slope*integral


def event_time_grid(start,end,dt_s,events=()):
    if dt_s<=0 or end<start:
        raise ConfigError("Positive dt and ordered time bounds required")
    # Exact forcing events/endpoints, with nominal steps restarted at each event.
    # Decimal measurement times can differ by round-off at nominally equal knots.
    # Merge within 1e-8 h (36 microseconds), far below these hourly/minute inputs.
    raw=sorted(set([float(start),float(end)]+[float(t) for t in events if start<t<end]))
    knots=[float(start)]
    for value in raw[1:-1]:
        if value-knots[-1]>1e-8 and end-value>1e-8:
            knots.append(value)
    if end>start:knots.append(float(end))
    times=[float(start)]
    for a,b in zip(knots[:-1],knots[1:]):
        while times[-1]+dt_s/3600.<b-1e-10:
            times.append(times[-1]+dt_s/3600.)
        times.append(b)
    return np.asarray(times)


# ----------------------------------------------------------------------------------------------- geometry / regions
def build_regions(cfg, refine=1):
    if "radial_single_cable" not in cfg["solver_support"]:
        raise NotImplementedError(f"case {cfg['case_id']}: radial solver is not listed in solver_support {cfg['solver_support']}; "
                                  "use the cross-section solver (neighbouring cables / trench / surface need it)")
    if len(cfg["cables"]) != 1:
        raise NotImplementedError("radial solver handles exactly one cable; multiple cables need the 2D cross-section solver")
    cab = cfg["cables"][0]
    ct = cfg["cable_types"][cab["cable_type"]]
    mats = cfg["materials"]
    inst = cfg["installation"]
    reg = []
    r_c = val(ct["layers"][0]["r_inner_m"])
    reg.append(dict(name="conductor", kind="conductor", r_in=0.0, r_out=r_c, mat=ct["conductor"]["material_ref"], n=4 * refine, scale="lin"))
    for L in ct["layers"]:
        reg.append(dict(name=L["name"], kind="cable_layer", r_in=val(L["r_inner_m"]), r_out=val(L["r_outer_m"]), mat=L["material_ref"], n=5 * refine, scale="log"))
    r = reg[-1]["r_out"]
    if cab.get("duct_ref"):
        d = next(x for x in inst.get("ducts", []) if x["duct_id"] == cab["duct_ref"])
        r_di = val(d["inner_diameter_m"]) / 2
        r_do = r_di + val(d["wall_m"])
        if r_di <= r:
            raise ConfigError("duct inner radius must exceed the cable outer radius")
        reg.append(dict(name="duct_interior", kind="duct_interior", r_in=r, r_out=r_di, mat=d["interior_material_ref"], n=8 * refine, scale="log"))
        reg.append(dict(name="duct_wall", kind="duct_wall", r_in=r_di, r_out=r_do, mat=d["wall_material_ref"], n=4 * refine, scale="log"))
        r = r_do
    bf = inst["backfill"]
    if bf["shape"] != "circle_equivalent":
        raise NotImplementedError("rectangular backfill needs the 2D cross-section solver; give an equivalent radius only as a labelled approximation")
    r_bf = val(bf["outer_radius_m"])
    if r_bf <= r:
        raise ConfigError("backfill outer radius must exceed the duct/cable outer radius")
    reg.append(dict(name="backfill", kind="backfill", r_in=r, r_out=r_bf, mat=bf["material_ref"], n=24 * refine, scale="log"))
    R_far = val(cfg["domain"]["far_radius_m"])
    if R_far <= r_bf:
        raise ConfigError("far radius must exceed the backfill radius")
    reg.append(dict(name="native_soil_near", kind="native", r_in=r_bf, r_out=R_far, mat=inst["native_soil"]["material_ref"], n=60 * refine, scale="log"))
    return reg, ct, cab


def build_grid(cfg, refine=1):
    regions, ct, cab = build_regions(cfg, refine)
    r_in, r_out, r_node, rid, k, Cv_fun = [], [], [], [], [], []
    ls = cfg["local_state"]
    theta_of = {"backfill": float(val(ls["backfill"]["theta"])), "native": float(val(ls["native_near"]["theta"]))}
    for ri, R in enumerate(regions):
        n = R["n"]
        edges = np.linspace(R["r_in"], R["r_out"], n + 1) if R["scale"] == "lin" else np.geomspace(R["r_in"], R["r_out"], n + 1)
        mat = cfg["materials"][R["mat"]]
        th = theta_of.get(R["kind"])
        kk = conductivity(mat, th)
        for a, b in zip(edges[:-1], edges[1:]):
            r_in.append(a); r_out.append(b); rid.append(ri)
            r_node.append(b / math.sqrt(2.0) if a == 0.0 else math.sqrt(a * b))
            k.append(kk)
        R["theta"] = th
        R["k"] = kk
    r_in, r_out, r_node, k = map(np.array, (r_in, r_out, r_node, k))
    rid = np.array(rid)
    area = math.pi * (r_out ** 2 - r_in ** 2)
    N = len(k)
    G = np.zeros(N - 1)
    for i in range(N - 1):
        rf = r_out[i]
        G[i] = 2 * math.pi / (math.log(rf / r_node[i]) / k[i] + math.log(r_node[i + 1] / rf) / k[i + 1])
    Gb = 2 * math.pi * k[-1] / math.log(r_out[-1] / r_node[-1])
    return dict(regions=regions, ct=ct, cab=cab, r_in=r_in, r_out=r_out, r_node=r_node, rid=rid, k=k, area=area, G=G, Gb=Gb, N=N,
                theta_of=theta_of)


# ----------------------------------------------------------------------------------------------- losses
def conductor_loss_per_m(ct, I, Tc):
    c = ct["conductor"]
    R = float(val(c["R_dc_ref_ohm_per_m"])) * (1 + float(val(c["alpha_per_K"])) * (Tc - float(val(c["T_ref_C"]))))
    qc = I ** 2 * R * (1 + float(val(ct["losses"]["skin_proximity_factor_Y"])))
    return qc


def source_vector(grid, I, Tc, cfg):
    ct = grid["ct"]
    qc = conductor_loss_per_m(ct, I, Tc)
    lam1 = float(val(ct["losses"].get("screen_loss_factor_lambda1", {"value": 0.0})))
    q_diel = float(val(ct["losses"]["dielectric_W_per_m"]))
    S = np.zeros(grid["N"])
    cond = grid["rid"] == 0
    S[cond] += qc * grid["area"][cond] / grid["area"][cond].sum()
    if lam1 != 0.0:
        sc = [i for i, R in enumerate(grid["regions"]) if R["name"].lower().startswith("screen")]
        if not sc:
            raise ConfigError("screen_loss_factor_lambda1 given but the cable has no layer named 'screen*'")
        m = np.isin(grid["rid"], sc)
        S[m] += lam1 * qc * grid["area"][m] / grid["area"][m].sum()
    if q_diel != 0.0:
        ins = [i for i, R in enumerate(grid["regions"]) if R["name"].lower().startswith("insulation")]
        if not ins:
            raise ConfigError("dielectric loss given but no layer named 'insulation*'")
        m = np.isin(grid["rid"], ins)
        S[m] += q_diel * grid["area"][m] / grid["area"][m].sum()
    return S, qc * (1 + lam1) + q_diel


# ----------------------------------------------------------------------------------------------- series helpers
def _series_hold(t_new, s):
    t = np.asarray(s["t_h"], float); v = np.asarray(s["values"], float)
    idx = np.clip(np.searchsorted(t, t_new, side="right") - 1, 0, len(t) - 1)
    return v[idx]


def _series_lin(t_new, s):
    return np.interp(t_new, np.asarray(s["t_h"], float), np.asarray(s["values"], float))


# ----------------------------------------------------------------------------------------------- transient solve
def simulate(cfg, dt_s=600.0, refine=1, future_current_A=None, include_history=False, picard=20, validate=True):
    """Run previous-load history then the assessment window. Returns DataFrame (+ attrs)."""
    if validate:
        validate_config(cfg)
    g = build_grid(cfg, refine)
    N = g["N"]; regions = g["regions"]; ct = g["ct"]
    mats = cfg["materials"]
    hist = cfg["loading"]["previous"]["current_A"]
    fut = cfg["loading"]["future"]["current_A"]
    t_hist0 = float(hist["t_h"][0])
    t0 = float(fut["t_h"][0])
    t_end = float(fut["t_h"][-1])
    if t_hist0 >= t0:
        raise ConfigError("previous loading must start before the assessment window")
    hist_len = t0 - t_hist0
    warnings = []
    if hist_len < 72.0:
        warnings.append(f"previous-load history is only {hist_len:.0f} h; the local ground may not be in a representative thermal state (several days needed)")
    bg = cfg["background"]["temperature"]
    ls = cfg["local_state"]
    # initial temperature: cable layers/duct = background at start; backfill and native cells = their own local initial states
    T = np.empty(N)
    T[:] = float(_series_lin(t_hist0, bg))
    bf_i = [i for i, R in enumerate(regions) if R["kind"] == "backfill"]
    nat_i = [i for i, R in enumerate(regions) if R["kind"] == "native"]
    T[np.isin(g["rid"], bf_i)] = float(val(ls["backfill"]["T_initial_C"]))
    T[np.isin(g["rid"], nat_i)] = float(val(ls["native_near"]["T_initial_C"]))
    def enthalpy(Tvec):
        values=np.empty(N)
        for ri,region in enumerate(regions):
            mask=g["rid"]==ri
            values[mask]=material_enthalpy(mats[region["mat"]],region["theta"],Tvec[mask])*g["area"][mask]
        return values
    def capacities(Tvec):
        values=np.empty(N)
        for ri,region in enumerate(regions):
            mask=g["rid"]==ri
            values[mask]=heat_capacity(mats[region["mat"]],region["theta"],Tvec[mask])*g["area"][mask]
        return values
    events=list(hist["t_h"])+list(fut["t_h"])+list(bg["t_h"])
    t_grid=event_time_grid(t_hist0,t_end,dt_s,events)
    T_assessment=None
    cond = g["rid"] == 0
    w_c = g["area"][cond] / g["area"][cond].sum()
    rows = []
    Gl = np.r_[0.0, g["G"]]; Gr = np.r_[g["G"], g["Gb"]]
    gen_cum = out_cum = stored_cum = 0.0
    gen_a0 = out_a0 = stored_a0 = None
    stored_reg_cum = {ri: 0.0 for ri in range(len(regions))}
    for n in range(1, len(t_grid)):
        t_old, t_new = t_grid[n - 1], t_grid[n]
        step_s=(t_new-t_old)*3600.
        tm = 0.5 * (t_old + t_new)
        I = float(_series_hold(tm, hist)) if tm < t0 else (float(_series_hold(tm, fut)) if future_current_A is None else float(future_current_A))
        Tbg_new = float(_series_lin(t_new, bg))
        H_old=enthalpy(T)
        C = capacities(T)
        Tn = T.copy()
        converged = False
        for _pic in range(picard):
            delta=Tn-T
            H_guess=enthalpy(Tn)
            C=np.divide(H_guess-H_old,delta,out=capacities(T).copy(),where=np.abs(delta)>1e-7)
            Tc = float((Tn[cond] * w_c).sum())
            S, qtot = source_vector(g, I, Tc, cfg)
            ab = np.zeros((3, N)); ab[1] = C / step_s + Gl + Gr; ab[0, 1:] = -g["G"]; ab[2, :-1] = -g["G"]
            rhs = C / step_s * T + S
            rhs[-1] += g["Gb"] * Tbg_new
            Tnew = solve_banded((1, 1), ab, rhs)
            converged = np.max(np.abs(Tnew - Tn)) < 1e-9
            Tn = Tnew
            if converged:
                break
        if not converged:
            raise ConfigError(
                f"Picard iteration did not converge at t={t_new:.4f} h (I={I:.1f} A) after {picard} iterations; "
                "increase picard= or reduce dt_s")
        Tc = float((Tn[cond] * w_c).sum())
        S, qtot = source_vector(g, I, Tc, cfg)            # implicit-state source used in the energy balance
        Qb = g["Gb"] * (Tn[-1] - Tbg_new)
        dE_cells = enthalpy(Tn)-H_old
        gen_cum += float(S.sum()) * step_s
        out_cum += Qb * step_s
        stored_cum += float(dE_cells.sum())
        in_window = t_new >= t0 - 1e-9
        if T_assessment is None and abs(t_new-t0)<1e-9:
            T_assessment=Tn.copy()
            gen_a0,out_a0,stored_a0=gen_cum,out_cum,stored_cum
        if t_old >= t0-1e-9:
            for ri in range(len(regions)):
                stored_reg_cum[ri]+=float(dE_cells[g["rid"]==ri].sum())
        T = Tn
        if in_window or include_history:
            rec = dict(t_h=t_new, I_A=I, T_background_C=Tbg_new, T_conductor_C=Tc, heat_generated_W_per_m=float(S.sum()),
                       heat_out_far_boundary_W_per_m=Qb)
            for ri, R in enumerate(regions):
                m = g["rid"] == ri
                rec[f"T_{R['name']}_C"] = float((T[m] * g["area"][m]).sum() / g["area"][m].sum())
            for ri in range(len(regions) - 1):
                last = np.where(g["rid"] == ri)[0][-1]
                rec[f"Q_{regions[ri]['name']}_to_{regions[ri+1]['name']}_W_per_m"] = float(g["G"][last] * (T[last] - T[last + 1]))
            if gen_a0 is not None:
                for ri, R in enumerate(regions):
                    rec[f"stored_dE_{R['name']}_J_per_m"] = stored_reg_cum[ri]
                rec["stored_dE_total_J_per_m"] = stored_cum - stored_a0
                rec["energy_balance_residual_J_per_m"] = (gen_cum - gen_a0) - (stored_cum - stored_a0) - (out_cum - out_a0)
            rows.append(rec)
    df = pd.DataFrame(rows)
    enthalpy_check={}
    if T_assessment is not None:
        change=enthalpy(T)-enthalpy(T_assessment)
        for ri,region in enumerate(regions):
            dH=float(change[g["rid"]==ri].sum());stored=stored_reg_cum[ri]
            enthalpy_check[region["name"]]=dict(dH_J_per_m=dH,stored_dE_J_per_m=stored,
                                              frac_diff=(dH-stored)/max(abs(dH),1e-12))
    df.attrs.update(dict(
        case_id=cfg["case_id"], warnings=warnings, solver="radial_single_cable (thermal only)",
        moisture="scenario/measured local states; moisture transport NOT implemented; no dry-out time is computed",
        scenario_parameters={"backfill_theta": g["theta_of"]["backfill"], "native_near_theta": g["theta_of"]["native"]},
        regions=[dict(name=R["name"], kind=R["kind"], r_in_m=R["r_in"], r_out_m=R["r_out"], k_W_per_mK=R["k"], theta=R["theta"]) for R in regions],
        background_applied_at="far boundary only (Dirichlet), r_far=%.4f m" % val(cfg["domain"]["far_radius_m"]),
        total_generated_J_per_m=gen_cum, total_out_J_per_m=out_cum, total_stored_J_per_m=stored_cum,
        history_hours=hist_len, enthalpy_check=enthalpy_check))
    return df


def steady_state(cfg, current_A, T_background_C, refine=1, picard=40):
    """steady solution at constant current and constant boundary temperature; returns (T_cells, grid, q_total)."""
    g = build_grid(cfg, refine)
    N = g["N"]
    cond = g["rid"] == 0
    w_c = g["area"][cond] / g["area"][cond].sum()
    Tn = np.full(N, float(T_background_C))
    converged_ss = False
    for _p in range(picard):
        Tc = float((Tn[cond] * w_c).sum())
        S, q = source_vector(g, current_A, Tc, cfg)
        ab = np.zeros((3, N))
        Gl = np.r_[0.0, g["G"]]; Gr = np.r_[g["G"], g["Gb"]]
        ab[1] = Gl + Gr; ab[0, 1:] = -g["G"]; ab[2, :-1] = -g["G"]
        rhs = S.copy(); rhs[-1] += g["Gb"] * T_background_C
        Tnew = solve_banded((1, 1), ab, rhs)
        if np.max(np.abs(Tnew - Tn)) < 1e-10:
            Tn = Tnew; converged_ss = True; break
        Tn = Tnew
    if not converged_ss:
        raise ConfigError(
            f"steady_state Picard did not converge after {picard} iterations "
            f"(I={current_A:.1f} A, Tbg={T_background_C:.1f} C); increase picard=")
    return Tn, g, q


# ----------------------------------------------------------------------------------------------- current search
def peak_conductor_temperature(cfg, current_A, dt_s=600.0, refine=1):
    df = simulate(cfg, dt_s=dt_s, refine=refine, future_current_A=current_A)
    return float(df.T_conductor_C.max()), df


def max_constant_current(cfg, T_limit_C, dt_s=600.0, refine=1, I_lo=0.0, tol_A=0.05, monotone_check=True):
    """largest constant future current whose WHOLE-window conductor temperature stays <= T_limit_C (thermal-only, scenario moisture).
    Returns dict(feasible, I_star_A, peak_C, monotone_ok). If the limit is already exceeded at I_lo the case is INFEASIBLE."""
    p_lo, _ = peak_conductor_temperature(cfg, I_lo, dt_s, refine)
    if p_lo > T_limit_C:
        return dict(feasible=False, I_star_A=None, peak_C=p_lo, monotone_ok=True,
                    note="limit exceeded at the lowest current under the stated initial state (infeasible, not a rating)")
    I_hi = max(10.0, 2 * I_lo)
    while peak_conductor_temperature(cfg, I_hi, dt_s, refine)[0] <= T_limit_C:
        I_hi *= 2
        if I_hi > 1e5:
            raise RuntimeError("no upper bracket found")
    mono = True
    if monotone_check:
        pts = np.linspace(I_lo, I_hi, 6)
        pk = [peak_conductor_temperature(cfg, i, dt_s, refine)[0] for i in pts]
        mono = bool(np.all(np.diff(pk) >= -1e-9))      # non-decreasing: below the previous load the window peak is the initial state (flat)
        if not mono:
            return dict(feasible=None, I_star_A=None, peak_C=None, monotone_ok=False,
                        note="monotonicity check failed: peak conductor temperature does not increase with current; "
                             "the loading history or the starting state is inconsistent with a simple rating search; "
                             "inspect the time series before trusting any result")
    lo, hi = I_lo, I_hi
    while hi - lo > tol_A:
        mid = 0.5 * (lo + hi)
        if peak_conductor_temperature(cfg, mid, dt_s, refine)[0] <= T_limit_C:
            lo = mid
        else:
            hi = mid
    pk, _ = peak_conductor_temperature(cfg, lo, dt_s, refine)
    return dict(feasible=True, I_star_A=lo, peak_C=pk, monotone_ok=mono,
                note="thermal-only radial model; local moisture states are scenarios; whole-window constraint, not hourly maxima")


if __name__ == "__main__":
    import sys
    cfgp = sys.argv[1] if len(sys.argv) > 1 else str(HERE.parent / "examples" / "example_pge_reference_single_cable_radial.json")
    cfg = load_config(cfgp)
    df = simulate(cfg)
    print(df[["t_h", "I_A", "T_background_C", "T_conductor_C"]].tail(3).to_string(index=False))
    print("warnings:", df.attrs["warnings"]); print("moisture:", df.attrs["moisture"])
