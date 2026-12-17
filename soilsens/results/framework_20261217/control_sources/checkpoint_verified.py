from pathlib import Path
import shutil,subprocess,json,hashlib,datetime
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');O=R/'soilsens/results/framework_20261217'
(O/'.gitattributes').write_text('* -text -diff -whitespace\n')
dest=O/'control_sources';dest.mkdir(exist_ok=True)
for p in Path(__file__).parent.glob('*.py'):shutil.copy2(p,dest/p.name)
text='''# Framework continuation checkpoint

The full solver/framework suite passes **204 tests in96.64s**. Twelve purged GPU GRU replications (V1–V4, three declared seeds each) and matched five-depth evaluations are complete. Training has atomic epoch/optimizer/RNG restart. Some V1/V2 fits reached the60epoch cap; no convergence claim is made for capped fits. Models and predictions remain separate from historical checkpoints.

The explicit sand-only angular/integral study profile is implemented and checked; it is not a universal material preset. MFIII silt and loam discrepancies remain. Completed840h angular/spatial/timestep and issue-water initialization controls are preserved under continuation_20261217. New20mm/10mm vertical-cap rainfall/Ra25 controls continue independently with24h accepted checkpoints. The initial cap attempt was stopped and preserved after a regression exposed terminal-cell merging; the strict optional cap is corrected. Legacy grids are unchanged.

New engineering admissibility refuses environmental moisture outside the declared hydraulic proxy support before search, instead of clipping it. Shared bounded Newton-system work across nested retries restores accepted states on exhaustion. Computational refusal is not a thermal bracket or a physical infeasibility claim. The missing persistence fallback no longer borrows scoring-population moisture. Purged inference explicitly loads the matching scaler (existing scaler values are identical), with batch/operational parity checked.

Forecast development selection and moisture blending use2016–2017 only. The familiar2018–2021 period is retrospective evaluation. New registry/integrated multi-case assessment and blocked-fold expansion remain in progress; a completed forecast benchmark is not completed ampacity validation. No merge into main.
'''
(O/'CHECKPOINT.md').write_text(text,encoding='utf8')
for path in [R/'soilsens/PROGRESS.md',R/'soilsens/V4_TRACEABILITY.md']:
 s=path.read_text(encoding='utf8');prefix='# Current framework continuation\n\nSee [framework checkpoint](results/framework_20261217/CHECKPOINT.md).204 tests pass;12 purged GRU replications and new matched forecast evaluation are saved. Material-specific physics, historical results and initialization distinctions remain explicit. Rainfall mesh controls are active; broader engineering and temporal/geographic evaluation continue. Earlier statuses below are historical.\n\n---\n\n'
 if not s.startswith(prefix):path.write_text(prefix+s,encoding='utf8')
def git(*args):return subprocess.run(['git',*args],cwd=R,check=True,capture_output=True,text=True).stdout
assert git('branch','--show-current').strip()=='codex/physics-audit-corrections'
paths=['soilsens/src','soilsens/tests','soilsens/scripts/verified_training.py','soilsens/scripts/evaluate_framework.py',
 'proposal/code/07_local_ground_model/cross_section_thermal_solver.py','soilsens/experiments','soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md',
 'soilsens/models/verified','soilsens/results/darmstadt/continuation_20261217/source_snapshots',
 'soilsens/results/framework_20261217']
git('add','--',*paths,':(exclude)**/*.tmp',':(exclude)soilsens/results/framework_20261217/physical_surface/**',':(exclude)soilsens/results/framework_20261217/physical_surface_v2/**')
check=subprocess.run(['git','diff','--cached','--check'],cwd=R,capture_output=True,text=True)
if check.returncode:raise RuntimeError(check.stdout+check.stderr)
print(git('-c','gc.auto=0','-c','maintenance.auto=false','commit','-m','Verify scoped physical reference, strict material guards and twelve purged GRU replications'))
print(git('-c','gc.auto=0','-c','maintenance.auto=false','push','origin','HEAD:refs/heads/codex/physics-audit-corrections'))
print('PUSHED',git('rev-parse','HEAD').strip())
