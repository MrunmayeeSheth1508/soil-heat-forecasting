"""Development-selected GRU replications and matched five-depth evaluation.

No evaluation outcome enters seed/variant selection or moisture calibration.
Raw historical predictions are preserved; delivered nonnegative moisture and
development-fitted persistence blends are explicit additional products.
"""
from pathlib import Path
import hashlib,json,pickle,sys,warnings
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from soilsens.src.forecasting import train as T,data as D
OUT=ROOT/'soilsens/results/framework_20261217';TR=OUT/'training';EV=OUT/'forecast_evaluation'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def targets(name):
    with np.load(T.CACHE/(name+'.npz'),allow_pickle=True) as z:
        b={k:z[k] for k in ['yT','yM','mT','mM','SM0_persist','station','time','T0']}
    if name=='val':
        keep=pd.to_datetime(b['time'])+pd.Timedelta(hours=72)<pd.Timestamp('2018-01-01')
        b={k:v[keep] for k,v in b.items()}
    return b


def fit_blend(y,p,persist,mask):
    weights=np.zeros((3,5));records=[]
    for j,(lo,hi) in enumerate([(0,24),(24,48),(48,72)]):
        for d in range(5):
            use=mask[:,lo:hi,d]&np.isfinite(p[:,lo:hi,d])&np.isfinite(persist[:,None,d])
            truth=y[:,lo:hi,d][use];learn=p[:,lo:hi,d][use]
            base=np.broadcast_to(persist[:,None,d],p[:,lo:hi,d].shape)[use]
            if not len(truth):raise ValueError('No development targets for moisture blend')
            grid=np.linspace(0,1,41);loss=[np.mean(abs(np.maximum(w*learn+(1-w)*base,0)-truth)) for w in grid]
            k=int(np.argmin(loss));weights[j,d]=grid[k]
            records.append(dict(lead_start=lo+1,lead_end=hi,depth_cm=D.DEPTHS_CM[d],learned_weight=grid[k],n=len(truth),development_MAE=loss[k]))
    return weights,records


def blend(pred,persist,weights):
    out=np.empty_like(pred)
    for j,(lo,hi) in enumerate([(0,24),(24,48),(48,72)]):
        w=weights[j][None,None,:]
        out[:,lo:hi]=np.maximum(w*pred[:,lo:hi]+(1-w)*persist[:,None,:],0)
    return out


def prediction(model,name,registry,b):
    if model=='persistence':return np.zeros_like(b['yT']),np.broadcast_to(b['SM0_persist'][:,None,:],b['yM'].shape).copy()
    base=model.split('+')[0]
    entry=registry[base];z=np.load(ROOT/entry['predictions'][name]);pt=z['dT'];pm=z['M']
    if 'station' in z:
        if not np.array_equal(z['station'],b['station']) or not np.array_equal(z['time'],b['time']):raise ValueError('Prediction row identity mismatch')
    if pt.shape!=b['yT'].shape or pm.shape!=b['yM'].shape:raise ValueError('Prediction/target shape mismatch')
    if model.endswith('+PM'):pm=np.broadcast_to(b['SM0_persist'][:,None,:],pm.shape).copy()
    elif model.endswith('+VM'):pm=blend(pm,b['SM0_persist'],np.asarray(entry['moisture_blend']['weights']))
    elif base.startswith('GRUr_'):pm=np.maximum(pm,0)
    return pt,pm


def scores(error,mask):
    x=error[mask]
    if not len(x):return dict(n=0,MAE=None,RMSE=None,bias=None)
    return dict(n=len(x),MAE=float(np.mean(abs(x))),RMSE=float(np.sqrt(np.mean(x*x))),bias=float(x.mean()))


def build_registry():
    registry={};seeds=[];sc=pickle.load(open(T.CACHE_PURGED/'scaler.pkl','rb'));b=targets('val')
    for v in D.VARIANTS:
        choices=[]
        for seed in [20260001,20260002,20260003]:
            p=TR/f'{v}_s{seed}';receipt=json.loads((p/'COMPLETED.json').read_text())
            if sha(p/'model.pt')!=receipt['model_sha256']:raise ValueError('Model completion hash mismatch')
            choices.append((receipt['best_val_loss'],seed,p,receipt))
            seeds.append(dict(variant=v,seed=seed,**receipt))
        loss,seed,p,receipt=min(choices)
        registry['GRUr_'+v]=dict(model_path=str((p/'model.pt').relative_to(ROOT)),model_sha256=receipt['model_sha256'],
            scaler_path=str((T.CACHE_PURGED/'scaler.pkl').relative_to(ROOT)),scaler_sha256=sha(T.CACHE_PURGED/'scaler.pkl'),
            variant=v,seed=seed,protocol='purged_replicated_v2',selection='minimum exact valid-count standardized joint validation MAE among three declared seeds',
            validation_loss=loss,predictions={nm:str((p/f'pred_{nm}.npz').relative_to(ROOT)) for nm in ['val','eval_all','eval_spell']})
        for prefix,filename in [('GRUp','gru'),('LGBMp','lgbm')]:
            registry[prefix+'_'+v]=dict(protocol='purged_historical_single_seed',variant=v,
                predictions={nm:str((T.RES/'purged'/f'pred_{filename}_{v}_{nm}.npz').relative_to(ROOT)) for nm in ['val','eval_all','eval_spell']})
    pd.DataFrame(seeds).to_csv(EV/'replication_register.csv',index=False)
    selection=[]
    for model,entry in registry.items():
        pt,pm=prediction(model,'val',registry,b)
        mask=b['mM']&(b['yM']>=0)&(b['yM']<=1)
        w,records=fit_blend(b['yM'],pm,b['SM0_persist'],mask)
        entry['moisture_blend']=dict(weights=w.tolist(),fit_period='purged validation2016-2017 only',grid='0:0.025:1; lower weight wins exact ties',
            prediction_sha256=sha(ROOT/entry['predictions']['val']),target_cache_sha256=sha(T.CACHE/'val.npz'),n_parameters=15,
            baseline='last valid moisture within preceding24hours; no future moisture/rain supplied',records=records)
        mt=b['mT']&np.isfinite(pt);mm=mask&np.isfinite(pm)
        val=float(np.mean(abs(pt-b['yT'])[mt]/np.broadcast_to(sc.dT_sd,pt.shape)[mt])+np.mean(abs(pm-b['yM'])[mm]/np.broadcast_to(sc.sm_sd,pm.shape)[mm]))
        selection.append(dict(model=model,validation_joint_standardized_MAE=val,temperature_MAE=scores(pt-b['yT'],mt)['MAE'],moisture_MAE=scores(pm-b['yM'],mm)['MAE']))
    pd.DataFrame(selection).to_csv(EV/'development_model_selection.csv',index=False)
    learned=[r for r in selection if r['model'].startswith('GRUr_')]
    best=min(learned,key=lambda r:r['validation_joint_standardized_MAE'])['model']
    registry_path=ROOT/'soilsens/models/verified/registry.json';registry_path.parent.mkdir(exist_ok=True)
    registry_path.write_text(json.dumps(dict(models=registry,selected_replicated_variant=best,selection_scope='Development only; historical2018-2021 outcomes not used'),indent=2))
    return registry,best


def strata(b):
    # Descriptive retrospective strata, never supplied as prediction features.
    df=pd.read_csv(EV/'development_station_thresholds.csv');lookup=df.set_index('station').to_dict('index')
    meanT=np.nanmean(np.where(b['mT'][:,:,2],b['yT'][:,:,2]+b['T0'][:,None,2],np.nan),axis=1)
    m0=b['SM0_persist'][:,2];hot=np.array([meanT[i]>=lookup[s]['T20_q90'] for i,s in enumerate(b['station'])])
    extreme=np.array([meanT[i]>=lookup[s]['T20_q99'] for i,s in enumerate(b['station'])])
    dry=np.array([m0[i]<=lookup[s]['M20_q20'] for i,s in enumerate(b['station'])]);moist=np.array([m0[i]>=lookup[s]['M20_q80'] for i,s in enumerate(b['station'])])
    rain=np.zeros(len(meanT),bool)
    from soilsens.src.data.loader import load_station_all_years
    for s in np.unique(b['station']):
        st=load_station_all_years(s);ids=np.flatnonzero(b['station']==s);ii=st.index.get_indexer(pd.to_datetime(b['time'][ids]))
        pr=st.P_mm.to_numpy();future=pr[ii[:,None]+np.arange(1,73)]
        rain[ids]=np.isfinite(future).all(1)&(np.nansum(future,axis=1)>=1.)
    return dict(all=np.ones(len(meanT),bool),hot=hot,extreme_hot=extreme,dry=dry,moist=moist,rainy=rain,ordinary=~(hot|dry|moist|rain))


def main():
    warnings.filterwarnings('ignore',category=RuntimeWarning);EV.mkdir(exist_ok=True)
    thresholds=[]
    from soilsens.src.data.loader import available_stations
    for s in available_stations():
        st=D.load_arrays(s);dev=(st.index.year>=2012)&(st.index.year<=2017)
        thresholds.append(dict(station=s,T20_q90=np.nanquantile(st.ST[dev,2],.9),T20_q99=np.nanquantile(st.ST[dev,2],.99),M20_q20=np.nanquantile(st.SM[dev,2],.2),M20_q80=np.nanquantile(st.SM[dev,2],.8)))
    pd.DataFrame(thresholds).to_csv(EV/'development_station_thresholds.csv',index=False)
    registry,best=build_registry();models=['persistence']+list(registry)+[best+'+PM',best+'+VM','GRUp_V3+PM','GRUp_V3+VM','LGBMp_V3+VM']
    allrows=[];stationrows=[];stratarows=[];peakrows=[];intervalrows=[]
    for name in ['eval_all','eval_spell']:
        b=targets(name);maskT=b['mT'].copy();maskM=b['mM']&(b['yM']>=0)&(b['yM']<=1)
        for model in models:
            pt,pm=prediction(model,name,registry,b);maskT&=np.isfinite(pt);maskM&=np.isfinite(pm)
        conditions=strata(b)
        for model in models:
            pt,pm=prediction(model,name,registry,b);errors=[('T',pt-b['yT'],maskT),('M',pm-b['yM'],maskM)]
            for kind,error,mask in errors:
                for d,depth in enumerate(D.DEPTHS_CM):
                    for lead in [24,48,72]:
                        for window,start in [('cumulative',0),('block',lead-24)]:
                            allrows.append(dict(split=name,model=model,variable=kind,depth_cm=depth,window=window,lead_end=lead,**scores(error[:,start:lead,d],mask[:,start:lead,d])))
                    for h in range(72):
                        allrows.append(dict(split=name,model=model,variable=kind,depth_cm=depth,window='hour',lead_end=h+1,**scores(error[:,h,d],mask[:,h,d])))
                for s in np.unique(b['station']):
                    ids=b['station']==s;stationrows.append(dict(split=name,model=model,variable=kind,station=s,**scores(error[ids],mask[ids])))
                for condition,ids in conditions.items():stratarows.append(dict(split=name,model=model,variable=kind,stratum=condition,issues=int(ids.sum()),**scores(error[ids],mask[ids])))
            for d,depth in enumerate(D.DEPTHS_CM):
                valid=maskT[:,:,d].all(1)
                predicted=pt[:,:,d]+b['T0'][:,None,d];truth=b['yT'][:,:,d]+b['T0'][:,None,d]
                delta=np.max(predicted[valid],axis=1)-np.max(truth[valid],axis=1)
                peakrows.append(dict(split=name,model=model,depth_cm=depth,issues=int(valid.sum()),peak_MAE=float(np.mean(abs(delta))),peak_bias=float(delta.mean()),underprediction_fraction=float(np.mean(delta<0))))
            if model in [best,best+'+VM','GRUp_V3','persistence','LGBMp_V3']:
                v=targets('val');vt,vm=prediction(model,'val',registry,v)
                for kind,ve,vmask,ee,emask in [('T',v['yT']-vt,v['mT'],pt-b['yT'],maskT),('M',v['yM']-vm,v['mM']&(v['yM']>=0)&(v['yM']<=1),pm-b['yM'],maskM)]:
                    for nominal in [.5,.8,.9]:
                        q=(1-nominal)/2;lo=np.nanquantile(np.where(vmask,ve,np.nan),q,axis=0);hi=np.nanquantile(np.where(vmask,ve,np.nan),1-q,axis=0)
                        covered=(ee>=-hi)&(ee<=-lo)
                        for condition,ids in conditions.items():
                            valid=emask[ids];intervalrows.append(dict(split=name,model=model,variable=kind,stratum=condition,nominal=nominal,n=int(valid.sum()),coverage=float(covered[ids][valid].mean()),mean_width=float(np.broadcast_to(hi-lo,ee[ids].shape)[valid].mean()),scope='pointwise signed validation residual quantiles; no simultaneous/path guarantee'))
            print('SCORED',name,model,flush=True)
    for filename,rows in [('by_depth_lead',allrows),('by_station',stationrows),('by_condition',stratarows),('temperature_peaks',peakrows),('interval_coverage',intervalrows)]:pd.DataFrame(rows).to_csv(EV/(filename+'.csv'),index=False)
    pd.DataFrame(stratarows).query('stratum=="all"').to_csv(EV/'overall.csv',index=False)
    (EV/'COMPLETED.json').write_text(json.dumps(dict(models=models,selected_variant=best,scope='Matched finite-prediction masks across all listed models. Volumetric moisture target QC0<=theta<=1; zeros retained.2018-2021 retrospective evaluation, not untouched confirmation.',validation_selection_only=True),indent=2))


if __name__=='__main__':main()
