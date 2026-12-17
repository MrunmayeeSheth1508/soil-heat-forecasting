"""Wait for the frozen population, replay valid forecast ratings retrospectively,
then save matched tables and a branch-only checkpoint. Safe to restart.
"""
from pathlib import Path
import os,json,sys,time,subprocess
from concurrent.futures import ProcessPoolExecutor,as_completed
os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,pandas as pd
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');sys.path.insert(0,str(R))
B=R/'soilsens/results/framework_20261217';P=B/'engineering_population';O=B/'consolidated'


def replay(request):
 from soilsens.experiments.coupled.replay_lock import replay_lock
 folder=P/'retrospective_rating_replays'/request['job_id']
 with replay_lock(folder):return _replay_unlocked(request)


def _replay_unlocked(request):
 from soilsens.experiments.coupled.framework_service import service; S=service()
 from soilsens.src.physics.environment import Environment
 name=request['job_id'];folder=P/'retrospective_rating_replays'/name;folder.mkdir(parents=True,exist_ok=True);receipt=folder/'COMPLETED.json'
 if receipt.exists():return json.loads(receipt.read_text())
 path=P/request['case_id']/'observed_future.npz';z=np.load(path);meta=json.loads(path.with_suffix('.json').read_text());env=Environment(z['t_h'],z['T'],z['theta'],z['rain'],'observed_future',meta['environment'],meta['flags'])
 S.RUNS=folder/'details';S.DB=S.RUNS/'registry.sqlite'
 result=S.assess_coupled(request['station'],request['issue'],'observed_future',env_override=env,physics_profile='sand_study_angular_integral_v1',
  arrangement='single_direct',prior_A=250.,proposed_A=request['rating_A'],search=False,save=True,dt_h=.25,pre_h=96,search_checkpoint_dir=folder/'journal',tag=name+'_retrospective_replay')
 result.update(request=request,scope='Forecast-derived permissible current replayed with subsequently observed environmental boundary. Retrospective model-reference test, not measured cable temperature or certified ampacity.')
 tmp=receipt.with_suffix('.tmp')
 with tmp.open('w') as stream:stream.write(json.dumps(result,indent=2,default=str));stream.flush();os.fsync(stream.fileno())
 os.replace(tmp,receipt)
 return result


def main():
 specs=json.loads((P/'specs.json').read_text())
 while True:
  missing=[s['job_id'] for s in specs if not (P/'runs'/s['job_id']/'COMPLETED.json').exists()]
  (B/'POPULATION_MONITOR.json').write_text(json.dumps(dict(completed=len(specs)-len(missing),requested=len(specs),pending_ids=missing,scope='Complete records include explicit failures; success requires result.status==ok'),indent=2))
  if not missing:break
  time.sleep(30)
 rows=[];requests=[]
 for spec in specs:
  d=json.loads((P/'runs'/spec['job_id']/'COMPLETED.json').read_text());rows.append(dict(job_id=spec['job_id'],case_id=spec['case_id'],mode=spec['label'],kind=spec['kind'],stratum=spec['stratum'],status=d['status'],I_star_A=d.get('I_star_A'),peak_C=d.get('peak_C_at_proposed',d.get('peak_C')),runtime_s=d.get('runtime_s')))
  if spec['kind']=='rating' and spec['mode']!='observed_future' and d['status']=='ok' and d.get('I_star_A') is not None:requests.append(dict(spec,rating_A=d['I_star_A']))
 pd.DataFrame(rows).to_csv(O/'Engineering_Full_Register.csv',index=False)
 results=[]
 with ProcessPoolExecutor(max_workers=3) as pool:
  for future in as_completed([pool.submit(replay,r) for r in requests]):
   d=future.result();r=d['request'];results.append(dict(case_id=r['case_id'],mode=r['label'],rating_A=r['rating_A'],status=d['status'],retrospective_peak_C=d.get('peak_C_at_proposed'),exceeds90C=(d.get('peak_C_at_proposed',-np.inf)>90) if d['status']=='ok' else None))
   pd.DataFrame(results).to_csv(O/'Forecast_Rating_Retrospective_Replays.csv',index=False)
 frame=pd.DataFrame(rows);rating=frame[(frame.kind=='rating')&(frame.status=='ok')]
 ref=rating[rating['mode']=='observed_future'][['case_id','I_star_A']].rename(columns={'I_star_A':'retrospective_I_star_A'})
 matched=rating.merge(ref,on='case_id');matched['current_difference_A']=matched.I_star_A-matched.retrospective_I_star_A
 matched.to_csv(O/'Matched_Current_Differences.csv',index=False)
 (O/'POPULATION_FINISHED.md').write_text(f'# Frozen population evaluation completed\n\n{len(specs)} requested assessments have complete success/failure records. {len(requests)} successful forecast ratings were independently replayed under observed future boundaries. See matched current differences and retrospective replays. Failures retain no permissible-current claim. These are model-reference assessments, not experimentally measured ampacity.\n')
 for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
  p=R/'soilsens'/name;p.write_text('# Completed frozen population queue\n\nSee results/framework_20261217/consolidated/POPULATION_FINISHED.md for actual successes, refusals and retrospective rating replays. Earlier active statuses below are historical.\n\n'+p.read_text(encoding='utf8'),encoding='utf8')
 def git(*args):subprocess.run(['git',*args],cwd=R,check=True)
 branch=subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()
 if branch!='codex/physics-audit-corrections':raise RuntimeError('Refusing checkpoint on another branch')
 git('add','--all','--','soilsens/results/framework_20261217','soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md',':(exclude)**/*.tmp')
 git('-c','gc.auto=0','-c','maintenance.auto=false','commit','-m','Checkpoint completed frozen population assessments and retrospective rating replays')
 git('push','origin','HEAD:refs/heads/codex/physics-audit-corrections')


if __name__=='__main__':main()
