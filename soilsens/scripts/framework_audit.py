"""Executable archive, split, model-state and material-provenance reconciliation."""
from pathlib import Path
import hashlib,json,pickle,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from soilsens.src.forecasting import data as D,train as T
from soilsens.src.data import loader as L
OUT=ROOT/'soilsens/results/framework_20261217/audit'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    OUT.mkdir(exist_ok=True);files=[];stations=[]
    for station in L.available_stations():
        arrays=[]
        for p in sorted(L.PHASE3_DIR.glob(station+'_*.npy')):
            a=np.load(p);arrays.append(a)
            files.append(dict(path=str(p.relative_to(ROOT)),sha256=sha(p),rows=len(a),columns=a.shape[1],
                zero_moisture=int((a[:,10:15]==0).sum()),negative_moisture=int((a[:,10:15]<0).sum()),above_one_moisture=int((a[:,10:15]>1).sum()),
                negative_rain=int((a[:,6]<0).sum()),invalid_hours=int(((a[:,1]<0)|(a[:,1]>23)|(a[:,1]!=np.floor(a[:,1]))).sum()),
                bad_solar_flags_retained=int(((a[:,20]==0)&np.isfinite(a[:,7])).sum())))
        a=np.vstack(arrays);dates=pd.to_datetime(a[:,0].astype(int).astype(str),format='%Y%m%d',errors='coerce')+pd.to_timedelta(a[:,1],unit='h')
        stations.append(dict(station=station,rows=len(a),duplicates=int(dates.duplicated().sum()),invalid_dates=int(dates.isna().sum()),
            unsorted_transitions=int((np.diff(dates.asi8)<0).sum()),missing_hours=int((dates.max()-dates.min())/pd.Timedelta(hours=1))+1-int(dates.nunique())))
    pd.DataFrame(files).to_csv(OUT/'archive_file_manifest.csv',index=False);pd.DataFrame(stations).to_csv(OUT/'station_time_integrity.csv',index=False)
    splitrows=[]
    for name in ['train','val','eval_all','eval_spell']:
        with np.load(T.CACHE/(name+'.npz'),allow_pickle=True) as z:
            dates=pd.to_datetime(z['time']);end={'train':pd.Timestamp('2016-01-01'),'val':pd.Timestamp('2018-01-01')}.get(name)
            keep=np.ones(len(dates),bool) if end is None else dates+pd.Timedelta(hours=72)<end
            for d,depth in enumerate(D.DEPTHS_CM):
                mt=z['mT'][keep,:,d];mm=z['mM'][keep,:,d];ym=z['yM'][keep,:,d]
                splitrows.append(dict(split=name,depth_cm=depth,issues=int(keep.sum()),removed=int((~keep).sum()),temperature_targets=int(mt.sum()),moisture_targets=int(mm.sum()),
                    invalid_negative_moisture_targets=int((mm&(ym<0)).sum()),above_one_targets=int((mm&(ym>1)).sum())))
    pd.DataFrame(splitrows).to_csv(OUT/'purged_target_coverage.csv',index=False)
    table=pd.read_csv(ROOT/'results/02_soil_properties/wilson/wilson_T1_tidy.csv')
    pierre=table[(table.state=='SD')&(table.wname=='Pierre 24 S')].iloc[0]
    keep=['state','wname','lat','lon']+[prefix+str(depth) for prefix in ['clay_','sand_','silt_','wp1500_','fc33_','bd_'] for depth in [.05,.1,.2,.5,1.0]]
    material={key:None if pd.isna(pierre.get(key)) else pierre.get(key) for key in keep}
    material.update(source='Wilson2016 supplemental tableT1; DOI10.2136/vzj2016.05.0047',source_sha256=sha(ROOT/'results/02_soil_properties/wilson/wilson_T1_tidy.csv'),
        conclusion='Pierre is predominantly clay, not the assigned Darmstadt sand proxy. Bulk density at1m does not establish porosity at shallow depths. Replacing sand with Darmstadt silt/loam does not resolve incompatibility because their published porosities are lower. No site porosity or WRC was fitted to force this case to pass.',
        evidence_level='Station-specific laboratory descriptors; operational dielectric water-content calibration and sensor-era corrections remain uncertain. No claim that theta=.399 is an invalid observation.')
    (OUT/'SD_Pierre_material_reconciliation.json').write_text(json.dumps(material,indent=2))
    receipts=[]
    for folder in sorted((OUT.parent/'training').glob('V*_s*')):
        hist=pd.read_csv(folder/'learning_curve.csv');best=float('inf');selected=None
        for _,row in hist.iterrows():
            if row.val_loss<best-1e-4:best=float(row.val_loss);selected=int(row.epoch)
        old=json.loads((folder/'COMPLETED.json').read_text())
        receipts.append(dict(model=folder.name,epochs=len(hist),selected_epoch_by_training_rule=selected,
            selected_validation_loss=best,minimum_logged_epoch=int(hist.loc[hist.val_loss.idxmin(),'epoch']),
            minimum_logged_loss=float(hist.val_loss.min()),historical_receipt_argmin_epoch=old['best_epoch'],
            hit_epoch_cap=len(hist)==60,model_sha256=old['model_sha256'],
            distinction='The min_delta1e-4 selected state can differ from raw argmin; original receipt retained. This audit records the executed selection rule.'))
    pd.DataFrame(receipts).to_csv(OUT/'selected_state_reconciliation.csv',index=False)
    findings=[
      dict(id='A01',component='archive',status='checked',finding='390 source arrays hashed; complete hourly timeline, missingness, duplicates, physical moisture admissibility and retained solar flags quantified in companion tables'),
      dict(id='A02',component='features',status='known limitation',finding='ST/SM/context masks currently mark finite values after permitted forward fill, not original measurement validity. ST age is available; moisture/context ages are absent. This is causal but falls short of full V4 original-mask/age specification. All current checkpoints share this explicit feature definition; do not change their inputs silently.'),
      dict(id='A03',component='features',status='known limitation',finding='Current models include weather-extended air/solar/RH context but omit site coordinates and static soil descriptors. Four variants are nested; V1/V2 exclude all moisture descendants.'),
      dict(id='A04',component='targets',status='quantified',finding='Raw temperature issue validity and future target masks preserved. Raw zero moisture is retained in forecasting; impossible negative or above-one targets excluded from new physical-QC scoring, counted separately. Historical training target definitions remain exposed.'),
      dict(id='A05',component='split',status='corrected',finding='Whole72h target-window purge enforced at2016/2018. Dataset/scaler identity bound. Historical unpurged models kept separately.'),
      dict(id='A06',component='training',status='corrected',finding='Exact valid-count validation aggregation; epoch optimizer/RNG atomic restart; selected model state reconciled with min_delta rule. Some V1/V2 models hit60epoch cap.'),
      dict(id='A07',component='architecture',status='evaluated',finding='One64-unit GRU with direct720-value heads, dropout.1, masked standardized head L1, Adam.002, gradclip1. No static descriptor or future weather product. No neural superiority over physical laws claim.'),
      dict(id='A08',component='LightGBM',status='explicit adaptation',finding='Eight anchor leads with interpolated physical targets, same input groups summarized using last/means/change. This is80regressors, not720direct lead regressors; historical model retained. No double physical rescaling in operational inference.'),
      dict(id='A09',component='moisture',status='improved modestly',finding='Absolute linear-head forecasts regress toward learned training distribution and miss unpredictable future rainfall. Persistence is strong over72h. Development-fitted bounded convex persistence blend improves delivered moisture without adding future weather or modifying temperature predictions.'),
      dict(id='A10',component='integration',status='corrected',finding='New tests exposed fresh-object search-journal restore lacking thermal initialization. Destination initialized before strict full-state restore; fixed-current journals now exercised end to end.'),
      dict(id='A11',component='evaluation',status='retrospective',finding='Familiar2018-2021 and event inventory remain retrospective. Original716-event clustered baselines and negative inverse-soil findings retained. New five-depth scores do not replace original target-specific conclusions.'),
      dict(id='A12',component='material assignment',status='guarded',finding='Fixed engineering installation scenarios are distinct from measured station soils. Strict porosity/retention support prevents silent clipping, but does not identify a site hydraulic material. Unsupported population attrition retained.')]
    (OUT/'FRAMEWORK_AUDIT.json').write_text(json.dumps(findings,indent=2))
    sums=pd.DataFrame(files).select_dtypes('number').sum().to_dict();(OUT/'SUMMARY.json').write_text(json.dumps(dict(files=len(files),stations=len(stations),counts=sums),indent=2))
    print(json.dumps(sums,indent=2))


if __name__=='__main__':main()
