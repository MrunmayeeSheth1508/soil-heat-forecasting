import numpy as np
import pandas as pd
import pytest
from soilsens.src.physics.environment import Environment
from soilsens.src.assessment import coupled_service as S
from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint
from soilsens.experiments.darmstadt.resume_support import restore_prefix


def build(surface):
 t=np.arange(-96.,73.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.1),np.full(len(t),.05 if surface else 0.),'persistence')
 cfg,hmap=S.build_case(env,backfill_material='sand_bed',arrangement='single_direct',h_fine_m=.004)
 m,_,_=S.make_model(env,cfg,hmap,balanced=False,angular_sectors=8,liquid_face='integral',use_surface=surface,e_pot_mm_h=.02 if surface else 0.)
 if surface:m.surface.water_temperature_fn=lambda t:18.
 m.initialise(0.)
 return m


def rec(m):return dict(t_h=m.t_h,T_C=float(m.th.T.max()),theta=float(m.hy.mean_theta()))


@pytest.mark.parametrize('surface',[False,True])
def test_angular_integral_resume_is_identical_to_uninterrupted_run(tmp_path,surface):
 a=build(surface);rows=[rec(a)];a.step(300.,.125);rows.append(rec(a))
 path=tmp_path/'state.npz';saved=save_checkpoint(a,path)
 rows.append(dict(t_h=.25,T_C=999.,theta=.99))
 csv=tmp_path/'prefix.csv';pd.DataFrame(rows).to_csv(csv,index=False)
 a.step(350.,.125)
 b=build(surface);prefix,_,provenance=restore_prefix(b,path,saved['sha256'],csv,lambda:rec(b))
 assert len(prefix)==2 and provenance['resume_t_h']==.125
 b.step(350.,.125)
 np.testing.assert_allclose(a.th.T,b.th.T,atol=1e-11,rtol=0)
 np.testing.assert_allclose(a.hy.theta,b.hy.theta,atol=1e-13,rtol=0)
 assert a.snapshot().water_in==pytest.approx(b.snapshot().water_in,abs=1e-15)
 if surface:
  assert a.surface.snapshot()==b.surface.snapshot()
  assert b.surface.infiltrated_m>0 and b.surface.evaporated_m>0


def test_resume_rejects_prefix_inconsistent_with_saved_state(tmp_path):
 m=build(False);path=tmp_path/'state.npz';saved=save_checkpoint(m,path)
 csv=tmp_path/'prefix.csv';pd.DataFrame([dict(t_h=0.,T_C=999.,theta=.1)]).to_csv(csv,index=False)
 with pytest.raises(ValueError,match='observable mismatch'):restore_prefix(m,path,saved['sha256'],csv,lambda:rec(m))
