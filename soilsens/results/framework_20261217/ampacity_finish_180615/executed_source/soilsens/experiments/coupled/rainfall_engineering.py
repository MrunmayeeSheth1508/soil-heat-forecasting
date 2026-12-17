"""Matched surface-enabled engineering rain information experiment, one case."""
from pathlib import Path
import os,json,sys,hashlib,copy
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';O=B/'rainfall_engineering'


def main():
 if (O/'COMPLETED.json').exists():print('SKIP_COMPLETED_STUDY');return
 from soilsens.experiments.darmstadt import local_surface_diagnostic as local
 local.install()
 from soilsens.src.assessment import coupled_service as S
 from soilsens.src.physics.environment import Environment
 O.mkdir(exist_ok=True)
 jobs=[dict(id='observed_with_rain',mode='observed_future',source='observed_future',remove_future_rain=False),
  dict(id='observed_without_future_rain',mode='observed_future',source='observed_future',remove_future_rain=True),
  dict(id='GRU_unavailable_future_rain',mode='trained_forecast',source='GRUr_V4',remove_future_rain=False)]
 protocol=dict(jobs=jobs,case='18_AL_Fairhope_3_NE_20201126',physics='sand_study_angular_integral_v1',h_max_y_m=.02,dt_h=.25,pre_h=96.,future_A=750.,prior_A=250.,
  potential_evaporation_mm_h=0.,surface_variant=local.VERSION,runtime_patch_sha256=hashlib.sha256(Path(local.__file__).read_bytes()).hexdigest(),
  scope='Matched72h surface-enabled scenarios on the same2cm vertical-cap grid, sand properties and identical observed96h history. Observed with/without future rain isolates rain information under the same observedT/theta background. GRU future rain is unavailable and set0 with its original label; this is not a dry-weather forecast. Evaporation demand unavailable and explicitly0, not inferred from future observations. Rain sensible enthalpy uses the existing local-soil-temperature approximation. Separate from the primary closed-surface45rating population; no unpaired main/open difference is attributed solely to rain.')
 protocol_path=O/'protocol.json'
 if protocol_path.exists():
  if json.loads(protocol_path.read_text())!=protocol:raise ValueError('Surface study protocol/runtime-patch source changed; use a new experiment directory')
 else:protocol_path.write_text(json.dumps(protocol,indent=2))
 if not (O/'runtime_surface_patch.py').exists():(O/'runtime_surface_patch.py').write_bytes(Path(local.__file__).read_bytes())
 runner_source=Path(__file__).read_bytes();runner_sha=hashlib.sha256(runner_source).hexdigest()
 if not (O/'executed_runner.py').exists():(O/'executed_runner.py').write_bytes(runner_source)
 (O/('runner_'+runner_sha+'.py')).write_bytes(runner_source)
 rows=[];initials=[];history_hashes=[]
 for job in jobs:
  folder=O/job['id'];folder.mkdir(exist_ok=True);receipt=folder/'COMPLETED.json'
  if receipt.exists():d=json.loads(receipt.read_text())
  else:
   source=B/'engineering_population'/protocol['case']/(job['source']+'.npz')
   with np.load(source) as z:
    m=json.loads(source.with_suffix('.json').read_text());rain=z['rain'].copy();times=z['t_h'].copy()
    if job['remove_future_rain']:rain[times>0]=0.
    provenance=copy.deepcopy(m['environment'])
    if job['remove_future_rain']:provenance['rain']='Diagnostic ablation: observed past retained; future rain removed, with all observed futureT/theta unchanged'
    env=Environment(times,z['T'].copy(),z['theta'].copy(),rain,job['mode'],provenance,m['flags'])
   S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
   d=S.assess_coupled('AL_Fairhope_3_NE','2020-11-26 08:00',job['mode'],'GRUr_V4',env_override=env,
    physics_profile=protocol['physics'],arrangement='single_direct',use_surface=True,e_pot_mm_h=0.,h_max_y_m=.02,
    prior_A=250.,proposed_A=750.,search=False,save=True,dt_h=.25,pre_h=96.,search_checkpoint_dir=folder/'journal',tag='surface_rain_'+job['id'])
   d.update(experiment_protocol=protocol,request=job,original_environment_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),observed_history_sha256=m['history_sha256'],
    input_future_rain_mm=float(rain[times>0].sum()))
   tmp=receipt.with_suffix('.tmp')
   with tmp.open('w') as stream:stream.write(json.dumps(d,indent=2,default=str));stream.flush();os.fsync(stream.fileno())
   os.replace(tmp,receipt)
  history_hashes.append(d['observed_history_sha256'])
  row=dict(case=job['id'],status=d['status'],peak_C=d.get('peak_C_at_proposed'),future_input_rain_mm=d['input_future_rain_mm'],source=str(receipt.relative_to(R)),error=d.get('error'))
  if d['status']=='ok':
   f=pd.read_csv(folder/'details'/d['run_id']/'trajectory_at_limit.csv');assert f.t_h.iloc[0]==0. and f.t_h.iloc[-1]==72.
   initials.append(f[['T_conductor_max_C','theta_backfill_mean','theta_native_mean']].iloc[0].to_numpy())
   row.update(final_theta_backfill=float(f.theta_backfill_mean.iloc[-1]),final_theta_near_cable=float(f.theta_near_cable_mean.iloc[-1]),
    max_mass_relative=float(f.mass_residual.abs().max()),max_energy_defect_J_m=float(f.energy_residual_J_per_m.abs().max()),
    infiltrated_pre_and_future_m=d['surface']['infiltrated_m'],runoff_pre_and_future_m=d['surface']['runoff_m'])
  rows.append(row);pd.DataFrame(rows).to_csv(O/'summary.csv',index=False);print(row,flush=True)
 assert len(set(history_hashes))==1
 assert all(np.allclose(initials[0],values,rtol=0,atol=1e-10) for values in initials[1:])
 (O/'COMPLETED.json').write_text(json.dumps(dict(requested=len(jobs),completed=len(rows),successful=sum(r['status']=='ok' for r in rows),scope=protocol['scope']),indent=2))


if __name__=='__main__':main()
