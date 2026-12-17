"""Declarative, nonnegative electrical current waveforms for assessment."""
import copy
import hashlib
from pathlib import Path
import numpy as np
_LOADED_LOADING_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


class UnsupportedLoadShape(ValueError):
    pass


def load_shape(spec):
    """Return current in amperes; knots are exact integration events."""
    if spec is None:return None
    if not isinstance(spec,dict):raise UnsupportedLoadShape(f'No authoritative waveform is supplied for {spec!r}; provide t_h, values_A and interpolation')
    spec=copy.deepcopy(spec)
    try:times=np.asarray(spec['t_h'],float);values=np.asarray(spec['values_A'],float)
    except (KeyError,TypeError,ValueError) as error:raise UnsupportedLoadShape('Invalid explicit loading waveform') from error
    kind=spec.get('interpolation','hold')
    if times.ndim!=1 or values.ndim!=1 or len(times)!=len(values) or len(times)<2 or not np.isfinite(times).all() or not np.isfinite(values).all() or np.any(np.diff(times)<=0) or np.any(values<0) or kind not in ('hold','linear'):
        raise UnsupportedLoadShape('Invalid explicit loading waveform')
    def current(t):
        if t<times[0] or t>times[-1]:raise UnsupportedLoadShape('Load shape does not cover requested horizon')
        return float(np.interp(t,times,values)) if kind=='linear' else float(values[max(0,np.searchsorted(times,t,side='right')-1)])
    current.events_h=times.tolist();current.spec=spec;current.implementation_sha256=_LOADED_LOADING_SHA256
    return current
