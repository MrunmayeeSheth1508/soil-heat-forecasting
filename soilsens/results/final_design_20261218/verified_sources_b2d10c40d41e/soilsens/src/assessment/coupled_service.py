"""assessment/coupled_service.py - forecast-informed whole-horizon ampacity assessment with the COUPLED hydrothermal 2D model.

forecast (or declared / observed environment) -> physics.environment (T profile, moisture profile, rain)
 -> physics.installation (supported 2D case) -> physics.coupled (heat + liquid + vapour + energy transport)
 -> whole-horizon current search for the coupled solver (guarded, explicit statuses) -> saved run.

Everything returned says what it is: scope string, assumptions, environment provenance, status. No number is returned from a failed
or unbracketed search. Compare with assessment/service.py (radial, thermal-only, scenario moisture), which is kept unchanged.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sqlite3
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..forecasting.inference import forecast_issue
from ..physics import coupled as C, environment as E, hydro as H, installation as INS, surface as SF

# Capture identity when importing code, not when a later case happens to run.
# This matters for long batches while another process edits the checkout.
from ..physics import integral_conductivity as _integral,angular_cable as _angular
_LOADED_PHYSICS_SOURCE_SHA256={Path(p).name:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in
    (C.__file__,H.__file__,E.__file__,INS.__file__,SF.__file__,C.X2D.__file__,C.R.__file__,_integral.__file__,_angular.__file__)}
_LOADED_ASSESSMENT_SOURCE_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

RUNS = Path(__file__).resolve().parents[2] / "results" / "coupled_runs"
DB = RUNS / "registry.sqlite"
HORIZON_H, PRE_H = 72, 96

# hydraulic parameters: Darmstadt measured retention/K; porosities are the published values (V4 16.7)
_DS = {"fbf": ("DARM_FBF", 0.404), "sand": ("DARM_SAND", 0.391), "silt": ("DARM_SILT", 0.356), "loam": ("DARM_LOAM", 0.364)}
_HCACHE: dict = {}

# configuration material -> hydraulic material (native-soil hydraulics are a declared PROXY: Darmstadt measured curves stand in)
BED = {"sand_bed": ("DARM_SAND", 1620.0, 740.0, 860.0, "sand"), "silt_bed": ("DARM_SILT", 1720.0, 770.0, 870.0, "silt"),
       "loam_bed": ("DARM_LOAM", 1750.0, 800.0, 890.0, "loam")}


def hyd(name, *, vapour_model="constant", clay_fraction=None, **kw):
    if vapour_model not in ("constant","cass_saito"):raise ValueError("Unknown vapour model")
    if vapour_model=="cass_saito" and clay_fraction is None:raise ValueError("Cass/Saito requires an explicit clay mass fraction")
    key = (name, vapour_model, clay_fraction, tuple(sorted(kw.items())))
    if key not in _HCACHE:
        ds, ths = _DS[name]
        factory=H.CassSaitoMaterial if vapour_model=="cass_saito" else H.HydraulicMaterial
        if vapour_model=="cass_saito":kw["clay_fraction"]=clay_fraction
        _HCACHE[key] = factory(name, ds, ths, **kw)
    return _HCACHE[key]


def add_bedding(cfg, key):
    """add a Darmstadt measured bedding (thermal conductivity curve + bulk heat capacity) as a backfill material"""
    ds, rho, cs20, cs70, hname = BED[key]
    from make_examples import sn
    cfg["materials"][key] = {"kind": "backfill",
        "conductivity": {"type": "measured_curve", "dataset_material_id": ds, "curve_type": "thermal_conductivity_dryout", "gap_policy": "error"},
        "heat_capacity": {"type": "bulk_porous", "dry_bulk_density_kg_per_m3": sn(rho, "kg/m3", "sourced", "Verschaffel-Drefke 2021 Basic Bedding Properties"),
                          "solid_specific_heat_20C_J_per_kgK": sn(cs20, "J/kgK", "sourced", "same, 20 C"),
                          "solid_specific_heat_70C_J_per_kgK": sn(cs70, "J/kgK", "sourced", "same, 70 C")}}
    return hname


def build_case(env: E.Environment, *, arrangement="single_ducted", cable_id=None, burial_m=None, backfill_material="backfill_FBF",
               backfill_width_m=0.60, prior_A=250.0, future_A=250.0, h_fine_m=0.010, h_max_m=0.40, T_limit_C=None, native_proxy="sand",
               x_half_m=None, depth_m=None, circuit_spacing_m=0.30, h_max_y_m=None, initial_time_h=None, horizon_h=None):
    initial_time_h=float(env.t_h[0] if initial_time_h is None else initial_time_h)
    horizon_h=float(env.t_h[-1] if horizon_h is None else horizon_h)
    if not env.t_h[0]<=initial_time_h<=0. or not 0.<horizon_h<=env.t_h[-1]:
        raise ValueError("Declared thermal initialization/assessment window is outside supplied environment")
    depths, Tp = env.T_profile()
    cfg = INS.build_cfg2d(env.t_h, Tp, depths, prior_A=prior_A, future_A=future_A, arrangement=arrangement, cable_id=cable_id, burial_m=burial_m,
                          backfill_material=backfill_material if backfill_material in ("backfill_FBF", "native_sand") else "backfill_FBF",
                          backfill_width_m=backfill_width_m, h_fine_m=h_fine_m, h_max_m=h_max_m, T_limit_C=T_limit_C,
                          x_half_m=x_half_m, depth_m=depth_m, circuit_spacing_m=circuit_spacing_m, pre_h=-initial_time_h, horizon_h=horizon_h)
    # The builder's generic state uses its first profile column. A supplied
    # environment can contain an older unused buffer, so pin both local thermal
    # references to the actual declared warm-up start before model creation.
    burial=float(C.R.val(cfg["installation"]["burial"]["depth_m"]))
    temperature=float(env.T_at(burial,initial_time_h))
    for key in ("backfill","native_near"):
        cfg["local_state"][key]["T_initial_C"].update(value=temperature,source="Background at declared warm-up start t="+str(initial_time_h)+" h")
    if h_max_y_m is not None:cfg["domain"]["cross_section"]["h_max_y_m"]=h_max_y_m
    bf_h = "fbf"
    if backfill_material in BED:
        bf_h = add_bedding(cfg, backfill_material)
        cfg["installation"]["backfill"]["material_ref"] = backfill_material
    elif backfill_material == "native_sand":
        cfg["installation"]["backfill"]["material_ref"] = "native_sand"; bf_h = native_proxy
    hmap = {"backfill_FBF": "fbf", "native_sand": native_proxy}
    for k in BED:
        if k in cfg["materials"]:
            hmap[k] = BED[k][4]
    if backfill_material == "native_sand":
        hmap["native_sand"] = native_proxy
    return cfg, hmap


def make_model(env, cfg, hmap, *, transport=True, vapour=True, vapour_storage=True, thermal_liquid=False, use_surface=False, backfill_init="equilibrium",
               native_proxy="sand", gravity=True, balanced=True, refine=1.0, native_init="background", e_pot_mm_h=0.0, k_scale=1.0, K_scale=1.0, footprint_correction=True,
               vapour_model="constant", clay_fraction=None, conductivity_convention="as_measured", property_reference_C=20.,
               liquid_viscosity=False, stefan=False, thermal_liquid_gain=None, dry_endpoint_head_m=None, measured_gap_policy="error", liquid_face="harmonic", angular_sectors=None, moisture_policy="strict", initial_time_h=None):
    initial_time_h=float(env.t_h[0] if initial_time_h is None else initial_time_h)
    if not np.isfinite(initial_time_h) or not env.t_h[0]<=initial_time_h<=env.t_h[-1]:
        raise ValueError("Native moisture initialization time is outside supplied environment")
    names = set(hmap.values())
    mats = {n: hyd(n, K_scale=K_scale, vapour_model=vapour_model,
                   clay_fraction=clay_fraction.get(n) if isinstance(clay_fraction,dict) else clay_fraction,
                   liquid_viscosity=liquid_viscosity,stefan=stefan,dry_endpoint_head_m=dry_endpoint_head_m) for n in names}
    if measured_gap_policy not in ("error","interpolate_labelled"):raise ValueError("Unknown measured-property gap policy")
    cfg=copy.deepcopy(cfg)
    for name in hmap:
        conductivity=cfg["materials"][name]["conductivity"]
        if conductivity["type"]=="measured_curve":
            conductivity["gap_policy"]=measured_gap_policy
    if dry_endpoint_head_m is not None:
        for name in hmap:
            conductivity=cfg["materials"][name]["conductivity"]
            if conductivity["type"]=="measured_curve":
                conductivity["dry_extension"]="constant_to_zero"
                conductivity["dry_extension_source"]="Explicit unmeasured dry limit at lowest measured matrix conductivity; paired with adsorptive dry retention tail"
    native = mats[native_proxy]
    flags = {"moisture_admissibility_policy":moisture_policy}
    if moisture_policy not in ("strict","legacy_clip_labelled"):raise ValueError("Unknown moisture admissibility policy")
    if moisture_policy=="strict":E.validate_material_environment(env,native)
    far = E.far_head_function(env, native, flags, policy=moisture_policy) if transport else None
    def _clip_init(Y):
        th = env.theta_at(Y.ravel(), initial_time_h).reshape(Y.shape)
        lo,hi=(float(native.th_tab[0]),native.theta_s) if moisture_policy=="strict" else (native.theta_r+3e-4,native.theta_s-3e-4)
        flags["initial_native_above_porosity_cells"] = int((th >= hi).sum()); flags["initial_native_below_residual_cells"] = int((th <= lo).sum())
        return np.clip(th, lo, hi)
    th0 = _clip_init if native_init == "background" else None
    sf = None
    m = C.CoupledModel(cfg, hmap, mats, refine=refine, transport=transport, vapour=vapour, vapour_storage=vapour_storage, thermal_liquid=thermal_liquid,
                       gravity=gravity, far_head=far, theta_native0=th0, backfill_init=backfill_init, balanced=balanced, k_scale=k_scale, footprint_correction=footprint_correction,
                       conductivity_convention=conductivity_convention,property_reference_C=property_reference_C,thermal_liquid_gain=thermal_liquid_gain,liquid_face=liquid_face,angular_sectors=angular_sectors)
    if use_surface and transport:
        sf = SF.attach_surface(m,env.t_h,env.rain_mm_h,e_pot_mm_h=e_pot_mm_h)
    # initial native moisture clipped into the valid range, counted
    return m, flags, sf


def assess_coupled(station, issue, mode, model="GRU_V3", *, T_limit_C=90.0, prior_A=250.0, proposed_A=None, search=True, save=True, shape_fn=None,
                   env_override=None, tag="", physics_profile=None, search_checkpoint_dir=None, I_guess=500.0, dt_h=1.0, pre_h=PRE_H, horizon_h=HORIZON_H, verification_dt_h=.25, design_metadata=None, **kw):
    """Assess constant loading or an explicit absolute-ampere waveform.

    With search=False, shape_fn is applied at its supplied ampere values;
    proposed_A must then be omitted. With search=True its multiplier is searched.
    """
    t0 = time.time()
    profile_metadata=None
    if "e_pot_mm_h" in kw:
        demand=np.asarray(kw["e_pot_mm_h"],float)
        kw["e_pot_mm_h"]=float(demand) if demand.ndim==0 else demand.tolist()
    if physics_profile is not None:
        from .physics_profiles import resolve_physics_profile
        kw,profile_metadata=resolve_physics_profile(physics_profile,kw)
    case_kw = {k: kw.pop(k) for k in list(kw) if k in ("arrangement", "cable_id", "burial_m", "backfill_material", "backfill_width_m", "h_fine_m", "h_max_m",
                                                      "native_proxy", "x_half_m", "depth_m", "circuit_spacing_m", "h_max_y_m")}
    model_kw = {k: kw.pop(k) for k in list(kw) if k in ("transport", "vapour", "vapour_storage", "thermal_liquid", "use_surface", "backfill_init", "gravity",
                                                      "balanced", "refine", "native_init", "e_pot_mm_h", "k_scale", "K_scale", "footprint_correction",
                                                      "vapour_model", "clay_fraction", "conductivity_convention", "property_reference_C",
                                                      "liquid_viscosity", "stefan", "thermal_liquid_gain", "dry_endpoint_head_m", "measured_gap_policy", "liquid_face", "angular_sectors", "moisture_policy")}
    scen = kw.pop("scenario", None)
    if kw:
        raise ValueError(f"Unsupported assessment options: {sorted(kw)}")
    out = dict(station=station, issue=str(pd.Timestamp(issue)), mode=mode, model=model if mode == "trained_forecast" else None, T_limit_C=T_limit_C,
               physics_version=C.FORMULATION_VERSION, prior_A=prior_A, pre_h=pre_h, horizon_h=horizon_h, load_shape=getattr(shape_fn,"spec",None), case=case_kw, physics=model_kw, scenario=scen, tag=tag, status="ok", scope=C.COUPLED_SCOPE)
    out["dt_h"]=dt_h;out["verification_dt_h"]=verification_dt_h if search else None
    if profile_metadata is not None:out["physical_profile"]=profile_metadata
    if design_metadata is not None:out["design"]=copy.deepcopy(design_metadata)
    try:
        if search and (not np.isfinite(verification_dt_h) or not 0<verification_dt_h<=dt_h):raise ValueError("Verification timestep must be positive and no larger than search timestep")
        if shape_fn is not None and not search:
            if proposed_A is not None:
                raise ValueError("Fixed waveform uses absolute amperes; omit proposed_A to avoid ambiguous loading")
            if search_checkpoint_dir is not None and not getattr(shape_fn,"spec",None):
                raise ValueError("Persistent fixed waveform needs an explicit load-shape spec")
            events=np.asarray(getattr(shape_fn,"events_h",()),dtype=float)
            sample_times=np.unique(np.r_[0.,horizon_h,events[(events>=0.)&(events<=horizon_h)]])
            samples=np.asarray([shape_fn(t) for t in np.r_[sample_times,.5*(sample_times[1:]+sample_times[:-1])]],dtype=float)
            if not np.isfinite(samples).all() or np.any(samples<0.):
                raise ValueError("Fixed waveform must supply finite nonnegative current amplitudes over the horizon")
        if env_override is not None:
            env = env_override
        else:
            fc = forecast_issue(station, issue, model if mode == "trained_forecast" else "persistence")
            env = E.build_environment(fc, mode, pre_h=pre_h, horizon_h=horizon_h)
        if env.t_h[0] > -pre_h or env.t_h[-1] < horizon_h:
            raise ValueError("Environment does not cover declared prior-load and assessment windows")
        if scen:
            env = E.apply_scenario(env, **scen)
        out["environment"] = dict(provenance=env.provenance, flags=env.flags)
        out["environment_sha256"]=hashlib.sha256(b"".join(np.asarray(v,dtype=np.float64).tobytes() for v in (env.t_h,env.T,env.theta,env.rain_mm_h))).hexdigest()
        out["physics_source_sha256"]=dict(_LOADED_PHYSICS_SOURCE_SHA256)
        out["assessment_source_sha256"]=_LOADED_ASSESSMENT_SOURCE_SHA256
        out["source_fingerprint_scope"]="Imported module versions captured at service import; later checkout edits do not change this execution identity"
        native_proxy = case_kw.get("native_proxy", "sand")
        cfg, hmap = build_case(env, prior_A=prior_A, future_A=prior_A if proposed_A is None else proposed_A, T_limit_C=T_limit_C, initial_time_h=-float(pre_h), horizon_h=float(horizon_h), **case_kw)
        mdl, flags, sf = make_model(env, cfg, hmap, native_proxy=native_proxy, initial_time_h=-float(pre_h), **model_kw)
        out["initialization"]=dict(native_moisture_time_h=-float(pre_h) if model_kw.get("native_init","background")=="background" else None,thermal_start_h=-float(pre_h),thermal_reference_time_h=-float(pre_h),native_mode=model_kw.get("native_init","background"),scope="Declared warm-up start for background initialization; scenario water retains its configured state")
        cfg=mdl.cfg
        out["environment"]["hydraulic_boundary_flags"] = flags
        active_hydraulic_names=sorted(set(mdl.hy.mat_names[mdl.hy.active].tolist()))
        out["active_hydraulic_materials"]=active_hydraulic_names
        out["unused_hydraulic_descriptors"]=sorted(set(mdl.hmat)-set(active_hydraulic_names))
        if profile_metadata is not None and active_hydraulic_names!=["sand"]:raise ValueError("Sand profile has a non-sand active hydraulic material")
        out["hydraulic_assumptions"] = {n: m.assumptions for n, m in mdl.hmat.items()}
        out["active_physical_options"]=mdl.physical_options
        out["limit_observable"]="maximum physical conductor-node temperature" if hasattr(mdl.th,"angular_sectors") else "maximum of per-cable conductor-volume-average temperatures (radial baseline)"
        out["measured_property_policy"]={name:material["conductivity"] for name,material in mdl.cfg["materials"].items() if material.get("conductivity",{}).get("type")=="measured_curve"}
        out["grid"] = dict(Nx=mdl.g.Nx, Ny=mdl.g.Ny, cells=mdl.g.N)
        if search:
            store=None
            if search_checkpoint_dir is not None:
                from .search_checkpoint import SearchCheckpointStore
                store=SearchCheckpointStore(search_checkpoint_dir,dict(case=case_kw,physics=model_kw,scenario=scen,environment_sha256=out["environment_sha256"],
                    physics_sha256=out["physics_source_sha256"],assessment_sha256=out["assessment_source_sha256"],design_metadata=design_metadata,waveform_source_sha256=getattr(shape_fn,"implementation_sha256",None)))
            res = C.find_current_limit(mdl, T_limit_C, prior_A, shape_fn=shape_fn, I_guess=I_guess, dt_h=dt_h, pre_h=pre_h, horizon_h=horizon_h, verify_dt_h=verification_dt_h, checkpoint_store=store)
            if store is not None:out["search_checkpoint_reused"]=store.reused
            traj = res.pop("trajectory", None); warm = res.pop("warm_up_rows", None)
            out["search"] = res
            for k in ("I_star_A", "multiplier", "peak_C", "t_peak_h", "min_margin_C"):
                if res.get(k) is not None:
                    out[k] = res[k]
            if res["status"] != "ok":
                out["status"] = res["status"]
        else:
            store=None
            if search_checkpoint_dir is not None:
                from .search_checkpoint import SearchCheckpointStore
                store=SearchCheckpointStore(search_checkpoint_dir,dict(case=case_kw,physics=model_kw,scenario=scen,environment_sha256=out["environment_sha256"],
                    physics_sha256=out["physics_source_sha256"],assessment_sha256=out["assessment_source_sha256"],design_metadata=design_metadata,waveform_source_sha256=getattr(shape_fn,"implementation_sha256",None)))
                store.bind(mdl,dict(kind="fixed_current",prior_A=prior_A,proposed_A=proposed_A,pre_h=pre_h,horizon_h=horizon_h,dt_h=dt_h,load_shape=out["load_shape"]))
            execute_warm=C.warm_up if store is None else store.warm_up
            execute_peak=C.peak_for if store is None else store.peak_for
            snap,warm=execute_warm(mdl,prior_A,t0=-pre_h,dt_h=dt_h)
            applied_current=shape_fn if shape_fn is not None else (lambda t:prior_A if proposed_A is None else proposed_A)
            pk,traj=execute_peak(mdl,snap,applied_current,horizon_h,dt_h,record=True)
            if store is not None:out["search_checkpoint_reused"]=store.reused
            out["peak_C_at_proposed"] = pk
        if sf is not None:
            out["surface"] = dict(infiltrated_m=sf.infiltrated_m, runoff_m=sf.runoff_m, evaporated_m=sf.evaporated_m,exchange_version=sf.exchange_version,top_hydraulic_materials=sorted(set(sf.material_names)),counter_window_h=[-float(pre_h),float(horizon_h)])
        out["balance_total_m3_per_s"] = mdl.hy.balance_total_m3_per_s()
        out["balance_gross_m3_per_s"] = mdl.hy.balance_gross_m3_per_s()
    except E.MaterialEnvironmentIncompatible as e:
        out.update(status="material_environment_incompatible",error=str(e));traj=warm=None
    except H.HydroWorkLimit as e:
        out.update(status="work_budget_exceeded",error=str(e));traj=warm=None
    except C.DryRangeUnsupported as e:
        out.update(status="dry_range_unsupported", error=str(e)); traj = warm = None
    except (ValueError, INS.UnsupportedInstallation, H.HydroError) as e:
        out.update(status="unsupported_or_failed", error=f"{type(e).__name__}: {e}"); traj = warm = None
    out["runtime_s"] = round(time.time() - t0, 1)
    out["config_hash"] = hashlib.sha1(json.dumps([out["station"], out["issue"], mode, model, case_kw, model_kw, scen, T_limit_C, prior_A, proposed_A, pre_h, horizon_h, out["load_shape"], dt_h, C.FORMULATION_VERSION, out.get("physics_source_sha256"), out.get("environment_sha256"), verification_dt_h if search else None, design_metadata, getattr(shape_fn,"implementation_sha256",None), tag],
                                                 sort_keys=True, default=str).encode()).hexdigest()[:12]
    if save:
        _save(out, locals().get("cfg"), traj, warm)
    return out


def _save(out, cfg, traj, warm):
    RUNS.mkdir(parents=True, exist_ok=True)
    rid = f"{pd.Timestamp.now():%Y%m%d_%H%M%S}_{out['config_hash']}"
    d = RUNS / rid; d.mkdir()
    json.dump(out, open(d / "result.json", "w"), indent=1, default=str)
    if cfg is not None:
        json.dump(cfg, open(d / "config.json", "w"), indent=1, default=str)
    if traj:
        pd.DataFrame(traj).to_csv(d / "trajectory_at_limit.csv", index=False)
    if warm:
        pd.DataFrame(warm).to_csv(d / "warm_up.csv", index=False)
    con = sqlite3.connect(DB)
    con.execute("create table if not exists runs(run_id text primary key, created text, station text, issue text, mode text, model text,"
                " tag text, I_star_A real, multiplier real, status text, config_hash text)")
    con.execute("insert into runs values (?,?,?,?,?,?,?,?,?,?,?)", (rid, str(pd.Timestamp.now()), out["station"], out["issue"], out["mode"], out["model"],
                out.get("tag", ""), out.get("I_star_A"), out.get("multiplier"), out["status"], out["config_hash"]))
    con.commit(); con.close()
    out["run_id"] = rid
