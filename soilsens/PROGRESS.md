# SoilSens progress and handoff (`soilsens/PROGRESS.md`)

Last updated 2026-12-17 00:40 IST. Repo: `C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting`, branch `main`. **Never push from an agent; the user runs `git push origin main`.**
Governing spec: `C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf`. Requirement-by-requirement status: [V4_TRACEABILITY.md](V4_TRACEABILITY.md). This file is written so another agent can resume without the chat.

## 0. Environment
- Windows, PowerShell (no heredocs, `;` not `&&`). Python 3.12 system install (torch, lightgbm, scikit-learn, scipy, pandas, pytest).
- For multi-line file edits use the editor tool or a small patch script in `soilsens/scripts/_scratch/` (many `patch_*.py` examples there). `python -c "<multi-line>"` fails in PowerShell.
- Large generated arrays are gitignored where noted (`soilsens/models/cache_purged/*.npz`; rebuild with `train_purged.py build`). `soilsens/models/cache/*.npz` and `data/phase3_processed_hourly/*.npy` (390 arrays) ARE tracked.

## 1. Dependencies for any experiment
- USCRN hourly arrays `data/phase3_processed_hourly/<STATION>_<YEAR>.npy` (22 cols).
- Cached forecast sets `soilsens/models/cache/{train,val,eval_all,eval_spell}.npz`, `scaler.pkl`; purged sets `soilsens/models/cache_purged/`.
- Checkpoints: `soilsens/models/gru_V1..V4.pt` (original), `models/multiseed/gru_V*_s2026000{1,2,3}.pt`, `models/lgbm/lgbm_V*.pkl`, `models/purged/` (purged GRU V1..V4 + LGBM V1..V4; V3/V4 GRU may still be training).
- Darmstadt data: `SoilSens_Ampacity_Dataset/` (beside `proposal/`), solver code `proposal/code/07_local_ground_model/`.
- Case lists: `soilsens/results/coupled/case_admissibility.csv`, `case_features.csv`, `case_strata.csv`.

## 2. Completed work and where its results are
| Item | Result files | Headline |
|---|---|---|
| Tests | `soilsens/tests`, `proposal/code/07_local_ground_model` | 91 passed at commit 8200b48; full run at the checkpoint: 100 passed (after fixing one regression: warm-up divergence now yields explicit status infeasible_prior_load_diverged); new files `test_hydro_tables.py` (12), `test_inference_matches_stored.py` (3), `test_numerics_fixes.py` (6) all pass individually. Re-run the full suite: `python -m pytest soilsens/tests proposal/code/07_local_ground_model -q`. |
| Hydraulic Newton stalls | `hydro.py` | Root cause: plateaus in the measured retention envelope gave dtheta/dpsi up to 5e6 (sand) and 1e8 (fbf) 1/m. Fix: isotonic min-slope (kappa 0.05) + C1 PCHIP + exact inverse + singular-Jacobian halving. |
| K x10 failure | `hydro.py`, `coupled.py` | NaN/-244 C temperature at a boundary cell from the explicit liquid-enthalpy coupling. Fix: `CoupledModel.step` rolls back and retries with 2,4,..64 coupled sub-steps and raises `CoupledInstability` on non-physical T. Retried run now `ok` (I* 549.2 A). |
| Cable footprint snapping | `cross_section_thermal_solver.py` (`FOOTPRINT_AREA_CORRECTION`), `CoupledModel(footprint_correction=True)` default | Mesh spread of I* fell from 5.9 to 1.9 A (refine 1–2) and 10.9 to 3.4 A (0.75–4). **The 2.9–4.0 A hydrothermal coupling effect persists on every mesh** (`coupling_effect_vs_mesh.csv`). Older results (`pilot`, `sens`, `mesh`, `base`, `base2`) were produced with the correction OFF and are kept as history. |
| LightGBM inference bug | `inference.py` | Served LGBM predictions were double-rescaled; fixed and regression-tested. Stored predictions were always correct. |
| Darmstadt MF_III config II | `results/darmstadt/mf_iii_summary_{base,base2,fp_base,prescribed,...}.csv`, `mf_iii_sensitivity.csv`, `hypothesis_grid.csv`, `hypothesis_summary.csv` | See section 4. |
| Matched pilot | `results/coupled/pilot_table.csv` (24/24 ok, 3 cases, footprint OFF) | GRUens_V3 mean abs error vs observed-future reference 0.9 A (coupled) / 0.7 A (thermal-only); persistence 2.3/1.6; fixed climatology 3.1/2.6. n=3, no significance claim. |
| Initial sensitivity | `results/coupled/sens_table.csv` (108/108 ok after the K x10 retry; footprint OFF) | I* ranges: background T +-2 C -7.8..+7.9 A; K x0.1/x10 -10.3..+3.5; initial moisture x0.8/x1.2 coupled -5.8..+2.2; k x0.85/x1.15 -3.8..+2.9; 6 dev residual trajectories -1.3..+2.6; prior load +-100 A within 1.1 A; dt 0. |
| Purged split | `results/forecast/purged/purged_audit.json` | 0 target windows cross a boundary; 39 train + 37 val issues removed; scaler unchanged. |
| Common-mask evaluation | `results/forecast/common_mask/eval_all_*.csv` | See section 3. |

## 3. Forecasting findings (eval_all, 17,999 issues, common mask)
- Temperature, all depths/leads, MAE C: persistence 1.076; LightGBM V1 0.714 / V3 0.718; GRU 3-seed ensembles V1 0.640, V2 0.630, V3 0.629, V4 0.632. GRU beats persistence and LightGBM.
- Moisture, MAE m3/m3: persistence **0.0104**; GRU V3 0.0127, V4 0.0116; LightGBM V4 0.0110; V1/V2 ~0.07 (no moisture information, trivially poor). **Moisture forecasting does not beat persistence**; V4 is roughly equal to persistence only at 5–10 cm, persistence is significantly better at 20–100 cm (paired CIs in `eval_all_paired_differences.csv`).
- Seed variability (SD of overall MAE): temperature 0.005–0.011 C, moisture 0.0001–0.0016.
- Ablation: rainfall V2 vs V1 gives a small temperature gain (0.640 to 0.630); current moisture V3 vs V2 adds nothing for temperature and is what makes moisture forecasts usable; moisture history V4 vs V3 improves moisture slightly (0.0135 to 0.0124). Paired CIs are in the CSV; **not yet summarised or stratified**.
- Purged LightGBM V1/V2 give virtually identical scores to the unpurged ones (0.0784/0.7139 vs 0.0784/0.7143). Purged GRU comparison pending (see section 5).

## 4. Darmstadt MF_III config II findings (sheath MAE, 24–648 h, n=3716)
Untuned base (footprint OFF): silt 9.7/9.7/9.85, sand 20.2/20.2/21.1, loam 28.7/28.7/29.1 C for thermal-only/liquid/liquid+vapour. V4's 11.86/21.48/30.23 come from code not in this repo and are not reproduced.
- One-at-a-time geometry/boundary/warm-up/mesh/dt changes move the MAE by at most ~3 C: **not the explanation**.
- Calibration-window (24–336 h) fits of ONE parameter per hypothesis, validated on 336–648 h (`hypothesis_summary.csv`): contact resistance 0.4 (silt) / 0.8 (sand) / 1.6 (loam, grid edge) K m/W; loss multiplier 1.2/1.5/1.5; dry-crust k multiplier 0.35/0.35/0.25. Validation MAE: silt 4.4 / 6.0 / 2.9, sand 12.9 / 10.7 / 17.1, loam 1.4 / 11.2 / 10.6 (contact / loss / crust). No parameter is consistent across beds or physically plausible for loam; sand error grows with time, so a constant parameter cannot capture it.
- **Prescribing the measured near-cable moisture** (zone within 10 cm, no free parameter, `mf_iii_summary_prescribed.csv`): sand 20.2 to 9.7 C (about half the deficit explained by near-cable drying), silt 9.8 (unchanged), loam 28.7 (unchanged).
- Bedding conductivity curves at theta 0.28 differ by only 24% between loam and silt (1.46 vs 1.92 W/mK) while measured sheath temperatures at 24 h differ by 25 K, so the loam/silt gap cannot come from the supplied curves. Open hypotheses: installed density/air gaps/contact, different cable-section loading, curve basis. **None tested with independent evidence.**
- Not done: MF_IV (conductor) and SF V/VI (pipe/bedding) with the new solver; literature check of cable internal construction/losses; dry-range hydraulic and vapour-formulation tests; MAE by quasi-steady subset; peak timing.

## 5. RUNNING / INTERRUPTED at 00:40 IST (all resumable)
1. **Purged GRU training** (`python -W ignore soilsens/scripts/train_purged.py gru`; log task-6391): V1, V2 done (`results/forecast/purged/purged_gru_summary.csv`), V3 in progress, V4 next; LightGBM purged V1–V4 done. Re-running the command skips finished variants.
2. **Expanded matched experiments** (`python -W ignore soilsens/experiments/coupled/run_matched.py --specs soilsens/results/coupled/specs_expanded.json --out soilsens/results/coupled/expanded --workers 5`; task-6559): 360 specs = 20 stratified cases (hot/dry/moist/rain/ordinary x 4) x 9 environments (fixed_reference, persistence, observed_future, GRUens_V1..V4, LGBM_V3, LGBM_V4) x {thermal_only, liquid_vapour}. Appends to `expanded.jsonl`; resumable (add `--retry-failed` to re-run failures). Uses footprint correction ON. Summarise with `summarize_matched.py soilsens/results/coupled/expanded` (needs a small adaptation: ids contain `mode:model`, parse with `id.split('|')`).
If these tasks died (check `expanded.jsonl` line count and `purged_gru_summary.csv`), just re-run the two commands.

## 6. Remaining work in priority order
1. After purged GRU finishes: `python soilsens/scripts/evaluate_common_mask.py eval_all` and `... eval_spell`; add purged ids (`GRUpurged_V*`, `LGBMpurged_V*`) to `forecasting/inference.py` (pattern exists for `GRUs_`), then put `GRUpurged_V3` into a second environment pass of the expanded experiment (specs generator `make_expanded_specs.py`).
2. Summarise expanded results: ranking of environments by |I* - I*_observed| per stratum, overestimation frequency (positive signed error = unsafe), worst case, V1–V4 contrasts (rain, current moisture, moisture history), coupled vs thermal-only; no significance claims below ~20 cases per stratum.
3. Forecast reporting still missing: station table, strata (hot season/dry/rain/nonfreezing), mean vs median event errors, cumulative metrics on the 716 identical events including purged and LightGBM, B2/C1/C3/RECON (code not in repo; retrieve `forecastlib.py` from the original workspace or `soil_review_package`/`ampacity_research` folders given by the user).
4. Leakage test for V1/V2 (no moisture-derived features), blocked-CV or at least documented fold policy, excluded-station transfer (optional).
5. Climate scenarios (`environment.apply_scenario`: +1/+2/+4 C, theta x0.8/x0.6, combined; rainfall/evaporation via `use_surface`, `e_pot_mm_h`), installation sensitivity (`installation.build_cfg2d` arrangements `single_ducted`, `single_direct`, `trefoil_direct`, `two_circuits`; burial 0.6/0.8/1.0; backfill FBF/sand_bed/silt_bed/loam_bed/native_sand; catalogue cable sizes), load-profile multiplier checks, conventional IEC 60287-style reference (optional). Write specs in the same format as `make_expanded_specs.py` and run through `run_matched.py` (it already accepts `kw` for any `assess_coupled` argument).
6. Uncertainty: scale residual-trajectory propagation to 100+ draws on a few cases (`run_matched.py` residual spec), empirical coverage of forecast intervals, ranking stability.
7. Darmstadt: MF_IV and SF configs with the new solver; test independent hypotheses (literature values for cable construction, dry-range K and vapour closure); never mix runs.
8. Consolidation: figures, tables, results report, reproduction instructions, limitations; update `V4_TRACEABILITY.md` after each milestone.

## 7. Deviations from V4 (summary; details in the traceability file)
Anchor-lead LightGBM (80 regressors/variant); single-layer GRU hidden 64 per Ch.15.3; development split is the fixed 2016–2017 validation set (no blocked folds); measured retention table with isotonic min-slope smoothing instead of a van Genuchten fit; balanced-background source; footprint-area correction; coupled sub-stepping; native hydraulics for USCRN cases are a Darmstadt-curve proxy; the V4 continuation bundle and its 55 tests are not in the repo, so V4's MF_III numbers are quoted not reproduced; B2/C1/C3/RECON per-event code absent; expanded experiments use station-month clusters not date clusters.

## 8. Limitations to keep stating
No experimental validation; moisture forecasts do not beat persistence; the observed-future run is a model reference, not a measured ampacity; unresolved search candidates are non-converged currents above 1.3 x I*; pilot/sensitivity n=3 cases; ~26% of events lack complete moisture and are excluded; no operational or certified rating, no capacity-gain claim.

## 9. Commands
- Tests: `python -m pytest soilsens/tests proposal/code/07_local_ground_model -q -p no:cacheprovider`
- Common-mask forecast eval: `python -W ignore soilsens/scripts/evaluate_common_mask.py eval_all`
- Darmstadt: `python soilsens/experiments/darmstadt/mf_iii_coupled.py --tag <name> [--modes thermal_only,liquid,liquid_vapour] [--prescribe-moisture] [--set KEY=VAL] [--no-footprint-corr]`; hypotheses `hypothesis_tests.py`; sensitivities `mf_iii_sensitivity.py`.
- Coupled runs/summaries: `run_matched.py`, `summarize_matched.py`, `summarize_sens.py`, `mesh_footprint_summary.py`.
- Purged forecasting: `train_purged.py build|audit|gru|lgbm`.
