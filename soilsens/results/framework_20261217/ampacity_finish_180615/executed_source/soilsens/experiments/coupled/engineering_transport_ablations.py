"""Matched engineering ablations using the frozen selected forecast, no fitting."""
from pathlib import Path
import os,json,sys,hashlib
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[3]
if not (R/'soilsens').exists():R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217';O=B/'engineering_transport_ablations'


def main():
 if (O/'COMPLETED.json').exists():print('SKIP_COMPLETED_STUDY');return
 from soilsens.src.physics.environment import Environment
 from soilsens.experiments.coupled.framework_service import service; S=service()
 from soilsens.src.assessment.physics_profiles import resolve_physics_profile,PROFILE_NAME
 O.mkdir(exist_ok=True)
 original,metadata=resolve_physics_profile(PROFILE_NAME,{})
 case='00_ND_Northgate_5_ESE_20210817';source=B/'engineering_population'/case/'GRUr_V4.npz'
 with np.load(source) as z:
  meta=json.loads(source.with_suffix('.json').read_text());env=Environment(z['t_h'].copy(),z['T'].copy(),z['theta'].copy(),z['rain'].copy(),'trained_forecast',meta['environment'],meta['flags'])
 cases=[('thermal_frozen',dict(transport=False,vapour=False,vapour_storage=False)),('liquid_only',dict(vapour=False,vapour_storage=False))]
 protocol=dict(base_profile=metadata,original_options=original,cases=cases,environment_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
  scope='Controlled numerical ablations, not alternative calibrated physical profiles. Conductive-reference conductivity convention and all material parameters retained. Entire96h250A prehistory and72h750A future use each ablation, so issue states may differ. No latent-conductivity contribution is added back when vapour is disabled. Same frozen selectedGRUrV4 environment and .25h timestep. Native sand remains a study proxy.')
 (O/'protocol.json').write_text(json.dumps(protocol,indent=2))
 (O/'executed_runner.py').write_bytes(Path(__file__).read_bytes())
 rows=[]
 full=B/'engineering_population/runs'/(case+'__GRUr_V4__fixed')/'COMPLETED.json'
 reference=json.loads(full.read_text());assert reference['status']=='ok'
 rows.append(dict(case='full_coupled',status='ok',peak_C=reference['peak_C_at_proposed'],source=str(full.relative_to(R))))
 for name,overrides in cases:
  folder=O/name;folder.mkdir(exist_ok=True);receipt=folder/'COMPLETED.json'
  if receipt.exists():d=json.loads(receipt.read_text())
  else:
   options=dict(original,**overrides);options['arrangement']='single_direct'
   S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
   d=S.assess_coupled('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast','GRUr_V4',env_override=env,
    prior_A=250.,proposed_A=750.,search=False,save=True,dt_h=.25,pre_h=96,search_checkpoint_dir=folder/'journal',tag='transport_ablation_'+name,**options)
   d['ablation_protocol']=protocol;d['ablation_name']=name
   for key,value in overrides.items():assert d['physics'][key]==value
   tmp=receipt.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2,default=str));os.replace(tmp,receipt)
  rows.append(dict(case=name,status=d['status'],peak_C=d.get('peak_C_at_proposed'),source=str(receipt.relative_to(R))))
  pd.DataFrame(rows).to_csv(O/'summary.csv',index=False);print(rows[-1],flush=True)
 (O/'COMPLETED.json').write_text(json.dumps(dict(cases=len(rows),scope=protocol['scope']),indent=2))


if __name__=='__main__':main()
