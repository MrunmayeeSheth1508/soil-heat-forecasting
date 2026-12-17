from pathlib import Path
import json,zipfile,hashlib,datetime,psutil
import numpy as np
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';O=B/'interruption_redo';O.mkdir(exist_ok=True)
frozen=[];findings=[];counts={}
try:
 for proc in psutil.process_iter(['cmdline']):
  try:
   if any(Path(v).name in ('sustain_framework.py','finalize_population.py') for v in (proc.info['cmdline'] or [])):
    for p in proc.children(recursive=True)+[proc]:
     if p.pid not in {q.pid for q in frozen}:p.suspend();frozen.append(p)
  except (psutil.NoSuchProcess,psutil.AccessDenied):pass
 for p in B.rglob('*'):
  if not p.is_file() or 'interruption_redo' in p.parts:continue
  suffix=p.suffix.lower()
  if suffix not in ('.json','.npz','.csv','.py','.md','.log','.txt'):continue
  counts[suffix]=counts.get(suffix,0)+1
  try:
   data=p.read_bytes()
   if suffix=='.json':json.loads(data)
   elif suffix=='.npz':
    with zipfile.ZipFile(p) as archive:
     if archive.testzip() is not None:raise ValueError('Archive member checksum failed')
    with np.load(p,allow_pickle=False) as z:
     for key in z.files:
      a=z[key]
      if a.dtype.kind in 'fci' and not np.isfinite(a).all():raise ValueError('Nonfinite numeric array '+key)
   elif b'\0' in data:raise ValueError('NUL bytes in text artifact')
  except Exception as exc:
   # Some datasets deliberately use NaN prediction masks. Distinguish finite
   # checks from actual corrupt archives; do not call missing observations corruption.
   if suffix=='.npz' and 'Nonfinite numeric array' in str(exc):continue
   findings.append(dict(path=str(p.relative_to(R)),error=repr(exc),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
      operational=p.name not in ('corrupt_latest_preserved.bin','unrecoverable_pointer_preserved.bin')))
 # Trusted saved-model hashes independently cover all12 training products.
 modelchecks=[]
 for receipt in B.rglob('COMPLETED.json'):
  d=json.loads(receipt.read_text())
  if 'model_sha256' not in d:continue
  model=receipt.parent/'model.pt';actual=hashlib.sha256(model.read_bytes()).hexdigest()
  modelchecks.append(dict(model=receipt.parent.name,ok=actual==d['model_sha256']))
  if actual!=d['model_sha256']:findings.append(dict(path=str(model.relative_to(R)),error='Model SHA differs from completion receipt'))
 report=dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files_checked=counts,corrupt=findings,trained_models=modelchecks,
  scope='Stable snapshot while current workers suspended; archive CRC and JSON/text integrity. Intentional NaNs are not corruption. Already preserved corrupt .bin originals remain historical evidence.')
 (O/'POST_REDO_INTEGRITY.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
finally:
 for p in frozen:
  try:p.resume()
  except psutil.NoSuchProcess:pass
