from pathlib import Path
import sys,json,shutil,hashlib,zipfile,datetime
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');sys.path.insert(0,str(R))
B=R/'soilsens/results/framework_20261217';O=B/'interruption_redo';P=B/'engineering_population'
from soilsens.experiments.coupled import framework_engineering as F
audit=json.loads((O/'INTEGRITY_AUDIT.json').read_text());ids=set()
for item in audit['corrupt']:
 p=R/item['path'];relative=p.relative_to(P/'runs');ids.add(relative.parts[0]);target=O/'corrupted_originals'/relative
 target.parent.mkdir(parents=True,exist_ok=True);target=target.with_name(target.name+'.corrupt')
 if p.exists():shutil.move(str(p),str(target))
specs=json.loads((P/'specs.json').read_text());selected=[s for s in specs if s['job_id'] in ids]
fresh=O/'clean_runs';fresh.mkdir(exist_ok=True);(fresh/'specs.json').write_text(json.dumps(selected,indent=2))
F.OUT=fresh;receipts=[]
for spec in selected:
 identifier=spec['job_id'];original=P/'runs'/identifier/'COMPLETED.json';before=None
 if original.exists():
  before=json.loads(original.read_text());shutil.move(str(original),str(O/(identifier+'_before_redo.json')))
 F.work(identifier)
 receipt=fresh/'runs'/identifier/'COMPLETED.json';result=json.loads(receipt.read_text())
 if result['status']!='ok':raise RuntimeError('Clean redo did not complete: '+json.dumps(result))
 for p in receipt.parent.rglob('*.npz'):
  with zipfile.ZipFile(p) as z:
   if z.testzip() is not None:raise ValueError('New state failed CRC: '+str(p))
 result['clean_corruption_redo']=dict(source=str(receipt.relative_to(R)),scope='Recomputed complete warmup and forecast from original declared inputs. No previous local state or trajectory imported.',
   previous_peak_C=None if before is None else before.get('peak_C_at_proposed'),peak_difference_C=None if before is None else result['peak_C_at_proposed']-before['peak_C_at_proposed'])
 original.write_text(json.dumps(result,indent=2,default=str));receipts.append(result['clean_corruption_redo'])
(O/'CLEAN_REDO_COMPLETED.json').write_text(json.dumps(dict(completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),receipts=receipts,corrupt_originals_preserved=True),indent=2))
print('CLEAN_REDO_COMPLETED',json.dumps(receipts),flush=True)
