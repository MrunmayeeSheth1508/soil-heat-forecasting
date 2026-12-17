"""Add two bounded workers, taking pending frozen requests in reverse order."""
from pathlib import Path
import json,os,sys,subprocess,datetime,hashlib
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217'
sys.path.insert(0,str(R))


def main():
 import psutil
 assert psutil.virtual_memory().available>1.5*2**30,'Insufficient memory for two extra workers'
 runner=R/'soilsens/experiments/coupled/framework_engineering.py';text=runner.read_text()
 old='def work(identifier):\n';assert text.count(old)==1
 new='''def work(identifier):
    from soilsens.experiments.coupled.replay_lock import replay_lock
    folder=OUT/'runs'/identifier
    with replay_lock(folder/'execution_lock'):return _work_exclusive(identifier)


def _work_exclusive(identifier):
'''
 # Resolve actual stage constant from the runner before installing the wrapper.
 assert "OUT=STAGE/'engineering_population'" in text
 archive=B/'source_before_boost';archive.mkdir(exist_ok=True);(archive/runner.name).write_text(text)
 runner.write_text(text.replace(old,new))
 active=set()
 for p in psutil.process_iter(['cmdline']):
  c=p.info['cmdline'] or []
  if any(Path(a).name=='framework_engineering.py' for a in c) and '--job' in c:active.add(c[c.index('--job')+1])
 jobs=json.loads((B/'engineering_population/rating_batch/jobs.json').read_text())
 pending=[j for j in reversed(jobs) if j['id'] not in active and not (B/'engineering_population/runs'/j['id']/'COMPLETED.json').exists()]
 stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%H%M%S');out=B/('ampacity_boost_'+stamp);out.mkdir()
 (out/'jobs.json').write_text(json.dumps(pending,indent=2))
 manifest=dict(workers=2,existing_active_ids=sorted(active),requests=len(pending),physical_parameters_changed=False,
  scope='Original3workers continue unchanged. Two additional bounded workers draw the same frozen pending requests in reverse order. Per-job OS lock plus receipt check prevents duplicate search/journal writers. Existing active jobs excluded. No completed assessment rerun.',
  resources=dict(physical_cpus=psutil.cpu_count(logical=False),available_GB=psutil.virtual_memory().available/2**30),runner_sha256=hashlib.sha256(runner.read_bytes()).hexdigest())
 (out/'BOOST_PROTOCOL.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2),flush=True)
 batch=Path(__file__).parents[1]/'run_continuation_batch.py'
 command=[sys.executable,'-u',str(batch),'--root',str(R),'--jobs',str(out/'jobs.json'),'--workers','2']
 with (out/'batch.log').open('w') as stream:result=subprocess.run(command,cwd=R,stdout=stream,stderr=subprocess.STDOUT)
 print('BOOST_QUEUE_EXIT',result.returncode,flush=True)


if __name__=='__main__':main()
