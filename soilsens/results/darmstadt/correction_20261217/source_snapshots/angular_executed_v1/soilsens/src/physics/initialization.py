"""Explicit issue-time initial fields, distinct from same-physics checkpoint resume."""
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
    if meta['signatures']['config']!=current['config']:raise ValueError('Initial field configuration differs; preserve the declared issue-state configuration')
    if meta['signatures']['grid']!=current['grid']:raise ValueError('Initial field grid differs')
    old_angular=meta['signatures'].get('physical_options',{}).get('cable_angular_sectors')
    new_angular=current.get('physical_options',{}).get('cable_angular_sectors')
    if old_angular!=new_angular:raise ValueError('Initial field cable angular geometry differs')
    old=meta['signatures']['materials'];new=current['materials']
    if set(old)!=set(new):raise ValueError('Initial field material map differs')
    for name in old:
        if any(old[name][key]!=new[name][key] for key in ['theta','head']):raise ValueError('Initial field retention differs')
    if not all(np.isfinite(data[key]).all() for key in ['T','theta']):raise ValueError('Nonfinite initial field')
    if data['T'].shape!=model.th.T.shape or data['theta'].shape!=model.hy.theta.shape:raise ValueError('Initial field thermal/hydraulic state shape differs')
    model.hy._validate_theta(data['theta'],'imported issue field')
    snapshot=model.snapshot();snapshot.T=data['T'];snapshot.theta=data['theta'];snapshot.u=model.hy.psi_of_theta(snapshot.theta);snapshot.t_h=0.;snapshot.water_in=0.;snapshot.diagnostics={}
    before=model.snapshot()
    try:model.restore(snapshot);model._check_physical()
    except BaseException:model.restore(before);raise
    return dict(source=str(path),sha256=digest,source_context=meta.get('context'),source_time_h=0.,scope='Shared observation-initialized issue field; different future flux laws explicitly allowed; not identical-physics checkpoint resume',total_initial_water_m3_m=model.hy.total_water_m3_per_m())

