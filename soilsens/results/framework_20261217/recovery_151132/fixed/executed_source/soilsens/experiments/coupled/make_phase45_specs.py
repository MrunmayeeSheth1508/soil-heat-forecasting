"""Generate unified specification suite `specs_phase45.json` covering Priorities 2.2, 3.2-3.4, 4, and 5.

All forecast-driven runs use STRICTLY PURGED primary checkpoints (`GRUp_V3+PM` = purged GRU V3 temperature + causal persistence moisture,
or `GRUp_V1+PM..V4+PM` for pure temperature-forecast ablation).

Groups included:
  1. domain_independence    : (x_half_m, depth_m) in [(2.5,2.5), (3.5,3.0), (5.0,4.5), (6.5,5.5)] across 3 strata cases
  2. physics_feedback       : thermal_only vs liquid vs liquid_vapour vs liquid_vapour+thermal_liquid across 5 strata cases x (GRUp_V3+PM, observed_future)
  3. pure_temp_ablation_pm  : GRUp_V1+PM .. GRUp_V4+PM in liquid_vapour across 5 strata cases (identical hydraulic boundary, isolating T ablation)
  4. loading_and_warmup     : cyclic load shapes (diurnal_500A, evening_peak_500A vs constant), prior_A (125, 250, 375 A), pre_h (48, 96, 144 h)
  5. install_depth          : burial_m in [0.60, 0.82, 1.05, 1.30] m across 3 strata cases
  6. install_cable_size     : 6 Southwire 15 kV Cu EPR sizes (2/0, 4/0, 350, 500, 750, 1000) updating geometry, capacity, DC & AC resistance together
  7. install_backfill       : backfill_FBF, sand_bed, silt_bed, loam_bed, native_sand across 3 strata cases
  8. install_trench_width   : backfill_width_m in [0.40, 0.60, 0.90] m across 3 strata cases
  9. install_native_soil    : native_proxy in [sand, silt, loam] across 3 strata cases
  10. install_arrangement   : single_ducted, single_direct, trefoil_direct, two_circuits (spacing 0.20, 0.40, 0.80 m) across 3 strata cases
  11. climate_stress        : controlled SDG 13 warming (+1,+2,+4 C), drying (x0.85, x0.70), combined hot-dry (+2C&x0.85, +4C&x0.70) in liquid_vapour & thermal_only
  12. surface_rain_evap     : closed top vs SurfaceWater (e_pot = 0.0, 0.25, 0.50 mm/h) across 4 rain-stratum events (observed_future & GRUp_V3+PM)
  13. uncertainty_residuals : 20 purged-2017 validation 72h x 5-depth coherent residual trajectories on hot & rain cases (liquid_vapour + thermal_only)
  14. ranking_stability     : engineering design rankings (FBF vs native_sand, 0.60 vs 1.05 m depth, direct vs ducted) under k_scale, K_scale & residual stress
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "soilsens" / "results" / "coupled" / "specs_phase45.json"

# 5 representative non-freezing strata anchor cases from case_strata.csv
ANCHORS_5 = [
    ("dry", "RI_Kingston_1_W", "2018-08-30 08:00:00"),
    ("hot", "CO_La_Junta_17_WSW", "2020-08-12 08:00:00"),
    ("moist", "CO_Montrose_11_ENE", "2020-05-01 08:00:00"),
    ("ordinary", "CO_Dinosaur_2_E", "2018-09-13 08:00:00"),
    ("rain", "NC_Asheville_8_SSW", "2021-08-13 08:00:00"),
]
ANCHORS_3 = [ANCHORS_5[0], ANCHORS_5[1], ANCHORS_5[3]]   # dry, hot, ordinary

RAIN_CASES_4 = [
    ("rain53mm", "PA_Avondale_2_N", "2021-06-08 08:00:00"),
    ("rain47mm", "NC_Asheville_8_SSW", "2021-08-13 08:00:00"),
    ("rain20mm", "AL_Fairhope_3_NE", "2020-11-26 08:00:00"),
    ("rain12mm", "RI_Kingston_1_W", "2018-08-18 08:00:00"),
]

PRIMARY_MODEL = "GRUp_V3+PM"
specs = []
seen = set()


def add(group, subtag, st_label, station, issue, *, mode="trained_forecast", model=PRIMARY_MODEL,
        physics="liquid_vapour", kw=None, prior_A=250.0, I_guess=550.0, shape=None, pre_h=96, residual=None):
    sid = f"p45|{group}|{subtag}|{st_label}:{station}:{issue[:10]}|{mode}:{model if mode=='trained_forecast' else 'None'}|{physics}"
    if sid in seen:
        return
    seen.add(sid)
    rec = dict(id=sid, group=group, subtag=subtag, stratum=st_label, station=station, issue=issue,
               mode=mode, model=model, physics=physics, kw=kw or {}, T_limit_C=90.0,
               prior_A=prior_A, I_guess=I_guess, pre_h=pre_h)
    if shape is not None:
        rec["shape"] = shape
    if residual is not None:
        rec["residual"] = residual
    specs.append(rec)


# 1. Domain-size independence (Priority 2.2)
for st_lab, stn, iss in ANCHORS_3:
    for xh, dp, tag in ((2.5, 2.5, "dom_2p5x2p5"), (3.5, 3.0, "dom_3p5x3p0"), (5.0, 4.5, "dom_5p0x4p5"), (6.5, 5.5, "dom_6p5x5p5")):
        add("domain_independence", tag, st_lab, stn, iss, physics="liquid_vapour", kw=dict(x_half_m=xh, depth_m=dp))

# 2. Local physical feedback levels (Priority 3.3): thermal_only vs liquid vs liquid_vapour vs liquid_vapour + thermal_liquid
for st_lab, stn, iss in ANCHORS_5:
    for mode, mod in (("trained_forecast", PRIMARY_MODEL), ("observed_future", None)):
        add("physics_feedback", "thermal_only", st_lab, stn, iss, mode=mode, model=mod, physics="thermal_only")
        add("physics_feedback", "liquid_only", st_lab, stn, iss, mode=mode, model=mod, physics="liquid")
        add("physics_feedback", "liquid_vapour", st_lab, stn, iss, mode=mode, model=mod, physics="liquid_vapour")
        add("physics_feedback", "liquid_vapour_thermalliq", st_lab, stn, iss, mode=mode, model=mod,
            physics="liquid_vapour", kw=dict(thermal_liquid=True))

# 3. Pure temperature-forecast ablation V1..V4 with identical persistence moisture (+PM) (Priority 3.2)
for st_lab, stn, iss in ANCHORS_5:
    for v in ("V1", "V2", "V3", "V4"):
        add("pure_temp_ablation_pm", f"GRUp_{v}+PM", st_lab, stn, iss, model=f"GRUp_{v}+PM", physics="liquid_vapour")

# 4. Loading profiles (multiplier search) & prior loading / warm-up history sensitivity (Priority 3.4 & 4)
for st_lab, stn, iss in [ANCHORS_5[0], ANCHORS_5[1], ANCHORS_5[4]]:  # dry, hot, rain
    add("loading_and_warmup", "const_current_ref", st_lab, stn, iss, physics="liquid_vapour")
    add("loading_and_warmup", "shape_diurnal_500A", st_lab, stn, iss, physics="liquid_vapour", shape="diurnal_500A", I_guess=1.2)
    add("loading_and_warmup", "shape_evening_peak_500A", st_lab, stn, iss, physics="liquid_vapour", shape="evening_peak_500A", I_guess=1.15)
    for pA in (125.0, 375.0):
        add("loading_and_warmup", f"prior_{int(pA)}A", st_lab, stn, iss, physics="liquid_vapour", prior_A=pA)
    for ph in (48, 144):
        add("loading_and_warmup", f"warmup_{ph}h", st_lab, stn, iss, physics="liquid_vapour", pre_h=ph)

# 5-10. Engineering installation configuration matrix (Priority 4)
for st_lab, stn, iss in ANCHORS_3:
    # 5. Burial depth
    for bm in (0.60, 0.82, 1.05, 1.30):
        add("install_depth", f"depth_{bm:.2f}m", st_lab, stn, iss, kw=dict(burial_m=bm))
    # 6. Cable size (Southwire 15 kV Cu EPR catalogue)
    for cid, ig, pA in (
        ("SW_2_0AWG_CU_15KV_EPR", 320.0, 140.0),
        ("SW_4_0AWG_CU_15KV_EPR", 420.0, 180.0),
        ("SW_350KCMIL_CU_15KV_EPR", 560.0, 250.0),
        ("SW_500KCMIL_CU_15KV_EPR", 700.0, 250.0),
        ("SW_750KCMIL_CU_15KV_EPR", 900.0, 250.0),
        ("SW_1000KCMIL_CU_15KV_EPR", 1050.0, 250.0),
    ):
        add("install_cable_size", cid, st_lab, stn, iss, kw=dict(cable_id=cid), prior_A=pA, I_guess=ig)
    # 7. Backfill material
    for bf in ("backfill_FBF", "sand_bed", "silt_bed", "loam_bed", "native_sand"):
        add("install_backfill", bf, st_lab, stn, iss, kw=dict(backfill_material=bf))
    # 8. Trench width
    for bw in (0.40, 0.60, 0.90):
        add("install_trench_width", f"width_{bw:.2f}m", st_lab, stn, iss, kw=dict(backfill_width_m=bw))
    # 9. Native soil proxy
    for np_soil in ("sand", "silt", "loam"):
        add("install_native_soil", f"native_{np_soil}", st_lab, stn, iss, kw=dict(native_proxy=np_soil))
    # 10. Arrangement & two-circuit mutual heating
    add("install_arrangement", "single_ducted", st_lab, stn, iss, kw=dict(arrangement="single_ducted"), I_guess=560.0)
    add("install_arrangement", "single_direct", st_lab, stn, iss, kw=dict(arrangement="single_direct"), I_guess=760.0)
    add("install_arrangement", "trefoil_direct", st_lab, stn, iss, kw=dict(arrangement="trefoil_direct"), prior_A=200.0, I_guess=480.0)
    for sp_m in (0.20, 0.40, 0.80):
        add("install_arrangement", f"two_circuits_sp{sp_m:.2f}m", st_lab, stn, iss,
            kw=dict(arrangement="two_circuits", circuit_spacing_m=sp_m), prior_A=180.0, I_guess=390.0)

# 11. Controlled SDG 13 climate stress scenarios (Priority 4)
CLIMATE_SCENS = [
    ("baseline_0C_x1p00", dict(dT=0.0, theta_scale=1.00)),
    ("warm_plus1C", dict(dT=1.0, theta_scale=1.00)),
    ("warm_plus2C", dict(dT=2.0, theta_scale=1.00)),
    ("warm_plus4C", dict(dT=4.0, theta_scale=1.00)),
    ("dry_x0p85", dict(dT=0.0, theta_scale=0.85)),
    ("dry_x0p70", dict(dT=0.0, theta_scale=0.70)),
    ("hotdry_plus2C_x0p85", dict(dT=2.0, theta_scale=0.85)),
    ("hotdry_plus4C_x0p70", dict(dT=4.0, theta_scale=0.70)),
]
for st_lab, stn, iss in ANCHORS_5:
    for stag, sc_dict in CLIMATE_SCENS:
        kw = {} if stag.startswith("baseline") else dict(scenario=sc_dict)
        add("climate_stress", stag, st_lab, stn, iss, physics="liquid_vapour", kw=kw)
        if stag in ("baseline_0C_x1p00", "warm_plus4C", "dry_x0p70", "hotdry_plus4C_x0p70"):
            add("climate_stress", stag, st_lab, stn, iss, physics="thermal_only", kw=kw)

# 12. Surface water exchange: rainfall infiltration & evaporation sensitivity (Priority 4)
for rlab, stn, iss in RAIN_CASES_4:
    # observed_future carries recorded future rain -> compare closed top vs infiltrating top with e_pot 0, 0.25, 0.50 mm/h
    add("surface_rain_evap", "obs_closed_top", rlab, stn, iss, mode="observed_future", model=None, kw=dict(use_surface=False))
    for ep in (0.0, 0.25, 0.50):
        add("surface_rain_evap", f"obs_surface_epot{ep:.2f}", rlab, stn, iss, mode="observed_future", model=None,
            kw=dict(use_surface=True, e_pot_mm_h=ep))
    # forecast mode (past rain only, future rain unavailable=0) with surface evaporation 0 vs 0.50 mm/h
    add("surface_rain_evap", "fc_closed_top", rlab, stn, iss, mode="trained_forecast", model=PRIMARY_MODEL, kw=dict(use_surface=False))
    add("surface_rain_evap", "fc_surface_epot0.50", rlab, stn, iss, mode="trained_forecast", model=PRIMARY_MODEL,
        kw=dict(use_surface=True, e_pot_mm_h=0.50))

# 13. Purged 2017 validation residual trajectory propagation (Priority 5)
for st_lab, stn, iss in [ANCHORS_5[1], ANCHORS_5[4]]:   # hot (La Junta) & rain (Asheville)
    add("uncertainty_residuals", "point_forecast", st_lab, stn, iss, model="GRUp_V3", physics="liquid_vapour")
    for rseed in range(20):
        add("uncertainty_residuals", f"res_traj_{rseed:02d}", st_lab, stn, iss, model="GRUp_V3", physics="liquid_vapour",
            residual=dict(seed=1000 + rseed, protocol="purged", variant="V3"))
        if st_lab == "hot" and rseed < 12:
            add("uncertainty_residuals", f"res_traj_{rseed:02d}", st_lab, stn, iss, model="GRUp_V3", physics="thermal_only",
                residual=dict(seed=1000 + rseed, protocol="purged", variant="V3"))

# 14. Design ranking stability under parameter & forecast perturbations (Priority 5)
st_lab, stn, iss = ANCHORS_5[1]  # hot (La Junta)
DESIGN_ALTS = [
    ("ref_ducted_FBF_0p82m", dict(arrangement="single_ducted", backfill_material="backfill_FBF", burial_m=0.82), 550.0),
    ("alt_ducted_native_0p82m", dict(arrangement="single_ducted", backfill_material="native_sand", burial_m=0.82), 510.0),
    ("alt_ducted_FBF_1p05m", dict(arrangement="single_ducted", backfill_material="backfill_FBF", burial_m=1.05), 540.0),
    ("alt_direct_FBF_0p82m", dict(arrangement="single_direct", backfill_material="backfill_FBF", burial_m=0.82), 750.0),
]
PERTURBS = [
    ("nominal", {}, None),
    ("k_low_0p85", dict(k_scale=0.85), None),
    ("k_high_1p15", dict(k_scale=1.15), None),
    ("K_high_x10", dict(K_scale=10.0), None),
    ("forecast_res_hot", {}, dict(seed=1003, protocol="purged", variant="V3")),
]
for ptag, pkw, pres in PERTURBS:
    for dtag, dkw, ig in DESIGN_ALTS:
        kw = dict(dkw); kw.update(pkw)
        add("ranking_stability", f"{ptag}__{dtag}", st_lab, stn, iss, model="GRUp_V3", physics="liquid_vapour",
            kw=kw, I_guess=ig, residual=pres)

OUT.parent.mkdir(parents=True, exist_ok=True)
json.dump(specs, open(OUT, "w"), indent=1)
from collections import Counter
cnt = Counter(s["group"] for s in specs)
print(f"wrote {len(specs)} specs to {OUT}")
for k, v in cnt.items():
    print(f"  {k:28s}: {v:3d}")
