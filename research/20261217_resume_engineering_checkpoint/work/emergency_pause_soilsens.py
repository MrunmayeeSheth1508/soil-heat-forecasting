from pathlib import Path
import datetime,hashlib,json,os
import psutil,numpy as np
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');b=r/'soilsens/results/darmstadt/continuation_20261217'
roots=[];children=[];inventory=[]
for pid in [17936,18312,27004]:
 try:
  p=psutil.Process(pid)
  if 'run_continuation_batch.py' not in ' '.join(p.cmdline()):continue
  p.suspend();roots.append(p)
  children+=p.children(recursive=True)
 except psutil.Error:pass
for p in children:
 try:
  p.suspend();inventory.append(dict(pid=p.pid,command=p.cmdline(),created=p.create_time(),status='paused_then_stopped_for_battery'))
 except psutil.Error:pass
checkpoints=[]
for p in b.rglob('*.npz'):
 if not any(t in p.name for t in ['accepted_state','final_state','issue_state']):continue
 try:
  with np.load(p,allow_pickle=False) as d:
   t=float(d['t_h']);meta=json.loads(str(d['metadata_json'].item()))
  checkpoints.append(dict(path=str(p.relative_to(r)),t_h=t,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),format=meta['format_version']))
 except Exception as exc:checkpoints.append(dict(path=str(p.relative_to(r)),error=repr(exc)))
manifest=dict(timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),reason='User requested battery emergency pause; do not restart completed jobs.',processes=inventory,checkpoints=checkpoints,
 limitations='Checkpointed physical runs can resume from accepted state, generally every24h, with matching progress rows. In-memory partial engineering scalar searches have no serializable solver/search cache; preserve completed mode/case results and candidate logs, rebuild warmup only for unfinished search. Negative-time prehistory is not checkpointed by the original runner. Never claim recovery of unpersisted memory.')
target=b/'BATTERY_PAUSE_MANIFEST.json';target.write_text(json.dumps(manifest,indent=2),encoding='utf8')
for p in children+roots:
 try:p.kill()
 except psutil.Error:pass
print('STOPPED',len(inventory),'workers; saved',len(checkpoints),'checkpoint hashes; manifest',target,flush=True)
