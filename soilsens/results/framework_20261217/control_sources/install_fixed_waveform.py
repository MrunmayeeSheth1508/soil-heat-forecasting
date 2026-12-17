"""Preserve the live protocol, then correct the public fixed-waveform API."""
from pathlib import Path
import hashlib,json,shutil,sys
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');sys.path.insert(0,str(R));W=Path(__file__).parent
from soilsens.src.assessment import coupled_service as S
B=R/'soilsens/results/framework_20261217';archive=B/'frozen_assessment_service';archive.mkdir(exist_ok=True)
p=R/'soilsens/src/assessment/coupled_service.py';old=p.read_bytes()
assert hashlib.sha256(old).hexdigest()=='c12b24688cbb42e67282751b4f8bdda89f834bdbf107fc57eb6eb959eb71c1d6'
(archive/'coupled_service.py').write_bytes(old)
sources=[S.C.__file__,S.H.__file__,S.E.__file__,S.INS.__file__,S.SF.__file__,S.C.X2D.__file__,S.C.R.__file__,S._integral.__file__,S._angular.__file__,str(R/'soilsens/src/assessment/search_checkpoint.py'),str(R/'soilsens/src/assessment/physics_profiles.py'),str(archive/'coupled_service.py')]
manifest=dict(service_sha256=hashlib.sha256(old).hexdigest(),files_sha256={str(Path(f).relative_to(R)):hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in sources},
 scope='Exact pre-waveform service for frozen constant-load population, associated replays and already-issued ancillary requests. No journal signature is changed. Public corrected API is tested separately; all physical dependencies must still match.')
(archive/'manifest.json').write_text(json.dumps(manifest,indent=2))
shutil.copy2(W/'framework_service.py',R/'soilsens/experiments/coupled/framework_service.py')
for name in ['framework_engineering.py','finalize_population.py','additional_engineering_suite.py','engineering_transport_ablations.py','uncertainty_latest.py']:
 q=R/'soilsens/experiments/coupled'/name;text=q.read_text();oldimport='from soilsens.src.assessment import coupled_service as S'
 if text.count(oldimport)==0 and 'framework_service import service; S=service()' in text:continue
 assert text.count(oldimport)==(2 if name=='framework_engineering.py' else 1),name
 # Existing runners use one-space or four-space indentation; stay on one line.
 text=text.replace(oldimport,'from soilsens.experiments.coupled.framework_service import service; S=service()')
 (archive/('caller_before_'+name)).write_bytes(q.read_bytes());q.write_text(text)
text=old.decode().replace('\r\n','\n')
text=text.replace('    t0 = time.time()\n    profile_metadata=None', '''    """Assess constant loading or an explicit absolute-ampere waveform.

    With search=False, shape_fn is applied at its supplied ampere values;
    proposed_A must then be omitted. With search=True its multiplier is searched.
    """
    t0 = time.time()
    profile_metadata=None''')
needle='    try:\n        if env_override is not None:';assert text.count(needle)==1
text=text.replace(needle,'''    try:
        if shape_fn is not None and not search:
            if proposed_A is not None:
                raise ValueError("Fixed waveform uses absolute amperes; omit proposed_A to avoid ambiguous loading")
            if search_checkpoint_dir is not None and not getattr(shape_fn,"spec",None):
                raise ValueError("Persistent fixed waveform needs an explicit load-shape spec")
            events=np.asarray(getattr(shape_fn,"events_h",()),dtype=float)
            sample_times=np.unique(np.r_[0.,horizon_h,events[(events>=0.)&(events<=horizon_h)]])
            samples=np.asarray([shape_fn(t) for t in np.r_[sample_times,.5*(sample_times[1:]+sample_times[:-1])]],dtype=float)
            if not np.isfinite(samples).all() or np.any(samples<0.):
                raise ValueError("Fixed waveform must supply finite nonnegative current amplitudes over the horizon")
        if env_override is not None:''')
needle='store.bind(mdl,dict(kind="fixed_current",prior_A=prior_A,proposed_A=proposed_A,pre_h=pre_h,horizon_h=horizon_h,dt_h=dt_h))';assert text.count(needle)==1
text=text.replace(needle,'store.bind(mdl,dict(kind="fixed_current",prior_A=prior_A,proposed_A=proposed_A,pre_h=pre_h,horizon_h=horizon_h,dt_h=dt_h,load_shape=out["load_shape"]))')
needle='            pk,traj=execute_peak(mdl,snap,lambda t:prior_A if proposed_A is None else proposed_A,horizon_h,dt_h,record=True)';assert text.count(needle)==1
text=text.replace(needle,'''            applied_current=shape_fn if shape_fn is not None else (lambda t:prior_A if proposed_A is None else proposed_A)
            pk,traj=execute_peak(mdl,snap,applied_current,horizon_h,dt_h,record=True)''')
p.write_text(text)
print('PUBLIC_WAVEFORM_API_CORRECTED; LIVE_CONSTANT_PROTOCOL_PINNED',hashlib.sha256(p.read_bytes()).hexdigest())
