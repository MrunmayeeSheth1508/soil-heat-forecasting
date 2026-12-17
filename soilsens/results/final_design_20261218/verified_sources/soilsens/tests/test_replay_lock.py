"""Replays serialize across processes and recover after abrupt process loss."""
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[2]


def test_concurrent_replays_compute_only_once(tmp_path):
 code='''from pathlib import Path
import sys,time
from soilsens.experiments.coupled.replay_lock import replay_lock
p=Path(sys.argv[1])
with replay_lock(p):
 if not (p/'COMPLETED').exists():
  with (p/'count').open('a') as f:f.write('computed\\n')
  time.sleep(.2)
  (p/'COMPLETED').write_text('ok')
'''
 processes=[subprocess.Popen([sys.executable,'-c',code,str(tmp_path)],cwd=R) for _ in range(2)]
 assert all(p.wait(timeout=15)==0 for p in processes)
 assert (tmp_path/'count').read_text().splitlines()==['computed']


def test_lock_released_after_process_termination(tmp_path):
 code='''from pathlib import Path
import sys,time
from soilsens.experiments.coupled.replay_lock import replay_lock
with replay_lock(Path(sys.argv[1])):
 print('locked',flush=True)
 time.sleep(60)
'''
 first=subprocess.Popen([sys.executable,'-c',code,str(tmp_path)],cwd=R,stdout=subprocess.PIPE,text=True)
 try:
  assert first.stdout.readline().strip()=='locked'
 finally:first.terminate();first.wait(timeout=10)
 second=code.replace('time.sleep(60)','pass')
 assert subprocess.run([sys.executable,'-c',second,str(tmp_path)],cwd=R,timeout=10,capture_output=True,text=True).returncode==0
