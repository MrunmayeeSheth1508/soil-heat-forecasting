"""Executable evidence register: distinguish completed experiments and open scope."""
from pathlib import Path
import json,datetime
import pandas as pd
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';O=B/'consolidated'


def main():
 rows=[]
 def add(priority,section,requirement,status,evidence,limitation):
  paths=[p if p.startswith('soilsens/') else 'soilsens/results/framework_20261217/'+p for p in evidence]
  assert all((R/p).exists() for p in paths),(requirement,paths)
  rows.append(dict(priority=priority,V4_section=section,requirement=requirement,status=status,evidence='; '.join(paths),limitation=limitation))
 add(1,'22.2;23.1','Archive QC, physical masks and time alignment','completed_audit',['audit/FRAMEWORK_AUDIT.json'],'QC audit is not sensor calibration.')
 add(1,'24.6.2;24.6.6','Purged chronology and development-only preprocessing','implemented_and_executed',['training/split_manifest.json','soilsens/src/forecasting/causal_features.py'],'Retrospective2018–2021 evaluation was already familiar; not prospective confirmation.')
 add(1,'24.6.3;24.6.5','GRUV1–V4 three-seed training and nested feature ablations','completed_bounded_runs',['training','consolidated/Three_Seed_Metrics.csv'],'Some runs hit epoch cap. No all-development final refit or convergence guarantee.')
 add(1,'24.6.2;24.6.7','Original measurement masks and ages','executed_separate_negative_study',['observation_mask_study'],'Twelve new fits not promoted after worse development scores; static site features remain absent.')
 add(1,'24.6.4','LightGBM comparator','completed_adapted_representation',['consolidated/Forecast_Overall.csv'],'Eight lead anchors/80regressors; direct720regressor specification remains unexecuted.')
 add(1,'24.6.6','Blocked temporal and excluded-station transfer','completed_declared_folds',['blocked_generalization','consolidated/Blocked_Geographic_Summary.csv'],'Two temporal folds; six-station exclusion. Not universal geographic transfer.')
 add(1,'24.6.6;24.6.7','Original716events,99clusters and paired benchmark','completed_retrospective_comparison',['consolidated/Original716_Updated_Baseline_Comparison.csv','consolidated/Original716_Scope.json'],'Operational environmental conduction and future-boundary RECON remain distinct.')
 add(1,'22.6;24.6.5','Joint learned moisture versus persistence moisture','completed_comparison',['consolidated/Forecast_Overall.csv','consolidated/Fixed_Current_Matched_Summary.csv'],'Learned moisture does not consistently beat persistence; PM/VM carry distinct provenance.')
 add(1,'22.7','Forecast uncertainty through engineering model','completed12scenario_paths',['latest_forecast_uncertainty/COMPLETED.json'],'Empirical paired development residuals, not physical uncertainty or ampacity confidence interval.')
 add(0,'16.2;16.3;22.3','Cable losses, multilayer storage, angular thermal spreading','implemented_and_numerically_verified',['soilsens/src/physics/angular_cable.py','CURRENT_VERIFICATION.json'],'General screen/dielectric losses remain unsupported where the construction requests them.')
 add(0,'16.5;16.6;16.7','Moisture properties, dry tail, liquid/vapour conservation','implemented_with_material_scope',['soilsens/src/physics/coupled.py','soilsens/src/physics/hydro.py','soilsens/src/assessment/physics_profiles.py'],'Sand-specific Cass/gain7/decomposition are explicit study assumptions, not universal defaults.')
 add(0,'16.7;22.3','Apparent/conductive conductivity convention','tested_scenario_not_identified',['soilsens/tests/test_conductivity_convention.py'],'Reference20C is an explicit measurement-temperature scenario; material-specific convention remains uncertain.')
 add(0,'20;22.3','MFIII sand electrical heating and drying','completed_original_initialization_controls',['consolidated/Numerical_Convergence.csv','consolidated/Darmstadt_Surface_Matched.csv'],'Closed-water1mm64sector5.78C/76.5% is distinct from rainfall and issue-water conditioning.')
 add(0,'20;22.3','MFIII silt and loam discrepancies','unresolved_physical_accuracy',['consolidated/MFIV_All_Material_Results.csv','PRIORITY_STATUS_CURRENT.md'],'Silt/loam errors are not solved by sand-specific coefficients or matched model-reference forecasting scores.')
 add(0,'20;22.3','MFIV constant/variable conductor transfer','completed12supplied_configurations',['consolidated/MFIV_All_Material_Results.csv'],'Constant-load silt/loam remain inaccurate; observational matching convention and hotspot sensitivity stay explicit.')
 add(0,'20;22.3','SF V/VI conductor and pipe; conditional versus full','completed_archived_experiments_consolidated',['consolidated/SF_Angular_Observable_Results.csv','consolidated/SF_Evidence_Scope.json'],'Full thermal runs use specified cross-run moisture; conditional runs supply future measured pipe temperature. Not all SF errors are below4C.')
 add(0,'16.4;22.3','Full840h cable spatial/angular/timestep controls','completed_declared_controls',['consolidated/Numerical_Convergence.csv'],'Does not imply every material/domain/installation is converged.')
 add(0,'16.7;22.3','Rainfall surface resolution and local evaporation','partial_convergence',['consolidated/Cellwise_Surface_Convergence.csv','consolidated/Cellwise_Surface_Matched.csv'],'10/20mm840h runs complete; moisture-front sensitivity remains.15minute control is separately tracked. Experimental boundary variant is isolated.')
 add(0,'22.4;22.7','Prior-loading and warm-up sensitivity','completed_representative_scenarios',['soilsens/results/darmstadt/continuation_20261217/matched_evaluation'],'48/96/144h initialization effects are not forecast uncertainty; unknown experimental prehistory remains.')
 add(0,'22.4','Declared native-moisture initialization time','corrected_and_verified',['INITIALIZATION_CORRECTION_COMPLETED.json','CURRENT_VERIFICATION.json'],'Unused older override history formerly shifted the controlled peak by0.643429C; after correction the discrepancy is0.0C. Issued exact-window population remains unchanged.')
 add(2,'22.2;22.4','Pierre station material and porosity reconciliation','unresolved_station_assignment',['audit/FRAMEWORK_AUDIT.json','PRIORITY_STATUS_CURRENT.md'],'Clay-rich station is not identified by Darmstadt sand proxy; missing density/porosity cannot be invented.')
 add(2,'16.7;22.5','Bounded nested work, rollback, durable restart and corruption redo','implemented_and_verified',['interruption_redo/CLEAN_REDO_COMPLETED.json','interruption_redo/POST_REDO_INTEGRITY.json','CURRENT_VERIFICATION.json'],'Refusals and unresolved thermal brackets never become successful currents.')
 add(3,'22.6','Distinct forecasts with matched observed histories','frozen_and_verified',['engineering_population/protocol.json','consolidated/PROGRESS_SCOPE.json'],'20stratified cases become14input-admissible and12supported nine-mode fixed comparisons.')
 add(3,'22.6','Full72h fixed-current matched population','completed126assessments',['consolidated/Fixed_Current_Matched_Complete_Cases.csv','consolidated/Fixed_Current_Matched_Summary.csv'],'108successes,18wet-property-range refusals. Model-reference differences, not measured cable error.')
 progress_frame=pd.read_csv(O/'Ampacity_45_Register.csv');progress=dict(completed=int(progress_frame.status.ne('pending').sum()),successful=int(progress_frame.status.eq('ok').sum()))
 add(3,'16.8;22.5','45whole-horizon ampacity searches',f"active_{progress['completed']}_complete_{progress['successful']}_successful",['AMPACITY_PROGRESS.json','consolidated/Ampacity_45_Register.csv'],'Retain all failed/pending cases. Five bounded workers; refined brackets and +1A checks required.')
 add(3,'22.5;22.6','Forecast-derived currents replayed under observed environment','active_complete_receipts_only',['consolidated/Ampacity_Replay_Progress.csv'],'Retrospective model-reference limit exceedance, not measured ampacity or safety certification.')
 add(4,'16.8;22.5','Declared fixed waveform actually applied','corrected_and_tested',['soilsens/src/assessment/coupled_service.py','verification_fixed_waveform.txt','fixed_waveform_engineering/COMPLETED.json'],'Frozen constant-load population retains the exact old service bytes; no journal identity is weakened.')
 cyclic=B/'waveform_current_search/COMPLETED.json'
 add(4,'16.8;22.5','Whole-horizon cyclic multiplier limit','completed_'+json.loads(cyclic.read_text())['status'] if cyclic.exists() else 'active',['waveform_current_search/protocol.json'],'Fixed750A-RMS cyclic trajectories are diagnostic proposed loads, not permissible ratings.')
 fine=B/'waveform_fine_postverification/COMPLETED.json'
 add(4,'16.8;22.3;22.5','7.5minute postverification of rated waveform','completed_'+json.loads(fine.read_text())['rating_check_status'] if fine.exists() else 'active',['soilsens/experiments/coupled/waveform_fine_postverification.py'],'If the finer check exceeds90C, the original current is not declared finer-verified; a separate refined search is preserved.')
 add(4,'17;22.6','Single, trefoil, ducted and two-circuit geometry; catalogue sizes','completed_representative_scenarios',['additional_engineering/COMPLETED.json','additional_engineering/summary.csv'],'One frozen environment and declared sand installation; not a complete factorial material/installation matrix.')
 add(4,'17;22.5','Two-circuit whole72h permissible current','completed_verified_search',['additional_engineering/two_circuits_rating/COMPLETED.json'],'523.548A per conductor;90C criterion; specified construction and assumed prior load.')
 add(4,'17;22.6','Circuit-spacing effect with controlled trench/domain','completed_controlled_comparison',['controlled_spacing/COMPLETED.json','controlled_spacing/summary.csv'],'450A/conductor; gap0.3→0.6m changes peak−4.149C. Combined default-trench scenario remains separate.')
 add(4,'16.7;22.6','Thermal/liquid/vapour feedback ablations','completed_latest_forecast_scenarios',['engineering_transport_ablations/COMPLETED.json','engineering_transport_ablations/summary.csv'],'Entire prehistory follows each ablation. Conductive-reference convention retained; no latent contribution added back.')
 rain=B/'rainfall_engineering/COMPLETED.json'
 add(4,'16.7;22.4;22.6','Matched surface-enabled rain information experiment','completed_attempts' if rain.exists() else 'active',['rainfall_engineering/protocol.json'],'Same2cm grid and observed history. Future rain is unavailable in deployable GRU mode; observed with/without rain isolates rain information. Epot0is explicit, not measured evaporation.')
 add(4,'22.6;22.7','Full material/climate/initial-state factorial and uncertainty','partial',['PRIORITY_STATUS_CURRENT.md'],'Representative historical scenarios exist; no complete current matched matrix or probabilistic physical uncertainty.')
 add(5,'21.1;24.5','Preserve original inverse-soil research and negative findings','preserved',['V4_source_text.txt'],'Identifiability failures and original inverse-study results are not replaced by forecasting scores.')
 add(5,'23.1;24.4','Exact sources, commands, accepted states and branch checkpoints','implemented_active_checkpoints',['FOLLOWUP_EXECUTION_CHECKPOINT.json','frozen_assessment_service/manifest.json'],'Live working tree changes during computation. Main is never merged; final synthesis remains open.')
 frame=pd.DataFrame(rows);frame.to_csv(O/'V4_Current_Requirement_Register.csv',index=False)
 text=['# V4 current evidence register','',f'Generated UTC: {datetime.datetime.now(datetime.timezone.utc).isoformat()}. Completed experiments, physical accuracy and remaining scope are separate.','',
  '| Priority | V4 | Requirement | Current status | Limitation |','|---|---|---|---|---|']
 for row in rows:text.append('| '+ ' | '.join(str(row[key]).replace('|','/') for key in ['priority','V4_section','requirement','status','limitation'])+' |')
 text.extend(['','The CSV contains checked evidence paths for every row. Current counts remain in AMPACITY_PROGRESS.json. No incomplete prefix is scored; historical reports/results remain preserved.'])
 (O/'V4_Current_Requirement_Register.md').write_text('\n'.join(text),encoding='utf8')
 print('CHECKED_REQUIREMENTS',len(rows))


if __name__=='__main__':main()
