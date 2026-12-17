"""Whole-horizon multiplier search for the executed equal-RMS cyclic load."""
from pathlib import Path
import os,json,time,sys,hashlib
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';O=B/'waveform_current_search'


def main():
 while not (B/'fixed_waveform_engineering/COMPLETED.json').exists():time.sleep(30)
 from soilsens.src.assessment import coupled_service as S
 from soilsens.src.physics.environment import Environment
 from soilsens.experiments.coupled.run_matched import load_shape
 from soilsens.experiments.coupled.replay_lock import replay_lock
 O.mkdir(exist_ok=True)
 with replay_lock(O/'execution_lock'):
  receipt=O/'COMPLETED.json'
  if receipt.exists():print('SKIP_COMPLETED');return
  protocol=json.loads((B/'fixed_waveform_engineering/protocol.json').read_text());job=next(j for j in protocol['cases'] if j['id']=='daily_12h650')
  protocol.update(selected_case=job['id'],search_guess_multiplier=1.,search_kind='full72h current waveform multiplier',service_sha256=S._LOADED_ASSESSMENT_SOURCE_SHA256)
  (O/'protocol.json').write_text(json.dumps(protocol,indent=2));(O/'executed_runner.py').write_bytes(Path(__file__).read_bytes())
  source=B/'engineering_population/00_ND_Northgate_5_ESE_20210817/GRUr_V4.npz'
  assert hashlib.sha256(source.read_bytes()).hexdigest()==protocol['environment_sha256']
  with np.load(source) as z:
   m=json.loads(source.with_suffix('.json').read_text());env=Environment(z['t_h'].copy(),z['T'].copy(),z['theta'].copy(),z['rain'].copy(),'trained_forecast',m['environment'],m['flags'])
  S.RUNS=O/'details';S.DB=S.RUNS/'registry.sqlite'
  d=S.assess_coupled('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast','GRUr_V4',env_override=env,
   physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',prior_A=250.,shape_fn=load_shape(job['shape']),
   I_guess=1.,search=True,save=True,dt_h=1.,pre_h=96.,search_checkpoint_dir=O/'journal',tag='cyclic_permissible_multiplier')
  d['experiment_protocol']=protocol
  if d['status']=='ok':
   d['permissible_RMS_A']=750.*d['multiplier'];d['permissible_peak_current_A']=max(job['shape']['values_A'])*d['multiplier']
   d['permissible_min_current_A']=min(job['shape']['values_A'])*d['multiplier']
   assert d.get('I_star_A') is None
   assert all(d['search']['verification'][key] for key in ['satisfies_limit_refined','resolved_thermal_upper_bracket','plus_1_exceeds'])
  tmp=receipt.with_suffix('.tmp')
  with tmp.open('w') as stream:stream.write(json.dumps(d,indent=2,default=str));stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,receipt);print({key:d.get(key) for key in ['status','multiplier','permissible_RMS_A','permissible_peak_current_A','peak_C','min_margin_C']},flush=True)


if __name__=='__main__':main()
