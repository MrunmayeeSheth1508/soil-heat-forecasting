"""Preserve exact runtime dependencies named by accepted physical-state provenance."""
from pathlib import Path
import json,hashlib,shutil
import numpy as np
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/final_design_20261218'
states=sorted((B/'physical').glob('attempt*/cass_cond_gain7_integral_rain_accepted_state.npz'))
if not states:raise SystemExit('No accepted physical source context yet')
with np.load(states[-1],allow_pickle=False) as z:metadata=json.loads(str(z['metadata_json'].item()))
context=metadata['context'];sources=context.get('source_sha256',context.get('sources',{}));assert sources
for relative,expected in sources.items():
 p=R/relative;assert hashlib.sha256(p.read_bytes()).hexdigest()==expected,relative
 dest=B/'executed_physical_sources'/relative;dest.parent.mkdir(parents=True,exist_ok=True)
 if dest.exists():assert hashlib.sha256(dest.read_bytes()).hexdigest()==expected
 else:shutil.copy2(p,dest)
(B/'EXECUTED_PHYSICAL_SOURCE_ARCHIVE.json').write_text(json.dumps(dict(archive_root='executed_physical_sources',files_sha256=sources,scope='Exact bytes named by accepted physical execution, including CLI/checkpoint/experimental dependencies. These are execution-provenance bindings; the full production regression record remains separate.'),indent=2))
p=R/'.gitattributes';text=p.read_text();line='soilsens/results/final_design_20261218/executed_physical_sources/** -text -diff'
if line not in text:p.write_text(text+'\n'+line+'\n')
print('ARCHIVED_PHYSICAL_EXECUTION_DEPENDENCIES',len(sources))
