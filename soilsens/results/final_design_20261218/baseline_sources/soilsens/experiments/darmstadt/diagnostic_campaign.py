"""Controlled Darmstadt mechanisms: no unexplained heat or conductivity multiplier.

The optional contact is a declared static massless series resistance. Specified
air-gap widths are conduction-only equivalents, not observations of an air gap.
Prescribed temperatures/moisture are reservoir-driven diagnostics, not forecasts.
"""
from pathlib import Path
import argparse,copy,hashlib,json,math,sys,time,types
import numpy as np
import pandas as pd

P=argparse.ArgumentParser(description=__doc__)
P.add_argument('--root',type=Path,required=True)
P.add_argument('--out',type=Path,required=True)
P.add_argument('--stage',choices=['source','sf','mfiv','mfiii','hydraulic'],required=True)
P.add_argument('--cases',default='baseline')
P.add_argument('--beds',default='sand,silt,loam')
P.add_argument('--end',type=float,default=648.)
P.add_argument('--dt',type=float,default=.5)
P.add_argument('--hfine',type=float,default=.004)
P.add_argument('--resume-state',type=Path)
P.add_argument('--resume-progress',type=Path)
P.add_argument('--resume-sha')
P.add_argument('--setup-only',action='store_true')
A=P.parse_args();ROOT=A.root.resolve();OUT=A.out.resolve()
OUT.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model'),str(ROOT/'soilsens/experiments/darmstadt')]
import reconstruct_darmstadt as D
import radial_thermal_solver as R
import cross_section_thermal_solver as X
from soilsens.src.physics import coupled as C,hydro as H
import mf_iii_coupled as M3
from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint,restore_checkpoint,file_sha
T,L,W,M=D.load()
SOURCE={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['soilsens/src/physics','proposal/code/07_local_ground_model'] for p in sorted((ROOT/folder).glob('*.py'))}
SOURCE['soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py']=hashlib.sha256((ROOT/'soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py').read_bytes()).hexdigest()
SOURCE['soilsens/experiments/darmstadt/checkpoint_io.py']=file_sha(ROOT/'soilsens/experiments/darmstadt/checkpoint_io.py')
SOURCE['diagnostic_campaign.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
SUMMARY=[]
(OUT/'request.json').write_text(json.dumps({k:str(v) if isinstance(v,Path) else v for k,v in vars(A).items()},indent=2),encoding='utf8')

def write_json(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf8')
def series(df,sid,col):return D.ser_of(df,sid,col)
def rms(t,v,start,end):
    knots=np.r_[start,t[(t>start)&(t<end)],end];u=np.interp(knots,t,v)
    return float(np.sqrt(np.sum(np.diff(knots)*(u[:-1]**2+u[:-1]*u[1:]+u[1:]**2)/3)/(end-start)))
def loss_cfg(cfg,gap_mm=0.,contact_R=None):
    value=math.log1p(gap_mm/1000/D.R_S)/(2*math.pi*.026) if contact_R is None else float(contact_R)
    for cab in cfg['cables']:
        cab['thermal_contact']={'resistance_K_m_per_W':D.sn(value,'K m/W','scenario' if contact_R is None else 'calibrated effective resistance','Static massless interface; conduction-only equivalent annular gap at k_air=0.026 W/mK; gap not measured' if contact_R is None else 'Frozen effective resistance calibrated on independent MF_IV_CL record; not uniquely attributed to contact'),'equivalent_air_gap_mm':gap_mm if contact_R is None else None}
    return value
def metrics(model_t,model_y,sid,col='temperature_C',lower=24.,upper=None):
    df=T if col=='temperature_C' else M
    tt,yy=series(df,sid,col);yy=yy if col=='temperature_C' else yy/100.
    upper=float(max(model_t)) if upper is None else upper
    sel=(tt>=lower)&(tt<=upper)&np.isfinite(yy)
    if col!='temperature_C':sel&=(yy>0)&(yy<1)
    mx=(np.asarray(model_t)>=lower)&(np.asarray(model_t)<=upper)
    error=np.interp(tt[sel],model_t,model_y)-yy[sel]
    return dict(n=int(sel.sum()),MAE=float(np.abs(error).mean()),RMSE=float(np.sqrt(np.mean(error**2))),bias=float(error.mean()),model_max=float(np.max(np.asarray(model_y)[mx])),measured_max=float(yy[sel].max()))
def save(name,cfg,df,meta):
    meta=dict(name=name,formulation=C.FORMULATION_VERSION,source_sha256=SOURCE,**{'status':'ok',**meta})
    meta['config_sha256']=hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest()
    df.to_csv(OUT/(name+'.csv'),index=False);write_json(OUT/(name+'_config.json'),cfg);write_json(OUT/(name+'.json'),meta)
    SUMMARY.append(meta);pd.json_normalize(SUMMARY).to_csv(OUT/'summary.csv',index=False)
    print(json.dumps({k:v for k,v in meta.items() if k not in ['source_sha256']}),flush=True)
def failed(name,error):
    meta=dict(name=name,status='failed',error=repr(error),source_sha256=SOURCE)
    write_json(OUT/(name+'.json'),meta);SUMMARY.append(meta);pd.json_normalize(SUMMARY).to_csv(OUT/'summary.csv',index=False);print(json.dumps({k:v for k,v in meta.items() if k not in ['source_sha256']}),flush=True)
def profile(exp,t0,tend):
    ta,va=D.weather(W,exp,'air_temperature_C');ts,vs=D.weather(W,exp,'soil_temperature_0p8m_C')
    grid=np.arange(t0-1,tend+1.01,.5)
    return dict(depths_m=[0.,.8,3.],t_h=grid.tolist(),values=[np.interp(grid,ta,va).tolist(),np.interp(grid,ts,vs).tolist(),np.full(len(grid),vs.mean()).tolist()],unit='C',basis='scenario',source='Same-run air/0.8 m soil observations; air imposed at surface and mean 0.8 m imposed at 3 m are assumptions')
def loads(exp,sid,step=.25):
    tt,ii=series(L,sid,'electrical_load_A');ii=np.maximum(ii,0.)
    end=float(tt[-1]);knots=np.unique(np.r_[np.arange(0,end,step),end]);vv=np.array([rms(tt,ii,x,y) for x,y in zip(knots[:-1],knots[1:])]);vv=np.r_[vv,vv[-1]]
    return D.ser(knots,vv,'A','derived','Interval RMS of raw same-run piecewise-linear current; piecewise constant per interval'),tt,ii
def theta_valid(sid):
    tt,vv=series(M,sid,'volumetric_water_content_pct');ok=(vv>0)&(vv<100)&np.isfinite(vv)
    return tt[ok],vv[ok]/100.
def thermal_run(cfg,step=.25,theta_field=None):
    model=X.build_model(cfg,footprint_correction=True)
    if theta_field is not None:model.update_ground_properties(theta_field(model))
    return X.simulate(cfg,dt_s=step*3600,model=model)

def sf(case):
    which='VI' if case.startswith('VI_') else 'V';suffix=case[len(which)+1:]
    load,tI,I=loads('SF_V_VI',f'SF_V_VI_LOAD_{which}');end=float(tI[-1])
    tp,pv=series(T,f'SF_V_VI_config_{which}_protection_pipe','temperature_C')
    placement='concentric' if suffix=='concentric' else 'bottom'
    fine=.00125 if suffix=='fine' else .0025
    interior='duct_air' if which=='V' else 'duct_grout'
    cables=D.cable_entries(['C1','C2','C3'],D.bundle_positions(0,D.DUCT_CENTRE_DEPTH,placement),'D','SF_'+which)
    fixed=[dict(name='pipe_boundary',kind='outside_circle',centre_x_m=D.sn(0,'m','assumed','axis'),centre_depth_m=D.sn(D.DUCT_CENTRE_DEPTH,'m','derived','primary lower edge minus pipe radius'),radius_m=D.sn(D.RO,'m','sourced','primary duct OD'),temperature_C=D.ser(tp,pv,'C','measured','same-run outer-pipe sensor; angular mean assumed'))]
    prof=dict(depths_m=[0.,3.],t_h=[-3.,end+2],values=[[float(pv[0])]*2]*2,unit='C',basis='scenario',source='Initial uniform first pipe reading')
    rect=dict(shape='rectangle',width_m=D.sn(.3,'m','assumed','unused'),height_m=D.sn(.3,'m','assumed','unused'),top_depth_m=D.sn(0,'m','assumed','unused'),centre_offset_m=D.sn(0,'m','assumed','unused'),material_ref='sand')
    prev={'current_A':D.ser([-2.,0.],[0.,0.],'A','assumed','zero-load start'),'basis':'scenario','source':'assumed'}
    cfg=D.base_cfg('SF_'+case,cables,D.darmstadt_trefoil()['cable_types']['MV150'],prof,prev,{'current_A':load,'basis':'measured','source':'Same-run interval-RMS current'},(-.15,.15),D.DUCT_CENTRE_DEPTH+.15,'adiabatic','adiabatic','adiabatic',fine,[],.12,.12,rect,ducts=D.duct_def(interior),fixed=fixed,burial=D.DUCT_CENTRE_DEPTH)
    gap=1. if suffix=='gap1mm' else 0.;rc=loss_cfg(cfg,gap)
    if suffix=='molecular_air':cfg['materials']['duct_air']['conductivity']['k_W_per_mK']['value']=.026
    began=time.time();df=thermal_run(cfg)
    cc=[k for k in df if k.startswith('T_conductor_')];df['conductor_mean_C']=df[cc].mean(axis=1);df['conductor_min_C']=df[cc].min(axis=1);df['conductor_max_C']=df[cc].max(axis=1)
    sid=f'SF_V_VI_config_{which}_conductor'
    data=dict(scope='Conditional internal solve with measured pipe boundary; not complete prediction',placement=placement,h_fine_m=fine,contact_R_K_m_W=rc,gap_equivalent_mm=gap,runtime_s=time.time()-began,
              thermal=metrics(df.t_h,df.conductor_mean_C,sid),early_constant=metrics(df.t_h,df.conductor_mean_C,sid,lower=96,upper=432),late_dynamic=metrics(df.t_h,df.conductor_mean_C,sid,lower=792),max_conductor_target=metrics(df.t_h,df.conductor_max_C,sid),max_energy_residual_J_m=float(df.energy_balance_residual_J_per_m.abs().max()),generated_J_m=float(df.attrs['total_generated_J_per_m']))
    save(case,cfg,df,data)

def mfiv(case,bed):
    exp='MF_IV_'+('EVU' if case.startswith('EVU') else 'PV' if case.startswith('PV') else 'CL')
    load,tI,I=loads(exp,exp+'_LOAD_IV',step=A.dt);end=float(tI[-1]);warm=720.
    theta=.26 if bed=='fbf' else float(np.median(theta_valid(f'MF_III_CL_VWC_{bed}_undisturbed')[1]))
    native=float(np.median(theta_valid('MF_III_CL_VWC_sand_undisturbed')[1]))
    cfg=D.darmstadt_trefoil();pos=[(0.,.633-math.sqrt(3.)*D.R_S),(-D.R_S,.633),(D.R_S,.633)]
    cabs=D.cable_entries(['C1','C2','C3'],pos,None,'IV')
    prev={'current_A':D.ser([-warm,0.],[float(I[0])]*2,'A','scenario','Unknown prehistory: first current held for 720 h'),'basis':'scenario','source':'assumed'}
    rect=dict(shape='rectangle',width_m=D.sn(6,'m','sourced','Primary transverse dimension'),height_m=D.sn(2.5,'m','sourced','replacement depth'),centre_offset_m=D.sn(0,'m','assumed','centred'),top_depth_m=D.sn(0,'m','assumed','grade'),material_ref=bed)
    cfg=D.base_cfg(f'{exp}_{bed}_{case}',cabs,cfg['cable_types']['MV150'],profile(exp,-warm,end),prev,{'current_A':load,'basis':'measured','source':'Same-run interval-RMS current'},(-3.,3.),3.,'adiabatic','dirichlet_profile','dirichlet_profile',A.hfine,[],native,theta,rect,burial=.623)
    if 'calibrated' in case:
        calibration=json.loads((ROOT/'soilsens/results/darmstadt/mechanism_20261217/calibration/effective_resistance.json').read_text(encoding='utf8'))
        rc=loss_cfg(cfg,contact_R=calibration['effective_R_K_m_W'])
    else:rc=loss_cfg(cfg,1. if 'gap1mm' in case else 0.)
    began=time.time();df=thermal_run(cfg,step=A.dt)
    cc=[k for k in df if k.startswith('T_conductor_')];df['conductor_mean_C']=df[cc].mean(axis=1);df['conductor_max_C']=df[cc].max(axis=1);sid=f'{exp}_conductor_'+('fluidized_backfill' if bed=='fbf' else bed)
    # Delta-from-issue scores explicitly condition out one initial observed temperature.
    tt,yy=series(T,sid,'temperature_C');initial_offset=float(yy[0]-np.interp(0.,df.t_h,df.conductor_mean_C))
    df['initial_offset_conditioned_C']=df.conductor_mean_C+initial_offset
    save(f'{bed}_{case}',cfg,df,dict(experiment=exp,bed=bed,theta_scenario=theta,moisture_source='MF_III different run; not a coincident observation',thermal=metrics(df.t_h,df.conductor_mean_C,sid),initial_offset_conditioned=metrics(df.t_h,df.initial_offset_conditioned_C,sid),initial_offset_C=initial_offset,contact_R_K_m_W=rc,runtime_s=time.time()-began,max_energy_residual_J_m=float(df.energy_balance_residual_J_per_m.abs().max()),generated_J_m=float(df.attrs['total_generated_J_per_m'])))

def m3config(bed):
    cfg=json.loads((ROOT/f'research/20261217_physics_checkpoint/work/implementation/issue_state_coupled/{bed}_reconciled_liquid_vapour_config.json').read_text(encoding='utf8'))
    cfg['domain']['cross_section']['h_fine_m']=A.hfine
    return cfg
def make_model(bed,cfg,transport=False,vapour=True,gravity=True,dry_endpoint=False,cass_clay=None):
    hm={n:M3.hyd(n) for n in set([bed,'sand'])}
    if dry_endpoint:
        hm={n:H.HydraulicMaterial(n,m.dataset_id,m.phi,dry_endpoint_head_m=-1e5) for n,m in hm.items()}
        for name in hm:
            cfg['materials'][name]['conductivity']['dry_extension']='constant_to_zero'
            cfg['materials'][name]['conductivity']['dry_extension_source']='Explicit dry-matrix limit anchored at lowest measured thermal endpoint; unmeasured theta interval, not clipping'
    if cass_clay is not None:
        from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial
        hm={n:CassHydraulicMaterial(n,m.dataset_id,m.phi,dry_endpoint_head_m=-1e5,clay_fraction=cass_clay) for n,m in hm.items()}
    return C.CoupledModel(cfg,{bed:bed,'sand':'sand'},hm,transport=transport,vapour=vapour,vapour_storage=vapour,balanced=False,gravity=gravity,backfill_init='scenario',footprint_correction=True)
def masks(model):
    distance=np.full_like(model.g.X,1e9,dtype=float)
    for cab in model.cfg['cables']:
        distance=np.minimum(distance,np.hypot(model.g.X-R.val(cab['position']['x_m']),model.g.Y-R.val(cab['position']['depth_m']))-D.R_S)
    probe=(np.hypot(model.g.X,model.g.Y-.723)<=.03)&model.ground
    return distance,probe
def surface_temperatures(model):
    ts=[]
    for ch in model.th.chains:
        q=ch['G_surf']*(model.th.T[ch['idx'][-1]]-model.th.T[:model.g.N][ch['foot'].ravel()].mean())
        ts.append(float(model.th.T[ch['idx'][-1]]-q/ch['G_surf_raw']))
    return ts

def attach_flux_ledger(model,region):
    hy=model.hy;original=hy._substep;region=region.ravel();vol=hy.V.ravel()
    def substep(self,dt,temp,t_h,tol,max_iter,T_previous=None):
        old=self.theta.copy();previous=temp if T_previous is None else T_previous
        initial=self.water_content(old,previous).ravel()*vol
        result=original(dt,temp,t_h,tol,max_iter,T_previous)
        Kl,Kv,_,mass,f=self._fields(self.theta,self.u,temp);ff=f.ravel();ur=self.u.ravel();liquid=0.;vapour=0.
        for kind in ['x','y']:
            a,b,*_=self._face_geometry(kind);dy=self.y_dy if kind=='y' and self.gravity else np.zeros(len(a))
            fa,fb=self._liquid_factors(temp.ravel()[a],temp.ravel()[b],ff[a],ff[b])
            ql=self._liquid_face_coefficients(Kl,self.u,temp,kind)[0]*(fb*ur[b]-fa*ur[a]-dy)
            qv=self._face_G(Kv,kind)*(ur[b]-ur[a])+self._vapour_face_flux(old,temp,kind)
            weight=region[a].astype(int)-region[b].astype(int)
            liquid+=float(np.sum(ql*weight))*dt;vapour+=float(np.sum(qv*weight))*dt
        balance=float(self.balance[region].sum())*dt
        change=float((mass.ravel()*vol-initial)[region].sum())
        # The diagnostic region is strictly interior; external boundary terms are absent.
        result['diag'].update(region_liquid_in_m3=liquid,region_vapour_in_m3=vapour,region_balance_in_m3=balance,region_water_change_m3=change,region_mass_defect_m3=change-liquid-vapour-balance)
        return result
    hy._substep=types.MethodType(substep,hy)

def dry_closure(material,case):
    if case=='no_liquid':material.K_tab[:]=0.;material.dK_tab[:]=0.
    elif case=='retention_mualem':
        # Capillary-only Mualem integral evaluated from the retained measured WRC,
        # instead of imposing the unrelated fitted VG shape below measured K.
        th=material.th_tab;lo=material.measured_K_range[0];old=material.K_tab.copy()
        x=np.linspace(material.theta_r,material.theta_s-2e-4,8000)
        psi=np.abs(material.psi_of(x));integrand=1/np.maximum(psi,1e-30)
        integ=np.r_[0.,np.cumsum(np.diff(x)*(integrand[:-1]+integrand[1:])/2)]
        s=np.maximum((th-material.theta_r)/(material.theta_s-material.theta_r),1e-12)
        shape=np.sqrt(s)*np.interp(th,x,integ)**2
        anchor=float(np.interp(lo,th,old))/max(float(np.interp(lo,th,shape)),1e-300)
        material.K_tab=np.where(th<lo,np.maximum(shape*anchor,1e-22),old)
        material.dK_tab=np.gradient(material.K_tab,th)
    if case in ['no_liquid','retention_mualem']:
        material.__dict__.pop('_sm',None)

def m3(case,bed,hydraulic=False):
    physical_case=case.removeprefix('dry_endpoint_') if case.startswith('dry_endpoint_') else ('baseline' if case=='dry_endpoint' else case)
    if hydraulic and physical_case not in ['baseline','electrical_temperature','no_vapour','beta1','beta0','balanced','no_liquid','retention_mualem','head_boundary','no_gravity','thermal_liquid','beta1_no_liquid','cass_0p001','cass_0p01','cass_0p1']:
        raise ValueError(f'Unknown hydraulic diagnostic: {case}')
    cfg=m3config(bed);gap=1. if case=='gap1mm' else 2. if case=='gap2mm' else 0.
    rc=loss_cfg(cfg,gap);forced=hydraulic and physical_case!='electrical_temperature'
    vapour=physical_case!='no_vapour';gravity=physical_case!='no_gravity'
    model=make_model(bed,cfg,vapour=vapour,gravity=gravity,dry_endpoint=case.startswith('dry_endpoint'),cass_clay=float(physical_case.split('_')[-1].replace('p','.')) if physical_case.startswith('cass_') else None);distance,probe=masks(model)
    if hydraulic:
        model.hy.thermal_liquid=physical_case=='thermal_liquid'
        for mat in model.hmat.values():
            if physical_case in ['beta1','beta1_no_liquid']:mat.beta=1.
            if physical_case=='beta0':mat.beta=0.
            dry_closure(mat,'no_liquid' if physical_case=='beta1_no_liquid' else physical_case)
    tm,mv=theta_valid(f'MF_III_CL_VWC_{bed}')
    ts,sv=series(T,f'MF_III_CL_sheath_{bed}','temperature_C')
    ti,iv=series(L,'MF_III_CL_LOAD_II','electrical_load_A')
    if forced:
        mask=model.th.cable_footprint_mask.copy()
        model.th.fixed|=mask
        model.th.fixed_T['measured_sheath_reservoir']=(mask,D.ser(ts,sv,'C','measured','Same-run sheath imposed at cable voxel footprint; every cable assigned same sensor history, numerical support approximation'))
        X._assemble(model.th)
    warm_h=720. if case=='initial_matched_720h' else 96.
    cfg['loading']['previous']['current_A']['t_h'][0]=-warm_h-2.
    model.initialise(-warm_h)
    intended=model.hy.vapour;began=time.time();rows=[];external_water=external_energy=0.;energymax=massmax=0.;ledger={};input_heat=0.
    moisture_radius=.20 if case=='wide_moisture_zone' else .05 if case=='narrow_moisture_zone' else .10
    dry_width=.02 if case=='dry20mm' else .005 if case=='dry5mm' else 0.
    if hydraulic:attach_flux_ledger(model,probe)
    local=model.ground&(abs(model.g.X)<.3)&(model.g.Y>.5)&(model.g.Y<1.15)
    fields_t=[];fields_theta=[];fields_temp=[]
    if hydraulic:
        for name,material in model.hmat.items():
            pd.DataFrame(dict(theta=material.th_tab,psi_m=material.psi_tab,K_m_s=material.K_tab)).to_csv(OUT/f'{bed}_{case}_{name}_constitutive.csv',index=False)
    initial_matched=False;initial_scale=1.;initial_heat=0.
    started=False
    status='ok';error=None;resume_context=None;diagnostics_start_h=-warm_h
    def activate_water():
        model.transport=True;model.hy.temperature=model.th.T_field().copy()
        if physical_case=='balanced':
            real=model.hy.temperature.copy();model.hy.set_balance(X.background_T(cfg,model.g.Y,0.),0.);model.hy.temperature=real
        if physical_case=='head_boundary':
            def head(y,t):return np.full_like(np.asarray(y),float(model.hmat[bed].psi_of(model.theta0[probe].mean())))
            head.temperature=lambda y,t:X.background_T(cfg,y,t)
            model.far_head=head;model._set_boundaries()
    def row_now(diag=None):
        ss=surface_temperatures(model);field=model.th.T_field()
        return dict(t_h=model.t_h,sheath_C=float(np.mean(ss)),sheath_min_C=min(ss),sheath_max_C=max(ss),theta_probe=float(model.hy.mean_theta_mask(probe)),theta_probe_min=float(model.hy.theta[probe].min()),theta_near_mean=float(model.hy.mean_theta_mask((distance<=.02)&model.ground)),temperature_probe_C=float(field[probe].mean()),required_reservoir_power_W_m=float((model.th.K@model.th.T)[model.th.fixed_idx].sum()) if forced else 0.,**{k:float('nan') if diag is None else diag.get(k,0.) for k in ['region_liquid_in_m3','region_vapour_in_m3','region_balance_in_m3','region_mass_defect_m3']})
    if A.resume_state:
        if not hydraulic or len(A.beds.split(','))!=1 or len(A.cases.split(','))!=1:
            raise ValueError('A saved state must select exactly one hydraulic case and bedding')
        if not A.resume_progress or not A.resume_sha:raise ValueError('Resume requires the saved progress and recorded state SHA256')
        original=json.loads((A.resume_state.parent/'request.json').read_text(encoding='utf8'))
        if case not in original['cases'].split(',') or bed not in original['beds'].split(',') or original['hfine']!=A.hfine or original['dt']!=A.dt:
            raise ValueError('Saved experiment request differs from resume parameters')
        activate_water();started=True
        inherited=restore_checkpoint(model,A.resume_state,expected_sha=A.resume_sha,allow_legacy=True)
        if len(model.th.fixed_idx) and np.max(abs(model.th.T[model.th.fixed_idx]-X._fixed_values(model.th,model.t_h)))>1e-7:
            raise ValueError('Saved thermal boundary values disagree with the reconstructed forcing')
        prefix=pd.read_csv(A.resume_progress)
        if prefix.empty or prefix.t_h.max()>model.t_h+1e-9 or prefix.t_h.max()<model.t_h-A.dt-1e-9:
            raise ValueError('Saved scalar trajectory does not reach the accepted-state time')
        rows=prefix.to_dict('records')
        if rows[-1]['t_h']<model.t_h-1e-9:rows.append(row_now())
        diagnostics_start_h=model.t_h
        resume_context=dict(state_path=str(A.resume_state.resolve()),state_sha256=file_sha(A.resume_state),progress_path=str(A.resume_progress.resolve()),progress_sha256=file_sha(A.resume_progress),resumed_at_h=model.t_h,inherited_metadata=inherited,scope='Full trajectory combines the preserved prefix and the checked continuation. Diagnostic maxima, phase ledgers and reservoir heat cover the continued segment only; missing prefix diagnostics are not replaced with zero.')
        fields_t.append(model.t_h);fields_theta.append(model.hy.theta[local].copy());fields_temp.append(model.th.T_field()[local].copy())
    write_json(OUT/f'{bed}_{case}_setup_config.json',cfg)
    if A.setup_only:return model
    accepted=model.snapshot()
    try:
        while model.t_h<A.end-1e-9:
            old_t=model.t_h;new_t=min(old_t+A.dt,A.end,0. if old_t<0 else A.end);dt=new_t-old_t
            if not hydraulic:
                state=model.theta0.copy();state[(distance<=moisture_radius)&model.ground]=float(np.interp(max(0,.5*(old_t+new_t)),tm,mv))
                if dry_width:
                    # Supply an independently labelled dry-zone state, never a k multiplier.
                    dry_theta=float(R.measured_curve('DARM_'+bed.upper())[0][0])+.0015
                    state[(distance<=dry_width)&model.ground]=dry_theta
                old_energy=float((model.th.C*model.th.T).sum());old_water=float((model.hy.theta*model.hy.V).sum())
                model.hy.theta=state;model.hy.u=model.hy.psi_of_theta(state);model._apply_props(state)
                external_energy+=float((model.th.C*model.th.T).sum())-old_energy;external_water+=float((state*model.hy.V).sum())-old_water
            if hydraulic and old_t>=-1e-10 and not started:
                activate_water();started=True
            if not hydraulic and case in ['initial_matched','initial_matched_720h'] and old_t>=0 and not initial_matched:
                predicted=float(np.mean(surface_temperatures(model)))
                background_surface=float(X.background_T(cfg,np.array([.823]),0.)[0])
                initial_scale=(float(sv[0])-background_surface)/(predicted-background_surface)
                before=float((model.th.C*model.th.T).sum())
                background=np.r_[X.background_T(cfg,model.g.Y,0.).ravel(),np.concatenate([np.full(ch['n'],X.background_T(cfg,np.array([R.val(ch['cable']['position']['depth_m'])]),0.)[0]) for ch in model.th.chains])]
                model.th.T=background+initial_scale*(model.th.T-background)
                initial_heat=float((model.th.C*model.th.T).sum())-before
                model.hy.temperature=model.th.T_field().copy();initial_matched=True
            current=0. if forced else float(iv[0]) if old_t<0 else rms(ti,iv,old_t,new_t)
            model.step(current,dt);diag=model.last_diagnostics;accepted=model.snapshot()
            energymax=max(energymax,abs(diag['energy_residual_J_per_m']));massmax=max(massmax,abs(diag['mass_residual']))
            if old_t>=0:
                for key in ['region_liquid_in_m3','region_vapour_in_m3','region_balance_in_m3','region_water_change_m3','region_mass_defect_m3','thermal_dry_extension_cell_seconds']:
                    ledger[key]=ledger.get(key,0.)+diag.get(key,0.)
            if forced:
                input_heat+=float((model.th.K@model.th.T)[model.th.fixed_idx].sum())*dt*3600
            if new_t>=0 and abs(new_t/24-round(new_t/24))<1e-8:
                fields_t.append(new_t);fields_theta.append(model.hy.theta[local].copy());fields_temp.append(model.th.T_field()[local].copy())

            if abs(new_t/24-round(new_t/24))<1e-8:print(f'progress {bed} {case} t={new_t:g} h theta={model.hy.mean_theta_mask(probe):.6f}',flush=True)
            if new_t>=-1e-9:rows.append(row_now(diag))
            if new_t>=0 and abs(new_t/24-round(new_t/24))<1e-8:
                frame=pd.DataFrame(rows);temporary=OUT/f'{bed}_{case}_accepted_progress.csv.tmp';frame.to_csv(temporary,index=False);temporary.replace(OUT/f'{bed}_{case}_accepted_progress.csv')
                save_checkpoint(model,OUT/f'{bed}_{case}_accepted_state.npz',context=dict(case=case,bed=bed,request=vars(A),source_sha256=SOURCE,resume=resume_context),accumulators=dict(phase_ledger=ledger,max_energy_residual_J_m=energymax,max_mass_residual_relative=massmax,diagnostics_start_h=diagnostics_start_h))
    except KeyboardInterrupt:
        model.restore(accepted);status='paused';error='Interrupted at user request; last accepted state restored'
        if not rows or rows[-1]['t_h']<model.t_h-1e-9:rows.append(row_now())
    except Exception as exc:
        status='failed';error=repr(exc)
    save_checkpoint(model,OUT/f'{bed}_{case}_final_state.npz',context=dict(case=case,bed=bed,status=status,resume=resume_context,source_sha256=SOURCE))
    np.savez_compressed(OUT/f'{bed}_{case}_fields.npz',x_m=model.g.X[local],depth_m=model.g.Y[local],t_h=fields_t,theta=fields_theta,temperature_C=fields_temp)
    df=pd.DataFrame(rows);me=metrics(df.t_h,df.theta_probe,f'MF_III_CL_VWC_{bed}','volumetric_water_content_pct')
    save(f'{bed}_{case}',cfg,df,dict(status=status,error=error,resume=resume_context,diagnostics_start_h=diagnostics_start_h,diagnostics_scope='Continued segment only' if resume_context else 'Entire executed run',hydraulic_material_assumptions={name:{**mat.assumptions,'actual_beta':mat.beta,'actual_K_min':float(mat.K_tab.min()),'actual_K_max':float(mat.K_tab.max())} for name,mat in model.hmat.items()},warm_h=warm_h,prescribed_moisture_radius_m=moisture_radius,initial_field_scale=initial_scale,issue_initial_heat_J_m=initial_heat,stage='temperature_constrained_hydraulic' if hydraulic else 'prescribed_moisture_thermal',bed=bed,case=case,dt_h=A.dt,h_fine_m=A.hfine,requested_end_h=A.end,completed_end_h=model.t_h,thermal=metrics(df.t_h,df.sheath_C,f'MF_III_CL_sheath_{bed}'),moisture=me,model_drying_drop=float(df.theta_probe.iloc[0]-df.theta_probe.iloc[-1]),measured_drying_drop=float(mv[0]-np.interp(A.end,tm,mv)),model_theta_end=float(df.theta_probe.iloc[-1]),measured_theta_end=float(np.interp(A.end,tm,mv)),theta_probe_min_end=float(df.theta_probe_min.iloc[-1]),temperature_probe_max_C=float(df.temperature_probe_C.max()),contact_R_K_m_W=rc,dry_layer_width_m=dry_width,forcing='Measured sheath at every cable footprint; externally supplied heat, not I-squared-R prediction' if forced else 'Same-run interval-RMS current; electrical heat',hydraulic_extension=case if hydraulic else None,region_flux_ledger=ledger,max_energy_residual_J_m=energymax,max_mass_residual_relative=massmax,external_prescribed_water_m3_m=external_water,external_prescribed_sensible_energy_J_m=external_energy,temperature_reservoir_heat_including_warmup_J_m=None if resume_context else input_heat,temperature_reservoir_heat_segment_J_m=input_heat,scope='Prescribed-temperature or moisture diagnostics use future observations, declared spatial assumptions and reservoir exchange; not validation',runtime_s=time.time()-began))

def source_audit():
    import openpyxl
    workbook=ROOT/'research/20261217_physics_checkpoint/inputs/Data_CableTestSite_VerschaffelDrefkeetal2021.xlsx'
    wb=openpyxl.load_workbook(workbook,read_only=True,data_only=True)
    rows=[]
    for sheet,exp,mapping in [('Experiment - Data - SF_V+VI','SF_V_VI',[(2,'SF_V_VI_LOAD_V','I'),(3,'SF_V_VI_LOAD_VI','I'),(4,'SF_V_VI_config_V_conductor','T'),(5,'SF_V_VI_config_V_protection_pipe','T'),(6,'SF_V_VI_config_VI_conductor','T'),(7,'SF_V_VI_config_VI_protection_pipe','T')]),('Experiment - Data - MF_IV_CL','MF_IV_CL',[(2,'MF_IV_CL_LOAD_IV','I'),(3,'MF_IV_CL_conductor_silt','T'),(4,'MF_IV_CL_conductor_sand','T'),(5,'MF_IV_CL_conductor_fluidized_backfill','T'),(6,'MF_IV_CL_conductor_loam','T')]),('Experiment - Data - MF_III_CL','MF_III_CL',[(2,'MF_III_CL_LOAD_II','I'),(3,'MF_III_CL_sheath_silt','T'),(4,'MF_III_CL_sheath_sand','T'),(6,'MF_III_CL_sheath_loam','T')])]:
        raw=list(wb[sheet].iter_rows(min_row=5,values_only=True))
        for index,sid,kind in mapping:
            vals=np.array([(row[1]*24,row[index]) for row in raw if isinstance(row[1],(int,float)) and isinstance(row[index],(int,float))],float)
            tt,vv=series(L if kind=='I' else T,sid,'electrical_load_A' if kind=='I' else 'temperature_C')
            assert len(vals)==len(tt),(sid,len(vals),len(tt))
            rows.append(dict(sensor_id=sid,n=len(tt),max_time_difference_h=float(abs(vals[:,0]-tt).max()),max_value_difference=float(abs(vals[:,1]-vv).max()),workbook_label=wb[sheet].cell(3,index+1).value))
    pd.DataFrame(rows).to_csv(OUT/'workbook_mapping_check.csv',index=False)
    ct=D.darmstadt_trefoil()['cable_types']['MV150'];loss=[]
    for ii in [150,300,425]:
        for tc in [20,60,90]:
            q=R.conductor_loss_per_m(ct,ii,tc);manual=ii**2*.206e-3*(1+.00403*(tc-20))*(1+.0034)
            assert abs(q-manual)<1e-12
            loss.append(dict(current_A=ii,T_conductor_C=tc,solver_W_m=q,derived_W_m=manual))
    pd.DataFrame(loss).to_csv(OUT/'electrical_loss_check.csv',index=False)
    comparisons=[]
    for sid in L.sensor_id.unique():
        tt,ii=series(L,sid,'electrical_load_A');ii=np.maximum(ii,0.)
        integral=rms(tt,ii,float(tt[0]),float(tt[-1]))**2*(tt[-1]-tt[0]);tb,ib=D.thin(tt,ii,.25)
        legacy=float(np.sum(np.diff(tb)*ib[:-1]**2))
        comparisons.append(dict(sensor_id=sid,raw_linear_I2_A2_h=integral,legacy_block_mean_hold_I2_A2_h=legacy,legacy_relative_difference=legacy/integral-1))
    pd.DataFrame(comparisons).to_csv(OUT/'current_processing_check.csv',index=False)
    write_json(OUT/'source_audit.json',dict(source_sha256=SOURCE,workbook_sha256=hashlib.sha256(workbook.read_bytes()).hexdigest(),mapping=rows,full_polymer_R_K_m_W=3.5/(2*math.pi)*math.log(.017/.0069),nominal_XLPE_thickness_mm=5.5,model_polymer_envelope_mm=7.6,polymer_envelope_note='Larger than nominal insulation: unresolved semiconductor/screen/water-blocking layers are represented as polymer; increasing this resistance is not source justified.',two_dimensional_loss_omissions='Open screens and <20 V justify absent screen/dielectric heating for this experiment; Table 3 AC addition only 0.33/97.02 of resistive loss.'))

for case in A.cases.split(','):
    if A.stage=='source':source_audit();break
    if A.stage=='sf':
        try:sf(case)
        except Exception as e:failed(case,e)
    else:
        for bed in A.beds.split(','):
            try:
                if A.stage=='mfiv':mfiv(case,bed)
                else:LAST_MODEL=m3(case,bed,hydraulic=A.stage=='hydraulic')
            except Exception as e:failed(bed+'_'+case,e)
