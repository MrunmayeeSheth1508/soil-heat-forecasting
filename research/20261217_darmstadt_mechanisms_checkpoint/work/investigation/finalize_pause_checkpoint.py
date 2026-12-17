from pathlib import Path
import hashlib,json,shutil,subprocess,zipfile

BASE=Path.cwd();ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
DEST=ROOT/'research/20261217_darmstadt_mechanisms_checkpoint';RESULT=ROOT/'soilsens/results/darmstadt/mechanism_20261217'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
log=BASE/'work/investigation/checkpoint_tests_final.txt'
assert '142 passed in 91.59s' in log.read_text(encoding='utf8')
for filename in ['PROGRESS.md','V4_TRACEABILITY.md']:
 p=ROOT/'soilsens'/filename;s=p.read_text(encoding='utf8')
 s=s.replace('A full 140-test suite passed before the last changes; the fresh checkpoint test receipt records the current suite result.','The exact paused source passes **142 tests in 91.59 s**; the earlier 140-test result remains archived separately.')
 p.write_text(s,encoding='utf8')
p=BASE/'outputs/Darmstadt_Paused_Checkpoint.md';s=p.read_text(encoding='utf8').replace('a fresh full-suite result is recorded with this checkpoint once completed.','the exact current source now passes **142 tests in 91.59 s**, with its captured log preserved.');p.write_text(s,encoding='utf8')
shutil.copyfile(ROOT/'soilsens/docs/DARMSTADT_RESUME.md',BASE/'outputs/Darmstadt_Resume.md')
p=BASE/'outputs/Physics_Checkpoint.md';s=p.read_text(encoding='utf8');s=s.split('\nThe user subsequently authorised')[0];s+='\nThe user subsequently authorised pushing the Codex branch; both initial checkpoint commits were pushed. Main was unchanged. A later user-requested paused research checkpoint is documented in Darmstadt_Paused_Checkpoint.md.\n';p.write_text(s,encoding='utf8')
shutil.copyfile(log,RESULT/'checkpoint_tests_final.txt')

# Preserve every new workspace script, execution log and user-facing report.
for folder in ['work/investigation','outputs']:
 for src in sorted((BASE/folder).rglob('*')):
  if not src.is_file() or '__pycache__' in src.parts or src.suffix=='.pyc':continue
  dst=DEST/src.relative_to(BASE);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)

# Index exact executed-source bytes without silently substituting current files.
catalogue={}
for parent in [RESULT/'source_snapshots',ROOT/'research/20261217_physics_checkpoint/work/implementation/study_source',ROOT/'research/20261217_physics_checkpoint/work/implementation/study_source_v2',ROOT/'research/20261217_physics_checkpoint/work/implementation/study_source_v3']:
 for p in parent.rglob('*.py'):
  catalogue.setdefault(sha(p),[]).append(p.relative_to(ROOT).as_posix())
for part in ['01_Soil_and_Climate','02_Electricity_and_Cables','03_Installation_and_Materials']:
 for data_file in (ROOT/'SoilSens_Ampacity_Dataset'/part).glob('*.csv'):catalogue.setdefault(sha(data_file),[]).append(data_file.relative_to(ROOT).as_posix())
for folder in ['soilsens/src/physics','soilsens/experiments/darmstadt','proposal/code/07_local_ground_model']:
 for p in (ROOT/folder).glob('*.py'):catalogue.setdefault(sha(p),[]).append(p.relative_to(ROOT).as_posix())
archive=ROOT/'research/20261217_physics_checkpoint/outputs/SoilSens_Physics_Changed_Files.zip'
with zipfile.ZipFile(archive) as z:
 for name in z.namelist():
  if name.endswith('.py'):catalogue.setdefault(hashlib.sha256(z.read(name)).hexdigest(),[]).append(archive.relative_to(ROOT).as_posix()+'::'+name)
unresolved=[];examined=0
for p in RESULT.rglob('*.json'):
 try:j=json.loads(p.read_text(encoding='utf8'))
 except Exception:continue
 records=j.get('source_sha256',{}) if isinstance(j,dict) else {}
 if not isinstance(records,dict):continue
 for name,digest in records.items():
  if not isinstance(digest,str) or len(digest)!=64:continue
  examined+=1
  if digest not in catalogue:unresolved.append(dict(result=p.relative_to(ROOT).as_posix(),source=name,sha256=digest))
(DEST/'executed_source_catalogue.json').write_text(json.dumps(dict(catalogue=catalogue,source_references_examined=examined,unresolved=unresolved,interpretation='Unresolved entries, if any, remain explicit; current source is never substituted for an executed version.'),indent=2),encoding='utf8')

historical=json.loads((ROOT/'research/20261217_physics_checkpoint/historical_result_provenance.json').read_text(encoding='utf8'))
for row in historical:
 data=(ROOT/row['path']).read_bytes()
 assert hashlib.sha256(data).hexdigest()==row['sha256'] or hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest()==row['canonical_lf_sha256'],row['path']
assert not subprocess.check_output(['git','-C',str(Path(r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting')),'status','--porcelain'],text=True)
for p in RESULT.rglob('*.npz'):
 with zipfile.ZipFile(p) as z:assert z.testzip() is None,str(p)

files={p for directory in [DEST,RESULT] for p in directory.rglob('*') if p.is_file()}
for rel in subprocess.check_output(['git','-C',str(ROOT),'diff','--name-only'],text=True).splitlines():files.add(ROOT/rel)
for rel in subprocess.check_output(['git','-C',str(ROOT),'ls-files','--others','--exclude-standard','soilsens'],text=True).splitlines():files.add(ROOT/rel)
receipt=dict(files_preserved=len(files)-int((DEST/'manifest.json') in files),historical_results_verified=len(historical),original_checkout_clean=True,test_result='142 passed in 91.59s',executed_source_references_checked=examined,unresolved_executed_source_references=len(unresolved),research_paused=True,main_merge_performed=False)
(BASE/'outputs/Darmstadt_Checkpoint_Verification.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
shutil.copyfile(BASE/'outputs/Darmstadt_Checkpoint_Verification.json',DEST/'outputs/Darmstadt_Checkpoint_Verification.json')
manifest=[]
for p in sorted(files):
 if p.name=='manifest.json' and p.parent==DEST:continue
 row=dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
 if not (p.is_relative_to(DEST) or p.is_relative_to(RESULT)):row['canonical_lf_sha256']=hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
 manifest.append(row)
(DEST/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
print(json.dumps(receipt,indent=2))
if unresolved:print('Unresolved source keys:',sorted(set(x['source'] for x in unresolved)))
