from pathlib import Path
import hashlib,json,shutil,subprocess,datetime
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');b=r/'soilsens/results/darmstadt/continuation_20261217'
jobs=[]
for batch in ['batch1_retry1','batch2','batch3']:
 for job in json.loads((b/batch/'jobs.json').read_text(encoding='utf8')):
  args=job['args'];directory=Path(args[args.index('--out')+1]);done=b/batch/(job['id']+'_execution.json')
  states=[];completed=[]
  if directory.exists():
   for path in directory.glob('*.json'):
    try:d=json.loads(path.read_text(encoding='utf8'))
    except Exception:continue
    if isinstance(d,dict) and 'status'in d:completed.append(dict(path=str(path.relative_to(r)),status=d['status'],end_h=d.get('completed_end_h'),I_star_A=d.get('I_star_A'),run_id=d.get('run_id')))
   import numpy as np
   for path in directory.glob('*state.npz'):
    try:
     with np.load(path,allow_pickle=False) as z:t=float(z['t_h'])
     states.append(dict(path=str(path.relative_to(r)),t_h=t,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    except Exception as exc:states.append(dict(path=str(path.relative_to(r)),error=repr(exc)))
  jobs.append(dict(id=job['id'],batch=batch,command=args,output=str(directory.relative_to(r)),subprocess_complete=done.exists(),completed_cases=completed,states=states,
    resume_rule='Skip every completed case, including recorded failures unless a new correction justifies rerun. For incomplete physical case: highest accepted t_h with valid matching signatures and progress CSV truncated at that t_h; initialize identical model and surface then restore_checkpoint(expected_sha=...). New output path; concatenate immutable old prefix and resumed suffix. If no saved warmup/search state, rebuild only unfinished case warmup/search; do not rerun completed cases.'))
(b/'RESUME_QUEUE.json').write_text(json.dumps(jobs,indent=2),encoding='utf8')
readme='''# Battery pause: resume here

The user requested an immediate battery pause. All SoilSens batch queues and their workers were stopped after snapshot inventory; no experiment should remain running. The physical solver suite passed 182 tests. Branch: codex/physics-audit-corrections. Do not merge main.

Read BATTERY_PAUSE_MANIFEST.json and RESUME_QUEUE.json first. The latter lists every original request, completed case, exact saved state, time and SHA. Do not restart whole batches using their original commands: the scripts require new directories and currently do not automatically skip individual completed cases.

For each incomplete physical case, rebuild the identical grid/material/config/options and surface callbacks, initialize a placeholder state, then call soilsens.experiments.darmstadt.checkpoint_io.restore_checkpoint with the manifest SHA. This restores T, liquid moisture, total pressure, time, water-in ledger, balanced source, diagnostics and surface accounting. Read the matching progress CSV, retain rows through checkpoint t_h only, append resumed rows; do not duplicate t=checkpoint. Preserve old files and write a new resume directory. Reuse the original issue-state record for initial-moisture/drying metrics. Source signatures must match. Existing checkpoint restoration guards must remain enabled. The restored prefix must be checked against a short uninterrupted control before promoting a resumed full record.

The MF III and transfer runners need a resume CLI adapter before launching these continuations; implement it on top of restore_checkpoint, not by importing a t>0 state as a t=0 initial field. Current commands lack automatic resume flags. Most physical progress is checkpointed every24h; work since that point may require a small replay. Atomic NPZ writes use temporary files and os.replace. Do not use leftover .tmp files instead of committed NPZ states.

Engineering searches persist completed mode/variant results and full trajectories, but do not persist a partially completed scalar search, warmup or its candidate cache. Never claim those in-memory states are saved. Skip completed mode/variants using --mode/--variants or the extension case ID; only unfinished search cases may need their warmup/search rebuilt. Candidate logs can guide recovery but cannot replace thermal/hydraulic state or validity checks. Add durable per-candidate/warmup search checkpoints before long future engineering runs.

Full completed results now include several further 2mm sector/timestep runs and purged residual searches beyond the earlier pushed report. Regenerate using `python soilsens/experiments/darmstadt/consolidate_continuation.py --root .`; inspect the current CSVs rather than treating CONTINUATION_STATUS.md earlier running entries as final. None of the old correction_20261217 results has been modified. First interrupted batch and battery-interrupted retries remain separately preserved.

Priority after resuming: checkpoint adapters and short exact replay verification; remaining MF IV constant/harmonic cases; 0.125h convergence; coupled96/336h sand histories; latest angular/integral forecast modes/ducted/stress; remaining purged draws/warm48/warm144/+PM/installation/material uncertainty; fine-grid rainfall. No unmeasured coefficient should be chosen by lowest MAE.
'''
(b/'RESUME_AFTER_BATTERY.md').write_text(readme,encoding='utf8')
for rel in ['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md']:
 p=r/rel;s=p.read_text(encoding='utf8');prefix='''# Battery pause checkpoint

All experiment queues/workers stopped at the user request. **182 tests pass.** Resume from [RESUME_AFTER_BATTERY.md](results/darmstadt/continuation_20261217/RESUME_AFTER_BATTERY.md), RESUME_QUEUE.json and BATTERY_PAUSE_MANIFEST.json. Saved physical states have recorded SHA256/time; completed cases must be skipped. Unpersisted in-memory engineering searches may require rebuilding only their unfinished case. Do not restart all experiments. Earlier active-status entries below are historical.

---

''';p.write_bytes((prefix+s).encode('utf8'))
archive=b/'pause_helpers';archive.mkdir(exist_ok=True)
for p in Path(__file__).parent.glob('*.py'):
 if p.stat().st_mtime>=datetime.datetime(2026,12,17,15,0).timestamp():shutil.copy2(p,archive/p.name)
inventory=[dict(path=str(p.relative_to(r)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in b.rglob('*') if p.is_file() and not p.name.endswith('.tmp') and p.name!='PAUSED_FILE_MANIFEST.json']
(b/'PAUSED_FILE_MANIFEST.json').write_text(json.dumps(inventory,indent=2),encoding='utf8')
assert subprocess.check_output(['git','branch','--show-current'],cwd=r,text=True).strip()=='codex/physics-audit-corrections'
subprocess.run(['git','add','--all','--','.',':(exclude)**/*.tmp'],cwd=r,check=True)
subprocess.run(['git','diff','--cached','--check'],cwd=r,check=True)
subprocess.run(['git','commit','--quiet','-m','Preserve battery pause: completed results, accepted states and exact resume queue'],cwd=r,check=True)
print('COMMITTED',subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),flush=True)
subprocess.run(['git','push','origin','HEAD:refs/heads/codex/physics-audit-corrections'],cwd=r,check=True)
print('PUSHED',flush=True)
