"""Purged GRU replications with atomic epoch restart and bound data provenance.

Does not overwrite any historical checkpoint. Validation aggregates valid-target
numerators/counts across batches, rather than averaging batch ratios.
"""
from pathlib import Path
import argparse, copy, hashlib, json, os, pickle, random, sys, time
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
import numpy as np
import pandas as pd
import torch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from soilsens.src.forecasting import data as D, train as T


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def atomic_torch(value,path):
    path=Path(path);temporary=path.with_name(path.name+'.tmp')
    with temporary.open("wb") as stream:
        torch.save(value,stream);stream.flush();os.fsync(stream.fileno())
    os.replace(temporary,path)


def atomic_json(value,path):
    path=Path(path);temporary=path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(value,indent=2,default=str),encoding='utf8');os.replace(temporary,path)


def load_split(name):
    """Reuse existing cache only after explicit train/validation target purge."""
    b=dict(np.load(T.CACHE/(name+'.npz'),allow_pickle=True))
    if name in ('train','val'):
        end=pd.Timestamp('2016-01-01' if name=='train' else '2018-01-01')
        keep=pd.to_datetime(b['time'])+pd.Timedelta(hours=72)<end
        b={k:v[keep] for k,v in b.items()}
    return b


def tensor_split(b,sc,nf,device):
    yt,ym=T._norm_targets(b,sc)
    values=(b['X'][:,:,:nf],yt,ym,b['mT'],b['mM'])
    return tuple(torch.as_tensor(np.ascontiguousarray(v),dtype=torch.float32,device=device) for v in values)


def masked_totals(pt,pm,yt,ym,mt,mm):
    return torch.stack((((pt-yt).abs()*mt).sum(),mt.sum(),((pm-ym).abs()*mm).sum(),mm.sum()))


def validation(model,b,batch=512):
    model.eval();total=torch.zeros(4,dtype=torch.float64,device=b[0].device)
    with torch.no_grad():
        for i in range(0,len(b[0]),batch):
            pt,pm=model(b[0][i:i+batch]);total+=masked_totals(pt,pm,*[v[i:i+batch] for v in b[1:]]).double()
    t,c,m,d=total.cpu().tolist()
    if min(c,d)<=0:raise ValueError('Training/selection split lacks a target head')
    return t/c+m/d,t/c,m/d


def fit(variant,seed,tr,va,config,directory,stop_after=None):
    """Every completed epoch includes optimizer and RNG, for exact continuation."""
    nf=config.get('n_features',len(D.feature_names(variant)));device=tr[0].device
    torch.manual_seed(seed);np.random.seed(seed);random.seed(seed)
    if device.type=='cuda':torch.cuda.manual_seed_all(seed)
    model=T.make_model(nf,64,.1).to(device)
    opt=torch.optim.Adam(model.parameters(),lr=.002)
    history=[];best=float('inf');bad=0;best_state=None
    latest=directory/'latest.pt';signature=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()
    if latest.exists():
        ck=torch.load(latest,map_location=device,weights_only=False)
        if ck['signature']!=signature:raise ValueError('Checkpoint request/data/source mismatch; use a new directory')
        model.load_state_dict(ck['state_dict']);opt.load_state_dict(ck['optimizer'])
        history=ck['history'];best=ck['best'];bad=ck['bad'];best_state=ck['best_state']
        torch.set_rng_state(ck['torch_rng'].cpu());np.random.set_state(ck['numpy_rng']);random.setstate(ck['python_rng'])
        if device.type=='cuda':torch.cuda.set_rng_state_all([s.cpu() for s in ck['cuda_rng']])
    for epoch in range(len(history),config['epochs']):
        if bad>=config['patience']:break
        began=time.time();model.train();perm=torch.randperm(len(tr[0]));train_sum=0.
        for i in range(0,len(perm),config['batch']):
            ids=perm[i:i+config['batch']].to(device)
            pt,pm=model(tr[0][ids]);v=masked_totals(pt,pm,*[a[ids] for a in tr[1:]])
            loss=v[0]/v[1].clamp(min=1)+v[2]/v[3].clamp(min=1)
            if not torch.isfinite(loss):raise ValueError('Nonfinite training loss')
            opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.);opt.step()
            train_sum+=float(loss.detach())*len(ids)
        vl,vt,vm=validation(model,va)
        history.append(dict(epoch=epoch+1,train_loss=train_sum/len(perm),val_loss=vl,val_T=vt,val_M=vm,seconds=time.time()-began))
        if vl<best-1e-4:
            best=vl;bad=0;best_state=copy.deepcopy(model.state_dict())
        else:bad+=1
        atomic_torch(dict(signature=signature,state_dict=model.state_dict(),optimizer=opt.state_dict(),history=history,
            best=best,bad=bad,best_state=best_state,torch_rng=torch.get_rng_state(),numpy_rng=np.random.get_state(),
            python_rng=random.getstate(),cuda_rng=torch.cuda.get_rng_state_all() if device.type=='cuda' else []),latest)
        pd.DataFrame(history).to_csv(directory/'learning_curve.csv',index=False)
        print(variant,seed,history[-1],flush=True)
        if stop_after is not None and len(history)>=stop_after:return None,history
    model.load_state_dict(best_state)
    return model,history


def predict(model,b,sc,nf,device):
    model.eval();outT=[];outM=[]
    with torch.no_grad():
        for i in range(0,len(b['X']),512):
            x=torch.as_tensor(np.ascontiguousarray(b['X'][i:i+512,:,:nf]),device=device)
            t,m=model(x);outT.append(t.cpu().numpy());outM.append(m.cpu().numpy())
    return np.concatenate(outT)*sc.dT_sd[None,None,:],np.concatenate(outM)*sc.sm_sd[None,None,:]+sc.sm_mu[None,None,:]


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--variants',default='V1,V2,V3,V4')
    p.add_argument('--seeds',default='20260001,20260002,20260003');p.add_argument('--epochs',type=int,default=60)
    p.add_argument('--patience',type=int,default=8);p.add_argument('--device',default='cuda');a=p.parse_args()
    torch.set_num_threads(2);torch.backends.cudnn.deterministic=True;torch.backends.cudnn.benchmark=False
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    device=torch.device(a.device);a.out.mkdir(parents=True,exist_ok=True)
    sc=pickle.load(open(T.CACHE_PURGED/'scaler.pkl','rb'));old=pickle.load(open(T.CACHE/'scaler.pkl','rb'))
    if not all(np.array_equal(np.asarray(v),np.asarray(vars(old)[k])) for k,v in vars(sc).items()):
        raise ValueError('Cache scalers differ: rebuild features with selected scaler before training')
    sources=[Path(__file__),Path(T.__file__),Path(D.__file__),T.CACHE_PURGED/'scaler.pkl',T.CACHE/'train.npz',T.CACHE/'val.npz']
    identity={str(p.relative_to(ROOT)):sha(p) for p in sources}
    base=dict(protocol='purged_replicated_v2',epochs=a.epochs,patience=a.patience,batch=256,hidden=64,dropout=.1,lr=.002,
        loss='equal standardized head L1; exact valid-count validation aggregation',source_sha256=identity,
        selection='2016-2017 validation only; no final development refit claimed',device=str(device),torch=torch.__version__,
        target='dT and absolute volumetric moisture; linear heads; raw and nonnegative delivered scores reported separately',
        historical_compatibility='same causal feature/target definitions and strict purge as saved purged models; all original models retained')
    atomic_json(base,a.out/'protocol.json');shutil_copy=__import__('shutil').copy2
    for f in sources[:3]:shutil_copy(f,a.out/f.name)
    train=load_split('train');val=load_split('val')
    atomic_json({k:dict(n=len(b['idx']),first=str(b['time'].min()),last=str(b['time'].max()),stations=sorted(set(b['station']))) for k,b in [('train',train),('val',val)]},a.out/'split_manifest.json')
    for variant in a.variants.split(','):
        nf=len(D.feature_names(variant));tr=tensor_split(train,sc,nf,device);va=tensor_split(val,sc,nf,device)
        for seed in map(int,a.seeds.split(',')):
            directory=a.out/f'{variant}_s{seed}';directory.mkdir(exist_ok=True)
            if (directory/'COMPLETED.json').exists():print('SKIP_COMPLETED',directory.name,flush=True);continue
            config=dict(base,variant=variant,seed=seed,features=D.feature_names(variant))
            atomic_json(config,directory/'request.json')
            model,hist=fit(variant,seed,tr,va,config,directory)
            checkpoint=dict(state_dict={k:v.cpu() for k,v in model.state_dict().items()},n_feat=nf,hidden=64,variant=variant,seed=seed,
                features=D.feature_names(variant),protocol=base['protocol'],scaler_sha256=sha(T.CACHE_PURGED/'scaler.pkl'),config=config,
                best_epoch=int(np.argmin([h['val_loss'] for h in hist]))+1)
            atomic_torch(checkpoint,directory/'model.pt');model.to(device)
            for name in ['val','eval_all','eval_spell']:
                b=val if name=='val' else load_split(name)
                pt,pm=predict(model,b,sc,nf,device)
                tmp=directory/(f'pred_{name}.tmp.npz');np.savez_compressed(tmp,dT=pt.astype('float32'),M=pm.astype('float32'),station=b['station'],time=b['time'])
                os.replace(tmp,directory/f'pred_{name}.npz')
                if name!='val':del b
            atomic_json(dict(epochs=len(hist),best_epoch=checkpoint['best_epoch'],best_val_loss=min(h['val_loss'] for h in hist),model_sha256=sha(directory/'model.pt')),
                        directory/'COMPLETED.json')
            del model;torch.cuda.empty_cache() if device.type=='cuda' else None
        del tr,va


if __name__=='__main__':main()
