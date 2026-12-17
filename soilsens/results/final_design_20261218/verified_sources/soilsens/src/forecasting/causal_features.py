"""Versioned original-observation masks and age features for new studies only.

Legacy checkpoints keep forecasting.data's frozen feature semantics. This
constructor preserves causal fills while distinguishing measured from filled
values, and retains nested rainfall/current-moisture/history ablations.
"""
import numpy as np
import pandas as pd
from . import data as D
PROTOCOL='original_masks_and_ages_v1'


def feature_names(variant):
 names=D.feature_names('V1')+[c+'_age' for c in D.CTX_COLS]
 if variant in ('V2','V3','V4'):names+=['P','P_mask','P_age']
 if variant in ('V3','V4'):
  names += [f'SMctx{d}' for d in D.DEPTHS_CM]+[f'SMctx_mask{d}' for d in D.DEPTHS_CM]
  names += [f'SMctx_coverage{d}' for d in D.DEPTHS_CM]+[f'SMctx_age{d}' for d in D.DEPTHS_CM]
 if variant=='V4':
  names += [f'SM{d}' for d in D.DEPTHS_CM]+[f'SMmask{d}' for d in D.DEPTHS_CM]+[f'SMage{d}' for d in D.DEPTHS_CM]
 if variant not in D.VARIANTS:raise ValueError('Unknown input variant')
 return names


def build(st,ii,sc,variant):
 legacy=D.build(st,ii,sc,'V4');old=D.feature_names('V4');new=feature_names(variant)
 times=ii[:,None]+np.arange(-167,1)[None,:];values={name:legacy['X'][:,:,k] for k,name in enumerate(old)}
 for d,depth in enumerate(D.DEPTHS_CM):values[f'STmask{depth}']=np.isfinite(st.ST[:,d])[times]
 for d,name in enumerate(D.CTX_COLS):
  values[name+'_mask']=np.isfinite(st.CTX[:,d])[times]
  values[name+'_age']=(D._age(st.CTX[:,d,None])/24.)[:,0][times]
 values['P_age']=(D._age(st.P[:,None])/24.)[:,0][times]
 coverage=pd.DataFrame(np.isfinite(st.SM).astype(float)).rolling(24,min_periods=1).sum().to_numpy()/24.
 sm_age=D._age(st.SM)/24.
 for d,depth in enumerate(D.DEPTHS_CM):
  values[f'SMmask{depth}']=np.isfinite(st.SM[:,d])[times]
  values[f'SMage{depth}']=sm_age[:,d][times]
  values[f'SMctx_coverage{depth}']=np.repeat(coverage[ii,d,None],168,axis=1)
  values[f'SMctx_age{depth}']=np.repeat(sm_age[ii,d,None],168,axis=1)
 legacy['X']=np.stack([values[name] for name in new],axis=-1).astype(np.float32)
 return legacy
