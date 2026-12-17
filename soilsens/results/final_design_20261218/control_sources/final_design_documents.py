"""Publish adoption state and explicit historical-evidence impact decisions."""
from pathlib import Path
import json,datetime,shutil
import pandas as pd
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/final_design_20261218';OLD=R/'soilsens/results/framework_20261217'


def main():
 verification=json.loads((B/'CURRENT_VERIFICATION.json').read_text())
 from importlib import import_module
 import sys;sys.path.insert(0,str(R));F=import_module('soilsens.src.assessment.final_design')
 (B/'RECOMMENDED_CONFIGURATIONS.json').write_text(json.dumps(F.design_manifest(),indent=2))
 entries=json.loads((B/'DESIGN_ADOPTION_REGISTER.json').read_text())
 for row in entries:
  if row['id'] in ['D09','D10','D28']:
   row.update(implemented=True,verified=True,integrated=True,enabled=True)
   row['evidence']+='; final_design_20261218/full_verification.txt and test_final_design.py (production/operator/API verification; long revalidation separately tracked)'
   row['final_adoption_decision']=row['final_adoption_decision'].replace('PROMOTE from runtime patch','Adopted from runtime patch').replace('Implement one recommended API','Implemented one recommended API')
 (B/'DESIGN_ADOPTION_REGISTER.json').write_text(json.dumps(entries,indent=2));pd.DataFrame(entries).to_csv(B/'DESIGN_ADOPTION_REGISTER.csv',index=False)
 impacts=[]
 def add(group,status,reason,action,paths):impacts.append(dict(evidence_group=group,status=status,reason=reason,final_use=action,paths=paths))
 add('Environmental forecasting: all seeds, folds, baselines, original716events','valid_unchanged','No forecast input, target, feature, chronology, scaler, model or loss changed in adoption.','Reuse with original retrospective/development scope; no retraining.','framework_20261217/training; blocked_generalization; forecast_evaluation; Forecast_Overall.csv; Original716_Updated_Baseline_Comparison.csv')
 add('Original inverse-soil research','valid_historical_negative_evidence','Final surface/API corrections do not identify inverse properties.','Preserve identifiability and causal limitations.','proposal; research; framework_20261217/consolidated/V4_Current_Requirement_Register.csv')
 add('Closed-water MFIII fine spatial/angular controls and material transfers','valid_operator_unchanged','Coupled heat, angular and integral constitutive operators unchanged. Hydro change is confined to surface-flux accounting; no surface attached in these cases.','Reuse versioned measured-experiment evidence; original and issue-conditioned initialization remain distinct.','framework_20261217/MFIV_All_Material_Results.csv; darmstadt/resumed_20261217; darmstadt/continuation_20261217')
 add('SF conductor/pipe reconstructions','valid_conditional_scope','Thermal cable/layer operators unchanged; these are thermal/declared-moisture or measured-pipe-conditioned configurations.','Reuse as transfer/conditional evidence, never relabel as final coupled weather prediction.','framework_20261217/SF_Angular_Observable_Results.csv')
 add('45-request closed-surface rating population /126fixed /32replays','requires_representative_equivalence','No surface flux; declared exact96h history unaffected by native time fix. New API changes source identity and provenance, not these closed operators.','Retain as final-compatible screening benchmark only after new complete trajectory equivalence. Do not relabel32sector reference or field ampacity.','framework_20261217/engineering_population')
 add('Surface row-mean evaporation results','superseded_for_final_design','Row mean imposes evaporation on dry cells beside moist cells; production now uses local accepted state.','Historical controls only; retain failed and negative results.','framework_20261217/physical_surface; physical_surface_v2; surface_timestep_screen')
 add('Runtime-patched pointwise full840h and rain engineering','requires_production_equivalence','Production promotes the same local stress law and area accounting. Actual top-material routing is now explicit; heterogeneous cases can change.','Compare full matched production trajectories and original masks; do not migrate old journal signatures.','framework_20261217/local_surface_10mm_full; local_surface_20mm_full; local_surface_20mm_quarter; rainfall_engineering')
 add('Unused extra-history native initialization','invalidated_affected_initialization','Old code used earliest buffer time rather than declared -pre_h. Exact-window cases unaffected.','Corrected full-buffer/cropped full72h tests plus saved old0.643429C diagnostic.','framework_20261217/INITIALIZATION_CORRECTION_COMPLETED.json; final_design_20261218/engineering/initialization48_*')
 add('Historical fixed waveform ignoring declared shape','invalidated_runner_defect','Identical constant loading is not the declared variable loading.','Retain invalidation audit; use corrected complete waveform cases and finer verification.','framework_20261217/Fixed_Waveform_Historical_Audit.csv; fixed_waveform_engineering; waveform_current_search; waveform_fine_postverification')
 add('Historical persistence/GRU sharing forecasts','invalidated_runner_defect','Forecast labels did not identify distinct environmental arrays.','Use corrected checksummed matched-input campaign; preserve historical comparisons as superseded.','framework_20261217/engineering_population; corrected_engineering legacy results')
 add('Contact resistance, prescribed layers/temperatures, balanced water','diagnostic_or_rejected_default','Static contact failed independent transfer; measured-future fields are conditional; maintained water is not a prediction.','No final defaults or calibration selected from evaluation MAE.','darmstadt investigation/mechanism results; DESIGN_ADOPTION_REGISTER.csv D16-D18')
 add('Material/climate/installation and uncertainty scenarios','valid_declared_scenario_scope','Unchanged closed operators and original parameter perturbations remain scenarios. Surface/extra-buffer cases follow affected rules above.','Reuse explicit configurations; residual range is not physical or ampacity CI; incomplete factorial remains incomplete.','framework_20261217/additional_engineering; controlled_spacing; engineering_transport_ablations; latest_forecast_uncertainty')
 add('Silt/loam/Pierre/Montrose failures','valid_unresolved_or_refused','No newly identified material curves, porosity or transferable correction.','Retain failures and limitations. Never silently assign sand coefficients or clip wet observations.','framework_20261217/MFIV_All_Material_Results.csv; AMPACITY_PROGRESS.json; station audit')
 pd.DataFrame(impacts).to_csv(B/'EVIDENCE_IMPACT_REGISTER.csv',index=False)
 (B/'EVIDENCE_IMPACT_REGISTER.json').write_text(json.dumps(impacts,indent=2))
 progress=OLD/'AMPACITY_PROGRESS.json';d=json.loads(progress.read_text());d['historical_active_workers_at_last_write']=d.get('active_workers',[]);d['active_workers']=[];d['terminal']=True;d['status_reconciled_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();d['scope']+=' Final reconciliation: all45receipt files parsed,36successes/9refusals; listed historical workers have exited.';progress.write_text(json.dumps(d,indent=2))
 temp=OLD/'AMPACITY_PROGRESS.json.tmp'
 if temp.exists():shutil.move(str(temp),str(B/'baseline_evidence/AMPACITY_PROGRESS.interrupted_temporary.json'))
 text=f'''# Final production adoption verified; targeted revalidation in progress

The final production gate passes **{verification['tests_passed']} tests**, including the original thermal-solver tests. The pointwise evaporation law, actual top-cell material routing, declared native-moisture start, applied waveforms, explicit verification timestep and versioned research profiles are integrated. [Recommended configurations](results/final_design_20261218/RECOMMENDED_CONFIGURATIONS.json), [adoption register](results/final_design_20261218/DESIGN_ADOPTION_REGISTER.csv), and [historical evidence impact](results/final_design_20261218/EVIDENCE_IMPACT_REGISTER.csv) distinguish adoption from unresolved accuracy.

The completed baseline is45requests/36successful ratings/9explicit wet-property refusals, with32retrospective replays. No workers remain in that campaign. New full-duration production revalidation uses separate source-bound journals; previous checkpoints are preserved. Forecast data/features/training are unchanged; no retraining is required. Sand-specific coefficients remain scoped to the characterized study, and UI is unchanged. Final research completion is not claimed while targeted reruns remain open.

---

'''
 for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
  p=R/'soilsens'/name;p.write_text(text+p.read_text(encoding='utf8'),encoding='utf8')
 print('ADOPTION_AND_EVIDENCE_IMPACT_PUBLISHED')


if __name__=='__main__':main()
