from pathlib import Path
import psutil,json,hashlib,shutil,subprocess,datetime
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';W=Path(__file__).parent
frozen=[]
def git(*args):
 p=subprocess.run(['git',*args],cwd=R,capture_output=True,text=True)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 return p.stdout
try:
 for proc in psutil.process_iter(['cmdline']):
  try:
   if any(Path(v).name=='sustain_framework.py' for v in (proc.info['cmdline'] or [])):
    for child in proc.children(recursive=True)+[proc]:child.suspend();frozen.append(child)
  except (psutil.NoSuchProcess,psutil.AccessDenied):pass
 dest=B/'control_sources';dest.mkdir(exist_ok=True)
 for p in W.glob('*.py'):shutil.copy2(p,dest/p.name)
 states=[]
 for p in B.rglob('*accepted_state.npz'):
  states.append(dict(path=str(p.relative_to(R)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 (B/'CHECKPOINT_RUNNING.json').write_text(json.dumps(dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),accepted_states=states,
  resume='Completed training/folds skipped. Pending engineering IDs in engineering_population/specs.json; run framework_engineering.py --job ID to resume exact journals. ACTIVE_EXECUTION.json records current queue supervisor. Surface follow-up uses recorded accepted-state SHA and original issue-state/prefix paths in recovery_*/physical/jobs.json.',
  workers=[dict(pid=p.pid,command=p.cmdline()) for p in frozen]),indent=2))
 status='''# Current verified framework state

207tests pass;9subsequent durability/restart tests pass.12purged GRU replications,2blocked chronological folds and3seed excluded-six-station V3/V4 runs are complete. Matched raw, persistence-moisture and development-blended predictions, per-depth/lead/condition/peak/coverage tables and figures are preserved under framework_20261217.

The completed20mm vertical-cap rainfall reconstruction improves matched primary sheath MAE8.60→7.34C and drying77.52→79.57%. Post648h rewetting rise0.10251 versus observed0.10814m3/m3; moisture MAE0.04759→0.02395. This is a conditional rain/Ra25 reconstruction with original initialization, not a converged or validated surface model.1cm and closed20mm controls continue from accepted states. Silt/loam discrepancies and issue-water-constrained comparisons remain explicit.

The original20case population is retained;14cases pass common admissibility across9environment modes under one declared sand-installation scenario.21complete750A trajectories are currently saved; remaining fixed-current and whole72h/refined ampacity assessments continue. No incomplete or interruption-corrupted rating is accepted. Original material-transfer, prehistory, installations, uncertainty and historical result packages remain separate.

Fixed-current and current-search runs use input-bound journals. Fresh-object restore is corrected. Disk-durability recovery preserves NUL-corrupt pointers/failed cases, recovers only verifiable state/row generations, and records an explicit I/O-only signature migration. fsync precedes atomic state/pointer replacement. Completed source/model evidence and current partial states are checkpointed. Main is unchanged.
'''
 (B/'CURRENT_STATE.md').write_text(status,encoding='utf8')
 for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
  p=R/'soilsens'/name;s=p.read_text(encoding='utf8');p.write_text('# Current complete-framework continuation\n\nSee [CURRENT_STATE.md](results/framework_20261217/CURRENT_STATE.md) and [current results](results/framework_20261217/consolidated/RESULTS_CURRENT.md).207tests plus9durability/restart checks pass. Forecast replications and blocked/geographic studies are complete; expanded engineering and surface controls remain in progress. Historical statuses below are preserved.\n\n---\n\n'+s,encoding='utf8')
 outputs=W.parents[1]/'outputs/framework_checkpoint';outputs.mkdir(parents=True,exist_ok=True)
 for p in (B/'consolidated').iterdir():
  if p.is_file():shutil.copy2(p,outputs/p.name)
 shutil.copy2(B/'CURRENT_STATE.md',outputs/'CURRENT_STATE.md')
 assert git('branch','--show-current').strip()=='codex/physics-audit-corrections'
 git('add','--all','--','.',':(exclude)**/*.tmp')
 git('diff','--cached','--check')
 print(git('-c','gc.auto=0','-c','maintenance.auto=false','commit','--quiet','-m','Checkpoint full forecasting studies, durable restart recovery and matched engineering continuations'),flush=True)
 print('COMMITTED',git('rev-parse','HEAD').strip(),flush=True)
finally:
 for p in frozen:
  try:p.resume()
  except psutil.NoSuchProcess:pass
 print('WORKERS_RESUMED',flush=True)
print(git('-c','gc.auto=0','-c','maintenance.auto=false','push','origin','HEAD:refs/heads/codex/physics-audit-corrections'),flush=True)
print('PUSHED',flush=True)
