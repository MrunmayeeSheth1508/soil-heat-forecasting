# V4 current evidence register

Generated UTC: 2026-12-17T18:27:55.746345+00:00. Completed experiments, physical accuracy and remaining scope are separate.

| Priority | V4 | Requirement | Current status | Limitation |
|---|---|---|---|---|
| 1 | 22.2;23.1 | Archive QC, physical masks and time alignment | completed_audit | QC audit is not sensor calibration. |
| 1 | 24.6.2;24.6.6 | Purged chronology and development-only preprocessing | implemented_and_executed | Retrospective2018–2021 evaluation was already familiar; not prospective confirmation. |
| 1 | 24.6.3;24.6.5 | GRUV1–V4 three-seed training and nested feature ablations | completed_bounded_runs | Some runs hit epoch cap. No all-development final refit or convergence guarantee. |
| 1 | 24.6.2;24.6.7 | Original measurement masks and ages | executed_separate_negative_study | Twelve new fits not promoted after worse development scores; static site features remain absent. |
| 1 | 24.6.4 | LightGBM comparator | completed_adapted_representation | Eight lead anchors/80regressors; direct720regressor specification remains unexecuted. |
| 1 | 24.6.6 | Blocked temporal and excluded-station transfer | completed_declared_folds | Two temporal folds; six-station exclusion. Not universal geographic transfer. |
| 1 | 24.6.6;24.6.7 | Original716events,99clusters and paired benchmark | completed_retrospective_comparison | Operational environmental conduction and future-boundary RECON remain distinct. |
| 1 | 22.6;24.6.5 | Joint learned moisture versus persistence moisture | completed_comparison | Learned moisture does not consistently beat persistence; PM/VM carry distinct provenance. |
| 1 | 22.7 | Forecast uncertainty through engineering model | completed12scenario_paths | Empirical paired development residuals, not physical uncertainty or ampacity confidence interval. |
| 0 | 16.2;16.3;22.3 | Cable losses, multilayer storage, angular thermal spreading | implemented_and_numerically_verified | General screen/dielectric losses remain unsupported where the construction requests them. |
| 0 | 16.5;16.6;16.7 | Moisture properties, dry tail, liquid/vapour conservation | implemented_with_material_scope | Sand-specific Cass/gain7/decomposition are explicit study assumptions, not universal defaults. |
| 0 | 16.7;22.3 | Apparent/conductive conductivity convention | tested_scenario_not_identified | Reference20C is an explicit measurement-temperature scenario; material-specific convention remains uncertain. |
| 0 | 20;22.3 | MFIII sand electrical heating and drying | completed_original_initialization_controls | Closed-water1mm64sector5.78C/76.5% is distinct from rainfall and issue-water conditioning. |
| 0 | 20;22.3 | MFIII silt and loam discrepancies | unresolved_physical_accuracy | Silt/loam errors are not solved by sand-specific coefficients or matched model-reference forecasting scores. |
| 0 | 20;22.3 | MFIV constant/variable conductor transfer | completed12supplied_configurations | Constant-load silt/loam remain inaccurate; observational matching convention and hotspot sensitivity stay explicit. |
| 0 | 20;22.3 | SF V/VI conductor and pipe; conditional versus full | completed_archived_experiments_consolidated | Full thermal runs use specified cross-run moisture; conditional runs supply future measured pipe temperature. Not all SF errors are below4C. |
| 0 | 16.4;22.3 | Full840h cable spatial/angular/timestep controls | completed_declared_controls | Does not imply every material/domain/installation is converged. |
| 0 | 16.7;22.3 | Rainfall surface resolution and local evaporation | partial_convergence | 10/20mm840h runs complete; moisture-front sensitivity remains.15minute control is separately tracked. Experimental boundary variant is isolated. |
| 0 | 22.4;22.7 | Prior-loading and warm-up sensitivity | completed_representative_scenarios | 48/96/144h initialization effects are not forecast uncertainty; unknown experimental prehistory remains. |
| 0 | 22.4 | Declared native-moisture initialization time | corrected_and_verified | Unused older override history formerly shifted the controlled peak by0.643429C; after correction the discrepancy is0.0C. Issued exact-window population remains unchanged. |
| 2 | 22.2;22.4 | Pierre station material and porosity reconciliation | unresolved_station_assignment | Clay-rich station is not identified by Darmstadt sand proxy; missing density/porosity cannot be invented. |
| 2 | 16.7;22.5 | Bounded nested work, rollback, durable restart and corruption redo | implemented_and_verified | Refusals and unresolved thermal brackets never become successful currents. |
| 3 | 22.6 | Distinct forecasts with matched observed histories | frozen_and_verified | 20stratified cases become14input-admissible and12supported nine-mode fixed comparisons. |
| 3 | 22.6 | Full72h fixed-current matched population | completed126assessments | 108successes,18wet-property-range refusals. Model-reference differences, not measured cable error. |
| 3 | 16.8;22.5 | 45whole-horizon ampacity searches | active_45_complete_36_successful | Retain all failed/pending cases. Five bounded workers; refined brackets and +1A checks required. |
| 3 | 22.5;22.6 | Forecast-derived currents replayed under observed environment | active_complete_receipts_only | Retrospective model-reference limit exceedance, not measured ampacity or safety certification. |
| 4 | 16.8;22.5 | Declared fixed waveform actually applied | corrected_and_tested | Frozen constant-load population retains the exact old service bytes; no journal identity is weakened. |
| 4 | 16.8;22.5 | Whole-horizon cyclic multiplier limit | completed_ok | Fixed750A-RMS cyclic trajectories are diagnostic proposed loads, not permissible ratings. |
| 4 | 16.8;22.3;22.5 | 7.5minute postverification of rated waveform | completed_passes_finer_timestep | If the finer check exceeds90C, the original current is not declared finer-verified; a separate refined search is preserved. |
| 4 | 17;22.6 | Single, trefoil, ducted and two-circuit geometry; catalogue sizes | completed_representative_scenarios | One frozen environment and declared sand installation; not a complete factorial material/installation matrix. |
| 4 | 17;22.5 | Two-circuit whole72h permissible current | completed_verified_search | 523.548A per conductor;90C criterion; specified construction and assumed prior load. |
| 4 | 17;22.6 | Circuit-spacing effect with controlled trench/domain | completed_controlled_comparison | 450A/conductor; gap0.3→0.6m changes peak−4.149C. Combined default-trench scenario remains separate. |
| 4 | 16.7;22.6 | Thermal/liquid/vapour feedback ablations | completed_latest_forecast_scenarios | Entire prehistory follows each ablation. Conductive-reference convention retained; no latent contribution added back. |
| 4 | 16.7;22.4;22.6 | Matched surface-enabled rain information experiment | completed_attempts | Same2cm grid and observed history. Future rain is unavailable in deployable GRU mode; observed with/without rain isolates rain information. Epot0is explicit, not measured evaporation. |
| 4 | 22.6;22.7 | Full material/climate/initial-state factorial and uncertainty | partial | Representative historical scenarios exist; no complete current matched matrix or probabilistic physical uncertainty. |
| 5 | 21.1;24.5 | Preserve original inverse-soil research and negative findings | preserved | Identifiability failures and original inverse-study results are not replaced by forecasting scores. |
| 5 | 23.1;24.4 | Exact sources, commands, accepted states and branch checkpoints | implemented_active_checkpoints | Live working tree changes during computation. Main is never merged; final synthesis remains open. |

The CSV contains checked evidence paths for every row. Current counts remain in AMPACITY_PROGRESS.json. No incomplete prefix is scored; historical reports/results remain preserved.