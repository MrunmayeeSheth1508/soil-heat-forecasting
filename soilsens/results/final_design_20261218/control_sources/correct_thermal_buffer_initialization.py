"""Use the declared warm-up start for both thermal and water initialization."""
from pathlib import Path
import json,shutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/final_design_20261218'
archive=B/'baseline_evidence/before_thermal_buffer_correction';archive.mkdir(exist_ok=True)
for name in ['CURRENT_VERIFICATION.json','full_verification.txt','VERIFIED_SOURCE_ARCHIVE.json']:
 dest=archive/name
 if not dest.exists():shutil.copy2(B/name,dest)
p=R/'soilsens/src/assessment/coupled_service.py';s=p.read_text()
old='               x_half_m=None, depth_m=None, circuit_spacing_m=0.30, h_max_y_m=None):'
new='               x_half_m=None, depth_m=None, circuit_spacing_m=0.30, h_max_y_m=None, initial_time_h=None, horizon_h=None):'
assert old in s;s=s.replace(old,new)
needle='    depths, Tp = env.T_profile()'
replacement='''    initial_time_h=float(env.t_h[0] if initial_time_h is None else initial_time_h)
    horizon_h=float(env.t_h[-1] if horizon_h is None else horizon_h)
    if not env.t_h[0]<=initial_time_h<=0. or not 0.<horizon_h<=env.t_h[-1]:
        raise ValueError("Declared thermal initialization/assessment window is outside supplied environment")
    depths, Tp = env.T_profile()'''
assert s.count(needle)==1;s=s.replace(needle,replacement)
old='pre_h=-float(env.t_h[0]), horizon_h=float(env.t_h[-1]))';new='pre_h=-initial_time_h, horizon_h=horizon_h)';assert old in s;s=s.replace(old,new)
needle='    if h_max_y_m is not None:cfg["domain"]["cross_section"]["h_max_y_m"]=h_max_y_m'
replacement='''    # The builder's generic state uses its first profile column. A supplied
    # environment can contain an older unused buffer, so pin both local thermal
    # references to the actual declared warm-up start before model creation.
    burial=float(C.R.val(cfg["installation"]["burial"]["depth_m"]))
    temperature=float(env.T_at(burial,initial_time_h))
    for key in ("backfill","native_near"):
        cfg["local_state"][key]["T_initial_C"].update(value=temperature,source="Background at declared warm-up start t="+str(initial_time_h)+" h")
'''+needle
assert needle in s;s=s.replace(needle,replacement)
old='T_limit_C=T_limit_C, **case_kw)';new='T_limit_C=T_limit_C, initial_time_h=-float(pre_h), horizon_h=float(horizon_h), **case_kw)';assert old in s;s=s.replace(old,new)
old='thermal_start_h=-float(pre_h),native_mode=';new='thermal_start_h=-float(pre_h),thermal_reference_time_h=-float(pre_h),native_mode=';assert old in s;s=s.replace(old,new);p.write_text(s)
p=R/'soilsens/tests/test_initialization_time.py';s=p.read_text();s+=r'''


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
''';p.write_text(s)
print('DECLARED_START_THERMAL_STATE_CORRECTED')
