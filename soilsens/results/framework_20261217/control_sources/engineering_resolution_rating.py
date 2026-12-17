"""Fine-mesh/sector ampacity control; same frozen forecast and physical inputs."""
from pathlib import Path
import os,json,time,sys,hashlib
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';O=B/'engineering_resolution_rating'


def main():
 while not (B/'INITIALIZATION_CORRECTION_COMPLETED.json').exists():time.sleep(30)
 from soilsens.src.assessment import coupled_service as S
 from soilsens.src.physics.environment import Environment
 from soilsens.experiments.coupled.replay_lock import replay_lock
 O.mkdir(exist_ok=True)
 with replay_lock(O/'execution_lock'):
  receipt=O/'COMPLETED.json'
  if receipt.exists():print('SKIP_COMPLETED');return
  source=B/'engineering_population/00_ND_Northgate_5_ESE_20210817/GRUr_V4.npz'
  with np.load(source) as z:
   m=json.loads(source.with_suffix('.json').read_text());env=Environment(z['t_h'].copy(),z['T'].copy(),z['theta'].copy(),z['rain'].copy(),'trained_forecast',m['environment'],m['flags'])
  protocol=dict(angular_sectors=32,h_fine_m=.002,environment_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),service_sha256=S._LOADED_ASSESSMENT_SOURCE_SHA256,
   scope='One complete72h ampacity sensitivity control against the frozen8sector4mm main case. Same materials, forecast, prior250A/96h and90C limit.1h search/.25h refinement. Numerical resolution is not calibrated to observations. Exact-start initialization is unchanged by the audited public-service fix; source versions remain distinct.')
  (O/'protocol.json').write_text(json.dumps(protocol,indent=2));(O/'executed_runner.py').write_bytes(Path(__file__).read_bytes())
  S.RUNS=O/'details';S.DB=S.RUNS/'registry.sqlite'
  d=S.assess_coupled('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast','GRUr_V4',env_override=env,
   physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',prior_A=250.,angular_sectors=32,h_fine_m=.002,
   I_guess=500.,search=True,save=True,dt_h=1.,pre_h=96.,search_checkpoint_dir=O/'journal',tag='mesh2_sectors32_ampacity')
  d['experiment_protocol']=protocol
  base=json.loads((B/'engineering_population/runs/00_ND_Northgate_5_ESE_20210817__GRUr_V4__rating/COMPLETED.json').read_text())
  if d['status']=='ok':
   assert all(d['search']['verification'][key] for key in ['satisfies_limit_refined','resolved_thermal_upper_bracket','plus_1_exceeds'])
   d['coarser_reference_I_star_A']=base['I_star_A'];d['current_resolution_difference_A']=d['I_star_A']-base['I_star_A']
  tmp=receipt.with_suffix('.tmp')
  with tmp.open('w') as stream:stream.write(json.dumps(d,indent=2,default=str));stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,receipt);print({key:d.get(key) for key in ['status','I_star_A','peak_C','current_resolution_difference_A']},flush=True)


if __name__=='__main__':main()
