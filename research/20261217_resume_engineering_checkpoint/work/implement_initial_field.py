from pathlib import Path
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
text='''"""Explicit issue-time initial fields, distinct from same-physics checkpoint resume."""
from pathlib import Path
import hashlib,json
import numpy as np

def import_issue_field(model,path,expected_sha256):
    """Transfer T/theta at t=0 across tested flux laws without future observations.

    A shared initial field is an initial-state assumption/assimilation product,
    not a continuation with identical coefficients. Grid and retention must agree.
    Flux law changes are reported and may alter subsequent dynamics, never state
    mass/enthalpy by clipping. The source must be explicitly identified by SHA.
    """
    from soilsens.experiments.darmstadt.checkpoint_io import signatures
    path=Path(path);digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=expected_sha256:raise ValueError('Initial field SHA256 mismatch')
    with np.load(path,allow_pickle=False) as archive:data={k:archive[k].copy() for k in archive.files}
    if abs(float(data['t_h']))>1e-9:raise ValueError('Only issue-time fields at t=0 can initialize predictions')
    meta=json.loads(str(data['metadata_json'].item()));current=signatures(model)
    if meta['signatures']['grid']!=current['grid']:raise ValueError('Initial field grid differs')
    old=meta['signatures']['materials'];new=current['materials']
    if set(old)!=set(new):raise ValueError('Initial field material map differs')
    for name in old:
        if any(old[name][key]!=new[name][key] for key in ['theta','head']):raise ValueError('Initial field retention differs')
    if not all(np.isfinite(data[key]).all() for key in ['T','theta']):raise ValueError('Nonfinite initial field')
    model.hy._validate_theta(data['theta'],'imported issue field')
    snapshot=model.snapshot();snapshot.T=data['T'];snapshot.theta=data['theta'];snapshot.u=model.hy.psi_of_theta(snapshot.theta);snapshot.t_h=0.;snapshot.water_in=0.;snapshot.diagnostics={}
    before=model.snapshot()
    try:model.restore(snapshot);model._check_physical()
    except BaseException:model.restore(before);raise
    return dict(source=str(path),sha256=digest,source_context=meta.get('context'),source_time_h=0.,scope='Shared observation-initialized issue field; different future flux laws explicitly allowed; not identical-physics checkpoint resume',total_initial_water_m3_m=model.hy.total_water_m3_per_m())
'''
(r/'soilsens/src/physics/initialization.py').write_text(text,encoding='utf8')
p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';s=p.read_text(encoding='utf8').replace("p.add_argument('--root',", "p.add_argument('--initial-field',type=Path);p.add_argument('--initial-sha');p.add_argument('--initial-offset',type=float,default=0.);p.add_argument('--root',")
s=s.replace("    if conditioned:\n        mask=", "    if conditioned and a.initial_field is None:\n        mask=")
s=s.replace('    model.initialise(-a.warm)\n    while', '    model.initialise(0. if a.initial_field else -a.warm)\n    while')
s=s.replace("    if conditioned:\n        model.th.fixed=original;", "    if conditioned and a.initial_field is None:\n        model.th.fixed=original;")
s=s.replace("    return model,probe", """    if a.initial_field:
        if not a.initial_sha:raise ValueError('An initial-field source SHA is required')
        from soilsens.src.physics.initialization import import_issue_field
        model.initial_field_provenance=import_issue_field(model,a.initial_field,a.initial_sha)
    return model,probe""")
s=s.replace('    m,probe=build()\n    if conditioned:', '    m,probe=build(a.initial_offset if a.initial_field else 0.)\n    if conditioned and a.initial_field is None:')
s=s.replace("initial_state_conditioning=conditioned,", "initial_state_conditioning=conditioned,initial_field_provenance=getattr(m,'initial_field_provenance',None) if m is not None else None,")
p.write_text(s,encoding='utf8');compile(s,str(p),'exec');print('Implemented guarded issue-only field initialization distinct from checkpoint continuation.')
