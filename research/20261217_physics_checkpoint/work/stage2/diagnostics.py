"""Read-only audit diagnostics. No repository source/results are written.
Manufactured states and fault injection test contracts; they are not Darmstadt fits.
"""
from pathlib import Path
import sys,json,math,copy,warnings,time
from unittest.mock import patch
import numpy as np

ROOT=Path(r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting')
PHYS=ROOT/'proposal/code/07_local_ground_model'
sys.path[:0]=[str(ROOT),str(PHYS),str(ROOT/'soilsens/tests')]
import radial_thermal_solver as R
import cross_section_thermal_solver as X
from make_examples import sn,pge_example
from test_cross_section_solver import cfg2d
from test_radial_thermal_solver import simple_cfg
from soilsens.src.physics import hydro as H,coupled as C,surface as SF,installation as INS

M=H.HydraulicMaterial('sand','DARM_SAND',0.391)
RESULTS={}

def hydro(theta=0.06,nx=2,ny=1,**kw):
    th=np.full((ny,nx),theta) if np.isscalar(theta) else np.asarray(theta,float)
    return H.HydroGrid(np.full(nx,0.02),np.full(ny,0.02),np.arange(ny+1)*0.02,np.full((ny,nx),'sand',object),{'sand':M},th,**kw)

def water(g,T):
    return float(((g.theta+(g.phi-g.theta)*M.rho_v(g.theta,T)/H.RHO_W)*g.V)[g.active].sum())

def run(name,fn):
    t=time.time()
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always');v=fn()
        RESULTS[name]=dict(result=v,warnings=sorted({str(x.message) for x in w}),seconds=round(time.time()-t,3))
    except Exception as e:
        RESULTS[name]=dict(error=repr(e),seconds=round(time.time()-t,3))
    print(name,json.dumps(RESULTS[name],default=lambda x:np.asarray(x).tolist()),flush=True)

def storage_temperature():
    g=hydro(nx=1,ny=1,vapour=True,vapour_storage=True,gravity=False)
    a=np.full((1,1),20.);b=np.full((1,1),80.)
    w0=water(g,a);th=g.theta.copy()
    r=g.step(3600,b,1.)
    w1=water(g,b)
    return dict(volume_m3_per_m=float(g.V.sum()),T0_C=20,T1_C=80,theta_change=float(np.max(abs(g.theta-th))),true_total_water_before=w0,true_total_water_after=w1,unaccounted_water_m3_per_m=w1-w0,unaccounted_kg_per_m=(w1-w0)*1000,reported_step_mass_residual=r.mass_residual_rel,returned_phase_energy_J_per_m=float(r.heat_source_W_per_m.sum()*3600))

def closed_phase_energy():
    g=hydro(theta=.06,vapour=True,vapour_storage=False,gravity=False)
    T=np.array([[80.,20.]])
    th0=g.theta.copy();dt=60.
    r=g.step(dt,T,dt/3600)
    # All face liquid enthalpy cancels in this closed domain. With no vapour storage,
    # vapour latent-enthalpy face transport must also sum to zero.
    latent_only=float(H.L_VAP*H.RHO_W*np.sum((g.theta-th0)*g.V)/dt)
    return dict(temperature_C=T.tolist(),dt_s=dt,total_liquid_mass_change_kg_per_m=float(H.RHO_W*np.sum((g.theta-th0)*g.V)),net_returned_heat_W_per_m=float(r.heat_source_W_per_m.sum()),latent_only_net_W_per_m=latent_only,energy_defect_J_per_m=float(r.heat_source_W_per_m.sum()*dt),sources_W_per_m=r.heat_source_W_per_m.tolist(),mass_residual=r.mass_residual_rel)

def vapour_gravity():
    g=hydro(nx=1,ny=2,vapour=True,vapour_storage=False,gravity=True)
    T=np.full((2,1),20.)
    kl,kv,*_=g._fields(g.theta,g.u,T)
    Gv=g._face_G(kv,'y');u=g.u.ravel()
    physical=Gv*(u[g.yb]-u[g.ya])
    implemented=Gv*(u[g.yb]-u[g.ya]-g.y_dy)
    return dict(equal_pressure_head=float(u[0]),equal_temperature_C=20,expected_isothermal_vapour_face_flow=physical.tolist(),implemented_vapour_gravity_component=implemented.tolist(),units='m3/s per metre route',Kv_m_s=kv.tolist())

def parallel_phase_average():
    g=hydro(vapour=True,gravity=False)
    kl=np.array([[1e-6,1e-12]]);kv=np.array([[1e-12,1e-6]])
    total=g._face_G(kl+kv,'x');separate=g._face_G(kl,'x')+g._face_G(kv,'x')
    # Also evaluate real constitutive pairs to keep the manufactured example in context.
    th=np.linspace(.0013,.3905,160);T=np.full_like(th,50.)
    l=M.K_of(th);v=M.K_vapour_iso(th,T)
    ha=lambda a,b:2*a*b/(a+b)
    a,b=np.meshgrid(np.arange(len(th)),np.arange(len(th)),indexing='ij')
    ratio=ha(l[a]+v[a],l[b]+v[b])/(ha(l[a],l[b])+ha(v[a],v[b]))
    i,j=np.unravel_index(np.argmax(ratio),ratio.shape)
    return dict(manufactured_K_liquid=kl.tolist(),manufactured_K_vapour=kv.tolist(),implemented_G=total.tolist(),phase_separate_G=separate.tolist(),ratio=float(total[0]/separate[0]),actual_sand_max_ratio_50C=float(ratio[i,j]),actual_theta_pair=[float(th[i]),float(th[j])])

def thermalliq_boundary():
    g=hydro(theta=.2,nx=1,ny=1,vapour=False,thermal_liquid=True,gravity=False)
    T=np.full((1,1),60.);u=float(g.u[0,0])
    g.bnd['left']=('head',lambda y,t:np.full_like(y,u))
    kl,kv,cm,mt,f=g._fields(g.theta,g.u,T)
    bd,br,info=g._bc_terms(0.,kl,f)
    q=br-bd*g.u.ravel()
    return dict(uniform_T_C=60,uniform_reference_psi_m=u,f_temperature=float(f[0,0]),expected_flow=0.,implemented_inflow_m3_per_m_s=float(q.sum()),boundary_water_equivalent_mm_per_hour=float(q.sum()/0.02*3600*1000))

def jacobian():
    out=[]
    for vap in [False,True]:
        g=hydro(theta=np.array([[.008,.02]]),vapour=vap,vapour_storage=vap,gravity=False)
        T=np.array([[70.,40.]])
        u=g.u.copy();mt=g._fields(g.theta,u,T)[3];vr=g._vapour_rhs(g.theta,T)
        rr,J,sc=g._newton_system(u,T,mt,vr,0,3600)
        fd=np.zeros((2,2))
        for j in range(2):
            eps=max(abs(u.ravel()[j])*1e-5,1e-5);up=u.copy();um=u.copy();up.ravel()[j]+=eps;um.ravel()[j]-=eps
            fd[:,j]=(g._newton_system(up,T,mt,vr,0,3600,False)[0]-g._newton_system(um,T,mt,vr,0,3600,False)[0])/(2*eps)
        ja=J.toarray()
        out.append(dict(vapour=vap,relative_Frobenius_error=float(np.linalg.norm(ja-fd)/np.linalg.norm(fd)),analytic=ja.tolist(),finite_difference=fd.tolist()))
    return out

def balanced_liquid():
    th=np.array([[.1,.2],[.1,.2]])
    a=hydro(theta=th,nx=2,ny=2,vapour=False,vapour_storage=False,gravity=True)
    b=hydro(theta=th,nx=2,ny=2,vapour=False,vapour_storage=False,gravity=True)
    t0=np.full((2,2),20.);a.set_balance(t0,0.)
    initial=a.theta.copy();r=a.step(3600,np.array([[80.,20.],[60.,30.]]),1.)
    rb=b.step(3600,np.array([[80.,20.],[60.,30.]]),1.)
    return dict(balanced_max_dtheta=float(abs(a.theta-initial).max()),unbalanced_max_dtheta=float(abs(b.theta-initial).max()),gross_balancing_source_m3_per_m_day=float(abs(a.balance).sum()*86400),net_balancing_source=float(a.balance.sum()),balance_field=a.balance.tolist())

def standalone_convergence():
    cfg=cfg2d(X_half=.5,H=1.5,h_fine=.01,h_max=.15,hist_h=1,fut_h=1,I=300,q=25)
    cfg['cable_types']['T']['conductor']['alpha_per_K']['value']=.00403
    cfg['loading']['previous']['current_A']['values']=[0.,0.]
    a=X.simulate(copy.deepcopy(cfg),dt_s=3600,future_current_A=800,picard=1)
    b=X.simulate(copy.deepcopy(cfg),dt_s=3600,future_current_A=800,picard=40)
    m=X.build_model(copy.deepcopy(cfg));m.initialise(0.)
    guarded='returned'
    try:m.thermal_step(800,0,1,3600,picard=1)
    except Exception as e:guarded=type(e).__name__+': '+str(e)
    ta=float(a['T_conductor_C1_C'].iloc[-1]);tb=float(b['T_conductor_C1_C'].iloc[-1])
    # Compare the DEFAULT four-iteration path as well.
    d=X.simulate(copy.deepcopy(cfg),dt_s=3600,future_current_A=800)
    return dict(standalone_picard1='returned_without_convergence_status',guarded_picard1=guarded,T_picard1=ta,T_picard40=tb,difference_C=ta-tb,default4_error_C=float(d['T_conductor_C1_C'].iloc[-1])-tb,one_iteration_energy_residual_J_per_m=float(a.energy_balance_residual_J_per_m.iloc[-1]))

def thermal_cfg():
    cfg=cfg2d(X_half=.45,H=1.5,h_fine=.012,h_max=.2,hist_h=1,fut_h=1,I=300,q=25)
    cfg['installation']['backfill']['width_m']['value']=.4
    cfg['installation']['backfill']['height_m']['value']=.4
    cfg['installation']['backfill']['top_depth_m']['value']=.8
    for k in ['backfill','native_near']:cfg['local_state'][k]['theta']['value']=.15
    return cfg

def footprint_update():
    cfg=thermal_cfg();mat=copy.deepcopy(pge_example()['materials']['native_sand'])
    cfg['materials']['soil']=copy.deepcopy(mat);cfg['materials']['soil2']=copy.deepcopy(mat)
    m=C.CoupledModel(cfg,{'soil':'sand','soil2':'sand'},{'sand':M},transport=False,footprint_correction=True)
    ch=m.th.chains[0];before=float(ch['G_surf']);stored=float(ch['R_footprint_corr'])
    th=m.theta0.copy();th[m.ground]=.04;m._apply_props(th)
    from scipy.ndimage import binary_dilation
    ring=binary_dilation(ch['foot'],iterations=1)&~m.th.cable_footprint_mask&~m.th.fixed
    new_k=float(m.th.k[ring].mean());expected=math.log(ch['r_eff_m']/ch['r_s_m'])/(2*math.pi*new_k)
    return dict(r_eff_m=ch['r_eff_m'],r_s_m=ch['r_s_m'],stored_R_correction=stored,correction_using_current_ring_k=expected,G_surface_before=before,G_surface_after=float(ch['G_surf']),k_ring_after=new_k)

def surface_rollback():
    m=C.CoupledModel(thermal_cfg(),{'soil':'sand','soil2':'sand'},{'sand':M},transport=True,vapour=False,vapour_storage=False,balanced=False)
    m.initialise(0.)
    sf=SF.SurfaceWater([0,2],[.001,.001],M,lambda:float(m.hy.theta[0].mean()))
    m.surface=sf;m.hy.bnd['top']=('flux',sf.flux)
    real=m.th.thermal_step;calls=[0]
    def fail_once(*a,**kw):
        calls[0]+=1
        if calls[0]==1:raise RuntimeError('audit forced thermal failure after surface accounting')
        return real(*a,**kw)
    with patch.object(m.th,'thermal_step',side_effect=fail_once):m.step(0,1)
    return dict(thermal_calls=calls[0],accepted_elapsed_h=m.t_h,expected_surface_depth_m=1e-6,reported_infiltrated_depth_m=sf.infiltrated_m,reported_factor=sf.infiltrated_m/1e-6)

def search_failed_bracket():
    def warm(*a,**kw):return object(),[{'T_conductor_max_C':20.}]
    def peak(model,snap,I_fn,*a,**kw):
        I=I_fn(0.)
        if I>100:raise RuntimeError('audit numerical failure above 100 A; physical peak is still below limit')
        p=20+.001*I*I
        if kw.get('record'):return p,[{'t_h':0.,'T_conductor_max_C':20.},{'t_h':72.,'T_conductor_max_C':p}]
        return p
    with patch.object(C,'warm_up',side_effect=warm),patch.object(C,'peak_for',side_effect=peak):
        out=C.find_current_limit(object(),90,0,I_guess=150)
    return {k:out.get(k) for k in ['status','I_star_A','peak_C','verification','unresolved_candidates']}|dict(known_physical_limit_A=math.sqrt(70000))

def search_refinement_violation():
    def warm(*a,**kw):return object(),[{'T_conductor_max_C':20.}]
    def peak(model,snap,I_fn,horizon_h=72,dt_h=1,record=False,**kw):
        p=(100. if dt_h<1 else 20.)+.001*I_fn(0.)**2
        return (p,[{'t_h':0.,'T_conductor_max_C':20.},{'t_h':72.,'T_conductor_max_C':p}]) if record else p
    with patch.object(C,'warm_up',side_effect=warm),patch.object(C,'peak_for',side_effect=peak):
        out=C.find_current_limit(object(),90,0,I_guess=300)
    return {k:out.get(k) for k in ['status','I_star_A','peak_C','peak_refined_C','verification']}

def installation_spacing():
    c=INS.build_cfg2d([-96,0,72],[[15]*3]*5,[.05,.1,.2,.5,1],arrangement='two_circuits',circuit_spacing_m=.2)
    pos=[(R.val(x['position']['x_m']),R.val(x['position']['depth_m']),x['circuit']) for x in c['cables']]
    radius=R.val(c['cable_types']['SW350']['layers'][-1]['r_outer_m'])
    clear=min(math.hypot(x-u,y-v)-2*radius for x,y,z in pos for u,v,w in pos if z!=w)
    return dict(requested_clear_m=.2,actual_min_clear_m=clear,cable_OD_m=2*radius,positions=pos)

def radial_enthalpy_report():
    c=simple_cfg(hist_h=24,fut_h=1,I=300,bg=15)
    d=R.simulate(c,dt_s=600)
    e=d.attrs['enthalpy_check']
    return dict(constant_Cv=True,first_record_time=float(d.t_h.iloc[0]),stored_at_t0_J_per_m=float(d.stored_dE_total_J_per_m.iloc[0]),enthalpy_report=e)

def electric_reference():
    c=pge_example()['cable_types']['SW350'];I=500.
    modeled=R.conductor_loss_per_m(c,I,90)/I**2*1000
    return dict(modeled_Rac_90_ohm_per_km=modeled,catalogue_Rac90_ohm_per_km=.14108,relative_difference=modeled/.14108-1,modeled_qprime_500A_W_m=modeled/1000*I**2,catalogue_qprime_500A_W_m=.14108/1000*I**2)

def final_time():
    c=thermal_cfg();m=C.CoupledModel(c,{'soil':'sand','soil2':'sand'},{'sand':M},transport=False)
    m.initialise(0);rows,_=m.run(lambda t:0,0,1,dt_h=.3)
    r=simple_cfg(hist_h=1,fut_h=1);d=R.simulate(r,dt_s=1100)
    return dict(coupled_requested_end_h=1,coupled_actual_end_h=m.t_h,radial_requested_end_h=1,radial_actual_end_h=float(d.t_h.iloc[-1]))

if __name__=='__main__':
    cases=[('D01_temperature_vapour_storage',storage_temperature),('D02_closed_phase_energy',closed_phase_energy),('D03_vapour_gravity',vapour_gravity),('D04_phase_face_averaging',parallel_phase_average),('D05_thermal_liquid_head_boundary',thermalliq_boundary),('D06_jacobian',jacobian),('D07_balanced_liquid',balanced_liquid),('D08_standalone_convergence',standalone_convergence),('D09_footprint_update',footprint_update),('D10_surface_rollback',surface_rollback),('D11_failed_search_bracket',search_failed_bracket),('D12_refinement_violation_status',search_refinement_violation),('D13_installation_spacing',installation_spacing),('D14_radial_enthalpy_report',radial_enthalpy_report),('D15_electrical_reference',electric_reference),('D16_final_time',final_time)]
    wanted=set(sys.argv[1:])
    for name,fn in cases:
        if not wanted or name in wanted:run(name,fn)
    Path('work/stage2/diagnostic_results.json').write_text(json.dumps(RESULTS,indent=2,default=lambda x:np.asarray(x).tolist()),encoding='utf8')
