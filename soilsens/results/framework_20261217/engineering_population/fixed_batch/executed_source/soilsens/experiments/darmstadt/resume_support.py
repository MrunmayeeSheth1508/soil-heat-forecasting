"""Checked continuation of physical experiment prefixes after interruption."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
from soilsens.experiments.darmstadt.checkpoint_io import restore_checkpoint


def restore_prefix(model, state, sha256, records, record_fn):
    records=Path(records)
    frame=pd.read_csv(records)
    if 't_h' not in frame or not np.isfinite(frame.t_h).all() or np.any(np.diff(frame.t_h)<=0):
        raise ValueError('Resume prefix must have strictly increasing finite timestamps')
    metadata=restore_checkpoint(model,state,expected_sha=sha256)
    frame=frame[frame.t_h<=model.t_h+1e-9].copy()
    if frame.empty or abs(float(frame.t_h.iloc[-1])-model.t_h)>1e-9:
        raise ValueError('Resume CSV does not contain the accepted checkpoint time')
    actual=record_fn()
    for key,value in actual.items():
        if key in frame and not np.isclose(float(frame.iloc[-1][key]),value,rtol=1e-10,atol=1e-9):
            raise ValueError('Resume record/state observable mismatch: '+key)
    provenance=dict(state=str(state),sha256=sha256,records=str(records),
        records_sha256=hashlib.sha256(records.read_bytes()).hexdigest(),resume_t_h=model.t_h,
        prefix_rows=len(frame),prefix_diagnostics_scope='Inherited prefix; only checkpoint diagnostics and explicitly saved accumulators available',
        original_source_context=metadata.get('context',{}))
    return frame.to_dict('records'),metadata,provenance
