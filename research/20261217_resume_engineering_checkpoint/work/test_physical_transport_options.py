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
