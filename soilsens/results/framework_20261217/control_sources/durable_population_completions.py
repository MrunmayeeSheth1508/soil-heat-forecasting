from pathlib import Path
import hashlib
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');p=R/'soilsens/experiments/coupled/framework_engineering.py';s=p.read_text()
old="    tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(value,indent=2,default=str));os.replace(tmp,path)"
assert s.count(old)==1
archive=R/'soilsens/results/framework_20261217/source_before_durable_completion';archive.mkdir(exist_ok=True);(archive/p.name).write_bytes(p.read_bytes())
new="""    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('w') as stream:stream.write(json.dumps(value,indent=2,default=str));stream.flush();os.fsync(stream.fileno())
    os.replace(tmp,path)"""
p.write_text(s.replace(old,new));print('DURABLE_REQUEST_AND_COMPLETION_WRITES',hashlib.sha256(p.read_bytes()).hexdigest())
