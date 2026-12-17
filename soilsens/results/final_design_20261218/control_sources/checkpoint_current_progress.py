"""Consistent checkpoint of this task's active serial worker and completed reruns."""
from pathlib import Path
import psutil,subprocess,sys
W=Path(__file__).parent


def main():
 paused=[]
 try:
  for pid,name in [(3256,'final_design_campaign.py'),(2400,'electrical_correction_screen.py')]:
   try:
    p=psutil.Process(pid);assert any(Path(a).name==name for a in p.cmdline());p.suspend();paused.append(p)
   except psutil.NoSuchProcess:pass
  out=subprocess.run([sys.executable,str(W/'checkpoint_final_design.py'),'--message','Verify corrected full72h initialization invariance and retain affected-evidence audit'])
  if out.returncode:raise RuntimeError('Checkpoint failed; raw data retained')
 finally:
  for p in reversed(paused):
   try:p.resume()
   except psutil.NoSuchProcess:pass


if __name__=='__main__':main()
