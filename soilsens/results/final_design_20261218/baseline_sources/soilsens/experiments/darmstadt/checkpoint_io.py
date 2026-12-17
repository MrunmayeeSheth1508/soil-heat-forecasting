"""Checked, atomic checkpoints for conservative Darmstadt diagnostics.

Legacy accepted-state files need an externally recorded SHA and an explicit
opt-in; their missing settings/diagnostics are never invented by this module.
"""
from pathlib import Path
import hashlib,json,os,sys
import numpy as np

def _json(value):
    return json.dumps(value,sort_keys=True,allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else x.tolist() if isinstance(x,np.ndarray) else str(x))

def _sha_bytes(value):return hashlib.sha256(value).hexdigest()
def file_sha(path):return _sha_bytes(Path(path).read_bytes())
def _array_sha(value):
    value=np.ascontiguousarray(value)
    return _sha_bytes(str(value.shape).encode()+value.dtype.str.encode()+value.tobytes())

def signatures(model):
    result=dict(config=_sha_bytes(_json(model.cfg).encode()),
                grid={k:_array_sha(v) for k,v in dict(dx=model.g.dx,dy=model.g.dy,y_edges=model.g.ye,active=model.hy.active).items()},
                materials={name:dict(type=type(m).__module__+'.'+type(m).__qualname__,theta=_array_sha(m.th_tab),head=_array_sha(m.psi_tab),K=_array_sha(m.K_tab),beta=m.beta,tortuosity=m.tortuosity,clay=getattr(m,'clay_fraction',None)) for name,m in model.hmat.items()},
                water_options={key:bool(getattr(model.hy,key)) for key in ['vapour','vapour_storage','gravity','thermal_liquid']})

    for name,material in model.hmat.items():
        if getattr(material,"stefan",False) or getattr(material,"liquid_viscosity",False):
            result['materials'][name]['transport_options']={key:getattr(material,key) for key in ['stefan','liquid_viscosity','pressure_Pa','mobility_reference_C']}
    if getattr(model,"physical_options",{}):result["physical_options"]=model.physical_options
    return result

def save_checkpoint(model,path,*,context=None,accumulators=None):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    snapshot=model.snapshot()
    metadata=dict(format_version=1,transaction_contract=getattr(sys.modules[type(model).__module__],"TRANSACTION_CONTRACT_VERSION","known_retryable_only_v1"),formulation=getattr(sys.modules[type(model).__module__],'FORMULATION_VERSION',None),signatures=signatures(model),context=context or {},accumulators=accumulators or {},diagnostics=snapshot.diagnostics,surface_state=snapshot.surface_state)
    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('wb') as stream:
        np.savez_compressed(stream,T=snapshot.T,theta=snapshot.theta,u=snapshot.u,t_h=snapshot.t_h,water_in=snapshot.water_in,
                            balance=model.hy.balance,balanced=model.hy.balanced,metadata_json=np.asarray(_json(metadata)))
        stream.flush();os.fsync(stream.fileno())
    os.replace(tmp,path)
    return dict(path=str(path),sha256=file_sha(path),t_h=model.t_h)

def restore_checkpoint(model,path,*,expected_sha=None,allow_legacy=False):
    path=Path(path)
    if expected_sha is not None and file_sha(path)!=expected_sha:raise ValueError('Checkpoint SHA256 mismatch')
    with np.load(path,allow_pickle=False) as archive:
        data={k:archive[k].copy() for k in archive.files}
    for key in ['T','theta','u','t_h','water_in']:
        if key not in data:raise ValueError('Missing checkpoint field '+key)
        if not np.isfinite(data[key]).all():raise ValueError('Nonfinite checkpoint field '+key)
    if data['T'].shape!=(model.th.Ntot,) or data['theta'].shape!=model.hy.theta.shape or data['u'].shape!=model.hy.u.shape:
        raise ValueError('Checkpoint grid/state shape mismatch')
    metadata=json.loads(str(data['metadata_json'].item())) if 'metadata_json' in data else None
    if metadata is None:
        if not allow_legacy or expected_sha is None:raise ValueError('Legacy checkpoint needs explicit opt-in and recorded SHA256')
        if model.surface is not None:raise ValueError('Legacy checkpoint has no surface-accounting state')
    else:
        if metadata.get('format_version')!=1:raise ValueError('Unsupported checkpoint format')
        if metadata['signatures']!=signatures(model):raise ValueError('Checkpoint physical configuration/material mismatch')
        current=getattr(sys.modules[type(model).__module__],'FORMULATION_VERSION',None)
        if metadata.get('formulation')!=current:raise ValueError('Checkpoint formulation mismatch; verify migration explicitly')
    active=model.hy.active
    if np.max(abs(model.hy.theta_of_psi(data['u'])[active]-data['theta'][active]))>2e-10:
        raise ValueError('Checkpoint pressure/moisture inconsistency')
    if metadata is not None:
        if data['balance'].shape!=model.hy.balance.shape:raise ValueError('Checkpoint balancing-source shape mismatch')
        if not np.isfinite(data['balance']).all():raise ValueError('Nonfinite checkpoint balancing source')
    snapshot=model.snapshot();snapshot.T=data['T'];snapshot.theta=data['theta'];snapshot.u=data['u']
    snapshot.t_h=float(data['t_h']);snapshot.water_in=float(data['water_in'])
    snapshot.diagnostics={} if metadata is None else metadata.get('diagnostics',{})
    snapshot.surface_state=None if metadata is None else metadata.get('surface_state')
    original=model.snapshot();original_balance=model.hy.balance.copy();original_balanced=model.hy.balanced
    try:
        if metadata is not None:model.hy.balance=data['balance'].copy();model.hy.balanced=bool(data['balanced'])
        model.restore(snapshot);model._check_physical()
    except Exception:
        model.hy.balance=original_balance;model.hy.balanced=original_balanced;model.restore(original)
        raise
    return metadata or dict(format_version=0,legacy=True,diagnostics_scope='Unavailable for inherited segment')
