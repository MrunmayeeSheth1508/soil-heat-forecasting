"""Make rerunning completed studies preserve their executed-source manifests."""
from pathlib import Path
import json,hashlib,subprocess,sys
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217'
jobs=[('fixed_waveform_engineering','fixed_waveform_engineering'),('engineering_transport_ablations','engineering_transport_ablations'),('engineering_resolution','engineering_resolution')]
for script,folder in jobs:
 p=R/'soilsens/experiments/coupled'/(script+'.py');s=p.read_text()
 guard=" if (O/'COMPLETED.json').exists()"+(" and (O/'sectors16_mesh2/COMPLETED.json').exists()" if script=='engineering_resolution' else '')+":print('SKIP_COMPLETED_STUDY');return\n"
 if guard not in s:
  assert s.count('def main():\n')==1
  archive=B/'source_before_completed_study_guards';archive.mkdir(exist_ok=True);(archive/p.name).write_bytes(p.read_bytes())
  p.write_text(s.replace('def main():\n','def main():\n'+guard))
records=[]
for script,folder in jobs:
 paths=[B/folder/name for name in ['protocol.json','executed_runner.py','COMPLETED.json']]
 assert all(p.exists() for p in paths)
 before={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
 result=subprocess.run([sys.executable,'soilsens/experiments/coupled/'+script+'.py'],cwd=R,capture_output=True,text=True)
 assert result.returncode==0 and 'SKIP_COMPLETED_STUDY' in result.stdout,(script,result.stdout,result.stderr)
 after={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
 assert before==after
 records.append(dict(study=folder,immutable_files_sha256=after,scope='Reinvoked actual runner; all completed source/protocol/result receipts remained byte-for-byte identical. No numerical computation repeated.'))
(B/'COMPLETED_STUDY_PROVENANCE_VERIFICATION.json').write_text(json.dumps(records,indent=2));print('STUDY_PROVENANCE_CHECKED',len(records))
