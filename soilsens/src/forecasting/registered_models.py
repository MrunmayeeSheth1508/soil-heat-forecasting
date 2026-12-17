"""Explicit provenance and inference for development-selected replicated models."""
from pathlib import Path
import hashlib,json
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
REGISTRY=ROOT/'soilsens/models/verified/registry.json'
_CACHE={}


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def entry(model):
    data=json.loads(REGISTRY.read_text(encoding='utf8'))
    return data['models'][model]


def manifest(model):
    base=model.split('+')[0];data=entry(base)
    return dict(model=model,protocol=data['protocol'],registry_sha256=digest(REGISTRY),
        checkpoint_sha256=data.get('model_sha256'),scaler_sha256=data.get('scaler_sha256'),
        selection=data.get('selection'),variant=data.get('variant'),seed=data.get('seed'),
        moisture_treatment='development-fitted convex blend with causal persistence, nonnegative' if model.endswith('+VM') else
            ('causal persistence' if model.endswith('+PM') else 'nonnegative linear-head output' if base.startswith('GRUr_') else 'historical linear-head output'))


def replicated_forecast(model,b,sc):
    import torch
    from .train import make_model
    data=entry(model);path=ROOT/data['model_path'];key=(model,data['model_sha256'])
    if key not in _CACHE:
        if digest(path)!=data['model_sha256']:raise ValueError('Replicated model checksum mismatch')
        scaler=ROOT/data['scaler_path']
        if digest(scaler)!=data['scaler_sha256']:raise ValueError('Replicated model scaler checksum mismatch')
        ck=torch.load(path,map_location='cpu',weights_only=False)
        net=make_model(ck['n_feat'],ck['hidden']);net.load_state_dict(ck['state_dict']);net.eval()
        _CACHE[key]=(net,ck)
    net,ck=_CACHE[key]
    with torch.no_grad():pt,pm=net(torch.from_numpy(np.ascontiguousarray(b['X'][:,:,:ck['n_feat']])))
    return pt.numpy()[0]*sc.dT_sd[None,:],np.maximum(pm.numpy()[0]*sc.sm_sd[None,:]+sc.sm_mu[None,:],0.)


def moisture_blend(model,learned,persistence):
    weights=np.asarray(entry(model)['moisture_blend']['weights'],float)
    if weights.shape!=(3,5) or np.any((weights<0)|(weights>1)):raise ValueError('Invalid registered moisture blend')
    out=np.empty_like(learned)
    for j,(lo,hi) in enumerate([(0,24),(24,48),(48,72)]):
        w=weights[j][None,:];out[lo:hi]=np.maximum(w*learned[lo:hi]+(1-w)*persistence[lo:hi],0.)
    return out
