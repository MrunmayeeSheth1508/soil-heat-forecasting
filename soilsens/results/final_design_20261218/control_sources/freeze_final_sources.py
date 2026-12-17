"""Archive exact verified bytes; line endings are part of restart identity."""
from pathlib import Path
import json,hashlib,shutil,sys
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218';record=json.loads((B/'CURRENT_VERIFICATION.json').read_text());manifest={}
revision=hashlib.sha256(json.dumps(record['verified_sources'],sort_keys=True).encode()).hexdigest()[:12]
archive_root='verified_sources_'+revision
for relative,sha in record['verified_sources'].items():
 source=R/relative;assert hashlib.sha256(source.read_bytes()).hexdigest()==sha
 dest=B/archive_root/relative;dest.parent.mkdir(parents=True,exist_ok=True)
 if dest.exists():assert hashlib.sha256(dest.read_bytes()).hexdigest()==sha,'Do not overwrite an archived verified version'
 else:shutil.copy2(source,dest)
 manifest[relative]=sha
(B/'VERIFIED_SOURCE_ARCHIVE.json').write_text(json.dumps(dict(archive_root=archive_root,tests_passed=record['tests_passed'],files_sha256=manifest,scope='Exact regression-tested source bytes, including line endings. Restoring these exact verified bytes is not a journal-signature migration. Earlier immutable source archives remain separately preserved.'),indent=2))
p=R/'.gitattributes';text=p.read_text()
for line in ['soilsens/results/final_design_20261218/control_sources/** -text','soilsens/results/final_design_20261218/verified_sources/** -text -diff','soilsens/results/final_design_20261218/verified_sources_*/** -text -diff','soilsens/results/final_design_20261218/checkpoint_log.txt -text -diff','soilsens/results/final_design_20261218/*.log -text -diff','soilsens/results/final_design_20261218/logs/*.log -text -diff']:
 if line not in text:text+='\n'+line+'\n'
p.write_text(text)
print('ARCHIVED_EXACT_VERIFIED_SOURCE_BYTES',len(manifest))
