"""Radial limiting diagnostic using the existing hydraulic finite-volume operator.

Prescribed log-radius temperature profiles are thermostatted throughout the soil.
This isolates water mechanisms rapidly; it is not a heat solution or a field FDR
prediction. The full 2D temperature-reservoir experiment remains the field-shaped
comparison. No film-flow parameter or enhancement multiplier is fitted here.
"""
from pathlib import Path
import argparse,hashlib,json,math,sys,time
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[3]
if not (ROOT/'soilsens').exists():ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import hydro as H
import radial_thermal_solver as R

class CassHydraulicMaterial(H.HydraulicMaterial):
    """Diagnostic Cass/Saito enhancement shape; clay fraction is a declared scenario.

    Cass et al. (1984), doi:10.2136/sssaj1984.03615995004800010005x;
    Saito et al. (2006), doi:10.2136/vzj2006.0007, Eq. 19. Applied to the
    existing reduced temperature derivative, not advertised as full HYDRUS.
    """
    def __init__(self,*args,clay_fraction,**kw):
        if not np.isfinite(clay_fraction) or not 0.<clay_fraction<=1.:
            raise ValueError("Clay mass fraction must lie in (0,1]")
        self.clay_fraction=float(clay_fraction)
        super().__init__(*args,**kw)
        self.assumptions['thermal_enhancement']=f"Cass/Saito moisture-dependent shape; clay fraction {self.clay_fraction} is an unfitted scenario, not a measured property"

    def enhancement(self,theta):
        saturation=np.clip(np.asarray(theta,float)/self.phi,0.,1.)
        return 9.5+3*saturation-8.5*np.exp(-((1+2.6/np.sqrt(self.clay_fraction))*saturation)**4)

    def D_vT(self,theta,T_C):
        TK=np.asarray(T_C,float)+273.15;psi=self.psi_of(theta)
        h=np.exp(psi*H.G/(H.R_V*TK));dh=h*(-psi*H.G/(H.R_V*TK**2))
        return self.enhancement(theta)*self.D_air(T_C,theta)*(H.rho_vs(T_C)*dh+h*H.drho_vs_dT(T_C))

class RadialWaterGrid(H.HydroGrid):
    """Exact annular volumes and log-radius phase resistances on HydroGrid's graph."""
    def __init__(self,edges,material,theta,**kw):
        self.radial_edges=np.asarray(edges,float)
        if np.any(np.diff(self.radial_edges)<=0) or self.radial_edges[0]<=0:raise ValueError('Positive increasing radii required')
        self.radius=np.sqrt((self.radial_edges[:-1]**2+self.radial_edges[1:]**2)/2)
        super().__init__(np.diff(self.radial_edges),np.ones(1),np.array([0.,1.]),np.full((1,len(self.radius)),'sand',object),{'sand':material},np.full((1,len(self.radius)),theta),gravity=False,**kw)
        rf=self.radial_edges[1:-1]
        self.V=(math.pi*np.diff(self.radial_edges**2))[None,:]
        self.x_A=2*math.pi*rf
        self.x_d1=2*rf*np.log(rf/self.radius[:-1]);self.x_d2=2*rf*np.log(self.radius[1:]/rf)
        self.probe=(self.radius>=.087)&(self.radius<=.147)

    def _bc_terms(self,t_h,K_l,f,K_v=None,T=None,u=None):
        diag,rhs,info=super()._bc_terms(t_h,K_l,f,K_v,T,u)
        for side,inf in info.items():
            if inf['kind']!='head':raise ValueError('Radial diagnostic only supports head or closed radial boundaries')
            if side=='left':ratio=math.pi*self.dx[0]/math.log(self.radius[0]/self.radial_edges[0])
            elif side=='right':ratio=math.pi*self.dx[-1]/math.log(self.radial_edges[-1]/self.radius[-1])
            else:raise ValueError('Only radial left/right boundaries are meaningful')
            cells=inf['cells'];diag[cells]*=ratio;rhs[cells]*=ratio;inf['Gl']*=ratio;inf['Gv']*=ratio
            if inf.get('dGl_du') is not None:inf['dGl_du']*=ratio
        return diag,rhs,info

    def _substep(self,dt,T,t_h,tol,max_iter,T_previous=None):
        old=self.theta.copy();prev=T if T_previous is None else T_previous
        before=self.water_content(old,prev)*self.V
        result=super()._substep(dt,T,t_h,tol,max_iter,T_previous)
        kl,kv,_,mass,f=self._fields(self.theta,self.u,T);u=self.u.ravel();ff=f.ravel()
        fa,fb=self._liquid_factors(T.ravel()[self.xa],T.ravel()[self.xb],ff[self.xa],ff[self.xb])
        ql=self._liquid_face_coefficients(kl,self.u,T,'x')[0]*(fb*u[self.xb]-fa*u[self.xa])
        qv=self._face_G(kv,'x')*(u[self.xb]-u[self.xa])+self._vapour_face_flux(old,T,'x')
        weight=self.probe[self.xa].astype(int)-self.probe[self.xb].astype(int)
        liq=float((ql*weight).sum())*dt;vap=float((qv*weight).sum())*dt
        change=float((mass*self.V-before)[0,self.probe].sum())
        result['diag'].update(region_liquid_in_m3=liq,region_vapour_in_m3=vap,region_mass_defect_m3=change-liq-vap)
        return result

def change_K(material,mode):
    if mode=='no_liquid':material.K_tab[:]=1e-22
    elif mode=='retention_mualem':
        th=material.th_tab;lo=material.measured_K_range[0];old=material.K_tab.copy()
        xx=np.linspace(material.theta_r,material.theta_s-2e-4,8000)
        value=1/np.maximum(np.abs(material.psi_of(xx)),1e-30)
        inte=np.r_[0.,np.cumsum(np.diff(xx)*(value[:-1]+value[1:])/2)]
        shape=np.sqrt(np.maximum((th-material.theta_r)/(material.theta_s-material.theta_r),1e-12))*np.interp(th,xx,inte)**2
        anchor=np.interp(lo,th,old)/max(np.interp(lo,th,shape),1e-300)
        material.K_tab=np.where(th<lo,np.maximum(shape*anchor,1e-22),old)
    material.dK_tab=np.gradient(material.K_tab,material.th_tab);material.__dict__.pop('_sm',None)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--modes',default='baseline,beta1,beta0,no_vapour,no_liquid,retention_mualem,thermal_liquid,head_boundary,no_heat');p.add_argument('--dt',type=float,default=.5);p.add_argument('--dr',type=float,default=.001);p.add_argument('--radius',type=float,default=.5);p.add_argument('--dry-endpoint',type=float);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    base=ROOT/'SoilSens_Ampacity_Dataset'
    t=pd.read_csv(base/'02_Electricity_and_Cables/Experimental_Temperatures.csv',low_memory=False)
    m=pd.read_csv(base/'01_Soil_and_Climate/Darmstadt_Soil_Moisture.csv',low_memory=False)
    temp=t[t.sensor_id=='MF_III_CL_sheath_sand'].sort_values('elapsed_time_h');moist=m[m.sensor_id=='MF_III_CL_VWC_sand'].sort_values('elapsed_time_h');moist=moist[(moist.volumetric_water_content_pct>0)&(moist.volumetric_water_content_pct<100)]
    theta0=float(moist.volumetric_water_content_pct.iloc[0]/100);records=[]
    source={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'soilsens/src/physics/hydro.py',Path(__file__).resolve()]}
    for mode in a.modes.split(','):
        began=time.time();factory=CassHydraulicMaterial if mode.startswith('cass_') else H.HydraulicMaterial
        extra={'clay_fraction':float(mode.split('_')[-1].replace('p','.'))} if mode.startswith('cass_') else {}
        material=factory('sand','DARM_SAND',.391,beta_thermal=1. if mode=='beta1' else 0. if mode=='beta0' else 4.,dry_endpoint_head_m=a.dry_endpoint,**extra)
        change_K(material,mode)
        edges=np.linspace(.017,a.radius,int(np.ceil((a.radius-.017)/a.dr))+1)
        g=RadialWaterGrid(edges,material,theta0,vapour=mode!='no_vapour',vapour_storage=mode!='no_vapour',thermal_liquid=mode=='thermal_liquid')
        if mode=='head_boundary':g.bnd['right']=('head',lambda y,tt:float(material.psi_of(theta0)))
        weight=np.log(a.radius/g.radius)/np.log(a.radius/.017)
        def forcing(tt):
            hot=20. if mode=='no_heat' else float(np.interp(tt,temp.elapsed_time_h,temp.temperature_C))
            return (10.+(hot-10.)*weight)[None,:] if mode!='no_heat' else np.full_like(g.theta,20.)
        g.temperature=forcing(0.);initial_mass=g.total_water_m3_per_m();cumulative_boundary=0.;external_heat=gross_heat=0.;massdef=0.;localdef=0.;maxiterations=0;ledger={};rows=[];status='ok';err=None
        solid=1620.*764.
        def energy(th,T):return (solid+H.RHO_W*H.C_W*th)*T+g.vapour_enthalpy(th,T)
        n=int(np.ceil(648/a.dt));times=np.linspace(0,648,n+1)
        try:
            for start,end in zip(times[:-1],times[1:]):
                dt=(end-start)*3600;old=g.theta.copy();oldT=g.temperature.copy();newT=forcing(end);before=(solid+H.RHO_W*H.C_W*old)*oldT
                result=g.step(dt,newT,end)
                forcing_heat=((solid+H.RHO_W*H.C_W*g.theta)*newT-before)*g.V-result.heat_source_W_per_m*dt
                external_heat+=float(forcing_heat.sum());gross_heat+=float(np.abs(forcing_heat).sum())
                cumulative_boundary+=result.boundary_inflow_m3_per_m
                massdef=max(massdef,abs(g.total_water_m3_per_m()-initial_mass-cumulative_boundary));localdef=max(localdef,result.diag['local_mass_residual_max_m3_per_m']);maxiterations=max(maxiterations,result.iterations)
                for key in ['region_liquid_in_m3','region_vapour_in_m3','region_mass_defect_m3']:ledger[key]=ledger.get(key,0.)+result.diag.get(key,0.)
                rows.append(dict(t_h=end,theta_point=float(np.interp(.117,g.radius,g.theta[0])),theta_shell_mean=float(np.sum(g.theta[0,g.probe]*g.V[0,g.probe])/g.V[0,g.probe].sum()),theta_hot_cell=float(g.theta[0,0]),temperature_probe_C=float(np.interp(.117,g.radius,newT[0]))))
        except Exception as e:status='failed';err=repr(e)
        df=pd.DataFrame(rows);sid=moist[(moist.elapsed_time_h>=24)&(moist.elapsed_time_h<=min(648,float(df.t_h.max()) if len(df) else 0))];obs=sid.volumetric_water_content_pct.to_numpy()/100
        score=float(abs(np.interp(sid.elapsed_time_h,df.t_h,df.theta_point)-obs).mean()) if len(sid) else None
        record=dict(material_assumptions=material.assumptions,dry_endpoint_head_m=a.dry_endpoint,mode=mode,status=status,error=err,geometry='single isolated circular cable; prescribed log-radius temperatures; no gravity',scope='mechanism limiting problem, not the multi-cable field reconstruction or an FDR calibration',dr_m=a.dr,outer_radius_m=a.radius,dt_h=a.dt,completed_h=float(df.t_h.max()) if len(df) else 0.,theta_initial=theta0,theta_point_end=float(df.theta_point.iloc[-1]) if len(df) else None,theta_hot_cell_end=float(g.theta[0,0]),model_drying_drop=theta0-float(df.theta_point.iloc[-1]) if len(df) else None,measured_point_drop=theta0-float(np.interp(648,moist.elapsed_time_h,moist.volumetric_water_content_pct)/100),conditional_point_moisture_MAE=score,mass_defect_max_m3_m=massdef,local_water_defect_max_m3_m=localdef,water_boundary_exchange_m3_m=cumulative_boundary,distributed_thermostat_heat_net_J_m=external_heat,distributed_thermostat_heat_gross_J_m=gross_heat,region_flux_ledger=ledger,max_newton_iterations_per_step=maxiterations,runtime_s=time.time()-began,source_sha256=source)
        df.to_csv(a.out/(mode+'.csv'),index=False);(a.out/(mode+'.json')).write_text(json.dumps(record,indent=2,allow_nan=False),encoding='utf8');pd.DataFrame(dict(radius_m=g.radius,theta=g.theta[0],temperature_C=g.temperature[0])).to_csv(a.out/(mode+'_final_field.csv'),index=False)
        pd.DataFrame(dict(theta=material.th_tab,psi_m=material.psi_tab,K_m_s=material.K_tab)).to_csv(a.out/(mode+'_constitutive.csv'),index=False)
        records.append(record);pd.json_normalize(records).to_csv(a.out/'summary.csv',index=False);print(json.dumps({k:v for k,v in record.items() if k!='source_sha256'}),flush=True)

if __name__=='__main__':main()
