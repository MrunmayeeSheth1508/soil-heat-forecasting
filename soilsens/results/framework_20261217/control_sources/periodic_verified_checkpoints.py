"""Push branch-only checkpoints at completed-result milestones, not time prefixes."""
from pathlib import Path
import json,subprocess,sys,time,datetime,os
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';W=Path(__file__).parent


def signature():
 return dict(ratings=len(list((B/'engineering_population/runs').glob('*__rating/COMPLETED.json'))),
  replays=len(list((B/'engineering_population/retrospective_rating_replays').glob('*/COMPLETED.json'))),
  quarter=(B/'local_surface_20mm_quarter/cass_cond_gain7_integral_rain.json').exists(),
  cyclic=(B/'waveform_current_search/COMPLETED.json').exists(),
  resolution=(B/'engineering_resolution/sectors16_mesh2/COMPLETED.json').exists())


def main():
 previous=signature();number=0;print('BASELINE',previous,flush=True)
 while True:
  time.sleep(30);current=signature()
  if current['ratings']==45:
   print('HANDOFF_TO_POPULATION_FINALIZER',current,flush=True);break
  changed=current['ratings']-previous['ratings']>=6 or current['replays']-previous['replays']>=8 or any(current[k] and not previous[k] for k in ['quarter','cyclic','resolution'])
  if not changed:continue
  number+=1;stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');log=B/f'periodic_checkpoint_{stamp}.log'
  print('CHECKPOINTING',current,str(log),flush=True)
  with log.open('w') as stream:
   run=subprocess.run([sys.executable,'-u',str(W/'checkpoint_engineering_followup.py')],cwd=W.parents[1],stdout=stream,stderr=subprocess.STDOUT)
  state=dict(updated_utc=stamp,checkpoint_return_code=run.returncode,trigger=current,log=str(log.relative_to(R)),
   scope='Helper briefly freezes task-owned numerical workers, regenerates complete-only derived evidence, commits and resumes in finally, then pushes only correction branch. At45receipts the dedicated population finalizer owns final replays/checkpoint.')
  temp=B/'PERIODIC_CHECKPOINT_STATUS.json.tmp';temp.write_text(json.dumps(state,indent=2));os.replace(temp,B/'PERIODIC_CHECKPOINT_STATUS.json')
  if run.returncode==0:previous=current
  else:print('CHECKPOINT_FAILED_RETRY_NEXT_CYCLE',flush=True)


if __name__=='__main__':main()
