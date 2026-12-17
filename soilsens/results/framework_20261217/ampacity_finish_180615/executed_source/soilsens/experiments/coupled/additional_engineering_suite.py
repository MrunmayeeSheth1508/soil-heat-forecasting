"""Use freed fixed-population slots for geometry/size checks; preserve ratings priority."""
from pathlib import Path
import argparse,os,json,sys,time
from concurrent.futures import ProcessPoolExecutor,as_completed
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('MKL_NUM_THREADS','1')
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';P=B/'engineering_population';O=B/'additional_engineering'


def requests():
 base=dict(arrangement='single_direct')
 jobs=[dict(id='reference450',options=base),dict(id='trefoil450',options=dict(arrangement='trefoil_direct')),
  dict(id='two_circuits450',options=dict(arrangement='two_circuits')),dict(id='ducted450',options=dict(arrangement='single_ducted')),
  dict(id='burial05',options=dict(base,burial_m=.5)),dict(id='burial10',options=dict(base,burial_m=1.)),
  dict(id='trench12',options=dict(base,backfill_width_m=1.2)),dict(id='domain6x4',options=dict(base,x_half_m=6.,depth_m=4.)),
  dict(id='two_circuits_gap06',options=dict(arrangement='two_circuits',circuit_spacing_m=.6))]
 from soilsens.src.physics.installation import catalogue
 cat=catalogue()
 for size in ['350','500']:
  row=cat[(cat.conductor_size_awg_kcmil.astype(str)==size)&cat.cable_id.str.startswith('SW_')]
  if len(row):jobs.append(dict(id='cable'+size,options=dict(base,cable_id=str(row.iloc[0].cable_id))))
 jobs.append(dict(id='two_circuits_rating',options=dict(arrangement='two_circuits'),search=True))
 return jobs


def work(job):
 from soilsens.src.physics.environment import Environment
 from soilsens.experiments.coupled.framework_service import service; S=service()
 folder=O/job['id'];folder.mkdir(parents=True,exist_ok=True);receipt=folder/'COMPLETED.json'
 if receipt.exists():return json.loads(receipt.read_text())
 source=P/'00_ND_Northgate_5_ESE_20210817/GRUr_V4.npz';z=np.load(source);meta=json.loads(source.with_suffix('.json').read_text())
 env=Environment(z['t_h'],z['T'],z['theta'],z['rain'],'trained_forecast',meta['environment'],meta['flags'])
 S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
 result=S.assess_coupled('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast','GRUr_V4',env_override=env,
  physics_profile='sand_study_angular_integral_v1',prior_A=250.,proposed_A=450.,search=job.get('search',False),save=True,
  dt_h=1. if job.get('search') else .25,pre_h=96,search_checkpoint_dir=folder/'journal',tag='additional_'+job['id'],**job['options'])
 result['request']=job;result['comparison_scope']='Specified engineering scenarios under one identical frozen environment;450A per conductor, prior250A. Shared90C criterion. Catalogue dimensions/losses updated together; remaining material constants retain declared assumptions. Ratings use full horizon and refined bracket.'
 receipt.write_text(json.dumps(result,indent=2,default=str));return result


def main():
 p=argparse.ArgumentParser();p.add_argument('--wait-for-fixed',action='store_true');a=p.parse_args();O.mkdir(exist_ok=True)
 jobs=requests();(O/'requests.json').write_text(json.dumps(jobs,indent=2))
 while a.wait_for_fixed:
  specs=[s for s in json.loads((P/'specs.json').read_text()) if s['kind']=='fixed']
  missing=[s['job_id'] for s in specs if not (P/'runs'/s['job_id']/'COMPLETED.json').exists()]
  (O/'WAITING.json').write_text(json.dumps(dict(fixed_remaining=len(missing),scope='Waiting for fixed-population pool to finish;45rating assessments retain their existing3workers'),indent=2))
  if not missing:break
  time.sleep(30)
 rows=[]
 with ProcessPoolExecutor(max_workers=2) as pool:
  for f in as_completed([pool.submit(work,j) for j in jobs]):
   d=f.result();rows.append(dict(case=d['request']['id'],status=d['status'],peak_C=d.get('peak_C_at_proposed',d.get('peak_C')),I_star_A=d.get('I_star_A'),runtime_s=d['runtime_s']))
   pd.DataFrame(rows).to_csv(O/'summary.csv',index=False);print(rows[-1],flush=True)
 (O/'COMPLETED.json').write_text(json.dumps(dict(requested=len(jobs),completed=len(rows)),indent=2))


if __name__=='__main__':main()
