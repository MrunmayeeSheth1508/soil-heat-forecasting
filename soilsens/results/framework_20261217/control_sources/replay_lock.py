"""Operating-system lock released even if a retrospective replay is interrupted."""
from contextlib import contextmanager
import os,time


@contextmanager
def replay_lock(folder):
 folder.mkdir(parents=True,exist_ok=True)
 with (folder/'replay.lock').open('a+b') as stream:
  stream.seek(0,2)
  if stream.tell()==0:stream.write(b'0');stream.flush();os.fsync(stream.fileno())
  stream.seek(0)
  if os.name=='nt':
   import msvcrt
   while True:
    try:msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1);break
    except OSError:time.sleep(.2)
   try:yield
   finally:stream.seek(0);msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
  else:
   import fcntl
   fcntl.flock(stream.fileno(),fcntl.LOCK_EX)
   try:yield
   finally:fcntl.flock(stream.fileno(),fcntl.LOCK_UN)
