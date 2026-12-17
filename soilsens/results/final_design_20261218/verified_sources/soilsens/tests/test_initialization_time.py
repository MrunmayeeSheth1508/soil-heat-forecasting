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
