"""Analytical IEC 60287 / Neher-McGrath style steady-state Kennelly image-source reference benchmark (V4 Section 22.6).

SCOPE WARNING: This is an analytical steady-state reference calculation for controlled comparison against the transient 2D
whole-horizon solver under matched material properties and ambient burial-depth temperature. It is NOT a claim of standards
compliance or utility-certified rating.

Computes steady-state permissible current I_steady_A for single_direct and single_ducted Southwire 15 kV Cu EPR cables using:
  - Internal cable thermal resistance T1 (insulation + shield + jacket concentric cylindrical layers)
  - Duct air/wall thermal resistance T2_duct (when single_ducted, matching the solver's concentric duct geometry & conductivities)
  - External ground Kennelly image-source resistance T4_ext with rectangular trench correction (IEC 60287-2-1 Kennelly geometric factor
    using equivalent backfill cylinder radius r_b = sqrt(W * H / pi): T4 = ln(u + sqrt(u^2 - 1))/(2*pi*k_native) + (1/k_bf - 1/k_native)*ln(r_b/r_ext)/(2*pi))
  - Conductor AC resistance at T_limit_C (90 C) from Southwire datasheet R_dc(25 C), alpha_Cu, and (1 + Y_skin_prox).

Output:
  - soilsens/results/coupled/iec_steady_reference_comparison.csv
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "proposal" / "code" / "07_local_ground_model"))

import radial_thermal_solver as R                  # noqa: E402
from soilsens.src.assessment import coupled_service as CS   # noqa: E402
from soilsens.src.physics import installation as INS        # noqa: E402


def steady_rating_kennelly(cfg: dict, theta_bf: float, theta_nat: float, T_amb_C: float, T_limit_C: float = 90.0) -> dict:
    ct = cfg["cable_types"]["SW350"]
    mats = cfg["materials"]
    # Internal cable thermal resistance T1 (K m / W)
    T1 = 0.0
    for L in ct["layers"]:
        ri, ro = float(R.val(L["r_inner_m"])), float(R.val(L["r_outer_m"]))
        kl = float(R.conductivity(mats[L["material_ref"]]))
        T1 += math.log(ro / ri) / (2.0 * math.pi * kl)
    r_ext = float(R.val(ct["layers"][-1]["r_outer_m"]))

    # Optional duct resistance
    T_duct = 0.0
    ducts = cfg["installation"].get("ducts", [])
    if ducts:
        d = ducts[0]
        rdi = float(R.val(d["inner_diameter_m"])) / 2.0
        rdo = rdi + float(R.val(d["wall_m"]))
        k_int = float(R.conductivity(mats[d["interior_material_ref"]]))
        k_wall = float(R.conductivity(mats[d["wall_material_ref"]]))
        T_duct = math.log(rdi / r_ext) / (2.0 * math.pi * k_int) + math.log(rdo / rdi) / (2.0 * math.pi * k_wall)
        r_ext = rdo

    # Trench backfill & native soil Kennelly resistance
    bf = cfg["installation"]["backfill"]
    k_bf = float(R.conductivity(mats[bf["material_ref"]], theta_bf))
    k_nat = float(R.conductivity(mats[cfg["installation"]["native_soil"]["material_ref"]], theta_nat))
    W, H_bf = float(R.val(bf["width_m"])), float(R.val(bf["height_m"]))
    r_b = max(math.sqrt(W * H_bf / math.pi), r_ext * 1.01)
    L_depth = float(R.val(cfg["cables"][0]["position"]["depth_m"]))
    u = L_depth / r_ext
    T4_homog_nat = math.log(u + math.sqrt(max(u * u - 1.0, 0.0))) / (2.0 * math.pi * k_nat)
    u_b = max(L_depth / r_b, 1.0001)
    G_b = math.log(u_b + math.sqrt(max(u_b * u_b - 1.0, 0.0))) / (2.0 * math.pi)
    # IEC 60287-2-1 backfill correction term: (1/k_bf - 1/k_nat) * G_trench, where total inside r_b + image outside r_b:
    T4 = math.log(r_b / r_ext) / (2.0 * math.pi * k_bf) + G_b / k_nat

    T_tot = T1 + T_duct + T4
    c = ct["conductor"]
    R_dc_T = float(R.val(c["R_dc_ref_ohm_per_m"])) * (1.0 + float(R.val(c["alpha_per_K"])) * (T_limit_C - float(R.val(c["T_ref_C"]))))
    Y = float(R.val(ct["losses"]["skin_proximity_factor_Y"]))
    lam1 = float(R.val(ct["losses"].get("screen_loss_factor_lambda1", {"value": 0.0})))
    Wd = float(R.val(ct["losses"]["dielectric_W_per_m"]))
    R_eff = R_dc_T * (1.0 + Y) * (1.0 + lam1)
    dT_avail = T_limit_C - T_amb_C - Wd * (0.5 * T1 + T_duct + T4)
    I_steady = math.sqrt(max(dT_avail, 0.0) / (R_eff * T_tot)) if dT_avail > 0 else 0.0
    return dict(I_steady_kennelly_A=I_steady, T1_cable_Km_W=T1, T_duct_Km_W=T_duct, T4_ground_Km_W=T4,
                T_total_Km_W=T_tot, k_bf_W_mK=k_bf, k_nat_W_mK=k_nat, R_eff_90C_ohm_m=R_eff)


if __name__ == "__main__":
    # Build steady-state reference table across burial depths, cable sizes, backfills, and single_ducted vs single_direct
    t_h = np.array([-96.0, 0.0, 72.0])
    depths = [0.05, 0.10, 0.20, 0.50, 1.00]
    rows = []
    for T_amb in (15.0, 20.0, 25.0, 30.0):
        Tp = np.full((5, 3), T_amb).tolist()
        for arr in ("single_ducted", "single_direct"):
            for cid in ("SW_2_0AWG_CU_15KV_EPR", "SW_4_0AWG_CU_15KV_EPR", "SW_350KCMIL_CU_15KV_EPR",
                        "SW_500KCMIL_CU_15KV_EPR", "SW_750KCMIL_CU_15KV_EPR", "SW_1000KCMIL_CU_15KV_EPR"):
                for L_m in (0.60, 0.82, 1.05):
                    for bf_mat, th_bf in (("backfill_FBF", 0.22), ("sand_bed", 0.15), ("silt_bed", 0.25), ("loam_bed", 0.25), ("native_sand", 0.15)):
                        if not (cid == "SW_350KCMIL_CU_15KV_EPR" or (L_m == 0.82 and bf_mat == "backfill_FBF" and T_amb == 20.0)):
                            continue
                        cfg = INS.build_cfg2d(t_h, Tp, depths, arrangement=arr, cable_id=cid, burial_m=L_m,
                                              backfill_material=bf_mat if bf_mat in ("backfill_FBF", "native_sand") else "backfill_FBF")
                        if bf_mat in CS.BED:
                            CS.add_bedding(cfg, bf_mat)
                            cfg["installation"]["backfill"]["material_ref"] = bf_mat
                        st = steady_rating_kennelly(cfg, theta_bf=th_bf, theta_nat=0.15, T_amb_C=T_amb, T_limit_C=90.0)
                        rows.append(dict(T_amb_C=T_amb, arrangement=arr, cable_id=cid, burial_m=L_m,
                                         backfill_material=bf_mat, theta_bf=th_bf, theta_nat=0.15, **st,
                                         scope="analytical Kennelly steady-state reference only; NOT certified IEC compliance"))
    out_p = ROOT / "soilsens" / "results" / "coupled" / "iec_steady_reference_comparison.csv"
    df = pd.DataFrame(rows)
    df.to_csv(out_p, index=False, float_format="%.4f")
    print(f"wrote {len(df)} steady-state reference rows to {out_p}")
    print(df[(df.T_amb_C == 20.0) & (df.burial_m == 0.82) & (df.backfill_material == "backfill_FBF")][
        ["arrangement", "cable_id", "I_steady_kennelly_A", "T_total_Km_W"]
    ].round(2).to_string(index=False))
