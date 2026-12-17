"""Current V4 traceability: adopted implementation versus executed evidence versus gaps."""
from pathlib import Path
import json,datetime,inspect,sys,hashlib
import pandas as pd,numpy as np
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218';OLD=R/'soilsens/results/framework_20261217'


def main():
 matrix=pd.read_csv(OLD/'consolidated/V4_Current_Requirement_Register.csv').fillna('')
 scope=json.loads((B/'FINAL_RESULTS_SCOPE.json').read_text()) if (B/'FINAL_RESULTS_SCOPE.json').exists() else {}
 tests=json.loads((B/'CURRENT_VERIFICATION.json').read_text())['tests_passed']
 for i,row in matrix.iterrows():
  text=row['requirement'];matrix.loc[i,'final_adoption_impact']='Preserved original scope; see EVIDENCE_IMPACT_REGISTER.csv'
  if '45whole-horizon' in text:
   matrix.loc[i,'status']='completed45requests_36valid_9refused'
   matrix.loc[i,'limitation']='All45terminal;9wet-end thermal-property support refusals. Four complete nine-mode screening groups; model-reference currents only.'
  elif 'Forecast-derived currents replayed' in text:
   matrix.loc[i,'status']='completed32full_horizon_replays'
   matrix.loc[i,'limitation']='Model-reference exceedance checks; no measured ampacity/safety certification.'
  elif 'Rainfall surface resolution' in text:
   matrix.loc[i,'status']='production_pointwise_verified_reference840h_'+('complete' if scope.get('physical_reference840h_complete') else 'pending')
   matrix.loc[i,'evidence']+='; soilsens/tests/test_final_design.py; soilsens/results/final_design_20261218/Final_Darmstadt_Matched_Metrics.csv'
   matrix.loc[i,'limitation']='Production correction adopted; moisture-front sensitivity and atmospheric-demand scenario remain. Full-period score only after completed840h.'
  elif 'Exact sources, commands' in text:
   matrix.loc[i,'status']='final_source_frozen_verified'+str(tests)+'_targeted_stage'
   matrix.loc[i,'limitation']='No UI changes or main merge. Source-bound journals, correction-branch pushes and explicit final/legacy evidence scope.'
  elif 'Declared native-moisture' in text:
   matrix.loc[i,'evidence']+='; soilsens/results/final_design_20261218/Final_Matched_Equivalence.csv'
  elif 'Matched surface-enabled rain' in text:
   matrix.loc[i,'final_adoption_impact']='Production full72h equivalents in Final_Matched_Equivalence.csv; Epot0 remains an explicit scenario.'
 matrix['final_design_id']='consolidated_design_20261218_v1'
 matrix.to_csv(B/'FINAL_V4_TRACEABILITY.csv',index=False)
 sys.path.insert(0,str(R));from soilsens.src.assessment import final_design as F,coupled_service as S
 from soilsens.src.physics.environment import Environment
 defaults={k:v.default for k,v in inspect.signature(F.assess_final).parameters.items() if v.default is not inspect.Parameter.empty and k!='installation'}
 # Source-derived actual default geometry is provided for review, never inferred from a plot.
 t=np.arange(-96.,73.);env=Environment(t,np.full((5,len(t)),20.),np.full((5,len(t)),.1),np.zeros(len(t)),'persistence')
 from soilsens.src.assessment.physics_profiles import resolve_physics_profile
 options,_=resolve_physics_profile('sand_closed_reference_v2',{})
 casekeys=set(inspect.signature(S.build_case).parameters);cfg,hmap=S.build_case(env,**{k:v for k,v in options.items() if k in casekeys})
 (B/'DEFAULT_INSTALLATION_GEOMETRY.json').write_text(json.dumps(dict(case_id=cfg['case_id'],installation=cfg['installation'],cable_types=cfg['cable_types'],materials=cfg['materials'],domain=cfg['domain'],hydraulic_map=hmap,scope='Actual builder geometry/material definitions if installation values are omitted; not a station-specific installation. Recommended research requests explicitly declare arrangement. Environmental20C/.1dummy values are only for extraction, not an executed result. Native thermal Johansen parameters remain declared approximations; hydraulic sand curves are a separate native proxy. Actual initialized states follow the selected profile and accepted state files, not unused template scenario values.'),indent=2))
 rec=F.design_manifest();rec['api_default_arguments']=defaults;rec['effective_numerical_defaults']=dict(constant_search_dt_h=1.,constant_verification_dt_h=.25,waveform_search_dt_h=1.,waveform_verification_dt_h=.125,fixed_constant_dt_h=.25,fixed_waveform_dt_h=.125)
 rec['geometry_definition']='DEFAULT_INSTALLATION_GEOMETRY.json';rec['recommended_evaluation_installation']='Explicit single_direct in the matched engineering benchmark; other supported arrangements have separately labelled representative results.'
 rec['recommended_api_source_sha256']=hashlib.sha256(Path(F.__file__).read_bytes()).hexdigest()
 (B/'RECOMMENDED_CONFIGURATIONS.json').write_text(json.dumps(rec,indent=2,default=str))
 (B/'FINAL_V4_SCOPE.json').write_text(json.dumps(dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),requirements=len(matrix),retraining_required=False,reason='No adopted input/feature/target/training change. Selected checkpoint/scaler retained.',remaining=['Cohesive-soil temperature accuracy and experimentally unknown prehistory','Station-specific native hydraulic/thermal descriptors; Pierre unsupported','Wet-end measured-property support refusals at Montrose','Fully converged wetting fronts and atmospheric-demand forcing','Prospective field cable/ampacity validation','Complete V4 material/climate/installation factorial and probabilistic physical uncertainty','Full direct LightGBM720-regressor representation, static site descriptors, capped-run convergence and all-development refit'],scope='Final design consolidation does not erase incomplete original V4 scope or scientific accuracy limits.'),indent=2))
 print('FINAL_V4_TRACEABILITY_AND_ACTUAL_DEFAULT_GEOMETRY_WRITTEN')


if __name__=='__main__':main()
