"""Finer timestep check of rated waveform; re-resolve the limit if necessary."""
from pathlib import Path
import os,json,sys,time,copy
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';O=B/'waveform_fine_postverification'


def save(path,data):
 tmp=path.with_suffix('.tmp')
 with tmp.open('w') as stream:stream.write(json.dumps(data,indent=2,default=str));stream.flush();os.fsync(stream.fileno())
 os.replace(tmp,path)


def main():
 while not (B/'rainfall_engineering/COMPLETED.json').exists():time.sleep(30)
 from soilsens.src.assessment import coupled_service as S
 from soilsens.src.physics.environment import Environment
 from soilsens.experiments.coupled.run_matched import load_shape
 from soilsens.experiments.coupled.replay_lock import replay_lock
 O.mkdir(exist_ok=True)
 with replay_lock(O/'execution_lock'):
  if (O/'COMPLETED.json').exists():print('SKIP_COMPLETED');return
  rating=json.loads((B/'waveform_current_search/COMPLETED.json').read_text());assert rating['status']=='ok'
  job=next(j for j in rating['experiment_protocol']['cases'] if j['id']=='daily_12h650')
  shape=copy.deepcopy(job['shape']);shape['values_A']=[a*rating['multiplier'] for a in shape['values_A']]
  source=B/'engineering_population/00_ND_Northgate_5_ESE_20210817/GRUr_V4.npz'
  with np.load(source) as z:
   m=json.loads(source.with_suffix('.json').read_text());env=Environment(z['t_h'].copy(),z['T'].copy(),z['theta'].copy(),z['rain'].copy(),'trained_forecast',m['environment'],m['flags'])
  protocol=dict(dt_h=.125,pre_h=96.,horizon_h=72.,prior_A=250.,tested_multiplier=rating['multiplier'],source_rating='soilsens/results/framework_20261217/waveform_current_search/COMPLETED.json',
   scope='Full96h warmup and72h horizon with exact declared loading events. Numerical timestep only changes; physical parameters, forecast and shape amplitudes fixed. If this exposes a temperature-limit violation, a separate1h/.125h multiplier search is required and preserved. Original.25h rating is never overwritten.')
  save(O/'protocol.json',protocol);(O/'executed_runner.py').write_bytes(Path(__file__).read_bytes())
  common=dict(env_override=env,physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',prior_A=250.,save=True,pre_h=96.)
  folder=O/'candidate_check';folder.mkdir(exist_ok=True);S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
  receipt=folder/'COMPLETED.json'
  if receipt.exists():result=json.loads(receipt.read_text())
  else:
   result=S.assess_coupled('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast','GRUr_V4',shape_fn=load_shape(shape),search=False,dt_h=.125,
    search_checkpoint_dir=folder/'journal',tag='cyclic_finer_timestep_check',**common)
   save(receipt,result)
  output=dict(protocol=protocol,solver_status=result['status'],tested_multiplier=rating['multiplier'],finer_peak_C=result.get('peak_C_at_proposed'),original_quarter_peak_C=rating['peak_C'])
  if result['status']!='ok':output['rating_check_status']='numerically_unresolved'
  elif result['peak_C_at_proposed']<=90.:
   output.update(rating_check_status='passes_finer_timestep',accepted_multiplier=rating['multiplier'],accepted_RMS_A=750.*rating['multiplier'])
  else:
   output['rating_check_status']='original_exceeds_finer_limit'
   save(O/'ORIGINAL_FINE_VIOLATION.json',output)
   original_search=S.C.find_current_limit
   def refined_search(*args,**kw):
    kw['verify_dt_h']=.125;kw['tol_multiplier']=.0005
    return original_search(*args,**kw)
   S.C.find_current_limit=refined_search
   folder=O/'refined_search';folder.mkdir(exist_ok=True);S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
   try:
    rerated=S.assess_coupled('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast','GRUr_V4',shape_fn=load_shape(job['shape']),search=True,I_guess=1.,dt_h=1.,
     search_checkpoint_dir=folder/'journal',tag='cyclic_eighth_hour_limit',**common)
   finally:S.C.find_current_limit=original_search
   save(folder/'COMPLETED.json',rerated);output['refined_search_status']=rerated['status']
   if rerated['status']=='ok':
    assert rerated['search']['verified_dt_h']==.125
    assert all(rerated['search']['verification'][k] for k in ['satisfies_limit_refined','resolved_thermal_upper_bracket','plus_1_exceeds'])
    output.update(rating_check_status='superseded_by_finer_verified_search',accepted_multiplier=rerated['multiplier'],accepted_RMS_A=750.*rerated['multiplier'],refined_peak_C=rerated['peak_C'])
  save(O/'COMPLETED.json',output);print(json.dumps(output,indent=2),flush=True)


if __name__=='__main__':main()
