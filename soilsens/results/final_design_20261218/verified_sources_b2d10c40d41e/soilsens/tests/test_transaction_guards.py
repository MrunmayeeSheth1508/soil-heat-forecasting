from pathlib import Path
import sys
import numpy as np
import pytest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
import radial_thermal_solver as R
from soilsens.src.physics import surface as SF
from test_physics_audit_regressions import model,SAND


@pytest.mark.parametrize('failure',[R.ConfigError,KeyboardInterrupt])
def test_nonretryable_exit_after_water_advance_restores_complete_state(failure):
    m=model(transport=True,vapour=False,vapour_storage=False,balanced=False);m.initialise(0.)
    sf=SF.SurfaceWater([0.,1.],[.001,.001],SAND,lambda:float(m.hy.theta[0].mean()))
    m.surface=sf;m.top_flux=sf.flux;m._set_boundaries()
    before=m.snapshot();G=[ch['G_surf'] for ch in m.th.chains];K=m.th.K.copy();advance=m._step_once
    def reject(*args,**kwargs):
        advance(*args,**kwargs)
        assert m.t_h>before.t_h and sf.infiltrated_m>0.
        raise failure('Injected nonretryable rejection after conservative advancement')
    m._step_once=reject
    with pytest.raises(failure):m.step(100.,.01)
    assert m.t_h==before.t_h and m.hy.total_boundary_inflow==before.water_in
    np.testing.assert_array_equal(m.th.T,before.T)
    np.testing.assert_array_equal(m.hy.theta,before.theta)
    np.testing.assert_array_equal(m.hy.u,before.u)
    np.testing.assert_array_equal(m.hy.temperature,m.th.T_field())
    assert sf.snapshot()==before.surface_state
    np.testing.assert_array_equal([ch['G_surf'] for ch in m.th.chains],G)
    np.testing.assert_allclose((m.th.K-K).data,0.,atol=1e-12)


def test_successful_phase_coupled_steps_match_archived_implementation():
    import importlib.util,hashlib
    from test_coupled import small_cfg,HMAP
    from soilsens.src.physics import coupled as C
    source=ROOT/'soilsens/results/darmstadt/resumed_20261217/source_snapshots/transaction_before/soilsens/src/physics/coupled.py'
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='addf1763f43fb026c32be8057ed52f8f8e2d13e189859b9b19eaa1a28e9fcec6'
    name='soilsens.src.physics._pre_transaction_reference'
    spec=importlib.util.spec_from_file_location(name,ROOT/'soilsens/src/physics/coupled.py')
    old=importlib.util.module_from_spec(spec);sys.modules[name]=old
    exec(compile(source.read_bytes(),str(spec.origin),'exec'),old.__dict__)
    first=C.CoupledModel(small_cfg(),HMAP,{'sand':SAND},balanced=False)
    second=old.CoupledModel(small_cfg(),HMAP,{'sand':SAND},balanced=False)
    first.initialise(0.);second.initialise(0.)
    for current in [0.,100.,200.]:
        first.step(current,.01);second.step(current,.01)
        np.testing.assert_array_equal(first.th.T,second.th.T)
        np.testing.assert_array_equal(first.hy.theta,second.hy.theta)
        np.testing.assert_array_equal(first.hy.u,second.hy.u)
        assert first.hy.total_boundary_inflow==second.hy.total_boundary_inflow
