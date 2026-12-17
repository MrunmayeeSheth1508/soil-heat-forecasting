"""Refresh derived figures when immutable complete receipts change; no reruns."""
from pathlib import Path
import sys,json,subprocess,time,os,shutil,datetime
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';P=B/'engineering_population'


def main():
 last=None
 while True:
  ratings=list((P/'runs').glob('*__rating/COMPLETED.json'))
  replays=list((P/'retrospective_rating_replays').glob('*/COMPLETED.json'))
  surface=[(B/name/'cass_cond_gain7_integral_rain.json').exists() for name in ['local_surface_10mm_full','local_surface_20mm_full','local_surface_20mm_quarter']]
  additional=(B/'additional_engineering/COMPLETED.json').exists()
  key=(len(ratings),len(replays),*surface,additional)
  if key!=last:
   try:
    for script in ['consolidate_surface_variants.py','consolidate_engineering_extended.py']:
     subprocess.run([sys.executable,'soilsens/scripts/'+script],cwd=R,check=True,stdout=subprocess.DEVNULL)
    outputs=Path(r'C:/Users/jtani/Documents/Codex/2026-12-17/c-users-jtani-gemini-antigravity-scratch/outputs/framework_checkpoint')
    for path in (B/'consolidated').iterdir():
     if path.is_file():shutil.copy2(path,outputs/path.name)
    status=dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),rating_receipts=len(ratings),replay_receipts=len(replays),surface_complete=surface,additional_complete=additional,
     scope='Derived evidence refreshed only from complete receipts; accepted partial states are retained without scoring. These tables continue changing as background workers finish.')
    tmp=B/'FOLLOWUP_LIVE_STATUS.json.tmp';tmp.write_text(json.dumps(status,indent=2));os.replace(tmp,B/'FOLLOWUP_LIVE_STATUS.json');last=key
    print('REFRESHED',status,flush=True)
   except (subprocess.CalledProcessError,ValueError,OSError) as error:print('REFRESH_RETRY',repr(error),flush=True)
  if len(ratings)==45 and all(surface) and additional:
   wanted=sum(json.loads(path.read_text())['status']=='ok' and json.loads(path.read_text())['spec']['mode']!='observed_future' for path in ratings)
   if len(replays)==wanted:break
  time.sleep(30)


if __name__=='__main__':main()
