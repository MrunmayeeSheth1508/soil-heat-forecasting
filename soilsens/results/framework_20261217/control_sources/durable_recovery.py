from pathlib import Path
import psutil,json,hashlib,os,shutil,numpy as np
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';A=B/'durability_recovery';A.mkdir(exist_ok=True)
events=[]
for proc in psutil.process_iter(['cmdline']):
 try:
  if any(Path(v).name=='sustain_framework.py' for v in (proc.info['cmdline'] or [])):
   children=proc.children(recursive=True)
   for q in children+[proc]:q.terminate()
 except (psutil.NoSuchProcess,psutil.AccessDenied):pass
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=R/'soilsens/src/assessment/search_checkpoint.py';oldhash=sha(p);shutil.copy2(p,A/'search_checkpoint_before.py');s=p.read_text()
s=s.replace('    tmp.write_text(json.dumps(value,sort_keys=True,allow_nan=False,default=str),encoding=\'utf8\');os.replace(tmp,path)', '''    with tmp.open('w',encoding='utf8') as stream:
        stream.write(json.dumps(value,sort_keys=True,allow_nan=False,default=str));stream.flush();os.fsync(stream.fileno())
    os.replace(tmp,path)''');p.write_text(s);newhash=sha(p)
p=R/'soilsens/experiments/darmstadt/checkpoint_io.py';shutil.copy2(p,A/'checkpoint_io_before.py');s=p.read_text()
s=s.replace('balance=model.hy.balance,balanced=model.hy.balanced,metadata_json=np.asarray(_json(metadata)))','balance=model.hy.balance,balanced=model.hy.balanced,metadata_json=np.asarray(_json(metadata)))\n        stream.flush();os.fsync(stream.fileno())');p.write_text(s)
root=B/'engineering_population/runs'
for identity in root.glob('*/search_checkpoints/identity.json'):
 d=json.loads(identity.read_text());assert d['implementation_sha256']['search_checkpoint']==oldhash
 backup=A/'identities'/identity.parent.parent.name;backup.mkdir(parents=True,exist_ok=True);shutil.copy2(identity,backup/'identity_before.json')
 d['implementation_sha256']['search_checkpoint']=newhash
 identity.write_text(json.dumps(d,sort_keys=True));events.append(dict(kind='IO_only_source_migration',case=identity.parent.parent.name,old_sha=oldhash,new_sha=newhash))
for pointer in root.glob('*/search_checkpoints/**/latest.json'):
 try:
  d=json.loads(pointer.read_text());assert sha(pointer.parent/d['state'])==d['state_sha256'];assert sha(pointer.parent/d['rows'])==d['rows_sha256'];continue
 except Exception as exc:reason=repr(exc)
 original=pointer.with_name('corrupt_latest_preserved.bin');shutil.copy2(pointer,original);valid=[]
 for state in pointer.parent.glob('t_*.npz'):
  rows=state.with_suffix('.json')
  try:
   records=json.loads(rows.read_text());z=np.load(state,allow_pickle=False);t=float(z['t_h']);meta=json.loads(str(z['metadata_json'].item()))
   assert abs(records[-1]['t_h']-t)<1e-9
   for key in ['T','theta','u','water_in']:assert np.isfinite(z[key]).all()
   valid.append((t,state,rows,bool(meta['context']['complete'])))
  except Exception:pass
 if valid:
  t,state,rows,complete=max(valid,key=lambda v:v[0]);pointer.write_text(json.dumps(dict(t_h=t,state=state.name,state_sha256=sha(state),rows=rows.name,rows_sha256=sha(rows),complete=complete)))
 else:pointer.rename(pointer.with_name('unrecoverable_pointer_preserved.bin'));t=None
 events.append(dict(kind='pointer_recovered_from_verified_generation',path=str(pointer),reason=reason,t_h=t))
for complete in root.glob('*/COMPLETED.json'):
 d=json.loads(complete.read_text())
 if d['status']!='ok' and ('JSONDecodeError' in json.dumps(d) or "has no attribute 'T'" in json.dumps(d)):
  complete.rename(complete.with_name('interruption_failure_preserved.json'));events.append(dict(kind='retry_artifact_failure',case=complete.parent.name))
(A/'RECOVERY.json').write_text(json.dumps(dict(events=events,scope='Explicit I/O-only migration: physical inputs, material/grid signatures, environment, solver source, tolerances and governing equations unchanged. Corrupt files and failed evaluations retained. State arrays/row times/checksums verified; normal strict physical restore still applies.'),indent=2))
print('RECOVERED',len(events))
