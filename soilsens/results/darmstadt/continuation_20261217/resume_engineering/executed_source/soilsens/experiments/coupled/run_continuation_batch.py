"""Run frozen experiment requests with bounded process concurrency and durable logs."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--jobs',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    a=p.parse_args();r=a.root.resolve()
    out=a.jobs.parent
    jobs=json.loads(a.jobs.read_text())
    snap=out/'executed_source'
    if snap.exists():raise ValueError('Use a fresh batch directory')
    for folder in ['soilsens/src','soilsens/experiments','proposal/code/07_local_ground_model']:
        for source in (r/folder).rglob('*.py'):
            target=snap/source.relative_to(r);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
    sources={str(p.relative_to(snap)):hashlib.sha256(p.read_bytes()).hexdigest() for p in snap.rglob('*.py')}
    (out/'executed_source_sha256.json').write_text(json.dumps(sources,indent=2))
    env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',PYTHONUNBUFFERED='1')
    def run(job):
        start=time.time();name=job['id'];log=out/(name+'.log')
        command=[sys.executable,*job['args']]
        print('START',name,flush=True)
        with log.open('w',encoding='utf8') as f:
            result=subprocess.run(command,cwd=r,env=env,stdout=f,stderr=subprocess.STDOUT)
        record=dict(id=name,command=command,exit_code=result.returncode,runtime_s=time.time()-start,
                    finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        (out/(name+'_execution.json')).write_text(json.dumps(record,indent=2))
        print('DONE',name,result.returncode,round(record['runtime_s'],1),flush=True)
        return record
    rows=[]
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for future in as_completed([pool.submit(run,j) for j in jobs]):
            rows.append(future.result());(out/'execution_register.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':main()
