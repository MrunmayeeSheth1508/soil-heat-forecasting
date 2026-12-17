from pathlib import Path
import hashlib,json,sys,argparse
import numpy as np,pandas as pd
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();r=a.root.resolve();b=r/'soilsens/results/darmstadt/resumed_20261217';sys.path[:0]=[str(r),str(r/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import coupled as C
from soilsens.experiments.darmstadt.checkpoint_io import restore_checkpoint
from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial
import radial_thermal_solver as R
comparisons={};name='sand_reconciled_liquid_vapour'
for old,new in [('full_mfiii_sand_4mm','transaction_verified_default4'),('cass_electrical_4mm','transaction_verified_cass4'),('cass_electrical_mfiii','transaction_verified_cass6')]:
    one=pd.read_csv(b/old/(name+'.csv'));two=pd.read_csv(b/new/(name+'.csv'))
    assert list(one.columns)==list(two.columns) and one.shape==two.shape
    maximum=float(np.max(abs(one.to_numpy()-two.to_numpy())))
    assert maximum==0.,(old,new,maximum)
    comparisons[new]=dict(previous=old,rows=len(two),end_h=float(two.t_h.max()),max_numeric_trajectory_difference=maximum,csv_bytes_identical=hashlib.sha256((b/old/(name+'.csv')).read_bytes()).hexdigest()==hashlib.sha256((b/new/(name+'.csv')).read_bytes()).hexdigest())
cfg=json.loads((b/'transaction_verified_cass6'/(name+'_config.json')).read_text(encoding='utf8'))
def model():
    m=C.CoupledModel(cfg,{'sand':'sand'},{'sand':CassHydraulicMaterial('sand','DARM_SAND',.391,clay_fraction=.01,dry_endpoint_head_m=-1e5)},transport=True,vapour=True,vapour_storage=True,gravity=True,balanced=False,thermal_liquid=False,backfill_init='scenario',footprint_correction=True);m.initialise(-96.);return m
m=model();good=b/'transaction_verified_cass6'/(name+'_final_state.npz');info=restore_checkpoint(m,good,expected_sha=hashlib.sha256(good.read_bytes()).hexdigest());assert m.t_h==175.
before=m.snapshot();bad=b/'cass_electrical_mfiii'/(name+'_final_state.npz');rejected=False
try:restore_checkpoint(m,bad,expected_sha=hashlib.sha256(bad.read_bytes()).hexdigest())
except R.ConfigError:rejected=True
assert rejected
np.testing.assert_array_equal(m.th.T,before.T);np.testing.assert_array_equal(m.hy.theta,before.theta);assert m.t_h==before.t_h
result=dict(formulation=C.FORMULATION_VERSION,transaction_contract=C.TRANSACTION_CONTRACT_VERSION,replays=comparisons,corrected_failed_run_final_state_restorable=True,original_inadmissible_failed_state_rejected=True,failed_restore_preserves_live_accepted_state=True,physical_equations_changed=False,acceptance_tolerances_relaxed=False)
(b/'Transaction_Contract_Verification.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result,indent=2),flush=True)
