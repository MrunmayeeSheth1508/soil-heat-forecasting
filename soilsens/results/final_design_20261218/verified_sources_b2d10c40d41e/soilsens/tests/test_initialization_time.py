import numpy as np
import pytest
from soilsens.src.assessment import coupled_service as S
from soilsens.src.physics.environment import Environment


def environments():
 t=np.arange(-4.,3.);theta=np.array([.06,.08,.10,.11,.12,.12,.12])
 full=Environment(t,np.full((5,len(t)),20.),np.tile(theta,(5,1)),np.zeros(len(t)),'persistence')
 short=Environment(t[2:],full.T[:,2:].copy(),full.theta[:,2:].copy(),np.zeros(len(t)-2),'persistence')
 return full,short


def run(env,pre_h=2.):
 return S.assess_coupled('test','2020-01-01','persistence',env_override=env,
  physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',
  prior_A=250.,proposed_A=500.,search=False,save=False,dt_h=.5,pre_h=pre_h,horizon_h=2.)


def test_unused_older_buffer_cannot_change_declared_initialization():
 a,b=environments();left,right=run(a),run(b)
 assert left['status']==right['status']=='ok'
 assert abs(left['peak_C_at_proposed']-right['peak_C_at_proposed'])<1e-10
 assert left['initialization']['native_moisture_time_h']==right['initialization']['native_moisture_time_h']==-2.


def test_fractional_warmup_start_uses_interpolated_moisture(monkeypatch):
 env,_=environments();seen=[];original=S.C.warm_up
 def inspect(m,*a,**kw):
  seen.extend(m.theta0[m.kinds=='native'].tolist());return original(m,*a,**kw)
 monkeypatch.setattr(S.C,'warm_up',inspect)
 d=run(env,pre_h=1.5)
 assert d['status']=='ok' and np.allclose(seen,.105,atol=1e-14,rtol=0)
 assert d['initialization']['native_moisture_time_h']==-1.5


def test_factory_refuses_initialization_outside_supplied_environment():
 env,_=environments();cfg,hmap=S.build_case(env,arrangement='single_direct',h_fine_m=.004)
 with pytest.raises(ValueError,match='initialization time'):
  S.make_model(env,cfg,hmap,initial_time_h=-5.)



def test_unused_thermal_buffer_does_not_offset_declared_initial_state():
 full,short=environments()
 # The previous constant-temperature fixture verified moisture initialization
 # but could not detect a thermal offset inherited from an older buffer.
 full.T[:]=np.array([10.,15.,20.,22.,24.,24.,24.])[None,:]
 short.T[:]=full.T[:,2:]
 states=[]
 for e in [full,short]:
  cfg,hmap=S.build_case(e,arrangement='single_direct',h_fine_m=.004,initial_time_h=-2.,horizon_h=2.)
  assert cfg['loading']['previous']['current_A']['t_h'][0]==-2.
  assert cfg['local_state']['backfill']['T_initial_C']['value']==20.
  model,_,_=S.make_model(e,cfg,hmap,initial_time_h=-2.,balanced=False)
  model.initialise(-2.);states.append(model.th.T.copy())
 np.testing.assert_array_equal(states[0],states[1])
 a,b=run(full),run(short)
 assert a['status']==b['status']=='ok'
 assert a['peak_C_at_proposed']==b['peak_C_at_proposed']


def test_fractional_thermal_initialization_uses_declared_time():
 full,_=environments();full.T[:]=np.array([10.,15.,20.,22.,24.,24.,24.])[None,:]
 cfg,_=S.build_case(full,arrangement='single_direct',h_fine_m=.004,initial_time_h=-1.5,horizon_h=2.)
 assert cfg['local_state']['backfill']['T_initial_C']['value']==21.
 assert cfg['local_state']['native_near']['T_initial_C']['value']==21.
