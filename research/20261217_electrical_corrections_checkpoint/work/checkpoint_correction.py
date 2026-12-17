from pathlib import Path
import hashlib,json,shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
# Exact-byte recovery of the two intermediate runner revisions, checked against
# hashes already emitted by those experiments (never relabel a near match).
p=b/'source_snapshots/before_thermal_cross/soilsens/experiments/darmstadt/electrical_correction_screen.py'
s=p.read_text();block="        if 'retention' in case and name=='sand':\n            from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import change_K\n            change_K(mats[name],'retention_mualem')\n"
for name,target,content in [('mobility','7a82912bba43d231510dc1720ba3c715c7531213c16c2c6609ebaa0b8f284938',s.replace(block,'')),('issue_field','6cdfbe0d37131a2aae4301a99aaf6ba6f1bc70d9aa00cd763b05f4eaed304220',s.replace(block,'').replace('else H.CassSaitoMaterial','else CassHydraulicMaterial'))]:
 for newline in ['\n','\r\n']:
  raw=content.replace('\n',newline).encode()
  if hashlib.sha256(raw).hexdigest()==target:
   out=b/f'source_snapshots/{name}/electrical_correction_screen.py';out.parent.mkdir(exist_ok=True,parents=True);out.write_bytes(raw);print('recovered',name,target);break
 else:print('NOT RECOVERED',name)
# Capture exact sources for active/completed new formulations, including helpers.
dest=b/'source_snapshots/thermal_cross_v1'
for folder in ['soilsens/src/physics','soilsens/src/assessment','soilsens/experiments/darmstadt','proposal/code/07_local_ground_model']:
 for src in (r/folder).glob('*.py'):
  out=dest/src.relative_to(r);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,out)
print('source archive complete')
