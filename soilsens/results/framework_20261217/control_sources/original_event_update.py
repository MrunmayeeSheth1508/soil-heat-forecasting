"""Updated fixed716event/99cluster benchmark, leaving historical tables intact."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R))
from soilsens.src.data.loader import load_issue_inventory
B=R/'soilsens/results/framework_20261217';O=B/'consolidated'


def main():
 with np.load(R/'soilsens/models/cache/eval_spell.npz',allow_pickle=True) as z:b={k:z[k] for k in ['yT','mT','station','time']}
 key=pd.DataFrame(dict(station=b['station'],issue=pd.to_datetime(b['time']),row=np.arange(len(b['time']))))
 inv=load_issue_inventory();population=inv[(inv.split=='val')&inv.init_ok&inv.past_ok&inv.out20_ok&inv.out50_ok][['station','issue']]
 baseline=pd.read_csv(R/'results/06_forecast_benchmark/forecast_scores.csv');baseline['issue']=pd.to_datetime(baseline.issue)
 events=key.merge(baseline.merge(population,on=['station','issue']),on=['station','issue']);assert len(events)==716 and events.cluster.nunique()==99
 registry=json.loads((R/'soilsens/models/verified/registry.json').read_text())['models'];models={}
 for variant in ['V1','V2','V3','V4']:models['GRUr_'+variant]=R/registry['GRUr_'+variant]['predictions']['eval_spell']
 models['GRUp_V3']=R/'soilsens/results/forecast/purged/pred_gru_V3_eval_spell.npz';models['LGBMp_V3']=R/'soilsens/results/forecast/purged/pred_lgbm_V3_eval_spell.npz'
 for variant in ['V1','V2','V3','V4']:models['GRUq_'+variant]=B/f'observation_mask_study/{variant}_selected_eval_spell.npz'
 clusters,codes=np.unique(events.cluster,return_inverse=True);counts=np.bincount(codes);sample=np.random.RandomState(42).choice(len(clusters),(2000,len(clusters)),replace=True)
 rows=[];eventloss={}
 for label,path in models.items():
  if not path.exists():continue
  with np.load(path) as p:
   pred=p['dT']
   if 'station' in p:assert np.array_equal(p['station'],b['station']) and np.array_equal(p['time'],b['time'])
  for di,depth in [(2,20),(3,50)]:
   for horizon in [24,48,72]:
    indices=events.row.to_numpy();mask=b['mT'][indices,:horizon,di];n=mask.sum(1);assert np.all(n>0)
    error=pred[indices,:horizon,di]-b['yT'][indices,:horizon,di];loss=np.sum(np.where(mask,abs(error),0),axis=1)/n
    eventloss[(label,depth,horizon)]=loss
    for comparator in ['B1','B2','C1','C2','C3','RECON']:
     ref=events[f'{comparator}_T{depth}_h1_{horizon}_mae'].to_numpy();delta=ref-loss;sums=np.bincount(codes,weights=delta)
     boot=sums[sample].sum(1)/counts[sample].sum(1);lo,hi=np.quantile(boot,[.025,.975])
     rows.append(dict(model=label,depth_cm=depth,horizon_h=horizon,baseline=comparator,diagnostic_oracle=comparator=='RECON',events=716,clusters=99,
      model_mean_event_MAE=float(loss.mean()),baseline_mean_event_MAE=float(ref.mean()),difference_baseline_minus_model=float(delta.mean()),ci95_low=lo,ci95_high=hi,share_events_improved=float(np.mean(delta>0)),
      protocol='Original716event inventory and observation masks;2000whole-date-cluster bootstrap draws, seed42; familiar retrospective evaluation'))
 pd.DataFrame(rows).to_csv(O/'Original716_Updated_Baseline_Comparison.csv',index=False)
 contrasts=[]
 for family in ['GRUr','GRUq']:
  for depth in [20,50]:
   for old,new in [('V1','V2'),('V2','V3'),('V3','V4')]:
    delta=eventloss[(family+'_'+old,depth,72)]-eventloss[(family+'_'+new,depth,72)];sums=np.bincount(codes,weights=delta);boot=sums[sample].sum(1)/counts[sample].sum(1);lo,hi=np.quantile(boot,[.025,.975])
    contrasts.append(dict(family=family,depth_cm=depth,contrast=old+'_minus_'+new,events=716,clusters=99,mean_MAE_reduction=float(delta.mean()),ci95_low=lo,ci95_high=hi))
 pd.DataFrame(contrasts).to_csv(O/'Original716_Updated_Ablations.csv',index=False)
 selected=pd.DataFrame(rows);print(selected[(selected.model=='GRUr_V4')&(selected.horizon_h==72)&selected.baseline.isin(['B1','C2','RECON'])].to_string(index=False))
 (O/'Original716_Scope.json').write_text(json.dumps(dict(events=716,clusters=99,stations=int(events.station.nunique()),bootstrap=2000,seed=42,
  scope='B1/B2 statistical and C1-C3 operational environmental conduction forecasting references retain original20/50cm contract. RECON uses future observed boundaries and is diagnostic only. This comparison does not assess the local cable solver or claim superiority over physical laws.',new_mask_study='GRUq entries are separate original-mask/age protocol; not installed into frozen engineering jobs.'),indent=2))


if __name__=='__main__':main()
