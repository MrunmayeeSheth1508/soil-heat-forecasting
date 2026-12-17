from pathlib import Path
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');p=R/'soilsens/experiments/coupled/rainfall_engineering.py';s=p.read_text()
old=" (O/'protocol.json').write_text(json.dumps(protocol,indent=2));(O/'runtime_surface_patch.py').write_bytes(Path(local.__file__).read_bytes());(O/'executed_runner.py').write_bytes(Path(__file__).read_bytes())"
assert s.count(old)==1
new=""" protocol_path=O/'protocol.json'
 if protocol_path.exists():
  if json.loads(protocol_path.read_text())!=protocol:raise ValueError('Surface study protocol/runtime-patch source changed; use a new experiment directory')
 else:protocol_path.write_text(json.dumps(protocol,indent=2))
 if not (O/'runtime_surface_patch.py').exists():(O/'runtime_surface_patch.py').write_bytes(Path(local.__file__).read_bytes())
 runner_source=Path(__file__).read_bytes();runner_sha=hashlib.sha256(runner_source).hexdigest()
 if not (O/'executed_runner.py').exists():(O/'executed_runner.py').write_bytes(runner_source)
 (O/('runner_'+runner_sha+'.py')).write_bytes(runner_source)"""
p.write_text(s.replace(old,new));print('STRICT_SURFACE_PROTOCOL_RESUME_GUARD')
