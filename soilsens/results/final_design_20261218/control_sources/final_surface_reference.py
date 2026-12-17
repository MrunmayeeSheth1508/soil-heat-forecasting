"""Matched full72h engineering pair on the exact recommended fine surface profile."""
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
 for source_name,mode,name in [('observed_future','observed_future','observed_with_rain'),('GRUr_V4','trained_forecast','GRU_unavailable_future_rain')]:
  identity=source_identity();folder=B/'engineering'/('surface_reference_'+name);folder.mkdir(exist_ok=True);receipt=folder/'COMPLETED.json'
  source=OLD/'engineering_population/18_AL_Fairhope_3_NE_20201126'/(source_name+'.npz')
  protocol=dict(case=name,source_sha256=identity,runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),input_archive_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),scope='Same final reference2mm32sector/10mmvertical grid,750A,96h250Ahistory and72hhorizon. Explicit zero-demand scenario. GRU future rain remains unavailable; observed case is retrospective. Differences cannot be attributed solely to rain.')
  if receipt.exists():assert json.loads(receipt.read_text())['protocol']==protocol;continue
  p=folder/'PROTOCOL.json'
  if p.exists():assert json.loads(p.read_text())==protocol
  else:atomic(p,protocol)
  m=json.loads(source.with_suffix('.json').read_text())
  with np.load(source) as z:env=Environment(z['t_h'].copy(),z['T'].copy(),z['theta'].copy(),z['rain'].copy(),mode,m['environment'],m['flags'])
  S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
  d=F.assess_final('AL_Fairhope_3_NE','2020-11-26 08:00',mode,material_profile='darmstadt_sand_study',water_boundary='surface',fidelity='reference',evaporation_mm_h=0.,evaporation_source='Declared zero-demand scenario; no operational future evaporation product',arrangement='single_direct',env_override=env,search=False,proposed_A=750.,prior_A=250.,pre_h=96.,horizon_h=72.,dt_h=.25,save=True,search_checkpoint_dir=folder/'journal',tag=folder.name)
  assert source_identity()==identity;d['protocol']=protocol;atomic(receipt,d);print(name,d['status'],d.get('peak_C_at_proposed'),flush=True)
 atomic(B/'SURFACE_REFERENCE_COMPLETED.json',dict(requested=2,terminal=True))


if __name__=='__main__':main()
