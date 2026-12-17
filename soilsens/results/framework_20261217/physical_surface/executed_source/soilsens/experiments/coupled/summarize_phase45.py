"""Summarise `phase45.jsonl` into dedicated publication-ready tables for Priorities 2.2, 3.2-3.4, 4, and 5.

Outputs under `soilsens/results/coupled/phase45/`:
  - phase45_all_runs.csv
  - domain_independence.csv
  - physics_feedback_comparison.csv
  - pure_temp_ablation_pm.csv
  - loading_and_warmup.csv
  - engineering_installations.csv
  - climate_stress_sdg13.csv
  - surface_rain_evap.csv
  - uncertainty_residuals_summary.csv
  - ranking_stability.csv
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
IN_JSONL = ROOT / "soilsens" / "results" / "coupled" / "phase45.jsonl"
OUT = ROOT / "soilsens" / "results" / "coupled" / "phase45"
OUT.mkdir(parents=True, exist_ok=True)

rows = [json.loads(ln) for ln in open(IN_JSONL) if ln.strip()]
d = pd.DataFrame(rows)
p = d["id"].str.split("|", expand=True)
d["group"] = p[1]
d["subtag"] = p[2]
d["case"] = p[3]
d["env"] = p[4]
d["physics"] = p[5]
d["_ok"] = d.status.fillna("").str.startswith("ok").astype(int)
d = d.sort_values("_ok").drop_duplicates("id", keep="last").drop(columns=["_ok"]).reset_index(drop=True)
d.drop(columns=["tag_kw", "unresolved_errors"], errors="ignore").to_csv(OUT / "phase45_all_runs.csv", index=False, float_format="%.4f")

print("Total rows:", len(d), "| Status counts:", d.status.value_counts().to_dict())
ok = d[d.status.fillna("").str.startswith("ok")].copy()

# 1. Domain independence
dom = ok[ok.group == "domain_independence"].copy()
if len(dom):
    ref = dom[dom.subtag == "dom_3p5x3p0"].set_index("case")["I_star_A"].rename("I_default_3p5x3p0_A")
    dom = dom.join(ref, on="case")
    dom["delta_vs_default_A"] = dom["I_star_A"] - dom["I_default_3p5x3p0_A"]
    dom[["case", "subtag", "cells", "I_star_A", "delta_vs_default_A", "peak_C", "runtime_s"]].sort_values(["case", "subtag"]).to_csv(
        OUT / "domain_independence.csv", index=False, float_format="%.3f"
    )

# 2. Physics feedback comparison
pf = ok[ok.group == "physics_feedback"].copy()
if len(pf):
    piv = pf.pivot_table(index=["case", "env"], columns="subtag", values="I_star_A")
    if "thermal_only" in piv:
        for col in [c for c in piv.columns if c != "thermal_only"]:
            piv[f"delta_{col}_minus_thermal_A"] = piv[col] - piv["thermal_only"]
    piv.reset_index().to_csv(OUT / "physics_feedback_comparison.csv", index=False, float_format="%.3f")

# 3. Pure temperature-forecast ablation (+PM)
ab = ok[ok.group == "pure_temp_ablation_pm"].copy()
if len(ab):
    # join observed_future liquid_vapour from physics_feedback as model reference
    obs = pf[(pf.env.str.startswith("observed_future")) & (pf.subtag == "liquid_vapour")].set_index("case")["I_star_A"].rename("I_obs_ref_A")
    ab = ab.join(obs, on="case")
    ab["err_vs_obs_ref_A"] = ab["I_star_A"] - ab["I_obs_ref_A"]
    ab["abs_err_A"] = ab["err_vs_obs_ref_A"].abs()
    ab[["case", "subtag", "I_star_A", "I_obs_ref_A", "err_vs_obs_ref_A", "abs_err_A", "runtime_s"]].sort_values(["case", "subtag"]).to_csv(
        OUT / "pure_temp_ablation_pm.csv", index=False, float_format="%.3f"
    )

# 4. Loading profiles & warm-up duration
lw = ok[ok.group == "loading_and_warmup"].copy()
if len(lw):
    lw[["case", "subtag", "I_star_A", "multiplier", "peak_C", "t_peak_h", "T_cond_issue_C", "runtime_s"]].sort_values(["case", "subtag"]).to_csv(
        OUT / "loading_and_warmup.csv", index=False, float_format="%.4f"
    )

# 5-10. Engineering installations
eng = ok[ok.group.str.startswith("install_")].copy()
if len(eng):
    # reference per case = single_ducted, 0.82m, 350kcmil, FBF, width 0.60m, native sand
    ref_e = eng[(eng.group == "install_arrangement") & (eng.subtag == "single_ducted")].set_index("case")["I_star_A"].rename("I_case_ref_A")
    eng = eng.join(ref_e, on="case")
    eng["delta_vs_ref_A"] = eng["I_star_A"] - eng["I_case_ref_A"]
    eng["pct_vs_ref"] = 100.0 * eng["delta_vs_ref_A"] / eng["I_case_ref_A"]
    eng[["group", "subtag", "case", "I_star_A", "I_case_ref_A", "delta_vs_ref_A", "pct_vs_ref", "peak_C", "t_peak_h", "runtime_s"]].sort_values(
        ["group", "subtag", "case"]
    ).to_csv(OUT / "engineering_installations.csv", index=False, float_format="%.3f")
    eng_sum = eng.groupby(["group", "subtag"]).agg(
        n_cases=("I_star_A", "size"),
        mean_I_star_A=("I_star_A", "mean"),
        mean_delta_vs_ref_A=("delta_vs_ref_A", "mean"),
        mean_pct_vs_ref=("pct_vs_ref", "mean"),
        min_I_star_A=("I_star_A", "min"),
        max_I_star_A=("I_star_A", "max"),
    ).reset_index()
    eng_sum.to_csv(OUT / "engineering_installations_summary.csv", index=False, float_format="%.3f")

# 11. Climate stress scenarios (SDG 13)
cl = ok[ok.group == "climate_stress"].copy()
if len(cl):
    cref = cl[cl.subtag == "baseline_0C_x1p00"].set_index(["case", "physics"])["I_star_A"].rename("I_baseline_A")
    cl = cl.join(cref, on=["case", "physics"])
    cl["delta_I_A"] = cl["I_star_A"] - cl["I_baseline_A"]
    cl["pct_change"] = 100.0 * cl["delta_I_A"] / cl["I_baseline_A"]
    cl[["physics", "subtag", "case", "I_star_A", "I_baseline_A", "delta_I_A", "pct_change", "runtime_s"]].sort_values(
        ["physics", "subtag", "case"]
    ).to_csv(OUT / "climate_stress_sdg13.csv", index=False, float_format="%.3f")
    cl_sum = cl.groupby(["physics", "subtag"]).agg(
        n_cases=("I_star_A", "size"),
        mean_I_star_A=("I_star_A", "mean"),
        mean_delta_I_A=("delta_I_A", "mean"),
        min_delta_I_A=("delta_I_A", "min"),
        max_delta_I_A=("delta_I_A", "max"),
        mean_pct_change=("pct_change", "mean"),
    ).reset_index()
    cl_sum.to_csv(OUT / "climate_stress_sdg13_summary.csv", index=False, float_format="%.3f")

# 12. Surface rainfall & evaporation
sf = ok[ok.group == "surface_rain_evap"].copy()
if len(sf):
    sf[["case", "subtag", "env", "I_star_A", "infiltrated_mm", "evaporated_mm", "runoff_mm", "runtime_s"]].sort_values(
        ["case", "subtag"]
    ).to_csv(OUT / "surface_rain_evap.csv", index=False, float_format="%.3f")

# 13. Purged residual trajectory uncertainty propagation
ur = ok[ok.group == "uncertainty_residuals"].copy()
if len(ur):
    pt = ur[ur.subtag == "point_forecast"].set_index(["case", "physics"])["I_star_A"].rename("I_point_A")
    tr = ur[ur.subtag != "point_forecast"].join(pt, on=["case", "physics"])
    tr["delta_vs_point_A"] = tr["I_star_A"] - tr["I_point_A"]
    tr.to_csv(OUT / "uncertainty_residuals_trajectories.csv", index=False, float_format="%.3f")
    usum = tr.groupby(["case", "physics"]).agg(
        n_trajectories=("I_star_A", "size"),
        point_I_star_A=("I_point_A", "first"),
        mean_I_star_A=("I_star_A", "mean"),
        sd_I_star_A=("I_star_A", "std"),
        p05_I_star_A=("I_star_A", lambda s: float(np.quantile(s, 0.05))),
        p10_I_star_A=("I_star_A", lambda s: float(np.quantile(s, 0.10))),
        p50_I_star_A=("I_star_A", "median"),
        p90_I_star_A=("I_star_A", lambda s: float(np.quantile(s, 0.90))),
        p95_I_star_A=("I_star_A", lambda s: float(np.quantile(s, 0.95))),
        min_I_star_A=("I_star_A", "min"),
        max_I_star_A=("I_star_A", "max"),
        range_A=("I_star_A", lambda s: float(s.max() - s.min())),
    ).reset_index()
    usum.to_csv(OUT / "uncertainty_residuals_summary.csv", index=False, float_format="%.3f")
    print("\nResidual trajectory uncertainty summary:\n", usum.round(2).to_string(index=False))

# 14. Design ranking stability
rk = ok[ok.group == "ranking_stability"].copy()
if len(rk):
    sp = rk["subtag"].str.split("__", expand=True)
    rk["perturbation"], rk["design"] = sp[0], sp[1]
    rk["rank_within_perturbation"] = rk.groupby("perturbation")["I_star_A"].rank(ascending=False, method="min")
    rpiv = rk.pivot_table(index="perturbation", columns="design", values=["I_star_A", "rank_within_perturbation"])
    rk[["perturbation", "design", "I_star_A", "rank_within_perturbation", "runtime_s"]].sort_values(
        ["perturbation", "rank_within_perturbation"]
    ).to_csv(OUT / "ranking_stability.csv", index=False, float_format="%.3f")
    print("\nDesign ranking stability:\n", rpiv.round(2).to_string())
