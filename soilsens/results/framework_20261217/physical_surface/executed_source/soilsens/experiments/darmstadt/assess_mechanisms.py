"""Reproducible assessment of preserved Darmstadt experiments; no parameter fit."""
from pathlib import Path
import argparse,hashlib,json,sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--allow-running',action='store_true');a=p.parse_args()
ROOT=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if (Path(__file__).resolve().parents[3]/'soilsens').exists():ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'soilsens/results/darmstadt';NEW=BASE/'resumed_20261217';OLD=BASE/'mechanism_20261217'
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
import reconstruct_darmstadt as D
T,L,W,M=D.load();a.out.mkdir(exist_ok=True,parents=True)
def dump(name,obj):(a.out/name).write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf8')
def table(frame):
    if frame.empty:return '_No completed record._'
    f=frame.copy()
    for c in f:
        if pd.api.types.is_float_dtype(f[c]):f[c]=f[c].map(lambda x:f'{x:.6g}' if np.isfinite(x) else '')
    return '| '+' | '.join(f.columns)+' |\n| '+' | '.join(['---']*len(f.columns))+' |\n'+'\n'.join('| '+' | '.join(map(str,row))+' |' for row in f.fillna('').itertuples(index=False,name=None))
def load(path):return json.loads(path.read_text(encoding='utf8'))
def targets(sid,moist=False):
    t,v=D.ser_of(M if moist else T,sid,'volumetric_water_content_pct' if moist else 'temperature_C')
    s=np.isfinite(v)&((v>0)&(v<100) if moist else True)
    return t[s],v[s]/100 if moist else v[s]
def errors(t,y,mt,my,lo,hi,open_lower=False):
    s=(t>lo if open_lower else t>=lo)&(t<=hi)&(t>=min(mt))&(t<=max(mt));e=np.interp(t[s],mt,my)-y[s]
    return dict(n=int(s.sum()),MAE=float(abs(e).mean()),RMSE=float(np.sqrt(np.mean(e*e))),bias=float(e.mean())) if s.any() else dict(n=0,MAE=None,RMSE=None,bias=None)
thermal=[];window=[]
for folder in ['full_sf_v2','full_mfiv']:
 for f in sorted((NEW/folder).glob('*.json')):
    d=load(f)
    if d.get('status')!='ok':continue
    frame=pd.read_csv(f.with_suffix('.csv'))
    thermal.append(dict(experiment=d.get('experiment',d['name']),case=d['name'],end_h=float(frame.t_h.max()),theta_scenario=d['theta_scenario'],conductor_MAE_C=d.get('thermal',{}).get('MAE',d.get('conductor',{}).get('MAE_C')),pipe_MAE_C=d.get('pipe',{}).get('MAE_C'),max_step_energy_defect_J_m=d['max_energy_residual_J_m'],source=f.relative_to(ROOT).as_posix()))
for folder in ['full_mfiii','rain_only_mfiii_v2','cass_electrical_mfiii','cass_electrical_4mm','full_mfiii_sand_4mm']:
 for bed in ['sand','silt','loam']:
    f=NEW/folder/(bed+'_reconciled_liquid_vapour.csv')
    if not f.exists():continue
    frame=pd.read_csv(f);info=load(f.with_suffix('.json'))
    for lo,hi,label,strict in [(24.,648.,'drying_24_648',False),(648.,840.,'post648_to840',True),(24.,840.,'full_24_840',False)]:
        for moist,col in [(False,'T_sheath_model_C'),(True,'theta_probe_model')]:
            t,y=targets('MF_III_CL_'+('VWC_' if moist else 'sheath_')+bed,moist)
            result=errors(t,y,frame.t_h,frame[col],lo,hi,strict)
            window.append(dict(run=folder,bed=bed,observable='theta_fraction' if moist else 'sheath_C',window=label,window_complete=bool(float(frame.t_h.max())>=hi),scored_end_h=min(float(frame.t_h.max()),hi),completed_end_h=float(frame.t_h.max()),run_status=info['status'],**result))
pd.DataFrame(thermal).to_csv(a.out/'Full_Thermal_Reconstruction.csv',index=False);windows=pd.DataFrame(window);windows.to_csv(a.out/'MFIII_Separate_Windows.csv',index=False)
controls=[]
for folder in ['locked_baseline_recovered','locked_background','locked_gravity_K','locked_phase','locked_vapour_ablations']:
 for f in sorted((NEW/folder).glob('*.json')):
    d=load(f)
    if 'mode' not in d:continue
    controls.append(dict(mode=d['mode'],status=d['status'],end_h=d['completed_end_h'],dt_h=d['dt_h'],drying_drop=d['model_drying_drop'],theta_end=d['theta_probe_end'],moisture_MAE=d['conditional_moisture_MAE'],water_mass_max_m3_m=d['water_mass_defect_max_m3_m'],water_local_max_m3_m=d['water_local_defect_max_m3_m'],energy_max_J_m=d['energy_ledger_defect_max_J_m'],thermostat_net_J_m=d['thermostat_heat_net_J_m'],liquid_in_m3_m=(d.get('region_flux_ledger') or {}).get('region_liquid_in_m3'),vapour_in_m3_m=(d.get('region_flux_ledger') or {}).get('region_vapour_in_m3'),balance_in_m3_m=(d.get('region_flux_ledger') or {}).get('region_balance_in_m3'),source=f.relative_to(ROOT).as_posix()))
controls=pd.DataFrame(controls);controls.to_csv(a.out/'Locked_Temperature_Hydraulic_Controls.csv',index=False)
# Reconstruct actual mode settings from the preserved runner, rather than its
# inherited baseline-description strings (which may still mention beta=4).
from soilsens.src.physics import hydro as H
from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial,change_K
settings=[]
for mode in controls['mode']:
    clay=float(mode.split('_')[-1].replace('p','.')) if mode.startswith('cass_') else None
    factory=CassHydraulicMaterial if clay is not None else H.HydraulicMaterial
    kwargs={'clay_fraction':clay} if clay is not None else {}
    beta=0. if mode=='beta0' else 1. if mode in ['beta1','beta1_no_liquid'] else 4.
    material=factory('sand','DARM_SAND',.391,beta_thermal=beta,dry_endpoint_head_m=-1e5,**kwargs)
    change_K(material,'no_liquid' if mode=='beta1_no_liquid' else mode)
    settings.append(dict(mode=mode,constructor_beta=beta,thermal_vapour_law='Cass_Saito_eta_theta' if clay is not None else 'constant_beta',clay_fraction=clay,eta_at_initial_theta=float(material.enhancement(.11228528)) if clay is not None else beta,vapour=mode!='no_vapour',vapour_storage=mode!='no_vapour',gravity=mode!='no_gravity',thermal_liquid=mode=='thermal_liquid',maintained_background=mode=='balanced',head_boundary=mode=='head_boundary',actual_K_min_m_s=float(material.K_tab.min()),actual_K_max_m_s=float(material.K_tab.max()),K_table_sha256=hashlib.sha256(np.ascontiguousarray(material.K_tab).tobytes()).hexdigest(),D_vT_at_theta_initial_T50=float(material.D_vT(.11228528,50.)),scope='Reconstructed from the preserved explicit runner settings; inherited baseline assumption-description strings are not actual-control parameters'))
pd.DataFrame(settings).to_csv(a.out/'Hydraulic_Execution_Settings.csv',index=False)

fine=NEW/'fine/sand_dry_endpoint.csv'
fine=pd.read_csv(fine) if fine.exists() else pd.read_csv(NEW/'fine/sand_dry_endpoint_accepted_progress.csv')
coarse=pd.read_csv(OLD/'hydraulic_dry_endpoint/sand_dry_endpoint.csv');locked=pd.read_csv(NEW/'locked_baseline_recovered/baseline.csv');half=pd.read_csv(OLD/'locked_temperature/baseline_accepted_progress.csv')
s=(fine.t_h>=0)&(fine.t_h<=coarse.t_h.max());h=(half.t_h>=locked.t_h.min())&(half.t_h<=locked.t_h.max())
verification=dict(cartesian_fine_comparison_end_h=float(fine.t_h.max()),max_probe_theta_difference_2mm_4mm=float(abs(fine.loc[s,'theta_probe']-np.interp(fine.loc[s,'t_h'],coarse.t_h,coarse.theta_probe)).max()),locked_dt_comparison_end_h=float(half.t_h.max()),locked_half_vs_one_hour_theta_max=float(abs(half.loc[h,'theta_probe']-np.interp(half.loc[h,'t_h'],locked.t_h,locked.theta_probe)).max()),probe_temperature_max_coupled_C=float(coarse.temperature_probe_C.max()),probe_temperature_max_locked_C=float(locked.temperature_probe_C.max()),probe_temperature_difference_end_C=float(locked.temperature_probe_C.iloc[-1]-coarse.temperature_probe_C.iloc[-1]),continuation_equivalence=load(NEW/'continuation_equivalence.json'))
dump('Numerical_Comparisons.json',verification)
fig,ax=plt.subplots(3,2,figsize=(11,9),sharex=True)
for row,bed in enumerate(['sand','silt','loam']):
 for col,moist in enumerate([False,True]):
    aa=ax[row,col];t,v=targets('MF_III_CL_'+('VWC_' if moist else 'sheath_')+bed,moist);aa.plot(t,v,color='#222222',lw=.8,label='Observed valid targets')
    for folder,color,label in [('full_mfiii','#c54b36','Corrected, closed water'),('rain_only_mfiii_v2','#26798e','Rain only, Epot=0')]:
        pth=NEW/folder/(bed+'_reconciled_liquid_vapour.csv')
        if pth.exists():
            df=pd.read_csv(pth);aa.plot(df.t_h,df['theta_probe_model' if moist else 'T_sheath_model_C'],color=color,lw=1.2,label=label)
    aa.axvline(648,color='#999999',ls='--',lw=.8);aa.set_ylabel(bed+(' water fraction' if moist else ' sheath (C)'));aa.grid(alpha=.2)
ax[0,0].legend(fontsize=8);ax[0,1].legend(fontsize=8)
for aa in ax[-1]:aa.set_xlabel('Elapsed hours')
fig.suptitle('Full MF III reconstruction: numerical conservation does not imply field validation');fig.tight_layout();fig.savefig(a.out/'MFIII_Full_Record.png',dpi=160);plt.close(fig)
fig,ax=plt.subplots(2,1,figsize=(14,7),sharex=True);t,v=targets('MF_III_CL_VWC_sand',True);ax[0].plot(t[t<=648],v[t<=648],color='black',lw=1.1,label='Observed FDR')
ax[0].plot(coarse.t_h,coarse.theta_probe,color='#c54b36',label='Measured sheath, coupled soil T (4 mm)')
ax[0].plot(fine.t_h,fine.theta_probe,color='#e18c37',ls='--',label='Measured sheath, coupled soil T (2 mm)')
ax[0].plot(locked.t_h,locked.theta_probe,color='#26798e',label='Locked full soil T, baseline')
for folder in ['locked_background','locked_gravity_K','locked_phase','locked_vapour_ablations']:
 for f in sorted((NEW/folder).glob('*.json')):
    d=load(f)
    if 'mode' in d and f.with_suffix('.csv').exists():
        df=pd.read_csv(f.with_suffix('.csv'));ax[0].plot(df.t_h,df.theta_probe,lw=.8,alpha=.75,label='Locked T: '+d['mode'])
transfer=NEW/'cass_measured_sheath/sand_dry_endpoint_cass_0p01.csv'
if transfer.exists():
    d=pd.read_csv(transfer);ax[0].plot(d.t_h,d.theta_probe,color='#7540a2',ls='--',lw=1.3,label='Cass: measured sheath, evolving soil T')
ax[1].plot(coarse.t_h,coarse.temperature_probe_C,color='#c54b36',label='Coupled probe-region T');ax[1].plot(locked.t_h,locked.temperature_probe_C,color='#26798e',label='Unmeasured locked probe-region T')
ax[0].set_ylabel('Sand water fraction');ax[1].set_ylabel('Probe-region temperature (C)');ax[1].set_xlabel('Elapsed hours');ax[0].legend(loc='upper left',bbox_to_anchor=(1.015,1),ncol=1,fontsize=7,frameon=False);ax[1].legend(fontsize=8)
for aa in ax:aa.grid(alpha=.2);aa.set_xlim(0,648)
fig.suptitle('Hydraulic mechanisms under distinct temperature constraints — conditional diagnostics');fig.subplots_adjust(left=.075,right=.74,bottom=.10,top=.91,hspace=.12);fig.savefig(a.out/'Hydraulic_Mechanisms.png',dpi=160);plt.close(fig)
observed_t,observed_y=targets('MF_III_CL_VWC_sand',True)
drop=float(observed_y[0]-np.interp(648,observed_t,observed_y));summary=dict(observed_sand_drop_0_648=drop,locked_drop_from_initial=load(NEW/'locked_baseline_recovered/baseline.json')['model_drying_drop'],coupled_sheath_constrained_drop=load(OLD/'hydraulic_dry_endpoint/sand_dry_endpoint.json')['model_drying_drop'],full_thermal_runs=len(thermal),locked_modes_final_records=len(controls),mfiii_window_rows=len(windows),numerical=verification)
dump('Assessment_Summary.json',summary)
(a.out/'assessment_tables.md').write_text('# Complete thermal rerun\n\n'+table(pd.DataFrame(thermal).drop(columns=['source']))+'\n\n# MF III separate windows\n\n'+table(windows)+'\n\n# Locked-temperature hydraulic controls\n\n'+table(controls.drop(columns=['source']))+'\n',encoding='utf8')
if not a.allow_running:
    assert len(thermal)==16,('incomplete thermal set',len(thermal))
    assert len(controls)==11,('incomplete hydraulic set',len(controls))
    assert (NEW/'fine/sand_dry_endpoint.json').exists(),'fine-grid run is still active'
    assert len(windows)==54,('incomplete MF III windows',len(windows))
print(json.dumps(summary,indent=2),flush=True)
