from pathlib import Path
import json,subprocess
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting');b=r/'soilsens/results/darmstadt/continuation_20261217'
for rel in ['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md']:
 p=r/rel;s=p.read_text(encoding='utf8');prefix=s.split('\n---\n',1)[0];prefix=prefix.replace('The new complete numerical suite is running.','The complete updated numerical suite passes 182 tests.')
 original=subprocess.check_output(['git','show','cc54921:'+rel],cwd=r).decode('utf8')
 p.write_bytes((prefix+'\n---\n\n'+original).encode('utf8'))
p=b/'CONTINUATION_STATUS.md';s=p.read_text(encoding='utf8').replace('The complete updated suite is running; its log is numerical_tests.txt.','The complete updated suite passes **182 tests in 310.45 s**; its log is numerical_tests.txt.');s+='\nFirst completed full 840 h sector comparison, 8 -> 16 at 4 mm and 0.5 h: maximum/mean sheath difference 0.533606/0.450617 C; maximum conductor hotspot difference 1.28930 C; maximum probe moisture difference 0.00166009. Primary 24-648 h 16-sector MAE is 6.25285 C, drying recovery 69.6389%. This is one convergence increment, not a completed multidimensional convergence claim. The corrected persistence baseline gives 869.375 A with complete refined check and +1 A exceedance. Remaining calculations are active.\n';p.write_bytes(s.encode())
files=[p,b/'numerical_tests.txt',b/'numerical_tests_error.txt',b/'RESIDUAL_ALIGNMENT_VERIFICATION.json',b/'.gitattributes']
files += list((b/'matched_evaluation').glob('*'))
files += list((b/'source_snapshots').rglob('*'))
files += list((b/'batch1').rglob('*'))
for directory in ['batch1_retry1','batch2','batch3']:
 files+=list((b/directory/'executed_source').rglob('*'))
 files += [b/directory/'executed_source_sha256.json']
for directory in b.iterdir():
 if not directory.is_dir() or directory.name.startswith('batch'):continue
 for path in directory.glob('*.json'):
  try:d=json.loads(path.read_text())
  except Exception:continue
  if not isinstance(d,dict) or 'status' not in d:continue
  if 'completed_end_h'in d:
   # A written final status is immutable after this case; failed prefixes retained too.
   files += list(directory.glob(path.stem+'*'))
   if (directory/'request.json').exists():files.append(directory/'request.json')
  elif d.get('run_id'):
   files.append(path);files+=list((directory/'runs'/d['run_id']).glob('*'))
 for path in directory.glob('*environment.csv'):files.append(path)
 for name in ['forecast_input_audit.json','forecast_provenance.json']:
  if (directory/name).exists():files.append(directory/name)
files=[str(p.relative_to(r)) for p in files if p.is_file()]
files += ['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md','soilsens/experiments/darmstadt/consolidate_continuation.py','soilsens/experiments/coupled/engineering_input_scores.py']
for start in range(0,len(files),80):subprocess.run(['git','add','--',*files[start:start+80]],cwd=r,check=True)
subprocess.run(['git','diff','--cached','--check'],cwd=r,check=True)
subprocess.run(['git','commit','--quiet','-m','Verify 182 tests and checkpoint completed angular transfer and full-period sector comparison'],cwd=r,check=True)
subprocess.run(['git','push','origin','HEAD:refs/heads/codex/physics-audit-corrections'],cwd=r,check=True)
print(subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True))
