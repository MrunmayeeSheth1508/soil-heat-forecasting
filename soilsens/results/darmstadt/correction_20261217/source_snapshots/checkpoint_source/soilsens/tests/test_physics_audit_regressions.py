"""Conservation and acceptance contracts identified by the Stage 2 audit.

Manufactured states verify numerics; they do not establish Darmstadt agreement.
"""
import copy
from unittest.mock import patch
import numpy as np
import pytest
from test_hydro import grid,SAND
from test_coupled import small_cfg,HMAP,model
from soilsens.src.physics import hydro as H,coupled as C,installation as INS,surface as SF
import cross_section_thermal_solver as X
import radial_thermal_solver as R
from make_examples import pge_example


def response(model,snap,current,horizon_h=72,dt_h=1,record=False,**kw):
    I=current(0)
    if I>100:raise RuntimeError("Manufactured numerical failure below thermal limit")
    p=20+.001*I*I
    return (p,[dict(t_h=0.,T_conductor_max_C=20.),dict(t_h=72.,T_conductor_max_C=p)]) if record else p

def test_unresolved_candidates_do_not_establish_a_thermal_rating():
    with patch.object(C,'warm_up',return_value=(object(),[dict(T_conductor_max_C=20.)])),patch.object(C,'peak_for',side_effect=response):
        out=C.find_current_limit(object(),90,0,I_guess=150)
    assert out['status']=='unresolved_thermal_bracket'
    assert out.get('I_star_A') is None
    assert 99<out['highest_feasible_tested']<=100

def test_refined_infeasibility_cannot_report_success():
    def peak(model,snap,current,horizon_h=72,dt_h=1,record=False,**kw):
        p=(100 if dt_h<1 else 20)+.001*current(0)**2
        return (p,[dict(t_h=0.,T_conductor_max_C=20.),dict(t_h=72.,T_conductor_max_C=p)]) if record else p
    with patch.object(C,'warm_up',return_value=(object(),[dict(T_conductor_max_C=20.)])),patch.object(C,'peak_for',side_effect=peak):
        out=C.find_current_limit(object(),90,0,I_guess=300)
    assert out['status']=='refined_infeasible_even_without_loading'
    assert out.get('I_star_A') is None

def test_closed_internal_phase_transport_conserves_energy_without_vapour_storage():
    g=grid(nx=2,ny=1,theta=.06,vapour=True,vapour_storage=False,gravity=False)
    result=g.step(60,np.array([[80.,20.]]),1/60)
    assert abs(result.heat_source_W_per_m.sum())<1e-8
    assert result.mass_residual_rel<1e-9

def test_closed_transport_energy_includes_the_vapour_reservoir():
    g=grid(nx=2,ny=1,theta=.06,vapour=True,vapour_storage=True,gravity=False)
    T=np.array([[80.,20.]])
    before=float((g.vapour_enthalpy(g.theta,T)*g.V).sum())
    result=g.step(60,T,1/60)
    after=float((g.vapour_enthalpy(g.theta,T)*g.V).sum())
    assert abs(result.heat_source_W_per_m.sum()*60+after-before)<1e-7

def test_uniform_heating_conserves_total_water_including_vapour():
    g=grid(nx=1,ny=1,theta=.06,vapour=True,vapour_storage=True,gravity=False)
    g.temperature=np.array([[20.]])
    before=g.total_water_m3_per_m()
    result=g.step(60,np.array([[80.]]),1/60)
    assert g.theta[0,0]<.06
    assert abs(g.total_water_m3_per_m()-before)<1e-13
    assert result.heat_source_W_per_m[0,0]<0

def test_saturated_storage_has_no_negative_air_or_vapour():
    g=grid(nx=1,ny=1,theta=.2)
    theta=g.theta_of_psi(np.array([[20.]]));T=np.array([[20.]])
    assert theta[0,0]>g.phi[0,0]
    assert g.vapour_water(theta,T)[0,0]==0
    assert g.water_content(theta,T)[0,0]==theta[0,0]

def test_thermal_liquid_boundary_uniform_state_is_equilibrium():
    g=grid(nx=1,ny=1,theta=.2,vapour=True,thermal_liquid=True,gravity=False)
    T=np.array([[60.]]);u=float(g.u[0,0])
    g.bnd['left']=('head',lambda y,t:np.full_like(y,u))
    result=g.step(60,T,1/60)
    assert abs(result.boundary_inflow_m3_per_m)<1e-14

@pytest.mark.parametrize('vapour',[False,True])
def test_complete_water_jacobian_matches_finite_differences(vapour):
    g=grid(nx=2,ny=1,theta=np.array([[.008,.02]]),vapour=vapour,vapour_storage=vapour,gravity=False)
    T=np.array([[70.,40.]]);u=g.u.copy();mass=g.water_content(g.theta,T);v=g._vapour_rhs(g.theta,T)
    _,J,_=g._newton_system(u,T,mass,v,0,3600)
    finite=np.zeros((2,2))
    for j in range(2):
        eps=max(abs(u.ravel()[j])*1e-5,1e-5);p=u.copy();m=u.copy()
        p.ravel()[j]+=eps;m.ravel()[j]-=eps
        finite[:,j]=(g._newton_system(p,T,mass,v,0,3600,False)[0]-g._newton_system(m,T,mass,v,0,3600,False)[0])/(2*eps)
    assert np.linalg.norm(J.toarray()-finite)/np.linalg.norm(finite)<1e-7

def test_coupled_closed_heating_conserves_total_mass_and_energy():
    cfg=small_cfg()
    for name in ('soil','soil2'):
        cfg['materials'][name]['heat_capacity']=copy.deepcopy(pge_example()['materials']['native_sand']['heat_capacity'])
    for side in ('top','left','right','bottom'):cfg['domain']['cross_section'][side]='adiabatic'
    m=C.CoupledModel(cfg,HMAP,{'sand':SAND},transport=True,vapour=True,vapour_storage=True,balanced=False,gravity=False)
    m.initialise(0.)
    # Strong internal temperature contrast, all external heat and water fluxes closed.
    m.th.T[:m.g.N]=np.where(m.g.X<0,70.,20.).ravel()
    m.hy.temperature=m.th.T_field().copy()
    def energy():
        return float((m.th.C*m.th.T).sum()+(m.hy.vapour_enthalpy(m.hy.theta,m.th.T_field())*m.hy.V).sum())
    e0=energy();w0=m.hy.total_water_m3_per_m()
    for _ in range(4):m.step(0,15/3600)
    assert abs(energy()-e0)<1e-4
    assert abs(m.hy.total_water_m3_per_m()-w0)<1e-11
    assert m.last_diagnostics['energy_residual_rel']<1e-10

def test_surface_counters_and_state_are_rolled_back_after_rejected_step():
    m=model(transport=True,vapour=False,vapour_storage=False,balanced=False)
    m.initialise(0)
    sf=SF.SurfaceWater([0,2],[.001,.001],SAND,lambda:float(m.hy.theta[0].mean()))
    m.surface=sf;m.hy.bnd['top']=('flux',sf.flux)
    original=m.th.thermal_step;calls=[0]
    def flaky(*a,**kw):
        calls[0]+=1
        if calls[0]==1:raise RuntimeError('Injected rejection after hydraulic advance')
        return original(*a,**kw)
    with patch.object(m.th,'thermal_step',side_effect=flaky):m.step(0,1)
    assert sf.infiltrated_m==pytest.approx(1e-6,rel=1e-8)
    assert m.last_diagnostics['coupled_substeps']==2

def test_nondivisible_horizon_is_completed_exactly():
    m=model(transport=False);m.initialise(0.)
    rows,_=m.run(lambda t:0,0,1,dt_h=.3)
    assert m.t_h==pytest.approx(1.,abs=1e-12)
    assert rows[-1]['t_h']==pytest.approx(1.,abs=1e-12)

def test_load_events_are_resolved_and_internal_retry_peaks_are_recorded():
    m=model(transport=False);m.initialise(0.)
    load=lambda t:300 if .3<=t<.4 else 0
    load.events_h=[.3,.4]
    rows,_=m.run(load,0,1,dt_h=1.)
    assert [r['t_h'] for r in rows]==pytest.approx([0,.3,.4,1])

def test_two_circuit_clearance_means_surface_to_surface():
    cfg=INS.build_cfg2d([-96,0,72],[[15]*3]*5,[.05,.1,.2,.5,1],arrangement='two_circuits',circuit_spacing_m=.2)
    r=R.val(cfg['cable_types']['SW350']['layers'][-1]['r_outer_m'])
    c=cfg['cables'];gap=min(np.hypot(R.val(a['position']['x_m'])-R.val(b['position']['x_m']),R.val(a['position']['depth_m'])-R.val(b['position']['depth_m']))-2*r for a in c for b in c if a['circuit']!=b['circuit'])
    assert gap==pytest.approx(.2)
    cfg['cables'][1]['position']=copy.deepcopy(cfg['cables'][0]['position'])
    with pytest.raises(R.ConfigError,match='overlap'):X.build_model(cfg)

def test_standalone_transient_and_steady_paths_refuse_nonconvergence():
    cfg=small_cfg()
    with pytest.raises(RuntimeError,match='converge'):X.simulate(cfg,future_current_A=800,picard=1)
    with pytest.raises(RuntimeError,match='converge'):X.steady_state(cfg,[800],picard=1)

def test_drying_updates_the_footprint_resistance():
    cfg=small_cfg()
    for name in ('soil','soil2'):
        cfg['materials'][name]['conductivity']=copy.deepcopy(pge_example()['materials']['native_sand']['conductivity'])
    m=C.CoupledModel(cfg,HMAP,{'sand':SAND},transport=False)
    before=m.th.chains[0]['R_footprint_corr']
    theta=m.hy.theta.copy();theta[m.ground]*=.8
    m._apply_props(theta)
    after=m.th.chains[0]['R_footprint_corr']
    assert after!=pytest.approx(before,abs=1e-10)

def test_radial_variable_capacity_uses_matched_cellwise_enthalpy():
    from test_radial_thermal_solver import simple_cfg
    cfg=simple_cfg(hist_h=24,fut_h=1,I=300,bg=15)
    for mat in cfg['materials'].values():
        if mat['kind'] in ('backfill','native_soil'):
            mat['heat_capacity']=copy.deepcopy(pge_example()['materials']['native_sand']['heat_capacity'])
            mat['heat_capacity']['solid_specific_heat_70C_J_per_kgK']['value']=1300.
    d=R.simulate(cfg,dt_s=1100,picard=40)
    assert d.t_h.iloc[-1]==pytest.approx(1.)
    assert d.stored_dE_total_J_per_m.iloc[0]==0.
    assert max(abs(x['frac_diff']) for x in d.attrs['enthalpy_check'].values())<1e-8

def test_surface_evaporation_is_a_vapour_enthalpy_boundary():
    g=grid(nx=1,ny=1,theta=.2,vapour=False,vapour_storage=False,gravity=False)
    sf=SF.SurfaceWater([0,1],[0,0],SAND,lambda:float(g.theta[0,0]),e_pot_mm_h=.1)
    g.bnd['top']=('flux',sf.flux);T=np.array([[30.]])
    before=g.total_water_m3_per_m(T)
    result=g.step(60,T,1/60);sf.account_accepted(result.diag)
    loss=before-g.total_water_m3_per_m(T)
    assert loss>0
    assert loss==pytest.approx(sf.evaporated_m*.02,rel=1e-6)
    assert result.heat_source_W_per_m.sum()*60==pytest.approx(-H.RHO_W*loss*H.vapour_specific_enthalpy(30.),rel=1e-6)

def test_undefined_named_load_shape_is_refused_and_explicit_shape_has_events():
    from soilsens.experiments.coupled.run_matched import load_shape,UnsupportedLoadShape
    with pytest.raises(UnsupportedLoadShape):load_shape('diurnal_500A')
    load=load_shape(dict(t_h=[0,.3,.4,72],values_A=[0,500,0,0],interpolation='hold'))
    assert load(.35)==500 and load(.5)==0
    assert .3 in load.events_h and .4 in load.events_h

def test_zero_current_and_custom_warmup_propagate_through_service():
    from soilsens.src.physics.environment import Environment
    from soilsens.src.assessment import coupled_service as service
    times=np.arange(-144,73,dtype=float)
    env=Environment(times,np.full((5,len(times)),15.),np.full((5,len(times)),.2),np.zeros(len(times)),'persistence')
    with patch.object(C,'warm_up',return_value=(object(),[])) as warm,patch.object(C,'peak_for',return_value=(20.,[])) as peak:
        result=service.assess_coupled('test','2020-01-01','persistence',env_override=env,pre_h=144,proposed_A=0.,search=False,save=False,transport=False)
    assert result['status']=='ok'
    assert warm.call_args.kwargs['t0']==-144
    assert peak.call_args.args[2](0.)==0.

def test_legacy_result_resume_is_refused_without_rewriting_the_file(tmp_path):
    from soilsens.experiments.coupled.run_matched import check_resume_version,FORMULATION_VERSION
    import json
    old=tmp_path/'old.jsonl';old.write_text('{"id":"legacy","status":"ok"}\n')
    before=old.read_bytes()
    with pytest.raises(ValueError,match='new output path'):check_resume_version(old)
    assert old.read_bytes()==before
    new=tmp_path/'new.jsonl';new.write_text(json.dumps(dict(id='new',status='ok',physics_version=FORMULATION_VERSION)))
    check_resume_version(new)

def test_complete_head_boundary_jacobian_with_temperature_metadata():
    g=grid(nx=1,ny=1,theta=.1,vapour=True,vapour_storage=True,thermal_liquid=True,gravity=False)
    T=np.array([[60.]])
    boundary=lambda y,t:np.full_like(y,float(SAND.psi_of(.25)))
    boundary.temperature=lambda y,t:np.full_like(y,30.)
    g.bnd['left']=('head',boundary)
    u=g.u.copy();mass=g.water_content(g.theta,T);vap=g._vapour_rhs(g.theta,T)
    _,jac,_=g._newton_system(u,T,mass,vap,0,3600)
    eps=abs(float(u[0,0]))*1e-5
    finite=(g._newton_system(u+eps,T,mass,vap,0,3600,False)[0]-g._newton_system(u-eps,T,mass,vap,0,3600,False)[0])/(2*eps)
    assert float(jac.toarray()[0,0])==pytest.approx(float(finite[0]),rel=1e-7)

def test_different_tiny_timesteps_preserve_adiabatic_equilibrium():
    cfg=small_cfg()
    for side in ('top','bottom','left','right'):cfg['domain']['cross_section'][side]='adiabatic'
    thermal=X.build_model(cfg);thermal.initialise(0.)
    # Both durations rounded to the same old LU-cache key; physics requires T constant.
    thermal.thermal_step(0.,0.,4e-7/3600.,4e-7,picard=14)
    thermal.thermal_step(0.,4e-7/3600.,5e-7/3600.,1e-7,picard=14)
    assert np.max(np.abs(thermal.T-15.))<1e-8

def test_near_coincident_forcing_knots_do_not_create_spurious_microsteps():
    times=R.event_time_grid(0.,1.,900.,[.5,.5+1e-13,1.-1e-13])
    assert times[-1]==1.
    assert np.min(np.diff(times))>.1
    tiny=R.event_time_grid(0.,1e-12,900.)
    assert tiny[-1]==1e-12 and len(tiny)==2

def test_one_ampere_probe_uses_the_declared_peak_of_a_narrow_load_shape():
    from soilsens.experiments.coupled.run_matched import load_shape
    load=load_shape(dict(t_h=[0,.3,.4,72],values_A=[0,500,0,0],interpolation='hold'))
    def warm(*args,**kwargs):return object(),[dict(T_conductor_max_C=20.)]
    def peak(model,snap,current,horizon_h=72,dt_h=1,record=False,**kwargs):
        p=20+.001*current(.35)**2
        return (p,[dict(t_h=0.,T_conductor_max_C=20.),dict(t_h=72.,T_conductor_max_C=p)]) if record else p
    with patch.object(C,'warm_up',side_effect=warm),patch.object(C,'peak_for',side_effect=peak):
        result=C.find_current_limit(object(),90.,0.,shape_fn=load,I_guess=1.)
    assert result['status']=='ok'
    expected=20+.001*(result['multiplier']*500+1.)**2
    assert result['verification']['peak_plus_1_C']==pytest.approx(expected)
