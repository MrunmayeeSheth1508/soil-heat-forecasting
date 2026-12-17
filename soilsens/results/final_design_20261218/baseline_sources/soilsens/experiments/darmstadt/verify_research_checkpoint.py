"""Verify historical bytes, executed-source resolution and the final evidence tree."""
from pathlib import Path
import argparse,hashlib,json,platform,re,subprocess,sys
import numpy as np,pandas as pd,scipy
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=a.root.resolve();b=r/'soilsens/results/darmstadt/resumed_20261217';a.out.mkdir(exist_ok=True,parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
historic=json.loads((r/'research/20261217_physics_checkpoint/historical_result_provenance.json').read_text(encoding='utf8'))
changed=[d['path'] for d in historic if not (r/d['path']).exists() or sha(r/d['path'])!=d['sha256']]
assert not changed,('Historical result bytes changed',changed)
sources={}
for rel in subprocess.check_output(['rg','--files','--hidden','-g','*.py','-g','!.git/**'],cwd=r,text=True).splitlines():
 f=r/rel;sources.setdefault(sha(f),[]).append(f.relative_to(r).as_posix())
references=[]
def walk(value,record,location=''):
 if not isinstance(value,dict):
    if isinstance(value,list):
        for i,v in enumerate(value):walk(v,record,location+f'[{i}]')
    return
 for key,v in value.items():
    here=location+'/'+key
    if key in ['source_sha256','archived_overlay_sha256'] and isinstance(v,dict):
        for name,digest in v.items():
            if isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest):references.append(dict(record=record,source=name,sha256=digest))
    elif key.endswith('.py') and isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v):references.append(dict(record=record,source=key,sha256=v))
    walk(v,record,here)
for folder in [r/'soilsens/results/darmstadt/mechanism_20261217',b]:
 for f in folder.rglob('*.json'):
    if f.name in ['FINAL_VERIFICATION.json']:continue
    walk(json.loads(f.read_text(encoding='utf8')),f.relative_to(r).as_posix())
 for f in folder.rglob('*_state.npz'):
    with np.load(f,allow_pickle=False) as z:
        if 'metadata_json' in z:walk(json.loads(str(z['metadata_json'].item())),f.relative_to(r).as_posix())
# A source map can also name an input dataset, not just Python code.
for reference in references:
    candidate=r/reference['source'].replace('\\','/')
    if reference['sha256'] not in sources and candidate.is_file() and candidate.resolve().is_relative_to(r):
        digest=sha(candidate)
        sources.setdefault(digest,[]).append(candidate.relative_to(r).as_posix())
missing=[d for d in references if d['sha256'] not in sources]
if missing:
 (a.out/'MISSING_SOURCE_REFERENCES.json').write_text(json.dumps(missing,indent=2),encoding='utf8')
 raise AssertionError(f'{len(missing)} executed source references have no exact preserved source bytes')
catalogue=[dict(sha256=digest,paths=paths) for digest,paths in sorted(sources.items()) if any(d['sha256']==digest for d in references)]
(a.out/'Executed_Source_Catalogue.json').write_text(json.dumps(catalogue,indent=2),encoding='utf8');pd.DataFrame(references).drop_duplicates().to_csv(a.out/'Executed_Source_References.csv',index=False)
cases=[]
for f in b.rglob('*.json'):
 d=json.loads(f.read_text(encoding='utf8'))
 if not isinstance(d,dict) or d.get('status') not in ['ok','failed','paused','ok_recovered_trajectory','failed_preflight','failed_report_only']:continue
 if 'source_snapshots' in f.parts:continue
 end=d.get('completed_end_h');csv=f.with_suffix('.csv')
 if end is None and csv.exists():
    frame=pd.read_csv(csv)
    if 't_h' in frame:end=float(frame.t_h.max())
 cases.append(dict(name=d.get('name',d.get('mode',f.stem)),status=d['status'],requested_end_h=d.get('requested_end_h'),completed_end_h=end,solver_formulation=d.get('formulation','See embedded source SHA / executed source'),source_reference_count=len(d.get('source_sha256',{})),diagnostics_scope=d.get('diagnostics_scope',d.get('scope','')),error=d.get('error'),record=f.relative_to(r).as_posix()))
pd.DataFrame(cases).to_csv(a.out/'Darmstadt_Final_Case_Register.csv',index=False)
environment=dict(transaction_contract='all_exits_restore_v2',python=sys.version,platform=platform.platform(),numpy=np.__version__,scipy=scipy.__version__,pandas=pd.__version__,formulation='conservative_phase_enthalpy_v5_owned_materials',base_main='b6e31bc7dfba6a46e7b47704497cd4ce39f650f2',branch=subprocess.check_output(['git','branch','--show-current'],cwd=r,text=True).strip())
assert environment['branch']=='codex/physics-audit-corrections'
(a.out/'Numerical_Environment.json').write_text(json.dumps(environment,indent=2),encoding='utf8')
test=r/'soilsens/results/darmstadt/resumed_20261217/numerical_tests_final.txt';match=re.search(r'(\d+) passed',test.read_text(encoding='utf8'));assert match and int(match[1])==151
manifest=[]
for f in sorted(b.rglob('*')):
 if not f.is_file() or '__pycache__' in f.parts or f.suffix=='.tmp' or f.name in ['Final_File_Manifest.json','FINAL_VERIFICATION.json']:continue
 manifest.append(dict(path=f.relative_to(r).as_posix(),bytes=f.stat().st_size,sha256=sha(f)))
(a.out/'Final_File_Manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
receipt=dict(status='verified',branch=environment['branch'],tests_passed=int(match[1]),historical_files_unchanged=len(historic),historical_changes=changed,executed_source_references_resolved=len(references),unique_executed_source_hashes=len(catalogue),missing_source_references=missing,evidence_files=len(manifest),evidence_manifest_sha256=sha(a.out/'Final_File_Manifest.json'),field_validation_claimed=False,transaction_contract='all_exits_restore_v2',inadmissible_historical_failed_state='cass_electrical_mfiii/sand_reconciled_liquid_vapour_final_state.npz; see FAILED_STATE_VALIDITY.json',merge_into_main=False,scope='File bytes and source references verified before final commit; Git commit/push/clean-tree receipt is recorded after commit.')
archive=r/'research/20261217_darmstadt_resumed_checkpoint/manifest.json'
if archive.exists():
    entries=json.loads(archive.read_text(encoding='utf8'))
    assert all(sha(r/item['path'])==item['sha256'] for item in entries),'Workspace archive bytes changed'
    receipt['workspace_archive_files_verified']=len(entries)
    receipt['workspace_archive_manifest_sha256']=sha(archive)
(a.out/'FINAL_VERIFICATION.json').write_text(json.dumps(receipt,indent=2),encoding='utf8');print(json.dumps(receipt,indent=2),flush=True)
