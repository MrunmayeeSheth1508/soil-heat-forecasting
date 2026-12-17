"""Verification of opt-in dry support and physical-volume convergence."""
import sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import RadialWaterGrid,H,R
from soilsens.src.physics import coupled as C
import reconstruct_darmstadt as D

def test_optional_dry_tail_preserves_retained_nodes_and_extends_monotonically():
    old=H.HydraulicMaterial('sand','DARM_SAND',.391)
    new=H.HydraulicMaterial('sand','DARM_SAND',.391,dry_endpoint_head_m=-1e5)
    n=len(old.th_tab)
    np.testing.assert_array_equal(new.th_tab[-n:],old.th_tab)
    np.testing.assert_array_equal(new.psi_tab[-n:],old.psi_tab)
    np.testing.assert_array_equal(new.K_tab[-n:],old.K_tab)
    assert new.th_tab[0]==1e-8 and np.all(np.diff(new.psi_tab)>0)
    assert np.isfinite(new.C_of(new.psi_tab)).all()
    with pytest.raises(ValueError,match='drier'):
        H.HydraulicMaterial('sand','DARM_SAND',.391,dry_endpoint_head_m=-1.)

def test_dry_conductivity_is_strict_without_explicit_extension():
    mat=D.MATS['sand'];theta=1e-6
    with pytest.raises(ValueError,match='outside'):
        R.conductivity(mat,theta)
    import copy
    extended=copy.deepcopy(mat);extended['conductivity']['dry_extension']='constant_to_zero'
    low=R.measured_curve('DARM_SAND')[0][0]
    assert R.conductivity(extended,theta)==R.conductivity(mat,low)
    table=C.PropertyTables({'sand':extended})
    k,c,bad=table.evaluate('sand',np.array([theta,1e-8]));assert not bad.any() and np.all(k>0) and np.all(c>0)
    with pytest.raises(ValueError):R.conductivity(extended,-1e-5)

def test_negligible_flux_requires_physical_water_precision_not_relative_roundoff():
    material=H.HydraulicMaterial('sand','DARM_SAND',.391,beta_thermal=0.)
    g=RadialWaterGrid(np.linspace(.017,.5,484),material,.11228528,vapour=True,vapour_storage=True)
    T=np.linspace(47.,10.,g.Nx)[None,:];g.temperature=T.copy();w=g.total_water_m3_per_m()
    r=g.step(1800.,T,.5)
    assert abs(g.total_water_m3_per_m()-w)<1e-13
    assert np.max(abs(g.theta-.11228528))<1e-11
    assert r.diag['local_mass_residual_max_m3_per_m']<1e-14


def test_literature_enhancement_has_dry_and_wet_limits():
    from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial
    material=CassHydraulicMaterial('sand','DARM_SAND',.391,clay_fraction=.01)
    assert material.enhancement(0.)==1.
    assert material.enhancement(material.phi/2)>10.
    assert np.isfinite(material.D_vT(np.array([.0013,.05,.15]),np.array([20.,50.,80.]))).all()
    with pytest.raises(ValueError,match='Clay'):
        CassHydraulicMaterial('sand','DARM_SAND',.391,clay_fraction=0.)
