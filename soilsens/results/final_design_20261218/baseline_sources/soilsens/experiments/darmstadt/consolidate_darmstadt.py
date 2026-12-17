"""Consolidate all three Darmstadt experimental validation campaigns WITHOUT mixing experimental runs.

Preserves strict separation of:
  1. MF_III Configuration II (two energised MV150 trefoils, 6 sources):
     - Load: MF_III_CL_LOAD_II; Weather: MF_III_CL; Targets: sheath temperature + same-run near-cable VWC moisture (silt, sand, loam).
     - Modes: thermal_only, liquid, liquid_vapour (untuned, footprint-corrected), plus zero-parameter prescribed-measured-moisture diagnostic.
  2. MF_IV Configuration IV (single energised MV150 trefoil, 3 sources):
     - Load: MF_IV_CL_LOAD_IV; Weather: MF_IV_CL; Target: conductor temperature across silt, sand, loam, fluidized backfill (fbf).
  3. SF Configurations V (air-filled PVC duct) and VI (grouted PVC duct):
     - Loads: SF_V_VI_LOAD_V and SF_V_VI_LOAD_VI; Weather: SF_V_VI; Targets: conductor temperature and protection-pipe outer-wall temperature,
       decomposed into Stage 1 (internal rise given measured pipe T), Stage 2 (external pipe T given derived heat loss), Stage 3 (complete).

Output:
  - soilsens/results/darmstadt/darmstadt_all_configs_master.csv
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DAR_OUT = ROOT / "soilsens" / "results" / "darmstadt"
PROP_REC = ROOT / "proposal" / "results" / "darmstadt_reconstruction_2d" / "reconstruction_summary.csv"

rows = []

# 1. MF_III Config II (untuned footprint-corrected thermal_only / liquid / liquid_vapour from sensitivity + fp_base + prescribed)
sens = pd.read_csv(DAR_OUT / "mf_iii_sensitivity.csv")
fp_base = pd.read_csv(DAR_OUT / "mf_iii_summary_fp_base.csv")
presc = pd.read_csv(DAR_OUT / "mf_iii_summary_prescribed.csv")

# Base untuned thermal_only / liquid / liquid_vapour (tag == 'base' in sensitivity, plus fp_base and prescribed)
for src_df, variant_note in (
    (sens[sens.tag == "base"], "untuned published curves (before footprint correction)"),
    (fp_base, "untuned published curves (footprint area-corrected)"),
    (presc, "zero-free-parameter diagnostic: measured near-cable VWC prescribed within 10 cm"),
):
    for _, r in src_df.iterrows():
        rows.append(dict(
            experiment_id="MF_III_CL",
            configuration="Config II (two energised MV150 trefoils, 6 cables)",
            bedding_or_duct=str(r["bed"]),
            load_series_id="MF_III_CL_LOAD_II",
            weather_series_id="MF_III_CL",
            target_sensor_type="sheath_temperature_C (and near-cable VWC)",
            stage_or_mode=f"{r['mode']} [{r['tag']}]",
            subset="hours 24-648 (same-run evaluation)",
            n_obs=int(r["n_scored"]),
            MAE_C=float(r["sheath_MAE_C"]),
            RMSE_C=float(r["sheath_RMSE_C"]),
            signed_bias_C=float(r["sheath_bias_C"]),
            P90_abs_C=float(r["sheath_P90_abs_C"]),
            mean_measured_C=float(r["measured_sheath_mean_C"]),
            mean_model_C=float(r["model_sheath_mean_C"]),
            moisture_MAE=float(r["moisture_MAE"]),
            measured_drying_drop=float(r["measured_drying_drop"]),
            model_drying_drop=float(r["model_drying_drop"]),
            provenance_note=variant_note,
        ))

# 2. SF V/VI and MF_IV from reconstruction_summary.csv (strictly using each experiment's own load & weather)
rec = pd.read_csv(PROP_REC)
for _, r in rec.iterrows():
    run = str(r["run"])
    parts = [p.strip() for p in run.split("|")]
    stage = parts[0]
    cfg_part = parts[1]
    if cfg_part.startswith("SF V "):
         continue
    if cfg_part == "SF V":
        exp_id, cfg_desc, load_id, wx_id = "SF_V_VI", "Config V (MV150 trefoil in air-filled PVC duct)", "SF_V_VI_LOAD_V", "SF_V_VI"
        bed_duct = "air_duct_in_native_sand"
        if stage.startswith("stage1"):
            tgt = "conductor_temperature_C (given measured pipe wall T)"
        elif stage.startswith("stage2"):
            tgt = "protection_pipe_temperature_C (given derived cable heat)"
        else:
            tgt = "conductor_temperature_C" if "CONDUCTOR" in run else "protection_pipe_temperature_C"
    elif cfg_part == "SF VI":
        exp_id, cfg_desc, load_id, wx_id = "SF_V_VI", "Config VI (MV150 trefoil in grouted PVC duct)", "SF_V_VI_LOAD_VI", "SF_V_VI"
        bed_duct = "grouted_duct_in_native_sand"
        if stage.startswith("stage1"):
            tgt = "conductor_temperature_C (given measured pipe wall T)"
        elif stage.startswith("stage2"):
            tgt = "protection_pipe_temperature_C (given derived cable heat)"
        else:
            tgt = "conductor_temperature_C" if "CONDUCTOR" in run else "protection_pipe_temperature_C"
    elif cfg_part.startswith("MF_IV"):
        bed = cfg_part.split()[1]
        exp_id, cfg_desc, load_id, wx_id = "MF_IV_CL", "Config IV (single energised MV150 trefoil, 3 cables)", "MF_IV_CL_LOAD_IV", "MF_IV_CL"
        bed_duct = bed
        tgt = "conductor_temperature_C"
    else:
        continue
    detail = " | ".join(parts[2:])
    rows.append(dict(
        experiment_id=exp_id,
        configuration=cfg_desc,
        bedding_or_duct=bed_duct,
        load_series_id=load_id,
        weather_series_id=wx_id,
        target_sensor_type=tgt,
        stage_or_mode=f"{stage}: {detail}",
        subset=str(r["subset"]),
        n_obs=int(r["n"]),
        MAE_C=float(r["MAE_C"]),
        RMSE_C=float(r["RMSE_C"]),
        signed_bias_C=float(r["signed_bias_C"]),
        P90_abs_C=float(r["P90_abs_C"]),
        mean_measured_C=float(r["mean_meas_C"]),
        mean_model_C=float(r["mean_model_C"]),
        moisture_MAE=float("nan"),
        measured_drying_drop=float("nan"),
        model_drying_drop=float("nan"),
        provenance_note="2D transient thermal solver with experiment's own current & weather; scenario moisture (no VWC sensors in SF/MF_IV)",
    ))

df = pd.DataFrame(rows)
df.to_csv(DAR_OUT / "darmstadt_all_configs_master.csv", index=False, float_format="%.4f")
print(f"wrote {len(df)} strictly separated Darmstadt evaluation rows to {DAR_OUT / 'darmstadt_all_configs_master.csv'}")
