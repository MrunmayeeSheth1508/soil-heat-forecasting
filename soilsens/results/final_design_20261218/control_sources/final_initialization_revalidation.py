"""Full72h matched thermal+water initialization invariance after declared-start fix."""
from pathlib import Path
import os,sys,json,hashlib
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(R),str(Path(__file__).parent)]
import numpy as np
from final_revalidation import atomic,source_identity
from soilsens.src.assessment import final_design as F,coupled_service as S
from soilsens.src.physics.environment import Environment
B=R/'soilsens/results/final_design_20261218';OLD=R/'soilsens/results/framework_20261217'


def main():
 for crop in [False,True]:
  identity=source_identity();name='initialization48_thermal_corrected_'+('cropped' if crop else 'full_buffer');folder=B/'engineering'/name;folder.mkdir(exist_ok=True);receipt=folder/'COMPLETED.json'
  protocol=dict(pre_h=48.,crop_unused_buffer=crop,source_sha256=identity,runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='Declared -48h thermal reference and native water initialization; the old two trajectories remain diagnosed buffer-offset controls.')
  if receipt.exists():assert json.loads(receipt.read_text())['protocol']==protocol;continue
  p=folder/'PROTOCOL.json'
  if p.exists():assert json.loads(p.read_text())==protocol
  else:atomic(p,protocol)
  source=OLD/'engineering_population/00_ND_Northgate_5_ESE_20210817/GRUr_V4.npz';m=json.loads(source.with_suffix('.json').read_text())
  with np.load(source) as z:t=z['t_h'].copy();temp=z['T'].copy();theta=z['theta'].copy();rain=z['rain'].copy()
  if crop:
   keep=t>=-48.;t,temp,theta,rain=t[keep],temp[:,keep],theta[:,keep],rain[keep]
  env=Environment(t,temp,theta,rain,'trained_forecast',m['environment'],m['flags']);S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
  result=F.assess_final('ND_Northgate_5_ESE','2021-08-17 08:00','trained_forecast',material_profile='darmstadt_sand_study',water_boundary='closed',fidelity='screening',arrangement='single_direct',env_override=env,search=False,proposed_A=750.,prior_A=250.,pre_h=48.,horizon_h=72.,dt_h=.25,save=True,search_checkpoint_dir=folder/'journal',tag=name)
  assert identity==source_identity();result['protocol']=protocol;atomic(receipt,result);print(name,result['status'],result.get('peak_C_at_proposed'),flush=True)
 atomic(B/'INITIALIZATION_REVALIDATION_COMPLETED.json',dict(requested=2,terminal=True))


if __name__=='__main__':main()
