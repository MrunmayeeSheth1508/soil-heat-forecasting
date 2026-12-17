from pathlib import Path
import psutil,subprocess,json,shutil,datetime,hashlib
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';W=Path(__file__).parent
def git(*args):
 p=subprocess.run(['git',*args],cwd=R,capture_output=True,text=True)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 return p.stdout
frozen=[];seen=set()
try:
 roots=['sustain_framework.py','finalize_population.py','local_surface_diagnostic.py','additional_engineering_suite.py','uncertainty_latest.py','early_rating_replays.py','monitor_completed_results.py']
 for p in psutil.process_iter(['cmdline']):
  try:
   if any(Path(a).name in roots for a in (p.info['cmdline'] or [])):
    for q in p.children(recursive=True)+[p]:
     if q.pid not in seen:q.suspend();frozen.append(q);seen.add(q.pid)
  except (psutil.NoSuchProcess,psutil.AccessDenied):pass
 subprocess.run([__import__('sys').executable,'soilsens/scripts/evaluate_population_progress.py'],cwd=R,check=True,stdout=subprocess.DEVNULL)
 records=[]
 for p in (B/'engineering_population/runs').glob('*/COMPLETED.json'):
  d=json.loads(p.read_text());records.append(dict(id=d['spec']['job_id'],kind=d['spec']['kind'],status=d['status'],I_star_A=d.get('I_star_A')))
 states=[dict(path=str(p.relative_to(R)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in B.rglob('*accepted_state.npz')]
 (B/'MAIN_QUEUES_CHECKPOINT.json').write_text(json.dumps(dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),workers=[dict(pid=p.pid,command=p.cmdline()) for p in frozen],completed=records,accepted_states=states),indent=2))
 for p in W.glob('*.py'):shutil.copy2(p,B/'control_sources'/p.name)
 status='''# Main engineering queues: current verified state

All126fixed750A assessments are processed:108successes,18wet-property-range refusals. Original20cases become14input-admissible and12fully supported nine-mode cases. The wet Port Aransas and Montrose cases exceed the measured sand thermal-curve support; observations/porosity were not clipped. The legacy exception name dry_range_unsupported is retained in raw results but these are wet-end failures.

Across the12matched complete72h cases, joint-GRU conductor-trajectory MAE versus the observed-environment model is0.04738C, versus0.30095C for persistence. Peak MAE is0.20032C versus0.72805C. These quantify information sensitivity within a specified physical model, not measured cable error or field ampacity. Joint/PM/VM moisture variants have almost identical modeled temperatures here; initialization and physical uncertainties remain separate.

The45whole-horizon ampacity assessments retain3workers. First9are successful, with resolved/refined thermal brackets and+1A checks. This completes only the first dry case across all9modes. Its observed-environment model reference is776.888A; persistence777.473A, jointGRU776.303A. Brackets use0.5A tolerance; small current differences are not a robust operational gain. Remaining climates/cases and retrospective rating replays are outstanding. AMPACITY_PROGRESS.json is refreshed from actual complete records and active process IDs.

After the fixed-population pool released capacity,2workers started catalogue-size, depth, spacing, trench/domain and arrangement studies including a full two-circuit rating. A separate1worker queue propagates12complete paired development residual trajectories through the latest registered forecast. New residual alignment/delivered-moisture support passes all5new/legacy focused checks; the preceding full suite passes211tests. These empirical draws are not confidence bounds. Completed uncertainty capacity is then used for early first-case retrospective rating replays; the finalizer reuses these outputs.

The new original-mask/age forecast study remains separate and is not promoted after poorer development scores. Updated716event/99cluster comparisons preserve the original information contract: selected GRU20cm72h mean eventMAE0.58554C versus persistence0.85993C and C2environmental conduction0.94122C. Cluster-bootstrap C2-minus-GRU difference0.35568C,95%interval[0.28682,0.43538]. Future-boundary RECON remains a diagnostic; no local-cable-solver or physical-law superiority is claimed.

Pointwise surface-stress full1cm/2cm experiments continue from original issue states. Their short516h intervention success is a numerical mechanism test; no840h score is claimed before completion. Matched original20mm closed/rain states have checked field visualizations. All earlier failed, partial and historical results remain retained. Main is unchanged.
'''
 (B/'MAIN_QUEUES_CURRENT.md').write_text(status,encoding='utf8')
 for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
  p=R/'soilsens'/name;p.write_text('# Current primary engineering execution\n\nSee [MAIN_QUEUES_CURRENT.md](results/framework_20261217/MAIN_QUEUES_CURRENT.md).126fixed assessments processed;45rating queue active with3workers. First9ratings verified. Numerical/source and experimental caveats remain explicit. Earlier entries below are historical.\n\n---\n\n'+p.read_text(encoding='utf8'),encoding='utf8')
 outputs=W.parents[1]/'outputs/framework_checkpoint';outputs.mkdir(exist_ok=True,parents=True)
 for p in (B/'consolidated').iterdir():
  if p.is_file():shutil.copy2(p,outputs/p.name)
 shutil.copy2(B/'MAIN_QUEUES_CURRENT.md',outputs/'MAIN_QUEUES_CURRENT.md')
 assert git('branch','--show-current').strip()=='codex/physics-audit-corrections'
 git('add','--all','--','.',':(exclude)**/*.tmp');git('diff','--cached','--check')
 git('-c','gc.auto=0','-c','maintenance.auto=false','commit','--quiet','-m','Checkpoint complete fixed-population comparison and active45ampacity assessments')
 print('COMMITTED',git('rev-parse','HEAD').strip(),flush=True)
finally:
 for p in frozen:
  try:p.resume()
  except psutil.NoSuchProcess:pass
 print('WORKERS_RESUMED',flush=True)
git('-c','gc.auto=0','-c','maintenance.auto=false','push','origin','HEAD:refs/heads/codex/physics-audit-corrections');print('PUSHED',flush=True)
