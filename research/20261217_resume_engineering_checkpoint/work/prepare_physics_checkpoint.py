from pathlib import Path
import hashlib,json,shutil,subprocess,sys,importlib.metadata

BASE=Path.cwd()
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
ORIGINAL=Path(r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting')
DEST=ROOT/'research/20261217_physics_checkpoint'
BASELINE='b6e31bc7dfba6a46e7b47704497cd4ce39f650f2'
assert subprocess.check_output(['git','-C',str(ROOT),'branch','--show-current'],text=True).strip()=='codex/physics-audit-corrections'
assert subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()==BASELINE
assert not subprocess.check_output(['git','-C',str(ORIGINAL),'status','--porcelain'],text=True)
DEST.mkdir(parents=True,exist_ok=False)
excluded=[]
for folder in ['outputs','work']:
 for src in sorted((BASE/folder).rglob('*')):
  if not src.is_file():continue
  rel=src.relative_to(BASE)
  if '__pycache__' in src.parts or src.suffix=='.pyc':continue
  if src.parent==BASE/'work' and (src.name in ['v4-full.txt','darmstadt-primary.txt'] or src.name.startswith(('v4-page-','darmstadt-paper-page-'))):
   excluded.append(dict(path=rel.as_posix(),sha256=hashlib.sha256(src.read_bytes()).hexdigest(),reason='Third-party full text/page extraction retained in original local workspace; source and hash recorded, not redistributed.'))
   continue
  dst=DEST/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
wb=ORIGINAL/'proposal/data/Data_CableTestSite_VerschaffelDrefkeetal2021.xlsx'
target=DEST/'inputs'/wb.name;target.parent.mkdir(exist_ok=True);shutil.copyfile(wb,target)
external=[]
for p,kind in [(Path(r'C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf'),'governing V4 specification'),(wb,'Darmstadt source workbook')]:
 external.append(dict(path=str(p),kind=kind,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),redistribution='Workbook retained under CC BY-NC 4.0; V4 PDF remains at original supplied path.'))
(DEST/'source_documents.json').write_text(json.dumps(dict(external_inputs=external,excluded_full_text=excluded,paper_doi='10.3390/en14217189',dataset_doi='10.48328/tudatalib-665'),indent=2),encoding='utf8')
history=[]
for rel in subprocess.check_output(['git','-C',str(ROOT),'ls-tree','-r','--name-only',BASELINE],text=True).splitlines():
 if '/results/' not in '/'+rel:continue
 p=ROOT/rel
 if not p.is_file():continue
 history.append(dict(path=rel,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),inherited_tree_commit=BASELINE,executed_solver_version='Use embedded run metadata if present; otherwise not recorded. Inherited tree commit is not asserted to be the executed solver.',disposition='Historical, retained byte-for-byte; not promoted to corrected-solver results.'))
(DEST/'historical_result_provenance.json').write_text(json.dumps(history,indent=2),encoding='utf8')
packages=sorted((d.metadata.get('Name',d.name),d.version) for d in importlib.metadata.distributions())
(DEST/'environment.json').write_text(json.dumps(dict(python=sys.version,platform=sys.platform,installed_packages=dict(packages)),indent=2),encoding='utf8')
(DEST/'requirements-numerics.txt').write_text(''.join(f'{n}=={importlib.metadata.version(n)}\n' for n in ['numpy','scipy','pandas','scikit-learn','pytest','matplotlib','openpyxl']),encoding='utf8')
readme='''# Verified physical correction checkpoint, 17 December 2026

This checkpoint preserves the conservative solver, regression tests, complete Stage 1/2 audit, 89 MF_III diagnostic settings (87 completed, two refused), SF V/VI and MF_IV thermal reconstructions, raw numerical results, invalidated preliminary runs, intermediate executed-source snapshots and source provenance. It does not claim experimental validation. No parameters were fitted by the correction campaign.

The original checkout remains at b6e31bc7dfba6a46e7b47704497cd4ce39f650f2. Historical tracked results remain in their original locations, unchanged. historical_result_provenance.json identifies each inherited result by bytes and baseline tree; where no executed-source hash was recorded, that version remains explicitly unknown. Intermediate post-audit source snapshots and per-run JSON hashes are preserved under work/implementation and in outputs/Physics_Corrections_Evidence.zip. Invalidated/incomplete supplementary passes are labelled and must not be scored as successful experiments.

Start with outputs/Physics_Corrections_Implementation_Report.md and outputs/Stage_3_Reconstruction_Findings.md. Numerical tests pass 129/129; this is not experimental validation. Nominal MF_III sheath MAE remains 20.74/11.21/29.69 C for sand/silt/loam; sand drying remains deficient. Prescribed measured sand moisture is an externally driven diagnostic, not a forecast.

From repository root:

```powershell
python research/20261217_physics_checkpoint/verify_checkpoint.py
python -m pytest soilsens/tests proposal/code/07_local_ground_model -q
python research/20261217_physics_checkpoint/work/implementation/comparison_diagnostics.py --root . --out <new_json>
python soilsens/experiments/darmstadt/audit_reconstruction.py --root . --out <new_directory> --cases reconciled --modes liquid_vapour --warmup-water fixed --end 648 --dt 0.5 --hfine 0.006
python research/20261217_physics_checkpoint/work/implementation/supplementary_reconstructions.py --root . --out <new_nonexistent_directory>
```

Use explicit root/output paths for archived workspace scripts: some original orchestration/packaging scripts retain their original absolute paths and are preserved as execution evidence, not a portable entry point. Main solver inputs are the repository's processed CSVs. The original workbook is retained in inputs/ under its CC BY-NC 4.0 attribution: Verschaffel-Drefke et al. (2021), DOI 10.48328/tudatalib-665; paper DOI 10.3390/en14217189. Third-party full-text extracts and page screenshots remain outside Git; source_documents.json records their hashes and local source locations. The governing V4 PDF remains at its user-supplied location and is identified by hash.

requirements-numerics.txt pins the tested numerical dependencies; environment.json records the complete installed environment. Existing source metadata distinguishes implemented, numerically verified and experimentally unresolved behaviour. No push or main merge is part of this checkpoint.
'''
(DEST/'README.md').write_text(readme,encoding='utf8')
verifier='''from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent
root=here.parents[1]
manifest=json.loads((here/'manifest.json').read_text(encoding='utf8'))
for row in manifest:
 p=root/row['path']
 assert p.is_file(),str(p)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],str(p)
for row in json.loads((here/'historical_result_provenance.json').read_text(encoding='utf8')):
 assert hashlib.sha256((root/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
print(f'Verified {len(manifest)} checkpoint files and all inherited historical results.')
'''
(DEST/'verify_checkpoint.py').write_text(verifier,encoding='utf8')
for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
 p=ROOT/'soilsens'/name;s=p.read_text(encoding='utf8')
 header='''## Current checkpoint status — 17 December 2026

The conservative physical correction campaign is preserved in [the reproducible checkpoint](../research/20261217_physics_checkpoint/README.md). The current source passes 129 tests. The checkpoint contains all audit reports, diagnostic scripts, source snapshots, 89 MF_III settings (87 completed; two footprint-resistance refusals), final SF V/VI and MF_IV thermal results, and their numerical/provenance records. Historical results remain unchanged and separately indexed; an inherited Git tree does not establish an unrecorded executed solver version.

Current issue-state MF_III sheath MAE is 20.74 C sand, 11.21 C silt and 29.69 C loam. Severe sand drying is not reproduced. Prescribed measured moisture improves sand thermal MAE to 9.34–9.36 C at admissible 4/2 mm resolution but leaves significant error; it is a conditional diagnostic using future observations. Numerical verification is not experimental validation. Supplementary SF V/VI conductor and pipe targets sometimes favour conflicting soil scenarios; MF_IV silt remains underpredicted.

The sections below include historical findings and earlier statuses. They retain their original result/formulation provenance and are superseded by this current status where inconsistent. Historical engineering current estimates have not been rerun with the corrected solver and are not newly verified by this checkpoint. The warm-up, explicit-waveform and result-acceptance code contracts are corrected; historical invalid warm-up/shape results remain invalid pending reruns. The ML residual-pool protocol defect remains open and outside this physics campaign.

The next investigation separates the residual thermal discrepancy (electrical/cable/contact/local dry-layer/initial/boundary hypotheses) from temperature-constrained hydraulic drying. Any physical extension requires primary literature, conservation-preserving verification, a controlled hypothesis register and separately declared calibration/evaluation data. There is no validated engineering current gain, dry-out-time prediction or physical-runaway claim. Commit locally on the correction branch only; do not push or merge main.

'''
 first=s.find('\n')+1;s=s[:first]+'\n'+header+s[first:];p.write_text(s,encoding='utf8')
paths=[p for p in DEST.rglob('*') if p.is_file()]
paths.extend(ROOT/p for p in subprocess.check_output(['git','-C',str(ROOT),'diff','--name-only'],text=True).splitlines())
paths.extend(ROOT/p for p in subprocess.check_output(['git','-C',str(ROOT),'ls-files','--others','--exclude-standard','soilsens'],text=True).splitlines())
manifest=[dict(path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(set(paths))]
(DEST/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
print(json.dumps(dict(checkpoint=str(DEST),files=len(manifest),historical_results=len(history),bytes=sum(p.stat().st_size for p in paths)),indent=2))
