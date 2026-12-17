"""Commit only a regression-verified final-design source tree to the correction branch."""
from pathlib import Path
import hashlib,json,datetime,subprocess,re,shutil,argparse
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/final_design_20261218'
if not R.exists():R=Path(__file__).resolve().parents[4];B=R/'soilsens/results/final_design_20261218'


def sources():
 return {str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['soilsens/src/physics','soilsens/src/assessment','soilsens/src/forecasting','soilsens/tests','proposal/code/07_local_ground_model'] for p in sorted((R/folder).glob('*.py'))}


def git(*args):
 run=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 if run.returncode:raise RuntimeError('Git '+str(args)+' failed: '+run.stdout)
 return run.stdout


def main():
 p=argparse.ArgumentParser();p.add_argument('--record-verification',action='store_true');p.add_argument('--message',required=True);a=p.parse_args()
 assert git('branch','--show-current').strip()=='codex/physics-audit-corrections'
 record=B/'CURRENT_VERIFICATION.json'
 if a.record_verification:
  log=B/'full_verification.txt';content=log.read_text(encoding='utf8');match=re.search(r'(\d+) passed',content)
  assert match and not re.search(r'\d+ failed|ERRORS|FAILURES',content)
  record.write_text(json.dumps(dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tests_passed=int(match[1]),log=str(log.relative_to(R)),log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),verified_sources=sources(),scope='Complete final-design production regression suite. Targeted experiment results have separate source-bound receipts; historical verification remains separately archived.'),indent=2))
  import sys
  subprocess.run([sys.executable,str(Path(__file__).parent/'final_design_documents.py')],check=True)
  subprocess.run([sys.executable,str(Path(__file__).parent/'freeze_final_sources.py')],check=True)
 verification=json.loads(record.read_text());assert verification['verified_sources']==sources(),'Current sources/tests differ from verified checkpoint'
 control=B/'control_sources';control.mkdir(exist_ok=True)
 for name in ['final_surface_reference.py','ACTIVE_FINAL_HANDOFF.md','watch_final_execution.py','archive_executed_physical_sources.py','complete_adoption_scope.py','final_freeze_validation.py']:
  source=Path(__file__).parent/name
  if source.exists() and source.resolve()!=(control/name).resolve():shutil.copy2(source,control/name)
 for name in ['audit_final_initialization_impact.py','checkpoint_current_progress.py','record_thermal_adoption.py','FINAL_API_HANDOVER.md','finish_final_design.py','final_design_report.py','final_initialization_revalidation.py','correct_thermal_buffer_initialization.py','REPRODUCE_FINAL.md','verify_final_evidence_reuse.py','final_reference_replays.py','final_physical_fields.py','freeze_final_sources.py','restore_final_sources.py','final_design_v4.py','consolidate_final_design.py','final_design_campaign.py','final_revalidation.py','checkpoint_final_design.py','final_design_documents.py','fix_final_operational_hours.py','final_adoption_tests.py','install_production_surface.py','install_final_profiles_api.py','complete_final_api_identity.py','finalize_provenance_fields.py','final_surface_class.py','final_profile_extension.py','final_design_api.py','final_loading.py']:
  source=Path(__file__).parent/name
  if source.exists() and source.resolve()!=(control/name).resolve():shutil.copy2(source,control/name)
 print(git('diff','--check'))
 print(git('add','.gitattributes','soilsens/src','soilsens/tests','soilsens/experiments','soilsens/results/final_design_20261218','soilsens/results/framework_20261217/AMPACITY_PROGRESS.json','soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md'))
 if git('diff','--cached','--name-only').strip():print(git('commit','-m',a.message))
 print(git('push','origin','HEAD:codex/physics-audit-corrections'))
 print(git('status','--short','--branch'))


if __name__=='__main__':main()
