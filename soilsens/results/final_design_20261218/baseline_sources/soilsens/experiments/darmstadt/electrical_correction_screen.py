"""Electrical-only prediction after declared initial-state construction; no future T/theta forcing."""
from pathlib import Path
import argparse,copy,hashlib,json,sys,time
import numpy as np,pandas as pd
p=argparse.ArgumentParser();p.add_argument('--h-max-y',type=float);p.add_argument('--adaptive-initial-bounds',action='store_true');p.add_argument('--initial-calibration-cache',type=Path);p.add_argument('--match-issue-water',action='store_true');p.add_argument('--resume-state',type=Path);p.add_argument('--resume-sha');p.add_argument('--resume-records',type=Path);p.add_argument('--resume-issue',type=Path);p.add_argument('--warm-mode',choices=['thermal','coupled'],default='thermal');p.add_argument('--angular',type=int);p.add_argument('--evap-ra',type=float);p.add_argument('--bed-clay',type=float,default=.01);p.add_argument('--h-fine',type=float,default=.004);p.add_argument('--initial-field',type=Path);p.add_argument('--initial-sha');p.add_argument('--initial-offset',type=float,default=0.);p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--cases',default='cass');p.add_argument('--end',type=float,default=336.);p.add_argument('--dt',type=float,default=.5);p.add_argument('--bed',default='sand');p.add_argument('--warm',type=float,default=96.);p.add_argument('--reference',type=float,default=20.);a=p.parse_args();ROOT=a.root.resolve();a.out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import coupled as C,hydro as H
from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial
from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint
import reconstruct_darmstadt as D
import cross_section_thermal_solver as X
T,L,W,M=D.load();tI,I=D.ser_of(L,'MF_III_CL_LOAD_II','electrical_load_A');ts,vs=D.ser_of(T,'MF_III_CL_sheath_'+a.bed,'temperature_C');water=M[(M.sensor_id=='MF_III_CL_VWC_'+a.bed)&(M.volumetric_water_content_pct>0)&(M.volumetric_water_content_pct<100)].sort_values('elapsed_time_h');tm=water.elapsed_time_h.to_numpy();vm=water.volumetric_water_content_pct.to_numpy()/100
sources={f.relative_to(ROOT).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in [ROOT/'soilsens/src/physics/coupled.py',ROOT/'soilsens/src/physics/hydro.py',ROOT/'soilsens/src/physics/initialization.py',ROOT/'soilsens/src/physics/integral_conductivity.py',ROOT/'soilsens/src/physics/angular_cable.py',ROOT/'soilsens/experiments/darmstadt/checkpoint_io.py',ROOT/'soilsens/src/physics/surface.py',ROOT/'proposal/code/07_local_ground_model/cross_section_thermal_solver.py',ROOT/'soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py',Path(__file__).resolve()]}
(a.out/'request.json').write_text(json.dumps({k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},indent=2),encoding='utf8');results=[]
def rms(lo,hi):
    x=np.r_[lo,tI[(tI>lo)&(tI<hi)],hi];y=np.interp(x,tI,I)
    return float(np.sqrt(np.sum(np.diff(x)*(y[:-1]**2+y[:-1]*y[1:]+y[1:]**2)/3)/(hi-lo)))
def sheath(m):return float(np.mean(list(m.th.surface_temperatures().values())))

def record(m,probe):
    row=dict(t_h=m.t_h,T_sheath_C=sheath(m),T_conductor_max_C=max((m.th.conductor_hotspot_temperatures() if hasattr(m.th,'angular_sectors') else m.th.conductor_temperatures()).values()),theta_probe=m.hy.mean_theta_mask(probe),theta_probe_min=float(m.hy.theta[probe].min()),T_probe_C=float(m.th.T_field()[probe].mean()),theta_min=float(m.hy.theta[m.hy.active].min()))
    if hasattr(m.th,'angular_sectors'):
        from soilsens.src.physics.angular_cable import sector_surface_temperatures
        sectors=sector_surface_temperatures(m.th,m.th.T,physical=True)
        values=np.concatenate(sectors)
        row.update(T_sheath_sector_min_C=float(values.min()),T_sheath_sector_max_C=float(values.max()))
        for chain,temperatures in zip(m.th.chains,sectors):
            for sector,value in enumerate(temperatures):row['T_sheath_'+chain['cable']['cable_id']+'_sector'+str(sector)+'_C']=float(value)
    return row
def errors(times,values,mt,my,lo,hi):
    s=(times>=lo)&(times<=hi)&(times>=min(mt))&(times<=max(mt));e=np.interp(times[s],mt,my)-values[s]
    return dict(n=int(s.sum()),MAE=float(abs(e).mean()),RMSE=float(np.sqrt(np.mean(e**2))),bias=float(e.mean()),peak_error=float(np.max(np.interp(times[s],mt,my))-np.max(values[s]))) if s.any() else None
for case in a.cases.split(','):
 began=time.time();cfg0=json.loads((ROOT/f'soilsens/results/darmstadt/resumed_20261217/full_mfiii/{a.bed}_reconciled_liquid_vapour_config.json').read_text(encoding='utf8'));cfg0['domain']['cross_section']['h_fine_m']=a.h_fine
 if a.h_max_y is not None:cfg0['domain']['cross_section']['h_max_y_m']=a.h_max_y
 cfg0['loading']['previous']['current_A']['t_h'][0]=-a.warm-2
 initial=float(cfg0['local_state']['backfill']['theta']['value']);conditioned='issue' in case;trials=[]
 def build(offset=0.):
    cfg=copy.deepcopy(cfg0);cfg['local_state']['backfill']['theta']['value']=initial+offset
    factory=H.HydraulicMaterial if case.startswith('base') else H.CassSaitoMaterial
    mats={}
    for name in set([a.bed,'sand']):
        phi={'sand':.391,'silt':.356,'loam':.364}[name];kwargs={} if factory is H.HydraulicMaterial else {'clay_fraction':a.bed_clay if name==a.bed else .01}
        mats[name]=factory(name,'DARM_'+name.upper(),phi,liquid_viscosity='visc' in case,stefan='stefan' in case,dry_endpoint_head_m=-1e5 if name=='sand' else None,**kwargs)
        if name=='sand':cfg['materials'][name]['conductivity']['dry_extension']='constant_to_zero'
        if 'retention' in case and name=='sand':
            from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import change_K
            change_K(mats[name],'retention_mualem')
    model=C.CoupledModel(cfg,{a.bed:a.bed,'sand':'sand'},mats,transport=conditioned or a.warm_mode=='coupled',vapour=True,vapour_storage=True,thermal_liquid='tl' in case,thermal_liquid_gain=7. if 'gain7' in case else (1. if 'gain1' in case else None),liquid_face='integral' if 'integral' in case else 'harmonic',angular_sectors=a.angular,balanced=False,gravity=True,backfill_init='scenario',footprint_correction=True,conductivity_convention='conductive_reference' if 'cond' in case else 'as_measured',property_reference_C=a.reference)
    probe=(np.hypot(model.g.X,model.g.Y-.723)<=.03)&model.ground
    original=model.th.fixed.copy()
    if conditioned and a.initial_field is None and a.resume_state is None:
        mask=model.th.cable_footprint_mask.copy();model.th.fixed|=mask
        model.th.fixed_T['issue_only_initializer']=(mask,D.ser([-a.warm-1.,0.],[float(vs[0])]*2,'C','scenario','Only issue-time sheath observation extended through assumed prehistory; removed at issue; no future temperature supplied'))
        X._assemble(model.th)
    model.initialise(0. if a.initial_field or a.resume_state else -a.warm)
    while model.t_h<-1e-9:
        model.step(float(I[0]),min(a.dt,-model.t_h))
        if conditioned and abs(model.t_h/24-round(model.t_h/24))<1e-9:print('initializing',case,offset,model.t_h,float(model.hy.mean_theta_mask(probe)),flush=True)
    trials.append(dict(prehistory_theta_offset=offset,issue_theta=float(model.hy.mean_theta_mask(probe)),issue_sheath_C=sheath(model)))
    if conditioned and a.initial_field is None and a.resume_state is None:
        model.th.fixed=original;del model.th.fixed_T['issue_only_initializer'];X._assemble(model.th)
    model.transport=True;model.hy.temperature=model.th.T_field().copy();model._set_boundaries()
    if a.initial_field:
        if not a.initial_sha:raise ValueError('An initial-field source SHA is required')
        from soilsens.src.physics.initialization import import_issue_field
        model.initial_field_provenance=import_issue_field(model,a.initial_field,a.initial_sha)
        trials[-1].update(issue_theta=float(model.hy.mean_theta_mask(probe)),issue_sheath_C=sheath(model),state_source='Imported shared t=0 field; this row supersedes the pre-import placeholder')
    if 'rain' in case:
        from soilsens.src.physics.surface import SurfaceWater
        tr,rain=D.weather(W,'MF_III_CL','precipitation_mm_per_h');ta,air=D.weather(W,'MF_III_CL','air_temperature_C')
        demand=0.
        if a.evap_ra is not None:
            from soilsens.src.physics.surface import hargreaves_reference_mm_day
            days=np.floor(ta/24.).astype(int);lookup={}
            for day in range(int(np.ceil(a.end/24.))):
                values=air[days==day]
                if len(values)<24:raise ValueError('Incomplete daily weather for evaporation scenario')
                lookup[day]=float(hargreaves_reference_mm_day(values.mean(),values.min(),values.max(),a.evap_ra))/24.
            demand=np.array([lookup[min(max(int(np.floor((t-1e-9)/24.)),0),max(lookup))] for t in tr])
            pd.DataFrame(dict(t_h=tr,potential_reference_mm_h=demand)).to_csv(a.out/(case+'_evaporation_demand.csv'),index=False)
        sf=SurfaceWater(tr,rain,model.hmat[a.bed],lambda:float(model.hy.theta[0,model.hy.active[0]].mean()),e_pot_mm_h=demand,water_temperature_fn=lambda t:float(np.interp(t,ta,air)))
        model.surface=sf;model.top_flux=sf.flux;model._set_boundaries()
    return model,probe
 m=None;status='ok';error=None;rows=[];maxenergy=maxmass=0.;fit_offset=a.initial_offset if a.initial_field else 0.
 try:
    resume_offset=0.
    if a.resume_state and a.match_issue_water:
        with np.load(a.resume_issue,allow_pickle=False) as issue_archive:
            issue_metadata=json.loads(str(issue_archive['metadata_json'].item()))
        resume_offset=float(issue_metadata['context']['initial_state_trials'][-1]['prehistory_theta_offset'])
        fit_offset=resume_offset
    m,probe=build(a.initial_offset if a.initial_field else resume_offset)
    if a.match_issue_water and not a.resume_state:
        if conditioned or a.initial_field:raise ValueError('Water-only assimilation must not impose sheath temperature or import another field')
        # Calibrate one initial-state descriptor to ONE issue-time observation.
        # No future water/temperature enters this root solve.
        from scipy.optimize import brentq
        target=float(vm[0]);material=m.hmat[a.bed]
        lower=max(float(material.theta_r)+.001,target-.03)-initial
        upper=min(float(material.theta_s)-.001,target+.03)-initial
        cached_shots={}
        if a.initial_calibration_cache:
            previous=json.loads(a.initial_calibration_cache.read_text(encoding='utf8'))
            checks={'warm_h':a.warm,'warm_mode':a.warm_mode,'h_fine_m':a.h_fine,'dt_h':a.dt,'clay_fraction':a.bed_clay,'property_reference_C':a.reference}
            for key,value in checks.items():
                if previous.get(key)!=value:raise ValueError('Initial-state cache parameter mismatch: '+key)
            if previous.get('physical_options')!=m.physical_options:raise ValueError('Initial-state cache formulation mismatch')
            for name,digest in previous['source_sha256'].items():
                if name!=Path(__file__).resolve().relative_to(ROOT).as_posix() and sources.get(name)!=digest:raise ValueError('Initial-state cache core source mismatch: '+name)
            cached_shots={float(t['prehistory_theta_offset']):float(t['issue_theta'])-target for t in previous['initial_state_trials']}
        def residual(offset):
            offset=float(offset)
            if offset in cached_shots:
                value=cached_shots[offset];print('reused_issue_water_shot',offset,value,flush=True);return value
            candidate,mask=build(offset)
            value=float(candidate.hy.mean_theta_mask(mask))-target
            cached_shots[offset]=value
            print('issue_water_shot',offset,value,flush=True)
            return value
        flo,fhi=residual(lower),residual(upper)
        if a.adaptive_initial_bounds:
            # Expand only the initial-state root bracket, up to material limits.
            # This uses no future temperature or moisture error.
            while flo*fhi>0:
                if flo<0 and fhi<0:
                    candidate=min(float(material.theta_s)-.001-initial,max(upper+.03,2*upper))
                    if candidate<=upper+1e-10:raise ValueError('Issue water target is not bracketed within physical porosity')
                    upper=candidate;fhi=residual(upper)
                elif flo>0 and fhi>0:
                    candidate=max(float(material.theta_r)+.001-initial,min(lower-.03,2*lower))
                    if candidate>=lower-1e-10:raise ValueError('Issue water target is not bracketed above the physical dry limit')
                    lower=candidate;flo=residual(lower)
        offset=brentq(residual,lower,upper,xtol=1e-5)
        fit_offset=float(offset);m,probe=build(fit_offset)
        if abs(float(m.hy.mean_theta_mask(probe))-target)>1e-4:raise RuntimeError('Issue water assimilation failed its independent final check')
    if conditioned and a.initial_field is None and a.resume_state is None:
        discrepancy=float(vm[0]-m.hy.mean_theta_mask(probe))
        if abs(discrepancy)>1e-4:
            step=.01 if discrepancy>0 else -.01;trial,pr=build(step);slope=(trial.hy.mean_theta_mask(pr)-trials[0]['issue_theta'])/step
            if slope<=0:raise RuntimeError('Initial-state moisture response is not monotone in the bracket')
            fit_offset=float(np.clip(discrepancy/slope,-.03,.03));m,probe=build(fit_offset)
    resume_provenance=None
    if a.resume_state:
        if not a.resume_sha or not a.resume_records or not a.resume_issue:raise ValueError('Resume requires state SHA, prefix records and original issue-state checkpoint')
        from soilsens.experiments.darmstadt.resume_support import restore_prefix
        rows,metadata,resume_provenance=restore_prefix(m,a.resume_state,a.resume_sha,a.resume_records,lambda:record(m,probe))
        shutil_source=a.resume_issue
        import shutil
        shutil.copy2(shutil_source,a.out/(case+'_issue_state.npz'))
        maxenergy=metadata.get('accumulators',{}).get('max_energy',0.);maxmass=metadata.get('accumulators',{}).get('max_mass',0.)
        trials=metadata.get('context',{}).get('initial_state_trials',[])
    else:
        rows=[record(m,probe)];save_checkpoint(m,a.out/(case+'_issue_state.npz'),context=dict(case=case,sources=sources,initial_state_trials=trials))
    while m.t_h<a.end-1e-9:
        end=min(m.t_h+a.dt,a.end);current=rms(m.t_h,end);m.step(current,end-m.t_h);rows.append(record(m,probe));d=m.last_diagnostics
        maxenergy=max(maxenergy,abs(d['energy_residual_J_per_m']));maxmass=max(maxmass,d['mass_residual'])
        if abs(end/24-round(end/24))<1e-9:
            pd.DataFrame(rows).to_csv(a.out/(case+'_progress.csv'),index=False);save_checkpoint(m,a.out/(case+'_accepted_state.npz'),context=dict(case=case,source_sha256=sources,initial_state_trials=trials),accumulators=dict(max_energy=maxenergy,max_mass=maxmass));print(case,end,rows[-1]['T_sheath_C'],rows[-1]['theta_probe'],flush=True)
 except Exception as exc:status='failed';error=repr(exc)
 frame=pd.DataFrame(rows);frame.to_csv(a.out/(case+'.csv'),index=False)
 done=float(frame.t_h.max()) if len(frame) else None
 result=dict(initial_calibration_cache=str(a.initial_calibration_cache) if a.initial_calibration_cache else None,initial_bounds_policy='Expanded root bracket bounded by material residual water/porosity; only issue-time VWC used' if a.adaptive_initial_bounds else 'Predeclared +/-0.03 initial-state sensitivity envelope',initial_water_assimilated=a.match_issue_water,initial_water_assimilation_scope='Single issue-time VWC target; uniform prehistory theta descriptor. The explicit initial_bounds_policy and initial_state_trials define the interval. No sheath or future target used; no Gaussian sensor-error distribution or true prehistory is inferred.' if a.match_issue_water else None,resume_provenance=locals().get('resume_provenance'),numerical_budget_scope='Resumed segment plus saved prefix accumulators where available' if a.resume_state else 'Complete run',case=case,status=status,error=error,completed_end_h=done,requested_end_h=a.end,source_sha256=sources,formulation=C.FORMULATION_VERSION,physical_options=getattr(m,'physical_options',{}) if m is not None else {},initial_state_conditioning=conditioned or a.match_issue_water,warm_mode=a.warm_mode,warm_h=a.warm,dt_h=a.dt,h_fine_m=a.h_fine,h_max_y_m=a.h_max_y,initial_field_provenance=getattr(m,'initial_field_provenance',None) if m is not None else None,initial_state_trials=trials,prehistory_theta_offset=fit_offset,property_reference_C=a.reference,thermal_liquid=bool('tl' in case or 'gain' in case),legacy_thermal_liquid_flag='tl' in case,clay_fraction=a.bed_clay if not case.startswith('base') else None,elapsed_s=time.time()-began,max_step_energy_defect_J_m=maxenergy,max_mass_relative=maxmass,surface_counters=m.surface.snapshot() if m is not None and m.surface else None,evaporation_Ra_MJ_m2_day=a.evap_ra,evaporation_scope='FAO56 Hargreaves reference-grass demand used as an explicit bare-soil demand scenario; calendar/radiation unavailable; no calibration against cable/moisture targets' if a.evap_ra is not None else None,surface_assumptions=('Measured hour-ending rainfall, no ponding; estimated reference demand scenario' if a.evap_ra is not None else 'Measured hour-ending rainfall, no ponding, Epot=0 (unmeasured)')+'; rain temperature=air' if 'rain' in case else 'Closed water boundaries',scope='Electrical current drives every t>0 step. Only issue-time sheath/moisture inform conditioned initial states; all conditioning removed at t=0. Reference 20 C decomposition is an explicit measurement-temperature scenario, not a fitted multiplier.')
 if len(frame):
    result.update(temperature=errors(ts,vs,frame.t_h,frame.T_sheath_C,24.,min(a.end,done)),moisture=errors(tm,vm,frame.t_h,frame.theta_probe,24.,min(a.end,done)),model_drying_drop=float(frame.theta_probe.iloc[0]-frame.theta_probe.iloc[-1]),observed_drying_drop=float(vm[0]-np.interp(done,tm,vm)),initial_sheath_error_C=float(frame.T_sheath_C.iloc[0]-vs[0]),initial_theta_error=float(frame.theta_probe.iloc[0]-vm[0]))
    save_checkpoint(m,a.out/(case+'_final_state.npz'),context=dict(case=case,status=status,source_sha256=sources))
 (a.out/(case+'.json')).write_text(json.dumps(result,indent=2),encoding='utf8');results.append(result);pd.json_normalize(results).to_csv(a.out/'summary.csv',index=False);print(json.dumps(result),flush=True)
