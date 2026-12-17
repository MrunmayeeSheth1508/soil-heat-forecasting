# Final design consolidation status

The consolidated production solver/API passes 233 tests. The final adoption stage status is **complete**. See [final design and results](results/final_design_20261218/FINAL_DESIGN_RESULTS.md), [exact recommended settings](results/final_design_20261218/RECOMMENDED_CONFIGURATIONS.json), [adoption register](results/final_design_20261218/DESIGN_ADOPTION_REGISTER.csv), [current V4 traceability](results/final_design_20261218/FINAL_V4_TRACEABILITY.csv), [reproducibility](results/final_design_20261218/REPRODUCE_FINAL.md) and [API/UI handover](results/final_design_20261218/API_UI_HANDOVER.md).

Pointwise evaporation and actual top-cell materials are integrated in production, native moisture uses the declared warm-up start, waveforms and full-horizon search verification remain applied, and forecast checkpoints/features/training are unchanged. Earlier sources/results remain separately versioned, including the 45-request screening campaign and 32 replays. Silt/loam accuracy, station-specific native materials, atmospheric demand, wetting-front convergence and full V4/field validation remain unresolved scope. UI remains unchanged; main is not merged.

---

# Final production adoption verified; targeted revalidation in progress

The final production gate passes **233 tests**, including the original thermal-solver tests. The pointwise evaporation law, actual top-cell material routing, declared native-moisture start, applied waveforms, explicit verification timestep and versioned research profiles are integrated. [Recommended configurations](results/final_design_20261218/RECOMMENDED_CONFIGURATIONS.json), [adoption register](results/final_design_20261218/DESIGN_ADOPTION_REGISTER.csv), and [historical evidence impact](results/final_design_20261218/EVIDENCE_IMPACT_REGISTER.csv) distinguish adoption from unresolved accuracy.

The completed baseline is45requests/36successful ratings/9explicit wet-property refusals, with32retrospective replays. No workers remain in that campaign. New full-duration production revalidation uses separate source-bound journals; previous checkpoints are preserved. Forecast data/features/training are unchanged; no retraining is required. Sand-specific coefficients remain scoped to the characterized study, and UI is unchanged. Final research completion is not claimed while targeted reruns remain open.

---

# Final production adoption verified; targeted revalidation in progress

The final production gate passes **231 tests**, including the original thermal-solver tests. The pointwise evaporation law, actual top-cell material routing, declared native-moisture start, applied waveforms, explicit verification timestep and versioned research profiles are integrated. [Recommended configurations](results/final_design_20261218/RECOMMENDED_CONFIGURATIONS.json), [adoption register](results/final_design_20261218/DESIGN_ADOPTION_REGISTER.csv), and [historical evidence impact](results/final_design_20261218/EVIDENCE_IMPACT_REGISTER.csv) distinguish adoption from unresolved accuracy.

The completed baseline is45requests/36successful ratings/9explicit wet-property refusals, with32retrospective replays. No workers remain in that campaign. New full-duration production revalidation uses separate source-bound journals; previous checkpoints are preserved. Forecast data/features/training are unchanged; no retraining is required. Sand-specific coefficients remain scoped to the characterized study, and UI is unchanged. Final research completion is not claimed while targeted reruns remain open.

---

# Final production adoption verified; targeted revalidation in progress

The final production gate passes **230 tests**, including the original thermal-solver tests. The pointwise evaporation law, actual top-cell material routing, declared native-moisture start, applied waveforms, explicit verification timestep and versioned research profiles are integrated. [Recommended configurations](results/final_design_20261218/RECOMMENDED_CONFIGURATIONS.json), [adoption register](results/final_design_20261218/DESIGN_ADOPTION_REGISTER.csv), and [historical evidence impact](results/final_design_20261218/EVIDENCE_IMPACT_REGISTER.csv) distinguish adoption from unresolved accuracy.

The completed baseline is45requests/36successful ratings/9explicit wet-property refusals, with32retrospective replays. No workers remain in that campaign. New full-duration production revalidation uses separate source-bound journals; previous checkpoints are preserved. Forecast data/features/training are unchanged; no retraining is required. Sand-specific coefficients remain scoped to the characterized study, and UI is unchanged. Final research completion is not claimed while targeted reruns remain open.

---

# Final design consolidation in progress

The completed baseline contains45processed ampacity requests,36successful ratings,9explicit refusals and32retrospective replays. The223-test baseline is frozen. Research completion now requires the additional [design adoption and targeted revalidation stage](results/final_design_20261218/PLAN_AND_GATES.md), with the [adoption register](results/final_design_20261218/DESIGN_ADOPTION_REGISTER.csv). Pointwise evaporation promotion is pending; UI remains untouched.

---

# Verified waveform correction and engineering follow-up

The full suite passes 223 tests. See [Priority0–5 current status](results/framework_20261217/PRIORITY_STATUS_CURRENT.md), [current V4 evidence register](results/framework_20261217/consolidated/V4_Current_Requirement_Register.md) and FOLLOWUP_EXECUTION_CHECKPOINT.json. Fixed-waveform execution is corrected; the live constant-load population retains exact source-bound service bytes. The 45 ampacity assessments continue with five bounded workers. Historical entries below remain preserved.

---

# Completed frozen population queue

See results/framework_20261217/consolidated/POPULATION_FINISHED.md for actual successes, refusals and retrospective rating replays. Earlier active statuses below are historical.

# Verified waveform correction and engineering follow-up

The full suite passes 223 tests. See [Priority0–5 current status](results/framework_20261217/PRIORITY_STATUS_CURRENT.md), [current V4 evidence register](results/framework_20261217/consolidated/V4_Current_Requirement_Register.md) and FOLLOWUP_EXECUTION_CHECKPOINT.json. Fixed-waveform execution is corrected; the live constant-load population retains exact source-bound service bytes. The 45 ampacity assessments continue with five bounded workers. Historical entries below remain preserved.

---

# Verified waveform correction and engineering follow-up

The full suite passes 220 tests. See [Priority0–5 current status](results/framework_20261217/PRIORITY_STATUS_CURRENT.md), [current V4 evidence register](results/framework_20261217/consolidated/V4_Current_Requirement_Register.md) and FOLLOWUP_EXECUTION_CHECKPOINT.json. Fixed-waveform execution is corrected; the live constant-load population retains exact source-bound service bytes. The 45 ampacity assessments continue with five bounded workers. Historical entries below remain preserved.

---

# Verified engineering follow-up

See [Priority0–5 current status](results/framework_20261217/PRIORITY_STATUS_CURRENT.md) and FOLLOWUP_EXECUTION_CHECKPOINT.json.214full-suite tests plus2new replay-lock tests pass.126fixed assessments processed;45ampacity queue continues with5bounded workers. Historical entries below remain preserved.

---

# Current primary engineering execution

See [MAIN_QUEUES_CURRENT.md](results/framework_20261217/MAIN_QUEUES_CURRENT.md).126fixed assessments processed;45rating queue active with3workers. First9ratings verified. Numerical/source and experimental caveats remain explicit. Earlier entries below are historical.

---

# Active verified follow-up

211tests pass. See [FOLLOWUP_CURRENT.md](results/framework_20261217/FOLLOWUP_CURRENT.md):45rating queue active, matched fixed-load evidence, completed isolated mask/age study, surface-flux diagnosis and full-period alternatives running. Earlier checkpoint states below are historical.

---

# Verified corruption redo and Priority0–5 status

The remaining corrupted state/trajectory pair has been quarantined and the complete affected case rerun from fresh initialization. Peak difference0.0C. Post-redo integrity checks report no remaining corruption in checked operational files;22model hashes match. See [Priority status](results/framework_20261217/PRIORITY_STATUS.md) and interruption_redo receipts. Expanded engineering remains active; this is not completion of all priorities.

---

# Current complete-framework continuation

See [CURRENT_STATE.md](results/framework_20261217/CURRENT_STATE.md) and [current results](results/framework_20261217/consolidated/RESULTS_CURRENT.md).207tests plus9durability/restart checks pass. Forecast replications and blocked/geographic studies are complete; expanded engineering and surface controls remain in progress. Historical statuses below are preserved.

---

# Current framework continuation

See [framework checkpoint](results/framework_20261217/CHECKPOINT.md).204 tests pass;12 purged GRU replications and new matched forecast evaluation are saved. Material-specific physics, historical results and initialization distinctions remain explicit. Rainfall mesh controls are active; broader engineering and temporal/geographic evaluation continue. Earlier statuses below are historical.

---

# Latest comprehensive checkpoint

See [LATEST_CHECKPOINT.md](results/darmstadt/continuation_20261217/LATEST_CHECKPOINT.md) and CHECKPOINT_ACTIVE_RUNS.json for current completed/partial runs and exact resume points. Installed solver/assessment code passes189 tests, with6 strengthened restart checks. Draft profiles/surface-grid changes are not yet implemented. All historical evidence is preserved; main is unchanged.

---

# Verified resumed engineering checkpoint

See [ENGINEERING_CHECKPOINT.md](results/darmstadt/continuation_20261217/ENGINEERING_CHECKPOINT.md) and matched_evaluation for completed angular/integral forecast, ampacity and field-transfer results. **189-test suite passes**, with strengthened nonzero-surface restart verification. Remaining controls are active; completed cases were not rerun. Earlier entries are historical. Main is unchanged.

---

# Active resumed implementation checkpoint

**189 tests pass.** Battery recovery and per-candidate engineering persistence are verified. See [RESUME_CURRENT.md](results/darmstadt/continuation_20261217/RESUME_CURRENT.md). Completed cases are skipped; remaining physical, fine-convergence and engineering jobs are active. Earlier pause/status entries below are historical. Main is unchanged.

---

# Battery pause checkpoint

All experiment queues/workers stopped at the user request. **182 tests pass.** Resume from [RESUME_AFTER_BATTERY.md](results/darmstadt/continuation_20261217/RESUME_AFTER_BATTERY.md), RESUME_QUEUE.json and BATTERY_PAUSE_MANIFEST.json. Saved physical states have recorded SHA256/time; completed cases must be skipped. Unpersisted in-memory engineering searches may require rebuilding only their unfinished case. Do not restart all experiments. Earlier active-status entries below are historical.

---

# Active continuation — runner corrections and angular transfer

See [CONTINUATION_STATUS.md](results/darmstadt/continuation_20261217/CONTINUATION_STATUS.md) for the current active stage. Persistence-versus-GRU input selection and purged residual propagation are corrected and regression-tested. Earlier persistence comparison rows from corrected_engineering.py are invalidated as labelled: both used GRUp_V3 future fields. Full EVU/PV angular/integral conductor transfers are complete; convergence, prehistory and integrated engineering batches remain active. The complete updated numerical suite passes 182 tests. Earlier statuses below are historical checkpoints.

---

# Current implementation checkpoint - 17 December 2026

The current numerical suite passes **177 tests**. Complete electrical MF III sand results reach sheath MAE **4.5190 C / 78.2351% drying recovery** with angular cable layers and harmonic mobility; the independently verified integral mobility gives **6.7089 C / 68.1400%**, or **8.6024 C / 77.5204%** with measured rain and the declared Ra25 evaporation-demand scenario. Complete SF thermal-only angular reconstructions improve conductor MAE to **7.8509 C (V)** and **5.5434 C (VI)**. These are conditional model assessments, not field validation.

The latest detailed status and limitations are in [CHECKPOINT_CURRENT.md](results/darmstadt/correction_20261217/CHECKPOINT_CURRENT.md). Earlier entries below are preserved historical checkpoints. All experiment processes have completed. The retrospective reference pair is also saved separately and is not a causal forecast. No merge into main has been made.

---

# Historical physical investigation status

## Completed Darmstadt mechanism investigation — 17 December 2026

All declared calculations have finished or recorded their numerical refusal; no investigation process remains active. The final [investigation report](results/darmstadt/resumed_20261217/final_report/Darmstadt_Investigation_Report.md), [hypothesis register](results/darmstadt/resumed_20261217/final_report/Darmstadt_Hypothesis_Register.csv) and reproducibility instructions in `results/darmstadt/resumed_20261217/REPRODUCE.md` supersede the provisional checkpoint statuses below. Historical numerical values and invalidations remain preserved.

The current complete numerical suite passes **151 tests**. All **501 historical result files** remain byte-for-byte unchanged. Source references, exact executed versions, configs, accepted states, diagnostics, failures and separate score windows accompany the final verification record. Current conservative formulation: `conservative_phase_enthalpy_v5_owned_materials`; no fitted contact, global heat factor, clay fraction or conductivity multiplier is adopted as a physical default.

Completed: four complete SF V/VI scenarios (joint conductor/pipe targets, 1224 h); all 12 supplied MF IV CL/EVU/PV bed/record combinations; three-bed MF III through 840 h with closed water boundaries and separate rain-only/Epot=0 sensitivities; eleven common-temperature hydraulic controls; full 2 mm sand continuation; frozen independent contact evaluation; measured-K holdout; and the predeclared Cass/Saito transfer tests. The failed coarse Cass electrical run and failed balanced coupled continuation remain failures, not successful full-record evaluations.

The two problems remain separate and interacting. Small electrical/current-processing errors do not explain the heat deficit; the contact calibration does not transfer reliably. At measured sheath, beta=4 sand drying is 0.01547 (4 mm) / 0.01799 (2 mm), versus measured 0.10899. The literature-shaped central Cass scenario gives 0.08065 with measured sheath and evolving soil temperature, and 0.11054 with the unmeasured locked full soil-temperature field. Under electrical heating, its matched 4 mm 0–648 h drying is only 0.01699 versus 0.01031 default; full-record sheath MAE remains 18.286 C versus 21.141 C default. These are mechanism/evaluation results, not field validation or an identified clay/contact parameter.

The default full-record three-bed MF III sheath MAE is 21.145/11.362/29.886 C (6 mm); 24–648 h drying and subsequent rain/rewetting scores are preserved separately. Rain-only uses declared Epot=0 and incoming rain temperature=air, not a measured atmospheric energy balance. The balanced coupled case fails at 598.5 h near its assumed dry endpoint with a local maintained sink. The 6 mm Cass electrical case fails at 175 h for nonpositive footprint resistance; the same physics completes at 4 mm with the guard unchanged. No score from a failed/truncated run is promoted to complete evaluation.

The user authorised checkpoint pushes **only to `codex/physics-audit-corrections`**, with no merge into main. This supersedes earlier manual-push restrictions in historical text. Checkpoints so far include `323a1e0`, `61c75ec`, `ed868c5` and `c7ff160`; the final receipt records the final commit/push. No operational rating or field validation is claimed.


---

# Preserved prior progress and checkpoint history

# SoilSens progress and handoff (`soilsens/PROGRESS.md`)

## Paused investigation checkpoint — 17 December 2026

The user requested a full commit/push and pause because limits are exhausted. Current research is saved under [the new checkpoint](../research/20261217_darmstadt_mechanisms_checkpoint/README.md), with [explicit resume instructions](docs/DARMSTADT_RESUME.md), [hypothesis register](results/darmstadt/mechanism_20261217/hypothesis_register.csv), source snapshots, valid/invalid/failed result records and accepted partial states. The first conservative checkpoint (`2e7dea7`, `37568a8`) remains separate. Pushing the Codex branch is now authorised; merging main remains prohibited.

Implemented/numerically investigated since the first checkpoint: optional static contact (default zero), optional dry endpoint and finite dry thermal limit (default off), physical-volume near-equilibrium convergence, model-owned hydraulic material copies, known-head coefficient evaluation, and primary-literature experimental enhancement/temperature-lock diagnostics. The exact paused source passes **142 tests in 91.59 s**; the earlier 140-test result remains archived separately. Numerical verification does not establish field validity.

Thermal and hydraulic discrepancies remain distinct. MF III prescribed-moisture scenarios, SF V/VI pipe-conditioned internal solves, four MF IV CL beddings, frozen CL-silt effective-resistance calibration and separate EVU/PV evaluation are preserved. The fitted resistance does not transfer reliably. The completed 4 mm measured-sheath sand run with an explicit dry endpoint gives drying drop 0.01547 versus 0.10899 observed, while electrical heating gives 0.01015. Severe probe drying remains unresolved.

The 2 mm state is saved at 216 h, the isolated balanced control at 576 h, and a locked-temperature scalar trajectory at 432 h. These are incomplete. Old cached-material-contaminated controls are explicitly invalidated and excluded. The latter helper's remaining head/balance controls need its provisional background replaced by the actual saved profile before execution. No final reintegrated/full reconstruction has been performed, no experimental validation or engineering gain is claimed, and earlier sections retain historical status only.


## Current checkpoint status — 17 December 2026

The conservative physical correction campaign is preserved in [the reproducible checkpoint](../research/20261217_physics_checkpoint/README.md). The current source passes 129 tests. The checkpoint contains all audit reports, diagnostic scripts, source snapshots, 89 MF_III settings (87 completed; two footprint-resistance refusals), final SF V/VI and MF_IV thermal results, and their numerical/provenance records. Historical results remain unchanged and separately indexed; an inherited Git tree does not establish an unrecorded executed solver version.

Current issue-state MF_III sheath MAE is 20.74 C sand, 11.21 C silt and 29.69 C loam. Severe sand drying is not reproduced. Prescribed measured moisture improves sand thermal MAE to 9.34–9.36 C at admissible 4/2 mm resolution but leaves significant error; it is a conditional diagnostic using future observations. Numerical verification is not experimental validation. Supplementary SF V/VI conductor and pipe targets sometimes favour conflicting soil scenarios; MF_IV silt remains underpredicted.

The sections below include historical findings and earlier statuses. They retain their original result/formulation provenance and are superseded by this current status where inconsistent. Historical engineering current estimates have not been rerun with the corrected solver and are not newly verified by this checkpoint. The warm-up, explicit-waveform and result-acceptance code contracts are corrected; historical invalid warm-up/shape results remain invalid pending reruns. The ML residual-pool protocol defect remains open and outside this physics campaign.

The next investigation separates the residual thermal discrepancy (electrical/cable/contact/local dry-layer/initial/boundary hypotheses) from temperature-constrained hydraulic drying. Any physical extension requires primary literature, conservation-preserving verification, a controlled hypothesis register and separately declared calibration/evaluation data. There is no validated engineering current gain, dry-out-time prediction or physical-runaway claim. Commit locally on the correction branch only; do not push or merge main.


Last updated 2026-12-17 02:44 IST. Repo: `C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting`, branch `main` (at `3a2e136` / `origin/main`). **Never push from an agent; the user pushes manually.**
Governing spec: `C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf`. Requirement-by-requirement status: [V4_TRACEABILITY.md](V4_TRACEABILITY.md). This file is written so another agent can resume without the chat.

## 0. Environment
- Windows, PowerShell (no heredocs, `;` not `&&`). Python 3.12 system install (torch, lightgbm, scikit-learn, scipy, pandas, pytest).
- Large generated arrays are gitignored where noted (`soilsens/models/cache_purged/*.npz`; rebuild with `train_purged.py build`). `soilsens/models/cache/*.npz` and `data/phase3_processed_hourly/*.npy` (390 arrays) ARE tracked.

## 1. Dependencies for any experiment
- USCRN hourly arrays `data/phase3_processed_hourly/<STATION>_<YEAR>.npy` (22 cols).
- Cached forecast sets `soilsens/models/cache/{train,val,eval_all,eval_spell}.npz`, `scaler.pkl`; purged sets `soilsens/models/cache_purged/`.
- Checkpoints: `soilsens/models/gru_V1..V4.pt` (original), `models/multiseed/gru_V*_s2026000{1,2,3}.pt` (unpurged historical 3-seed), `models/lgbm/lgbm_V*.pkl`, `models/purged/` (`gru_V1..V4.pt` + `lgbm_V1..V4.pkl`, **1 seed `20260001` only**; plus `gru_V3_geoholdout33.pt` + `lgbm_V3_geoholdout33.pkl`).
- Inference ids (`soilsens/src/forecasting/inference.py`): `GRUp_V1..V4`, `LGBMp_V1..V4` (`purged_corrected`, single seed), `GRU_V1..V4`, `GRUens_V1..V4`, `LGBM_V1..V4` (`unpurged_historical`), plus `+PM` suffix on any learned model (e.g., `GRUp_V3+PM`) for learned T + causal persistence moisture.
- Darmstadt data: `SoilSens_Ampacity_Dataset/` (beside `proposal/`), solver code `proposal/code/07_local_ground_model/`.
- Case lists: `soilsens/results/coupled/case_admissibility.csv`, `case_features.csv`, `case_strata.csv`.

## 2. Completed work and where its results are
| Item | Result files | Headline |
|---|---|---|
| Tests | `soilsens/tests`, `proposal/code/07_local_ground_model` | **104 passed in 40.86 s** (`python -m pytest soilsens/tests proposal/code/07_local_ground_model -q -p no:cacheprovider`). Includes 13 tests in `test_forecast_data.py` verifying zero V1/V2 leakage, V3/V4 prefix parity, purged split boundary audit, empty-target exclusion, and `+PM` parity. |
| Purged GRU & LGBM retraining | `models/purged/{gru_V1..V4.pt, lgbm_V1..V4.pkl}`, `results/forecast/purged/purged_gru_summary.csv` | All 4 purged GRUs (`1 seed = 20260001` each) finished early-stopping cleanly before the 60-epoch cap (`V1` ep37/45 val 1.217; `V2` ep41/49 val 1.184; `V3` ep41/49 val 0.791; `V4` ep36/44 val 0.792) and all 4 purged LGBMs finished. **Single-seed limitation:** historical 3-seed spread is NOT a substitute for purged multi-seed replication. |
| 6-station held-out geographic transfer | `models/purged/{gru,lgbm}_V3_geoholdout33.pt|pkl`, `results/forecast/geographic_transfer/geo_transfer_*.csv` | Trained on 33 stations only (purged) and tested on 6 excluded stations (`eval_all` 2,672 issues, `eval_spell` 120 issues): held-out `GRU_V3` T MAE `0.8381 °C` (`+0.0749 °C` vs `0.7632 °C` in-network 39-station `GRU_V3`), beating `persistence` (`1.4345 °C`) and held-out `LGBM_V3` (`1.0215 °C`); moisture persistence (`0.0085`) beats held-out `GRU_V3` (`0.0137`) and `LGBM_V3` (`0.0105`). |
| Population attrition & coverage | `results/forecast/population_attrition.csv`, `population_coverage_by_depth.csv` | Explicitly documents 39 stations -> 1,907 spells -> 973 dev / 716 val (38 stn, 99 clusters) -> 536 5-depth moisture-admissible spells (534 in 716 intersection) -> 20 stratified cases; and unpurged vs purged 5-depth counts. |
| Common-mask forecast eval (33 models) | `results/forecast/common_mask/eval_{all,spell}_*.csv` | Includes purged GRUs/LGBMs, station-level CSVs (`eval_*_by_station.csv`), and stepwise V1->V2->V3->V4 contrasts (`_paired_differences.csv`). |
| Original 716-event benchmark hierarchy | `results/forecast/identical_event_{vs_baselines,cumulative_24_48_72,stepwise_ablations,strata,by_station}.csv` | Compares purged `GRUp`/`LGBMp` and historical GRUs/LGBMs against `B1, B2, C1, C2, C3`, and diagnostic oracle `RECON` on identical 716 events (99 date clusters). `55_forecast_verification.py` re-executed: `ALL VERIFICATION CHECKS PASSED`. |
| Empirical forecast interval coverage | `results/forecast/uncertainty/interval_coverage_{overall,by_depth,by_lead_window}.csv` | 50/80/90% residual quantiles calibrated on purged 2017 `val` and evaluated out-of-sample on `eval_all` and `eval_spell`. |
| Expanded matched coupled runs (partial preserved) | `results/coupled/expanded.jsonl` (**203/360**), `expanded2.jsonl` (**181/320**), `expanded_*.csv` | See Section 4 (note `fixed_reference` `n=8` vs `GRUp_V3` `n=9` in unpooled summary; use `expanded_contrasts.csv` for strictly matched `n`). `SD_Pierre_24_S` liquid-vapour runs hit nested sub-stepping stalls (`wet20=0.399 > sand theta_s=0.391`), leaving `ordinary` and `rain` strata pending. |
| Phase 4–5 suite (`specs_phase45.json`) | `results/coupled/phase45.jsonl` (**332/332** complete); valid summaries committed in `52562f3`: `climate_stress_sdg13*.csv`, `engineering_installations*.csv`, `surface_rain_evap.csv`; caveated summaries committed separately: `loading_and_warmup.csv`, `uncertainty_residuals_summary.csv`, `uncertainty_residuals_trajectories.csv`, `ranking_stability.csv` | **314 `ok`**, `9 infeasible_prior_load_diverged`, `6 no_upper_bracket`, `3 dry_range_unsupported`. **Three integration bugs invalidate warm-up, loading-profile (`shape_*`), and purged residual-propagation outputs** — those affected subsets are **NOT scientifically verified and require correction and rerunning** (all outputs preserved untouched; see Sections 4 & 5). |
| Figures & tables (partial run) | `results/figures/fig01..fig04*.png`, `results/tables/table01..03*.csv` | `fig01..fig04` and `table01..03` generated and committed (`fig04` + `table03` committed in `52562f3`); `generate_figures_and_tables.py` failed in `fig04_numerics` with `KeyError: 'refine'` on `mesh_footprint_comparison.csv` (`fig05..fig08` and `table04..06` still pending). |
| Darmstadt consolidation (MF_III, MF_IV, SF V/VI) | `results/darmstadt/darmstadt_all_configs_master.csv` (+ `mf_iii_*.csv`, `hypothesis_*.csv`) | Strictly separates MF_III Config II (6 cables, sheath+VWC), MF_IV (single trefoil, conductor), and SF V/VI (air/grout duct, conductor+pipe) without mixing runs. Prescribing measured near-cable VWC (`<10 cm`) halves MF_III sand sheath MAE (`20.19 -> 9.69 °C`); silt (`9.82 °C`) and loam (`28.69 °C`) unchanged. |
| Analytical steady-state reference | `results/coupled/iec_steady_reference_comparison.csv` | 130 analytical Kennelly steady-state rows across sizes, depths, backfills, direct vs ducted (**benchmark reference only; NOT certified IEC 60287 compliance**). |

## 3. Latest Priority 1 Forecasting Results (`purged_corrected`, single seed vs historical & baselines)
- **Common-mask `eval_all` (17,999 issues, pooled 5 depths, leads 1–72 h):**
  - *Temperature MAE (°C):* persistence `1.0761`; `LGBMp V1..V4` `0.7106–0.7175`; `GRUp V1..V4` (1 seed) `0.6451, 0.6339, 0.6330, 0.6443` (vs historical 3-seed ens `0.6401, 0.6295, 0.6293, 0.6318`).
  - *Moisture MAE vs RMSE ($\text{m}^3/\text{m}^3$, common persistence mask):* On pooled **MAE**, **persistence (`0.01039`)** beats every learned model overall (`LGBMp_V4 0.01099`, `GRUp_V4 0.01256`, `GRUp_V3 0.01325`, `V1/V2 ~0.074–0.078`), while **on pooled RMSE**, `LGBMp_V4` (`0.02281`) slightly improves on persistence (`0.02337`; `GRUp_V4 0.02495`). Keep three questions distinct: (1) moisture *input context* gives preliminary temperature improvement (`V3 vs V2`); (2) ML *future moisture forecasting* does not consistently beat persistence; (3) *local moisture transport* still affects simulated cable ampacity (`+1.34 to -11.28 A` vs thermal-only).
- **Identical 716-event benchmark (T20 / T50, mean & [median] MAE °C from `identical_event_vs_baselines.csv`):**
  - *20 cm:* `C1 0.963 [0.704]`, `C3 0.963 [0.704]`, `C2 0.941 [0.673]`, `B2 0.865 [0.708]`, `B1 0.860 [0.740]`, `LGBMp_V3 0.632 [0.525]`, `GRUp_V1 0.606 [0.496]`, `GRUp_V2 0.611 [0.510]`, `GRUp_V3 0.579 [0.456]`, `GRUp_V4 0.587 [0.467]`; non-operational oracle `RECON 0.389 [0.262]`. `GRUp_V3` beats `C2` by `+0.362 °C` (`95% CI [0.295, 0.439]`).
  - *50 cm:* `B2 0.457 [0.352]`, `C3 0.450 [0.334]`, `C1 0.445 [0.333]`, `C2 0.433 [0.316]`, `B1 0.395 [0.274]`, `LGBMp_V3 0.303 [0.219]`, `GRUp_V3 0.295 [0.186]` (`+0.100 °C` over B1, `95% CI [0.071, 0.130]`; matches oracle `RECON 0.295 [0.198]`).
  - *Stepwise ablations (purged GRU on 716 events):* at 20 cm, `V1->V2` (`-0.005 °C`, NS), `V2->V3` (`+0.032 °C`, `[0.011, 0.049]`), `V3->V4` (`-0.008 °C`, NS). On `eval_all` all-depths, rainfall `V1->V2` improves T at 10–100 cm while moisture history (`V4 vs V3`) slightly hurts shallow 5/10 cm T (`-0.033 / -0.019 °C`).
- **Out-of-sample Empirical Coverage (calibrated on purged 2017 `val`):**
  - `GRUp_V3+PM` temperature coverage (50/80/90% nominal): `49.1% / 78.5% / 88.4%` on `eval_all` (90% width `2.65 °C` vs `3.83 °C` persistence) and `47.7% / 78.5% / 88.7%` on `eval_spell` (90% width `2.64 °C`). Persistence moisture component coverage: `55.9% / 82.4% / 91.1%` on `eval_all` and `62.7% / 86.6% / 93.1%` on `eval_spell`.

## 4. Coupled Assessment & Numerical Verification Findings (Observed)
- **Matched expanded runs (`expanded.jsonl` 203/360 + `expanded2.jsonl` 181/320; `observed_future` is a model reference, NOT measured ampacity):**
  - Unpooled `liquid_vapour` means in `expanded_by_env.csv`: `fixed_reference 2.886 A` (**`n=8`**, `CO_Montrose` failed `liquid_vapour` under fixed climatology) vs `persistence 2.736 A` (`n=9`), `LGBMp_V3 1.450 A` (`n=9`), `LGBMp_V4 1.426 A` (`n=9`), **`GRUp_V3 1.031 A` (`n=9`)**, **`GRUp_V3+PM 1.031 A` (`n=9`)** (`0.000 A` difference between joint T+M and `+PM`). Strictly matched `n=8` contrast (`expanded_contrasts.csv`): `fixed_reference 2.886 A` vs `GRUens_V3 0.960 A` (`diff = +1.926 A`).
  - Uninformed `GRUp_V1/V2` and `fixed_reference` experience occasional `HydroConvergenceError` in `liquid_vapour` on near-saturated winters (`MO_Chillicothe`, `NE_Lincoln`, `TX_Port_Aransas`) because discontinuously jumping boundary moisture across `theta_s` stresses the sequential coupling.
- **Phase 4–5 completed groups (`results/coupled/phase45.jsonl`, `332/332` finished in 46 min, `314 ok`):**
  - `domain_independence.csv` (`12/12 ok`): `2.5x2.5`, `3.5x3.0`, `5.0x4.5`, and `6.5x5.5 m` domains agree within `±1.88 A` across 3 USCRN cases (`2.5x2.5` and `6.5x5.5` match identically to `0.000 A`; minor shifts reflect outer coarse mesh grid snapping rather than boundary truncation). Still limited to 3 reference cases.
  - `physics_feedback_comparison.csv` (`40/40 ok`): `thermal_only` vs `liquid_only` vs `liquid_vapour` vs `liquid_vapour+thermalliq` across 5 strata: `liquid_only` vs `liquid_vapour` differ by `<= 0.30 A`, `thermal_liquid` shifts by `<= 0.53 A`, whereas `liquid_vapour - thermal_only` spans `+1.34 A` (dry `RI_Kingston`) to `-11.28 A` (moist `CO_Montrose`).
  - `pure_temp_ablation_pm.csv` (`20/20 ok`): isolating temperature forecasts with identical persistence moisture keeps `|I* - I*_obs_ref| <= 1.29 A` across `GRUp_V1..V4+PM`.
  - **Engineering installations (`phase45_all_runs.csv`):**
    - *Conductor sizes (`18/18 ok`, Southwire 15 kV Cu EPR):* `2/0 AWG 296.2 A`, `4/0 AWG 391.6 A`, `350 kcmil 530.6 A`, `500 kcmil 672.0 A`, `750 kcmil 871.1 A`, `1000 kcmil 1008.3 A` (matching monotonic scaling against Kennelly steady-state `20 °C`: `295.4` to `997.5 A`).
    - *Arrangement & mutual heating (`18/18 ok`):* `single_direct 826.4 A` vs `single_ducted 530.6 A` (`-295.8 A` from air-filled PVC duct); `trefoil_direct 654.9 A`; `two_circuits` at `0.80 / 0.40 / 0.20 m` spacing yields `648.8 / 625.4 / 596.4 A` (`-58.4 A` mutual-heating derating at `0.20 m`).
    - *Backfill, trench width, depth, native proxy:* `backfill_FBF 530.6 A` > `silt_bed 528.7 A` > `sand_bed 523.8 A` > `loam_bed 523.5 A` > `native_sand 517.2 A` (`15/15 ok`); trench width `0.40 / 0.60 / 0.90 m`: `527.7 / 530.6 / 532.7 A` (`9/9 ok`); depth `0.60 / 0.82 / 1.05 / 1.30 m`: `526.2 / 530.8 / 532.8 / 524.1 A` (`12/12 ok`); native proxy: `6/9 ok` (`3 dry_range_unsupported` where dry Kingston fell below loam/silt conductivity curve range).
    - **UNVERIFIED / REQUIRES CORRECTION & RERUNNING (`loading_and_warmup.csv`):** Prior-load runs (`prior_125A`, `const_current_ref`, `prior_375A`: `530.4 / 529.5 / 527.5 A`, `9/9 ok`) reflect actual `prior_A` changes. **However**, `warmup_48h` and `warmup_144h` produced identical `I*` to `const_current_ref` (`533.887`, `524.219`, `530.396 A`) because `run_matched.py` ignores `spec["pre_h"]`, `coupled_service.py` hardcodes `PRE_H = 96`, and `coupled.warm_up` defaults to `t0 = -96.0`. Likewise, all `6` cyclic `shape_*` loading-profile runs failed with `no_upper_bracket` (and were omitted from `loading_and_warmup.csv` `ok` rows) because `run_matched.py` ignores `spec["shape"]` and ran constant current from `I_guess = 1.15/1.2 A`. **Do not treat warm-up duration or loading-profile experiments as scientifically verified results.** All recorded outputs are preserved untouched for traceability.
  - **SDG 13 controlled climate stress scenarios (`climate_stress_sdg13*.csv`, `60/60 ok`, NOT climate projections):** baseline `liquid_vapour` mean `540.68 A` shifts by `-3.94 A` (`+1 °C`), `-7.99 A` (`+2 °C`), `-16.02 A` (`+4 °C`), `-0.89 A` (`θ×0.85`), `-0.83 A` (`θ×0.70`), `-8.76 A` (`+2 °C & θ×0.85`), and `-16.63 A` (`+4 °C & θ×0.70`). Thermal-only baseline `543.15 A` -> `524.45 A` at `+4 °C & θ×0.70`.
  - **Surface rain/evaporation (`surface_rain_evap.csv`, `18/24 ok`, `6 infeasible_prior_load_diverged`):** `obs_surface_epot{0..0.50} 535.32 A` vs `obs_closed_top 534.94 A` across 3 converged rain events.
  - **UNVERIFIED / PROTOCOL MISMATCH IN `uncertainty_residuals_summary.csv`, `uncertainty_residuals_trajectories.csv`, AND `ranking_stability.csv` (`54/54 ok` residuals; `17/20 ok` ranking, `3 infeasible_prior_load_diverged` on `K_high_x10`):** Although `specs_phase45.json` requested `residual: {"protocol": "purged"}`, `residual_pool()` in `run_matched.py` ignores `protocol` and hardcodes **`models/cache/val.npz` + `results/forecast/multiseed/pred_gru_V3_s20260001_val.npz` (historical UNPURGED single-seed residuals)**! Therefore, all residual-propagation draws in `uncertainty_residuals_*.csv` (`523.41–524.76 A` hot, `529.32–530.93 A` rain) and the `forecast_res_hot` rows in `ranking_stability.csv` **do NOT represent the corrected purged forecasting protocol, are NOT scientifically verified, and require runner correction and rerunning** (all outputs preserved untouched; standalone `interval_coverage_overall.csv` *did* use purged 2017 `val`). Design ranking (`single_direct > ducted_FBF_1.05m > ducted_FBF_0.82m > ducted_native_0.82m`) applies to nominal and `k±15%` perturbations independently of the caveated `forecast_res_hot` perturbation.

## 5. STATUS / PENDING FOR NEXT SESSION
- **Completed / valid:** Purged GRU & LGBM retraining (single seed), 6-station geographic transfer, Priority 1 forecast evaluations & purged empirical interval coverage, Darmstadt `MF_III`/`MF_IV`/`SF` consolidation (`MF_III` within-run `24–336 h` calibration -> `336–648 h` diagnostic is **not** independent validation), `104/104` pytest suite, valid `phase45` engineering/climate/physics/domain groups.
- **Quarantined / invalid / incomplete:** `expanded`/`expanded2` stopped at `203/360` and `181/320` on `SD_Pierre_24_S`; `phase45` `warmup_{48h,144h}`, `shape_*`, and purged `uncertainty_residuals` require runner fixes + reruns before claiming completion.
- **Next agent Priority 0 (fix existing runner/post-processing bugs with regression tests before new runs):**
  1. Fix `run_matched.py` (`residual_pool(protocol="purged")` loading `cache_purged/val.npz` + `results/forecast/purged/pred_gru_*_val.npz`; forward `pre_h` to `assess_coupled` & `find_current_limit`; map `spec["shape"]` to `shape_fn` & distinguish `multiplier` vs `I_star_A`) + `coupled_service.py` (`pre_h`) + `coupled.py` (`pre_h` & `hydro_max_depth = max(1, 6 - k)`).
  2. Fix `summarize_phase45.py` and `generate_figures_and_tables.py` (`fig04..fig08`, `table04..table06`), quarantine `SD_Pierre_24_S` cleanly so `ordinary`/`rain` strata complete, rerun `warmup`, `shape_*`, and corrected purged `uncertainty_residuals` + `forecast_res_hot` ranking, then write consolidated `soilsens/RESULTS_REPORT.md` + `V4 Section 18` literature matrix.

## 6. Key Deviations from V4 & Limitations (Explicitly Maintained)
1. **Single-seed purged GRUs:** `models/purged/gru_V1..V4.pt` each use one seed (`20260001`). Historical three-seed runs (`models/multiseed/`) use the unpurged split and cannot substitute for corrected-protocol multi-seed replication.
2. **Fixed validation split vs. blocked CV:** Training/early-stopping uses fixed chronological purged `2012–2015` train / `2016–2017` val (or `2017` val in original cache) rather than V4 blocked-fold CV (`run_geographic_transfer.py` adds a 6-station spatial holdout).
3. **Anchor-lead LightGBM:** 80 regressors/variant linearly interpolated over lead instead of 720 direct models.
4. **2D solver electrical loss scope:** Screen loss factor (`lambda1`) and dielectric loss (`W_d`) remain **unsupported** in `cross_section_thermal_solver.py` (only `radial_thermal_solver.py` and analytical `iec_steady_reference.py` include them).
5. **Analytical Kennelly steady-state reference:** `iec_steady_reference_comparison.csv` is an analytical benchmark reference only, **NOT** certified IEC 60287/60853 compliance or operational rating.
6. **Domain-size independence scope:** Checked across 3 USCRN reference installations (`domain_independence.csv`), showing `±1.88 A` outer grid-step variation; full domain-size sensitivity across deeper/longer durations or different soil proxies remains limited.
7. **Other maintained boundaries:** V4 continuation bundle (`55` tests) is not in repo; native USCRN hydraulics are a Darmstadt proxy; closed surface unless `use_surface=True`; no experimental validation claimed (`MF_III` sand drying not reproduced without prescribed moisture); observed-future runs are model references, not measured ampacities; ~26% candidate heat-spell attrition due to missing moisture; no operational/utility-certification or guaranteed ampacity-gain claim.

## Post-audit correction campaign — 17 December 2026

Baseline b6e31bc7dfba6a46e7b47704497cd4ce39f650f2 is preserved in the original checkout. Local branch codex/physics-audit-corrections implements conservative phase enthalpy/storage, complete implicit derivatives, local/global residual acceptance, truthful two-timestep current brackets, nonlinear guards, rollback/accounting, exact endpoints/events, clear-spacing/overlap guards, dynamic footprint terms and source/version provenance. Standalone thermal LU reuse now solves the actual-duration equation with residual refinement; round-off-coincident events are coalesced. See [the derivation](docs/PHYSICS_CORRECTIONS.md).

129 tests pass (104 existing plus 25 new regression items); this is numerical verification, not experimental validation. First supplementary outputs exposing the timestep-cache bug are invalidated and excluded. Existing historical results and withdrawn claims are not rewritten.

[New controlled MF_III summaries](results/darmstadt/post_audit_20261217/experiment_summary.csv) and [parameter provenance](results/darmstadt/post_audit_20261217/parameter_provenance.csv) accompany the new [evaluator](experiments/darmstadt/audit_reconstruction.py). Nominal geometry uses 6 m width and a Figure-2-derived approximately 0.823 m MV centroid, exterior sheath sampling and first-valid same-run moisture. Exact coordinates/support and prehistory remain assumptions. Issue-time moisture is explicitly distinguished from an observation back-extended through warm-up.

The issue-state-consistent coupled scenario still has sheath MAE 20.74 C sand, 11.21 C silt, 29.69 C loam. Sand drying remains deficient. Prescribed measured sand moisture gives about 9.34-9.36 C thermal MAE at 4/2 mm without clipping, but uses future observations and is a diagnostic. Silt/loam remain poorly reconstructed. No contact, heat or vapour multiplier is fitted. Southwire AC-loss definition, actual contact/local drying, initial fields and sensor/source uncertainties remain open. No push or validated engineering rating is authorised by these results; the existing manual-push instruction remains in force.

Reproduce a new output directory, e.g. python soilsens/experiments/darmstadt/audit_reconstruction.py --out <new_directory> --cases reconciled --modes liquid_vapour --warmup-water fixed --dt 0.5 --hfine 0.006. Never overwrite or resume a historical result file as the corrected formulation.


## Resumed mechanism investigation — 17 December 2026

The paused checkpoint `323a1e06f17556dade07d2900f61a7ccc285989a` is preserved and pushed. The user has explicitly authorised pushing **only** `codex/physics-audit-corrections`; no merge into main is authorised. This supersedes the earlier manual-push restriction above.

The current numerical suite passes **145 tests** (142 at the paused research checkpoint plus three checkpoint-restoration regressions). The 129-test count above belongs to the first correction checkpoint. Tests establish numerical contracts, not field validation.

The thermal investigation reconciles workbook columns/electrical losses, SF V/VI pipe-conditioned geometry, MF IV CL/EVU/PV, MF III prescribed-moisture/history/local dry layers, and a frozen independent resistance evaluation. The calibrated effective resistance **failed reliable transfer**, so zero contact remains default. Temperature-constrained hydraulics already show that fixing sheath temperature alone does not reproduce the measured sand drying: completed 4 mm diagnostic drop 0.01547 versus measured 0.10899. Unmeasured dry-range properties and source/sensor geometry remain uncertainties.

Checked, atomic full-state checkpoint I/O now preserves settings signatures and balance arrays. Legacy migration requires the recorded SHA256 and explicit opt-in. Independent old/current source processes reproduce accepted next steps from both paused full states: max temperature difference below 5e-14 C; water totals and balancing sources identical. The continued trajectories identify their inherited prefix and restrict new cumulative diagnostics to the continued segment.

Fresh results live in `results/darmstadt/resumed_20261217`; no historical output is overwritten. The balanced 4 mm continuation stops numerically at 598.5 h (partial, not successful 648 h). Fine 2 mm continuation and the identical-temperature hydraulic matrix are running. The locked-temperature helper now obtains the actual saved configuration's background profile rather than a provisional hardcoded profile. Its soil temperature field is conditional/unmeasured; observed sheath temperature is an input. No best-MAE physical parameter has been selected. Full reintegration/reconstruction remains pending this checkpoint.


## Full-record checkpoint and stronger temperature constraint

The untuned full reconstruction has completed: SF V/VI four declared cross-run moisture scenarios through 1224 h (both conductor and pipe targets), all 12 MF IV CL/EVU/PV bed/record combinations, and all three MF III beds through 840 h with closed water boundaries. Full-record MF III sheath MAE is 21.145/11.362/29.886 C for sand/silt/loam. The 24–648 h drying and post-648 h periods are evaluated separately in the assessment outputs; full-record final moisture is not the severe-drying endpoint.

An important stronger hydraulic constraint is complete: a common, unmeasured fixed-wet-conduction soil-temperature history driven by measured sheath produces sand drying 0.079186, compared with 0.015473 when only sheath temperature is constrained and soil temperature evolves. Measured drying is 0.108989. End probe-region temperatures differ by 11.49 C. This demonstrates interaction between thermal-field evolution and hydraulic transport; it does not identify the actual field temperature or validate a new hydraulic law. The 0.5 versus 1 h locked-temperature trajectories differ by at most 1.82e-5 moisture fraction through the available 432 h overlap. The baseline's completed full state was recovered after a report-only path exception; missing phase/energy accumulators are explicitly unavailable, not zero.

The balanced coupled continuation remains a numerical failure at 598.5 h, not a successful 648 h comparison. At its driest accepted active cell, head is -99930.98 m near the assumed -1e5 m endpoint and the maintained background includes a local water sink. The source is not a measured distributed physical forcing. Fine Cartesian, common-temperature background/gravity/phase controls, and separate measured-rain/Epot=0 sensitivities remain active at this checkpoint. No fitted contact or other best-MAE correction is adopted. Full-state restoration now also rolls back after physical-state rejection (four focused tests pass).


## Refined hydraulics and predeclared closure transfer checkpoint

The full numerical suite now passes **148 tests**. Two additional regressions ensure optional rainfall/closure scenarios cannot share an execution fingerprint while output/checkout path changes leave the physical identity unchanged.

The 2 mm measured-sheath run completed all 648 h: drying 0.0179889 versus 0.0154734 at 4 mm and measured 0.10898923. The resolution change is material relative to the small model drop, but does not recover severe measured drying. Full convergence of all closures/domain sizes is not inferred.

Under the common unmeasured soil-temperature field, the predeclared clay=0.01 Cass/Saito scenario gives drying 0.1105357 and conditional moisture MAE 0.0136325. Its regional budget has vapour outflow and liquid inflow, unlike some baseline/probe regimes. This demonstrates conditional capability; it does not identify actual field clay or soil temperature. Other completed common-temperature controls include balanced background, gravity-off, retained-WRC K, thermal-liquid, beta=0/1, no vapour, and paired beta=1/no-liquid. No best-MAE parameter was selected.

The same already-declared central Cass scenario is being evaluated with evolving coupled soil temperature and under electrical heating. The 6 mm electrical version was refused at 175 h for nonpositive footprint resistance. Its partial score is not a completed evaluation; a 4 mm run retains the same physics and guard. Measured-sheath Cass, refined electrical Cass and the far-head common-temperature control remain active with saved accepted states at this checkpoint. The current physical defaults remain unchanged.


## Final transaction-contract correction

The late footprint refusal exposed an additional rejected-state defect: `ConfigError` (a ValueError) and cancellation were not covered by the known retryable-exception cleanup. The issue was documented before correction, and both injected regressions failed before restore-and-rethrow cleanup was added. The physical formulation remains `conservative_phase_enthalpy_v5_owned_materials`; implementation contract is now **all_exits_restore_v2**. Three added regressions bring the complete passing suite to **151**. Accepted physical arithmetic/tolerances are unchanged. Full default/Cass trajectories and a corrected coarse refusal are replayed separately in the transaction-verification outputs.

The old `cass_electrical_mfiii/..._final_state.npz` is preserved but explicitly inadmissible: it may contain a partially advanced failed step. `FAILED_STATE_VALIDITY.json` identifies its exact SHA. Its accepted CSV prefix remains valid. The corrected coarse rerun restores the prior accepted state before propagating the same geometry refusal. Do not use an exception's unvalidated final NPZ as an accepted checkpoint.


## Electrical physical correction implementation checkpoint

Implemented optional apparent-to-conductive decomposition, production Cass/Saito closure, temperature-dependent liquid mobility, Stefan diffusion, and a conservative published sand thermal-liquid gain law. Complete 840 h, 4 mm electrical MF III sand runs improve matched 24–648 h sheath MAE from Cass 19.0373 to 8.9708 C and drying recovery from 15.5871% to 75.0914%. Shared issue-observed initialization separately gives 6.5793 C / 76.6842%. Gain7 is literature-specified; reference20 C is an explicit unmeasured field measurement-temperature scenario. No future cable T/moisture, source multiplier, or fitted contact. Numerical verification: 111 current +52 legacy tests passed, then 35 focused integration/physics tests passed. Independent transfer, rainfall, reference-temperature and convergence work remains active; not experimental validation. See results/darmstadt/correction_20261217/CHECKPOINT.md and matched_evaluation. Old evidence is preserved unchanged.


## Electrical correction transfer and atmosphere checkpoint

Complete numerical suite: **166 passed**. With measured rainfall and explicit Hargreaves demand scenarios Ra8/25/42 (unmeasured radiation/date; no parameter-error fit), complete electrical MF III sand primary sheath MAE is10.1019/10.9741/11.1680 C and drying recovery74.95/76.49/76.23%. High-demand rewetting remains poor; no full field validation. Matched MF IV sand CL conductor MAE improves22.7626 to13.7767 C. Original-initial-field silt/loam thermal errors remain largely unresolved. All full coupled SF attempts hit the unchanged freezing guard near128 h; these are failures, not successful full comparisons. The assessment now explicitly accepts the same labelled conductivity-gap interpolation as the verified Darmstadt configuration and records gap exposure; strict default rejection remains. Current searches are unresolved unless both thermal brackets and refined full-horizon checks succeed. Preserved metadata notes distinguish initial pre-import placeholders, stale Epot wording and the inadmissible silt .15 clay exploratory scenario. Numerical mesh/timestep comparisons and hypothesis register are under correction_20261217. Engineering and remaining transfer runs continue; main is untouched.


## Angular thermal model and complete implementation checkpoint

The full numerical suite passes **177 tests**. Implemented optional angular finite-volume cable layers with the existing radii, conductivity, capacity and electrical losses; physical conductor hotspots and sheath observables are distinct. Uniform-boundary radial equivalence, inventory, asymmetric-sink resistance, closed mass/phase enthalpy and checkpoint geometry are verified. The conservative integral liquid-face alternative also passes independent quadrature, Jacobian and analytic transient-front checks.

Complete840 h electrical MF III sand, identical24-648 h observations: historical default sheath MAE20.7369 C/drying9.4625%; Cass19.0373 C/15.5871%; angular8+published liquid gain7+conductive-reference20 C gives4.5190 C/78.2351% with harmonic mobility,6.7089 C/68.1400% with integral mobility. Integral+angular+measured rain+Ra25 reference-demand scenario gives8.6024 C/77.5204%. Numerical face-law, measurement-reference and atmospheric scenarios remain separate. No future cable temperature/moisture is supplied to these load-driven hindcasts. Historical96 h fixed-moisture thermal spin-up remains an explicit initial-state assumption; coupled-spin-up sensitivity is pending.

Complete1224 h SF thermal-only reconstructions: conductor MAE SFV17.6094 to7.8509 C, SFVI10.1590 to5.5434 C at16sectors; corresponding pipe MAE4.3067 to3.8823 C and2.5744 to2.2467 C. These use constant cross-run moisture, not joint hydrothermal validation. Measured-pipe internal diagnostics remain conditional. Earlier fully coupled cold-weather SF failures remain preserved at the unchanged freezing guard. All24 earlier MF IV baseline/correction runs completed; angular MF IV transfer has not yet been executed, and large loam discrepancies remain.

Integrated72 h searches completed for reference, persistence and trained-forecast cases using the pre-angular correction options. For example, direct fixed-reference current decreases872.2723 to830.6564 A at90 C, with a complete0.25 h verification and +1 A exceedance. Persistence/trained direct limits866.6528 to826.3797 A. Ducted trained, climate-stress and pulsed-load results are saved separately. These ampacity results do not yet include angular/integral options, although those options are wired into the service and tested. The final retrospective environmental-reference pair is complete:865.1563 to825.0397 A. No experiment remains active.

Current physical alternatives remain explicit, source-labelled options; no universal calibrated model or experimental validation is claimed. Remaining priorities: angular spatial/sector convergence, coupled prehistory sensitivity, material-specific profile consolidation, full angular/integral ampacity and MF IV transfer, and unresolved cohesive-soil errors. All raw failures, historical results and source versions are preserved. See correction_20261217/CHECKPOINT_CURRENT.md and the workspace archive manifest. Main is untouched.
