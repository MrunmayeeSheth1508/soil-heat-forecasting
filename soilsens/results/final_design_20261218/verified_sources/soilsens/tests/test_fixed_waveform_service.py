from pathlib import Path
import numpy as np
import pytest
from soilsens.src.assessment import coupled_service as S
from soilsens.src.physics.environment import Environment
from soilsens.experiments.coupled.framework_service import service
from soilsens.experiments.coupled.run_matched import load_shape


def env():
 t=np.arange(-2.,3.)
 return Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.1),np.zeros(len(t)),'persistence')


def assess(module=S,**kw):
 return module.assess_coupled('test','2020-01-01','persistence',env_override=env(),
  search=False,save=False,pre_h=2.,horizon_h=2.,dt_h=.5,
  physics_profile='sand_study_angular_integral_v1',arrangement='single_direct',prior_A=100.,**kw)


def shape():
 return load_shape(dict(t_h=[0.,.35,1.15,2.],values_A=[100.,600.,100.,100.],interpolation='hold'))


def test_fixed_waveform_reaches_solver_with_exact_events_and_changes_temperature(monkeypatch):
 original=S.C.peak_for;applied=[];trajectories=[]
 def inspect(model,snap,current,*args,**kw):
  result=original(model,snap,current,*args,**kw)
  applied.append(([current(t) for t in [.1,.5,1.5]],getattr(current,'events_h',[])))
  trajectories.append(result[1]);return result
 monkeypatch.setattr(S.C,'peak_for',inspect)
 base=assess(proposed_A=100.);variable=assess(shape_fn=shape())
 assert base['status']==variable['status']=='ok'
 assert applied[1]==([100.,600.,100.],[0.,.35,1.15,2.])
 times=np.array([r['t_h'] for r in trajectories[1]])
 assert np.any(abs(times-.35)<1e-12) and np.any(abs(times-1.15)<1e-12) and times[-1]==2.
 assert variable['peak_C_at_proposed']>base['peak_C_at_proposed']+.1


def test_fixed_waveform_checkpoint_resumes_without_reintegrating(tmp_path,monkeypatch):
 first=assess(shape_fn=shape(),search_checkpoint_dir=tmp_path)
 assert first['status']=='ok'
 def no_steps(*a,**kw):raise AssertionError('Completed waveform was integrated again')
 monkeypatch.setattr(S.C.CoupledModel,'run',no_steps)
 second=assess(shape_fn=shape(),search_checkpoint_dir=tmp_path)
 assert second['status']=='ok' and second['peak_C_at_proposed']==first['peak_C_at_proposed']
 assert second['search_checkpoint_reused'] and all(r['complete'] for r in second['search_checkpoint_reused'])
 changed=load_shape(dict(t_h=[0.,1.,2.],values_A=[100.,300.,100.]))
 refused=assess(shape_fn=changed,search_checkpoint_dir=tmp_path)
 assert refused['status']=='unsupported_or_failed' and 'identity mismatch' in refused['error']


def test_ambiguous_constant_and_waveform_are_refused():
 result=assess(proposed_A=500.,shape_fn=shape())
 assert result['status']=='unsupported_or_failed' and 'omit proposed_A' in result['error']


def test_frozen_constant_service_preserves_bound_journal_and_numerical_result(tmp_path):
 # Historical service journals must not be rebound to changed production dependencies.
 import json,hashlib
 from soilsens.experiments.coupled.framework_service import ROOT,SNAPSHOT
 pinned=json.loads((SNAPSHOT/'manifest.json').read_text())['files_sha256']
 changed=[p for p,h in pinned.items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
 if changed:
  with pytest.raises(ValueError,match='Frozen framework dependency changed'):service()
  return
 frozen=service();first=assess(frozen,proposed_A=100.,search_checkpoint_dir=tmp_path)
 resumed=assess(service(),proposed_A=100.,search_checkpoint_dir=tmp_path)
 current=assess(proposed_A=100.)
 assert first['status']==resumed['status']==current['status']=='ok'
 assert abs(first['peak_C_at_proposed']-current['peak_C_at_proposed'])<1e-12
 assert resumed['peak_C_at_proposed']==first['peak_C_at_proposed']
 assert frozen._LOADED_ASSESSMENT_SOURCE_SHA256=='c12b24688cbb42e67282751b4f8bdda89f834bdbf107fc57eb6eb959eb71c1d6'
 assert current['assessment_source_sha256']!=first['assessment_source_sha256']
 assert current['physics_source_sha256']==first['physics_source_sha256']
