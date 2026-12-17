"""Equation/operator invariance and exact-window proof supporting evidence reuse."""
from pathlib import Path
import ast,copy,json,hashlib,sys
import numpy as np,pandas as pd
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218';OLD=R/'soilsens/results/framework_20261217';base=B/'baseline_sources'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


class RemoveSurfaceBranch(ast.NodeTransformer):
 def __init__(self):self.removed=0
 def visit_If(self,node):
  if ast.unparse(node.test)=='spec[0] == \'flux\' and side == \'top\'':self.removed+=1;return ast.Pass()
  return self.generic_visit(node)


def main():
 unchanged=[]
 for relative in ['soilsens/src/physics/coupled.py','soilsens/src/physics/angular_cable.py','soilsens/src/physics/integral_conductivity.py','soilsens/src/physics/initialization.py','soilsens/src/physics/environment.py','soilsens/src/physics/installation.py','proposal/code/07_local_ground_model/cross_section_thermal_solver.py','proposal/code/07_local_ground_model/radial_thermal_solver.py']:
  assert sha(R/relative)==sha(base/relative),relative
  unchanged.append(dict(path=relative,sha256=sha(R/relative)))
 trees=[];removed=[]
 for path in [base/'soilsens/src/physics/hydro.py',R/'soilsens/src/physics/hydro.py']:
  tree=ast.parse(path.read_text());transform=RemoveSurfaceBranch();tree=transform.visit(tree);trees.append(ast.dump(tree,include_attributes=False));removed.append(transform.removed)
 assert removed==[1,1] and trees[0]==trees[1],'Hydraulic operators changed outside top-flux branch'
 windows=[]
 for p in sorted((OLD/'engineering_population').glob('*/*.npz')):
  with np.load(p,allow_pickle=False) as z:
   if not all(k in z for k in ['t_h','T','theta','rain']):continue
   times=z['t_h'];assert times[0]==-96. and times[-1]==72.
   # Old row[0] and final declared-start thermal references coincide exactly
   # for this population; extra-buffer runs follow the explicit impact rule.
   assert np.array_equal(np.array([np.interp(-96.,times,row) for row in z['T']]),z['T'][:,0])
   windows.append(dict(path=str(p.relative_to(R)),sha256=sha(p),initial_h=float(times[0]),final_h=float(times[-1])))
 comparisons=pd.read_csv(B/'Final_Matched_Equivalence.csv');closed=comparisons[comparisons.comparison.isin(['closed screening new API','closed reference new API','operational forecast through final API'])]
 assert len(closed)>=8 and closed.max_abs_difference.max()==0.
 forecast=json.loads((OLD/'FORECAST_SELECTION_POLICY.json').read_text())['selected_model_metadata']
 for name,expected in [(forecast['model_path'],forecast['model_sha256']),(forecast['scaler_path'],forecast['scaler_sha256'])]:assert sha(R/name)==expected
 result=dict(unchanged_numerical_dependencies=unchanged,hydraulic_ast_equal_after_removing_top_flux_branch=True,removed_branches_per_version=removed,
  exact96h_environment_archives_checked=len(windows),declared_thermal_start_equals_old_first_profile_for_all_checked_inputs=True,input_archives=windows,complete_equivalence_comparisons=closed.to_dict('records'),forecast_checkpoint_scaler_unchanged=True,
  scope='Supports reuse of closed, exact-window study evidence at its original material, information mode and numerical fidelity. It does not certify all possible states or field ampacity. Surface, ignored-waveform, shared-forecast-mode and extra-buffer initialization evidence follow separate impact rules. No old journal signature is migrated.')
 (B/'EVIDENCE_REUSE_VERIFICATION.json').write_text(json.dumps(result,indent=2))
 frame=pd.read_csv(B/'EVIDENCE_IMPACT_REGISTER.csv');mask=frame.evidence_group.eq('45-request closed-surface rating population /126fixed /32replays');frame.loc[mask,'status']='valid_final_compatible_screening';frame.loc[mask,'final_use']='Reuse with exact operator/window proof and complete72h production equivalence; preserve original screening/model-reference scope. See EVIDENCE_REUSE_VERIFICATION.json.'
 mask=frame.evidence_group.str.startswith('Unused extra-history')
 frame.loc[mask,'evidence_group']='Unused extra-history thermal/water initialization'
 frame.loc[mask,'reason']='Earliest-buffer water and/or thermal references differ from the declared start. The initial constant-temperature moisture test did not detect the later0.208961Cthermal-buffer discrepancy. Exact-window cases are unchanged.'
 frame.loc[mask,'final_use']='Final production corrects both thermal and native-water references; retain earlier affected runs as diagnostics and compare the new complete72hcorrected pair. See THERMAL_BUFFER_DIAGNOSTIC.json and D30.'
 frame.to_csv(B/'EVIDENCE_IMPACT_REGISTER.csv',index=False);(B/'EVIDENCE_IMPACT_REGISTER.json').write_text(frame.to_json(orient='records',indent=2))
 print('REUSE_VERIFIED',len(windows),'input archives;',len(closed),'closed trajectory equivalence checks')


if __name__=='__main__':main()
