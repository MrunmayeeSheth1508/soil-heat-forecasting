from pathlib import Path
import shutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');W=Path(__file__).parent
shutil.copy2(W/'causal_features.py',R/'soilsens/src/forecasting/causal_features.py')
shutil.copy2(W/'train_observation_masks.py',R/'soilsens/scripts/train_observation_masks.py')
p=R/'soilsens/scripts/verified_training.py';s=p.read_text()
s=s.replace("nf=len(D.feature_names(variant));device=tr[0].device", "nf=config.get('n_features',len(D.feature_names(variant)));device=tr[0].device")
s=s.replace('    torch.save(value,temporary);os.replace(temporary,path)', '    with temporary.open("wb") as stream:\n        torch.save(value,stream);stream.flush();os.fsync(stream.fileno())\n    os.replace(temporary,path)')
p.write_text(s)
o=R/'soilsens/results/framework_20261217/observation_mask_study';o.mkdir(exist_ok=True);(o/'.gitignore').write_text('*_X.npy\n')
p=R/'soilsens/tests/test_observation_masks.py';p.write_text('''import copy
import numpy as np
import pandas as pd
from soilsens.src.forecasting import data as D,causal_features as F,train as T
import pickle


def make():
 st=D.load_arrays('AL_Fairhope_3_NE');sc=pickle.load(open(T.CACHE_PURGED/'scaler.pkl','rb'));i=st.index.get_loc(pd.Timestamp('2019-07-15 08:00'))
 st=copy.deepcopy(st);st.ST[i-3,0]=np.nan;st.SM[i-3,0]=np.nan;st.CTX[i-2,0]=np.nan;st.P[i-1]=np.nan
 return st,sc,np.array([i])


def test_original_masks_distinguish_filled_values_and_prefixes_remain_nested():
 st,sc,ii=make();x=F.build(st,ii,sc,'V4')['X'];names=F.feature_names('V4')
 assert x[0,-4,names.index('STmask5')]==0
 assert x[0,-4,names.index('SMmask5')]==0
 assert x[0,-3,names.index('Tair_C_mask')]==0
 assert x[0,-3,names.index('Tair_C_age')]>0
 assert x[0,-2,names.index('P_age')]>0
 for variant in ['V1','V2','V3']:
  expected=F.build(st,ii,sc,variant)['X']
  np.testing.assert_array_equal(expected,x[:,:,:len(F.feature_names(variant))])
 assert x.dtype==np.float32 and np.isfinite(x).all()


def test_corrected_feature_masks_ages_are_causal_and_moisture_ablation_is_strict():
 st,sc,ii=make();other=copy.deepcopy(st);i=ii[0]
 other.ST[i+1:]=99;other.SM[i+1:]=.9;other.CTX[i+1:]=999;other.P[i+1:]=500
 np.testing.assert_array_equal(F.build(st,ii,sc,'V4')['X'],F.build(other,ii,sc,'V4')['X'])
 other.SM[:]=.34
 for variant in ['V1','V2']:
  np.testing.assert_array_equal(F.build(st,ii,sc,variant)['X'],F.build(other,ii,sc,variant)['X'])
''')
print('Installed isolated original-mask/age feature protocol; frozen engineering inputs unchanged')
