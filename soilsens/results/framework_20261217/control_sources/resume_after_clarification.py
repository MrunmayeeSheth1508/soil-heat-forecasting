from pathlib import Path
import psutil,json,datetime
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
events=[]
for pid,marker in [(3908,'run_continuation_batch.py'),(13692,'electrical_correction_screen.py'),(3576,'electrical_correction_screen.py')]:
 try:
    p=psutil.Process(pid);cmd=p.cmdline()
    assert any(Path(v).name==marker for v in cmd) and any('physical_surface_v2' in v for v in cmd)
    p.resume();events.append(dict(pid=pid,command=cmd,action='resumed'))
 except psutil.NoSuchProcess:events.append(dict(pid=pid,action='already_exited'))
# The earlier pause helper itself was inadvertently selected by a substring
# process filter. Terminate only that verified one-shot helper, not a worker.
try:
 p=psutil.Process(7048);cmd=p.cmdline()
 assert '-c' in cmd and 'PAUSED_FOR_CLARIFICATION.json' in cmd[-1] and 'p.suspend()' in cmd[-1]
 p.terminate();events.append(dict(pid=7048,action='removed_suspended_pause_helper'))
except psutil.NoSuchProcess:pass
(R/'soilsens/results/framework_20261217/RESUMED_AFTER_CLARIFICATION.json').write_text(json.dumps(dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),events=events),indent=2))
print(json.dumps(events,indent=2))
