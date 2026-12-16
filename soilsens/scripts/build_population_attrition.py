"""Build explicit population accounting and attrition tables across V4 forecasting & coupled assessment splits.

Documents:
1. Original 39-station USCRN archive (2012-2021) -> 1,907 relative heat-spell candidate episodes ->
   1,689 common original T20/T50 benchmark issues (973 dev 2012-2017, 716 val 2018-2021 across 38 stations, 99 date clusters) ->
   536 5-depth moisture-admissible coupled-assessment heat-spell issues ->
   20 stratified coupled-experiment issues (4 per stratum across dry, hot, moist, ordinary, rain).
2. Expanded 5-depth daily 08:00 forecasting dataset: historical unpurged vs strictly chronological purged splits
   (train 2012-2016, val 2017, eval_all 2018-2021, eval_spell 2018-2021) and per-depth valid target cell coverage.

Outputs:
  - soilsens/results/forecast/population_attrition.csv
  - soilsens/results/forecast/population_coverage_by_depth.csv
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from soilsens.src.data import loader as L  # noqa: E402

RES = ROOT / "soilsens" / "results" / "forecast"
CACHE = ROOT / "soilsens" / "models" / "cache"
PCACHE = ROOT / "soilsens" / "models" / "cache_purged"
DEPTHS = [5, 10, 20, 50, 100]

inv = L.load_issue_inventory()
inv["issue"] = pd.to_datetime(inv["issue"])
adm = pd.read_csv(ROOT / "soilsens" / "results" / "coupled" / "case_admissibility.csv")
adm["issue"] = pd.to_datetime(adm["issue"])
strata = pd.read_csv(ROOT / "soilsens" / "results" / "coupled" / "case_strata.csv")

common_mask = inv.init_ok & inv.past_ok & inv.out20_ok & inv.out50_ok
dev_all = inv[inv.split == "dev"]
val_all = inv[inv.split == "val"]
dev_com = inv[(inv.split == "dev") & common_mask]
val_com = inv[(inv.split == "val") & common_mask]

# Join val_com (716) with case_admissibility to break down exact reasons for coupled-assessment attrition
val_adm = val_com.merge(adm, on=["station", "issue"], how="left")
n_val_com_admissible = int(val_adm["admissible"].fillna(False).sum())
n_adm_total = int(adm["admissible"].sum())

rows = [
    dict(population="USCRN processed archive (2012-2021)", split="all_years", protocol="canonical_archive",
         n_issues_or_units=len(L.available_stations()), n_stations=len(L.available_stations()),
         attrition_from_prev=0, rule_or_reason="39 USCRN stations with 5-depth hourly ST/SM and precipitation arrays"),
    dict(population="Detected relative heat-spell episodes", split="dev+val (2012-2021)", protocol="original_spell_inventory",
         n_issues_or_units=len(inv), n_stations=int(inv.station.nunique()),
         attrition_from_prev=0, rule_or_reason="Warm anomaly episodes detected by station DOY 90th-percentile Tmax threshold"),
    dict(population="Candidate heat-spell issues (development)", split="dev (2012-2017)", protocol="original_spell_inventory",
         n_issues_or_units=len(dev_all), n_stations=int(dev_all.station.nunique()),
         attrition_from_prev=0, rule_or_reason="Candidate spell issues in 2012-2017 before T20/T50 completeness filter"),
    dict(population="Original benchmark development issues", split="dev (2012-2017)", protocol="original_T20_T50_benchmark",
         n_issues_or_units=len(dev_com), n_stations=int(dev_com.station.nunique()),
         attrition_from_prev=len(dev_all) - len(dev_com),
         rule_or_reason="Requires init_ok & past_ok & out20_ok & out50_ok (valid issue, history, and >=90% 1-72 h T20/T50)"),
    dict(population="Candidate heat-spell issues (validation)", split="val (2018-2021)", protocol="original_spell_inventory",
         n_issues_or_units=len(val_all), n_stations=int(val_all.station.nunique()),
         attrition_from_prev=0, rule_or_reason="Candidate spell issues in 2018-2021 before T20/T50 completeness filter"),
    dict(population="Original benchmark validation issues", split="val (2018-2021)", protocol="original_T20_T50_benchmark",
         n_issues_or_units=len(val_com), n_stations=int(val_com.station.nunique()),
         attrition_from_prev=len(val_all) - len(val_com),
         rule_or_reason="Identical 716-event benchmark (99 date clusters, 38 stations; 1 station has 0 qualifying 2018-2021 spells)"),
    dict(population="5-depth moisture-admissible val spell issues (from 727 val candidates)", split="val (2018-2021)", protocol="coupled_assessment_pool",
         n_issues_or_units=n_adm_total, n_stations=int(adm[adm.admissible].station.nunique()),
         attrition_from_prev=len(adm) - n_adm_total,
         rule_or_reason="Requires finite positive 5-depth ST and SM across 96 h warm-up (causal ffill <=24 h) and 72 h window"),
    dict(population="Intersection of 716 benchmark & 5-depth moisture-admissible pool", split="val (2018-2021)", protocol="coupled_assessment_pool",
         n_issues_or_units=n_val_com_admissible, n_stations=int(val_adm[val_adm["admissible"].fillna(False)].station.nunique()),
         attrition_from_prev=len(val_com) - n_val_com_admissible,
         rule_or_reason="Excluded benchmark spells lack valid moisture at >=1 of the 5 depths (5/10/20/50/100 cm) over [-96,+72] h"),
    dict(population="Stratified matched coupled-experiment sample", split="val (2018-2021)", protocol="coupled_matched_experiments",
         n_issues_or_units=len(strata), n_stations=int(strata.station.nunique()),
         attrition_from_prev=n_adm_total - len(strata),
         rule_or_reason="Predefined seed-42 draw: 4 cases x 5 strata (rain>=10mm, hot p75, dry p25, moist p75, ordinary), distinct stations first"),
]

cov_rows = []
for proto, cdir in (("unpurged_historical", CACHE), ("purged_corrected", PCACHE)):
    for split_name, years in (("train", "2012-2016"), ("val", "2017"), ("eval_all", "2018-2021 daily 08:00"), ("eval_spell", "2018-2021 spell candidates")):
        f = cdir / f"{split_name}.npz"
        if not f.exists():
            continue
        d = np.load(f, allow_pickle=True)
        n_iss = len(d["yT"])
        n_st = int(len(np.unique(d["station"])))
        mT, mM = d["mT"], d["mM"]
        sm0_ok = np.isfinite(d["SM0_persist"])[:, None, :] if "SM0_persist" in d.files else np.ones_like(mM, dtype=bool)
        mM_com = mM & sm0_ok
        diff_prev = 0
        if proto == "purged_corrected":
            d_orig = np.load(CACHE / f"{split_name}.npz", allow_pickle=True)
            diff_prev = len(d_orig["yT"]) - n_iss
        rows.append(dict(
            population=f"Expanded 5-depth dataset: {split_name}",
            split=years,
            protocol=proto,
            n_issues_or_units=n_iss,
            n_stations=n_st,
            attrition_from_prev=diff_prev,
            rule_or_reason=(f"Purged {diff_prev} boundary-crossing issues whose +1..+72 h targets crossed split cutoff; "
                            f"valid T cells={mT.mean()*100:.1f}%, valid M cells={mM.mean()*100:.1f}% (with persistence ref={mM_com.mean()*100:.1f}%)"
                            if proto == "purged_corrected" else
                            f"Daily 08:00 issues (stride 2 on train, 1 on val/eval); valid T cells={mT.mean()*100:.1f}%, valid M cells={mM.mean()*100:.1f}%"),
        ))
        for di, dep in enumerate(DEPTHS):
            cov_rows.append(dict(
                protocol=proto, split=split_name, years=years, depth_cm=dep, n_issues=n_iss,
                issues_with_any_valid_T=int((mT[:, :, di].sum(1) > 0).sum()),
                issues_with_full72_valid_T=int((mT[:, :, di].sum(1) == 72).sum()),
                cell_share_valid_T=float(mT[:, :, di].mean()),
                issues_with_any_valid_M=int((mM[:, :, di].sum(1) > 0).sum()),
                issues_with_full72_valid_M=int((mM[:, :, di].sum(1) == 72).sum()),
                cell_share_valid_M=float(mM[:, :, di].mean()),
                cell_share_valid_M_common_persist=float(mM_com[:, :, di].mean()),
            ))

df_att = pd.DataFrame(rows)
df_cov = pd.DataFrame(cov_rows)
df_att.to_csv(RES / "population_attrition.csv", index=False)
df_cov.to_csv(RES / "population_coverage_by_depth.csv", index=False, float_format="%.5f")
print(df_att[["population", "protocol", "n_issues_or_units", "n_stations", "attrition_from_prev"]].to_string(index=False))
