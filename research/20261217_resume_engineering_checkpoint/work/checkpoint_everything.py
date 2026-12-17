from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shutil,subprocess,sys,re,os
import numpy as np,pandas as pd

r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
w=Path(r'C:/Users/jtani/Documents/Codex/2026-12-17/c-users-jtani-gemini-antigravity-scratch/work')
b=r/'soilsens/results/darmstadt/correction_20261217'
branch=subprocess.check_output(['git','branch','--show-current'],cwd=r,text=True).strip()
assert branch=='codex/physics-audit-corrections'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,value):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value,encoding='utf8')
def dump(p,value):write(p,json.dumps(value,indent=2,default=str))

# Preserve exact executed sources before whitespace-only EOF normalization.
for folder in ['soilsens/src/physics','soilsens/src/assessment','soilsens/experiments/darmstadt','soilsens/experiments/coupled','soilsens/tests','proposal/code/07_local_ground_model']:
 for p in (r/folder).glob('*.py'):
  q=b/'source_snapshots/angular_executed_v1'/p.relative_to(r);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
for name in ['matched_metrics.csv','sand_original_initialization.png','sand_issue_initialized.png']:
 p=b/'matched_evaluation'/name
 if p.exists():
  q=b/'matched_evaluation/history/pre_angular_checkpoint'/name;q.parent.mkdir(parents=True,exist_ok=True)
  if not q.exists():shutil.copyfile(p,q)

# Plot the completed angular corrections alongside the legacy baselines.
p=r/'soilsens/experiments/darmstadt/score_electrical_corrections.py';s=p.read_text(encoding='utf8')
s=s.replace("['transaction_verified_default4','transaction_verified_cass4','full_gain7','full_gain7_rain','full_evap_ra8','full_evap_ra25','full_evap_ra42']","['transaction_verified_default4','transaction_verified_cass4','full_gain7','full_angular8','full_angular8_integral','full_angular8_integral_ra25']")
p.write_text(s,encoding='utf8')
subprocess.run([sys.executable,str(p),'--root',str(r)],cwd=r,check=True,stdout=subprocess.DEVNULL)
shutil.copyfile(w/'correction_all_tests_angular.log',b/'numerical_tests_177.txt')

# Correct attribution for processes which imported code before later edits.
loaded={}
sets={'engineering_preflight':('before_material_policy','before_thermal_cross'), 'engineering_modes':('before_integral','atmosphere_and_transfer_v1'), 'engineering_ducted':('integral_verified_v1','integral_verified_v1')}
paths=['soilsens/src/physics/coupled.py','soilsens/src/physics/hydro.py','soilsens/src/physics/surface.py','soilsens/src/physics/environment.py','soilsens/src/physics/installation.py','soilsens/src/assessment/coupled_service.py','proposal/code/07_local_ground_model/cross_section_thermal_solver.py','proposal/code/07_local_ground_model/radial_thermal_solver.py']
for label,(first,fallback) in sets.items():
 entries={}
 for rel in paths:
  candidates=[b/'source_snapshots'/first/rel,b/'source_snapshots'/fallback/rel,b/'source_snapshots/integral_verified_v1'/rel,b/'source_snapshots/assessment_integration_v1'/rel]
  if label=='engineering_preflight' and rel.endswith('/surface.py'):candidates.insert(0,b/'source_snapshots/thermal_cross_v1'/rel)
  p=next((x for x in candidates if x.exists()),None);assert p is not None,rel
  entries[rel]={'sha256':sha(p),'exact_source':str(p.relative_to(r))}
 loaded[label]={'actual_imported_sources':entries,'scope':'Original results preserved. A long-running process may have recorded a later on-disk fingerprint instead of imported bytes; this archived-source manifest corrects execution attribution. New service captures loaded-module identity at import.'}
dump(b/'ENGINEERING_LOADED_SOURCE_MANIFEST.json',loaded)

rows=pd.read_csv(b/'matched_evaluation/matched_metrics.csv')
rows['admissible_material_scenario']=~rows['case'].eq('transfer_silt/cass_cond_gain1')
rows.to_csv(b/'matched_evaluation/matched_metrics.csv',index=False)
primary=rows[rows.window=='primary']
selection=primary[primary['case'].isin(['transaction_verified_default4/sand_reconciled_liquid_vapour','transaction_verified_cass4/sand_reconciled_liquid_vapour','full_angular8/cass_cond_gain7','full_angular8_integral/cass_cond_gain7_integral','full_angular8_integral_ra25/cass_cond_gain7_integral_rain'])]
selection.to_csv(b/'matched_evaluation/Checkpoint_Joint_Sand_Comparison.csv',index=False)

# Small user-reviewable full-record SF plot, with observables kept separate.
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
sys.path.insert(0,str(r/'proposal/code/07_local_ground_model'));import reconstruct_darmstadt as D
T,_,_,_=D.load();fig,ax=plt.subplots(2,2,figsize=(12,7),sharex=True)
sf=[]
for col,which in enumerate(['V','VI']):
 for row,(observable,field) in enumerate([('conductor','conductor_mean_C'),('protection_pipe','probe_pipe_outer_ring_C')]):
  tt,yy=D.ser_of(T,f'SF_V_VI_config_{which}_{observable}','temperature_C');ax[row,col].plot(tt,yy,'k',lw=.8,label='Measured')
  for variant,legend,color in [('legacy','Radial baseline','C0'),('16','Angular 16','C3')]:
   path=b/f'angular_sf_full/{which}_full_{variant}.csv';df=pd.read_csv(path);ax[row,col].plot(df.t_h,df[field],lw=1.,label=legend,color=color)
  ax[row,col].set_title(f'SF {which}: '+('conductor' if row==0 else 'outer pipe'));ax[row,col].set_ylabel('Temperature (C)');ax[row,col].grid(alpha=.2)
 ax[1,col].set_xlabel('Elapsed time (h)')
 for variant in ['legacy','1','8','16']:
  d=json.loads((b/f'angular_sf_full/{which}_full_{variant}.json').read_text());sf.append(dict(configuration=which,variant=variant,**{'conductor_'+k:v for k,v in d['conductor']['full'].items()},**{'pipe_'+k:v for k,v in d['pipe'].items()}))
ax[0,0].legend();fig.suptitle('Complete electrical SF thermal reconstructions; constant cross-run moisture scenario');fig.tight_layout();fig.savefig(b/'matched_evaluation/SF_Angular_Before_After.png',dpi=150);plt.close(fig)
pd.DataFrame(sf).to_csv(b/'matched_evaluation/SF_Angular_Before_After.csv',index=False)

register=pd.read_csv(b/'HYPOTHESIS_REGISTER.csv')
register.loc[register.id=='P13',['decision','evidence']]=['Implemented, independently verified; physical tradeoffs retained','Integral mean reduces analytic Gardner wetting-front error by8-13x on tested meshes. Full angular electrical sand: MAE6.7089 C/drying68.14%; rain+Ra25: MAE8.6024 C/drying77.52%. No best-MAE rejection of numerical evidence.']
extra=[dict(id='P14',hypothesis='Isothermal cable shells underestimate resistance under asymmetric surroundings',decision='Implemented polar finite-volume layers; same material/electrical inputs',evidence='SFV full conductor MAE17.6094 to7.8509 C; SFVI10.1590 to5.5434 C (16sectors). MFIII sand4.5190 C/78.235% drying with harmonic faces,6.7089 C/68.140% with integral faces. No fitted contact.',result_or_source='angular_sf_full;angular_sf_internal;full_angular8;full_angular8_integral'),dict(id='P15',hypothesis='Later disk fingerprints represent code already imported by a batch',decision='Provenance defect fixed; original outputs preserved',evidence='Import-time source identity now captured. ENGINEERING_LOADED_SOURCE_MANIFEST.json reconciles older live-edit batches to exact archived sources.',result_or_source='coupled_service.py;test_angular_cable.py')]
register=pd.concat([register[~register.id.isin(['P14','P15'])],pd.DataFrame(extra)],ignore_index=True);register.to_csv(b/'HYPOTHESIS_REGISTER.csv',index=False)

note='''\n\n## Angular thermal model and complete implementation checkpoint\n\nThe full numerical suite passes **177 tests**. Implemented optional angular finite-volume cable layers with the existing radii, conductivity, capacity and electrical losses; physical conductor hotspots and sheath observables are distinct. Uniform-boundary radial equivalence, inventory, asymmetric-sink resistance, closed mass/phase enthalpy and checkpoint geometry are verified. The conservative integral liquid-face alternative also passes independent quadrature, Jacobian and analytic transient-front checks.\n\nComplete840 h electrical MF III sand, identical24-648 h observations: historical default sheath MAE20.7369 C/drying9.4625%; Cass19.0373 C/15.5871%; angular8+published liquid gain7+conductive-reference20 C gives4.5190 C/78.2351% with harmonic mobility,6.7089 C/68.1400% with integral mobility. Integral+angular+measured rain+Ra25 reference-demand scenario gives8.6024 C/77.5204%. Numerical face-law, measurement-reference and atmospheric scenarios remain separate. No future cable temperature/moisture is supplied to these load-driven hindcasts. Historical96 h fixed-moisture thermal spin-up remains an explicit initial-state assumption; coupled-spin-up sensitivity is pending.\n\nComplete1224 h SF thermal-only reconstructions: conductor MAE SFV17.6094 to7.8509 C, SFVI10.1590 to5.5434 C at16sectors; corresponding pipe MAE4.3067 to3.8823 C and2.5744 to2.2467 C. These use constant cross-run moisture, not joint hydrothermal validation. Measured-pipe internal diagnostics remain conditional. Earlier fully coupled cold-weather SF failures remain preserved at the unchanged freezing guard. All24 earlier MF IV baseline/correction runs completed; angular MF IV transfer has not yet been executed, and large loam discrepancies remain.\n\nIntegrated72 h searches completed for reference, persistence and trained-forecast cases using the pre-angular correction options. For example, direct fixed-reference current decreases872.2723 to830.6564 A at90 C, with a complete0.25 h verification and +1 A exceedance. Persistence/trained direct limits866.6528 to826.3797 A. Ducted trained, climate-stress and pulsed-load results are saved separately. These ampacity results do not yet include angular/integral options, although those options are wired into the service and tested. One final retrospective environmental-reference evaluation may still be active at checkpoint time; it is not a completed result until its full output exists.\n\nCurrent physical alternatives remain explicit, source-labelled options; no universal calibrated model or experimental validation is claimed. Remaining priorities: angular spatial/sector convergence, coupled prehistory sensitivity, material-specific profile consolidation, full angular/integral ampacity and MF IV transfer, and unresolved cohesive-soil errors. All raw failures, historical results and source versions are preserved. See correction_20261217/CHECKPOINT_CURRENT.md and the workspace archive manifest. Main is untouched.\n'''
for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
 p=r/'soilsens'/name;raw=p.read_bytes();txt=raw.decode('utf8',errors='surrogateescape');txt=''.join(bytes([ord(c)-0xdc00]).decode('cp1252') if 0xdc80<=ord(c)<=0xdcff else c for c in txt);p.write_text(txt+note,encoding='utf8')
write(b/'CHECKPOINT_CURRENT.md','# Verified implementation checkpoint\n'+note.split('## Angular thermal model and complete implementation checkpoint',1)[1]+'\nReproduction: `python -m pytest soilsens/tests proposal/code/07_local_ground_model/test_radial_thermal_solver.py proposal/code/07_local_ground_model/test_model_step_interface.py proposal/code/07_local_ground_model/test_local_moisture_transport.py proposal/code/07_local_ground_model/test_cross_section_solver.py -q`\n\nRun requests are saved beside each MFIII result; SF runner: `python soilsens/experiments/darmstadt/sf_angular_benchmark.py --root . --out NEW_DIRECTORY --scope full`. All output directories are required to be new.\n')

# Record completed cases; do not mislabel unfinished work as successful.
cases=[]
for p in b.rglob('*.json'):
 if 'source_snapshots' in p.parts or 'runs' in p.parts or 'verification' in p.parts:continue
 try:d=json.loads(p.read_text(encoding='utf-8-sig'))
 except (json.JSONDecodeError,PermissionError):continue
 if not isinstance(d,dict) or d.get('status') not in ['ok','failed','unresolved_thermal_bracket']:continue
 if not ('case' in d or 'name' in d or 'station' in d):continue
 cases.append(dict(record=str(p.relative_to(r)),name=d.get('case',d.get('name',p.stem)),status=d['status'],completed_end_h=d.get('completed_end_h'),requested_end_h=d.get('requested_end_h',d.get('horizon_h')),scope=d.get('scope',''),error=d.get('error')))
pd.DataFrame(cases).to_csv(b/'CHECKPOINT_CASE_REGISTER.csv',index=False)
pending=b/'engineering_modes/observed_future_single_direct_corr.json'
dump(b/'CHECKPOINT_ACTIVITY.json',dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),pending_case='observed_future_single_direct_corr' if not pending.exists() else None,pending_scope='Final retrospective reference, not a causal forecast. Existing process may complete after this checkpoint.',resume_command='python soilsens/experiments/coupled/corrected_engineering.py --root . --out NEW_DIRECTORY --set modes --mode observed_future',solver_defaults='Legacy-compatible defaults; corrections are explicit options',numerical_tests=177,field_validation_claimed=False))

# Normalize only code EOF whitespace; executed bytes remain in source snapshots.
paths=subprocess.check_output(['git','diff','--name-only'],cwd=r,text=True).splitlines()+subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=r,text=True).splitlines()
for rel in paths:
 if rel.endswith('.py') and rel.startswith(('soilsens/src/','soilsens/tests/','soilsens/experiments/','proposal/code/')):
  p=r/rel;raw=p.read_bytes();ending=b'\r\n' if b'\r\n' in raw else b'\n';p.write_bytes(raw.rstrip(b' \t\r\n')+ending)

# Preserve every workspace intermediate (apart from rebuildable runtime caches).
archive=r/'research/20261217_electrical_corrections_checkpoint';write(archive/'.gitattributes','* -text -diff -whitespace\n');manifest=[]
for p in sorted(w.rglob('*')):
 if not p.is_file() or '__pycache__' in p.parts or '.pytest_cache' in p.parts or p.suffix in ['.pyc','.tmp']:continue
 data=p.read_bytes();digest=hashlib.sha256(data).hexdigest()
 if re.search(rb'(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{60,}|sk-proj-[A-Za-z0-9_-]{40,})',data):raise RuntimeError('Potential credential in workspace archive: '+str(p.name))
 q=archive/'work'/p.relative_to(w);q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(data);manifest.append(dict(source=str(p),path=str(q.relative_to(r)),bytes=len(data),sha256=digest))
dump(archive/'manifest.json',manifest)
write(archive/'README.md','# Electrical correction workspace checkpoint\n\nExact-byte snapshot of task intermediates, scripts, successful/failed numerical logs and analysis files. The manifest identifies each original workspace path, repository path, byte count and SHA256. Rebuildable Python/pytest caches and transient .tmp files are excluded. The authoritative scientific outputs are under soilsens/results/darmstadt/correction_20261217; earlier checkpoints remain separately preserved.\n')
print(json.dumps(dict(branch=branch,workspace_files_preserved=len(manifest),workspace_bytes=sum(x['bytes'] for x in manifest),completed_case_records=len(cases),last_case_complete=pending.exists(),tests=177)))
