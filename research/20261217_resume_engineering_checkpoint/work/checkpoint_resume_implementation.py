from pathlib import Path
import subprocess,json
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');b=r/'soilsens/results/darmstadt/continuation_20261217'
text='''# Active resumed execution

The battery checkpoint 63c7c1a is confirmed on origin. Completed cases were skipped. Checked resume adapters restore partial physical records with strict configuration/SHA checks and exact prefix/state observable matching. Angular/integral closed and surface-water replay agrees with uninterrupted execution. Currently active: resume_physical, resume_engineering and fine_convergence; each jobs.json is authoritative. Do not restart original full batches.

Updated complete suite: **189 passed in204.68s** (numerical_tests_resumed.txt). New tests cover physical prefix consistency, exact resumed fields and water/surface ledgers, interrupted search candidates, irregular load events without inserted timesteps, completed warmup reuse, input mismatch refusal, zero-start waveform cache separation and duplicate installation filtering.

Engineering now persists warmup and candidate states, trajectory prefixes and checksummed generation pointers every12 simulated hours. Source/config/environment/material/scenario/load shape/search settings bind each journal. For interruption, rerun the exact engineering command and output directory with --resume; completed mode/variants are skipped and the search journal resumes from accepted state. Never reuse a journal after changing inputs/source; preserve it and use a new directory. Physics and numerical guards were not relaxed. The two residual draws completed before the battery pause were preserved, not repeated.

Physical --resume-state, --resume-sha, --resume-records and --resume-issue are supported by electrical_correction_screen.py and correction_transfer.py. Requests in resume_physical/jobs.json include the exact inherited files. New outputs combine only accepted prefix rows with resumed suffixes. Prefix step-budget maxima were not serialized by old runners: this limitation is explicit in numerical_budget_scope. Future accepted checkpoints include accumulators.

All12 angular/integral MF IV records finished before the pause. The remaining angular/harmonic material/loading cases have now finished as well. Reproduce updated tables with consolidate_continuation.py and controlled single-factor increments with pairwise_convergence.py. The latter evaluates the union of both time grids; this resolves short transients missed by the older coarse-grid-only difference table. Do not quote the earlier timestep maximum as a full union-grid bound.

Added full840h1mm32/64sector and2mm32sector0.25h controls to assess remaining angular/interface discretization. No numerical option is selected by minimum measured MAE. Silt/loam temperature/drying discrepancies remain, and their paired prehistory change did not fix them. No field validation or operational ampacity certification is claimed. Main remains unchanged.
'''
(b/'RESUME_CURRENT.md').write_text(text,encoding='utf8')
prefix='''# Active resumed implementation checkpoint

**189 tests pass.** Battery recovery and per-candidate engineering persistence are verified. See [RESUME_CURRENT.md](results/darmstadt/continuation_20261217/RESUME_CURRENT.md). Completed cases are skipped; remaining physical, fine-convergence and engineering jobs are active. Earlier pause/status entries below are historical. Main is unchanged.

---

'''
for rel in ['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md']:
 p=r/rel;p.write_bytes((prefix+p.read_text(encoding='utf8')).encode('utf8'))
files=['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md',str((b/'RESUME_CURRENT.md').relative_to(r)),str((b/'numerical_tests_resumed.txt').relative_to(r)),str((b/'numerical_tests_resumed_error.txt').relative_to(r))]
for directory in ['soilsens/src/assessment','soilsens/tests']:
 files += [str(p.relative_to(r)) for p in (r/directory).glob('*.py')]
files+=['soilsens/src/physics/coupled.py']
files += [str(p.relative_to(r)) for folder in ['soilsens/experiments/coupled','soilsens/experiments/darmstadt'] for p in (r/folder).glob('*.py')]
files += [str(p.relative_to(r)) for p in (b/'source_snapshots').rglob('*') if p.is_file()]
for name in ['resume_physical','resume_engineering','fine_convergence']:
 files += [str(p.relative_to(r)) for p in (b/name/'executed_source').rglob('*') if p.is_file()]
 files += [str((b/name/'jobs.json').relative_to(r)),str((b/name/'executed_source_sha256.json').relative_to(r))]
files += [str(p.relative_to(r)) for p in (b/'matched_evaluation').glob('*') if p.is_file()]
# Select immutable completed per-case files only; leave active state files alone.
for directory in b.glob('continued_mfiv*'):
 for p in directory.glob('mfiv_*.json'):
  if p.name.endswith('_config.json'):continue
  d=json.loads(p.read_text(encoding='utf8'))
  if 'completed_end_h' in d:
   files += [str(f.relative_to(r)) for f in directory.glob(p.stem+'*') if f.is_file()]
for i in range(0,len(files),70):subprocess.run(['git','add','--',*files[i:i+70]],cwd=r,check=True)
subprocess.run(['git','diff','--cached','--check'],cwd=r,check=True)
subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','commit','--quiet','-m','Resume accepted physical states and persist ampacity search progress; verify 189 tests'],cwd=r,check=True)
print(subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True),flush=True)
subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','push','origin','HEAD:refs/heads/codex/physics-audit-corrections'],cwd=r,check=True)
