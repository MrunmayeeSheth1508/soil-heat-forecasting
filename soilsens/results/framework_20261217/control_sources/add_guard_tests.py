from pathlib import Path
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
p=R/'soilsens/tests/test_framework_contracts.py'
with p.open('a') as f:f.write('''

def test_missing_persistence_does_not_borrow_scoring_population():
    from soilsens.src.forecasting.baselines import persistence
    b=dict(yT=np.zeros((2,72,5)),SM0_persist=np.array([[np.nan]*5,[.3]*5]))
    _,m,valid=persistence(b)
    assert np.isnan(m[0]).all() and not valid[0].any()
    np.testing.assert_equal(m[1],np.full((72,5),.3,dtype=np.float32))


def test_incompatible_pierre_proxy_refused_before_current_search(monkeypatch):
    from soilsens.src.assessment import coupled_service as S
    from soilsens.src.physics.environment import Environment
    from soilsens.src.physics import coupled as C
    t=np.arange(-96.,73.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.399),np.zeros(len(t)),'observed_future')
    def unexpected(*a,**k):raise AssertionError('Current search must not run for incompatible material')
    monkeypatch.setattr(C,'find_current_limit',unexpected)
    out=S.assess_coupled('SD_Pierre_24_S','2020-08-23','observed_future',env_override=env,save=False,physics_profile='sand_study_angular_integral_v1')
    assert out['status']=='material_environment_incompatible' and 'clipped' in out['error']
    assert out.get('I_star_A') is None


def test_nested_work_limit_is_shared_and_restores_accepted_state(monkeypatch):
    from test_coupled import model
    from soilsens.src.physics import hydro as H
    m=model(balanced=False);m.initialise(0.);snap=m.snapshot();original=m.hy._newton_system;calls=[]
    def fails(*a,**k):
        calls.append(1);original(*a,**k)
        raise H.HydroConvergenceError('Manufactured difficulty')
    monkeypatch.setattr(m.hy,'_newton_system',fails)
    with pytest.raises(H.HydroWorkLimit):m.step(300.,1.,max_hydraulic_evaluations=2)
    assert len(calls)==3 and m.t_h==snap.t_h and m.hy._work_remaining is None
    np.testing.assert_array_equal(m.th.T,snap.T)
    np.testing.assert_array_equal(m.hy.theta,snap.theta)
    np.testing.assert_array_equal(m.hy.u,snap.u)
''')
p=R/'soilsens/src/assessment/physics_profiles.py';s=p.read_text().replace('transport=True,balanced=False,','transport=True,balanced=False,moisture_policy="strict",');p.write_text(s)
p=R/'soilsens/src/assessment/coupled_service.py';s=p.read_text()
s=s.replace('x_half_m=None, depth_m=None, circuit_spacing_m=0.30):','x_half_m=None, depth_m=None, circuit_spacing_m=0.30, h_max_y_m=None):')
s=s.replace('    bf_h = "fbf"','    if h_max_y_m is not None:cfg["domain"]["cross_section"]["h_max_y_m"]=h_max_y_m\n    bf_h = "fbf"')
s=s.replace('"native_proxy", "x_half_m", "depth_m", "circuit_spacing_m")}', '"native_proxy", "x_half_m", "depth_m", "circuit_spacing_m", "h_max_y_m")}')
p.write_text(s)
