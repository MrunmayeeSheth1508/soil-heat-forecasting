"""Verify or explicitly restore archived exact source bytes before strict replay."""
from pathlib import Path
import argparse,json,hashlib,shutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218'


def main():
 p=argparse.ArgumentParser();p.add_argument('--restore',action='store_true',help='Explicitly overwrite source files from the checksummed verified archive. Stop running experiments first.');a=p.parse_args()
 records=[json.loads((B/'VERIFIED_SOURCE_ARCHIVE.json').read_text())]
 if (B/'EXECUTED_PHYSICAL_SOURCE_ARCHIVE.json').exists():records.append(json.loads((B/'EXECUTED_PHYSICAL_SOURCE_ARCHIVE.json').read_text()))
 mismatch=[];seen={}
 for record in records:
  for relative,sha in record['files_sha256'].items():
   canonical=relative.replace('\\','/')
   if canonical in seen:assert seen[canonical]==sha
   seen[canonical]=sha
   source=B/record.get('archive_root','verified_sources')/canonical;target=R/canonical
   assert hashlib.sha256(source.read_bytes()).hexdigest()==sha,'Archived source checksum mismatch'
   if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest()!=sha:
    mismatch.append(relative)
    if a.restore:target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
 print(json.dumps(dict(verified_files=len(seen),mismatched_files=sorted(set(mismatch)),restored=bool(a.restore),scope='Exact byte restoration only. Does not alter model/input/state journals or weaken their signatures.'),indent=2))
 if mismatch and not a.restore:raise SystemExit(1)


if __name__=='__main__':main()
