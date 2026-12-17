"""Resolve stale controller interruption markers only after the final gate succeeds."""
from pathlib import Path
import datetime,hashlib,json,shutil

R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218'


def main():
 status=json.loads((B/'FINAL_DELIVERY_STATUS.json').read_text())
 assert status['targeted_stage_complete'] and (B/'FINAL_RESEARCH_FREEZE.json').exists()
 assert (B/'ENGINEERING_COMPLETED.json').exists() and (B/'SURFACE_REFERENCE_COMPLETED.json').exists()
 folder=B/'runtime_interruptions';folder.mkdir(exist_ok=True);rows=[]
 for name in ['CAMPAIGN_INTERRUPTED.json','FINALIZER_INTERRUPTED.json']:
  path=B/name
  if not path.exists():continue
  digest=hashlib.sha256(path.read_bytes()).hexdigest();archived=folder/(path.stem+'_'+digest[:12]+'.json')
  if archived.exists():assert archived.read_bytes()==path.read_bytes();path.unlink()
  else:path.replace(archived)
  rows.append(dict(original=name,archive=str(archived.relative_to(R)),sha256=digest,resolution='All declared targeted stages subsequently completed and the final source/result consistency gate passed.'))
 (B/'RUNTIME_RECOVERY_STATUS.json').write_text(json.dumps(dict(resolved_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),targeted_stage_complete=True,markers=rows,scope='Controller/source-history and checkpoint presentation failures remain preserved. No unfinished numerical source signature or validity guard was relaxed.'),indent=2))
 destination=B/'control_sources'/Path(__file__).name
 if Path(__file__).resolve()!=destination.resolve():shutil.copy2(__file__,destination)
 print('Archived',len(rows),'resolved interruption markers; historical evidence preserved')


if __name__=='__main__':main()
