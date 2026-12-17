"""Separate spacing effect from trench containment and auto-sized domain changes."""
from pathlib import Path
import os,json,time,sys
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import pandas as pd
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';O=B/'controlled_spacing'


def main():
 O.mkdir(exist_ok=True)
 initial=json.loads((B/'additional_engineering/requests.json').read_text())
 while any(not (B/'additional_engineering'/r['id']/'COMPLETED.json').exists() for r in initial if not r.get('search')):time.sleep(30)
 from soilsens.experiments.coupled import additional_engineering_suite as A
 A.O=O;jobs=[dict(id='spacing'+str(int(100*gap)),options=dict(arrangement='two_circuits',circuit_spacing_m=gap,backfill_width_m=1.2,x_half_m=3.5,depth_m=2.5)) for gap in [.3,.6]]
 (O/'protocol.json').write_text(json.dumps(dict(jobs=jobs,scope='All six cables inside the1.2m trench at both spacings; fixed domain±3.5m, depth2.5m. Only circuit clear spacing varies. Same frozen environment,450A per conductor and250A prior loading; full72h,dt.25h.',
  previous_scenario='The original gap.6/default.6m trench scenario is retained as a combined installation variant, not an isolated spacing estimate. Auto-sized domain and containment would otherwise differ.'),indent=2))
 rows=[]
 for job in jobs:
  d=A.work(job);rows.append(dict(case=job['id'],gap_m=job['options']['circuit_spacing_m'],status=d['status'],peak_C=d.get('peak_C_at_proposed'),runtime_s=d['runtime_s']))
  pd.DataFrame(rows).to_csv(O/'summary.csv',index=False);print(rows[-1],flush=True)
 (O/'COMPLETED.json').write_text(json.dumps(dict(cases=len(rows)),indent=2))


if __name__=='__main__':main()
