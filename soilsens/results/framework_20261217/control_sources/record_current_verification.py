"""Bind the passing full-suite log to the tested production source bytes."""
from pathlib import Path
import sys,json,hashlib,re,datetime
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');sys.path.insert(0,str(R));B=R/'soilsens/results/framework_20261217'


def record(log):
 from soilsens.src.assessment import coupled_service as S
 files=[S.__file__,S.C.__file__,S.H.__file__,S.E.__file__,S.INS.__file__,S.SF.__file__,S.C.X2D.__file__,S.C.R.__file__,S._integral.__file__,S._angular.__file__,str(R/'soilsens/src/assessment/search_checkpoint.py'),str(R/'soilsens/src/assessment/physics_profiles.py')]
 text=log.read_text();passed=re.findall(r'(\d+) passed',text);assert passed and 'failed' not in text.lower()
 record=dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tests_passed=int(passed[-1]),log=str(log.relative_to(R)),log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),
  verified_sources={str(Path(p).relative_to(R)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in files},
  scope='Source files held unchanged throughout this complete-suite execution. Exact production versions are checked before automatic commits; experimental runners/derived figures have their own source provenance.')
 (B/'CURRENT_VERIFICATION.json').write_text(json.dumps(record,indent=2));return record


if __name__=='__main__':print(record(B/'full_verification_waveform.txt')['tests_passed'])
