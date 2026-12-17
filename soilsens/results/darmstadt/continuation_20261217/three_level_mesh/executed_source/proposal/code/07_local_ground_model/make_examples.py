"""
make_examples.py - generate example installation configurations with explicit provenance on every number.

  example_pge_reference_single_cable_radial.json   runnable by the radial solver (reference SCENARIO, not an observed installation)
  example_darmstadt_config_IV_trefoil_direct_buried.json   schema example for the 2D solver (three cables, inferred coordinates)
  example_darmstadt_LV_multicore_config_I.json              schema example for the 2D solver (multicore LV; no equivalent single
                                                            conductor is silently assumed)
Run from proposal/:  python code/07_local_ground_model/make_examples.py
"""
import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent / "examples"
OUT.mkdir(exist_ok=True)


def sn(v, unit, basis, source):
    return {"value": v, "unit": unit, "basis": basis, "source": source}


def ser(t, v, unit, basis, source):
    return {"t_h": list(t), "values": list(v), "unit": unit, "basis": basis, "source": source}


IN = 0.0254
SW = "Southwire SPEC 46319 rev 1.000.009 (3 Oct 2025), Table 1/2"
EDS = "PG&E EDS 038193 Rev16 / EDS 062288 Rev21"
DAR = "Verschaffel-Drefke et al. 2021, Energies 14(23):7189, Table 1"


# ------------------------------------------------------------------------------ 1. PG&E-style reference, radial
def pge_example():
    r_c = 0.616 * IN / 2
    r_ins = 1.102 * IN / 2
    r_sh = 1.162 * IN / 2
    r_j = 1.342 * IN / 2
    # duct interior: concentric-equivalent air annulus with an effective conductivity (conduction in parallel with linearised radiation)
    d_bundle, d_duct_i = 2 * r_j, 0.1006
    sigma, eps, Tm = 5.67e-8, 0.9, 333.0
    eps_eff = 1.0 / (1.0 / eps + (d_bundle / d_duct_i) * (1.0 / eps - 1.0))
    R_cond = math.log(d_duct_i / d_bundle) / (2 * math.pi * 0.026)
    R_rad = 1.0 / (4 * sigma * eps_eff * Tm ** 3 * math.pi * d_bundle)
    R_air = 1.0 / (1.0 / R_cond + 1.0 / R_rad)
    k_air_eff = math.log(d_duct_i / d_bundle) / (2 * math.pi * R_air)
    cover = 30 * IN
    L = cover + 0.1143 / 2
    cfg = {
        "schema_version": "1.0", "case_id": "PGE_ref_single_cable_radial_30in_cover", "status": "runnable",
        "case_kind": "reference_scenario",
        "description": "Southwire 350 kcmil Cu in a 4 in Sch 40 PVC duct, finite fluidized-backfill region, nearby native sand, "
                       "background at the far boundary. A selected reference SCENARIO: no measured utility load or cable temperature exists for it.",
        "solver_support": ["radial_single_cable"],
        "cable_types": {"SW350": {
            "construction": "single_core_MV", "n_conductors": 1,
            "conductor": {"material_ref": "copper", "area_m2": sn(177.3e-6, "m2", "derived", "350 kcmil x 0.5067 mm2/kcmil"),
                          "R_dc_ref_ohm_per_m": sn(0.10171e-3, "ohm/m", "sourced", SW + " (0.10171 ohm/km at 25 C)"),
                          "T_ref_C": sn(25.0, "C", "sourced", SW), "alpha_per_K": sn(0.00393, "1/K", "assumed", "copper temperature coefficient, standard value")},
            "layers": [
                {"name": "insulation", "r_inner_m": sn(r_c, "m", "sourced", SW + " conductor OD 0.616 in"), "r_outer_m": sn(r_ins, "m", "sourced", SW + " OD over insulation 1.102 in"), "material_ref": "EPR"},
                {"name": "shield_layer", "r_inner_m": sn(r_ins, "m", "sourced", SW), "r_outer_m": sn(r_sh, "m", "sourced", SW + " OD over shield 1.162 in"), "material_ref": "EPR"},
                {"name": "jacket", "r_inner_m": sn(r_sh, "m", "sourced", SW), "r_outer_m": sn(r_j, "m", "sourced", SW + " overall OD 1.342 in"), "material_ref": "PVC"}],
            "T_max_C": sn(105.0, "C", "sourced", SW + " normal operation"),
            "losses": {"skin_proximity_factor_Y": sn(0.0074, "-", "derived", "earlier prototype ys_factor/yp_factor at 90 C"),
                       "screen_loss_factor_lambda1": sn(0.0, "-", "assumed", "screen assumed to carry no circulating current (single-point bonded); not established"),
                       "dielectric_W_per_m": sn(0.0, "W/m", "assumed", "negligible at 15 kV; Bates App. A gives about 0.36 W/m, not included")}}},
        "cables": [{"cable_id": "C1", "cable_type": "SW350", "circuit": "A", "phase": "single", "duct_ref": "D1", "load_scale": 1.0,
                    "position": {"x_m": sn(0.0, "m", "assumed", "single cable on the axis"), "depth_m": sn(L, "m", "derived", "cover + duct OD/2, concentric assumption (cover 30 in = 0.762 m, EDS 038193)"),
                                 "depth_reference": "cable_axis_below_grade"}}],
        "materials": {
            "copper": {"kind": "conductor", "conductivity": {"type": "constant", "k_W_per_mK": sn(390.0, "W/mK", "assumed", "copper")},
                       "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(3.45e6, "J/m3K", "assumed", "copper, 385 J/kgK x 8960 kg/m3")}},
            "EPR": {"kind": "insulation", "conductivity": {"type": "constant", "k_W_per_mK": sn(1 / 3.5, "W/mK", "assumed", "350 C cm/W, N-M Table 6 via Bates")},
                    "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(2.4e6, "J/m3K", "assumed", "polymer insulation typical value")}},
            "PVC": {"kind": "insulation", "conductivity": {"type": "constant", "k_W_per_mK": sn(1 / 5.0, "W/mK", "assumed", "500 C cm/W, N-M Table 6 via Bates")},
                    "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(2.0e6, "J/m3K", "assumed", "PVC typical value")}},
            "PVC_duct": {"kind": "duct", "conductivity": {"type": "constant", "k_W_per_mK": sn(1 / 4.8, "W/mK", "assumed", "480 C cm/W, N-M Table 6 via Bates")},
                         "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(2.0e6, "J/m3K", "assumed", "PVC typical value")}},
            "duct_air": {"kind": "air", "conductivity": {"type": "constant", "k_W_per_mK": sn(round(k_air_eff, 4), "W/mK", "assumed",
                         "effective conductivity of a CONCENTRIC air annulus reproducing conduction (k=0.026) in parallel with linearised radiation (eps 0.9, 60 C); natural convection omitted")},
                         "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(1.2e3, "J/m3K", "assumed", "air")}},
            "backfill_FBF": {"kind": "backfill",
                             "conductivity": {"type": "measured_curve", "dataset_material_id": "DARM_FBF", "curve_type": "thermal_conductivity_dryout", "gap_policy": "error"},
                             "heat_capacity": {"type": "bulk_porous", "dry_bulk_density_kg_per_m3": sn(1640.0, "kg/m3", "sourced", "Darmstadt fluidized backfill dry density 1.64 g/cm3 (Basic Bedding Properties)"),
                                               "solid_specific_heat_20C_J_per_kgK": sn(750.0, "J/kgK", "sourced", "0.75 J/gK at 20 C (Basic Bedding Properties)"),
                                               "solid_specific_heat_70C_J_per_kgK": sn(890.0, "J/kgK", "sourced", "0.89 J/gK at 70 C (Basic Bedding Properties)"),
                                               "note": "Cv_bulk = rho_dry * c_solid(T) + theta * rho_w * c_w; grain-density based 'volumetric' values are NOT used"}},
            "native_sand": {"kind": "native_soil",
                            "conductivity": {"type": "johansen_approximation", "porosity": sn(0.40, "-", "assumed", "earlier prototype default; Wilson descriptors not used"),
                                             "dry_bulk_density_kg_per_m3": sn(1550.0, "kg/m3", "assumed", "earlier prototype default"),
                                             "quartz_proxy": sn(0.5, "-", "assumed", "earlier prototype default (sand-fraction proxy)"), "coarse": True},
                            "heat_capacity": {"type": "bulk_porous", "dry_bulk_density_kg_per_m3": sn(1550.0, "kg/m3", "assumed", "as above"),
                                              "solid_specific_heat_20C_J_per_kgK": sn(800.0, "J/kgK", "assumed", "V4 chapter 16.6 constant c_s = 800"),
                                              "solid_specific_heat_70C_J_per_kgK": sn(800.0, "J/kgK", "assumed", "V4 chapter 16.6 constant c_s = 800")}}},
        "installation": {
            "burial": {"depth_m": sn(L, "m", "derived", "cover + duct OD/2"), "reference": "cable axis below grade; cover to duct top 0.762 m (EDS 038193)"},
            "ducts": [{"duct_id": "D1", "inner_diameter_m": sn(0.1006, "m", "sourced", EDS + " 4 in Sch 40 PVC ID 100.6 mm"), "wall_m": sn(0.00685, "m", "sourced", EDS + " OD 114.3 mm"),
                       "wall_material_ref": "PVC_duct", "interior": "air_effective_conduction_radiation", "interior_material_ref": "duct_air"}],
            "backfill": {"shape": "circle_equivalent", "outer_radius_m": sn(0.30, "m", "assumed", "equivalent radius of the backfill envelope; trench width/height not specified in the sources; a labelled approximation of a rectangular trench"),
                         "material_ref": "backfill_FBF", "note": "radial approximation; the 2D solver must use the real trench shape"},
            "native_soil": {"material_ref": "native_sand"},
            "surface": {"condition": "isothermal_background", "note": "radial far radius stands in for the surface (R_far = 2 L reproduces the image-source steady resistance for a homogeneous soil)"}},
        "local_state": {
            "backfill": {"T_initial_C": sn(15.0, "C", "scenario", "set equal to the background at the start of the previous-load history"), "theta": sn(0.26, "m3/m3", "scenario", "median of the DARM_FBF conductivity curve; a scenario, not a measurement or a forecast"), "state_label": "scenario"},
            "native_near": {"T_initial_C": sn(15.0, "C", "scenario", "set equal to the background at the start of the history"), "theta": sn(0.15, "m3/m3", "scenario", "scenario; independent of the background moisture series"), "state_label": "scenario"},
            "moisture_transport": "not_implemented",
            "note": "backfill and nearby native soil keep their own temperature and moisture; neither is overwritten by the background"},
        "background": {
            "temperature": ser([0.0, 400.0], [15.0, 15.0], "C", "scenario", "constant demonstration background at cable depth; replace with measurements or SoilSens"),
            "moisture": ser([0.0, 400.0], [0.15, 0.15], "m3/m3", "scenario", "constant demonstration; used by NO local cell"),
            "applied_at": {"location": "far_boundary", "depth_m": sn(L, "m", "derived", "cable depth"),
                           "rationale": "background temperature at cable depth is imposed only at the far radius, where the cable's own heating is assumed negligible within the assessment window; it is not imposed at the cable or backfill"}},
        "domain": {"far_radius_m": sn(2 * L, "m", "derived", "2 x burial depth: radial steady resistance then equals the image-source resistance for a homogeneous soil"),
                   "far_boundary": "dirichlet_background",
                   "rationale": "R_far = 2L emulates the isothermal ground surface at distance L above the cable; the diffusion length sqrt(4 alpha t) for 30 days (about 2 m) is comparable to L, so the far boundary is NOT negligibly far in time; this is a stated approximation of the radial foundation",
                   "depth_vs_distance_note": "background sensors at 50/100 cm are depth below ground; they are not a distance-from-cable statement"},
        "loading": {
            "previous": {"current_A": ser([-96.0, 0.0], [250.0, 250.0], "A", "reference_profile", "documented reference profile; no utility load is measured at USCRN"), "basis": "reference_profile", "source": "scenario"},
            "future": {"current_A": ser([0.0, 72.0], [250.0, 250.0], "A", "scenario", "constant test load; the current search replaces it"), "basis": "scenario", "source": "scenario"}}}
    return cfg


# ------------------------------------------------------------------------------ 2. Darmstadt trefoil (2D schema example)
def darmstadt_trefoil():
    h = math.sqrt(3) / 2 * 0.034
    pos = [(-0.017, 0.633), (0.017, 0.633), (0.0, 0.633 - h)]
    src = "inferred from the paper's Fig 2 reading (bundle underside 0.650 m); coordinates are not published in text"
    cab = []
    for i, (x, d) in enumerate(pos):
        cab.append({"cable_id": f"IV_{i+1}", "cable_type": "MV150", "circuit": "IV", "phase": "single-phase loop", "duct_ref": None, "load_scale": 1.0,
                    "position": {"x_m": sn(x, "m", "derived", src), "depth_m": sn(round(d, 4), "m", "derived", src), "depth_reference": "cable_axis_below_grade"}})
    cfg = pge_example()
    mv = {"construction": "single_core_MV", "n_conductors": 1,
          "conductor": {"material_ref": "aluminium", "area_m2": sn(150e-6, "m2", "sourced", DAR), "R_dc_ref_ohm_per_m": sn(0.206e-3, "ohm/m", "sourced", DAR),
                        "T_ref_C": sn(20.0, "C", "sourced", DAR), "alpha_per_K": sn(0.00403, "1/K", "assumed", "aluminium, standard value")},
          "layers": [{"name": "insulation_with_semiconducting_layers", "r_inner_m": sn(0.0069, "m", "derived", "sqrt(150 mm2/pi)"), "r_outer_m": sn(0.0145, "m", "derived", "(34 mm - 2 x 2.5 mm)/2; screen construction not published"), "material_ref": "XLPE"},
                     {"name": "jacket", "r_inner_m": sn(0.0145, "m", "derived", "as above"), "r_outer_m": sn(0.017, "m", "sourced", DAR + " OD ~34 mm"), "material_ref": "PE"}],
          "T_max_C": sn(90.0, "C", "sourced", DAR),
          "losses": {"skin_proximity_factor_Y": sn(0.0034, "-", "derived", "Table 3: 0.22 % skin + 0.11 % proximity of 97.02 % conductor loss"),
                     "screen_loss_factor_lambda1": sn(0.0, "-", "sourced", "open screen, < 20 V (paper Sec 2.1.3)"), "dielectric_W_per_m": sn(0.0, "W/m", "sourced", "paper: no dielectric loss at the test voltage")}}
    cfg.update({"case_id": "Darmstadt_config_IV_trefoil_silt", "status": "schema_example_only", "case_kind": "experimental_reconstruction",
                "description": "Darmstadt config IV, one MV150 trefoil in direct-buried bedding. Needs the planned 2D cross-section solver (three cables); the radial solver refuses it.",
                "solver_support": ["cross_section_2d"], "cable_types": {"MV150": mv}, "cables": cab})
    cfg["materials"].update({"aluminium": {"kind": "conductor", "conductivity": {"type": "constant", "k_W_per_mK": sn(237.0, "W/mK", "assumed", "aluminium")},
                                          "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(2.43e6, "J/m3K", "assumed", "aluminium")}},
                             "XLPE": {"kind": "insulation", "conductivity": {"type": "constant", "k_W_per_mK": sn(1 / 3.5, "W/mK", "assumed", "3.5 K m/W")},
                                      "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(2.4e6, "J/m3K", "assumed", "polymer typical")}},
                             "PE": {"kind": "insulation", "conductivity": {"type": "constant", "k_W_per_mK": sn(1 / 3.5, "W/mK", "assumed", "3.5 K m/W")},
                                    "heat_capacity": {"type": "constant_volumetric", "Cv_J_per_m3K": sn(2.3e6, "J/m3K", "assumed", "polymer typical")}},
                             "bedding_silt": {"kind": "backfill", "conductivity": {"type": "measured_curve", "dataset_material_id": "DARM_SILT", "curve_type": "thermal_conductivity_dryout", "gap_policy": "error"},
                                              "heat_capacity": {"type": "bulk_porous", "dry_bulk_density_kg_per_m3": sn(1720.0, "kg/m3", "sourced", "Darmstadt silt dry density 1.72 g/cm3"),
                                                                "solid_specific_heat_20C_J_per_kgK": sn(770.0, "J/kgK", "sourced", "0.77 J/gK"), "solid_specific_heat_70C_J_per_kgK": sn(870.0, "J/kgK", "sourced", "0.87 J/gK")}}})
    cfg["installation"] = {"burial": {"depth_m": sn(0.623, "m", "derived", "centroid of the three axes (inferred)"), "reference": "cable axes below grade; paper gives 'between 0.65 and 0.85 m' with no reference point"},
                           "ducts": [], "backfill": {"shape": "rectangle", "width_m": sn(3.5, "m", "assumed", "main-field section length used as a placeholder; trench geometry only in Fig 2/4"),
                                                      "height_m": sn(2.5, "m", "assumed", "paper: bedding replaced 'up to a depth of 2.5 m'"), "centre_offset_m": sn(0.0, "m", "assumed", "placeholder"),
                                                      "material_ref": "bedding_silt", "note": "silt bedding section; adjacent sections are thermally decoupled by plates per the paper"},
                           "native_soil": {"material_ref": "bedding_silt"}, "surface": {"condition": "air_coupled", "note": "uses Darmstadt air temperature; coupling not yet specified"}}
    cfg["case_id"] = "Darmstadt_config_IV_trefoil_silt"
    return cfg


# ------------------------------------------------------------------------------ 3. Darmstadt LV multicore (schema only)
def darmstadt_lv():
    cfg = darmstadt_trefoil()
    cfg.update({"case_id": "Darmstadt_config_I_LV_multicore", "description": "Darmstadt config I: single LV 4x150 multicore cable. A documented multicore model (four sector-shaped cores, not one equivalent round conductor) is required; this file records the construction but MUST NOT be run.",
                "status": "schema_example_only", "solver_support": ["cross_section_2d"]})
    cfg["cable_types"] = {"LV4x150": {
        "construction": "multicore_LV", "n_conductors": 4,
        "conductor": {"material_ref": "aluminium", "area_m2": sn(4 * 150e-6, "m2", "derived", "4 x 150 mm2"), "R_dc_ref_ohm_per_m": sn(0.206e-3, "ohm/m", "sourced", DAR + " per core"),
                      "T_ref_C": sn(20.0, "C", "sourced", DAR), "alpha_per_K": sn(0.00403, "1/K", "assumed", "aluminium")},
        "layers": [{"name": "core_and_insulation_envelope_PLACEHOLDER", "r_inner_m": sn(0.0105, "m", "assumed", "placeholder envelope radius; real geometry is four sector cores"), "r_outer_m": sn(0.024, "m", "sourced", DAR + " OD ~48 mm"), "material_ref": "XLPE"}],
        "T_max_C": sn(70.0, "C", "sourced", DAR), "losses": {"skin_proximity_factor_Y": sn(0.0, "-", "assumed", "not established"),
                                                           "screen_loss_factor_lambda1": sn(0.0, "-", "assumed", "not established"), "dielectric_W_per_m": sn(0.0, "W/m", "assumed", "not established")}}}
    cfg["cables"] = [{"cable_id": "I_1", "cable_type": "LV4x150", "circuit": "I", "phase": "4-core, PEN loaded per paper Sec 2.1.3", "duct_ref": None, "load_scale": 1.0,
                      "position": {"x_m": sn(0.0, "m", "assumed", "placeholder"), "depth_m": sn(0.75, "m", "assumed", "paper range 0.65-0.85 m, reference not stated"), "depth_reference": "cable_axis_below_grade"}}]
    return cfg


if __name__ == "__main__":
    for name, fn in [("example_pge_reference_single_cable_radial.json", pge_example),
                     ("example_darmstadt_config_IV_trefoil_direct_buried.json", darmstadt_trefoil),
                     ("example_darmstadt_LV_multicore_config_I.json", darmstadt_lv)]:
        (OUT / name).write_text(json.dumps(fn(), indent=2), encoding="utf-8")
        print("wrote", name)
