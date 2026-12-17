"""Matched common-current thermal trajectories before and after correction."""
from pathlib import Path
import argparse,hashlib,json,sys
import numpy as np,pandas as pd
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--mode',required=True);a=p.parse_args();r=a.root.resolve();a.out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(r),str(r/'proposal/code/07_local_ground_model')]
import torch;torch.set_num_threads(1)
from soilsens.src.assessment import coupled_service as S
from soilsens.experiments.coupled.corrected_engineering import mode_environment
S.RUNS=a.out/'runs';S.DB=S.RUNS/'registry.sqlite'
env,model=mode_environment('ND_Northgate_5_ESE','2018-05-25 08:00:00',a.mode)
rows=[]
for variant in ['legacy','angular_integral']:
 kw=dict(arrangement='single_direct',backfill_material='sand_bed',h_fine_m=.004,balanced=False,transport=True,dry_endpoint_head_m=-1e5,measured_gap_policy='interpolate_labelled')
 if variant=='angular_integral':kw.update(vapour_model='cass_saito',clay_fraction=.01,conductivity_convention='conductive_reference',thermal_liquid_gain=7.,angular_sectors=8,liquid_face='integral')
 if variant=='angular_integral':kw['physics_profile']='sand_study_angular_integral_v1'
 result=S.assess_coupled('ND_Northgate_5_ESE','2018-05-25 08:00:00',a.mode,model,env_override=env,prior_A=250.,proposed_A=750.,search=False,save=True,dt_h=.25,tag=variant,**kw)
 result.update(physical_variant=variant,scope_comparison='Same 250 A prior and 750 A future current, identical environmental history and future, quarter-hour integration. Initial states evolve under their respective physics. Forecast inputs never prescribe local cable/moisture targets.',runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
 (a.out/(variant+'.json')).write_text(json.dumps(result,indent=2),encoding='utf8');rows.append(result);pd.json_normalize(rows).to_csv(a.out/'summary.csv',index=False)
 print(variant,result['status'],result.get('peak_C_at_proposed'),flush=True)
