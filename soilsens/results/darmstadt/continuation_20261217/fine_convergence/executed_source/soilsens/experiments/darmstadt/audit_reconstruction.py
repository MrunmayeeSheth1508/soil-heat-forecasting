"""Untuned, source-traceable MF_III reconstruction comparisons after the physics audit.

--root selects a frozen/corrected checkout in a separate process. No existing
result is overwritten: --out must be an explicitly selected new directory.
Figure-derived depth, spatial initial state and probe are declared scenarios.
"""
from pathlib import Path
import argparse,copy,hashlib,json,sys,time
import numpy as np
import pandas as pd

def args():
    a=argparse.ArgumentParser()
    a.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[3])
    a.add_argument('--out',type=Path,required=True)
    a.add_argument('--beds',default='sand,silt,loam')
    a.add_argument('--cases',default='legacy,reconciled')
    a.add_argument('--modes',default='thermal_only')
    a.add_argument('--end',type=float,default=648.)
    a.add_argument('--dt',type=float,default=1.)
    a.add_argument('--hfine',type=float,default=.01)
    a.add_argument('--depth-shift',type=float,default=0.)
    a.add_argument('--xhalf',type=float)
    a.add_argument('--domain-depth',type=float)
    a.add_argument('--sand-cass-clay',type=float,help='Unfitted sand-only Cass/Saito clay-fraction scenario with explicit dry endpoint; not a calibrated default')
    a.add_argument('--surface-rain-only',action='store_true',help='Separate scenario: measured hour-ending rain, Epot=0, rain temperature=air; not a full atmospheric balance')
    a.add_argument('--balanced',action='store_true',help='Declared maintained background; default off for physical redistribution')
    a.add_argument('--prescribed-policy',choices=['refuse','clip_labelled'],default='refuse')
    a.add_argument('--warm-h',type=float,default=96.)
    a.add_argument('--warmup-water',choices=['evolve','fixed'],default='evolve',help='fixed preserves first-observed liquid moisture for the issue-time initial state; evolve back-extends it through assumed prehistory')
    a.add_argument('--top-boundary',choices=['dirichlet_profile','adiabatic'],default='dirichlet_profile',help='adiabatic is a declared zero-heat-flux sensitivity, not a measured surface condition')
    return a.parse_args()


def execution_identity(cfg,case,mode,options,loading_processing,source_hashes):
    """Identify physical execution, including optional scenarios, across output paths."""
    controls={k:v for k,v in vars(options).items() if k not in ('root','out')}
    return hashlib.sha256(json.dumps([2,cfg,case,mode,controls,loading_processing,source_hashes],sort_keys=True).encode()).hexdigest()

def main(a):
    a.root=a.root.resolve()
    sys.path[:0]=[str(a.root),str(a.root/'proposal/code/07_local_ground_model'),str(a.root/'soilsens/experiments/darmstadt')]
    import mf_iii_coupled as M3
    import reconstruct_darmstadt as D
    import radial_thermal_solver as R
    from soilsens.src.physics import coupled as C,surface as SF
    from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint
    a.out.mkdir(parents=True,exist_ok=True)
    T,L,W,M=D.load()
    (a.out/'request.json').write_text(json.dumps({k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},indent=2),encoding='utf8')
    source_hashes={str(p.relative_to(a.root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
        [a.root/'soilsens/src/physics/coupled.py',a.root/'soilsens/src/physics/hydro.py',a.root/'proposal/code/07_local_ground_model/cross_section_thermal_solver.py',a.root/'soilsens/src/physics/surface.py',a.root/'soilsens/experiments/darmstadt/checkpoint_io.py',a.root/'soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py',Path(__file__).resolve()]}

    def moisture(sensor):
        raw=M[M.sensor_id==sensor].sort_values('elapsed_time_h')
        valid=raw[np.isfinite(raw.volumetric_water_content_pct)&(raw.volumetric_water_content_pct>0)&(raw.volumetric_water_content_pct<=100)]
        if valid.empty:raise ValueError(f'No valid initial moisture: {sensor}')
        return valid.elapsed_time_h.to_numpy(float),valid.volumetric_water_content_pct.to_numpy(float)/100,int(len(raw)-len(valid))

    def rms_current(times,values,start,end):
        knots=np.r_[start,times[(times>start)&(times<end)],end]
        vv=np.interp(knots,times,values)
        return float(np.sqrt(np.sum(np.diff(knots)*(vv[:-1]**2+vv[:-1]*vv[1:]+vv[1:]**2)/3)/(end-start)))

    summaries=[]
    for bed in a.beds.split(','):
      for case in a.cases.split(','):
       for mode in a.modes.split(','):
        if mode not in ('thermal_only','liquid','liquid_vapour','prescribed'):
            raise ValueError(f'Unknown physics mode {mode}')
        label=f'{bed}_{case}_{mode}';path=a.out/(label+'.json')
        if path.exists():
            summaries.append(json.loads(path.read_text()));continue
        started=time.time();cfg,tI,I,meta,_=M3.build(bed,0.,a.end,a.hfine,a.dt)
        if case not in ('legacy','width','exterior','initial','depth','loading','reconciled'):
            raise ValueError(f'Unknown comparison case {case}')
        width=case in ('width','reconciled');exterior=case in ('exterior','reconciled')
        init=case in ('initial','reconciled');depth=case in ('depth','reconciled')
        loading=case in ('loading','reconciled')
        if width:
            cfg['installation']['backfill']['width_m']['value']=6.
            cfg['installation']['backfill']['width_m']['source']='Primary paper Figure 2: transverse width 6 m; 3.5 m is longitudinal section length'
            cfg['domain']['cross_section']['x_min_m']['value']=-3.
            cfg['domain']['cross_section']['x_max_m']['value']=3.
        if depth:
            # 20 cm config-II offset relative to config-IV layout; absolute arrow
            # interpreted as bundle underside. Exact survey coordinates unavailable.
            centroid=.623+.2+a.depth_shift
            radius=D.R_S
            for index,cab in enumerate(cfg['cables']):
                cab['position']['depth_m']['value']=centroid+(-2*radius/np.sqrt(3) if index%3==0 else radius/np.sqrt(3))
                cab['position']['depth_m']['basis']='scenario'
                cab['position']['depth_m']['source']='Figure 2: config II MV row about 20 cm below upper cable level; underside/centroid interpretation uncertain'
            cfg['installation']['burial']['depth_m']['value']=centroid
        else:centroid=float(cfg['installation']['burial']['depth_m']['value'])
        tm,mv,invalid=moisture(f'MF_III_CL_VWC_{bed}')
        tu,vu,invalid_native=moisture('MF_III_CL_VWC_sand_undisturbed')
        if init:
            cfg['local_state']['backfill']['theta']['value']=float(mv[0])
            cfg['local_state']['native_near']['theta']['value']=float(vu[0])
            for name in ('backfill','native_near'):
                cfg['local_state'][name]['theta']['basis']='scenario'
                cfg['local_state'][name]['theta']['source']='First valid same-run sensor; uniform spatial extension is assumed, not measured'
        if loading:
            tI,I=D.ser_of(L,'MF_III_CL_LOAD_II','electrical_load_A')
            if not np.isfinite(I).all() or (I<0).any():raise ValueError('Invalid source loading')
            ti=np.unique(np.r_[0.,tI[(tI>0)&(tI<a.end)],a.end])
            cfg['loading']['future']['current_A']=D.ser(ti,np.interp(ti,tI,I),'A','measured','Raw same-run current, piecewise linear; interval RMS preserves integral of I squared')
        if a.xhalf:
            cfg['domain']['cross_section']['x_min_m']['value']=-a.xhalf
            cfg['domain']['cross_section']['x_max_m']['value']=a.xhalf
        if a.domain_depth:cfg['domain']['cross_section']['depth_max_m']['value']=a.domain_depth
        cfg['domain']['cross_section']['top']=getattr(a,'top_boundary','dirichlet_profile')
        warm_h=float(getattr(a,'warm_h',96.))
        warmup_water=getattr(a,'warmup_water','evolve')
        cfg['loading']['previous']['current_A']['t_h'][0]=-warm_h-2.
        kw=dict(transport=mode in ('liquid','liquid_vapour'),vapour=mode=='liquid_vapour',vapour_storage=mode=='liquid_vapour')
        mats={name:M3.hyd(name) for name in {bed,'sand'}}
        cass_clay=getattr(a,'sand_cass_clay',None)
        if cass_clay is not None:
            if bed!='sand':raise ValueError('The declared Cass scenario is for sand only')
            from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial
            mats={'sand':CassHydraulicMaterial('sand',mats['sand'].dataset_id,mats['sand'].phi,clay_fraction=cass_clay,dry_endpoint_head_m=-1e5)}
            cfg['materials']['sand']['conductivity']['dry_extension']='constant_to_zero'
            cfg['materials']['sand']['conductivity']['dry_extension_source']='Unmeasured dry-matrix continuation for the separately declared literature-shaped vapour scenario; not fitted'
        model=C.CoupledModel(cfg,{bed:bed,'sand':'sand'},mats,thermal_liquid=False,gravity=True,
             far_head=None,balanced=a.balanced,backfill_init='scenario',footprint_correction=True,**kw)
        model.initialise(-warm_h)
        intended_transport=model.transport
        if warmup_water=='fixed':model.transport=False
        water_started=False;surface_attached=False
        rain_only=bool(getattr(a,'surface_rain_only',False))
        if rain_only and mode not in ('liquid','liquid_vapour'):raise ValueError('Rain-only scenario requires water transport')
        py=centroid-.10 if case=='reconciled' else float(M3.AXIS_DEPTH)
        def probe(y):
            dist=np.hypot(model.g.X,model.g.Y-y)
            mask=(dist<=.03)&model.ground
            if not mask.any():mask=(dist<=np.min(dist[model.ground])+1e-10)&model.ground
            return mask
        masks=[probe(py+offset) for offset in (-.03,0,.03)]
        zone=np.zeros_like(model.ground)
        for cable in cfg['cables']:
            xx=R.val(cable['position']['x_m']);yy=R.val(cable['position']['depth_m'])
            zone|=(np.hypot(model.g.X-xx,model.g.Y-yy)<=D.R_S+.10)&model.ground
        prescribed_policy=getattr(a,'prescribed_policy','refuse')
        clipped_hours=0.;external_energy=0.;external_water=0.
        rows=[];status='ok';error=None;max_energy=0.;max_mass=0.;has_energy=False
        try:
            while model.t_h<a.end-1e-9:
                if warmup_water=='fixed' and model.t_h>=-1e-10 and not water_started:
                    model.transport=intended_transport
                    model.hy.temperature=model.th.T_field().copy()
                    water_started=True
                if rain_only and model.t_h>=-1e-10 and not surface_attached:
                    tr,rain=D.weather(W,'MF_III_CL','precipitation_mm_per_h');ta,air=D.weather(W,'MF_III_CL','air_temperature_C')
                    # Attach after thermal-only prehistory: no unobserved pre-issue rain is invented.
                    sf=SF.SurfaceWater(tr,rain,model.hmat[bed],lambda:float(model.hy.theta[0,model.hy.active[0]].mean()),e_pot_mm_h=0.,water_temperature_fn=lambda t:float(np.interp(t,ta,air)))
                    model.surface=sf;model.top_flux=sf.flux;model._set_boundaries();surface_attached=True
                end=min(model.t_h+a.dt,a.end,0. if model.t_h<0 else a.end)
                start=model.t_h
                if mode=='prescribed':
                    theta_value=float(np.interp(max(0.,.5*(start+end)),tm,mv))
                    if prescribed_policy=='clip_labelled':
                        valid=model.tables.th[model.tables.ok[bed]]
                        limited=float(np.clip(theta_value,valid.min(),valid.max()))
                        if limited!=theta_value:clipped_hours+=end-start
                        theta_value=limited
                    state=model.theta0.copy();state[zone]=theta_value
                    e0=float((model.th.C*model.th.T).sum())
                    w0=float((model.hy.theta*model.hy.V).sum())
                    model._apply_props(state);model.hy.theta=state;model.hy.u=model.hy.psi_of_theta(state)
                    external_energy+=float((model.th.C*model.th.T).sum())-e0
                    external_water+=float((model.hy.theta*model.hy.V).sum())-w0
                current=float(I[0]) if start<0 else (rms_current(tI,I,start,end) if loading else float(np.interp(.5*(start+end),tI,I)))
                model.step(current,end-start)
                diag=getattr(model,'last_diagnostics',{})
                has_energy|='energy_residual_J_per_m' in diag
                max_energy=max(max_energy,abs(diag.get('energy_residual_J_per_m',0.)))
                max_mass=max(max_mass,diag.get('mass_residual',0.))
                if model.t_h>=0 and abs(model.t_h/24-round(model.t_h/24))<1e-9:
                    save_checkpoint(model,a.out/(label+'_accepted_state.npz'),context=dict(case=case,bed=bed,mode=mode,surface_rain_only=rain_only,source_sha256=source_hashes))
                if model.t_h>=-1e-9:
                    temps=[]
                    for ch in model.th.chains:
                        q=ch['G_surf']*(model.th.T[ch['idx'][-1]]-model.th.T[:model.g.N][ch['foot'].ravel()].mean())
                        temps.append(float(model.th.T[ch['idx'][-1]]-q/ch['G_surf_raw']))
                    sheath=float(np.mean(temps)) if exterior else M3.sheath_mean(model)
                    row=dict(t_h=model.t_h,T_sheath_model_C=sheath,T_surface_min_C=min(temps),T_surface_max_C=max(temps),
                             T_conductor_max_C=max(model.th.conductor_temperatures().values()),
                             theta_probe_model=float(model.hy.theta[masks[1]].mean()),
                             theta_probe_above=float(model.hy.theta[masks[0]].mean()),theta_probe_below=float(model.hy.theta[masks[2]].mean()))
                    rows.append(row)
        except Exception as e:status,error='failed',repr(e)
        result=pd.DataFrame(rows)
        info=dict(transaction_contract=getattr(C,"TRANSACTION_CONTRACT_VERSION","known_retryable_only_v1"),bed=bed,case=case,mode=mode,status=status,error=error,requested_end_h=a.end,dt_h=a.dt,h_fine_m=a.hfine,
             sand_cass_clay_scenario=cass_clay,
             surface_rain_only=rain_only,surface_counters=model.surface.snapshot() if model.surface else None,surface_assumptions='Measured hour-ending rain; min(rain,Ksat) infiltration with runoff; Epot=0; rain temperature=air; no ponding or atmospheric energy balance' if rain_only else 'Closed water boundaries',
             completed_end_h=float(model.t_h),n_cells=int(model.g.N),balanced=a.balanced,
             top_boundary=cfg['domain']['cross_section']['top'],
             warm_h=warm_h,warmup_water=warmup_water,initial_moisture_observation_time_h=float(tm[0]),
             mean_cable_depth_m=float(np.mean([R.val(c['position']['depth_m']) for c in cfg['cables']])),
             bedding_width_m=R.val(cfg['installation']['backfill']['width_m']),theta_initial_bed=float(cfg['local_state']['backfill']['theta']['value']),
             theta_initial_native=float(cfg['local_state']['native_near']['theta']['value']),probe_y_m=py,
             max_energy_residual_J_per_m=max_energy if has_energy else None,max_mass_residual_rel=max_mass if has_energy else None,
             conservation_diagnostics_available=has_energy,source_sha256=source_hashes,loading_processing='interval_RMS_raw_linear' if loading else 'legacy_thinned_current_midpoint',
             invalid_moisture_targets_excluded=invalid,first_valid_local_moisture_time_h=float(tm[0]),
             loss_multiplier=1.,contact_resistance_added=0.,dry_conductivity_multiplier=1.,
             prescribed_policy=prescribed_policy if mode=='prescribed' else None,prescribed_clipped_hours=clipped_hours,
             prescribed_external_sensible_energy_J_per_m=external_energy,prescribed_external_water_m3_per_m=external_water,
             prescribed_mass_energy_scope='External measured-moisture intervention assumed at local temperature; per-step residual excludes this declared reservoir exchange' if mode=='prescribed' else None,
             scope='Same-run MF_III only; no fitting; sensor/initial-field/depth assumptions remain. Exact test defines the scored time window.')
        if len(result):
            ts,sv=D.ser_of(T,f'MF_III_CL_sheath_{bed}','temperature_C')
            sel=(ts>=24)&(ts<=min(a.end,float(result.t_h.max())))&np.isfinite(sv)
            if sel.any():
                pred=np.interp(ts[sel],result.t_h,result.T_sheath_model_C);e=pred-sv[sel]
                info.update(n_scored=int(sel.sum()),sheath_MAE_C=float(np.abs(e).mean()),sheath_RMSE_C=float(np.sqrt(np.mean(e*e))),
                    sheath_bias_C=float(e.mean()),model_sheath_max_C=float(result.T_sheath_model_C.max()),measured_sheath_max_C=float(sv[sel].max()),
                    model_conductor_max_C=float(result.T_conductor_max_C.max()))
            sm=(tm>=24)&(tm<=min(a.end,float(result.t_h.max())))
            if sm.any():
                mp=np.interp(tm[sm],result.t_h,result.theta_probe_model)
                info.update(moisture_MAE=float(np.abs(mp-mv[sm]).mean()),model_drying_drop=float(result.theta_probe_model.iloc[0]-result.theta_probe_model.iloc[-1]),
                    measured_drying_drop=float(mv[0]-mv[sm][-1]),model_theta_end=float(result.theta_probe_model.iloc[-1]),measured_theta_end=float(mv[sm][-1]))
            result.to_csv(a.out/(label+'.csv'),index=False)
        save_checkpoint(model,a.out/(label+'_final_state.npz'),context=dict(case=case,bed=bed,mode=mode,status=status,surface_rain_only=rain_only,source_sha256=source_hashes))
        info['runtime_s']=round(time.time()-started,2)
        info['config_sha256']=hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest()
        info['execution_sha256']=execution_identity(cfg,case,mode,a,info['loading_processing'],source_hashes)
        (a.out/(label+'_config.json')).write_text(json.dumps(cfg,indent=2),encoding='utf8')
        path.write_text(json.dumps(info,indent=2),encoding='utf8');summaries.append(info)
        pd.DataFrame(summaries).to_csv(a.out/'summary.csv',index=False)
        print(json.dumps(info),flush=True)
    return summaries

if __name__=='__main__':main(args())
