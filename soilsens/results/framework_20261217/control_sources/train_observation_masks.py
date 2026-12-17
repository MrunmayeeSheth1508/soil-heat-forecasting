"""Correct V4 missingness semantics in an isolated, resumable model family."""
from pathlib import Path
import os,sys,json,pickle,gc
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R))
from soilsens.src.forecasting import train as T,data as D,causal_features as F
from soilsens.scripts import verified_training as V
import torch
O=R/'soilsens/results/framework_20261217/observation_mask_study'


def split(name,sc):
 with np.load(T.CACHE/(name+'.npz'),allow_pickle=True) as archive:
  b={k:archive[k] for k in ['yT','yM','mT','mM','station','time','idx','SM0_persist']}
 if name in ('train','val'):
  before=pd.Timestamp('2016-01-01' if name=='train' else '2018-01-01');keep=pd.to_datetime(b['time'])+pd.Timedelta(hours=72)<before
  b={k:v[keep] for k,v in b.items()}
 path=O/(name+'_X.npy');nfeatures=len(F.feature_names('V4'))
 identity=dict(features_sha256=V.sha(Path(F.__file__)),scaler_sha256=V.sha(T.CACHE_PURGED/'scaler.pkl'),
  targets_sha256=V.sha(T.CACHE/(name+'.npz')),raw_archive_manifest_sha256=V.sha(O.parent/'audit/archive_file_manifest.csv'))
 if not path.exists() or not path.with_suffix('.done').exists():
  x=np.lib.format.open_memmap(path,mode='w+',dtype='float32',shape=(len(b['idx']),168,nfeatures))
  for station in np.unique(b['station']):
   use=np.flatnonzero(b['station']==station);st=D.load_arrays(str(station));ii=st.index.get_indexer(pd.to_datetime(b['time'][use]))
   if np.any(ii<0):raise ValueError('Issue identity missing from source station')
   x[use]=F.build(st,ii,sc,'V4')['X']
  x.flush();del x;path.with_suffix('.done').write_text(json.dumps(identity,sort_keys=True))
 if json.loads(path.with_suffix('.done').read_text())!=identity:raise ValueError('Feature cache/source mismatch')
 b['X']=np.load(path,mmap_mode='r');return b


def main():
 O.mkdir(exist_ok=True);torch.set_num_threads(2);torch.backends.cudnn.deterministic=True;torch.backends.cudnn.benchmark=False
 sc=pickle.load(open(T.CACHE_PURGED/'scaler.pkl','rb'));a=split('train',sc);b=split('val',sc)
 protocol=dict(name=F.PROTOCOL,selection='Purged2016-2017 validation only. Same architecture/loss/training bounds as earlier replicated study. No evaluation-set selection.',
  differences='Original hourly masks replace filled-validity masks; add past-only context/rain/moisture ages and current24h moisture coverage. Static descriptors remain excluded; all historical checkpoints unchanged.',
  source_sha256={str(p.relative_to(R)):V.sha(p) for p in [Path(F.__file__),Path(__file__),Path(V.__file__)]})
 V.atomic_json(protocol,O/'protocol.json');results=[]
 for variant in ['V1','V2','V3','V4']:
  nf=len(F.feature_names(variant));tr=V.tensor_split(a,sc,nf,'cuda');va=V.tensor_split(b,sc,nf,'cuda');candidates=[]
  for seed in [20260001,20260002,20260003]:
   folder=O/f'{variant}_s{seed}';folder.mkdir(exist_ok=True)
   if (folder/'COMPLETED.json').exists():
    receipt=json.loads((folder/'COMPLETED.json').read_text());candidates.append((receipt['selected_validation_loss'],folder));continue
   config=dict(protocol,epochs=60,patience=8,batch=256,variant=variant,seed=seed,n_features=nf,features=F.feature_names(variant))
   V.atomic_json(config,folder/'request.json');net,hist=V.fit(variant,seed,tr,va,config,folder)
   loss,vt,vm=V.validation(net,va)
   V.atomic_torch(dict(state_dict={k:v.cpu() for k,v in net.state_dict().items()},n_feat=nf,variant=variant,hidden=64,seed=seed,feature_protocol=F.PROTOCOL),folder/'model.pt')
   V.atomic_json(dict(selected_validation_loss=loss,temperature=vt,moisture=vm,epochs=len(hist),hit_epoch_cap=len(hist)==60,model_sha256=V.sha(folder/'model.pt')),folder/'COMPLETED.json')
   candidates.append((loss,folder));del net
  loss,folder=min(candidates);ck=torch.load(folder/'model.pt',map_location='cpu',weights_only=False);net=T.make_model(nf,64,.1).cuda();net.load_state_dict(ck['state_dict'])
  for name in ['val','eval_all','eval_spell']:
   test=b if name=='val' else split(name,sc);pt,pm=V.predict(net,test,sc,nf,'cuda');pm=np.maximum(pm,0)
   np.savez_compressed(O/f'{variant}_selected_{name}.npz',dT=pt,M=pm,station=test['station'],time=test['time'])
   for var,p,y,mask in [('T',pt,test['yT'],test['mT']),('M',pm,test['yM'],test['mM'])]:
    e=(p-y)[mask];results.append(dict(variant=variant,split=name,variable=var,selected_validation_loss=loss,MAE=float(abs(e).mean()),RMSE=float(np.sqrt(np.mean(e**2))),bias=float(e.mean())))
   if name!='val':del test;gc.collect()
  pd.DataFrame(results).to_csv(O/'metrics.csv',index=False);del net,tr,va;torch.cuda.empty_cache()
 V.atomic_json(dict(status='complete',scope='Isolated feature-quality correction; not automatically installed into the frozen engineering population'),O/'COMPLETED.json')


if __name__=='__main__':main()
