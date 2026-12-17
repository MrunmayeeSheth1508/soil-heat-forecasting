# Current status against the comprehensive Priority0–5 prompt

Checkpoint UTC: 20261217T180940Z. This supersedes active counts in earlier checkpoints; historical evidence remains preserved. The research stage is not complete.

## Priority0 — physical solver

The angular cable/integral hydraulic sand reference remains restricted to declared sand bedding/native proxies. MFIII sand improvement and full840h fine cable mesh/angular controls are preserved, including the1mm64sector5.78C sheath-MAE/76.5% drying result under original initialization. All12MFIV material/loading transfers are preserved; several variable-load non-loam configurations are below4C, while constant-load silt and loam discrepancies remain. No other material is silently assigned sand-specific coefficients.

The 10 mm rainfall failure was traced to a row-mean evaporation limiter imposing demand on locally dry cells. Smaller timesteps alone did not resolve it. An isolated pointwise version of the existing local moisture-limitation law passes conservation/restart checks and has completed both 20 mm and 10 mm runs over all 840 hours. The 20 mm run gives primary sheath MAE 7.306 C and 80.02% drying recovery, versus 7.339 C / 79.57% with row-mean limitation. Its rewetting moisture MAE is slightly worse: 0.02426 versus 0.02395; this is retained.

The completed 10 mm run gives full 24–840 h sheath MAE 7.189 C, primary MAE 7.029 C, and 75.85% drying recovery. Over all 840 h, 20→10 mm changes sheath temperature by at most 0.657 C and probe moisture by 0.01589 m3/m3. Thus moisture-front sensitivity remains substantial. The matched 20 mm / 15-minute control has also completed all840h: full sheath MAE7.389C and drying80.046%. Versus30minutes, global sheath/conductor peak differences are0.017/0.054C; mean absolute trajectory changes0.030/0.081C. Brief conductor differences reach1.518C at shared endpoints (3.477C with coarse-output interpolation). Exact raw-current RMS bins differ by timestep; see Surface_Timestep_Endpoint_Check.csv and Surface_Timestep_Load_Events.csv. Uniform transient convergence is not claimed. Accepted states are recorded in FOLLOWUP_EXECUTION_CHECKPOINT.json. No partial trajectory is scored as a complete experiment.

Left: complete surface convergence assessment; resolve remaining thermal/material and initialization uncertainties, especially silt and loam. Pointwise surface correction is an isolated experimental variant and has not been silently inserted into active engineering journals.

## Priority1 — environmental forecasting

Three purged seeds for each primary GRUV1–V4, blocked temporal evaluation, six-station geographic transfer, baseline/LightGBM comparisons, masks/depth/horizon/event evaluation, and the updated original716event comparison are complete. A separate12fit original-mask/age study is complete but was not promoted because its development scores worsened. Full provenance and historical models are retained. Joint learned moisture still does not reliably outperform persistence; the development-fitted moisture blend remains explicit.

The latest selected-model residual support is implemented with station/time alignment and delivered-moisture checks. All12full72h joint residual-path engineering propagations succeed; peak range79.947–80.829C at750A. This empirical spread excludes physical/model/initial-state uncertainty and is not an ampacity confidence interval.

Left: static soil/site feature support, capped-run convergence (the retained-checkpoint policy is now explicit in FORECAST_SELECTION_POLICY.md), broader learning alternatives and the full direct LightGBM representation. Retrospective evaluation remains familiar data, not prospective confirmation.

## Priority2 — Pierre and execution failures

The corruption redo is complete: the entire affected Kingston case was reconstructed from fresh initialization, exact peak difference0.0C. Post-redo JSON/NPZ/CSV/code integrity and22model hashes pass. Restarts are durable and strictly input/material/source bound. Water admissibility and nested-work bounds remain enforced.

Pierre's station evidence is clay-rich and cannot justify assigning measured sand properties. Missing site porosity/thermal evidence is unresolved, not solved by clipping. Two wet-population cases exceed measured sand thermal-curve support and retain explicit refusals. Numerical failure does not become a permissible current.

## Priority3 — forecast-to-ampacity (main active compute priority)

All126fixed750A assessments are processed:108successes and18wet-property-support refusals. There are12complete supported nine-mode cases, with identical histories and72h windows. JointGRU trajectory MAE against the subsequently observed-environment model is0.04738C versus0.30095C persistence; peak MAE0.20032 versus0.72805C. These are model-information comparisons, not measured cable errors.

The45whole-horizon current searches have **39 complete records, 30 successful** at this snapshot. Bounded workers now use the same frozen requests; OS locks and receipt checks prevent duplicate journal writers. Successful searches require refined thermal brackets and limit/+1A checks; no incomplete prefix is scored. 25 forecast-derived ratings already have complete observed-environment replays, and a released worker continues those in parallel. The first complete dry case has fixed-reference/persistence replays0.265/0.144C above90C, while jointGRU is0.329C below; small current differences must be read against0.5A search resolution.

Left: complete all45requests, retain refused cases, finish matched complete-climate current/peak/exceedance comparisons and replays. There is no population-wide or measured safety/ampacity claim yet.

## Priority4 — V4 engineering and scientific suite

Eleven additional full 72 h installation/size/depth/domain scenarios and the two-circuit rating are complete. A controlled-spacing comparison holds trench/domain fixed: 0.3→0.6 m reduces peak by 4.149 C at 450 A per conductor. The two-circuit permissible current is 523.548 A per conductor, with peak 89.9808 C, refined bracket [523.548,523.804] A, and +1 A peak 90.4903 C. Earlier initial-history, climate, analytical/conservation and material scenarios remain preserved.

New matched transport ablations with the latest selected forecast are complete: frozen moisture76.599C, liquid-only78.986C, full coupled80.530C at750A. All use unchanged material parameters, conductive-reference convention,96h250A prehistory and72h future; prehistory itself follows each ablation, so initial states can differ. These are mechanism sensitivity experiments, not independent field validation.

The public fixed-current service now actually applies shape_fn, preserves event times, rejects ambiguous constant-plus-waveform loading, and binds waveform specifications into restart identity. Four new tests cover physical temperature response, event timing, exact completed restart, changed-waveform refusal, and unchanged constant-load results. The full suite now passes 223 tests. The ongoing constant-load population retains the exact previous service bytes and checksummed dependencies through framework_service.py; no accepted journal identity is rewritten or weakened. A complete 72 h constant-waveform run matches the old constant result exactly: 80.5301 C.

Three complete engineering scenarios have the same 750 A RMS / integral I²dt: constant current peaks at 80.530 C; daily 12 h at 650 A / 12 h at 838.153 A peaks at 101.549 C; daily 18 h at 700 A / 6 h at 883.176 A peaks at 110.199 C. They have identical forecast, materials and 96 h prehistory. Equal I²dt does not imply equal Joule heat with temperature-dependent resistance. The cyclic permissible multiplier at the verified15minute timestep is 0.962017, RMS 721.513 A and peak current 806.317 A, with conductor peak 89.7950 C. This is separate from the primary45constant-current searches;7.5minute postverification is retained separately. Representative engineering angular/mesh controls are also active. Failed/partial cases are not scored.

Left: finish the active searches and outstanding V4 population/matrices, broader materials/transport/climate/prehistory combinations and physical uncertainty. Full SF thermal reconstructions are preserved separately from measured-pipe conditional diagnostics: at 8 sectors SF V/VI conductor MAE is 8.49/6.65 C, while pipe MAE is 3.91/2.32 C. These do not establish universal errors below 4 C, nor are their cross-run moisture assumptions validated.

## Priority5 — reproducibility and synthesis

New matched ampacity registers/plots retain all 45 requests including pending/refused cases and score only complete nine-mode groups. Installation, controlled-spacing, residual-path, physical field, forecasting, original 716-event, numerical convergence, MFIV material, SF conductor/pipe and waveform plots/tables are consolidated. The current V4 register checks evidence paths for 37 requirement groups and distinguishes executed, partial and unresolved scope. The full suite passes 223 tests (full_verification_initialization.txt). Runtime extensions and the frozen service have exact source snapshots and manifests. Main is unchanged; checkpoints target only codex/physics-audit-corrections.

Left: final completed-population figures and model-reference conclusions, full requirement-by-requirement V4 reconciliation and manuscript synthesis. This is an active checkpoint, not a declaration of completion.

Resume: read FOLLOWUP_EXECUTION_CHECKPOINT.json and AMPACITY_PROGRESS.json. Retain COMPLETED.json receipts. Engineering workers restore strictly bound journals and skip completed jobs; no completed training or full experiment needs repetition. For interrupted surface experiments use local_surface_diagnostic.py --resume-state <acceptedNPZ> --state-sha <SHA> --resume-records <progressCSV> --resume-issue <issueNPZ>, with the original h-max-y, dt and840h end in a new output directory. Preserve old partial folders and their source snapshots.


The public service now initializes native moisture at the declared warm-up start. The controlled extra-buffer discrepancy was0.643429C and is now below1e-10C; source-bound in-flight runs were not migrated. See INITIALIZATION_CORRECTION_COMPLETED.json and CURRENT_VERIFICATION.json.


Finer waveform check: {"protocol": {"dt_h": 0.125, "pre_h": 96.0, "horizon_h": 72.0, "prior_A": 250.0, "tested_multiplier": 0.9620170593261719, "source_rating": "soilsens/results/framework_20261217/waveform_current_search/COMPLETED.json", "scope": "Full96h warmup and72h horizon with exact declared loading events. Numerical timestep only changes; physical parameters, forecast and shape amplitudes fixed. If this exposes a temperature-limit violation, a separate1h/.125h multiplier search is required and preserved. Original.25h rating is never overwritten."}, "solver_status": "ok", "tested_multiplier": 0.9620170593261719, "finer_peak_C": 89.87089911663826, "original_quarter_peak_C": 89.7950264050704, "rating_check_status": "passes_finer_timestep", "accepted_multiplier": 0.9620170593261719, "accepted_RMS_A": 721.5127944946289}
