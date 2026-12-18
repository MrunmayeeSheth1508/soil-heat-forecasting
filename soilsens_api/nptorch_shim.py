"""Torch-free fallback for GRUr inference (used only if PyTorch is not installed)."""
import sys, json, hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from npgru import load_pt, gru_forward

def install():
    try:
        import torch  # noqa
        return 'torch'
    except ImportError:
        pass
    from soilsens.src.forecasting import registered_models as RM
    cache = {}
    def replicated_forecast(model, b, sc):
        data = RM.entry(model)
        path = RM.ROOT / data['model_path'].replace('\\', '/')
        key = (model, data['model_sha256'])
        if key not in cache:
            if RM.digest(path) != data['model_sha256']: raise ValueError('Replicated model checksum mismatch')
            cache[key] = load_pt(path)
        ck = cache[key]
        X = np.ascontiguousarray(b['X'][:, :, :ck['n_feat']]).astype(np.float32)
        pt, pm = gru_forward(ck['state_dict'], X)
        return pt[0] * sc.dT_sd[None, :], np.maximum(pm[0] * sc.sm_sd[None, :] + sc.sm_mu[None, :], 0.)
    RM.replicated_forecast = replicated_forecast
    return 'numpy'
