"""Untuned complete duct/cable/ground rerun with joint conductor/pipe targets."""
from pathlib import Path
import argparse,hashlib,json,math,sys,time
import numpy as np
import pandas as pd
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
ROOT=Path(__file__).resolve().parents[3] if 'experiments' in str(Path(__file__)) else Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
import reconstruct_darmstadt as D
import cross_section_thermal_solver as X
a.out.mkdir(parents=True,exist_ok=False);T,L,W,M=D.load();summaries=[]
sources={f.relative_to(ROOT).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for folder in ['soilsens/src/physics','proposal/code/07_local_ground_model'] for f in sorted((ROOT/folder).glob('*.py'))}
sources['full_sf_reconstruction.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def rms(t,v,lo,hi):
    x=np.r_[lo,t[(t>lo)&(t<hi)],hi];y=np.interp(x,t,v)
    return float(np.sqrt(np.sum(np.diff(x)*(y[:-1]**2+y[:-1]*y[1:]+y[1:]**2)/3)/(hi-lo)))
def score(times,values,sid,lo=24.,hi=None):
    t,v=D.ser_of(T,sid,'temperature_C');s=(t>=lo)&(t<=max(times) if hi is None else t<=hi)&np.isfinite(v);e=np.interp(t[s],times,values)-v[s]
    return dict(n=int(s.sum()),MAE_C=float(np.abs(e).mean()),RMSE_C=float(np.sqrt(np.mean(e*e))),bias_C=float(e.mean()))
for which,interior in [('V','duct_air'),('VI','duct_grout')]:
 for state in ['undisturbed','near_cable']:
    name='SF_'+which+'_'+state;began=time.time()
    t,I=D.ser_of(L,'SF_V_VI_LOAD_'+which,'electrical_load_A');I=np.maximum(I,0.);end=float(t[-1]);dt=.25
    knots=np.unique(np.r_[np.arange(0,end,dt),end]);current=[rms(t,I,x,y) for x,y in zip(knots[:-1],knots[1:])];current.append(current[-1])
    future={'current_A':D.ser(knots,current,'A','derived','Exact interval RMS of nonnegative raw piecewise-linear current; held on each interval'),'basis':'measured','source':'same-run SF current, processed by interval RMS'}
    previous={'current_A':D.ser([-2.,0.],[0.,0.],'A','scenario','Zero-load initial history; actual earlier spatial thermal field unavailable'),'basis':'scenario','source':'assumed'}
    air_t,air=D.weather(W,'SF_V_VI','air_temperature_C');soil_t,soil=D.weather(W,'SF_V_VI','soil_temperature_0p8m_C')
    tt=np.arange(-3.,end+2.,.5);prof=dict(depths_m=[0.,.8,3.],t_h=tt.tolist(),values=[np.interp(tt,air_t,air).tolist(),np.interp(tt,soil_t,soil).tolist(),np.full(len(tt),soil.mean()).tolist()],unit='C',basis='scenario',source='Same-run air/0.8m observations; air as surface and record mean at 3m are unmeasured boundary assumptions')
    sensor='MF_III_CL_VWC_sand'+('_undisturbed' if state=='undisturbed' else '')
    raw=M[M.sensor_id==sensor].volumetric_water_content_pct.to_numpy(float);raw=raw[np.isfinite(raw)&(raw>0)&(raw<100)]
    theta=float(raw.mean()/100.)
    rect=dict(shape='rectangle',width_m=D.sn(60.,'m','scenario','Whole modeled native soil'),height_m=D.sn(3.,'m','scenario','Whole modeled native soil'),centre_offset_m=D.sn(0.,'m','scenario','centred'),top_depth_m=D.sn(0.,'m','scenario','grade'),material_ref='sand')
    cables=D.cable_entries(['C1','C2','C3'],D.bundle_positions(0.,D.DUCT_CENTRE_DEPTH,'bottom'),'D','SF_'+which)
    cfg=D.base_cfg(name,cables,D.darmstadt_trefoil()['cable_types']['MV150'],prof,previous,future,(-3.,3.),3.,'dirichlet_profile','dirichlet_profile','dirichlet_profile',.0025,[dict(name='pipe_outer_ring',kind='duct_wall_outer_ring_mean',duct_id='D')],theta,theta,rect,ducts=D.duct_def(interior),burial=D.DUCT_CENTRE_DEPTH)
    (a.out/(name+'_config.json')).write_text(json.dumps(cfg,indent=2),encoding='utf8')
    try:
        df=X.simulate(cfg,dt_s=dt*3600);cols=[k for k in df if k.startswith('T_conductor_')];df['conductor_mean_C']=df[cols].mean(axis=1);df['conductor_max_C']=df[cols].max(axis=1)
        df.to_csv(a.out/(name+'.csv'),index=False)
        result=dict(name=name,status='ok',completed_end_h=float(df.t_h.max()),requested_end_h=end,dt_h=dt,h_fine_m=.0025,theta_scenario=theta,moisture_source=sensor,scope='Full internal plus ground conditional on cross-run moisture; no contact/gap/heat/conductivity fit; bottom placement and homogenised air remain assumptions; pipe ring mean approximates point sensor',source_sha256=sources,conductor=score(df.t_h,df.conductor_mean_C,'SF_V_VI_config_'+which+'_conductor'),pipe=score(df.t_h,df.probe_pipe_outer_ring_C,'SF_V_VI_config_'+which+'_protection_pipe'),max_energy_residual_J_m=float(df.energy_balance_residual_J_per_m.abs().max()),generated_J_m=float(df.attrs['total_generated_J_per_m']),runtime_s=time.time()-began)
    except Exception as e:result=dict(name=name,status='failed',error=repr(e),source_sha256=sources,runtime_s=time.time()-began)
    (a.out/(name+'.json')).write_text(json.dumps(result,indent=2),encoding='utf8');summaries.append(result);pd.json_normalize(summaries).to_csv(a.out/'summary.csv',index=False);print(json.dumps(result),flush=True)
