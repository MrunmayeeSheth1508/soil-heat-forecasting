"""Read-only final freeze audit against both working files and committed Git blobs."""
from pathlib import Path
import argparse,hashlib,io,json,subprocess


def main():
 default=Path(__file__).resolve().parents[4] if Path(__file__).parent.name=='control_sources' else Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
 parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=default);args=parser.parse_args();root=args.root.resolve()
 def git(*parts):return subprocess.check_output(['git',*parts],cwd=root,stderr=subprocess.PIPE).decode().strip()
 assert Path(git('rev-parse','--show-toplevel')).resolve()==root
 assert git('branch','--show-current')=='codex/physics-audit-corrections'
 assert not git('status','--porcelain'),'Finish checkpointing before the committed-evidence audit'
 base=root/'soilsens/results/final_design_20261218';freeze=base/'FINAL_RESEARCH_FREEZE.json';data=json.loads(freeze.read_text())
 bindings={p.replace('\\','/'):h for p,h in data['files_sha256'].items()}
 bindings[freeze.relative_to(root).as_posix()]=hashlib.sha256(freeze.read_bytes()).hexdigest()
 for relative,expected in bindings.items():
  assert hashlib.sha256((root/relative).read_bytes()).hexdigest()==expected,'Working evidence changed: '+relative
 request=''.join('HEAD:'+relative+'\n' for relative in bindings).encode()
 result=subprocess.run(['git','cat-file','--batch'],cwd=root,input=request,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
 stream=io.BytesIO(result.stdout)
 for relative,expected in bindings.items():
  header=stream.readline().split();assert len(header)==3 and header[1]==b'blob',relative
  payload=stream.read(int(header[2]));assert stream.read(1)==b'\n'
  assert hashlib.sha256(payload).hexdigest()==expected,'Committed bytes differ: '+relative
 assert not stream.read()
 verification=json.loads((base/'CURRENT_VERIFICATION.json').read_text())
 for relative,expected in verification['verified_sources'].items():
  assert hashlib.sha256((root/relative.replace('\\','/')).read_bytes()).hexdigest()==expected,'Verified numerical source changed: '+relative
 assert hashlib.sha256((root/verification['log'].replace('\\','/')).read_bytes()).hexdigest()==verification['log_sha256']
 try:main_ref=git('rev-parse','main')
 except subprocess.CalledProcessError:main_ref=None
 if main_ref is not None:assert main_ref==data['main_unchanged']
 print(json.dumps(dict(commit=git('rev-parse','HEAD'),branch=git('branch','--show-current'),working_tree_clean=True,working_and_committed_artifact_hashes_verified=len(bindings),regression_bound_sources_verified=len(verification['verified_sources']),tests_passed=verification['tests_passed'],local_main=main_ref,scope='Exact source/evidence consistency, not a new numerical execution or field-validation claim.'),indent=2))


if __name__=='__main__':main()
