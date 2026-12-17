"""Representative engineering mesh/angular sensitivity at the same750A protocol."""
from pathlib import Path
import os,json,sys
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';O=B/'engineering_resolution'


def main():
 if (O/'COMPLETED.json').exists() and (O/'sectors16_mesh2/COMPLETED.json').exists():print('SKIP_COMPLETED_STUDY');return
 from soilsens.src.assessment import coupled_service as S
 from soilsens.src.physics.environment import Environment
 O.mkdir(exist_ok=True)
 source=B/'engineering_population/00_ND_Northgate_5_ESE_20210817/GRUr_V4.npz'
 with np.load(source) as z:
  m=json.loads(source.with_suffix('.json').read_text());env=Environment(z['t_h'].copy(),z['T'].copy(),z['theta'].copy(),z['rain'].copy(),'trained_forecast',m['environment'],m['flags'])
 jobs=[dict(id='sectors16_mesh4',angular_sectors=16,h_fine_m=.004),dict(id='sectors32_mesh4',angular_sectors=32,h_fine_m=.004),dict(id='sectors32_mesh2',angular_sectors=32,h_fine_m=.002),dict(id='sectors16_mesh2',angular_sectors=16,h_fine_m=.002)]
 (O/'protocol.json').write_text(json.dumps(dict(jobs=jobs,scope='One representative72h engineering case,96h250A history and750A future,dt.25h. Only cable angular sectors and declared fine mesh vary; all physical parameters and environmental forecast held fixed. Not a substitute for the full840h Darmstadt controls.'),indent=2))
 (O/'executed_runner.py').write_bytes(Path(__file__).read_bytes());rows=[]
 for job in jobs:
  folder=O/job['id'];folder.mkdir(exist_ok=True);receipt=folder/'COMPLETED.json'
  if receipt.exists():d=json.loads(receipt.read_text())
  else:
   S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
   d=S.assess_coupled('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast','GRUr_V4',env_override=env,
    physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',prior_A=250.,proposed_A=750.,
    search=False,save=True,dt_h=.25,pre_h=96.,search_checkpoint_dir=folder/'journal',tag=job['id'],
    angular_sectors=job['angular_sectors'],h_fine_m=job['h_fine_m'])
   d['request']=job;tmp=receipt.with_suffix('.tmp')
   with tmp.open('w') as f:f.write(json.dumps(d,indent=2,default=str));f.flush();os.fsync(f.fileno())
   os.replace(tmp,receipt)
  row=dict(case=job['id'],status=d['status'],peak_C=d.get('peak_C_at_proposed'),source=str(receipt.relative_to(R)))
  rows.append(row);pd.DataFrame(rows).to_csv(O/'summary.csv',index=False);print(row,flush=True)
 (O/'COMPLETED.json').write_text(json.dumps(dict(requested=len(jobs),completed=len(rows)),indent=2))


if __name__=='__main__':main()
