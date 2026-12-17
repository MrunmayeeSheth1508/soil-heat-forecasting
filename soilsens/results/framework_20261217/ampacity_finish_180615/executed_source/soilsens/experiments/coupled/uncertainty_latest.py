"""Whole paired development residuals through the latest frozen engineering model.

Starts after the fixed population releases capacity; primary ratings retain
their3workers. Twelve trajectories are sensitivity draws, not safety quantiles.
"""
from pathlib import Path
import os,json,sys,time,hashlib
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('MKL_NUM_THREADS','1')
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';P=B/'engineering_population';O=B/'latest_forecast_uncertainty'


def main():
 O.mkdir(exist_ok=True)
 while True:
  specs=[s for s in json.loads((P/'specs.json').read_text()) if s['kind']=='fixed']
  missing=sum(not (P/'runs'/s['job_id']/'COMPLETED.json').exists() for s in specs)
  (O/'WAITING.json').write_text(json.dumps(dict(fixed_remaining=missing,scope='One worker after fixed population; does not replace any of3primary rating workers'),indent=2))
  if not missing:break
  time.sleep(30)
 from soilsens.src.forecasting.development_residuals import development_residuals
 from soilsens.src.physics import environment as E
 from soilsens.experiments.coupled.framework_service import service; S=service()
 rT,rM,idx,data,metadata=development_residuals('GRUr_V4+VM');(O/'RESIDUAL_POOL.json').write_text(json.dumps(metadata,indent=2))
 path=P/'00_ND_Northgate_5_ESE_20210817/GRUr_V4+VM.npz';z=np.load(path);meta=json.loads(path.with_suffix('.json').read_text())
 base=E.Environment(z['t_h'],z['T'],z['theta'],z['rain'],'trained_forecast',meta['environment'],meta['flags']);rows=[]
 for seed in range(3101,3113):
  folder=O/str(seed);folder.mkdir(exist_ok=True);receipt=folder/'COMPLETED.json'
  if receipt.exists():d=json.loads(receipt.read_text())
  else:
   j=int(np.random.default_rng(seed).integers(len(idx)));original=int(idx[j]);env=E.with_residual(base,rT[j],rM[j])
   provenance=dict(draw_seed=seed,pool_index=j,source_station=str(data['station'][original]),source_issue=str(data['time'][original]),
    complete_trajectory_sha256=hashlib.sha256(rT[j].tobytes()+rM[j].tobytes()).hexdigest(),pool=metadata)
   env.provenance['residual_source']=provenance;S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
   d=S.assess_coupled('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast','GRUr_V4+VM',env_override=env,
    physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',prior_A=250.,proposed_A=750.,search=False,save=True,
    dt_h=.25,pre_h=96,tag='joint_residual_'+str(seed),search_checkpoint_dir=folder/'journal')
   d['residual_provenance']=provenance;receipt.write_text(json.dumps(d,indent=2,default=str))
  rows.append(dict(seed=seed,status=d['status'],peak_C=d.get('peak_C_at_proposed'),margin_C=None if d.get('peak_C_at_proposed') is None else 90-d['peak_C_at_proposed'],error=d.get('error')))
  pd.DataFrame(rows).to_csv(O/'summary.csv',index=False);print(rows[-1],flush=True)
 (O/'COMPLETED.json').write_text(json.dumps(dict(n_attempted=12,n_success=sum(r['status']=='ok' for r in rows),scope='Paired full72h×5depth signed validation residual scenarios;12draws at750A, not ampacity confidence intervals. Incompatible draws explicitly refused without clipping; all retained.'),indent=2))


if __name__=='__main__':main()
