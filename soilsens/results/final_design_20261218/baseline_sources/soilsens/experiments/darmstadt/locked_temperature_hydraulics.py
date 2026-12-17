"""Isolate hydraulics under ONE identical full 2D temperature history.

The thermal history is a conditional fixed-moisture conduction solve driven by
measured sheath temperatures, not measured soil temperatures. Water/latent heat
cannot change that history; distributed thermostat exchange is explicit. This
complements, rather than replaces, the coupled sheath-reservoir experiments.
"""
from pathlib import Path
import argparse,copy,hashlib,json,sys,time,types
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[3]
if not (ROOT/'soilsens').exists():ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import coupled as C,hydro as H
from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial,change_K
import cross_section_thermal_solver as X
import reconstruct_darmstadt as D

def dump(p,value):p.write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf8')

def field(out,hfine=.004):
    cfg=json.loads((ROOT/'research/20261217_physics_checkpoint/work/implementation/issue_state_coupled/sand_reconciled_liquid_vapour_config.json').read_text(encoding='utf8'))
    cfg['domain']['cross_section']['h_fine_m']=hfine
    model=C.CoupledModel(cfg,{'sand':'sand'},{'sand':H.HydraulicMaterial('sand','DARM_SAND',.391)},transport=False,vapour=True,balanced=False)
    T,_,_,_=D.load();ts,sv=D.ser_of(T,'MF_III_CL_sheath_sand','temperature_C')
    mask=model.th.cable_footprint_mask.copy();model.th.fixed|=mask
    model.th.fixed_T['sheath_reservoir']=(mask,D.ser(ts,sv,'C','measured','Every cable voxel footprint constrained to the same measured sheath; spatial approximation'))
    model.initialise(-96.);frames=[];times=[];dt=.5;maximum_defect=0.;old=-96.
    while old<648-1e-9:
        new=min(old+dt,648.);model.th.thermal_step(0.,old,new,(new-old)*3600,picard=4)
        maximum_defect=max(maximum_defect,abs(model.th.thermal_diagnostics['energy_residual_J_per_m']))
        if new>=0 and abs(new-round(new))<1e-9:times.append(new);frames.append(model.th.T_field().copy())
        old=new
    path=out/'temperature_field.npz'
    np.savez_compressed(path,t_h=times,T_C=frames,dx=model.g.dx,dy=model.g.dy,y_edges=model.g.ye,x_m=model.g.X,depth_m=model.g.Y,names=np.where(model.hy.active,model.hy.mat_names,'').astype('<U16'),theta_initial=model.theta0)
    dump(out/'temperature_field_config.json',cfg)
    dump(out/'temperature_field_provenance.json',dict(scope='Conditional fixed-initial-moisture conduction solve; observed sheath is input at all cable footprints; soil temperature field is not measured',h_fine_m=hfine,thermal_dt_h=dt,saved_field_interval_h=1.,max_local_step_global_energy_defect_J_m=maximum_defect,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    return path

def ledger(grid,region):
    original=grid._substep;region=region.ravel();vol=grid.V.ravel()
    def step(self,dt,temp,t_h,tol,max_iter,T_previous=None):
        old=self.theta.copy();prev=temp if T_previous is None else T_previous
        before=self.water_content(old,prev).ravel()*vol
        result=original(dt,temp,t_h,tol,max_iter,T_previous)
        kl,kv,_,mass,f=self._fields(self.theta,self.u,temp);u=self.u.ravel();f=f.ravel();liquid=vapour=0.
        for kind in ['x','y']:
            a,b,*_=self._face_geometry(kind);dy=self.y_dy if kind=='y' and self.gravity else np.zeros(len(a))
            ql=self._face_G(kl,kind)*(f[b]*u[b]-f[a]*u[a]-dy)
            qv=self._face_G(kv,kind)*(u[b]-u[a])+self._vapour_face_flux(old,temp,kind)
            cross=region[a].astype(int)-region[b].astype(int)
            liquid+=float(np.sum(ql*cross))*dt;vapour+=float(np.sum(qv*cross))*dt
        balance=float(self.balance[region].sum())*dt;change=float((mass.ravel()*vol-before)[region].sum())
        result['diag'].update(region_liquid_in_m3=liquid,region_vapour_in_m3=vapour,region_balance_in_m3=balance,region_water_change_m3=change,region_mass_defect_m3=change-liquid-vapour-balance)
        return result
    grid._substep=types.MethodType(step,grid)

def run(out,path,mode,dt):
    began=time.time()
    with np.load(path) as f:data={k:f[k].copy() for k in f.files}
    names=data['names'].astype(object);names[names=='']=None
    cfg=json.loads((path.parent/'temperature_field_config.json').read_text(encoding='utf8'))
    extra={'clay_fraction':float(mode.split('_')[-1].replace('p','.'))} if mode.startswith('cass_') else {}
    factory=CassHydraulicMaterial if extra else H.HydraulicMaterial
    material=factory('sand','DARM_SAND',.391,beta_thermal=0. if mode=='beta0' else 1. if mode in ['beta1','beta1_no_liquid'] else 4.,dry_endpoint_head_m=None if mode=='strict_endpoint' else -1e5,**extra)
    change_K(material,'no_liquid' if mode=='beta1_no_liquid' else mode)
    g=H.HydroGrid(data['dx'],data['dy'],data['y_edges'],names,{'sand':material},data['theta_initial'],vapour=mode!='no_vapour',vapour_storage=mode!='no_vapour',thermal_liquid=mode=='thermal_liquid',gravity=mode!='no_gravity')
    probe=(np.hypot(data['x_m'],data['depth_m']-.723)<=.03)&g.active
    g.temperature=data['T_C'][0].copy()
    if mode=='head_boundary':
        def head(y,t):return material.psi_of(np.where(np.asarray(y)<=2.5,.11228528,.1305333))
        head.temperature=lambda y,t:X.background_T(cfg,y,t)
        for side in ['left','right','bottom']:g.bnd[side]=('head',head)
    if mode=='balanced':
        actual=g.temperature.copy();background=X.background_T(cfg,data['depth_m'],0.)
        g.set_balance(background,0.);g.temperature=actual
    ledger(g,probe);initial=g.total_water_m3_per_m();massmax=localmax=0.;thermostat=0.;thermostatgross=0.;energydef=0.;boundary=0.;balance_water=0.;phase={};rows=[];status='ok';error=None
    solid=1620.*764.
    def temperature(t):
        i=int(np.clip(np.searchsorted(data['t_h'],t),1,len(data['t_h'])-1));weight=(t-data['t_h'][i-1])/(data['t_h'][i]-data['t_h'][i-1])
        return data['T_C'][i-1]*(1-weight)+data['T_C'][i]*weight
    def energy(theta,T):return ((solid+H.RHO_W*H.C_W*theta)*T+g.vapour_enthalpy(theta,T))*g.V
    times=np.linspace(0.,648.,int(np.ceil(648/dt))+1)
    completed=0.
    try:
        for start,end in zip(times[:-1],times[1:]):
            old=g.theta.copy();oldT=g.temperature.copy();Tnew=temperature(end);before=energy(old,oldT);seconds=(end-start)*3600
            result=g.step(seconds,Tnew,end)
            reservoir=((solid+H.RHO_W*H.C_W*g.theta)*Tnew-(solid+H.RHO_W*H.C_W*old)*oldT)*g.V-result.heat_source_W_per_m*seconds
            q=float(reservoir[g.active].sum());thermostat+=q;thermostatgross+=float(np.abs(reservoir[g.active]).sum())
            expected=result.diag['boundary_heat_J_per_m']+result.diag['balance_heat_J_per_m']+q
            energydef=max(energydef,abs(float((energy(g.theta,Tnew)-before)[g.active].sum())-expected))
            boundary+=result.boundary_inflow_m3_per_m;balance_water+=g.balance_total_m3_per_s()*seconds
            massmax=max(massmax,abs(g.total_water_m3_per_m()-initial-boundary-balance_water));localmax=max(localmax,result.diag['local_mass_residual_max_m3_per_m'])
            for key in ['region_liquid_in_m3','region_vapour_in_m3','region_balance_in_m3','region_water_change_m3','region_mass_defect_m3']:phase[key]=phase.get(key,0.)+result.diag[key]
            completed=end
            rows.append(dict(t_h=end,theta_probe=g.mean_theta_mask(probe),theta_min=float(g.theta[g.active].min()),temperature_probe_C=float(Tnew[probe].mean()),mass_defect_m3_m=massmax))
            if abs(end/72-round(end/72))<1e-9:
                pd.DataFrame(rows).to_csv(out/(mode+'_accepted_progress.csv'),index=False)
                temporary=out/(mode+'_accepted_state.npz.tmp')
                with temporary.open('wb') as stream:np.savez_compressed(stream,theta=g.theta,u=g.u,T_C=g.temperature,t_h=end,balance=g.balance,water_in=g.total_boundary_inflow,temperature_field_sha256=np.asarray(hashlib.sha256(path.read_bytes()).hexdigest()))
                temporary.replace(out/(mode+'_accepted_state.npz'))
                print(f'locked-field {mode} {end:g} h theta={rows[-1]["theta_probe"]:.6f}',flush=True)
    except Exception as exc:status='failed';error=repr(exc)
    frame=pd.DataFrame(rows)
    m=D.load()[3];m=m[(m.sensor_id=='MF_III_CL_VWC_sand')&(m.volumetric_water_content_pct>0)&(m.elapsed_time_h>=24)&(m.elapsed_time_h<=completed)]
    score=float(abs(np.interp(m.elapsed_time_h,frame.t_h,frame.theta_probe)-m.volumetric_water_content_pct/100).mean()) if len(frame) and len(m) else None
    initial_probe=float(np.sum(data['theta_initial'][probe]*g.V[probe])/g.V[probe].sum())
    result=dict(mode=mode,status=status,error=error,completed_end_h=completed,requested_end_h=648.,dt_h=dt,formulation=C.FORMULATION_VERSION,temperature_field_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),temperature_field_source=str(path.relative_to(ROOT)),scope='Same locked 2D temperature field for every hydraulic mode; observed sheath and unmeasured spatial thermal-field assumptions are inputs; no independent validation',model_drying_drop=initial_probe-float(frame.theta_probe.iloc[-1]) if len(frame) else None,theta_probe_end=float(frame.theta_probe.iloc[-1]) if len(frame) else None,theta_min_end=float(g.theta[g.active].min()),conditional_moisture_MAE=score,water_mass_defect_max_m3_m=massmax,water_local_defect_max_m3_m=localmax,thermostat_heat_net_J_m=thermostat,thermostat_heat_gross_J_m=thermostatgross,energy_ledger_defect_max_J_m=energydef,boundary_water_m3_m=boundary,balance_water_m3_m=balance_water,balance_gross_rate_m3_s=g.balance_gross_m3_per_s(),region_flux_ledger=phase,material_assumptions=material.assumptions,background_profile_source=str((path.parent/'temperature_field_config.json').relative_to(ROOT)),runtime_s=time.time()-began)
    frame.to_csv(out/(mode+'.csv'),index=False);np.savez_compressed(out/(mode+'_final.npz'),theta=g.theta,T_C=g.temperature,x_m=data['x_m'],depth_m=data['depth_m'],active=g.active)
    dump(out/(mode+'.json'),result);print(json.dumps(result),flush=True)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--field',type=Path);p.add_argument('--dt',type=float,default=.5);p.add_argument('--modes',default='baseline,beta1,beta0,no_vapour,balanced,head_boundary,no_gravity,retention_mualem,thermal_liquid,beta1_no_liquid,cass_0p01');a=p.parse_args()
    a.out.mkdir(exist_ok=False,parents=True)
    sources=[ROOT/'soilsens/src/physics/hydro.py',ROOT/'soilsens/src/physics/coupled.py',ROOT/'proposal/code/07_local_ground_model/cross_section_thermal_solver.py',ROOT/'soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py',Path(__file__).resolve()]
    dump(a.out/'source_sha256.json',{f.relative_to(ROOT).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in sources})
    path=a.field.resolve() if a.field is not None else field(a.out).resolve()
    rows=[]
    for mode in a.modes.split(','):
        rows.append(run(a.out,path,mode,a.dt));pd.json_normalize(rows).to_csv(a.out/'summary.csv',index=False)

if __name__=='__main__':main()
