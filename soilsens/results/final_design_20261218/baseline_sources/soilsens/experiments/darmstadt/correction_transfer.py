"""Matched electrical transfer, with configuration-specific observables and no future cable-state constraints."""
from pathlib import Path
import argparse,copy,hashlib,json,sys,time
import numpy as np,pandas as pd
p=argparse.ArgumentParser();p.add_argument('--resume-state',type=Path);p.add_argument('--resume-sha');p.add_argument('--resume-records',type=Path);p.add_argument('--resume-issue',type=Path);p.add_argument('--angular',type=int);p.add_argument('--liquid-face',choices=['harmonic','integral'],default='harmonic');p.add_argument('--dt',type=float);p.add_argument('--h-fine',type=float);p.add_argument('--warm',type=float);p.add_argument('--warm-mode',choices=['thermal','coupled'],default='thermal');p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--group',choices=['sf','mfiv'],required=True);p.add_argument('--beds',default='sand,silt,loam,fbf');p.add_argument('--loads',default='CL,EVU,PV');p.add_argument('--variants',default='base,corr');p.add_argument('--end',type=float);a=p.parse_args();r=a.root.resolve();a.out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(r),str(r/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import coupled as C,hydro as H
from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint
import reconstruct_darmstadt as D
import cross_section_thermal_solver as X
T,L,W,M=D.load();results=[]
sources={str(f.relative_to(r)):hashlib.sha256(f.read_bytes()).hexdigest() for folder in ['soilsens/src/physics','proposal/code/07_local_ground_model'] for f in (r/folder).glob('*.py')};sources[str(Path(__file__).resolve().relative_to(r))]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def reconcile(node):
 if isinstance(node,dict):
  if node.get('basis')=='derived':node.update(basis='measured',source='Derived from measured current using exact interval RMS; '+node.get('source',''))
  for v in node.values():reconcile(v)
 elif isinstance(node,list):
  for v in node:reconcile(v)
def score(df,col,sid,end):
 t,y=D.ser_of(T,sid,'temperature_C');s=(t>=24)&(t<=end)&np.isfinite(y);v=np.interp(t[s],df.t_h,df[col]);e=v-y[s]
 if not s.any():return None
 return dict(n=int(s.sum()),MAE=float(abs(e).mean()),RMSE=float(np.sqrt(np.mean(e*e))),bias=float(e.mean()),peak_error=float(v.max()-y[s].max()),transient_delta_error=float((v[-1]-v[0])-(y[s][-1]-y[s][0])))
if a.group=='sf':jobs=[('sand',which,r/f'soilsens/results/darmstadt/resumed_20261217/full_sf_v2/SF_{which}_undisturbed_config.json') for which in ['V','VI']]
else:jobs=[(bed,which,r/f'soilsens/results/darmstadt/resumed_20261217/full_mfiv/{bed}_{which}_baseline_config.json') for which in a.loads.split(',') for bed in a.beds.split(',')]
for bed,which,path in jobs:
 for variant in a.variants.split(','):
  name=f'{a.group}_{which}_{bed}_{variant}';start=time.time();m=None;rows=[];status='ok';err=None;maxmass=maxenergy=0.
  try:
   cfg=json.loads(path.read_text());cfg['domain']['cross_section']['h_fine_m']=a.h_fine or (.0025 if a.group=='sf' else .004)
   exp='SF_V_VI' if a.group=='sf' else 'MF_IV_'+which;sid=exp+'_LOAD_'+(which if a.group=='sf' else 'IV');ti,ii=D.ser_of(L,sid,'electrical_load_A');ii=np.maximum(ii,0);end=float(ti[-1]) if a.end is None else a.end;dt=a.dt or (.25 if a.group=='sf' else .5)
   mats={}
   for n in set([bed,'sand']):
    factory=H.CassSaitoMaterial if variant=='corr' and n=='sand' else H.HydraulicMaterial
    options={'clay_fraction':.01} if factory is H.CassSaitoMaterial else {}
    mats[n]=factory(n,'DARM_'+n.upper(),{'sand':.391,'silt':.356,'loam':.364,'fbf':.404}[n],dry_endpoint_head_m=-1e5 if n=='sand' else None,**options)
    if n=='sand':cfg['materials'][n]['conductivity']['dry_extension']='constant_to_zero'
   m=C.CoupledModel(cfg,{bed:bed,'sand':'sand'},mats,transport=a.warm_mode=='coupled',balanced=False,angular_sectors=a.angular,liquid_face=a.liquid_face,conductivity_convention='conductive_reference' if variant=='corr' else 'as_measured',thermal_liquid_gain=(7. if bed=='sand' else 1.) if variant=='corr' else None)
   (a.out/(name+'_config.json')).write_text(json.dumps(cfg,indent=2));warm=a.warm if a.warm is not None else (0. if a.group=='sf' else 720.);m.initialise(0. if a.resume_state else -warm)
   while m.t_h<-1e-9:m.step(float(ii[0]),min(dt,-m.t_h))
   m.transport=True;m.hy.temperature=m.th.T_field().copy();m._set_boundaries()
   def record():
    row=dict(t_h=m.t_h,T_conductor_mean_C=float(np.mean(list(m.th.conductor_temperatures().values()))),T_conductor_max_C=max(m.th.conductor_temperatures().values()),T_conductor_hotspot_C=max((m.th.conductor_hotspot_temperatures() if hasattr(m.th,'angular_sectors') else m.th.conductor_temperatures()).values()),theta_mean=float(m.hy.theta[m.hy.active].mean()),theta_min=float(m.hy.theta[m.hy.active].min()))
    row.update({'T_conductor_'+k+'_C':float(v) for k,v in m.th.conductor_temperatures().items()})
    if a.group=='sf':row['T_pipe_C']=X.probe_value(m.th,cfg['probes'][0],m.th.T)
    return row
   resume_provenance=None
   if a.resume_state:
    if len(jobs)!=1 or len(a.variants.split(','))!=1:raise ValueError('Resume exactly one material/load/variant per invocation')
    if not a.resume_sha or not a.resume_records or not a.resume_issue:raise ValueError('Resume requires state SHA, prefix records and issue checkpoint')
    from soilsens.experiments.darmstadt.resume_support import restore_prefix
    rows,metadata,resume_provenance=restore_prefix(m,a.resume_state,a.resume_sha,a.resume_records,record)
    import shutil
    shutil.copy2(a.resume_issue,a.out/(name+'_issue_state.npz'))
    maxenergy=metadata.get('accumulators',{}).get('max_energy',0.);maxmass=metadata.get('accumulators',{}).get('max_mass',0.)
   else:
    rows=[record()];save_checkpoint(m,a.out/(name+'_issue_state.npz'),context=dict(source_sha256=sources))
   while m.t_h<end-1e-9:
    lo=m.t_h;hi=min(lo+dt,end);x=np.r_[lo,ti[(ti>lo)&(ti<hi)],hi];v=np.interp(x,ti,ii);current=float(np.sqrt(np.sum(np.diff(x)*(v[:-1]**2+v[:-1]*v[1:]+v[1:]**2)/3)/(hi-lo)))
    m.step(current,hi-lo);rows.append(record());d=m.last_diagnostics;maxmass=max(maxmass,d['mass_residual']);maxenergy=max(maxenergy,abs(d['energy_residual_J_per_m']))
    if abs(hi/24-round(hi/24))<1e-9:
     pd.DataFrame(rows).to_csv(a.out/(name+'_progress.csv'),index=False);save_checkpoint(m,a.out/(name+'_accepted_state.npz'),context=dict(source_sha256=sources),accumulators=dict(max_energy=maxenergy,max_mass=maxmass));print(name,hi,rows[-1]['T_conductor_mean_C'],flush=True)
  except Exception as exc:status='failed';err=repr(exc)
  df=pd.DataFrame(rows);df.to_csv(a.out/(name+'.csv'),index=False);done=float(df.t_h.max()) if len(df) else None
  result=dict(resume_provenance=locals().get('resume_provenance'),numerical_budget_scope='Resumed segment plus saved prefix accumulators where available' if a.resume_state else 'Complete run',name=name,group=a.group,bed=bed,loading=which,variant=variant,status=status,error=err,completed_end_h=done,requested_end_h=end if m else None,source_sha256=sources,source_config=str(path.relative_to(r)),source_config_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),physical_options=m.physical_options if m else None,max_mass_relative=maxmass,max_energy_defect_J_m=maxenergy,runtime_s=time.time()-start,warm_mode=a.warm_mode,warm_h=warm,angular_sectors=a.angular,liquid_face=a.liquid_face,dt_h=dt,h_fine_m=cfg['domain']['cross_section']['h_fine_m'],scope='Electrical hindcast; same-run current/weather, no future cable/soil-state constraint. Initial moisture is a cross-run MF III scenario, not a coincident measurement. Sand: published gain7 and Cass .01 scenario. Other materials: nominal gain1 and constant beta4; no clay fit. SF conductor and pipe scored separately.')
  if status=='ok':
   conductor='SF_V_VI_config_'+which+'_conductor' if a.group=='sf' else exp+'_conductor_'+('fluidized_backfill' if bed=='fbf' else bed)
   result['conductor']=score(df,'T_conductor_mean_C',conductor,end)
   result['conductor_hotspot']=score(df,'T_conductor_hotspot_C',conductor,end)
   result['conductor_observable_scope']='Published conductor record; cable/azimuth not individually identified in supplied series. Primary matches historical mean of conductor-volume averages; per-cable values and hotspot are retained as separate observable sensitivities, never sheath or pipe.'
   if a.group=='sf':result['pipe']=score(df,'T_pipe_C','SF_V_VI_config_'+which+'_protection_pipe',end)
  if m is not None:save_checkpoint(m,a.out/(name+'_final_state.npz'),context=dict(status=status,source_sha256=sources))
  (a.out/(name+'.json')).write_text(json.dumps(result,indent=2));results.append(result);pd.json_normalize(results).to_csv(a.out/'summary.csv',index=False);print({k:v for k,v in result.items() if k!='source_sha256'},flush=True)

