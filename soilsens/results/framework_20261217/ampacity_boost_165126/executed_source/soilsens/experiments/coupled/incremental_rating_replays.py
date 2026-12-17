"""Use one released worker to replay completed ratings while other searches run."""
from pathlib import Path
import os,json,sys,time,datetime
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';P=B/'engineering_population'


def main():
 from soilsens.experiments.coupled.finalize_population import replay
 specs=[s for s in json.loads((P/'specs.json').read_text()) if s['kind']=='rating'];completed=0
 while True:
  pending=0;started=False
  for s in specs:
   receipt=P/'runs'/s['job_id']/'COMPLETED.json'
   if not receipt.exists():pending+=1;continue
   rating=json.loads(receipt.read_text())
   if s['mode']=='observed_future' or rating['status']!='ok':continue
   target=P/'retrospective_rating_replays'/s['job_id']/'COMPLETED.json'
   if target.exists():continue
   print('REPLAYING',s['job_id'],rating['I_star_A'],flush=True)
   result=replay(dict(s,rating_A=rating['I_star_A']));completed+=1;started=True
   print('COMPLETED',s['job_id'],result['status'],result.get('peak_C_at_proposed'),flush=True)
  done=list((P/'retrospective_rating_replays').glob('*/COMPLETED.json'))
  status=dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),completed_replay_receipts=len(done),rating_requests_pending=pending,
   scope='One released worker; main45rating workers retain priority. Per-job operating-system lock prevents duplicate computation against the final population evaluator. Valid completed receipts/journals reused.')
  tmp=B/'INCREMENTAL_REPLAYS.json.tmp';tmp.write_text(json.dumps(status,indent=2));os.replace(tmp,B/'INCREMENTAL_REPLAYS.json')
  if not pending:break
  if not started:time.sleep(30)
 print('ALL_AVAILABLE_FORECAST_RATINGS_REPLAYED',flush=True)


if __name__=='__main__':main()
