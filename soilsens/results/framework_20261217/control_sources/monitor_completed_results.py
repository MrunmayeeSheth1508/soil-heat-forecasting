"""Refresh only complete-horizon comparisons while rating workers continue."""
from pathlib import Path
import os,json,sys,time,subprocess,shutil,psutil,datetime
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';P=B/'engineering_population'


def main():
 while True:
  subprocess.run([sys.executable,'soilsens/scripts/evaluate_population_progress.py'],cwd=R,stdout=subprocess.DEVNULL,check=True)
  requests=json.loads((P/'specs.json').read_text());ratings=[s for s in requests if s['kind']=='rating'];done=[]
  for s in ratings:
   p=P/'runs'/s['job_id']/'COMPLETED.json'
   if p.exists():
    d=json.loads(p.read_text());done.append(dict(id=s['job_id'],status=d['status'],I_star_A=d.get('I_star_A'),verification=d.get('search',{}).get('verification')))
  active=[]
  for p in psutil.process_iter(['pid','cmdline']):
   command=p.info['cmdline'] or []
   if any(Path(arg).name=='framework_engineering.py' for arg in command) and any(arg.endswith('__rating') for arg in command):active.append(dict(pid=p.pid,job=command[-1]))
  tmp=B/'AMPACITY_PROGRESS.json.tmp';tmp.write_text(json.dumps(dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),requested=45,completed=len(done),successful=sum(d['status']=='ok' for d in done),active_workers=active,records=done),indent=2));os.replace(tmp,B/'AMPACITY_PROGRESS.json')
  target=Path(r'C:/Users/jtani/Documents/Codex/2026-12-17/c-users-jtani-gemini-antigravity-scratch/outputs/framework_checkpoint');target.mkdir(exist_ok=True,parents=True)
  for name in ['Fixed_Current_Matched_Complete_Cases.csv','Fixed_Current_Matched_Summary.csv','Fixed_Current_Matched_Progress.png','Fixed_Current_Matched_Progress.pdf','Engineering_Completed_Register.csv']:
   p=B/'consolidated'/name
   if p.exists():shutil.copy2(p,target/name)
  print('UPDATED',len(done),'of45ratings',len(active),'active',flush=True)
  if len(done)==len(ratings) and all((P/'runs'/s['job_id']/'COMPLETED.json').exists() for s in requests):break
  time.sleep(30)


if __name__=='__main__':main()
