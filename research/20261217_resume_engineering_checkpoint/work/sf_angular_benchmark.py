"""Electrical cable/duct thermal tests of angular spreading; no resistance fitting."""
from pathlib import Path
import argparse,hashlib,json,sys,time
import numpy as np,pandas as pd
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--scope',choices=['internal','full'],default='internal');p.add_argument('--which',default='V,VI');p.add_argument('--sectors',default='legacy,1,8,16');p.add_argument('--h-fine',type=float,default=.0025);p.add_argument('--end',type=float);a=p.parse_args();r=a.root.resolve();a.out.mkdir(exist_ok=False,parents=True);sys.path[:0]=[str(r),str(r/'proposal/code/07_local_ground_model')]
import cross_section_thermal_solver as X
import reconstruct_darmstadt as D
from soilsens.src.physics import angular_cable as A
T,L,W,M=D.load();results=[]
sources={str(f.relative_to(r)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(X.__file__),Path(A.__file__),Path(D.__file__),Path(__file__).resolve()]}
def score(df,column,sid,lo,hi):
 t,y=D.ser_of(T,sid,'temperature_C');s=(t>=lo)&(t<=hi)&np.isfinite(y)
 if not s.any():return None
 v=np.interp(t[s],df.t_h,df[column]);e=v-y[s]
 return dict(n=int(s.sum()),MAE=float(abs(e).mean()),RMSE=float(np.sqrt(np.mean(e*e))),bias=float(e.mean()),peak_error=float(v.max()-y[s].max()),transient_delta_error=float(v[-1]-v[0]-y[s][-1]+y[s][0]))
for which in a.which.split(','):
 source=r/(f'soilsens/results/darmstadt/mechanism_20261217/sf_internal_v2/{which}_baseline_config.json' if a.scope=='internal' else f'soilsens/results/darmstadt/resumed_20261217/full_sf_v2/SF_{which}_undisturbed_config.json')
 for n in a.sectors.split(','):
  began=time.time();label=f'{which}_{a.scope}_{n}';status='ok';error=None;df=None
  try:
   cfg=json.loads(source.read_text());cfg['domain']['cross_section']['h_fine_m']=a.h_fine
   if a.end is not None:cfg['loading']['future']['current_A']['t_h']=[t for t in cfg['loading']['future']['current_A']['t_h'] if t<=a.end] # replaced below with consistent truncation
   if a.end is not None:
    original=json.loads(source.read_text())['loading']['future']['current_A'];end=a.end;t=np.asarray(original['t_h']);v=np.asarray(original['values']);mask=t<end
    cfg['loading']['future']['current_A'].update(t_h=np.r_[t[mask],end].tolist(),values=np.r_[v[mask],np.interp(end,t,v)].tolist())
   else:end=max(cfg['loading']['future']['current_A']['t_h'])
   model=X.build_model(cfg,footprint_correction=True,angular_sectors=None if n=='legacy' else int(n));df=X.simulate(cfg,dt_s=900.,model=model)
   cols=[c for c in df if c.startswith('T_conductor_')];df['conductor_mean_C']=df[cols].mean(axis=1);df['conductor_max_cable_mean_C']=df[cols].max(axis=1)
   df.to_csv(a.out/(label+'.csv'),index=False);(a.out/(label+'_config.json')).write_text(json.dumps(cfg,indent=2))
   scores={name:score(df,'conductor_mean_C',f'SF_V_VI_config_{which}_conductor',lo,hi) for name,lo,hi in [('full',24.,end),('early_constant',96.,min(432.,end)),('late_dynamic',792.,end)]}
   result=dict(conductor=scores,pipe=score(df,'probe_pipe_outer_ring_C',f'SF_V_VI_config_{which}_protection_pipe',24.,end) if a.scope=='full' else None,max_energy_balance_J_m=float(df.energy_balance_residual_J_per_m.abs().max()),generated_J_m=float(df.attrs['total_generated_J_per_m']))
  except Exception as exc:status='failed';error=repr(exc);result={}
  result.update(name=label,status=status,error=error,scope='Conditional measured-pipe diagnostic; future pipe observations supplied as reservoir' if a.scope=='internal' else 'Electrical thermal hindcast with constant cross-run moisture; no future cable/pipe target supplied. Cold-surface freezing enthalpy and hydraulic dynamics are outside this reduced thermal-only comparison.',completed_end_h=float(df.t_h.max()) if df is not None else None,requested_end_h=end if 'end' in locals() else None,sectors=n,h_fine_m=a.h_fine,source_sha256=sources,source_config=str(source.relative_to(r)),source_config_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),runtime_s=time.time()-began,physical_changes='Resolve Fourier conduction within existing cable layers and material half-cell interfaces. Same radii,k,Cv and electrical source. No fitted contact or source multiplier.')
  (a.out/(label+'.json')).write_text(json.dumps(result,indent=2));results.append(result);pd.json_normalize(results).to_csv(a.out/'summary.csv',index=False);print({k:v for k,v in result.items() if k!='source_sha256'},flush=True)
