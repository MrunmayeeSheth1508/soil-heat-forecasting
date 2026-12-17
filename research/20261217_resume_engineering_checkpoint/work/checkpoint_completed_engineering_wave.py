from pathlib import Path
import hashlib,importlib.metadata,json,subprocess,sys,datetime
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');b=r/'soilsens/results/darmstadt/continuation_20261217'
summary='''# Verified engineering checkpoint

All nine battery-resumed physical jobs are complete. Existing completed cases were skipped. The complete numerical suite passes189 tests; six restart tests subsequently pass with nonzero simultaneous rainfall/evaporation and rain-water sensible enthalpy. Detailed logs/receipts preserve these distinct verification scopes.

Latest angular/integral72h limits (same issue and250A/96h prior): persistence843.3496A, GRU841.4219A, subsequently observed environment840.4858A. Fixed-reference845.6345A. Each has resolved coarse/refined thermal brackets, complete accepted replay, peak below90C and+1A exceedance. GRU differs by0.9361A from the retrospective model reference; persistence by2.8638A. This reference is not measured ampacity. Matched legacy limits872.2723/869.3750/866.6528/865.1563A use byte-identical environmental inputs before/after. The erroneous old persistence label is not used.

Ducted angular/integral assessment:570.8984A, peak89.9735C. At750A common current: legacy/corrected peaks65.2656/66.2564C for persistence,65.8774/66.8437C for GRU. Three purged residual trajectories produce840.9538,841.9461,840.9538A; this small sensitivity sample is not a probability interval or coverage result. Warmup, material, balanced-background, moisture-ablation, trefoil and pulsed/stress cases remain active.

Sand primary24-648h: coupled96h prehistory gives4.8532C MAE/70.5897% drying, but changes issue moisture. Matching only the actual issue-time water observation gives8.0432C/52.7684% at4mm. Keep these distinct; no future target is used in the initialization root. Restored issue states show local dry layers created by electrical prehistory: mean theta in the first10mm outside jackets is0.112285 (fixed-water warmup),0.053179 (coupled96h),0.075132 (coupled96h, issue-water matched). A single remote water probe does not identify that spatial field.

The336h issue-water calibration failed to bracket the observation inside its original+/-0.03 initial-state envelope; failure retained. A separately labelled follow-up expands only the initial-state bracket within material water/porosity limits, reusing compatible previously computed warmup responses. No future temperature or water MAE selects parameters. Some adaptive records retain the legacy +/-0.03 wording in initial_water_assimilation_scope; initial_bounds_policy and initial_state_trials are authoritative for the actual expanded interval. Raw records remain untouched.

Full1mm32/64sector, fine-grid timestep and additional initial-state controls are active. Controlled convergence uses the union of both time grids; earlier coarse-grid-only maxima remain historical. All completed MFIV angular/integral and harmonic transfers are preserved. Loam discrepancies remain large; silt drying is still inadequate. No universal physical calibration, field validation or operational safety certification is claimed. Main remains unchanged.
'''
(b/'ENGINEERING_CHECKPOINT.md').write_text(summary,encoding='utf8')
prefix='''# Verified resumed engineering checkpoint

See [ENGINEERING_CHECKPOINT.md](results/darmstadt/continuation_20261217/ENGINEERING_CHECKPOINT.md) and matched_evaluation for completed angular/integral forecast, ampacity and field-transfer results. **189-test suite passes**, with strengthened nonzero-surface restart verification. Remaining controls are active; completed cases were not rerun. Earlier entries are historical. Main is unchanged.

---

'''
for rel in ['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md']:
 p=r/rel
 if not p.read_text(encoding='utf8').startswith(prefix):p.write_bytes((prefix+p.read_text(encoding='utf8')).encode('utf8'))
receipt=dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),last_full_suite='189 passed in204.68s; numerical_tests_resumed.txt',
 subsequent_nonzero_surface_replay=dict(command='python -m pytest soilsens/tests/test_resume_support.py soilsens/tests/test_search_checkpoint.py -q -p no:cacheprovider',result='6 passed in12.59s',exit_code=0,
 source_sha256={str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [r/'soilsens/tests/test_resume_support.py',r/'soilsens/tests/test_search_checkpoint.py']}),python=sys.version,
 packages={n:importlib.metadata.version(n) for n in ['numpy','scipy','pandas','torch','pytest','matplotlib']})
(b/'VERIFICATION_ENVIRONMENT.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
files=['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md',str((b/'ENGINEERING_CHECKPOINT.md').relative_to(r)),str((b/'VERIFICATION_ENVIRONMENT.json').relative_to(r))]
for folder in ['soilsens/experiments/coupled','soilsens/experiments/darmstadt','soilsens/tests']:
 files += [str(p.relative_to(r)) for p in (r/folder).glob('*.py')]
files += [str(p.relative_to(r)) for folder in ['source_snapshots','matched_evaluation'] for p in (b/folder).rglob('*') if p.is_file()]
for batchname in ['resume_physical','resume_engineering','fine_convergence','fixed_load','issue_water_assimilation','physical_initial_bracket']:
 batch=b/batchname
 files += [str((batch/'jobs.json').relative_to(r)),str((batch/'executed_source_sha256.json').relative_to(r))]
 files += [str(p.relative_to(r)) for p in (batch/'executed_source').rglob('*') if p.is_file()]
 for job in json.loads((batch/'jobs.json').read_text(encoding='utf8')):
  execution=batch/(job['id']+'_execution.json')
  if not execution.exists():continue
  directory=Path(job['args'][job['args'].index('--out')+1]);files += [str(execution.relative_to(r))]
  files += [str(p.relative_to(r)) for p in directory.rglob('*') if p.is_file() and not p.name.endswith('.tmp')]
for i in range(0,len(files),60):subprocess.run(['git','add','--',*files[i:i+60]],cwd=r,check=True)
subprocess.run(['git','diff','--cached','--check'],cwd=r,check=True)
subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','commit','--quiet','-m','Checkpoint matched angular/integral ampacity, physical continuations and initialization controls'],cwd=r,check=True)
print('COMMITTED',subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),flush=True)
subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','push','origin','HEAD:refs/heads/codex/physics-audit-corrections'],cwd=r,check=True)
