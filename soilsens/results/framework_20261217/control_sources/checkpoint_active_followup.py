from pathlib import Path
import json,hashlib,datetime,shutil,psutil,subprocess
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';W=Path(__file__).parent
frozen=[];seen=set()
def git(*args):
 result=subprocess.run(['git',*args],cwd=R,capture_output=True,text=True)
 if result.returncode:raise RuntimeError(result.stdout+result.stderr)
 return result.stdout
try:
 for p in psutil.process_iter(['cmdline']):
  try:
   if any(Path(v).name in ['sustain_framework.py','finalize_population.py','local_surface_diagnostic.py','additional_engineering_suite.py'] for v in (p.info['cmdline'] or [])):
    for q in p.children(recursive=True)+[p]:
     if q.pid not in seen:q.suspend();frozen.append(q);seen.add(q.pid)
  except (psutil.NoSuchProcess,psutil.AccessDenied):pass
 records=[]
 for p in (B/'engineering_population/runs').glob('*/COMPLETED.json'):
  d=json.loads(p.read_text());records.append(dict(case=d['spec']['case_id'],kind=d['spec']['kind'],mode=d['spec']['label'],status=d['status'],I_star_A=d.get('I_star_A')))
 states=[]
 for p in B.rglob('*accepted_state.npz'):states.append(dict(path=str(p.relative_to(R)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 (B/'FOLLOWUP_ACTIVE_CHECKPOINT.json').write_text(json.dumps(dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),workers=[dict(pid=p.pid,command=p.cmdline()) for p in frozen],accepted_states=states,completed=records),indent=2))
 for p in W.glob('*.py'):shutil.copy2(p,B/'control_sources'/p.name)
 status='''# Verified follow-up: keep45rating assessments active

The complete suite passes211tests in191.99s. The45rating assessment queue retains3workers; first6successful results have resolved/refined brackets and+1A proofs. The750A population queue has completed9entire9mode cases at the latest matched evaluation: joint GRU trajectory MAE0.04918C versus persistence0.37413C against the observed-environment model reference. This is a provisional completed subset, not measured cable accuracy. Completed/active IDs and accepted-state hashes are in FOLLOWUP_ACTIVE_CHECKPOINT.json.

Twelve additional original-mask/age GRU replications finished. Feature protocol is isolated, causal and strictly nested. It fixes measurement-versus-imputation semantics and adds age/coverage, but development performance worsened; existing development-selected forecasts remain frozen in the engineering population. No model is selected from evaluation performance. Rebuildable feature memory maps stay on disk and are gitignored; source/data/scaler identities and model/epoch checkpoints are saved.

Both20mm vertical-cap closed and rain840h controls are complete. Strictly restored matched-grid local field plots are saved. Original1cm mean-surface run and.25/.125h controls fail near510.75h. At510.5h,21surface cells are below theta_w while row mean remains above it; uniform evaporation therefore continues from locally dry cells. A pointwise version of the same stress law, with unchanged parameters and area-consistent conservative accounting, passes the510.5–516h diagnostic in33s at.5h, versus failed449s timestep-only controls. Two focused conservation/identity tests pass. Full1cm/2cm pointwise-surface runs now start from original issue states; their partial results are not full-record scores. This remains an isolated explicitly fingerprinted physical alternative; production engineering modules and frozen jobs are unchanged. Source/literature and state-intervention provenance accompany it.

After the fixed-population pool finishes, a separate2worker queue starts representative arrangements, burial, trench/domain, catalogue cable sizes and a full two-circuit rating. This leaves3workers on the45primary ratings. The finalizer will run observed-environment replays of valid forecast-derived ratings after the main population completes. No merge into main.
'''
 (B/'FOLLOWUP_CURRENT.md').write_text(status,encoding='utf8')
 for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
  p=R/'soilsens'/name;p.write_text('# Active verified follow-up\n\n211tests pass. See [FOLLOWUP_CURRENT.md](results/framework_20261217/FOLLOWUP_CURRENT.md):45rating queue active, matched fixed-load evidence, completed isolated mask/age study, surface-flux diagnosis and full-period alternatives running. Earlier checkpoint states below are historical.\n\n---\n\n'+p.read_text(encoding='utf8'),encoding='utf8')
 outputs=W.parents[1]/'outputs/framework_checkpoint';outputs.mkdir(exist_ok=True,parents=True)
 for p in (B/'consolidated').iterdir():
  if p.is_file():shutil.copy2(p,outputs/p.name)
 shutil.copy2(B/'FOLLOWUP_CURRENT.md',outputs/'FOLLOWUP_CURRENT.md')
 assert git('branch','--show-current').strip()=='codex/physics-audit-corrections'
 print(git('check-ignore','soilsens/results/framework_20261217/observation_mask_study/train_X.npy'),flush=True)
 git('add','--all','--','.',':(exclude)**/*.tmp');git('diff','--cached','--check')
 git('-c','gc.auto=0','-c','maintenance.auto=false','commit','--quiet','-m','Checkpoint211tests, masked-feature replications, surface correction screen and active45rating queue')
 print('COMMITTED',git('rev-parse','HEAD').strip(),flush=True)
finally:
 for p in frozen:
  try:p.resume()
  except psutil.NoSuchProcess:pass
 print('ALL_WORKERS_RESUMED',flush=True)
git('-c','gc.auto=0','-c','maintenance.auto=false','push','origin','HEAD:refs/heads/codex/physics-audit-corrections');print('PUSHED',flush=True)
