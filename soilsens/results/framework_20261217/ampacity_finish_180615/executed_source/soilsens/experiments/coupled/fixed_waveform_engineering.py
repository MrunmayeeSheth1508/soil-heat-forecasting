"""Full72h fixed-waveform verification and equal-I² loading scenarios."""
from pathlib import Path
import os,json,sys,hashlib,time
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';O=B/'fixed_waveform_engineering'


def waveform(low,hours_low):
 high=float(np.sqrt((24*750.**2-hours_low*low**2)/(24-hours_low)))
 times=[];values=[]
 for day in range(3):times.extend([24.*day,24.*day+hours_low]);values.extend([low,high])
 times.append(72.);values.append(high)
 return dict(t_h=times,values_A=values,interpolation='hold')


def main():
 if (O/'COMPLETED.json').exists():print('SKIP_COMPLETED_STUDY');return
 from soilsens.src.assessment import coupled_service as S
 from soilsens.src.physics.environment import Environment
 from soilsens.experiments.coupled.run_matched import load_shape
 from soilsens.experiments.coupled.replay_lock import replay_lock
 O.mkdir(exist_ok=True)
 source=B/'engineering_population/00_ND_Northgate_5_ESE_20210817/GRUr_V4.npz'
 with np.load(source) as z:
  meta=json.loads(source.with_suffix('.json').read_text());env=Environment(z['t_h'].copy(),z['T'].copy(),z['theta'].copy(),z['rain'].copy(),'trained_forecast',meta['environment'],meta['flags'])
 cases=[dict(id='constant750',shape=dict(t_h=[0.,72.],values_A=[750.,750.],interpolation='hold')),
  dict(id='daily_12h650',shape=waveform(650.,12.)),dict(id='daily_18h700',shape=waveform(700.,18.))]
 protocol=dict(cases=cases,environment_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),service_sha256=S._LOADED_ASSESSMENT_SOURCE_SHA256,
  current_RMS_A=750.,prior_A=250.,pre_h=96.,horizon_h=72.,dt_h=.25,
  scope='Explicit engineering scenarios with identical integral I²dt, not identical Joule energy: resistance varies with temperature. Waveform current in absolute amperes is applied directly; all events are honored. Same forecast, sand study configuration and prior loading; no parameter fitting. Fixed-current peaks above90C are diagnostic failures of the proposed load, not rated permissible currents.')
 (O/'protocol.json').write_text(json.dumps(protocol,indent=2));(O/'executed_runner.py').write_bytes(Path(__file__).read_bytes())
 rows=[]
 for job in cases:
  folder=O/job['id'];folder.mkdir(exist_ok=True)
  with replay_lock(folder/'execution_lock'):
   receipt=folder/'COMPLETED.json'
   if receipt.exists():d=json.loads(receipt.read_text())
   else:
    S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
    d=S.assess_coupled('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast','GRUr_V4',env_override=env,
     physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',prior_A=250.,shape_fn=load_shape(job['shape']),
     search=False,save=True,dt_h=.25,pre_h=96.,search_checkpoint_dir=folder/'journal',tag='fixed_waveform_'+job['id'])
    d['experiment_protocol']=protocol;d['request']=job
    if job['id']=='constant750' and d['status']=='ok':
     old=json.loads((B/'engineering_population/runs/00_ND_Northgate_5_ESE_20210817__GRUr_V4__fixed/COMPLETED.json').read_text())
     d['constant_api_equivalence_delta_C']=d['peak_C_at_proposed']-old['peak_C_at_proposed']
     assert abs(d['constant_api_equivalence_delta_C'])<1e-10
    tmp=receipt.with_suffix('.tmp')
    with tmp.open('w') as stream:stream.write(json.dumps(d,indent=2,default=str));stream.flush();os.fsync(stream.fileno())
    os.replace(tmp,receipt)
   row=dict(case=job['id'],status=d['status'],peak_C=d.get('peak_C_at_proposed'),current_RMS_A=750.,current_min_A=min(job['shape']['values_A']),current_max_A=max(job['shape']['values_A']),source=str(receipt.relative_to(R)))
   if d['status']=='ok':
    f=pd.read_csv(folder/'details'/d['run_id']/'trajectory_at_limit.csv');assert f.t_h.iloc[0]==0. and f.t_h.iloc[-1]==72.
    assert all(np.min(abs(f.t_h-event))<1e-10 for event in job['shape']['t_h'])
    row.update(max_mass_relative=float(f.mass_residual.abs().max()),max_energy_defect_J_m=float(f.energy_residual_J_per_m.abs().max()),
     time_above90_h=float(np.trapezoid((f.T_conductor_max_C>90.).astype(float),f.t_h)),final_theta_backfill=float(f.theta_backfill_mean.iloc[-1]))
   rows.append(row);pd.DataFrame(rows).to_csv(O/'summary.csv',index=False);print(row,flush=True)
 (O/'COMPLETED.json').write_text(json.dumps(dict(requested=len(cases),complete=len(rows),scope=protocol['scope']),indent=2))


if __name__=='__main__':main()
