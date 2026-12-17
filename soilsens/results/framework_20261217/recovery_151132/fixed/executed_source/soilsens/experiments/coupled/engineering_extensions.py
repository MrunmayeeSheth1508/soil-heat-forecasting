"""Explicit engineering uncertainty, prehistory and forecast-ablation scenarios."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import numpy as np
import pandas as pd

p=argparse.ArgumentParser();p.add_argument('--resume',action='store_true');p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--case',required=True);a=p.parse_args()
r=a.root.resolve();a.out.mkdir(parents=True,exist_ok=a.resume);sys.path[:0]=[str(r),str(r/'proposal/code/07_local_ground_model')]
if a.resume and (a.out/'result.json').exists():
 print('SKIP_COMPLETED',a.case,flush=True);sys.exit(0)
import torch;torch.set_num_threads(1)
from soilsens.src.assessment import coupled_service as S
from soilsens.src.forecasting.inference import forecast_issue
from soilsens.src.forecasting.development_residuals import development_residuals
from soilsens.src.physics import environment as E
S.RUNS=a.out/'runs';S.DB=S.RUNS/'registry.sqlite'
station='ND_Northgate_5_ESE';issue='2018-05-25 08:00:00';model='GRUp_V3+PM' if a.case=='pm' else 'GRUp_V3'
pre=int(a.case.removeprefix('warm')) if a.case.startswith('warm') else 96
env=E.build_environment(forecast_issue(station,issue,model),'trained_forecast',pre_h=pre)
metadata=None
if a.case.startswith('residual'):
    seed=int(a.case.removeprefix('residual'))
    t,m,indices,data,metadata=development_residuals(model,root=r)
    j=int(np.random.default_rng(seed).integers(len(t)));idx=int(indices[j])
    metadata=dict(metadata,draw_seed=seed,pool_index=j,target_row=idx,source_station=str(data['station'][idx]),source_issue=str(data['time'][idx]))
    np.savez_compressed(a.out/'selected_residual.npz',temperature=t[j],moisture=m[j])
    env=E.with_residual(env,t[j],m[j]);env.provenance['residual_source']=metadata
kw=dict(arrangement='single_direct',backfill_material='sand_bed',h_fine_m=.004,
    balanced=False,transport=True,dry_endpoint_head_m=-1e5,measured_gap_policy='interpolate_labelled',
    vapour_model='cass_saito',clay_fraction=.01,conductivity_convention='conductive_reference',
    thermal_liquid_gain=7.,angular_sectors=8,liquid_face='integral')
if a.case=='trefoil':kw['arrangement']='trefoil_direct'
if a.case=='two_circuits':kw['arrangement']='two_circuits'
if a.case=='balanced':kw['balanced']=True
if a.case=='kminus15':kw['k_scale']=.85
if a.case=='kplus15':kw['k_scale']=1.15
if a.case not in ['balanced','kminus15','kplus15']:kw['physics_profile']='sand_study_angular_integral_v1'
columns=dict(t_h=env.t_h,rain_mm_h=env.rain_mm_h)
for i,d in enumerate(E.DEPTHS_M):columns[f'T_{d}m_C']=env.T[i];columns[f'theta_{d}m']=env.theta[i]
pd.DataFrame(columns).to_csv(a.out/'environment.csv',index=False)
sources={str(f.relative_to(r)):hashlib.sha256(f.read_bytes()).hexdigest() for folder in ['soilsens/src/physics','soilsens/src/forecasting','soilsens/src/assessment'] for f in (r/folder).glob('*.py')}
sources[str(Path(__file__).resolve().relative_to(r))]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
(a.out/'request.json').write_text(json.dumps(dict(case=a.case,pre_h=pre,model=model,options=kw,residual=metadata,source_sha256=sources),indent=2))
result=S.assess_coupled(station,issue,'trained_forecast',model,env_override=env,prior_A=250.,
    proposed_A=750.,search=True,save=True,I_guess=500.,dt_h=1.,pre_h=pre,tag=a.case,search_checkpoint_dir=a.out/'search_checkpoints',**kw)
result.update(extension=a.case,residual_provenance=metadata,source_sha256=sources,
    scope_extension='One fixed issue. Whole-horizon conductor hotspot search with coupled prehistory; residual trajectories drawn before outcomes using purged 2016-2017 development data. Material perturbations and balanced source are separate sensitivities, not probabilities. No coverage or safety certification from this small ensemble.')
(a.out/'result.json').write_text(json.dumps(result,indent=2,default=str));print(result['status'],result.get('I_star_A'),result.get('search',{}).get('error'),flush=True)
