"""Use one released slot for pending requests; existing journal owners untouched."""
from pathlib import Path
import os,json,sys,subprocess,datetime,psutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217'


def main():
 assert psutil.virtual_memory().available>1.5*2**30
 text=(R/'soilsens/experiments/coupled/framework_engineering.py').read_text()
 assert "with replay_lock(folder/'execution_lock'):return _work_exclusive(identifier)" in text
 active=set()
 for p in psutil.process_iter(['cmdline']):
  c=p.info['cmdline'] or []
  if any(Path(a).name=='framework_engineering.py' for a in c) and '--job' in c:active.add(c[c.index('--job')+1])
 jobs=json.loads((B/'engineering_population/rating_batch/jobs.json').read_text())
 todo=[j for j in reversed(jobs) if j['id'] not in active and not (B/'engineering_population/runs'/j['id']/'COMPLETED.json').exists()]
 if not todo:print('NO_UNOWNED_REQUESTS');return
 out=B/('ampacity_finish_'+datetime.datetime.now(datetime.timezone.utc).strftime('%H%M%S'));out.mkdir()
 (out/'jobs.json').write_text(json.dumps(todo,indent=2));(out/'PROTOCOL.json').write_text(json.dumps(dict(workers=1,pending=len(todo),excluded_active=sorted(active),scope='One released slot; exact frozen requests and source-bound journals. Existing five-worker queues retain their owners. Per-job OS locks and completed checks serialize any later overlap. No physics/input changes or completed recomputation.'),indent=2))
 print('EXTRA_WORKER_PENDING_REQUESTS',len(todo),flush=True)
 runner=Path(__file__).parents[1]/'run_continuation_batch.py'
 with (out/'batch.log').open('w') as stream:run=subprocess.run([sys.executable,'-u',str(runner),'--root',str(R),'--jobs',str(out/'jobs.json'),'--workers','1'],cwd=R,stdout=stream,stderr=subprocess.STDOUT)
 print('FINISH_QUEUE_EXIT',run.returncode,flush=True)


if __name__=='__main__':main()
