"""Low-overhead read-only telemetry for ongoing final revalidation."""
from pathlib import Path
import json,time,datetime,argparse
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/final_design_20261218'
p=argparse.ArgumentParser();p.add_argument('--minutes',type=float,default=5.);a=p.parse_args();end=time.monotonic()+60*a.minutes
while time.monotonic()<end:
 try:
  d=json.loads((B/'LIVE_STATUS.json').read_text());active=d.get('active') or {};physical=d.get('physical',[])
  out=dict(local_time=datetime.datetime.now().strftime('%H:%M:%S'),stage=active.get('label','between stages'),engineering=f"{d.get('engineering_completed')}/{d.get('engineering_requested')}",accepted_physical_h=max([x['accepted_h'] for x in physical],default=0.))
  if (B/'ENGINEERING_COMPLETED.json').exists():
   out['stage']='observed_environment_rating_replays' if not (B/'REFERENCE_REPLAYS_COMPLETED.json').exists() else ('fine_surface_engineering_pair' if not (B/'SURFACE_REFERENCE_COMPLETED.json').exists() else 'consolidation_and_freeze')
  if (B/'FINAL_DELIVERY_STATUS.json').exists():out['final_stage_complete']=json.loads((B/'FINAL_DELIVERY_STATUS.json').read_text())['targeted_stage_complete']
  print(json.dumps(out),flush=True)
 except (OSError,ValueError) as error:print('Status read unavailable; preserving computation: '+str(error),flush=True)
 time.sleep(min(45.,max(0.,end-time.monotonic())))
