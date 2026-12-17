"""physics/installation.py - supported installation configurations for the 2D cross-section model.

One authoritative builder (the Streamlit page used its own private copy before). Supported and tested arrangements:
  single_ducted     one cable in a 4 in Sch 40 PVC duct inside a rectangular fluidized-backfill trench (PG&E reference)
  single_direct     one cable directly in the backfill
  trefoil_direct    three touching cables (one circuit) directly in the backfill; each carries the circuit current
  two_circuits      two trefoils side by side with a declared clear spacing (mutual heating emerges from the shared field)
Anything else raises UnsupportedInstallation (no silent substitution).

Provenance rule: every number is a sourced number {value, unit, basis, source}. Values taken from the Southwire catalogue are
'sourced'; the skin/proximity factor, copper temperature coefficient and insulation/jacket constants are carried from the
350 kcmil reference example and labelled 'assumed' for other sizes.
"""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PHYS = Path(__file__).resolve().parents[3] / "proposal" / "code" / "07_local_ground_model"
if str(PHYS) not in sys.path:
    sys.path.insert(0, str(PHYS))
import make_examples as MX            # noqa: E402
import radial_thermal_solver as R     # noqa: E402

DATASET = Path(__file__).resolve().parents[3] / "SoilSens_Ampacity_Dataset"
IN = 0.0254
ARRANGEMENTS = ("single_ducted", "single_direct", "trefoil_direct", "two_circuits")
_AWG_MM2 = {"2": 33.6, "1": 42.4, "1/0": 53.5, "2/0": 67.4, "3/0": 85.0, "4/0": 107.2}


class UnsupportedInstallation(ValueError):
    pass


def catalogue() -> pd.DataFrame:
    return pd.read_csv(DATASET / "02_Electricity_and_Cables" / "Cable_Catalogue.csv")


def supported_cables() -> list:
    c = catalogue()
    c = c[c.cable_id.str.startswith("SW_") & c.conductor_material.str.startswith("Cu")]
    return list(c.cable_id)


def _area_m2(size: str) -> float:
    s = str(size).strip()
    mm2 = float(s) * 0.5067 if s.replace(".", "").isdigit() and float(s) >= 250 else _AWG_MM2.get(s)
    if mm2 is None:
        raise UnsupportedInstallation(f"conductor size {size!r} has no area in the table")
    return mm2 * 1e-6


def cable_type_from_catalogue(cable_id: str, base_type: dict) -> dict:
    """Replace the dimensions and resistance of the reference cable type by catalogue values (single-core Cu EPR PVC)."""
    cat = catalogue()
    row = cat[cat.cable_id == cable_id]
    if row.empty or cable_id not in supported_cables():
        raise UnsupportedInstallation(f"cable {cable_id!r} is not a supported single-core Cu construction")
    r = row.iloc[0]
    ct = copy.deepcopy(base_type)
    src = f"{r.source_reference} ({cable_id})"
    r_c, r_i, r_s, r_j = (float(r.conductor_od_mm) / 2000, float(r.od_over_insulation_mm) / 2000,
                          float(r.od_over_insulation_shield_mm) / 2000, float(r.overall_od_mm) / 2000)
    ct["conductor"]["area_m2"] = MX.sn(_area_m2(r.conductor_size_awg_kcmil), "m2", "derived", f"{r.conductor_size_awg_kcmil} size to area")
    ct["conductor"]["R_dc_ref_ohm_per_m"] = MX.sn(float(r.dc_resistance_ohm_per_km) / 1000.0, "ohm/m", "sourced", src)
    ct["conductor"]["T_ref_C"] = MX.sn(float(r.dc_resistance_ref_temp_C), "C", "sourced", src)
    for L, (a, b) in zip(ct["layers"], ((r_c, r_i), (r_i, r_s), (r_s, r_j))):
        L["r_inner_m"] = MX.sn(a, "m", "sourced", src); L["r_outer_m"] = MX.sn(b, "m", "sourced", src)
    ct["T_max_C"] = MX.sn(float(r.max_conductor_temp_normal_C), "C", "sourced", src + " normal operation")
    return ct


def build_cfg2d(t_h, T_prof, depths_m, *, prior_A=250.0, future_A=250.0, arrangement="single_ducted", cable_id=None,
                burial_m=None, backfill_width_m=0.60, backfill_height_m=None, theta_backfill=None, theta_native=None,
                circuit_spacing_m=0.30, pre_h=96, horizon_h=72, h_fine_m=0.008, h_max_m=0.35, x_half_m=None, depth_m=None,
                backfill_material="backfill_FBF", T_limit_C=None):
    """Build a validated 2D case. T_prof: (n_depths, n_times) background temperature (total, not excess)."""
    if arrangement not in ARRANGEMENTS:
        raise UnsupportedInstallation(f"arrangement {arrangement!r} not supported; choose from {ARRANGEMENTS}")
    base = R.load_config(MX.pge_example())
    cfg = copy.deepcopy(base)
    cfg["case_id"] = f"{arrangement}_2d"
    cfg["solver_support"] = ["cross_section_2d"]
    cfg["status"] = "runnable"
    ctype = cfg["cable_types"]["SW350"]
    if cable_id:
        cfg["cable_types"]["SW350"] = ctype = cable_type_from_catalogue(cable_id, ctype)
    # Same stated concentric/radiation approximation, regenerated for this OD.
    diameter = 2*float(R.val(ctype["layers"][-1]["r_outer_m"]))
    inner = float(R.val(cfg["installation"]["ducts"][0]["inner_diameter_m"]))
    emissivity, mean_K, sigma = 0.9, 333.0, 5.67e-8
    eps_eff = 1/(1/emissivity + diameter/inner*(1/emissivity-1))
    conductance = 2*math.pi*0.026/math.log(inner/diameter) + 4*sigma*eps_eff*mean_K**3*math.pi*diameter
    k_air = math.log(inner/diameter)*conductance/(2*math.pi)
    cfg["materials"]["duct_air"]["conductivity"]["k_W_per_mK"] = MX.sn(k_air,"W/mK","derived",
        "Concentric conduction plus radiation at 333 K, eps 0.9, recomputed for selected cable OD; convection omitted")
    rs = float(R.val(ctype["layers"][-1]["r_outer_m"]))
    duct = cfg["installation"]["ducts"][0]
    d_do = float(R.val(duct["inner_diameter_m"])) / 2 + float(R.val(duct["wall_m"]))
    default_burial = 0.762 + d_do
    L = float(burial_m) if burial_m is not None else default_burial
    if not (0.15 <= L <= 1.50):
        raise UnsupportedInstallation(f"burial depth {L:.3f} m outside the supported 0.15-1.50 m")
    # --- cables
    def cab(i, x, y, circuit, duct_ref=None):
        return {"cable_id": f"C{i}", "cable_type": "SW350", "circuit": circuit, "phase": "x", "duct_ref": duct_ref, "load_scale": 1.0,
                "position": {"x_m": MX.sn(x, "m", "assumed", "arrangement geometry"), "depth_m": MX.sn(y, "m", "derived", "cable axis below grade"),
                             "depth_reference": "cable_axis_below_grade"}}
    gap = 0.0
    if arrangement == "single_ducted":
        cables = [cab(1, 0.0, L, "A", "D1")]
        if L < d_do + 0.05:
            raise UnsupportedInstallation("burial depth leaves less than 5 cm cover over the duct")
        duct["centre_x_m"] = MX.sn(0.0, "m", "assumed", "duct on the cable axis (concentric assumption)")
        duct["centre_depth_m"] = MX.sn(L, "m", "derived", "duct centre = cable axis (concentric assumption)")
    elif arrangement == "single_direct":
        cables = [cab(1, 0.0, L, "A")]; cfg["installation"]["ducts"] = []
    else:
        r = rs
        tri = [(0.0, -2 * r / math.sqrt(3)), (-r, r / math.sqrt(3)), (r, r / math.sqrt(3))]
        if circuit_spacing_m < 0:
            raise UnsupportedInstallation("Clear circuit spacing cannot be negative")
        offs = [0.0] if arrangement == "trefoil_direct" else [-(circuit_spacing_m / 2 + 2*r), circuit_spacing_m / 2 + 2*r]
        cables = []
        for ci, ox in enumerate(offs):
            for (dx, dy) in tri:
                cables.append(cab(len(cables) + 1, ox + dx, L + dy, "AB"[ci]))
        cfg["installation"]["ducts"] = []
    cfg["cables"] = cables
    cfg["installation"]["burial"]["depth_m"] = MX.sn(L, "m", "derived", "cable-group axis below grade")
    # --- loading and background
    t_h = [float(x) for x in t_h]
    cfg["loading"]["previous"]["current_A"] = MX.ser([-float(pre_h), 0.0], [prior_A, prior_A], "A", "scenario", "declared prior loading")
    cfg["loading"]["future"]["current_A"] = MX.ser([0.0, float(horizon_h)], [future_A, future_A], "A", "scenario", "proposed constant loading")
    cfg["background"].pop("temperature", None)
    cfg["background"]["temperature_profile"] = {"depths_m": [float(d) for d in depths_m], "t_h": t_h,
                                                "values": [[float(v) for v in row] for row in T_prof], "unit": "C", "basis": "scenario",
                                                "source": "forecast adapter: measured/forecast USCRN profile; held constant below the deepest sensor"}
    T0 = float(np.interp(L, depths_m, [row[0] for row in T_prof]))
    # --- domain
    H = float(depth_m) if depth_m else round(max(2.0, 2.5 * L), 2)
    X = float(x_half_m) if x_half_m else round(max(1.8, 3.0 * L) + (circuit_spacing_m if arrangement == "two_circuits" else 0.0), 2)
    cfg["domain"] = {"far_boundary": "cross_section_boundaries",
                     "rationale": "2D Cartesian cross-section; sides and bottom carry the undisturbed profile, the top carries the 5 cm temperature (surface temperature is an assumption)",
                     "cross_section": {"x_min_m": MX.sn(-X, "m", "assumed", "half width"), "x_max_m": MX.sn(X, "m", "assumed", "half width"),
                                       "depth_max_m": MX.sn(H, "m", "assumed", "domain depth"), "h_fine_m": float(h_fine_m), "h_max_m": float(h_max_m),
                                       "top": "dirichlet_profile", "bottom": "dirichlet_profile", "left": "dirichlet_profile", "right": "dirichlet_profile",
                                       "boundary_rationale": "undisturbed profile on all sides; far enough that the domain does not change the result (checked in the domain-sensitivity test)"}}
    # --- backfill (rectangle) and local state
    bw = float(backfill_width_m)
    group_w = bw if arrangement != "two_circuits" else bw + 2 * (circuit_spacing_m / 2 + 3 * rs)
    bh = float(backfill_height_m) if backfill_height_m else bw
    top = max(0.01, L - bh / 2)
    cfg["installation"]["backfill"] = {"shape": "rectangle", "material_ref": backfill_material,
                                       "centre_offset_m": MX.sn(0.0, "m", "assumed", "trench centred on the cable group"),
                                       "width_m": MX.sn(group_w, "m", "assumed", "trench width (scenario)"),
                                       "height_m": MX.sn(bh, "m", "assumed", "trench height (scenario)"),
                                       "top_depth_m": MX.sn(top, "m", "derived", "burial minus half trench height")}
    for key in ("backfill", "native_near"):
        cfg["local_state"][key]["T_initial_C"] = MX.sn(T0, "C", "scenario", "background at the start of the previous-load history")
    if theta_backfill is not None:
        cfg["local_state"]["backfill"]["theta"] = MX.sn(float(theta_backfill), "m3/m3", "scenario", "declared local backfill moisture")
    if theta_native is not None:
        cfg["local_state"]["native_near"]["theta"] = MX.sn(float(theta_native), "m3/m3", "scenario", "declared local native moisture")
    cfg["background"].pop("moisture", None)
    if T_limit_C is not None:
        cfg["cable_types"]["SW350"]["T_max_C"] = MX.sn(float(T_limit_C), "C", "scenario", "declared limit")
    R.validate_config(cfg)
    return cfg
