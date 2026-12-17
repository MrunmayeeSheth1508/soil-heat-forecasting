from pathlib import Path
import hashlib,json,csv,subprocess,platform,re,shutil,difflib,zipfile
import numpy as np
import pandas as pd
BASE=Path.cwd();W=BASE/'work/implementation';OUT=BASE/'outputs'
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
ORIGINAL=Path(r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting')

def collect():
    rows=[]
    groups=['darmstadt_frozen_thermal','darmstadt_corrected_thermal','darmstadt_corrected_coupled_72',
            'darmstadt_frozen_coupled_648','darmstadt_corrected_coupled_648','prescribed_refuse','prescribed_clip',
            'prescribed_sand_4mm','prescribed_sand_2mm','issue_state_coupled','history_720h','top_zero_flux']
    groups += [str(p.relative_to(W)).replace('\\','/') for folder in ['sensitivity','coupled_sensitivity'] for p in sorted((W/folder).iterdir()) if p.is_dir()]
    for group in groups:
        for p in sorted((W/group).glob('*.json')):
            if p.name.endswith('_config.json') or p.name in ('status.json','INVALIDATED.json'):continue
            row=json.loads(p.read_text(encoding='utf8'))
            if 'bed' not in row:continue
            row['study']=group;row['raw_result']=str(p.relative_to(W)).replace('\\','/')
            if 'frozen' in group:
                row['max_energy_residual_J_per_m']=None;row['max_mass_residual_rel']=None
                row['conservation_diagnostics_available']=False
            row.setdefault('warm_h',96.);row.setdefault('warmup_water','evolve')
            row.setdefault('prescribed_policy',None)
            row['physics_input_scope']='retrospective MF_III same-run inputs; no fitted parameters'
            rows.append(row)
    frame=pd.DataFrame(rows)
    for name in frame.columns:
        if any(isinstance(x,(dict,list)) for x in frame[name]):frame[name]=frame[name].map(lambda x:json.dumps(x,sort_keys=True) if isinstance(x,(dict,list)) else x)
    frame.to_csv(OUT/'Stage_3_Experiment_Summary.csv',index=False)
    (OUT/'Stage_3_Experiment_Results.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
    return frame,groups

def provenance():
    records=[]
    def add(parameter,value,unit,basis,source,limitation=''):
        records.append(dict(parameter=parameter,value=value,unit=unit,basis=basis,source=source,limitation=limitation))
    add('experiment','MF_III_CL / configuration II','identifier','measured/source mapping','Workbook MF_III_CL and MF_III_CL_LOAD_II; primary Figure 11','Not MF_IV or SF_V_VI')
    add('energised MV cables',6,'cables','source interpretation','Primary paper configuration II; V4 20.11','Passive LV inclusions omitted')
    add('field transverse width',6,'m','sourced','Primary Figure 2, Section A-B','Symmetric placement of model domain around group is an approximation')
    add('longitudinal section length',3.5,'m','sourced','Primary section 2.1.1 and Figure 2','Not transverse bedding width')
    add('replaced bedding depth',2.5,'m','sourced','Primary section 2.1.1','Native sand below')
    add('clear trefoil gap',.07,'m','figure-derived','Primary Figure 2 lower configuration-II dimension','Exact survey coordinates unavailable')
    add('upper cable underside',.65,'m','figure interpretation','Primary Figure 2 depth arrow','Reference point is not defined as surveyed centre depth')
    add('configuration-II lower row offset',.20,'m','figure-derived','Primary Figure 2 vertical dimension','Taken between bundle depth levels')
    add('nominal MV centroid depth',.823,'m','derived scenario','Approximate lower underside .85 m minus trefoil centroid-to-underside distance','Depth sensitivity +/- .03 m executed; exact coordinates unavailable')
    add('MV outer diameter',.034,'m','sourced','Primary Table 1 and Figure 2','Approximate quoted diameter')
    add('MV conductor area',150e-6,'m2','sourced','Primary Table 1','Aluminium')
    add('MV DC resistance at 20 C',.206e-3,'ohm/m','sourced','Primary Table 1; existing MV150 source configuration','No heat multiplier applied')
    add('MV resistance temperature coefficient',.00403,'1/K','assumed','Existing aluminium reference assumption','Not independently measured for the test cable')
    add('MV skin/proximity factor',.0034,'dimensionless','derived','Primary Table 3, (0.22+0.11)/97.02','Constant reduced factor, not an electromagnetic solution')
    add('MV screen and dielectric heating',0,'W/m or factor','sourced experimental omission','Primary section 2.1.3: below 20 V, open screens','Do not transfer this to normal-voltage utility cases')
    add('MV conductor radius',.0069,'m','derived approximation','sqrt(150 mm2/pi), rounded','Stranding geometry not resolved')
    add('MV insulation outer radius',.0145,'m','derived approximation','34 mm OD less jacket thickness, existing reconstruction','Semiconductor/screen construction simplified')
    add('polymer thermal resistivity',3.5,'K m/W','assumed','Existing reconstruction material values','No measured cable-layer conductivity provided')
    add('2D solid heat-capacity reference',30,'C','reduced approximation','V4 16.6-16.7','Not full temperature-dependent solid enthalpy')
    for bed in ['sand','silt','loam']:
        p=W/'issue_state_coupled'/f'{bed}_reconciled_liquid_vapour.json'
        if p.exists():
            j=json.loads(p.read_text());add(f'{bed} initial local moisture',j['theta_initial_bed'],'m3/m3','measured point / assumed field','First valid same-run near-cable sensor at hour 0','Uniform bedding extension is not a measured spatial field')
    add('native initial moisture',.1305333,'m3/m3','measured point / assumed field','First valid same-run undisturbed sand sensor','Not undisturbed silt/loam; uniform extension below bedding assumed')
    for bed,phi in [('sand',.391),('silt',.356),('loam',.364),('fbf',.404)]:add(f'{bed} porosity',phi,'m3/m3','sourced','V4 16.7 / Darmstadt basic bedding properties')
    add('retention and K','same-material measured curves','table','measured with processing','Material_Curves.csv; monotone smoothing and anchored continuation','Dry/wet continuation and minimum slope are assumptions; exposure now recorded')
    add('residual moisture',.001,'m3/m3','assumed','Declared HydraulicMaterial default','Not identified from the thermal experiment')
    add('vapour tortuosity',.66,'dimensionless','assumed','Declared reduced model / V4','Not fitted')
    add('thermal vapour enhancement',4.,'dimensionless','assumed','Declared reduced model / V4','Not fitted')
    add('vapour specific heat',1850,'J/(kg K)','assumed constant','Reduced conservative energy formulation','Liquid-at-0-C enthalpy reference; L20=2.45e6 J/kg')
    add('warm-up',96.,'h','scenario','First recorded current held, initial background extrapolated','Months of actual prehistory unavailable; 720 h thermal sensitivity executed')
    add('warm-up water state','fixed or evolved, explicitly labelled','policy','scenario','Issue-consistent final cases use fixed liquid moisture during thermal warm-up','Evolved-water studies back-extrapolate the hour-0 observation and are labelled separately')
    add('thermal surface','recorded air temperature','C','measured proxy / assumption','MF_III weather block','No atmospheric energy balance')
    add('deep temperature boundary','mean recorded 0.8 m soil temperature','C','assumption using same-run data','MF_III weather block','Not a measured 3 m series')
    add('hydraulic boundaries','closed','policy','reduced baseline','V4 continuation contract','Rain and evaporation omitted in this reconstruction')
    add('nominal moisture probe','x=0; y=centroid-0.10 m; mean within 0.03 m','geometry','assumed','Paper: about 10 cm from/between trefoils; V4 offset diagnostic','Exact coordinates/support unpublished; +/-3 cm vertical probes retained')
    add('sheath observable','outer cable surface; mean over 6, individual range retained','C','source-consistent approximation','Primary Pt100 on sheath; V4 exterior observable','Which particular cable/angle was measured is unavailable')
    add('evaluation interval','24 through 648','h','frozen evaluation window','V4 20.11-20.12','3716 serial temperature observations per full-window case; not independent experiments')
    add('prescribed-moisture intervention','same-run near-cable theta within 10 cm of each cable surface','field','diagnostic scenario','Measured FDR series; prescribed radial zone','Future target information; external mass/enthalpy exchange; not a moisture forecast or validation')
    with (OUT/'Stage_3_Parameter_Provenance.csv').open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(records[0]));wr.writeheader();wr.writerows(records)

def plots():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    data=ROOT/'SoilSens_Ampacity_Dataset'
    temperatures=pd.read_csv(data/'02_Electricity_and_Cables/Experimental_Temperatures.csv',low_memory=False)
    moisture=pd.read_csv(data/'01_Soil_and_Climate/Darmstadt_Soil_Moisture.csv',low_memory=False)
    fig,ax=plt.subplots(3,2,figsize=(12,10),sharex=True)
    for i,bed in enumerate(['sand','silt','loam']):
        t=temperatures[temperatures.sensor_id==f'MF_III_CL_sheath_{bed}'];t=t[(t.elapsed_time_h>=0)&(t.elapsed_time_h<=648)]
        ax[i,0].plot(t.elapsed_time_h/24,t.temperature_C,color='black',lw=1,label='Measured sheath')
        th=pd.read_csv(W/'sensitivity/mesh_0p006'/f'{bed}_reconciled_thermal_only.csv')
        cp=pd.read_csv(W/'issue_state_coupled'/f'{bed}_reconciled_liquid_vapour.csv')
        ax[i,0].plot(th.t_h/24,th.T_sheath_model_C,color='#c47219',lw=1,label='Fixed-moisture thermal')
        ax[i,0].plot(cp.t_h/24,cp.T_sheath_model_C,color='#087f8c',lw=1,label='Coupled, issue-state moisture')
        pp=W/('prescribed_sand_2mm' if bed=='sand' else 'prescribed_refuse')/f'{bed}_reconciled_prescribed.csv'
        if pp.exists():
            pr=pd.read_csv(pp);ax[i,0].plot(pr.t_h/24,pr.T_sheath_model_C,color='#8b4a9b',lw=1,label='Prescribed moisture diagnostic')
        m=moisture[moisture.sensor_id==f'MF_III_CL_VWC_{bed}'];m=m[(m.elapsed_time_h>=0)&(m.elapsed_time_h<=648)]
        theta=m.volumetric_water_content_pct.to_numpy(float)/100
        theta[(theta<=0)|(theta>1)]=np.nan
        ax[i,1].plot(m.elapsed_time_h/24,theta,color='black',lw=1,label='Measured near-cable moisture')
        ax[i,1].plot(cp.t_h/24,cp.theta_probe_model,color='#087f8c',lw=1,label='Coupled nominal probe')
        lower=cp[['theta_probe_above','theta_probe_model','theta_probe_below']].min(axis=1)
        upper=cp[['theta_probe_above','theta_probe_model','theta_probe_below']].max(axis=1)
        ax[i,1].fill_between(cp.t_h/24,lower,upper,color='#087f8c',alpha=.16,label='Probe offsets +/-3 cm')
        ax[i,0].set_ylabel(f'{bed.title()} temperature (C)');ax[i,1].set_ylabel(f'{bed.title()} moisture (m3/m3)')
        for col in range(2):ax[i,col].grid(alpha=.2);ax[i,col].set_xlim(0,27)
    for col in range(2):ax[0,col].legend(fontsize=7,loc='best');ax[-1,col].set_xlabel('Days since record start')
    fig.suptitle('MF_III configuration II: corrected numerics, untuned reconstruction\nDifferent model assumptions remain; prescribed moisture uses measured target information',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.95));fig.savefig(OUT/'Stage_3_MFIII_Comparison.png',dpi=180);plt.close(fig)

if __name__=='__main__':
    frame,groups=collect();provenance();plots()
    print(json.dumps({'MFIII_cases':len(frame),'status_counts':frame.status.value_counts().to_dict(),'groups':len(groups)},indent=2))
