"""Source-only constitutive checks; no cable/FDR target used for calibration."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import pandas as pd
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import hydro as H
import reconstruct_darmstadt as D
OUT=ROOT/'soilsens/results/darmstadt/mechanism_20261217/constitutive_holdout';OUT.mkdir(exist_ok=False)
scores=[];predictions=[];latent=[];inverse=[]
for name,phi in [('sand',.391),('silt',.356),('loam',.364),('fbf',.404)]:
    mat=H.HydraulicMaterial(name,'DARM_'+name.upper(),phi)
    curves=H.LMT._load_curves(mat.dataset_id);x=curves['K_theta'];y=curves['K_m_s'];ok=(x>mat.theta_r)&(x<phi)&(y>0)&np.isfinite(x)&np.isfinite(y);x,y=x[ok],y[ok];order=np.argsort(x);x,y=x[order],y[order]
    cut=max(3,len(x)//3);training=np.arange(len(x))>=cut;anchor=float(x[cut]);n=mat.vg_n;m=1-1/n
    sat=np.clip((x-mat.theta_r)/(phi-mat.theta_r),1e-9,1-1e-9)
    vg=np.sqrt(sat)*(1-(1-sat**(1/m))**m)**2
    xx=np.linspace(mat.theta_r,phi-2e-4,16000);invhead=1/np.maximum(abs(mat.psi_of(xx)),1e-30)
    integral=np.r_[0.,np.cumsum(np.diff(xx)*(invhead[:-1]+invhead[1:])/2)]
    measured_shape=np.sqrt(sat)*np.interp(x,xx,integral)**2
    for shape,label in [(vg,'VG shape fitted to retention'),(measured_shape,'Mualem integral of retained WRC')]:
        offset=float(np.mean(np.log10(y[training])-np.log10(np.maximum(shape[training],1e-300))))
        predicted=10**(np.log10(np.maximum(shape,1e-300))+offset)
        for mask,subset in [(training,'wet K calibration'),(~training,'drier K holdout')]:
            error=np.log10(predicted[mask]/y[mask])
            scores.append(dict(material=name,closure=label,subset=subset,n=int(mask.sum()),theta_min=float(x[mask].min()),theta_max=float(x[mask].max()),RMS_log10_K=float(np.sqrt(np.mean(error**2))),bias_log10_K=float(error.mean()),maximum_ratio=max(float((predicted[mask]/y[mask]).max()),float((y[mask]/predicted[mask]).max()))))
        for tx,ty,py,train in zip(x,y,predicted,training):predictions.append(dict(material=name,closure=label,theta=tx,measured_K_m_s=ty,predicted_K_m_s=py,subset='calibration' if train else 'holdout'))
    for theta in [.005,.03,.06,.11,.20,.30]:
        if theta>=phi:continue
        try:k=D.R.conductivity(D.MATS[name],theta)
        except ValueError:continue
        for temp in [20.,50.,80.]:
            coefficient=float(H.L_VAP*mat.D_vT(theta,temp))
            latent.append(dict(material=name,theta=theta,T_C=temp,k_measured_curve_W_mK=k,thermal_latent_flux_proxy_W_mK=coefficient,proxy_to_measured_k=coefficient/k,note='Coefficient comparison for zero matric gradient; not an independently measured conductivity correction'))
    for endpoint in ([None,-1e5] if name=='sand' else [None]):
        material=mat if endpoint is None else H.HydraulicMaterial(name,mat.dataset_id,phi,dry_endpoint_head_m=endpoint)
        values=np.unique(np.r_[np.geomspace(material.th_tab[0],.02,20000),np.linspace(.02,material.th_tab[-1],20000)])
        error=material.theta_of(material.psi_of(values))-values
        inverse.append(dict(material=name,dry_endpoint_head_m=endpoint,max_inverse_theta_error=float(abs(error).max()),points=int(len(values))))
pd.DataFrame(scores).to_csv(OUT/'conductivity_curve_holdout_scores.csv',index=False)
pd.DataFrame(predictions).to_csv(OUT/'conductivity_curve_holdout_predictions.csv',index=False)
pd.DataFrame(latent).to_csv(OUT/'apparent_conductivity_coefficient_check.csv',index=False)
dump=dict(inverse_checks=inverse,scope='Calibrate a single log K amplitude using the wettest two thirds of measured K; evaluate on the withheld driest third of measured K. All retention data are separate inputs. This is a curve-subset test, not independent soil/field validation. The production continuation uses its actual driest measured anchor, unlike this deliberately withheld-data exercise.',source_sha256={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'soilsens/src/physics/hydro.py',ROOT/'SoilSens_Ampacity_Dataset/03_Installation_and_Materials/Material_Curves.csv']})
(OUT/'provenance.json').write_text(json.dumps(dump,indent=2),encoding='utf8')
print(pd.DataFrame(scores).query("subset=='drier K holdout'").to_string(index=False))
