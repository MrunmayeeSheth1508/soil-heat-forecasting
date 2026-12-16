# SoilSens progress and handoff (`soilsens/PROGRESS.md`)

Last updated 2026-12-17 01:22 IST. Repo: `C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting`, branch `main`. **Never push from an agent; the user runs `git push origin main`.**
Governing spec: `C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf`. Requirement-by-requirement status: [V4_TRACEABILITY.md](V4_TRACEABILITY.md). This file is written so another agent can resume without the chat.

## 0. Environment
- Windows, PowerShell (no heredocs, `;` not `&&`). Python 3.12 system install (torch, lightgbm, scikit-learn, scipy, pandas, pytest).
- For multi-line file edits use the editor tool or a small patch script in `soilsens/scripts/_scratch/`. `python -c "<multi-line>"` fails in PowerShell.
- Large generated arrays are gitignored where noted (`soilsens/models/cache_purged/*.npz`; rebuild with `train_purged.py build`). `soilsens/models/cache/*.npz` and `data/phase3_processed_hourly/*.npy` (390 arrays) ARE tracked.

## 1. Dependencies for any experiment
- USCRN hourly arrays `data/phase3_processed_hourly/<STATION>_<YEAR>.npy` (22 cols).
- Cached forecast sets `soilsens/models/cache/{train,val,eval_all,eval_spell}.npz`, `scaler.pkl`; purged sets `soilsens/models/cache_purged/`.
- Checkpoints: `soilsens/models/gru_V1..V4.pt` (original), `models/multiseed/gru_V*_s2026000{1,2,3}.pt`, `models/lgbm/lgbm_V*.pkl`, `models/purged/` (purged `gru_V1..V4.pt` + `lgbm_V1..V4.pkl`, ALL complete; `lgbm_V3_geoholdout33.pkl` complete).
- Inference ids (`soilsens/src/forecasting/inference.py`): `GRUp_V1..V4`, `LGBMp_V1..V4` (`purged_corrected`), `GRU_V1..V4`, `GRUens_V1..V4`, `LGBM_V1..V4` (`unpurged_historical`), plus `+PM` suffix on any learned model (e.g., `GRUp_V3+PM`) for learned T + causal persistence moisture.
- Darmstadt data: `SoilSens_Ampacity_Dataset/` (beside `proposal/`), solver code `proposal/code/07_local_ground_model/`.
- Case lists: `soilsens/results/coupled/case_admissibility.csv`, `case_features.csv`, `case_strata.csv`.

## 2. Completed work and where its results are
| Item | Result files | Headline |
|---|---|---|
| Tests | `soilsens/tests`, `proposal/code/07_local_ground_model` | 100 passed at `c4ac6e7`; `test_forecast_data.py` expanded with V3/V4 prefix parity, LGBM V1/V2 SM invariance, purged audit, empty-target exclusion, and `+PM` hybrid tests (13/13 passed). Re-run full suite: `python -m pytest soilsens/tests proposal/code/07_local_ground_model -q -p no:cacheprovider`. |
| Purged GRU & LGBM retraining | `models/purged/{gru_V1..V4.pt, lgbm_V1..V4.pkl}`, `results/forecast/purged/purged_gru_summary.csv` | ALL 4 purged GRUs finished early-stopping cleanly before the 60-epoch cap (V1 ep37/45 val 1.217; V2 ep41/49 val 1.184; V3 ep41/49 val 0.791; V4 ep36/44 val 0.792) and all 4 purged LGBMs finished. |
| Population attrition & coverage | `results/forecast/population_attrition.csv`, `population_coverage_by_depth.csv` | Explicitly documents 39 stations -> 1,907 spells -> 973 dev / 716 val (38 stn, 99 clusters) -> 536 5-depth moisture-admissible spells (534 in 716 intersection) -> 20 stratified cases; and unpurged vs purged 5-depth counts. |
| Common-mask forecast eval (33 models) | `results/forecast/common_mask/eval_{all,spell}_*.csv` | Includes all purged GRUs/LGBMs, station-level CSVs (`eval_*_by_station.csv`), and stepwise V1->V2->V3->V4 contrasts (`_paired_differences.csv`). |
| Original 716-event benchmark hierarchy | `results/forecast/identical_event_{vs_baselines,cumulative_24_48_72,stepwise_ablations,strata,by_station}.csv` | Compares purged GRUp/LGBMp and historical GRUs/LGBMs against B1, B2, C1, C2, C3, and diagnostic oracle RECON on identical 716 events (99 date clusters). `scripts/08_forecast_benchmark/55_forecast_verification.py` re-executed: ALL PASS. |
| Empirical forecast interval coverage | `results/forecast/uncertainty/interval_coverage_{overall,by_depth,by_lead_window}.csv` | Residual quantiles (50/80/90%) calibrated strictly on purged 2017 `val` and evaluated out-of-sample on 2018–2021 `eval_all` and `eval_spell` for `persistence`, `GRUp_V1..V4`, `GRUp_V3+PM`, `LGBMp_V1..V4`. |
| Hydraulic & numerical fixes | `hydro.py`, `coupled.py`, `cross_section_thermal_solver.py` | Isotonic retention min-slope ($\kappa=0.05$) + C1 PCHIP; coupled sub-stepping rollback (`K x10` ok at 549.2 A); `FOOTPRINT_AREA_CORRECTION` reduces mesh spread `5.9->1.9 A` (`refine 1-2`); 2.9–4.0 A hydrothermal coupling effect persists on all meshes (`coupling_effect_vs_mesh.csv`). |
| Darmstadt consolidation (MF_III, MF_IV, SF V/VI) | `results/darmstadt/darmstadt_all_configs_master.csv` (+ `mf_iii_*.csv`, `hypothesis_*.csv`) | Strictly separates MF_III Config II (6 cables, sheath+VWC), MF_IV (single trefoil, conductor), and SF V/VI (air/grout duct, conductor+pipe) without mixing runs. Prescribing measured near-cable VWC within 10 cm halves MF_III sand sheath MAE (`20.19->9.69 C`); silt (`9.82 C`) and loam (`28.69 C`) unchanged. |
| Analytical steady-state reference | `results/coupled/iec_steady_reference_comparison.csv`, `experiments/coupled/iec_steady_reference.py` | 130 analytical Kennelly / IEC 60287-style steady-state rows across cable sizes, depths, backfills, single_direct vs single_ducted (explicitly labelled non-certified reference). |
| Matched pilot & sensitivity | `results/coupled/pilot_table.csv` (24/24 ok), `sens_table.csv` (108/108 ok) | Baseline footprint-OFF runs retained as history; `specs_phase45.json` ready (332 specs) to run Priority 2.2/3/4/5 after expanded suites finish. |

## 3. Latest Priority 1 Forecasting Results (`purged_corrected` vs historical & persistence)
- **Common-mask `eval_all` (17,999 issues, pooled 5 depths, leads 1–72 h):**
  - *Temperature MAE (°C):* persistence `1.0761`; `LGBMp V1..V4` `0.7106–0.7175`; `GRUp V1..V4` `0.6451, 0.6339, 0.6330, 0.6443` (vs 3-seed historical ens `0.6401, 0.6295, 0.6293, 0.6318`).
  - *Moisture MAE ($\text{m}^3/\text{m}^3$, common persistence mask):* **persistence `0.0104` beats all learned models overall**: `LGBMp_V4 0.0110`, `GRUp_V4 0.0126`, `LGBMp_V3 0.0120`, `GRUp_V3 0.0132`, while V1/V2 (~`0.074–0.078`) cannot track un-conditioned moisture.
- **Identical 716-event benchmark (T20 / T50, mean & [median] MAE °C):**
  - *20 cm:* `C1 1.497`, `C3 1.471`, `C2 0.941 [0.673]`, `B2 0.865 [0.708]`, `B1 0.860 [0.740]`, `LGBMp_V3 0.632 [0.525]`, `GRUp_V1 0.606 [0.496]`, `GRUp_V2 0.611 [0.510]`, `GRUp_V3 0.579 [0.456]`, `GRUp_V4 0.587 [0.467]`; non-operational oracle `RECON 0.389 [0.262]`. `GRUp_V3` beats `C2` by `+0.362 °C` (`95% CI [0.295, 0.439]`).
  - *50 cm:* `C2 0.433 [0.316]`, `B1 0.395 [0.274]`, `LGBMp_V3 0.303 [0.219]`, `GRUp_V3 0.295 [0.186]` (`+0.100 °C` over B1, `95% CI [0.071, 0.130]`; matches oracle `RECON 0.295`).
  - *Stepwise ablations (purged GRU on 716 events):* at 20 cm, `V1->V2` (`-0.005 °C`, NS), `V2->V3` (`+0.032 °C`, `[0.011, 0.049]`), `V3->V4` (`-0.008 °C`, NS). On `eval_all` all-depths, rainfall `V1->V2` improves T at 10–100 cm while adding moisture history (`V4 vs V3`) slightly hurts shallow 5/10 cm T (`-0.033 / -0.019 °C`).
- **Out-of-sample Empirical Coverage (`eval_all`, calibrated on purged 2017 `val`):**
  - `GRUp_V3+PM` achieves `49.1% / 78.5% / 88.4%` for temperature (50/80/90% nominal; mean 90% width `2.65 °C` vs `3.83 °C` persistence) and `55.9% / 82.4% / 91.1%` for persistence moisture (`0.0527` 90% width). Slightly under-covered (~`1–2 pp`) on heat-spell subset `eval_spell` (`78.5%` / `88.4%` -> let's see `eval_spell` CSV for exact numbers).

## 4. Darmstadt Findings (Summary)
Untuned `MF_III` base2 `liquid_vapour` sheath MAEs (h 24–648): silt `9.85`, sand `21.12`, loam `29.06 °C`. Prescribing measured near-cable VWC (`<10 cm`, zero free parameters) cuts sand sheath MAE `20.19 -> 9.69 °C` (`mf_iii_summary_prescribed.csv`) while silt/loam stay `9.82 / 28.69 °C`. Consolidated independent campaigns in `darmstadt_all_configs_master.csv` also retain `SF V/VI` (pipe & conductor) and `MF_IV` (conductor across FBF/silt/sand/loam). No experimental validation is claimed.

## 5. RUNNING IN BACKGROUND at 01:22 IST (all resumable)
1. **6-station held-out geographic transfer** (`python -W ignore soilsens/scripts/run_geographic_transfer.py`; `task-6772`): 33-station LGBM_V3 done (`135.5 s`), 33-station GRU_V3 training at epoch 21/45 (will save `models/purged/gru_V3_geoholdout33.pt` and `results/forecast/geographic_transfer/geo_transfer_*.csv`).
2. **Expanded matched experiments Pass 1 (historical checkpoints)** (`python -W ignore soilsens/experiments/coupled/run_matched.py --specs soilsens/results/coupled/specs_expanded.json --out soilsens/results/coupled/expanded --workers 5`; `task-6559`): 203/360 written to `expanded.jsonl` (note: 4 `TX_Port_Aransas_32_NNE` and 2 `NE_Lincoln_8_ENE` runs hit `CoupledInstability` in `liquid_vapour`; inspect after completion).
3. **Expanded matched experiments Pass 2 (purged checkpoints + `+PM` controls)** (`python -W ignore soilsens/experiments/coupled/run_matched.py --specs soilsens/results/coupled/specs_expanded2.json --out soilsens/results/coupled/expanded2 --workers 5`; `task-6624`): 139/320 written to `expanded2.jsonl`.

## 6. Remaining work in priority order
1. After `task-6559`, `task-6624`, `task-6772` finish:
   - Run `python soilsens/experiments/coupled/summarize_expanded.py` (compares purged vs historical, `GRUp_V3` vs `GRUp_V3+PM`, V1–V4 ablations, and `liquid_vapour` vs `thermal_only`).
   - Run `specs_phase45.json` (`python -W ignore soilsens/experiments/coupled/run_matched.py --specs soilsens/results/coupled/specs_phase45.json --out soilsens/results/coupled/phase45 --workers 5` — extend `run_matched.py` slightly to pass `pre_h` and `shape_fn` from `spec["shape"]` cleanly before launching!) then run `summarize_phase45.py`.
2. Run `python soilsens/scripts/generate_figures_and_tables.py` to produce the 8 publication figures (`results/figures/`) and 6 consolidated tables (`results/tables/`).
3. Write `soilsens/RESULTS_REPORT.md` answering all 9 research questions from V4 Priority 6 with literature matrix and reproduction instructions; run full pytest suite; commit locally (do not push).

## 7. Deviations from V4 & Limitations (must keep stating)
Anchor-lead LightGBM (80 regressors/variant); single-layer GRU hidden 64 per Ch.15.3; development split uses fixed 2016–2017 validation split; measured retention table with isotonic min-slope smoothing ($\kappa=0.05$); balanced-background source; footprint-area correction (`FOOTPRINT_AREA_CORRECTION=True`); coupled sub-stepping; native hydraulics for USCRN are a Darmstadt proxy; V4 continuation zip not in repo. No experimental validation claimed; moisture forecasts do not beat persistence overall; observed-future runs are model references, not measured ampacity; ~26% of candidate heat-spell events lack complete 5-depth moisture; no operational or utility-certified rating claim.

## 8. Commands
- Full tests: `python -m pytest soilsens/tests proposal/code/07_local_ground_model -q -p no:cacheprovider`
- Common-mask eval: `python -W ignore soilsens/scripts/evaluate_common_mask.py eval_all` (and `eval_spell`)
- Benchmark & coverage: `python -W ignore soilsens/scripts/evaluate_vs_baselines.py`; `python -W ignore soilsens/scripts/evaluate_interval_coverage.py`
- Resumable coupled runner: `python -W ignore soilsens/experiments/coupled/run_matched.py --specs <json> --out <prefix> --workers 5`
