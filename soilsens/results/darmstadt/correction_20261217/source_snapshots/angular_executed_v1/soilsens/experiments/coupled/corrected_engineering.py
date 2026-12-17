"""Representative causal forecast-to-whole-horizon ampacity reruns, with matched physical before/after."""
from pathlib import Path
import argparse,hashlib,json,sys
import numpy as np,pandas as pd
p=argparse.ArgumentParser();p.add_argument('--arrangement');p.add_argument('--mode');p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--set',choices=['preflight','modes','installations','stress'],default='preflight');a=p.parse_args();r=a.root.resolve();a.out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(r),str(r/'proposal/code/07_local_ground_model')]
import torch;torch.set_num_threads(1)
from soilsens.src.assessment import coupled_service as S
from soilsens.src.forecasting.inference import forecast_issue,checkpoint_family
from soilsens.src.physics import environment as E
from soilsens.experiments.coupled.run_matched import load_shape
S.RUNS=a.out/'runs';S.DB=S.RUNS/'registry.sqlite'
station='ND_Northgate_5_ESE';issue='2018-05-25 08:00:00';model='GRUp_V3';fc=forecast_issue(station,issue,model)
provenance={'forecast_family':checkpoint_family(model),'forecast_model':model,'station':station,'issue':issue,'sha256':{str(f.relative_to(r)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [r/'soilsens/models/purged/gru_V3.pt',r/'soilsens/models/cache/scaler.pkl',r/'soilsens/src/forecasting/inference.py',r/'soilsens/src/physics/environment.py',Path(__file__).resolve()]}}
(a.out/'forecast_provenance.json').write_text(json.dumps(provenance,indent=2))
if a.set=='preflight':specs=[('persistence','single_direct',None,None)]
elif a.set=='modes':specs=[(mode,'single_direct',None,None) for mode in ['fixed_reference','persistence','trained_forecast','observed_future']]
elif a.set=='installations':specs=[('trained_forecast',arr,None,None) for arr in ['trefoil_direct','single_ducted','two_circuits']]
else:
 shape=load_shape(dict(t_h=[0,8,12,16,20,32,36,40,44,56,60,64,68,72],values_A=[100,100,400,400,100,100,400,400,100,100,400,400,100,100],interpolation='hold'))
 specs=[('trained_forecast','single_direct',dict(dT=5.,theta_scale=.5),None),('trained_forecast','single_direct',None,shape)]
if a.mode:specs=[x for x in specs if x[0]==a.mode]
if a.arrangement:specs=[(mode,a.arrangement,scenario,shape) for mode,arr,scenario,shape in specs]
from soilsens.src.physics import coupled as C
original_peak=C.peak_for
def logged_peak(*args,**kwargs):
    print('candidate',float(args[2](0.)), 'dt',args[4] if len(args)>4 else kwargs.get('dt_h'),flush=True)
    try:
        result=original_peak(*args,**kwargs)
        print('candidate_completed',result[0] if isinstance(result,tuple) else result,flush=True)
        return result
    except BaseException as exc:
        print('candidate_refused',type(exc).__name__,str(exc),flush=True);raise
C.peak_for=logged_peak
rows=[]
for mode,arr,scenario,shape in specs:
 env=E.build_environment(fc,mode,pre_h=96,horizon_h=72)
 columns={'t_h':env.t_h,'rain_mm_h':env.rain_mm_h}
 for i,d in enumerate(E.DEPTHS_M):columns[f'T_{d}m_C']=env.T[i];columns[f'theta_{d}m']=env.theta[i]
 pd.DataFrame(columns).to_csv(a.out/f'{mode}_environment.csv',index=False)
 for variant in ['base','corr']:
  tag=mode+'_'+arr+'_'+variant+('_stress' if scenario else '')+('_pulsed' if shape else '')
  kw=dict(arrangement=arr,backfill_material='sand_bed',h_fine_m=.004,balanced=False,transport=True,dry_endpoint_head_m=-1e5,measured_gap_policy='interpolate_labelled')
  if variant=='corr':kw.update(vapour_model='cass_saito',clay_fraction=.01,conductivity_convention='conductive_reference',thermal_liquid_gain=7.)
  if scenario:kw['scenario']=scenario
  result=S.assess_coupled(station,issue,mode,model,env_override=env,prior_A=250.,search=True,save=True,I_guess=500.,dt_h=1.,shape_fn=shape,tag=tag,**kw)
  result.update(variant=variant,forecast_family=checkpoint_family(model),evaluation_scope='Causal forecast modes supply no future observed cable/moisture/rain. Observed_future is a separately labelled retrospective environmental reference. Climate stress is a scenario. Thermal limit is checked over all 72 h, including off-peak current periods.')
  (a.out/(tag+'.json')).write_text(json.dumps(result,indent=2,default=str));rows.append(result);pd.json_normalize(rows).to_csv(a.out/'summary.csv',index=False)
  print(tag,result['status'],result.get('I_star_A'),result.get('peak_C'),result.get('search',{}).get('error'),flush=True)
