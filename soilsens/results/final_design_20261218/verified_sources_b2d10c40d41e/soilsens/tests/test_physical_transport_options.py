from pathlib import Path
import sys
import numpy as np
import pytest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import hydro as H
from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial

def test_production_cass_matches_preserved_experimental_closure():
    a=H.CassSaitoMaterial('sand','DARM_SAND',.391,clay_fraction=.01,dry_endpoint_head_m=-1e5)
    b=CassHydraulicMaterial('sand','DARM_SAND',.391,clay_fraction=.01,dry_endpoint_head_m=-1e5)
    theta=np.geomspace(1e-5,.35,91);T=np.linspace(5.,90.,len(theta))
    np.testing.assert_array_equal(a.enhancement(theta),b.enhancement(theta));np.testing.assert_array_equal(a.D_vT(theta,T),b.D_vT(theta,T))

def test_temperature_viscosity_and_stefan_reference_values():
    a=H.HydraulicMaterial('sand','DARM_SAND',.391,liquid_viscosity=True)
    assert a.liquid_mobility(20.)==1.
    assert 2.1<a.liquid_mobility(60.)<2.2
    b=H.HydraulicMaterial('sand','DARM_SAND',.391,stefan=True)
    plain=H.HydraulicMaterial('sand','DARM_SAND',.391)
    for T in [20.,60.,90.]:
        pv=b.rho_v(.1,T)*H.R_V*(T+273.15)
        assert np.isclose(b.D_air(T,.1)/plain.D_air(T,.1),1/(1-pv/101325.))

@pytest.mark.parametrize('viscosity,stefan',[(True,False),(False,True),(True,True)])
def test_new_mobility_jacobians_and_closed_mass(viscosity,stefan):
    material=H.CassSaitoMaterial('sand','DARM_SAND',.391,clay_fraction=.01,dry_endpoint_head_m=-1e5,liquid_viscosity=viscosity,stefan=stefan)
    g=H.HydroGrid([.02,.02],[.02],[0.,.02],np.full((1,2),'sand',object),{'sand':material},np.array([[.008,.02]]),gravity=False)
    T=np.array([[70.,40.]]);g.temperature=T.copy();u=g.u.copy();mass=g.water_content(g.theta,T);v=g._vapour_rhs(g.theta,T)
    _,J,_=g._newton_system(u,T,mass,v,0.,3600.);finite=np.zeros((2,2))
    for j in range(2):
        eps=max(abs(u.ravel()[j])*1e-5,1e-5);a=u.copy();b=u.copy();a.ravel()[j]+=eps;b.ravel()[j]-=eps
        finite[:,j]=(g._newton_system(a,T,mass,v,0.,3600.,False)[0]-g._newton_system(b,T,mass,v,0.,3600.,False)[0])/(2*eps)
    assert np.linalg.norm(J.toarray()-finite)/np.linalg.norm(finite)<1e-7
    before=g.total_water_m3_per_m();g.step(30.,T,30/3600)
    assert abs(g.total_water_m3_per_m()-before)<1e-12

@pytest.mark.parametrize('gain',[0.,1.,7.])
def test_thermal_liquid_cross_flux_jacobian_boundaries_and_conservation(gain):
    m=H.HydraulicMaterial('sand','DARM_SAND',.391,dry_endpoint_head_m=-1e5)
    g=H.HydroGrid([.02,.02],[.02],[0.,.02],np.full((1,2),'sand',object),{'sand':m},np.array([[.02,.03]]),gravity=False,vapour=False,thermal_liquid_gain=gain)
    class Head:
        def __call__(self,y,t):return np.full_like(y,-12.)
        def temperature(self,y,t):return np.full_like(y,65.)
    g.bnd['left']=('head',Head())
    T=np.array([[70.,40.]]);g.temperature=T.copy();u=g.u.copy();mass=g.water_content(g.theta,T);v=g._vapour_rhs(g.theta,T)
    _,J,_=g._newton_system(u,T,mass,v,0.,3600.);finite=np.zeros((2,2))
    for j in range(2):
        eps=max(abs(u.ravel()[j])*1e-5,1e-5);a=u.copy();b=u.copy();a.ravel()[j]+=eps;b.ravel()[j]-=eps
        finite[:,j]=(g._newton_system(a,T,mass,v,0.,3600.,False)[0]-g._newton_system(b,T,mass,v,0.,3600.,False)[0])/(2*eps)
    assert np.linalg.norm(J.toarray()-finite)/np.linalg.norm(finite)<1e-7
    g.bnd['left']=('closed',);before=g.total_water_m3_per_m();g.step(30.,T,30/3600)
    assert abs(g.total_water_m3_per_m()-before)<1e-12
    fa,fb=g._liquid_factors(np.array([70.]),np.array([40.]),np.ones(1),np.ones(1))
    h=-10.;assert np.sign((fb-fa)*h)==(-1 if gain else 0) # hot cell loses water


def test_issue_field_is_t0_only_and_exactly_identified(tmp_path):
    from soilsens.tests.test_conductivity_convention import model
    from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint,file_sha
    from soilsens.src.physics.initialization import import_issue_field
    source=model();source.initialise(0.);path=tmp_path/'issue.npz';save_checkpoint(source,path)
    target=model('conductive_reference');target.initialise(0.)
    imported=import_issue_field(target,path,file_sha(path));assert imported['source_time_h']==0.
    np.testing.assert_array_equal(source.th.T,target.th.T);np.testing.assert_array_equal(source.hy.theta,target.hy.theta)
    with pytest.raises(ValueError,match='SHA256'):import_issue_field(target,path,'bad')
    source.step(100.,.125);save_checkpoint(source,path)
    with pytest.raises(ValueError,match='t=0'):import_issue_field(target,path,file_sha(path))

def test_corrections_reach_assessment_materials_surface_and_metadata():
    from unittest.mock import patch
    from soilsens.src.physics.environment import Environment
    from soilsens.src.physics import coupled as C
    from soilsens.src.assessment import coupled_service as service
    times=np.arange(-96.,73.);env=Environment(times,np.full((5,len(times)),20.),np.full((5,len(times)),.10),np.zeros(len(times)),'persistence')
    opts=dict(vapour_model='cass_saito',clay_fraction=.01,conductivity_convention='conductive_reference',thermal_liquid_gain=7.,dry_endpoint_head_m=-1e5,liquid_viscosity=True,stefan=True,use_surface=True,balanced=False,backfill_material='sand_bed',arrangement='single_direct',h_fine_m=.004)
    with patch.object(C,'warm_up',return_value=(object(),[])),patch.object(C,'peak_for',return_value=(20.,[])):
        result=service.assess_coupled('test','2020-01-01','persistence',env_override=env,search=False,save=False,**opts)
    assert result['status']=='ok',result
    assert result['active_physical_options']['thermal_liquid_gain']==7.
    for material in result['hydraulic_assumptions'].values():
        assert 'thermal_enhancement' in material and 'liquid_viscosity' in material and 'stefan' in material
    cfg,hmap=service.build_case(env,backfill_material='sand_bed',arrangement='single_direct',h_fine_m=.004)
    args={k:v for k,v in opts.items() if k not in ['backfill_material','arrangement','h_fine_m']}
    m,_,surface=service.make_model(env,cfg,hmap,**args);m.initialise(0.)
    assert m.hy.bnd['top'][1].__self__ is surface
    m.step(300.,.125)
    assert m.last_diagnostics['mass_residual']<1e-8
    assert abs(m.last_diagnostics['energy_residual_J_per_m'])<1e-3

def test_reference_evaporation_units_and_time_varying_surface_demand():
    from soilsens.src.physics.surface import hargreaves_reference_mm_day,SurfaceWater
    assert float(hargreaves_reference_mm_day(20.,10.,30.,30.))==pytest.approx(4.7590037991,rel=1e-7)
    material=H.HydraulicMaterial('sand','DARM_SAND',.391)
    sf=SurfaceWater([0.,1.],[0.,0.],material,lambda:.3,e_pot_mm_h=[0.,.2])
    assert sf.exchange(0.)[1]==0.
    assert sf.exchange(.5)[1]==pytest.approx(.1/1000/3600)
    with pytest.raises(ValueError):SurfaceWater([0.,1.],[0.,0.],material,lambda:.3,e_pot_mm_h=[.1])
    with pytest.raises(ValueError):hargreaves_reference_mm_day(20.,30.,10.,30.)


def test_assessment_gap_policy_is_explicit_and_counted():
    from soilsens.src.physics.environment import Environment
    from soilsens.src.assessment import coupled_service as service
    from soilsens.src.physics.coupled import DryRangeUnsupported
    t=np.arange(-96.,73.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.10),np.zeros(len(t)),'persistence')
    cfg,mapping=service.build_case(env,backfill_material='sand_bed',arrangement='single_direct',h_fine_m=.004)
    cfg['local_state']['backfill']['theta']['value']=.018
    with pytest.raises(ValueError,match='gap'):service.make_model(env,cfg,mapping,backfill_init='scenario',balanced=False,dry_endpoint_head_m=-1e5)
    model,_,_=service.make_model(env,cfg,mapping,backfill_init='scenario',balanced=False,dry_endpoint_head_m=-1e5,measured_gap_policy='interpolate_labelled')
    model.initialise(0.);model.step(0.,1/3600)
    assert model.last_diagnostics['thermal_interpolated_gap_cell_seconds']>0
    assert model.last_diagnostics['mass_residual']<1e-8
    assert cfg['materials']['sand_bed']['conductivity']['gap_policy']=='error' # caller config remains owned
