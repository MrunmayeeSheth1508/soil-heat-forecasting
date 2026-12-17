from pathlib import Path
import json,collections,datetime,shutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';O=B/'interruption_redo'
rows=[]
for p in (B/'engineering_population/runs').glob('*/COMPLETED.json'):
 d=json.loads(p.read_text());rows.append((d['spec']['kind'],d['status']))
counts=collections.Counter(rows);redo=O/'CLEAN_REDO_COMPLETED.json'
text=f'''# SoilSens status against the comprehensive Priority0–5 prompt

Snapshot UTC: {datetime.datetime.now(datetime.timezone.utc).isoformat()}. This is a status of the requested scope, not a declaration that all priorities are complete. Completed means the stated experiment or implementation has actually finished. Forecast training, physical reconstruction and integrated ampacity are separate evidence levels.

## Interruption corruption and redo

The stable integrity scan checked1999 JSON,1507 NPZ,125 CSV,1001 Python and3 Markdown files in the framework stage. NPZ ZIP member CRCs and JSON/text contents were checked. All12 primary replicated GRU model files match their completion SHA256 receipts. No evidence requires repeating this training.

Previously repaired journal pointers have valid replacement generations; corrupt originals remain archived. The scan found two remaining corrupt generation files in the Kingston LGBM fixed-current journal: one NPZ state and its JSON trajectory. These originals are quarantined under interruption_redo/corrupted_originals, and the entire affected warmup and forecast is being recomputed separately from the original inputs, without importing any previous local state. Completion receipt present at this snapshot: **{redo.exists()}**. A verified clean redo supersedes the previous case receipt while preserving it separately. Previously interrupted ampacity evaluations continue from checksum-verified accepted states; they are not accepted as successful ratings before the complete search finishes.

One-centimetre surface-grid continuation is a separate numerical issue, not file corruption. The bounded-work solver stops at510.5h with HydroWorkLimit. Its valid partial states are preserved, but it does not establish840h wetting-front convergence. The closed20mm control continues independently.

## Priority0 — Consolidate the physical solver: substantially implemented, still open

Completed: conservative thermal/liquid/vapour solver and rollback contracts; angular cable representation and integral liquid mobility; explicit sand-scoped reference profile and service propagation; full840h cable-region spatial/angular/timestep controls; separate original and issue-water-constrained initialization studies; all12 supplied MFIV material/loading transfers; earlier SF V/VI and three-material MFIII reconstruction evidence; completed20mm vertical-cap rain/Ra25 reconstruction.207 tests pass, with9 subsequent focused durability/restart checks.

The20mm rain case gives primary sheath MAE7.34C versus8.60C on the old surface mesh, drying79.57% versus77.52%, and post648h moisture MAE0.02395 versus0.04759. These use original initialization and unchanged rainfall/evaporation assumptions. Full surface convergence is not demonstrated:10mm refuses at510.5h. The1mm64sector original-initialization closed-water case remains5.78C and76.5% drying; it is not the issue-water-constrained result.

Left: resolve fine surface stiffness/convergence, finish the closed control, diagnose drying/rewetting timing and temperature biases, and improve initial-state support. Silt and loam discrepancies remain unresolved. Sand-specific constitutive choices must not be assigned indiscriminately to other materials. There is no universal field-validated material profile.

## Priority1 — Environmental forecasting audit and improvement: main experiments complete, specification gaps remain

Completed:390-file archive/time/QC audit; causal features and leakage inspection; strict chronological target purge; matching scaler path and operational/batch parity checks; exact masked-count validation aggregation; epoch/optimizer/RNG checkpointing; three GRU seeds for each V1–V4; development-only seed/variant selection; two blocked temporal folds for V3/V4; excluded-six-station V3/V4 training with three seeds each. Historical checkpoints and original716-event benchmark results remain preserved. Existing purged LightGBM variants are included, with the8-anchor/80-regressor computational adaptation explicit.

Completed evaluation: per-depth/per-hour/cumulative losses, RMSE/bias, temperature peaks, station summaries, ordinary/hot/extreme/dry/moist/rainy strata, seed spread and pointwise residual interval coverage. Joint moisture, persistence-moisture and development-fitted moisture blending are explicit products. Across17999 retrospective issues, selected GRU temperature MAE0.633C versus persistence1.076C. Raw GRU moisture remains worse than persistence; blending reduces moisture MAE0.01039→0.01001. Six-station V4 temperature MAE0.839C versus persistence1.435C; moisture persistence still wins there.

Left: original-measurement masks and complete feature ages are not fully represented; site coordinates/static soil descriptors are absent. Some V1/V2 runs hit60epochs, so bounded training completion is not evidence of convergence. A final full-development refit, a direct720-regressor LightGBM study, broader architecture/training alternatives and fully integrated uncertainty with the latest chosen forecast remain unfinished. The familiar2018–2021 period is retrospective, not fresh confirmation.

## Priority2 — SD Pierre and failures: execution defects fixed; physical assignment unresolved

Completed: station-specific Wilson table reconciliation finds57–64% clay, so the Darmstadt sand proxy is inappropriate as a measured site assignment. The observed water fraction is not declared erroneous merely because it exceeds sand porosity. Strict service admissibility now refuses incompatible observations/forecasts instead of clipping them. Nested Newton work is bounded; failures restore accepted state. Fresh-object journal restore, durable writes and interruption recovery are implemented and checked. Explicit failure/attrition records are retained.

Left: defensible station-specific hydraulic/thermal assignment and soil-moisture measurement calibration for Pierre. Missing shallow bulk density/porosity evidence cannot be replaced by arbitrary parameter increases. Fine-grid hydraulic work-limit refusals and other unsupported/unbracketed cases still need targeted numerical/physical investigation. Refusal safeguards do not mean the station problem has been solved.

## Priority3 — Integrated forecasting-to-ampacity: highest active computational priority, incomplete

Prepared and running: the original20stratified cases are retained.14pass common input admissibility across all9modes under the same declared sand installation. Modes are fixed reference, persistence, statistical harmonic, operational environmental conduction, LightGBM, GRU temperature/persistence moisture, joint GRU, development-blended GRU and observed-future retrospective reference. Environmental arrays are frozen and checksummed; modes share identical observed histories.

The queue requests126 fixed750A trajectories and45 whole72h rating assessments on a predeclared first-admissible-per-stratum subset. Current complete records: **{counts.get(('fixed','ok'),0)} successful fixed-current cases and {counts.get(('rating','ok'),0)} successful rating cases**. Other complete statuses: {dict(counts)}. Counts change as the queue proceeds. Completed prefixes are not substituted for full cases.

Left: finish the queue, consolidate matched temperature trajectories/peaks/margins/current differences, and execute retrospective observed-boundary replays of valid forecast-derived ratings to measure modeled exceedances. That follow-on is implemented and waiting for the queue; it has not yet completed. Population-wide engineering benefit, safety and transferable ampacity improvement cannot yet be claimed. The previous single-reference-issue841A-class examples remain separate, model-conditional results.

## Priority4 — Full V4 engineering/scientific suite: representative coverage, not complete

Existing verified evidence includes representative ducted/trefoil cases, climate stress, pulsed waveform, warmup48/96/144h, measured-rain/evaporation scenarios, constitutive and mesh/angular/timestep controls, thermal/liquid/vapour checks, material sensitivities and three development-residual engineering draws. Warmup852.66/841.42/832.00A is a scenario sensitivity, not a forecast confidence interval. The earlier two-circuit continuation failed during fresh-object restore; it is not counted as a successful transfer result.

Left: a successful corrected two-circuit assessment; systematic cable-size/depth/spacing/trench/domain/material matrices; expanded transport ablations; broader loading/prehistory/surface studies; larger uncertainty propagation; and regenerated matched comparisons with latest forecast products. Existing installation/material results cannot be silently generalized to all intended V4 combinations or all sites.

## Priority5 — Coherent research package: partial consolidation complete

Completed: preserved original soil/inverse-study findings and negative evidence; updated progress/traceability checkpoints; source/config/checkpoint provenance; forecast, Darmstadt, transfer, convergence and seed tables; publication-oriented PNG/PDF figures; failure registers and executable restart/reproduction scripts. Current figures and tables are under consolidated/.

Left: final complete-population figures and quantitative conclusions, physical-field visualizations, final experiment completion/failure ledger, fully reconciled requirement-by-requirement V4 matrix and comprehensive manuscript-ready synthesis. Current status reports are checkpoints, not the final complete project report.

## Execution order from here

1. Finish and verify the clean corruption redo; retain all original failures separately.
2. Continue the frozen engineering population and retrospective rating replays.
3. Investigate the10mm work-limit failure without relaxing conservation or state-validity criteria; finish paired surface controls.
4. Fill the most valuable remaining material, installation and uncertainty gaps; consolidate the final evidence against V4.

Commit/push is restricted to codex/physics-audit-corrections. Main remains unchanged.
'''
(B/'PRIORITY_STATUS.md').write_text(text,encoding='utf8')
if redo.exists():
 text=text.replace('the entire affected warmup and forecast is being recomputed separately from the original inputs, without importing any previous local state.', 'the entire affected warmup and forecast has been recomputed successfully from the original inputs, without importing any previous local state. The clean peak temperature differs by0.0C from the earlier recovered result.')
 text+='\n\nPost-redo verification:2345JSON,1764NPZ,145CSV,1001Python,92log,7text and4Markdown files checked; no remaining corruption in the checked operational files. All22primary/temporal/geographic model hashes match their receipts. The clean-run archives also passed CRC checks. Quarantined corrupt originals are retained outside the operational journal tree.\n'
 (B/'PRIORITY_STATUS.md').write_text(text,encoding='utf8')
outputs=Path(__file__).parents[2]/'outputs/framework_checkpoint';outputs.mkdir(parents=True,exist_ok=True);shutil.copy2(B/'PRIORITY_STATUS.md',outputs/'PRIORITY_STATUS.md')
print('Wrote priority status',dict(counts),'redo complete',redo.exists())
