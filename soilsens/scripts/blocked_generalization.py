"""Frozen chronological development folds and excluded-station replications.

All scalers are fitted inside the appropriate training years/stations. Cached
features are algebraically restandardized with original validity masks; an
independent direct-build parity check is mandatory before training.
"""
from pathlib import Path
import argparse,gc,hashlib,json,pickle,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from soilsens.scripts import verified_training as V
from soilsens.src.forecasting import data as D,train as T
from soilsens.src.data.loader import available_stations
import torch

OUT=ROOT/'soilsens/results/framework_20261217/blocked_generalization'
HELD=['AL_Fairhope_3_NE','AZ_Elgin_5_S','CA_Merced_23_WSW','NE_Lincoln_8_ENE','RI_Kingston_1_W','TX_Muleshoe_19_S']
FOLDS=[dict(name='temporal_A',train_end=2013,val_years=[2014,2014],test_years=[2015,2015],seeds=[20260001]),
       dict(name='temporal_B',train_end=2014,val_years=[2015,2015],test_years=[2016,2017],seeds=[20260001]),
       dict(name='excluded_six',train_end=2015,val_years=[2016,2017],test_years=[2018,2021],seeds=[20260001,20260002,20260003])]


def rescale(b,old,new):
    names=D.feature_names('V4');x=b['X'].copy()
    for column,name in enumerate(names):
        group=None;d=None;mask=None
        for i,depth in enumerate(D.DEPTHS_CM):
            if name==f'ST{depth}':group='st';d=i;mask=f'STmask{depth}'
            elif name==f'SMctx{depth}':group='sm';d=i;mask=f'SMctx_mask{depth}'
            elif name==f'SM{depth}':group='sm';d=i;mask=f'SMmask{depth}'
        if name in D.CTX_COLS:group='ctx';d=D.CTX_COLS.index(name);mask=name+'_mask'
        if group:
            physical=x[:,:,column]*getattr(old,group+'_sd')[d]+getattr(old,group+'_mu')[d]
            x[:,:,column]=np.where(x[:,:,names.index(mask)]>0,(physical-getattr(new,group+'_mu')[d])/getattr(new,group+'_sd')[d],0.)
        elif name=='P':x[:,:,column]*=old.p_sd/new.p_sd
    return dict(b,X=x)


def subset(b,years,end_before=None,stations=None):
    dates=pd.to_datetime(b['time']);keep=(dates.year>=years[0])&(dates.year<=years[1])
    if end_before:keep&=dates+pd.Timedelta(hours=72)<pd.Timestamp(end_before)
    if stations is not None:keep&=np.isin(b['station'],stations)
    return {k:v[keep] for k,v in b.items()}


def main():
    OUT.mkdir(exist_ok=True);torch.set_num_threads(2);torch.backends.cudnn.deterministic=True;torch.backends.cudnn.benchmark=False
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    # CUDA deterministic GRU workspace setting is established by imported V.
    manifest=dict(folds=FOLDS,heldout=HELD,variants=['V3','V4'],epochs=60,patience=8,selection='Validation only; chronological test windows never enter stopping/scaling. Geographic holdout excluded from both training and stopping.',
        scaling='Recomputed from raw training-period/station observations, cached inputs restandardized and checked against direct causal rebuilding',
        distinction='These are additional retrospective blocked evaluations. Main models remain trained2012-2015 with stopping2016-2017; no final full-development refit claimed.')
    V.atomic_json(manifest,OUT/'protocol.json')
    scalers={};stations=[]
    for name in available_stations():
        s=D.load_arrays(name);k=s.index.year<=2015
        stations.append(D.StationArrays(s.name,s.index[k],s.ST[k],s.SM[k],s.P[k],s.CTX[k]))
    for fold in FOLDS:
        names=[s for s in stations if fold['name']!='excluded_six' or s.name not in HELD]
        sc=D.Scaler.fit(names,(2012,fold['train_end']),purge_end=pd.Timestamp(f"{fold['train_end']+1}-01-01"))
        scalers[fold['name']]=sc
        folder=OUT/fold['name'];folder.mkdir(exist_ok=True);pickle.dump(sc,open(folder/'scaler.pkl','wb'))
    del stations,s;gc.collect()
    old=pickle.load(open(T.CACHE/'scaler.pkl','rb'))
    rows=[]
    for fold in FOLDS:
        folder=OUT/fold['name'];sc=scalers[fold['name']]
        names=[s for s in available_stations() if fold['name']!='excluded_six' or s not in HELD]
        # Load one archive at a time to bound host memory.
        source=V.load_split('train');tr=subset(source,[2012,fold['train_end']],f"{fold['train_end']+1}-01-01",names)
        val_source=source if fold['val_years'][1]<=2015 else V.load_split('val')
        va=subset(val_source,fold['val_years'],f"{fold['val_years'][1]+1}-01-01",names)
        tr=rescale(tr,old,sc);va=rescale(va,old,sc);del source,val_source;gc.collect()
        # Compare three complete feature windows to a fresh source construction.
        parity=[]
        for k in np.linspace(0,len(tr['idx'])-1,3).astype(int):
            st=D.load_arrays(str(tr['station'][k]));ii=np.array([st.index.get_loc(pd.Timestamp(tr['time'][k]))])
            direct=D.build(st,ii,sc,'V4')['X'][0]
            difference=float(np.max(abs(direct-tr['X'][k])));parity.append(difference)
            if not np.allclose(direct,tr['X'][k],atol=3e-6,rtol=3e-6):raise ValueError('Fold feature restandardization parity failed')
        del st
        V.atomic_json(dict(n_train=len(tr['idx']),n_validation=len(va['idx']),train_stations=names,max_direct_build_feature_differences=parity,
            train_first=str(tr['time'].min()),train_last=str(tr['time'].max()),validation_first=str(va['time'].min()),validation_last=str(va['time'].max())),folder/'split_manifest.json')
        for variant in ['V3','V4']:
            nf=len(D.feature_names(variant));tt=V.tensor_split(tr,sc,nf,'cuda');vv=V.tensor_split(va,sc,nf,'cuda')
            candidates=[]
            for seed in fold['seeds']:
                d=folder/f'{variant}_s{seed}';d.mkdir(exist_ok=True)
                config=dict(epochs=60,patience=8,batch=256,fold=fold,variant=variant,seed=seed,scaler_sha256=V.sha(folder/'scaler.pkl'),
                    implementation_sha256=V.sha(Path(__file__)),training_implementation_sha256=V.sha(V.__file__))
                if (d/'COMPLETED.json').exists():
                    receipt=json.loads((d/'COMPLETED.json').read_text());candidates.append((receipt['selected_val_loss'],seed,d));continue
                V.atomic_json(config,d/'request.json');model,hist=V.fit(variant,seed,tt,vv,config,d)
                # Report the actual min-delta selected state, not just argmin.
                score,vt,vm=V.validation(model,vv)
                V.atomic_torch(dict(state_dict={k:v.cpu() for k,v in model.state_dict().items()},n_feat=nf,variant=variant,hidden=64,seed=seed,config=config),d/'model.pt')
                receipt=dict(selected_val_loss=score,val_T=vt,val_M=vm,epochs=len(hist),hit_epoch_cap=len(hist)==60,model_sha256=V.sha(d/'model.pt'))
                V.atomic_json(receipt,d/'COMPLETED.json');candidates.append((score,seed,d));del model
            _,seed,d=min(candidates)
            ck=torch.load(d/'model.pt',map_location='cpu',weights_only=False);net=T.make_model(nf,64,.1);net.load_state_dict(ck['state_dict']);net=net.cuda()
            for split in (['eval_all','eval_spell'] if fold['name']=='excluded_six' else ['temporal_test']):
                name='train' if fold['test_years'][1]<=2015 else 'val' if fold['test_years'][1]<=2017 else split
                raw=V.load_split(name);test=subset(raw,fold['test_years'],f"{fold['test_years'][1]+1}-01-01",HELD if fold['name']=='excluded_six' else None);del raw
                test=rescale(test,old,sc);pt,pm=V.predict(net,test,sc,nf,'cuda');pm=np.maximum(pm,0.)
                np.savez_compressed(folder/f'{variant}_{split}.npz',dT=pt.astype('float32'),M=pm.astype('float32'),time=test['time'],station=test['station'])
                pp=np.broadcast_to(test['SM0_persist'][:,None,:],pm.shape)
                for label,t,m in [(variant,pt,pm),('persistence',np.zeros_like(pt),pp),(variant+'+PM',pt,pp)]:
                    for kind,err,mask in [('T',t-test['yT'],test['mT']&np.isfinite(t)),('M',m-test['yM'],test['mM']&np.isfinite(m)&np.isfinite(pp)&(test['yM']>=0)&(test['yM']<=1))]:
                        for depth in range(5):
                            x=err[:,:,depth][mask[:,:,depth]]
                            rows.append(dict(fold=fold['name'],split=split,model=label,seed=seed,depth_cm=D.DEPTHS_CM[depth],variable=kind,n=len(x),MAE=float(np.mean(abs(x))),RMSE=float(np.sqrt(np.mean(x*x))),bias=float(x.mean())))
                del test
                pd.DataFrame(rows).to_csv(OUT/'metrics.csv',index=False)
            del net,tt,vv;torch.cuda.empty_cache()
        del tr,va;gc.collect()
    V.atomic_json(dict(status='complete',folds=[f['name'] for f in FOLDS]),OUT/'COMPLETED.json')


if __name__=='__main__':main()
