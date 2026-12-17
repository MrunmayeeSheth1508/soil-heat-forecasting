"""Durable live progress; transient plot/file locks never stop monitoring."""
from pathlib import Path
import os,json,sys,time,subprocess,shutil,psutil,datetime,uuid
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';P=B/'engineering_population';sys.path.insert(0,str(R))


def atomic_status(path,value):
 tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
 try:
  with tmp.open('w') as stream:stream.write(json.dumps(value,indent=2));stream.flush();os.fsync(stream.fileno())
  for attempt in range(10):
   try:os.replace(tmp,path);return
   except PermissionError:
    if attempt==9:raise
    time.sleep(.05*(attempt+1))
 finally:
  if tmp.exists():tmp.unlink()


def main():
 from soilsens.experiments.coupled.replay_lock import replay_lock
 while True:
  finished=False
  try:
   with replay_lock(B/'checkpoint_operation_lock'):
    requests=json.loads((P/'specs.json').read_text());ratings=[s for s in requests if s['kind']=='rating'];done=[];unreadable=[]
    for s in ratings:
     path=P/'runs'/s['job_id']/'COMPLETED.json'
     if not path.exists():continue
     try:
      d=json.loads(path.read_text());done.append(dict(id=s['job_id'],status=d['status'],I_star_A=d.get('I_star_A'),verification=d.get('search',{}).get('verification')))
     except (ValueError,OSError,KeyError) as error:unreadable.append(dict(id=s['job_id'],error=repr(error)))
    active=[]
    for p in psutil.process_iter(['pid','cmdline']):
     command=p.info['cmdline'] or []
     if any(Path(a).name=='framework_engineering.py' for a in command) and '--job' in command:active.append(dict(pid=p.pid,job=command[command.index('--job')+1]))
    atomic_status(B/'AMPACITY_PROGRESS.json',dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),requested=len(ratings),completed=len(done),successful=sum(d['status']=='ok' for d in done),active_workers=active,records=done,unreadable_receipts=unreadable,
     scope='Only parsed completed records count. Explicit physical/numerical refusals are retained; no current is inferred from an unreadable receipt. Status write uses fsync, unique temporary file and bounded Windows-lock retries.'))
    print('UPDATED',len(done),'of45ratings',len(active),'worker processes; unreadable',len(unreadable),flush=True)
    try:
     subprocess.run([sys.executable,'soilsens/scripts/evaluate_population_progress.py'],cwd=R,stdout=subprocess.DEVNULL,check=True)
     target=Path(r'C:/Users/jtani/Documents/Codex/2026-12-17/c-users-jtani-gemini-antigravity-scratch/outputs/framework_checkpoint');target.mkdir(exist_ok=True,parents=True)
     for name in ['Fixed_Current_Matched_Complete_Cases.csv','Fixed_Current_Matched_Summary.csv','Fixed_Current_Matched_Progress.png','Fixed_Current_Matched_Progress.pdf','Engineering_Completed_Register.csv']:
      path=B/'consolidated'/name
      if path.exists():shutil.copy2(path,target/name)
    except (subprocess.CalledProcessError,OSError,ValueError) as error:print('DERIVED_REFRESH_RETRY',repr(error),flush=True)
    finished=len(done)==len(ratings) and not unreadable and all((P/'runs'/s['job_id']/'COMPLETED.json').exists() for s in requests)
  except (OSError,ValueError,KeyError) as error:print('STATUS_RETRY',repr(error),flush=True)
  if finished:break
  time.sleep(30)


if __name__=='__main__':main()
