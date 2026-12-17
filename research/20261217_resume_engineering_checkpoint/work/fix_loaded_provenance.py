from pathlib import Path
import hashlib,json,shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
for folder in ['soilsens/src/physics','soilsens/src/assessment','soilsens/experiments/darmstadt','soilsens/experiments/coupled','proposal/code/07_local_ground_model']:
 for p in (r/folder).glob('*.py'):
  q=b/'source_snapshots/integral_verified_v1'/p.relative_to(r);q.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(p,q)
shutil.copyfile(Path(__file__).parent/'correction_all_tests_integral.log',b/'numerical_tests_172.txt')
# Existing service reads source files again at every assessment, even if a long
# process still executes older imported modules. Preserve results; issue an exact
# archived-source execution manifest instead of silently rewriting old records.
manifest={}
for label,folder in [('engineering_modes','before_integral'),('engineering_ducted','integral_verified_v1')]:
 root=b/'source_snapshots'/folder
 files=[r/'soilsens/src/physics'/name for name in ['coupled.py','hydro.py','surface.py']]+[r/'soilsens/src/assessment/coupled_service.py']
 entries={}
 for src in files:
  archived=root/src.relative_to(r)
  if not archived.exists():
   # Surface remained unchanged from the atmosphere integration throughout both processes.
   archived=b/'source_snapshots/atmosphere_and_transfer_v1'/src.relative_to(r)
  entries[str(src.relative_to(r))]={'sha256':hashlib.sha256(archived.read_bytes()).hexdigest(),'exact_source':str(archived.relative_to(r))}
 manifest[label]={'actual_imported_sources':entries,'scope':'Process imported these immutable versions before later editing. Later per-assessment on-disk fingerprints may name newer bytes; this manifest corrects the execution attribution without changing original results. Other unedited sources retain their recorded fingerprints.'}
(b/'ENGINEERING_LOADED_SOURCE_MANIFEST.json').write_text(json.dumps(manifest,indent=2))
p=r/'soilsens/src/assessment/coupled_service.py';s=p.read_text();anchor='RUNS = Path(__file__).resolve().parents[2] / "results" / "coupled_runs"'
s=s.replace(anchor,'''# Capture identity when importing code, not when a later case happens to run.
# This matters for long batches while another process edits the checkout.
from ..physics import integral_conductivity as _integral
_LOADED_PHYSICS_SOURCE_SHA256={Path(p).name:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in
    (C.__file__,H.__file__,E.__file__,INS.__file__,SF.__file__,C.X2D.__file__,C.R.__file__,_integral.__file__)}
_LOADED_ASSESSMENT_SOURCE_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

'''+anchor)
old='''        out["physics_source_sha256"]={Path(p).name:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in
            (C.__file__,H.__file__,E.__file__,INS.__file__,SF.__file__,C.X2D.__file__,C.R.__file__)}'''
assert old in s;s=s.replace(old,'''        out["physics_source_sha256"]=dict(_LOADED_PHYSICS_SOURCE_SHA256)
        out["assessment_source_sha256"]=_LOADED_ASSESSMENT_SOURCE_SHA256
        out["source_fingerprint_scope"]="Imported module versions captured at service import; later checkout edits do not change this execution identity"''');p.write_text(s)
p=r/'soilsens/experiments/coupled/corrected_engineering.py';s=p.read_text().replace("p.add_argument('--arrangement');","p.add_argument('--arrangement');p.add_argument('--mode');")
s=s.replace("if a.arrangement:specs=", "if a.mode:specs=[x for x in specs if x[0]==a.mode]\nif a.arrangement:specs=");p.write_text(s)
print('loaded-source fingerprint capture corrected; original raw results preserved with archived execution attribution')
