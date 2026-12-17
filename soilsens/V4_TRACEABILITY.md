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

# V4 to implementation traceability matrix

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


Governing spec: `C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf` (V4, 4 Nov 2026). Implementation record: this repository (`soilsens/`, `proposal/code/07_local_ground_model/`).
Status as of 2026-12-17 01:22 IST (checkpoint after `c4ac6e7`). Legend for **Level**: **I** implemented, **NV** numerically verified, **EV** experimentally validated, **C** demonstrated scientific contribution. Nothing here reaches level C. Level EV is claimed for nothing: the Darmstadt agreement is poor.

| V4 section | Requirement | Implementation file(s) | Evidence in repo | Level | Deviation / missing / limitation |
|---|---|---|---|---|---|
| 3, 13.1 | Original population: 39 stations, 2012–2021, 973 development / 716 evaluation issues, 168 h history, 72 h horizon | `data/phase3_processed_hourly/*.npy` (390 arrays), `soilsens/src/forecasting/data.py`, `train.py`, `results/06_forecast_benchmark/issue_inventory.csv`, `soilsens/scripts/build_population_attrition.py` | `soilsens/results/forecast/protocol_audit.json`, `population_attrition.csv`, `population_coverage_by_depth.csv`; 716-event table `identical_event_vs_baselines.csv` | I | Explicit attrition documented: 39 stations -> 1,907 spells -> 973 dev / 716 val T20/T50 -> 536 5-depth moisture-admissible spells -> 20 stratified cases; plus 5-depth unpurged vs purged split counts. |
| 13.2–13.4 | Benchmarks B1, B2, C1, C2, C3 (T20/T50 only), RECON diagnostic | `results/06_forecast_benchmark/forecast_scores.csv` (1,689 issues); `scripts/08_forecast_benchmark/54..57_*.py`, `src/forecastlib.py`; `soilsens/scripts/evaluate_vs_baselines.py` | `identical_event_vs_baselines.csv`, `identical_event_cumulative_24_48_72.csv`, `identical_event_strata.csv`, `identical_event_by_station.csv`, `identical_event_stepwise_ablations.csv`; `55_forecast_verification.py` re-run (`ALL VERIFICATION CHECKS PASSED`) | I + NV | Compares BOTH purged (`GRUp_V1..V4`, `LGBMp_V1..V4`) and labelled historical unpurged checkpoints against all 6 original benchmarks (B1, B2, C1, C2, C3, RECON oracle) for 1-24/48/72 h, mean+median MAE, RMSE, bias, 38 stations, and strata (`mayseps`, `dry_at_issue`, `nonfreezing_past`, `rain72_ge10`). |
| 13.4 | Date-cluster bootstrap, seed 42, 2000 resamples | `evaluate_vs_baselines.py` | CI columns in the 716-event CSVs | I | Uses event-level date `cluster` (99 clusters). `evaluate_common_mask.py` uses station-month clusters (`eval_all` 17,999 issues). |
| 15.1–15.3 | Compact GRU: hidden 64, separate T/M heads, 720 outputs, T as change from issue value, masked losses, training-only scaling | `soilsens/src/forecasting/train.py`, `data.py`, `inference.py` | Historical `models/gru_V*.pt`, `models/multiseed/`; **Purged:** `models/purged/gru_V1..V4.pt` (all 4 early-stopped before 60-epoch cap) | I | Single GRU layer with dropout 0.1, hidden 64, L1 loss, Adam 2e-3 (Ch.15.3 spec). **Deviation / limitation:** purged GRU checkpoints (`GRUp_V1..V4`) have **1 seed (`20260001`) only**; historical 3-seed variability cannot substitute for purged multi-seed replication. Inference supports `GRUp_V1..V4`, `LGBMp_V1..V4`, `checkpoint_family()`, and `+PM` hybrid controls. |
| 15.4 | LightGBM: 720 regressors (one per lead, depth, variable) | `baselines.py` (`fit_lgbm`), `scripts/save_lgbm.py`, `train_purged.py` | `models/lgbm/*.pkl`, `models/purged/lgbm_V1..V4.pkl` | I (adapted) | **Deviation: anchor-lead strategy.** 80 regressors per variant (leads 1,6,12,24,36,48,60,72 x 5 depths x 2 variables) with linear interpolation across lead instead of 720. Documented in `baselines.py`. |
| 15.4 | Mandatory temperature and moisture persistence | `evaluate_common_mask.py`, `inference.py` | `results/forecast/common_mask/*` | I | Moisture persistence (`SM0_persist`, last valid within 24 h) **outperforms every learned model overall on MAE** (`0.01039` vs `0.01099` LGBMp_V4 / `0.01256` GRUp_V4), though `LGBMp_V4` edges persistence slightly on pooled **RMSE** (`0.02281` vs `0.02337`), motivating the controlled `+PM` comparator. |
| 15.5 | Four ablations V1–V4 for GRU and trees; excluded descendants removed | `data.py` `feature_names(variant)`, `tests/test_forecast_data.py` | `identical_event_stepwise_ablations.csv`, `eval_all_paired_differences.csv`, `test_forecast_data.py` (13/13 pass) | I + NV | Explicit unit tests verify zero moisture/rain leakage into V1/V2, identical V3/V4 `SMctx` prefixes, LGBM `summarize` invariance, and `+PM` parity. Stepwise `V1->V2`, `V2->V3`, `V3->V4` contrasts exported with 95% cluster CIs. |
| 15.6 | Chronological split, folds with gaps, preprocessing inside folds, spatial transfer | `train.py`, `scripts/train_purged.py`, `scripts/run_geographic_transfer.py` | `models/cache_purged/` + `purged_audit.json` (0 boundary crossings; 39 train + 37 val issues removed); **6-station held-out transfer complete** (`geo_transfer_summary.csv`: `GRU_V3` 33->6 stn `0.8381 °C` vs `1.4345 °C` persistence) | I + NV | **Deviation:** early stopping uses the fixed 2016–2017 validation split (`2017` in original cache), rather than V4 blocked-fold CV. |
| 15.6 | Cumulative 24/48/72 h, lead-wise MAE/RMSE/bias, station and strata summaries | `scripts/evaluate_common_mask.py`, `evaluate_vs_baselines.py` | `eval_{all,spell}_{overall,metrics_by_depth_lead,cumulative_mae,paired_differences,by_station}.csv`; `identical_event_strata.csv` | I + NV | Station-level tables added for both 17,999-issue `eval_all`, 779-issue `eval_spell`, and 716-event benchmark. |
| 15.6 | Common masks, no zero errors for empty targets | `evaluate_common_mask.py`, `evaluate_vs_baselines.py`, `test_forecast_data.py` | Unit-tested in `test_empty_targets_excluded_not_zero_error` | NV | Empty-target events excluded cleanly. |
| 15.7 | Forecast uncertainty from development residual trajectories & empirical coverage | `scripts/evaluate_interval_coverage.py`, `experiments/coupled/run_matched.py` | `results/forecast/uncertainty/interval_coverage_{overall,by_depth,by_lead_window}.csv`; caveated `phase45/uncertainty_residuals_{summary,trajectories}.csv` | I (interval coverage NV; **residual propagation caveated / unverified**) | 50/80/90% empirical coverage complete using purged 2017 `val` (`GRUp_V3+PM` T coverage 49.1/78.5/88.4% on `eval_all`, 47.7/78.5/88.7% on `eval_spell`). **Protocol mismatch in `run_matched.py`:** `residual_pool()` hardcoded historical **unpurged** `cache/val.npz` + `multiseed/pred_gru_V3_s20260001_val.npz` even when `specs_phase45.json` requested `purged`. Therefore, `uncertainty_residuals_*.csv` and `forecast_res_hot` rows in `ranking_stability.csv` are **NOT scientifically verified and require correction and rerunning** (outputs preserved untouched). |
| 16.1, 16.4, 22.4 | Background enters only by initialisation and boundaries; local cells never overwritten | `soilsens/src/physics/environment.py`, `coupled.py`, `assessment/coupled_service.py` | `soilsens/tests/test_coupled.py` (local vs background test) | NV | Water boundary: head boundary far field is implemented (`far_head_function`) but the surface is closed unless `use_surface`. Rain→infiltration is only a capacity-limited scheme (`surface.py`), E_pot default 0. |
| 16.2 | Electrical heating I²R(T) | `radial_thermal_solver.py`, `cross_section_thermal_solver.py` | solver tests | NV | Screen/dielectric losses not implemented (2D solver raises NotImplementedError). Loss allocation within cable components NOT tested against Darmstadt except via the `LOSS_MULT` hypothesis. |
| 16.3 | Multilayer cylinder / enthalpy-consistent storage | same | `test_radial_thermal_solver.py`, `test_cross_section_solver.py`, `test_model_step_interface.py` | NV | |
| 16.5–16.6 | Measured material curves, bulk capacity, no clipping of theta | `coupled.py` `PropertyTables`, `hydro.py` | `test_hydro.py`, `test_hydro_tables.py` | NV | Gaps in the measured conductivity curve raise `DryRangeUnsupported` (not interpolated) except for the Darmstadt MATS which use `gap_policy=interpolate_labelled`. |
| 16.7 | Reduced liquid + vapour transport, gravity, nonlinear implicit, retries | `soilsens/src/physics/hydro.py`, `coupled.py` | `test_hydro.py` (Jacobian, hydrostatic, interface, conservation), `test_numerics_fixes.py` | NV | **Deviation:** the V4 continuation code (55 tests) is NOT in this repo; everything was re-implemented. Retention uses the measured curve (not a van Genuchten fit), with isotonic min-slope smoothing (kappa 0.05, departure <5e-4 log10) added to remove infinite-capacity plateaus. Vapour thermal enhancement beta=4 assumed. Thermal-liquid effect optional (off). Native-soil hydraulics for USCRN cases are a **proxy** (Darmstadt sand/silt/loam curves). A balanced-background source device is used so the undisturbed state is steady. |
| 16.8, 22.5 | Whole-horizon search, infeasible initial states, bracketing, refined check, +1 A, between-hour peaks | `coupled.py` `find_current_limit`, `run_matched.py` | `test_coupled.py`, `test_numerics_fixes.py`, `phase45.jsonl` | NV (constant I*) / **Bug (multiplier)** | Constant-current search verified. Unresolved candidates recorded (`unresolved_candidates`). **Runner bug:** `run_matched.py` did not forward `spec["shape"]` to `shape_fn`, so all `6` `shape_*` multiplier specs in `phase45.jsonl` failed with `no_upper_bracket` (ran constant `I_guess=1.15/1.2 A`). |
| 16.4 | Domain/mesh/timestep convergence | `results/coupled/mesh*.jsonl`, `mesh_footprint_comparison.csv`, `coupling_effect_vs_mesh.csv`, `phase45/domain_independence.csv` | Footprint snapping corrected (`FOOTPRINT_AREA_CORRECTION`): mesh spread fell `5.9 -> 1.9 A` (`refine 1-2`); 3-4 A coupling effect persists across meshes; 4 domain extents (`2.5x2.5` to `6.5x5.5 m`) on 3 USCRN reference cases agree within `±1.88 A` | NV (partial) | Domain independence tested on 3 USCRN reference cases (`2.5x2.5` and `6.5x5.5` agree to `0.000 A`, `1.88 A` outer coarse-step shift at `5.0x4.5`); full domain/soil generalization unverified. |
| 17 | Supported installations, cable sizes, direct/ducted, trefoil, two circuits; IEC reference | `soilsens/src/physics/installation.py`, `experiments/coupled/iec_steady_reference.py` | `iec_steady_reference_comparison.csv` (130 Kennelly steady-state rows); `specs_phase45.json` installation matrix running | I | **Analytical Kennelly steady-state reference is benchmark only, NOT certified IEC 60287 compliance.** Screen/dielectric losses (`lambda1`, `q_diel`) remain **unsupported** in the 2D cross-section solver. |
| 18 | Literature: Bracale, Espedal, Liu, etc.; no novelty from GRU/moisture/horizon | none (documentation) | — | — | Literature comparison matrix not written. |
| 19–20 | Darmstadt reconstructions: MF_III config II (sheath), MF_IV (conductor), SF V/VI (pipe/bedding); never mix runs | `soilsens/experiments/darmstadt/mf_iii_coupled.py`, `hypothesis_tests.py`, `consolidate_darmstadt.py`; legacy `reconstruct_darmstadt.py` | `darmstadt_all_configs_master.csv`, `mf_iii_summary_*.csv`, `hypothesis_*.csv` | I | **Only MF_III config II is run with the new coupled solver.** `hypothesis_tests.py` (`24–336 h` calibration -> `336–648 h` holdout) is a within-run diagnostic, **not** independent-experiment validation. `MF_IV` and `SF V/VI` retain legacy thermal-only 2D results. |
| 20.12 | MF_III coupled results: sand/silt/loam sheath MAE | same | base2 liquid_vapour: silt 9.85, sand 21.12, loam 29.06 C (V4: 11.86, 21.48, 30.23, from code not in the repo) | NV only | Systematic negative bias; sand drying not reproduced (0.0004 vs 0.106). **No physical validation is claimed.** |
| 22.2 | Case admissibility; causal fill; no silent clipping | `physics/environment.py`, `scripts/scan_admissible_cases.py` | `results/coupled/case_admissibility.csv` (536 of 727 admissible) | I | 26% of cases inadmissible (missing moisture). |
| 22.6 A | Fixed vs persistence vs GRU vs observed environment, matched | `experiments/coupled/run_matched.py`, `summarize_expanded.py` | pilot (`pilot_table.csv`, 24/24 ok); expanded `expanded.jsonl` (**203/360**), `expanded2.jsonl` (**181/320**) | I (partial) | **Note sample sizes:** in `expanded_by_env.csv` (`liquid_vapour`), `fixed_reference` (`2.886 A`) has `n=8` (`CO_Montrose` failed) vs `n=9` for `persistence`/`GRU`/`LGBM`; use `expanded_contrasts.csv` (`n=8` paired `fixed` vs `GRUens_V3`: `2.886` vs `0.960 A`). `observed_future` is a model reference, not measured ampacity. `SD_Pierre_24_S` stalled `ordinary`/`rain` cases. |
| 22.6 B | V1–V4 forecast moisture ablation & `+PM` controls through the same solver | `specs_expanded*.json`, `phase45` `pure_temp_ablation_pm.csv` | `expanded_by_env.csv`, `expanded_contrasts.csv`, `pure_temp_ablation_pm.csv` (`20/20 ok`) | I + NV | `GRUp_V3` vs `GRUp_V3+PM` yields **`0.000 A` difference** (`1.031 A` MAE vs `observed_future` ref). Learned moisture skill does not drive the ampacity gain; temperature forecasting does. |
| 22.6 C | Thermal-only vs liquid vs liquid+vapour under matched conditions | `PHYSICS` in `run_matched.py` | `phase45/physics_feedback_comparison.csv` (`40/40 ok` across 5 strata x `GRUp_V3+PM` & `observed_future`) + `expanded_coupling_effect.csv` | I + NV | `liquid_only` vs `liquid_vapour` <= `0.30 A`; adding `thermal_liquid` <= `0.53 A`; `liquid_vapour - thermal_only` spans `+1.34 A` (dry `RI_Kingston`) to `-11.28 A` (moist `CO_Montrose`). |
| 22.6 D | Installation comparisons (depth, size, backfill, ducts, mutual heating) & SDG 13 climate stress | `installation.py`, `experiments/coupled/iec_steady_reference.py`, `specs_phase45.json` | Valid: `phase45/{engineering_installations*,climate_stress_sdg13*,surface_rain_evap}.csv`; Caveated: `phase45/loading_and_warmup.csv` | I + NV (**warm-up & shape invalid / require rerun**) | Valid `phase45` installation, surface, and SDG 13 warming/drying results preserved (`52562f3`). **Caveat in `loading_and_warmup.csv`:** `run_matched.py` ignores `spec["pre_h"]`, so `warmup_{48h,144h}` repeated `96 h` (`I*` identical); `shape_*` runs failed (`no_upper_bracket`). Warm-up duration and loading-profile experiments are **NOT scientifically verified and require correction and rerunning**. Screen/dielectric losses unsupported in 2D solver. Kennelly steady-state CSV is non-certified reference only. |
| 22.7 | Uncertainty sources separated | `results/coupled/sens_table.csv`, `mesh_*`, `interval_coverage_*.csv`, caveated `phase45/{uncertainty_residuals_*,ranking_stability}.csv` | one-at-a-time ranges on 3 cases (`sens_table.csv`), mesh footprint (`mesh_footprint_comparison.csv`), purged interval coverage (`eval_all`/`eval_spell`), and caveated `ranking_stability.csv` / `uncertainty_residuals_*.csv` | partial (**residual draws require rerun**) | Seed variability (forecast) is separate (`seed_variability.csv`). Forecast interval coverage uses purged 2017 `val` residuals (`interval_coverage_*.csv`). However, residual-trajectory propagation in `uncertainty_residuals_*.csv` and `forecast_res_hot` in `ranking_stability.csv` hit the `residual_pool()` unpurged protocol mismatch and are **NOT scientifically verified** (nominal & `k±15%` ranking rows unaffected; require rerun of `forecast_res_hot` after fix). |
| 14.2, 21.4 | Claim discipline | `PROGRESS.md` | — | — | Withdrawn claims (82% headroom, 86–145% ampacity gain) are not reused anywhere. |
| 23 | Data package, dictionary, manifests, reproducibility | partial | `soilsens/DICTIONARY.md` (known stale path), `PROGRESS.md` | partial | Source manifest and dataset v1.1/QF12–17 flags not regenerated. Air temperature / radiation / humidity are present in the 22-column `.npy` archive (used as GRU context), not recovered from raw NOAA files. |

## What the evidence supports (and does not)
- **Numerical verification:** hydraulic Jacobian exact to ~1e-10, conservation tests, regression tests; 91+ passing tests (re-run before release).
- **Experimental validation:** none. MF_III sheath errors 9.9 / 21.1 / 29.1 C; sensitivity studies move them by at most ~3 C.
- **Forecasting:** temperature GRU beats persistence and LightGBM on the common mask (`eval_all` pooled MAE `0.633` purged / `0.629` 3-seed ens vs `1.076` persistence vs `0.711–0.718 °C` LGBM) and on the 716-event benchmark (`GRUp_V3` 20 cm `0.579` vs `C2` `0.941 °C`), and transfers to 6 excluded stations (`0.838` vs `1.435 °C` persistence). On moisture (`eval_all`), **persistence (`0.01039 m³/m³` MAE) beats all learned models on MAE**, while `LGBMp_V4` edges persistence slightly on pooled **RMSE (`0.02281` vs `0.02337`)**.
- **Engineering effect sizes:** `GRUp_V3` vs `GRUp_V3+PM` differs by `0.000 A` (joint moisture adds no ampacity benefit over persistence moisture); local moisture coupling changes $I^*$ by `+1.34 to -11.28 A` across 5 strata; `+4 °C` warming lowers mean $I^*$ by `-16.02 A` across 5 reference cases. `warmup_{48h,144h}`, `shape_*`, and purged `uncertainty_residuals` require runner fixes before their findings are valid.
- **Contribution:** not demonstrated.

## Post-audit numerical contracts — 17 December 2026

The physical corrections and new regression/evaluation records are described in [PHYSICS_CORRECTIONS.md](docs/PHYSICS_CORRECTIONS.md) and [the new MF_III result register](results/darmstadt/post_audit_20261217/experiment_summary.csv). V4 16.6-16.8 now have explicit material/mixture enthalpy, liquid-plus-vapour mass history, phase-face fluxes, nonlinear/local-budget acceptance, transactional state and resolved thermal brackets. Their level is I/NV for the stated reduced equations. V4 experimental reconstruction remains **not EV**: nominal source-based cases still substantially underpredict temperatures/drying. Source/initial/sensor limitations and optional surface/constitutive assumptions remain. The unavailable exact V4 continuation is not claimed as reproduced.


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


## Final V4 physical traceability update

| V4 scope | Current evidence and limit | Level |
| --- | --- | --- |
| 16.7 hydraulic transport | Conservative liquid/vapour mass, complete implicit derivatives, local/global acceptance, owned material state; dry tail/Cass remain explicit scenarios | I / NV, not EV |
| 16.8 thermal coupling | Conservative phase-face and boundary enthalpy, vapour storage, guarded sequential coupling and rollback; no fitted source multiplier | I / NV, not EV |
| 20.11 source reconstruction | Original workbook reconciled; SF/MF IV/MF III kept separate; full available MF III 840 h uses same-run current/weather and declared geometry/initial fields | Reconstruction with source limitations |
| 20.12 experimental agreement | Large default thermal errors and inadequate electrical-heating drying remain; conditional Cass success does not transfer to complete field agreement | Not EV |
| 20.13 numerical checks | 151-test suite, full 2 mm sand case, separate locked-field timestep check, verified old/current saved-state continuation; failures remain explicit | NV for stated equations and tested intervals |
| 20.14 further physics | Primary literature reviewed; no unidentifiable film/contact/clay fit is adopted; coincident soil T, dry K, sensor support and surface forcing remain decisive missing evidence | Open physical discrepancy |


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
