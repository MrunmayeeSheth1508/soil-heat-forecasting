"""Final reference-grid forecast ratings replayed against observed environmental inputs."""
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
 for model in ['persistence','GRUr_V4']:
  identity=source_identity();name='closed_reference_rain_'+model+'_rating'
  rating_path=B/'engineering'/name/'COMPLETED.json';rating=json.loads(rating_path.read_text())
  if rating['status']!='ok':continue
  assert all(rating['search']['verification'][k] for k in ['satisfies_limit_refined','resolved_thermal_upper_bracket','plus_1_exceeds'])
  current=rating['I_star_A'];folder=B/'engineering'/('reference_rain_'+model+'_observed_replay');folder.mkdir(exist_ok=True);receipt=folder/'COMPLETED.json'
  protocol=dict(rating_source=str(rating_path.relative_to(R)),rating_sha256=hashlib.sha256(rating_path.read_bytes()).hexdigest(),rating_A=current,source_sha256=identity,runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
  if receipt.exists():assert json.loads(receipt.read_text())['protocol']==protocol;continue
  p=folder/'PROTOCOL.json'
  if p.exists():assert json.loads(p.read_text())==protocol
  else:atomic(p,protocol)
  source=OLD/'engineering_population/18_AL_Fairhope_3_NE_20201126/observed_future.npz';m=json.loads(source.with_suffix('.json').read_text())
  with np.load(source) as z:env=Environment(z['t_h'].copy(),z['T'].copy(),z['theta'].copy(),z['rain'].copy(),'observed_future',m['environment'],m['flags'])
  S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
  result=F.assess_final('AL_Fairhope_3_NE','2020-11-26 08:00','observed_future',material_profile='darmstadt_sand_study',water_boundary='closed',fidelity='reference',arrangement='single_direct',env_override=env,search=False,proposed_A=current,prior_A=250.,pre_h=96.,horizon_h=72.,dt_h=.25,save=True,search_checkpoint_dir=folder/'journal',tag=folder.name)
  assert identity==source_identity(),'Source changed during complete reference replay'
  result.update(protocol=protocol,replay_of_forecast=model,scope='Subsequently observed-environment model replay of a forecast-derived rated current. Same final reference-grid solver/installation/history/horizon; not experimental ampacity or field safety validation.')
  atomic(receipt,result);print(model,result['status'],result.get('peak_C_at_proposed'),flush=True)
 atomic(B/'REFERENCE_REPLAYS_COMPLETED.json',dict(requested=2,terminal=True))


if __name__=='__main__':main()
