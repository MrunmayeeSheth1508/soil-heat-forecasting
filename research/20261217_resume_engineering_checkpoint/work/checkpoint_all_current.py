from pathlib import Path
import datetime,hashlib,json,os,shutil,subprocess,sys
import psutil,numpy as np

r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');w=Path(__file__).parent
b=r/'soilsens/results/darmstadt/continuation_20261217';archive=r/'research/20261217_resume_engineering_checkpoint';archive.mkdir(exist_ok=True)
(archive/'.gitattributes').write_text('* -text -diff -whitespace\n',encoding='utf8')
paused=[];inventory=[]
try:
 roots=[]
 for p in psutil.process_iter(['pid','name']):
  try:
   cmd=p.cmdline()
   if p.pid!=os.getpid() and any('run_continuation_batch.py' in x for x in cmd) and Path(p.cwd()).resolve()==r:
    p.suspend();roots.append(p);paused.append(p)
  except (psutil.Error,OSError):pass
 for parent in roots:
  for p in parent.children(recursive=True):
   try:
    cmd=p.cmdline();p.suspend();paused.append(p);inventory.append(dict(pid=p.pid,command=cmd,created=p.create_time()))
   except psutil.Error:pass
 checkpoints=[]
 for p in b.rglob('*accepted_state.npz'):
  with np.load(p,allow_pickle=False) as state:t=float(state['t_h'])
  checkpoints.append(dict(path=str(p.relative_to(r)),t_h=t,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 (b/'CHECKPOINT_ACTIVE_RUNS.json').write_text(json.dumps(dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),active_workers=inventory,accepted_checkpoints=checkpoints,
     search_resume='Run the original engineering command with --resume and the same output directory; journal identities are strict. Completed cases are skipped.',
     physical_resume='Use latest accepted NPZ+SHA, matching progress CSV truncated to checkpoint time, and original issue state via the implemented resume CLI. Never import t>0 as t=0.',
     active_resume_queue='resume_tool_reset/jobs.json; any completed output must be skipped',workers_resume_after_local_commit=True),indent=2),encoding='utf8')
 # Save drafts and one-off tools separately from installed/executed sources.
 manifest=[]
 for source in w.rglob('*'):
  if not source.is_file() or any(x in source.parts for x in ['__pycache__','.pytest_cache']) or source.suffix in ['.pyc','.tmp']:continue
  dest=archive/'work'/source.relative_to(w);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
  manifest.append(dict(path=str(dest.relative_to(r)),bytes=dest.stat().st_size,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),scope='Workspace archive; may include unapplied drafts'))
 for folder in ['soilsens/src','soilsens/experiments','soilsens/tests','proposal/code/07_local_ground_model']:
  for source in (r/folder).rglob('*.py'):
   dest=archive/'installed_source'/source.relative_to(r);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
   manifest.append(dict(path=str(dest.relative_to(r)),bytes=dest.stat().st_size,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),scope='Installed source at checkpoint'))
 for source in b.rglob('*.tmp'):
  digest=hashlib.sha256(source.read_bytes()).hexdigest();dest=archive/'unaccepted_temporary_files'/digest/source.name.replace('.tmp','.partial');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
  manifest.append(dict(path=str(dest.relative_to(r)),bytes=dest.stat().st_size,sha256=digest,scope='Unaccepted interrupted temporary bytes; never a restore state'))
 (archive/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
 (archive/'README.md').write_text('''# Complete resumed-stage checkpoint

Installed source is archived byte-for-byte under installed_source. The work folder preserves all workspace tools and drafts; it does NOT imply every draft was installed or tested. In particular physics_profiles.py, test_physics_profiles.py and install_physics_profile.py are prepared but UNAPPLIED. The current verified installed solver/assessment API remains the one in soilsens/src, with189 tests and subsequent6-test nonzero-surface restart verification.

All completed and partial numerical outputs, journals, source snapshots and experimental failures are under soilsens/results/darmstadt/continuation_20261217. CHECKPOINT_ACTIVE_RUNS.json identifies active worker commands and accepted-state SHA/time. Worker processes were briefly frozen for this commit and resume after the local commit. Search journals persist accepted warmups/candidates; physical continuation uses the checked resume CLI. Never rerun completed cases unnecessarily.

Still planned, not executed: optional separate vertical mesh cap for rainfall (first surface cell currently about0.198m);20/10mm vertical wetting-front controls; install/test a named sand-only service recipe from the drafts. No new surface-grid formulation or profile should be reported as implemented. UI remains out of scope. Main must not be merged.
''',encoding='utf8')
 summary='''# Comprehensive committed checkpoint

Current installed suite:189 tests passed; subsequently6 restart tests passed with nonzero rainfall, evaporation and rain-water enthalpy. All battery-resumed physical cases, full1mm32/64sector controls, fixed750A comparisons, main forecast/ampacity comparisons, climate/pulsed, moisture-ablation, initial-history and material-sensitivity experiments are preserved. The bounded336h initial-state failure is retained beside its separately labelled physical-bounds follow-up. Remaining live worker/state details are in CHECKPOINT_ACTIVE_RUNS.json; completed cases must be skipped on resume.

Primary evidence: matched_evaluation CSV/plots, ENGINEERING_CHECKPOINT.md, RESUME_CURRENT.md and per-case requests/source hashes/states. Latest working profiles remain explicit flags. A named recipe and separate surface mesh controls are drafted/proposed only, not yet installed/executed. Surface wetting-front resolution remains a known limitation. All prior results remain separate with source/version provenance. Source/draft archive: research/20261217_resume_engineering_checkpoint. No merge into main.
'''
 (b/'LATEST_CHECKPOINT.md').write_text(summary,encoding='utf8')
 prefix='''# Latest comprehensive checkpoint

See [LATEST_CHECKPOINT.md](results/darmstadt/continuation_20261217/LATEST_CHECKPOINT.md) and CHECKPOINT_ACTIVE_RUNS.json for current completed/partial runs and exact resume points. Installed solver/assessment code passes189 tests, with6 strengthened restart checks. Draft profiles/surface-grid changes are not yet implemented. All historical evidence is preserved; main is unchanged.

---

'''
 for rel in ['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md']:
  p=r/rel
  if not p.read_text(encoding='utf8').startswith(prefix):p.write_bytes((prefix+p.read_text(encoding='utf8')).encode('utf8'))
 # Exact-byte checks for the archived state and code, before staging.
 assert all(hashlib.sha256((r/e['path']).read_bytes()).hexdigest()==e['sha256'] for e in manifest)
 subprocess.run(['git','add','--all','--','.',':(exclude)**/*.tmp'],cwd=r,check=True)
 subprocess.run(['git','diff','--cached','--check'],cwd=r,check=True)
 assert subprocess.check_output(['git','branch','--show-current'],cwd=r,text=True).strip()=='codex/physics-audit-corrections'
 subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','commit','--quiet','-m','Preserve complete resumed engineering stage, partial states, journals and provenance'],cwd=r,check=True)
 head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip()
 print('COMMITTED',head,'archived_files',len(manifest),'accepted_physical_states',len(checkpoints),'active_workers',len(inventory),flush=True)
 print('STATUS_AT_COMMIT',subprocess.check_output(['git','status','--porcelain=v1'],cwd=r,text=True),flush=True)
finally:
 for p in reversed(paused):
  try:p.resume()
  except psutil.Error:pass
 print('RESTORED_ACTIVE_WORKERS',flush=True)
subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','push','origin','HEAD:refs/heads/codex/physics-audit-corrections'],cwd=r,check=True)
print('PUSHED',flush=True)
