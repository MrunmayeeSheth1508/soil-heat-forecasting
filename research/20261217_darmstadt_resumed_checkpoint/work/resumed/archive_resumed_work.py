from pathlib import Path
import hashlib,json,shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');w=Path.cwd();out=r/'research/20261217_darmstadt_resumed_checkpoint';out.mkdir(exist_ok=False,parents=True)
(out/'.gitattributes').write_text('* -text -diff -whitespace\n',encoding='utf8')
shutil.copytree(w/'work/resumed',out/'work/resumed',ignore=shutil.ignore_patterns('__pycache__','*.tmp'))
(out/'README.md').write_text('''# Exact resumed-investigation workspace archive

This preserves execution helpers, draft/partial assessment previews, diagnostic experiments, raw logs and integrity-check attempts from the resumed work. Canonical reusable entry points are in `soilsens/experiments/darmstadt`; use `soilsens/results/darmstadt/resumed_20261217/REPRODUCE.md`. Archived orchestration helpers retain historical absolute paths and must not be rerun over current evidence.

Previews are not final experimental conclusions. The first integrity preview incorrectly treated an input CSV source as if it had to be Python; that checker restriction was corrected and the actual input bytes resolve. The first transaction regressions intentionally fail on the pre-correction code. Final results, invalidations, state validity and successful verification are authoritative in the final report/receipt. All historical sources remain separately preserved with SHA256 provenance.
''',encoding='utf8')
rows=[dict(path=f.relative_to(r).as_posix(),bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in sorted(out.rglob('*')) if f.is_file()]
(out/'manifest.json').write_text(json.dumps(rows,indent=2),encoding='utf8');print('Archived',len(rows),'workspace artifacts.')
