from pathlib import Path
import csv
b=Path('soilsens/results/darmstadt/continuation_20261217')
rows=[
('R1','Persistence equality reflects distinct environmental forecasts','Rejected: runner bug fixed','corrected_engineering.py now requests persistence separately; identical history and different future hashes. Real maximum differences 5.78947 C and 0.0630329 moisture. Absolute old persistence labels invalidated.','engineering_angular_modes_retry1/forecast_input_audit.json'),
('R2','Old purged residual propagation used the requested model family','Rejected: runner bug fixed','Historical unpurged residuals were hardcoded. New purged development pool has 6674 targets/4131 complete joint trajectories; independent re-inference agrees below 2e-6 C.','RESIDUAL_ALIGNMENT_VERIFICATION.json'),
('R3','Angular improvement transfers to independent variable-loading conductor records','Supported with material limitations','All EVU/PV material runs complete. Improvements in sand/silt/FBF; large loam underprediction remains. Exact same observation masks; unknown conductor identity retained as mean/hotspot sensitivity.','matched_evaluation/mfiv_matched.csv'),
('R4','Angular improvement survives increasing sectors','Supported for first increment; convergence incomplete','Full 840 h 8->16 sectors at 4 mm changes sheath max 0.534 C and hotspot max 1.289 C. 2 mm/32-sector tests pending. No complete convergence claim.','matched_evaluation/convergence_full_840h.csv'),
('R5','Silt discrepancy is resolved by 96 h coupled prehistory','Rejected for this controlled initialization change','Full 840 h paired runs: MAE9.02974->9.03337 C; moisture error worsens and predicted net wetting remains inconsistent with observed drying.','mfiii_silt_coupled/base_cond_gain1_integral.json'),
('R6','Spatial and time refinement preserve joint drying and thermal results','Testing','Full-period 2 mm, 0.25 h and 0.125 h runs active; scores require completion.','batch1_retry1/jobs.json'),
('R7','Latest angular/integral formulations give valid full-horizon engineering limits','Testing','All modes use distinct recorded inputs and common observed prehistory. Every successful current requires coarse/refined thermally resolved brackets, full replay and +1A check.','batch1_retry1/jobs.json'),
('R8','Improved rain/rewetting is robust to near-cable mesh resolution','Testing','4 mm historical rain/Ra25 scenario retained; full2mm replication active. No demand/radiation fit.','batch3/jobs.json'),
('R9','Coupled prehistory explains remaining sand/loam underprediction','Testing','96/336 h sand and paired96 h loam electrical spinups are separate scenarios, with no future cable target supplied.','batch1_retry1/jobs.json'),
('R10','GRU improves both temperature and moisture inputs on the engineering issue','Rejected as a joint claim','Temperature MAE2.35778->1.059995 C; moisture MAE0.011194->0.021772, favouring persistence. Paired propagation and +PM control active.','matched_evaluation/environment_forecast_matched.csv'),
]
with (b/'HYPOTHESIS_REGISTER.csv').open('w',newline='',encoding='utf8') as f:
 w=csv.writer(f);w.writerow(['id','hypothesis','status','evidence_and_limitations','source']);w.writerows(rows)
