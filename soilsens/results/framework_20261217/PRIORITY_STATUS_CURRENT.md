# Current status against the comprehensive Priority0–5 prompt

Checkpoint UTC: 20261217T165810Z. This supersedes active counts in earlier checkpoints; historical evidence remains preserved. The research stage is not complete.

## Priority0 — physical solver

The angular cable/integral hydraulic sand reference remains restricted to declared sand bedding/native proxies. MFIII sand improvement and full840h fine cable mesh/angular controls are preserved, including the1mm64sector5.78C sheath-MAE/76.5% drying result under original initialization. All12MFIV material/loading transfers are preserved; several variable-load non-loam configurations are below4C, while constant-load silt and loam discrepancies remain. No other material is silently assigned sand-specific coefficients.

The 10 mm rainfall failure was traced to a row-mean evaporation limiter imposing demand on locally dry cells. Smaller timesteps alone did not resolve it. An isolated pointwise version of the existing local moisture-limitation law passes conservation/restart checks and has completed both 20 mm and 10 mm runs over all 840 hours. The 20 mm run gives primary sheath MAE 7.306 C and 80.02% drying recovery, versus 7.339 C / 79.57% with row-mean limitation. Its rewetting moisture MAE is slightly worse: 0.02426 versus 0.02395; this is retained.

The completed 10 mm run gives full 24–840 h sheath MAE 7.189 C, primary MAE 7.029 C, and 75.85% drying recovery. Over all 840 h, 20→10 mm changes sheath temperature by at most 0.657 C and probe moisture by 0.01589 m3/m3. Thus moisture-front sensitivity remains substantial. The matched 20 mm / 15-minute timestep control continues; accepted states are recorded in FOLLOWUP_EXECUTION_CHECKPOINT.json. No partial trajectory is scored as a complete experiment.

Left: complete surface convergence assessment; resolve remaining thermal/material and initialization uncertainties, especially silt and loam. Pointwise surface correction is an isolated experimental variant and has not been silently inserted into active engineering journals.

## Priority1 — environmental forecasting

Three purged seeds for each primary GRUV1–V4, blocked temporal evaluation, six-station geographic transfer, baseline/LightGBM comparisons, masks/depth/horizon/event evaluation, and the updated original716event comparison are complete. A separate12fit original-mask/age study is complete but was not promoted because its development scores worsened. Full provenance and historical models are retained. Joint learned moisture still does not reliably outperform persistence; the development-fitted moisture blend remains explicit.

The latest selected-model residual support is implemented with station/time alignment and delivered-moisture checks. All12full72h joint residual-path engineering propagations succeed; peak range79.947–80.829C at750A. This empirical spread excludes physical/model/initial-state uncertainty and is not an ampacity confidence interval.

Left: static soil/site feature support, final full-development refit policy and capped-run convergence, broader learning alternatives and the full direct LightGBM representation. Retrospective evaluation remains familiar data, not prospective confirmation.

## Priority2 — Pierre and execution failures

The corruption redo is complete: the entire affected Kingston case was reconstructed from fresh initialization, exact peak difference0.0C. Post-redo JSON/NPZ/CSV/code integrity and22model hashes pass. Restarts are durable and strictly input/material/source bound. Water admissibility and nested-work bounds remain enforced.

Pierre's station evidence is clay-rich and cannot justify assigning measured sand properties. Missing site porosity/thermal evidence is unresolved, not solved by clipping. Two wet-population cases exceed measured sand thermal-curve support and retain explicit refusals. Numerical failure does not become a permissible current.

## Priority3 — forecast-to-ampacity (main active compute priority)

All126fixed750A assessments are processed:108successes and18wet-property-support refusals. There are12complete supported nine-mode cases, with identical histories and72h windows. JointGRU trajectory MAE against the subsequently observed-environment model is0.04738C versus0.30095C persistence; peak MAE0.20032 versus0.72805C. These are model-information comparisons, not measured cable errors.

The45whole-horizon current searches have **12 complete records, 12 successful** at this snapshot. Five bounded workers now use the same frozen requests; OS locks and receipt checks prevent duplicate journal writers. Successful searches require refined thermal brackets and limit/+1A checks; no incomplete prefix is scored. 11 forecast-derived ratings already have complete observed-environment replays, and a released worker continues those in parallel. The first complete dry case has fixed-reference/persistence replays0.265/0.144C above90C, while jointGRU is0.329C below; small current differences must be read against0.5A search resolution.

Left: complete all45requests, retain refused cases, finish matched complete-climate current/peak/exceedance comparisons and replays. There is no population-wide or measured safety/ampacity claim yet.

## Priority4 — V4 engineering and scientific suite

Eleven additional full72h installation/size/depth/domain scenarios are complete. A separate controlled-spacing comparison holds trench/domain fixed:0.3→0.6m reduces peak by4.149C at450A per conductor. The full two-circuit rating continues independently. Earlier initial-history, climate, waveform, analytical/conservation and material scenarios remain preserved.

New matched transport ablations with the latest selected forecast are complete: frozen moisture76.599C, liquid-only78.986C, full coupled80.530C at750A. All use unchanged material parameters, conductive-reference convention,96h250A prehistory and72h future; prehistory itself follows each ablation, so initial states can differ. These are mechanism sensitivity experiments, not independent field validation.

Left: finish the two-circuit rating and outstanding V4 population/matrices, broader materials/transport/climate/prehistory combinations and physical uncertainty. Code inspection also identifies that fixed-current service calls carrying shape_fn do not apply that waveform; current primary population uses constant loading and is unaffected. A correction must preserve/invalidate source-bound active journals explicitly; do not count fixed-current shaped scenarios as verified until corrected and rerun.

## Priority5 — reproducibility and synthesis

New matched ampacity registers/plots retain all45requests including pending/refused cases and score only complete nine-mode groups. Installation, controlled-spacing, residual-path, physical field, forecasting, original716event, numerical convergence and MFIV material plots/tables are consolidated. Full suite214tests passes (full_verification_extended.txt), with2subsequent process-lock interruption checks passing separately. Runtime extensions have source snapshots and manifests. Main is unchanged; checkpoints target only codex/physics-audit-corrections.

Left: final completed-population figures and model-reference conclusions, full requirement-by-requirement V4 reconciliation and manuscript synthesis. This is an active checkpoint, not a declaration of completion.

Resume: read FOLLOWUP_EXECUTION_CHECKPOINT.json and AMPACITY_PROGRESS.json. Retain COMPLETED.json receipts. Engineering workers restore strictly bound journals and skip completed jobs; no completed training or full experiment needs repetition. For interrupted surface experiments use local_surface_diagnostic.py --resume-state <acceptedNPZ> --state-sha <SHA> --resume-records <progressCSV> --resume-issue <issueNPZ>, with the original h-max-y, dt and840h end in a new output directory. Preserve old partial folders and their source snapshots.
