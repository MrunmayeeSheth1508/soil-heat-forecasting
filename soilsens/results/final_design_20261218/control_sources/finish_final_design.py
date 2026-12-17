"""Finish sequential reference replays and publish verified complete-only deliverables."""
from pathlib import Path
import sys,subprocess,json,datetime,time,shutil,argparse,hashlib,os,tempfile
import psutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218';W=Path(__file__).parent


def checked():
 record=json.loads((B/'CURRENT_VERIFICATION.json').read_text())
 assert all(hashlib.sha256((R/p).read_bytes()).hexdigest()==h for p,h in record['verified_sources'].items()),'Final source tree differs from regression-tested code'


def execute(name):
 with (B/(name+'.log')).open('a') as stream:
  p=subprocess.run([sys.executable,'-u',str(W/(name+'.py'))],cwd=R,stdout=stream,stderr=subprocess.STDOUT)
 if p.returncode:raise RuntimeError(name+' failed; inspect the saved log')


def main():
 p=argparse.ArgumentParser();p.add_argument('--wait-pid',type=int);a=p.parse_args()
 if a.wait_pid:
  try:owner=psutil.Process(a.wait_pid);created=owner.create_time()
  except psutil.NoSuchProcess:owner=None
  while owner is not None:
   try:
    if not owner.is_running() or owner.create_time()!=created:break
   except psutil.NoSuchProcess:break
   time.sleep(15.)
 if not (B/'ENGINEERING_COMPLETED.json').exists():raise RuntimeError('Main targeted stage interrupted; no completion is declared. Resume final_design_campaign.py first.')
 checked();execute('final_initialization_revalidation');execute('final_reference_replays');execute('final_surface_reference');checked()
 for name in ['consolidate_final_design','verify_final_evidence_reuse','final_design_v4','final_physical_fields','final_design_report']:execute(name)
 for name in ['final_surface_reference.py','final_freeze_validation.py','finish_final_design.py','final_design_report.py','final_design_v4.py','final_initialization_revalidation.py','final_reference_replays.py','consolidate_final_design.py','verify_final_evidence_reuse.py','final_physical_fields.py','REPRODUCE_FINAL.md']:
  source=W/name;dest=B/'control_sources'/name
  if source.resolve()!=dest.resolve():shutil.copy2(source,dest)
 shutil.copy2(W/'REPRODUCE_FINAL.md',B/'REPRODUCE_FINAL.md')
 state=json.loads((B/'FINAL_DELIVERY_STATUS.json').read_text());message='Complete final design adoption and targeted revalidation' if state['targeted_stage_complete'] else 'Preserve final design results and unresolved targeted revalidation'
 tests=json.loads((B/'CURRENT_VERIFICATION.json').read_text())['tests_passed']
 text=f'''# Final design consolidation status

The consolidated production solver/API passes {tests} tests. The final adoption stage status is **{'complete' if state['targeted_stage_complete'] else 'incomplete; see explicit pending/failed records'}**. See [final design and results](results/final_design_20261218/FINAL_DESIGN_RESULTS.md), [exact recommended settings](results/final_design_20261218/RECOMMENDED_CONFIGURATIONS.json), [adoption register](results/final_design_20261218/DESIGN_ADOPTION_REGISTER.csv), [current V4 traceability](results/final_design_20261218/FINAL_V4_TRACEABILITY.csv), [reproducibility](results/final_design_20261218/REPRODUCE_FINAL.md) and [API/UI handover](results/final_design_20261218/API_UI_HANDOVER.md).

Pointwise evaporation and actual top-cell materials are integrated in production, native moisture uses the declared warm-up start, waveforms and full-horizon search verification remain applied, and forecast checkpoints/features/training are unchanged. Earlier sources/results remain separately versioned, including the 45-request screening campaign and 32 replays. Silt/loam accuracy, station-specific native materials, atmospheric demand, wetting-front convergence and full V4/field validation remain unresolved scope. UI remains unchanged; main is not merged.

---

'''
 for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
  path=R/'soilsens'/name;path.write_text(text+path.read_text(encoding='utf8'),encoding='utf8')
 checked()
 execute('final_freeze_validation')
 with (B/'final_checkpoint.log').open('w') as stream:out=subprocess.run([sys.executable,str(W/'checkpoint_final_design.py'),'--message',message],stdout=stream,stderr=subprocess.STDOUT)
 if out.returncode:raise RuntimeError('Final checkpoint/push failed; inspect final_checkpoint.log')
 # Close/archive the first push log, then commit it with all output directed
 # outside the checkout so a completed freeze does not dirty its own log.
 with (Path(tempfile.gettempdir())/'soilsens_final_freeze_push.log').open('w') as stream:
  out=subprocess.run([sys.executable,str(W/'checkpoint_final_design.py'),'--message','Freeze final research evidence and closed execution logs'],stdout=stream,stderr=subprocess.STDOUT)
 if out.returncode:raise RuntimeError('Final log freeze/push failed; inspect temporary soilsens_final_freeze_push.log')
 print(json.dumps(state),flush=True)


if __name__=='__main__':
 try:main()
 except BaseException as error:
  (B/'FINALIZER_INTERRUPTED.json').write_text(json.dumps(dict(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),error=repr(error),scope='No final completion is claimed from an interrupted step; numerical journals and failed experiment evidence remain on disk.'),indent=2));raise
