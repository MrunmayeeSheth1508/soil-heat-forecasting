"""Use uncertainty's released slot for early full-horizon reference replays.

The final population evaluator reuses these exact completed replay receipts.
Primary45rating workers are not changed.
"""
from pathlib import Path
import os,json,time,sys
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import pandas as pd
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';P=B/'engineering_population'


def main():
 while not (B/'latest_forecast_uncertainty/COMPLETED.json').exists():time.sleep(30)
 from soilsens.experiments.coupled.finalize_population import replay
 requests=json.loads((P/'specs.json').read_text());rows=[]
 for s in requests:
  if s['kind']!='rating' or not s['case_id'].startswith('00_') or s['mode']=='observed_future':continue
  receipt=P/'runs'/s['job_id']/'COMPLETED.json'
  if not receipt.exists():raise ValueError('First-case rating not complete')
  rating=json.loads(receipt.read_text())
  if rating['status']!='ok':continue
  result=replay(dict(s,rating_A=rating['I_star_A']));peak=result.get('peak_C_at_proposed')
  rows.append(dict(case_id=s['case_id'],mode=s['label'],rating_A=rating['I_star_A'],replay_status=result['status'],reference_peak_C=peak,reference_margin_C=None if peak is None else 90-peak,
   exceeds90C=peak>90 if peak is not None else None,scope='Single complete case; observed-environment model replay, not measured ampacity. Current search bracket tolerance0.5A.'))
  pd.DataFrame(rows).to_csv(B/'consolidated/First_Case_Rating_Replays.csv',index=False);print(rows[-1],flush=True)
 (B/'FIRST_CASE_REPLAYS_COMPLETE.json').write_text(json.dumps(dict(completed=len(rows),scope='One case only. Full45assessment matched population remains separate.'),indent=2))


if __name__=='__main__':main()
