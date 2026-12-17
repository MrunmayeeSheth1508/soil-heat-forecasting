from pathlib import Path
import json,shutil,subprocess
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');b=r/'soilsens/results/darmstadt/continuation_20261217'
note='''# Continued implementation checkpoint

The persistence-versus-GRU runner bug is fixed. Each mode now requests its own forecast; the saved audit verifies identical observed histories and distinct futures (maximum difference 5.78947 C and 0.0630329 moisture fraction for the reference issue). The assessment service already selected modes correctly. The old correction_20261217/engineering_modes persistence rows actually used GRUp_V3 future fields: their persistence labels and persistence-versus-GRU conclusions are invalid. They remain untouched. Fixed-reference, trained and separately retrospective inputs were not affected by this mode-selection error.

The matched runner's uncertainty protocol bug is fixed separately. Purged model predictions now use 2016-2017 development targets with all 72-hour targets ending before 2018, complete joint temperature/moisture masks, explicit model/variant matching and signed observed-minus-predicted trajectories. In this checkout the purged val cache is absent; raw original validation targets are filtered by the exact original purging rule (6674 rows, 37 removed), paired with saved purged predictions. There are 4131 complete joint trajectories. No historical predictions or evaluation-period residuals enter this pool. Draws and their source rows/hashes are saved. Existing historical uncertainty results remain invalidated, not overwritten.

New tests: two input-selection tests and three residual-protocol tests pass. The 13-test angular/integral/input subset also passes. The complete updated suite is running; its log is numerical_tests.txt. Full numerical verification of the physical solver at the preceding checkpoint was 177 passing tests. No conservation/validity guard or source multiplier changed.

Full-record MF IV angular/integral transfers have completed for EVU/PV across four materials. Matched conductor MAE (C), old baseline -> angular/integral: EVU sand 3.4332 -> 1.4925; silt 4.9347 -> 2.9316; loam 29.2820 -> 26.9724; fluidized backfill 3.0256 -> 1.2249. PV sand 4.2639 -> 3.0919; silt 4.9096 -> 3.6961; loam 15.7995 -> 14.4127; fluidized backfill 3.2038 -> 2.3989. These match full 24-120 h observation masks. Mean physical conductor temperature is the historical primary observable; individual conductors and hotspot sensitivities are saved separately. The supplied conductor series does not identify one conductor/azimuth. No sheath/pipe target substitution.

ACTIVE: constant-loading transfer, harmonic ablations, full 840-hour sector/mesh/timestep checks, coupled MF III prehistory, silt/loam checks, fine-grid rain/rewetting, angular/integral forecast-to-ampacity, purged residual propagation, 48/144-hour warm-ups, +PM, installation and declared material scenarios. See batch1_retry1, batch2 and batch3/jobs.json; execution registers record completed subprocesses. First batch was externally interrupted during the tool-environment reset; all partial states and completed cases are retained under original paths. Restart outputs have fresh paths. No partial run is scored as a completed full experiment.

Regenerate plots/tables using `python soilsens/experiments/darmstadt/consolidate_continuation.py --root .`. Requests, source snapshots, environmental CSVs and accepted-state checkpoints identify each numerical run. Model options remain explicit: angular Fourier cable layers, conservative integral liquid mobility, Cass .01 sand scenario, published thermal-liquid gain7 for sand, nominal gain1 for fine materials, conductive-reference20 C scenario. They are not a universally validated parameter preset. Loam errors remain large. No field validation or operational ampacity certification is claimed.
'''
(b/'CONTINUATION_STATUS.md').write_bytes(note.encode())
for rel in ['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md']:
 p=r/rel;old=p.read_text();prefix='''# Active continuation — runner corrections and angular transfer

See [CONTINUATION_STATUS.md](results/darmstadt/continuation_20261217/CONTINUATION_STATUS.md) for the current active stage. Persistence-versus-GRU input selection and purged residual propagation are corrected and regression-tested. Earlier persistence comparison rows from corrected_engineering.py are invalidated as labelled: both used GRUp_V3 future fields. Full EVU/PV angular/integral conductor transfers are complete; convergence, prehistory and integrated engineering batches remain active. The new complete numerical suite is running. Earlier statuses below are historical checkpoints.

---

''';p.write_bytes((prefix+old).encode())
paths=['soilsens/experiments/coupled/corrected_engineering.py','soilsens/experiments/coupled/run_matched.py','soilsens/experiments/coupled/engineering_extensions.py','soilsens/experiments/coupled/run_continuation_batch.py','soilsens/experiments/darmstadt/correction_transfer.py','soilsens/experiments/darmstadt/electrical_correction_screen.py','soilsens/experiments/darmstadt/consolidate_continuation.py','soilsens/src/forecasting/development_residuals.py','soilsens/tests/test_engineering_inputs.py','soilsens/tests/test_development_residuals.py','soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md',str((b/'CONTINUATION_STATUS.md').relative_to(r))]
for name in ['batch1_retry1','batch2','batch3']:
 paths.append(str((b/name/'jobs.json').relative_to(r)))
paths.extend([str((b/'engineering_angular_modes_retry1/forecast_input_audit.json').relative_to(r))])
subprocess.run(['git','add','--',*paths],cwd=r,check=True)
subprocess.run(['git','diff','--cached','--check'],cwd=r,check=True)
subprocess.run(['git','commit','--quiet','-m','Fix persistence input selection and purged residual propagation; launch angular transfer checks'],cwd=r,check=True)
subprocess.run(['git','push','origin','HEAD:refs/heads/codex/physics-audit-corrections'],cwd=r,check=True)
print(subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True))
