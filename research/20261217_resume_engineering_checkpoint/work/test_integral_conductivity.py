from pathlib import Path
import sys
import numpy as np
import pytest
from scipy.integrate import quad
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import hydro as H
from soilsens.src.physics.integral_conductivity import IntegralMobility


@pytest.mark.parametrize('heads',[(-20.,-.3),(-10000.,-.8),(-.5,-.5)])
def test_integral_mobility_matches_independent_darcian_integral_and_derivatives(heads):
    m=H.HydraulicMaterial('sand','DARM_SAND',.391,dry_endpoint_head_m=-1e5);i=IntegralMobility(m);a,b=heads
    value,da,db=i.mean(np.array([a]),np.array([b]));K=lambda h:float(m.K_of(m.theta_of(h)))
    if a==b:assert value[0]==pytest.approx(K(a));return
    nodes=m.psi_tab[(m.psi_tab>a)&(m.psi_tab<b)]
    integral=quad(K,a,b,points=nodes,epsabs=1e-16,epsrel=1e-9,limit=1000)[0]
    assert value[0]*(b-a)==pytest.approx(integral,rel=1e-7,abs=1e-18)
    for endpoint,derivative in [(0,da),(1,db)]:
        eps=max(abs(heads[endpoint])*1e-5,1e-6);hi=list(heads);lo=list(heads);hi[endpoint]+=eps;lo[endpoint]-=eps
        finite=(i.mean(np.array([hi[0]]),np.array([hi[1]]))[0]-i.mean(np.array([lo[0]]),np.array([lo[1]]))[0])/(2*eps)
        np.testing.assert_allclose(derivative,finite,rtol=1e-5,atol=1e-18)
