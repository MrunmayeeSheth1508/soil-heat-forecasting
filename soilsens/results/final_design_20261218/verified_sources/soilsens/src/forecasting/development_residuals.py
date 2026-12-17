"""Model-matched development residual trajectories for engineering propagation.

Targets and predictions retain their paired 72-hour, five-depth dependence.
The evaluation years are never used to select uncertainty trajectories.
"""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def development_residuals(model='GRUp_V3', *, protocol='purged', root=None):
    root=Path(root) if root is not None else Path(__file__).resolve().parents[3]
    if protocol != 'purged':
        raise ValueError('Engineering residual propagation requires the explicit purged development protocol')
    base=model.split('+')[0]
    registered=None
    if base.startswith('GRUr_'):
        registry=root/'soilsens/models/verified/registry.json'
        registered=json.loads(registry.read_text())['models'][base];name=None
    elif base.startswith('GRUp_'):
        name='gru_'+base.split('_',1)[1]
    elif base.startswith('LGBMp_'):
        name='lgbm_'+base.split('_',1)[1]
    elif base=='persistence':
        name=None
    else:
        raise ValueError('Residual predictions must match a purged model or persistence')
    purged=root/'soilsens/models/cache_purged/val.npz'
    source=purged if purged.exists() else root/'soilsens/models/cache/val.npz'
    files={str(source.relative_to(root)):_sha(source)}
    with np.load(source,allow_pickle=True) as cache:
        times=pd.to_datetime(cache['time'])
        # The original target archive contains 37 boundary-crossing issues.
        # Targets are raw physical units, independent of the input scaler.
        keep=(times.year>=2016)&(times.year<=2017)&((times+pd.Timedelta(hours=72))<pd.Timestamp('2018-01-01'))
        data={key:cache[key][keep] for key in ['yT','yM','mT','mM','SM0_persist','station','time']}
    if registered is not None:
        path=root/registered['predictions']['val'].replace('\\','/')
        with np.load(path) as pred:
            pT,pM=pred['dT'],np.maximum(pred['M'],0.)
            if not np.array_equal(pred['station'],data['station']) or not np.array_equal(pred['time'],data['time']):
                raise ValueError('Registered residual station/issue alignment mismatch')
        files[str(path.relative_to(root))]=_sha(path);files[str(registry.relative_to(root))]=_sha(registry)
    elif name is not None:
        path=root/f'soilsens/results/forecast/purged/pred_{name}_val.npz'
        with np.load(path) as pred:
            pT,pM=pred['dT'],pred['M']
        files[str(path.relative_to(root))]=_sha(path)
    else:
        pT=np.zeros_like(data['yT'])
        pM=np.repeat(data['SM0_persist'][:,None,:],72,1)
    if model.endswith('+VM'):
        registry=root/'soilsens/models/verified/registry.json'
        entry=registered or json.loads(registry.read_text())['models'][base]
        if _sha(path)!=entry['moisture_blend']['prediction_sha256']:raise ValueError('Moisture-blend residual source mismatch')
        weights=np.asarray(entry['moisture_blend']['weights'])
        if weights.shape!=(3,5):raise ValueError('Invalid moisture-blend shape')
        for j,(lo,hi) in enumerate([(0,24),(24,48),(48,72)]):
            w=weights[j][None,None,:]
            pM[:,lo:hi]=np.maximum(w*pM[:,lo:hi]+(1-w)*data['SM0_persist'][:,None,:],0.)
        files[str(registry.relative_to(root))]=_sha(registry)
    if model.endswith('+PM'):
        pM=np.repeat(data['SM0_persist'][:,None,:],72,1)
    if pT.shape!=data['yT'].shape or pM.shape!=data['yM'].shape:
        raise ValueError('Purged development prediction/target alignment mismatch')
    complete=(data['mT'].all((1,2))&data['mM'].all((1,2))
              &np.isfinite(pT).all((1,2))&np.isfinite(pM).all((1,2)))
    idx=np.flatnonzero(complete)
    if not len(idx):raise ValueError('No complete joint development residual trajectories')
    rT=data['yT'][idx]-pT[idx]
    rM=data['yM'][idx]-pM[idx]
    metadata=dict(protocol=protocol,model=model,development_years=[2016,2017],
        n_target_rows=len(complete),n_complete=len(idx),removed_boundary_rows=int((~keep).sum()),
        target_source='Purged validation archive' if source==purged else 'Raw original validation targets with the identical strict 72 h end-before-2018 mask; no historical predictions used',
        source_sha256=files,first_issue=str(pd.to_datetime(data['time']).min()),
        last_issue=str(pd.to_datetime(data['time']).max()),
        draw_scope='Complete paired observed-minus-predicted temperature and moisture trajectory; empirical scenarios, not a certified safety distribution')
    if registered is not None:
        metadata['checkpoint_sha256']=registered['model_sha256'];metadata['selected_seed']=registered['seed']
        metadata['checkpoint_protocol']=registered['protocol']
    return rT,rM,idx,data,metadata
