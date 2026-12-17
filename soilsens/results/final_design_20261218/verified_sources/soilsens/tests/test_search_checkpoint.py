import numpy as np
import pytest
from soilsens.tests.test_resume_support import build
from soilsens.src.physics import coupled as C
from soilsens.src.assessment.search_checkpoint import SearchCheckpointStore


def test_interrupted_candidate_resumes_identically_without_adding_time_boundaries(tmp_path,monkeypatch):
 a=build(False);snap=a.snapshot()
 def current(t):return 300. if t<.17 else 350.
 current.events_h=[.17]
 expected,rows=C.peak_for(a,snap,current,.6,.125,record=True)
 target=a.snapshot()
 b=build(False);store=SearchCheckpointStore(tmp_path,{'inputs':'fixed'},interval_h=.1);store.bind(b,dict(horizon=.6))
 original=b.run
 def interrupted(*args,**kw):
  callback=kw['step_callback'];n=0
  def hook(model,records):
   nonlocal n
   callback(model,records);n+=1
   if n==3:raise RuntimeError('simulated interruption')
  kw['step_callback']=hook
  return original(*args,**kw)
 monkeypatch.setattr(b,'run',interrupted)
 with pytest.raises(RuntimeError,match='interruption'):store.peak_for(b,snap,current,.6,.125,record=True)
 c=build(False);restored=SearchCheckpointStore(tmp_path,{'inputs':'fixed'},interval_h=.1);restored.bind(c,dict(horizon=.6))
 actual,recovered=restored.peak_for(c,snap,current,.6,.125,record=True)
 assert actual==pytest.approx(expected,abs=1e-11)
 assert [x['t_h'] for x in recovered]==[x['t_h'] for x in rows]
 np.testing.assert_allclose(c.th.T,target.T,rtol=0,atol=1e-11)
 np.testing.assert_allclose(c.hy.theta,target.theta,rtol=0,atol=1e-13)
 assert restored.reused[0]['t_h']>0


def test_complete_warmup_is_reused_and_changed_inputs_refused(tmp_path,monkeypatch):
 a=build(False);store=SearchCheckpointStore(tmp_path,{'environment':'one'},interval_h=.125);store.bind(a,dict(prior_A=250.))
 state,rows=store.warm_up(a,250.,t0=-.25,dt_h=.125)
 b=build(False);other=SearchCheckpointStore(tmp_path,{'environment':'one'},interval_h=.125);other.bind(b,dict(prior_A=250.))
 def no_repeat(*a,**k):raise AssertionError('Completed warmup repeated')
 monkeypatch.setattr(b,'run',no_repeat)
 restored,r=other.warm_up(b,250.,t0=-.25,dt_h=.125)
 np.testing.assert_array_equal(state.T,restored.T)
 assert len(r)==len(rows) and other.reused[0]['complete']
 with pytest.raises(ValueError,match='identity mismatch'):
  SearchCheckpointStore(tmp_path,{'environment':'different'}).bind(b,dict(prior_A=250.))


def test_zero_start_waveforms_do_not_share_candidate_cache(tmp_path):
 a=build(False);snap=a.snapshot();store=SearchCheckpointStore(tmp_path,{'fixed':True},interval_h=.125);store.bind(a,{})
 def first(t):return 0. if t==0 else 200.
 def second(t):return 0. if t==0 else 400.
 x=store.peak_for(a,snap,first,.25,.125)
 y=store.peak_for(a,snap,second,.25,.125)
 assert y>x and len(list(tmp_path.glob('candidate_*')))==2
