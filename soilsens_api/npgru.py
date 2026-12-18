"""Load a PyTorch .pt checkpoint without torch and run the SoilSens GRU forward pass in NumPy."""
import zipfile, pickle, numpy as np, collections, types, sys

class _Dummy:
    def __init__(self,*a,**k): self.args=a
    def __new__(cls,*a,**k): return object.__new__(cls)
    def __setstate__(self,st): self.state=st
    def __call__(self,*a,**k): return _Dummy()

class _Storage:
    def __init__(self, dtype, key): self.dtype, self.key = dtype, key
DT = {"FloatStorage": np.float32, "DoubleStorage": np.float64, "LongStorage": np.int64, "IntStorage": np.int32, "BoolStorage": np.bool_, "HalfStorage": np.float16}

def load_pt(path):
    z = zipfile.ZipFile(path); root = z.namelist()[0].split("/")[0]
    def rebuild(storage, offset, size, stride, *a):
        raw = np.frombuffer(z.read(f"{root}/data/{storage.key}"), dtype=storage.dtype)
        if not size: return raw[offset].copy()
        return np.lib.stride_tricks.as_strided(raw[offset:], shape=size, strides=[s * raw.itemsize for s in stride]).copy()
    class U(pickle.Unpickler):
        def find_class(self, mod, name):
            if mod == "torch._utils" and name.startswith("_rebuild_tensor"): return rebuild
            if mod == "torch" and name in DT: return name
            if mod == "collections" and name == "OrderedDict": return collections.OrderedDict
            if mod.startswith("torch") or mod.startswith("numpy") and name in ("dtype",):
                return _Dummy
            return super().find_class(mod, name)
        def persistent_load(self, pid):
            _, st, key, loc, n = pid
            return _Storage(DT.get(st if isinstance(st, str) else getattr(st, "__name__", "FloatStorage"), np.float32), key)
    return U(z.open(f"{root}/data.pkl")).load()

def sig(x): return 1 / (1 + np.exp(-x))

def gru_forward(sd, X):
    """X: (B, T, F). PyTorch gate order r, z, n."""
    Wi, Wh, bi, bh = sd["gru.weight_ih_l0"], sd["gru.weight_hh_l0"], sd["gru.bias_ih_l0"], sd["gru.bias_hh_l0"]
    H = Wh.shape[1]; h = np.zeros((X.shape[0], H), np.float32)
    for t in range(X.shape[1]):
        gi = X[:, t] @ Wi.T + bi; gh = h @ Wh.T + bh
        r = sig(gi[:, :H] + gh[:, :H]); z = sig(gi[:, H:2*H] + gh[:, H:2*H])
        n = np.tanh(gi[:, 2*H:] + r * gh[:, 2*H:]); h = (1 - z) * n + z * h
    pT = h @ sd["head_T.weight"].T + sd["head_T.bias"]; pM = h @ sd["head_M.weight"].T + sd["head_M.bias"]
    return pT.reshape(-1, 72, 5), pM.reshape(-1, 72, 5)
