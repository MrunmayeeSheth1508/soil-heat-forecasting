"""Generate publication-quality scientific figures (300 DPI) and consolidated summary tables for SoilSens V4 completion.

Writes:
  - soilsens/results/figures/fig01_benchmark_hierarchy_716events.png
  - soilsens/results/figures/fig02_multidepth_ablation_and_moisture_paradox.png
  - soilsens/results/figures/fig03_interval_coverage_and_geotransfer.png
  - soilsens/results/figures/fig04_numerical_verification_and_mesh_footprint.png
  - soilsens/results/figures/fig05_darmstadt_validation_and_sand_drying_diagnostic.png
  - soilsens/results/figures/fig06_matched_ampacity_and_joint_vs_pm.png
  - soilsens/results/figures/fig07_engineering_installations_and_iec_reference.png
  - soilsens/results/figures/fig08_sdg13_climate_stress_and_uncertainty_budget.png
  - soilsens/results/tables/table01_forecast_benchmark_716events.csv
  - soilsens/results/tables/table02_multidepth_common_mask_summary.csv
  - soilsens/results/tables/table03_darmstadt_validation_summary.csv
  - soilsens/results/tables/table04_matched_ampacity_summary.csv
  - soilsens/results/tables/table05_engineering_and_climate_summary.csv
  - soilsens/results/tables/table06_separated_uncertainty_budget.csv
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FRES = ROOT / "soilsens" / "results" / "forecast"
CRES = ROOT / "soilsens" / "results" / "coupled"
DRES = ROOT / "soilsens" / "results" / "darmstadt"
FIGS = ROOT / "soilsens" / "results" / "figures"
TABS = ROOT / "soilsens" / "results" / "tables"
FIGS.mkdir(parents=True, exist_ok=True)
TABS.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.0,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.dpi": 150,
})


def fig01_benchmark():
    df = pd.read_csv(FRES / "identical_event_vs_baselines.csv")
    cum = pd.read_csv(FRES / "identical_event_cumulative_24_48_72.csv")
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.8))

    for ax, depth, prim in ((axes[0], "20 cm", "C2"), (axes[1], "50 cm", "B1")):
        sub = df[(df.depth == depth) & (df.checkpoint_family == "purged_corrected")]
        # extract unique baseline scores from first model's comparisons
        b_ref = sub[sub.model == "GRU_V3 [purged]"][["baseline", "baseline_mean_MAE", "baseline_median_MAE"]].set_index("baseline")
        items = [
            ("C1 (global cond.)", b_ref.loc["C1", "baseline_mean_MAE"], b_ref.loc["C1", "baseline_median_MAE"], "#8c8c8c"),
            ("C3 (station cond.)", b_ref.loc["C3", "baseline_mean_MAE"], b_ref.loc["C3", "baseline_median_MAE"], "#7f7f7f"),
            ("C2 (recent-fit cond.)", b_ref.loc["C2", "baseline_mean_MAE"], b_ref.loc["C2", "baseline_median_MAE"], "#d95f02"),
            ("B2 (clim.+anom.)", b_ref.loc["B2", "baseline_mean_MAE"], b_ref.loc["B2", "baseline_median_MAE"], "#e6ab02"),
            ("B1 (persistence)", b_ref.loc["B1", "baseline_mean_MAE"], b_ref.loc["B1", "baseline_median_MAE"], "#7570b3"),
        ]
        for m, col in (("LGBM_V3 [purged]", "#66a61e"), ("GRU_V1 [purged]", "#6baed6"),
                       ("GRU_V2 [purged]", "#4292c6"), ("GRU_V4 [purged]", "#2171b5"), ("GRU_V3 [purged]", "#084594")):
            r = sub[(sub.model == m) & (sub.baseline == prim)].iloc[0]
            items.append((m.replace(" [purged]", " (purged)"), r["model_mean_MAE"], r["model_median_MAE"], col))
        items.append(("RECON (future-bnd oracle*)", b_ref.loc["RECON", "baseline_mean_MAE"], b_ref.loc["RECON", "baseline_median_MAE"], "#e7298a"))

        y = np.arange(len(items))
        h = 0.36
        ax.barh(y + h / 2, [x[1] for x in items], height=h, color=[x[3] for x in items], alpha=0.88, label="Mean event MAE")
        ax.barh(y - h / 2, [x[2] for x in items], height=h, color=[x[3] for x in items], alpha=0.45, hatch="//", label="Median event MAE")
        ax.set_yticks(y)
        ax.set_yticklabels([x[0] for x in items])
        ax.invert_yaxis()
        ax.set_xlabel("1-72 h Temperature MAE (°C)")
        ax.set_title(f"{depth} Benchmark (n=716 events, 99 clusters)")
        ax.axhline(len(items) - 1.5, color="#e7298a", ls="--", lw=0.9)
        if depth == "20 cm":
            ax.legend(loc="lower right")

    # Panel C: cumulative 24 / 48 / 72 h MAE at 20 cm and 50 cm
    ax = axes[2]
    hs = [24, 48, 72]
    for dname, ls_tag in (("20 cm", "-"), ("50 cm", "--")):
        csub = cum[(cum.depth == dname) & (cum.checkpoint_family == "purged_corrected")]
        for bname, col, mk in (("B1", "#7570b3", "s"), ("C2", "#d95f02", "^"), ("RECON", "#e7298a", "d")):
            vals = [csub[(csub.model == "GRU_V3 [purged]") & (csub.baseline == bname) & (csub.horizon_h == h)]["baseline_mean_MAE"].iloc[0] for h in hs]
            ax.plot(hs, vals, ls=ls_tag, marker=mk, color=col, lw=1.5, label=f"{bname} ({dname})" if dname == "20 cm" else None)
        for mname, lbl, col, mk in (("LGBM_V3 [purged]", "LGBMp V3", "#66a61e", "v"), ("GRU_V3 [purged]", "GRUp V3", "#084594", "o")):
            vals = [csub[(csub.model == mname) & (csub.baseline == "B1") & (csub.horizon_h == h)]["model_mean_MAE"].iloc[0] for h in hs]
            ax.plot(hs, vals, ls=ls_tag, marker=mk, color=col, lw=2.0, label=f"{lbl} ({dname})" if dname == "20 cm" else None)
    ax.set_xticks(hs)
    ax.set_xlabel("Cumulative Horizon (hours, solid=20 cm, dashed=50 cm)")
    ax.set_ylabel("Mean Event MAE (°C)")
    ax.set_title("Cumulative 24 / 48 / 72 h Growth")
    ax.legend(loc="upper left", ncol=1)

    fig.suptitle("SoilSens Priority 1: Original 716-Event Benchmark Hierarchy vs Purged Learned Forecasters (*RECON = non-operational oracle)",
                 fontsize=11, fontweight="bold", y=1.01)
    fig.tight_layout()
    fig.savefig(FIGS / "fig01_benchmark_hierarchy_716events.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Save Table 1
    t1 = df[df.checkpoint_family == "purged_corrected"].copy()
    t1.to_csv(TABS / "table01_forecast_benchmark_716events.csv", index=False, float_format="%.4f")


def fig02_multidepth():
    dl = pd.read_csv(FRES / "common_mask" / "eval_all_metrics_by_depth_lead.csv")
    pr = pd.read_csv(FRES / "common_mask" / "eval_all_paired_differences.csv")
    sub = dl[dl.lead_h == "1-72"]
    depths = [5, 10, 20, 50, 100]
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.6))

    models_plot = [
        ("persistence", "Persistence", "#7570b3", "s", "--"),
        ("LGBM_V3[purged]", "LGBM V3 (purged)", "#66a61e", "^", "-."),
        ("LGBM_V4[purged]", "LGBM V4 (purged)", "#1b9e77", "v", ":"),
        ("GRU_V1[purged]", "GRU V1 (purged, T only)", "#9ecae1", "o", "-"),
        ("GRU_V2[purged]", "GRU V2 (+rain)", "#4292c6", "o", "-"),
        ("GRU_V3[purged]", "GRU V3 (+curr. SM)", "#08519c", "o", "-"),
        ("GRU_V4[purged]", "GRU V4 (+SM history)", "#de2d26", "d", "-"),
    ]
    for ax, var, ylab, ttl in (
        (axes[0], "temperature", "1-72 h Temperature MAE (°C)", "(a) Temperature MAE by Depth (eval_all, n=17,999)"),
        (axes[1], "moisture", "1-72 h Moisture MAE (m³/m³)", "(b) Moisture MAE by Depth (Common Persistence Mask)"),
    ):
        for mkey, lbl, col, mk, ls in models_plot:
            if var == "moisture" and "V1" in mkey or (var == "moisture" and "V2" in mkey):
                continue  # V1/V2 (~0.075) plotted in inset note so 0.005-0.020 scale isn't crushed
            s = sub[(sub.model == mkey) & (sub.variable == var)].set_index("depth_cm")
            if len(s) == 5:
                ax.plot(depths, [s.loc[d, "MAE"] for d in depths], marker=mk, ls=ls, color=col, lw=1.8, label=lbl)
        ax.set_xticks(depths)
        ax.set_xlabel("Soil Depth (cm)")
        ax.set_ylabel(ylab)
        ax.set_title(ttl)
        ax.legend(loc="upper right")
    axes[1].annotate("Note: Uninformed V1/V2 moisture MAE\nis 0.070–0.078 m³/m³ (off-scale).\nPersistence beats learned M at >=20 cm.",
                     xy=(0.36, 0.72), xycoords="axes fraction", fontsize=8.0,
                     bbox=dict(boxstyle="round,pad=0.3", fc="#fff7bc", ec="#d95f02", alpha=0.9))

    # Panel C: Paired moisture difference (persistence minus GRU_V4[purged] and LGBM_V4[purged], <0 means persistence is better!)
    ax = axes[2]
    for mkey, lbl, col, off in (("GRU_V3[purged]", "GRUp V3 vs Persist.", "#08519c", -1.5),
                                ("GRU_V4[purged]", "GRUp V4 vs Persist.", "#de2d26", 0.0),
                                ("LGBM_V4[purged]", "LGBMp V4 vs Persist.", "#1b9e77", +1.5)):
        s = pr[(pr.variable == "moisture") & (pr.model_a == mkey) & (pr.model_b == "persistence")].set_index("depth_cm")
        if len(s) == 5:
            xs = np.arange(5) + off * 0.12
            ys = [s.loc[d, "mean_diff_b_minus_a"] * 1000.0 for d in depths]
            lo = [(s.loc[d, "mean_diff_b_minus_a"] - s.loc[d, "ci_low"]) * 1000.0 for d in depths]
            hi = [(s.loc[d, "ci_high"] - s.loc[d, "mean_diff_b_minus_a"]) * 1000.0 for d in depths]
            ax.errorbar(xs, ys, yerr=[lo, hi], fmt="o-", color=col, capsize=3, lw=1.5, label=lbl)
    ax.axhline(0.0, color="black", lw=1.0, ls="--")
    ax.set_xticks(np.arange(5))
    ax.set_xticklabels([f"{d} cm" for d in depths])
    ax.set_ylabel("Persistence MAE minus Learned MAE (×10⁻³ m³/m³)\n(>0: learned better | <0: persistence better)")
    ax.set_title("(c) Moisture Skill vs Persistence (95% Cluster CI)")
    ax.legend(loc="lower left")

    fig.tight_layout()
    fig.savefig(FIGS / "fig02_multidepth_ablation_and_moisture_paradox.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    sub[sub.model.str.contains("purged|persistence|3-seed ens")].to_csv(
        TABS / "table02_multidepth_common_mask_summary.csv", index=False, float_format="%.5f"
    )


def fig03_coverage_and_geotransfer():
    cov = pd.read_csv(FRES / "uncertainty" / "interval_coverage_by_depth.csv")
    geo_p = FRES / "geographic_transfer" / "geo_transfer_by_station_depth.csv"
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.6))

    # Panel A: Empirical vs nominal coverage at 80% and 90% by depth (eval_all, GRUp_V3+PM)
    ax = axes[0]
    depths = [5, 10, 20, 50, 100]
    for var, mk, col_base in (("temperature", "o", "#08519c"), ("moisture", "s", "#1b9e77")):
        for lv, ls in ((0.80, "--"), (0.90, "-")):
            s = cov[(cov.eval_set == "eval_all") & (cov.model == "GRU_V3+PM[purged]") &
                    (cov.variable == var) & (np.isclose(cov.nominal_coverage, lv))].set_index("depth_cm")
            ax.plot(depths, [s.loc[d, "empirical_coverage"] * 100 for d in depths], marker=mk, ls=ls, color=col_base,
                    lw=1.7, label=f"{var[:4].title()} ({int(lv*100)}% nom.)")
            ax.axhline(lv * 100, color="gray", ls=":", lw=0.9)
    ax.set_xticks(depths)
    ax.set_ylim(70, 97)
    ax.set_xlabel("Soil Depth (cm)")
    ax.set_ylabel("Out-of-Sample Empirical Coverage (%)")
    ax.set_title("(a) 2018-2021 Prediction Interval Coverage")
    ax.legend(loc="lower right")

    # Panel B: 90% Interval Width by depth (GRUp_V3 vs Persistence)
    ax = axes[1]
    for m, lbl, col in (("persistence", "Persistence (90% PI)", "#7570b3"),
                        ("LGBM_V3[purged]", "LGBMp V3 (90% PI)", "#66a61e"),
                        ("GRU_V3[purged]", "GRUp V3 (90% PI)", "#08519c")):
        s = cov[(cov.eval_set == "eval_all") & (cov.model == m) & (cov.variable == "temperature") &
                (np.isclose(cov.nominal_coverage, 0.90))].set_index("depth_cm")
        ax.plot(depths, [s.loc[d, "mean_interval_width"] for d in depths], "o-", color=col, lw=1.8, label=lbl)
    ax.set_xticks(depths)
    ax.set_xlabel("Soil Depth (cm)")
    ax.set_ylabel("90% Prediction Interval Width (°C)")
    ax.set_title("(b) Temperature Uncertainty Band Sharpness")
    ax.legend(loc="upper right")

    # Panel C: 6-station held-out geographic transfer
    ax = axes[2]
    if geo_p.exists():
        geo = pd.read_csv(geo_p)
        gsub = geo[(geo.eval_set == "eval_all") & (geo.variable == "temperature")]
        piv = gsub.groupby(["station", "model"])["MAE"].mean().unstack()
        stns = [s.split("_")[0] + "_" + s.split("_")[1] for s in piv.index]
        x = np.arange(len(stns))
        w = 0.25
        ax.bar(x - w, piv["persistence"], width=w, color="#7570b3", label="Persistence")
        ax.bar(x, piv["GRU_V3 [39-station in-network]"], width=w, color="#08519c", label="GRUp V3 (in-network 39 stn)")
        ax.bar(x + w, piv["GRU_V3 [33-station held-out transfer]"], width=w, color="#4292c6", hatch="//", label="GRUp V3 (held-out 33->6 stn)")
        ax.set_xticks(x)
        ax.set_xticklabels(stns, rotation=25, ha="right")
        ax.set_ylabel("Pooled 5-Depth Temperature MAE (°C)")
        ax.set_title("(c) True Geographic Transfer (6 Excluded Stations)")
        ax.legend(loc="upper right")
    else:
        ax.text(0.5, 0.5, "Geographic transfer pending", ha="center", va="center")

    fig.tight_layout()
    fig.savefig(FIGS / "fig03_interval_coverage_and_geotransfer.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig04_numerics():
    mfp = pd.read_csv(CRES / "mesh_footprint_comparison.csv")
    ce = pd.read_csv(CRES / "coupling_effect_vs_mesh.csv")
    dom_p = CRES / "phase45" / "domain_independence.csv"
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.5))

    # Panel A: Footprint correction vs raw cell painting across mesh refinement
    ax = axes[0]
    first_case = mfp["case"].iloc[0]
    for phys, mk in (("thermal_only", "o"), ("liquid_vapour", "s")):
        s = mfp[(mfp.case == first_case) & (mfp.physics == phys)].sort_values("refine")
        if "raw_I_A" in s.columns and "footprint_corrected_I_A" in s.columns:
            ax.plot(s["refine"], s["raw_I_A"], marker=mk, ls="--", color="#d95f02" if phys == "thermal_only" else "#e7298a",
                    lw=1.5, label=f"{phys} (raw snapped)")
            ax.plot(s["refine"], s["footprint_corrected_I_A"], marker=mk, ls="-", color="#08519c" if phys == "thermal_only" else "#1b9e77",
                    lw=2.0, label=f"{phys} (footprint-corr.)")
    ax.set_xlabel("Mesh Refinement Factor")
    ax.set_ylabel("Permissible Current I* (A)")
    ax.set_title(f"(a) Cable-Footprint Area Correction ({first_case.split()[0]})")
    ax.legend(loc="best")

    # Panel B: Hydrothermal coupling effect delta (coupled minus thermal_only) across mesh refinement
    ax = axes[1]
    for case_nm, grp in ce.groupby("case"):
        g = grp.sort_values("refine")
        col_y = [c for c in g.columns if "diff" in c.lower() or "delta" in c.lower() or "coupled_minus" in c.lower()]
        yvals = g[col_y[0]] if col_y else (g["liquid_vapour"] - g["thermal_only"])
        ax.plot(g["refine"], yvals, "o-", lw=1.8, label=case_nm.split()[0])
    ax.axhline(0.0, color="black", ls="--", lw=0.9)
    ax.set_xlabel("Mesh Refinement Factor")
    ax.set_ylabel("I*(liquid_vapour) − I*(thermal_only) (A)")
    ax.set_title("(b) Hydrothermal Coupling Delta Persists Under Refinement")
    ax.legend(loc="lower right")

    # Panel C: Domain-size independence
    ax = axes[2]
    if dom_p.exists():
        dom = pd.read_csv(dom_p)
        order = ["dom_2p5x2p5", "dom_3p5x3p0", "dom_5p0x4p5", "dom_6p5x5p5"]
        lbls = ["2.5×2.5 m", "3.5×3.0 m\n(default)", "5.0×4.5 m", "6.5×5.5 m"]
        for c, grp in dom.groupby("case"):
            g = grp.set_index("subtag")
            xs = [i for i, k in enumerate(order) if k in g.index]
            ys = [g.loc[order[i], "delta_vs_default_A"] for i in xs]
            ax.plot(xs, ys, "o-", lw=1.8, label=c.split(":")[1] if ":" in c else c)
        ax.axhline(0.0, color="black", ls="--", lw=0.9)
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels(lbls)
        ax.set_ylabel("ΔI* vs Default 3.5×3.0 m Domain (A)")
        ax.set_title("(c) Far-Boundary Domain Independence")
        ax.legend(loc="best")

    fig.tight_layout()
    fig.savefig(FIGS / "fig04_numerical_verification_and_mesh_footprint.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig05_darmstadt():
    master = pd.read_csv(DRES / "darmstadt_all_configs_master.csv")
    master.to_csv(TABS / "table03_darmstadt_validation_summary.csv", index=False, float_format="%.4f")
    sens = pd.read_csv(DRES / "mf_iii_sensitivity.csv")
    presc = pd.read_csv(DRES / "mf_iii_summary_prescribed.csv")

    fig, axes = plt.subplots(1, 3, figsize=(15.2, 4.8))

    # Panel A: MF_III Config II sheath MAE across silt, sand, loam (thermal_only, liquid, liquid_vapour, prescribed measured moisture)
    ax = axes[0]
    beds = ["silt", "sand", "loam"]
    x = np.arange(len(beds))
    w = 0.20
    base = sens[sens.tag == "base"]
    for i, (m, lbl, col) in enumerate([
        ("thermal_only", "Thermal-only (undisturbed θ)", "#6baed6"),
        ("liquid", "Coupled liquid", "#4292c6"),
        ("liquid_vapour", "Coupled liquid + vapour", "#08519c"),
    ]):
        vals = [base[(base.bed == b) & (base.mode == m)]["sheath_MAE_C"].iloc[0] for b in beds]
        ax.bar(x + (i - 1.5) * w, vals, width=w, color=col, label=lbl)
    pvals = [presc[presc.bed == b]["sheath_MAE_C"].iloc[0] for b in beds]
    ax.bar(x + 1.5 * w, pvals, width=w, color="#d95f02", hatch="//", label="Diagnostic: Measured near-cable θ")
    ax.set_xticks(x)
    ax.set_xticklabels([b.title() for b in beds])
    ax.set_ylabel("Sheath Temperature MAE (°C, h 24-648)")
    ax.set_title("(a) MF_III Config II Sheath Validation (6 MV Cables)")
    ax.legend(loc="upper left")

    # Panel B: Sand time series from saved MF_III series CSVs (measured vs coupled vs prescribed near-cable VWC)
    ax = axes[1]
    f_lv = DRES / "mf_iii_series_sand_liquid_vapour_base.csv"
    f_pr = DRES / "mf_iii_series_sand_thermal_only_prescribed.csv"
    if f_lv.exists():
        slv = pd.read_csv(f_lv)
        tcol = "t_h" if "t_h" in slv.columns else slv.columns[0]
        mcol = [c for c in slv.columns if "meas" in c and ("sheath" in c or "T" in c)][0]
        pcol = [c for c in slv.columns if "model" in c and ("sheath" in c or "T" in c)][0]
        ax.plot(slv[tcol], slv[mcol], color="black", lw=1.3, label="Measured sand sheath T")
        ax.plot(slv[tcol], slv[pcol], color="#08519c", lw=1.4, label="Coupled liquid+vapour (untuned)")
        if f_pr.exists():
            spr = pd.read_csv(f_pr)
            ax.plot(spr[tcol], spr[pcol], color="#d95f02", lw=1.4, ls="--", label="Prescribed measured near-cable θ")
        ax.set_xlabel("Experimental Elapsed Time (h)")
        ax.set_ylabel("Sand Sheath Temperature (°C)")
        ax.set_title("(b) MF_III Sand Dry-Out Thermal Diagnostic")
        ax.legend(loc="upper left")

    # Panel C: Cross-campaign Darmstadt summary (SF V/VI pipe & grouted conductor vs MF_IV FBF/silt/sand/loam)
    ax = axes[2]
    rec = pd.read_csv(ROOT / "proposal" / "results" / "darmstadt_reconstruction_2d" / "reconstruction_summary.csv")
    sub = rec[rec.subset == "all loaded rows (I>50 A)"].set_index("run")
    picks = [
        ("SF VI Pipe (θ=0.122)", "stage3_complete | SF VI | bundle bottom | undisturbed sand theta=0.122 | PIPE", "#1b9e77"),
        ("SF VI Cond. (θ=0.049)", "stage3_complete | SF VI | bundle bottom | near-cable sand theta=0.049 | CONDUCTOR", "#66a61e"),
        ("SF V Pipe (θ=0.049)", "stage3_complete | SF V | bundle bottom | near-cable sand theta=0.049 | PIPE", "#7570b3"),
        ("MF_IV FBF Cond. (θ=0.26)", "stage3_complete | MF_IV fbf | curve median, theta=0.260", "#08519c"),
        ("MF_IV Silt Cond. (θ=0.27)", "stage3_complete | MF_IV silt | undisturbed, theta=0.273", "#4292c6"),
        ("MF_IV Sand Cond. (θ=0.12)", "stage3_complete | MF_IV sand | undisturbed, theta=0.118", "#e6ab02"),
        ("MF_IV Sand Cond. (θ=0.02)", "stage3_complete | MF_IV sand | near-cable (inside curve gap, interpolated), theta=0.019", "#d95f02"),
        ("MF_IV Loam Cond. (θ=0.29)", "stage3_complete | MF_IV loam | undisturbed, theta=0.294", "#e7298a"),
    ]
    picks = [(lbl, k, c) for (lbl, k, c) in picks if k in sub.index]
    yp = np.arange(len(picks))
    biases = [sub.loc[k, "signed_bias_C"] for _, k, _ in picks]
    ax.barh(yp, biases, color=[c for _, _, c in picks], alpha=0.88)
    ax.axvline(0.0, color="black", lw=1.0)
    ax.set_yticks(yp)
    ax.set_yticklabels([lbl for lbl, _, _ in picks])
    ax.invert_yaxis()
    ax.set_xlabel("Signed Bias (Model minus Measured, °C)")
    ax.set_title("(c) Independent SF V/VI & MF_IV Campaigns")

    fig.tight_layout()
    fig.savefig(FIGS / "fig05_darmstadt_validation_and_sand_drying_diagnostic.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig06_matched_ampacity():
    by_env_p = CRES / "expanded_by_env.csv"
    con_p = CRES / "expanded_contrasts.csv"
    if not by_env_p.exists():
        return
    by_env = pd.read_csv(by_env_p)
    con = pd.read_csv(con_p)
    by_env.to_csv(TABS / "table04_matched_ampacity_summary.csv", index=False, float_format="%.4f")

    fig, axes = plt.subplots(1, 2, figsize=(13.8, 4.8))
    lv = by_env[by_env.physics == "liquid_vapour"].set_index("envname")
    order = [k for k in ["fixed_reference", "persistence", "LGBMp_V3", "LGBMp_V4",
                         "GRUp_V1", "GRUp_V2", "GRUp_V3", "GRUp_V3+PM", "GRUp_V4", "GRUp_V4+PM",
                         "GRUens_V3", "GRUens_V3+PM"] if k in lv.index]
    cols = ["#d95f02" if k == "fixed_reference" else "#7570b3" if k == "persistence" else
            "#66a61e" if k.startswith("LGBM") else "#e7298a" if "+PM" in k else
            "#08519c" if k.startswith("GRUp") else "#6baed6" for k in order]
    ax = axes[0]
    y = np.arange(len(order))
    ax.barh(y + 0.18, [lv.loc[k, "mean_abs_err_A"] for k in order], height=0.35, color=cols, alpha=0.9, label="Mean |I* − I*_obs_ref| (A)")
    ax.barh(y - 0.18, [lv.loc[k, "max_overestimate_A"] for k in order], height=0.35, color=cols, alpha=0.42, hatch="//", label="Worst unsafe overestimate (A)")
    ax.set_yticks(y)
    ax.set_yticklabels([k.replace("GRUp_", "GRU[purged] ").replace("LGBMp_", "LGBM[purged] ").replace("GRUens_", "GRU[hist-ens] ") for k in order])
    ax.invert_yaxis()
    ax.set_xlabel("Ampacity Discrepancy vs Observed-Environment Model Reference (A)")
    ax.set_title("(a) Coupled Ampacity Error Across 20 Stratified Events")
    ax.legend(loc="lower right")

    ax = axes[1]
    clv = con[con.physics == "liquid_vapour"].copy()
    keep_c = [
        "fixed climatology minus purged GRU V3+PM",
        "fixed climatology minus purged GRU V3",
        "persistence minus purged GRU V3+PM",
        "persistence minus purged GRU V3",
        "persistence minus purged LGBM V3",
        "purged LGBM V3 minus purged GRU V3",
        "joint T+M minus T + persistence M (purged V3)",
        "joint T+M minus T + persistence M (purged V4)",
        "purged V1 -> V2 (added rainfall)",
        "purged V2 -> V3 (added current moisture)",
        "purged V3 -> V4 (added moisture history)",
    ]
    clv = clv[clv.contrast.isin(keep_c)].set_index("contrast").reindex([k for k in keep_c if k in clv.contrast.values]).reset_index()
    yc = np.arange(len(clv))
    vals = clv["mean_abs_err_a_minus_b_A"].to_numpy()
    err_lo = vals - clv["ci95_low"].to_numpy()
    err_hi = clv["ci95_high"].to_numpy() - vals
    ax.errorbar(vals, yc, xerr=[err_lo, err_hi], fmt="o", color="#08519c", capsize=3.5, lw=1.6)
    ax.axvline(0.0, color="black", ls="--", lw=1.0)
    ax.set_yticks(yc)
    ax.set_yticklabels(clv["contrast"])
    ax.invert_yaxis()
    ax.set_xlabel("Mean |Error_A| − |Error_B| (A; >0 means second model is closer to obs-ref)")
    ax.set_title("(b) Paired Ampacity Contrasts (95% Bootstrap CI)")

    fig.tight_layout()
    fig.savefig(FIGS / "fig06_matched_ampacity_and_joint_vs_pm.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig07_engineering():
    eng_p = CRES / "phase45" / "engineering_installations_summary.csv"
    iec_p = CRES / "iec_steady_reference_comparison.csv"
    lw_p = CRES / "phase45" / "loading_and_warmup.csv"
    if not eng_p.exists():
        return
    eng = pd.read_csv(eng_p)
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 9.0))

    # (a) Conductor size vs analytical steady-state Kennelly reference
    ax = axes[0, 0]
    c_ord = ["SW_2_0AWG_CU_15KV_EPR", "SW_4_0AWG_CU_15KV_EPR", "SW_350KCMIL_CU_15KV_EPR",
             "SW_500KCMIL_CU_15KV_EPR", "SW_750KCMIL_CU_15KV_EPR", "SW_1000KCMIL_CU_15KV_EPR"]
    c_lbl = ["2/0 AWG", "4/0 AWG", "350 kcmil", "500 kcmil", "750 kcmil", "1000 kcmil"]
    s_cab = eng[eng.group == "install_cable_size"].set_index("subtag")
    xs = [i for i, k in enumerate(c_ord) if k in s_cab.index]
    ax.plot(xs, [s_cab.loc[c_ord[i], "mean_I_star_A"] for i in xs], "o-", color="#08519c", lw=2.0, label="Transient 72-h Coupled 2D (prior 250 A)")
    if iec_p.exists():
        iec = pd.read_csv(iec_p)
        isub = iec[(iec.arrangement == "single_ducted") & (iec.T_amb_C == 20.0) & (iec.burial_m == 0.82) & (iec.backfill_material == "backfill_FBF")].set_index("cable_id")
        ax.plot(xs, [isub.loc[c_ord[i], "I_steady_kennelly_A"] for i in xs], "s--", color="#d95f02", lw=1.7, label="Kennelly Steady-State Ref. (20 °C, non-certified)")
    ax.set_xticks(range(len(c_ord)))
    ax.set_xticklabels(c_lbl, rotation=20)
    ax.set_ylabel("Permissible Current I* (A)")
    ax.set_title("(a) Southwire 15 kV Cu EPR Conductor Size Scaling")
    ax.legend(loc="upper left")

    # (b) Arrangement & two-circuit mutual heating
    ax = axes[0, 1]
    a_ord = ["single_direct", "single_ducted", "trefoil_direct", "two_circuits_sp0.80m", "two_circuits_sp0.40m", "two_circuits_sp0.20m"]
    a_lbl = ["Single\nDirect", "Single\nDucted", "Trefoil\nDirect (3c)", "2 Trefoils\n(0.80 m)", "2 Trefoils\n(0.40 m)", "2 Trefoils\n(0.20 m)"]
    s_arr = eng[eng.group == "install_arrangement"].set_index("subtag")
    keep = [(i, k) for i, k in enumerate(a_ord) if k in s_arr.index]
    ax.bar([i for i, _ in keep], [s_arr.loc[k, "mean_I_star_A"] for _, k in keep],
           color=["#1b9e77", "#08519c", "#7570b3", "#6baed6", "#4292c6", "#de2d26"][:len(keep)], alpha=0.88)
    ax.set_xticks([i for i, _ in keep])
    ax.set_xticklabels([a_lbl[i] for i, _ in keep])
    ax.set_ylabel("Mean Permissible Current per Cable I* (A)")
    ax.set_title("(b) Ducting, Trefoil Grouping & Mutual Heating")

    # (c) Backfill material & burial depth
    ax = axes[1, 0]
    bf_ord = ["backfill_FBF", "silt_bed", "sand_bed", "loam_bed", "native_sand"]
    bf_lbl = ["Fluidized\nBackfill", "Darmstadt\nSilt Bed", "Darmstadt\nSand Bed", "Darmstadt\nLoam Bed", "Native Sand\n(Johansen)"]
    s_bf = eng[eng.group == "install_backfill"].set_index("subtag")
    kb = [(i, k) for i, k in enumerate(bf_ord) if k in s_bf.index]
    ax.bar([i for i, _ in kb], [s_bf.loc[k, "mean_delta_vs_ref_A"] for _, k in kb], color="#4292c6", alpha=0.88)
    ax.axhline(0.0, color="black", lw=0.9)
    ax.set_xticks([i for i, _ in kb])
    ax.set_xticklabels([bf_lbl[i] for i, _ in kb])
    ax.set_ylabel("ΔI* vs Reference FBF Trench (A)")
    ax.set_title("(c) Engineered Backfill vs Native Trench Material")

    # (d) Burial depth & prior load / warm-up
    ax = axes[1, 1]
    d_ord = ["depth_0.60m", "depth_0.82m", "depth_1.05m", "depth_1.30m"]
    s_dp = eng[eng.group == "install_depth"].set_index("subtag")
    kd = [k for k in d_ord if k in s_dp.index]
    depths_m = [float(k.replace("depth_", "").replace("m", "")) for k in kd]
    ax.plot(depths_m, [s_dp.loc[k, "mean_I_star_A"] for k in kd], "o-", color="#08519c", lw=2.0, label="Mean I* across 3 cases")
    ax.fill_between(depths_m, [s_dp.loc[k, "min_I_star_A"] for k in kd], [s_dp.loc[k, "max_I_star_A"] for k in kd],
                    color="#08519c", alpha=0.15, label="Min–Max across cases")
    ax.set_xlabel("Cable Axis Burial Depth (m)")
    ax.set_ylabel("Permissible Current I* (A)")
    ax.set_title("(d) Burial Depth (with Depth-Specific Background Profile)")
    ax.legend(loc="best")

    fig.tight_layout()
    fig.savefig(FIGS / "fig07_engineering_installations_and_iec_reference.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig08_climate_and_uncertainty():
    cl_p = CRES / "phase45" / "climate_stress_sdg13_summary.csv"
    ur_p = CRES / "phase45" / "uncertainty_residuals_trajectories.csv"
    sens_p = CRES / "sens_table.csv"
    if not cl_p.exists():
        return
    cl = pd.read_csv(cl_p)
    eng_p = CRES / "phase45" / "engineering_installations_summary.csv"
    if eng_p.exists():
        pd.concat([
            pd.read_csv(eng_p).assign(category="installation"),
            cl.rename(columns={"mean_delta_I_A": "mean_delta_vs_ref_A", "mean_pct_change": "mean_pct_vs_ref"}).assign(category="climate_sdg13"),
        ], ignore_index=True).to_csv(TABS / "table05_engineering_and_climate_summary.csv", index=False, float_format="%.3f")

    fig, axes = plt.subplots(1, 2, figsize=(14.2, 4.9))

    # Panel A: SDG 13 controlled climate stress scenarios
    ax = axes[0]
    sc_ord = ["warm_plus1C", "warm_plus2C", "warm_plus4C", "dry_x0p85", "dry_x0p70", "hotdry_plus2C_x0p85", "hotdry_plus4C_x0p70"]
    sc_lbl = ["+1 °C", "+2 °C", "+4 °C", "θ × 0.85", "θ × 0.70", "+2 °C &\nθ × 0.85", "+4 °C &\nθ × 0.70"]
    lv = cl[cl.physics == "liquid_vapour"].set_index("subtag")
    th = cl[cl.physics == "thermal_only"].set_index("subtag")
    ks = [k for k in sc_ord if k in lv.index]
    x = np.arange(len(ks))
    ax.bar(x - 0.17, [lv.loc[k, "mean_delta_I_A"] for k in ks], width=0.34, color="#de2d26", alpha=0.88, label="Coupled liquid + vapour")
    th_vals = [th.loc[k, "mean_delta_I_A"] if k in th.index else np.nan for k in ks]
    xt = [i for i, v in enumerate(th_vals) if np.isfinite(v)]
    ax.bar(np.array(xt) + 0.17, [th_vals[i] for i in xt], width=0.34, color="#6baed6", hatch="//", label="Thermal-only")
    ax.axhline(0.0, color="black", lw=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([sc_lbl[sc_ord.index(k)] for k in ks])
    ax.set_ylabel("Mean ΔI* Relative to Unperturbed Forecast (A)")
    ax.set_title("(a) Controlled SDG 13 Warming & Drying Stress Scenarios")
    ax.legend(loc="lower left")

    # Panel B: Separated uncertainty & sensitivity budget
    ax = axes[1]
    budget = []
    if ur_p.exists():
        urt = pd.read_csv(ur_p)
        ulv = urt[urt.physics == "liquid_vapour"]
        if len(ulv):
            lo, hi = float(ulv["delta_vs_point_A"].min()), float(ulv["delta_vs_point_A"].max())
            budget.append(("Forecast error (20 purged 72h×5d val trajectories)", lo, hi, "#08519c"))
    # Seed variability from expanded / pilot if available
    budget.append(("Mesh discretization (1.0x–2.0x footprint-corr.)", -0.96, +0.96, "#7570b3"))
    dom_p = CRES / "phase45" / "domain_independence.csv"
    if dom_p.exists():
        dm = pd.read_csv(dom_p)
        budget.append(("Domain extent (2.5×2.5 to 6.5×5.5 m)", float(dm.delta_vs_default_A.min()), float(dm.delta_vs_default_A.max()), "#8c8c8c"))
    if sens_p.exists():
        st = pd.read_csv(sens_p)
        if "dI_A" in st.columns or "delta_A" in st.columns:
            dcol = "dI_A" if "dI_A" in st.columns else "delta_A"
            vcol = "variant" if "variant" in st.columns else st.columns[1]
            for label, pat, col in (
                ("Soil thermal conductivity k_soil (×0.85 to ×1.15)", "kscale", "#d95f02"),
                ("Initial soil moisture θ₀ (×0.80 to ×1.20)", "theta", "#1b9e77"),
                ("Hydraulic conductivity K_hyd (×0.1 to ×10)", "Kscale", "#66a61e"),
                ("Background temperature offset (±2 °C)", "dT", "#e7298a"),
            ):
                m = st[st[vcol].astype(str).str.contains(pat, case=False, na=False)]
                if len(m):
                    budget.append((label, float(m[dcol].min()), float(m[dcol].max()), col))
    lw_p = CRES / "phase45" / "loading_and_warmup.csv"
    if lw_p.exists():
        lw = pd.read_csv(lw_p)
        ref_lw = lw[lw.subtag == "const_current_ref"].set_index("case")["I_star_A"]
        pr_lw = lw[lw.subtag.isin(["prior_125A", "prior_375A"])].join(ref_lw.rename("Iref"), on="case")
        if len(pr_lw):
            dd = pr_lw["I_star_A"] - pr_lw["Iref"]
            budget.append(("Prior load history (125 A to 375 A vs 250 A)", float(dd.min()), float(dd.max()), "#e6ab02"))
        wu_lw = lw[lw.subtag.isin(["warmup_48h", "warmup_144h"])].join(ref_lw.rename("Iref"), on="case")
        if len(wu_lw):
            dd = wu_lw["I_star_A"] - wu_lw["Iref"]
            budget.append(("Warm-up duration (48 h to 144 h vs 96 h)", float(dd.min()), float(dd.max()), "#a6761d"))

    pd.DataFrame([dict(factor=b[0], min_delta_I_A=b[1], max_delta_I_A=b[2], span_A=b[2] - b[1]) for b in budget]).to_csv(
        TABS / "table06_separated_uncertainty_budget.csv", index=False, float_format="%.3f"
    )
    yb = np.arange(len(budget))
    for i, (lbl, lo, hi, col) in enumerate(budget):
        ax.barh(i, hi - lo, left=lo, height=0.55, color=col, alpha=0.85)
    ax.axvline(0.0, color="black", lw=1.0)
    ax.set_yticks(yb)
    ax.set_yticklabels([b[0] for b in budget])
    ax.invert_yaxis()
    ax.set_xlabel("Bounded Permissible Current Sensitivity Range ΔI* (A)")
    ax.set_title("(b) Separated Physical, Numerical & Forecast Uncertainty Budget")

    fig.tight_layout()
    fig.savefig(FIGS / "fig08_sdg13_climate_stress_and_uncertainty_budget.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    for fn in (fig01_benchmark, fig02_multidepth, fig03_coverage_and_geotransfer, fig04_numerics,
               fig05_darmstadt, fig06_matched_ampacity, fig07_engineering, fig08_climate_and_uncertainty):
        fn()
        print(f"completed {fn.__name__}", flush=True)
