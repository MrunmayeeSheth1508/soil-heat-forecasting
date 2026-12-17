from pathlib import Path
import json
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/resumed_20261217'
note='''# Newly isolated rejected-step transaction defect

The late 6 mm Cass electrical footprint refusal raises `radial_thermal_solver.ConfigError`, a `ValueError`. `CoupledModel.step` restores only known hydraulic/coupling errors and RuntimeError. A ConfigError after hydraulic advancement can therefore escape while leaving liquid state advanced and time unchanged. This violates rejected-step rollback and can make the failed run's final NPZ inadmissible even though its prior accepted CSV rows are valid.

Documented before correction. Add an injected post-water failure regression for ConfigError and KeyboardInterrupt; restore the pre-step snapshot and rethrow nonretryable exceptions. Do not change the guard, tolerances, physical equations or successful arithmetic. Preserve the failed file with an explicit state-validity warning and preserve its valid periodic checkpoint. Version the transaction correction and verify successful trajectories against the archived source.
'''
(b/'TRANSACTION_GUARD_ISSUE.md').write_text(note,encoding='utf8')
p=r/'soilsens/tests/test_transaction_guards.py';p.write_text('''from pathlib import Path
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
''',encoding='utf8')
print('Transaction issue documented and regressions installed before correction.')
