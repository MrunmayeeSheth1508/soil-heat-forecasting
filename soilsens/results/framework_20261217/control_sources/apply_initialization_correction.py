"""Correct the audited time mismatch after all public-v2 bound runs finish."""
from pathlib import Path
import sys,json,hashlib,subprocess,shutil,psutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217';W=Path(__file__).parent;sys.path[:0]=[str(R),str(W)]


def main():
 from soilsens.experiments.coupled.replay_lock import replay_lock
 with replay_lock(B/'checkpoint_operation_lock'):
  assert (B/'waveform_current_search/COMPLETED.json').exists(),'Wait for the source-bound waveform search'
  assert (B/'engineering_resolution/sectors16_mesh2/COMPLETED.json').exists(),'Wait for the source-bound resolution controls'
  active=[]
  for p in psutil.process_iter(['cmdline']):
   if any(Path(a).name in ['waveform_current_search.py','engineering_resolution.py'] for a in p.info['cmdline'] or []):active.append(p.pid)
  assert not active,active
  path=R/'soilsens/src/assessment/coupled_service.py';before=path.read_bytes()
  assert hashlib.sha256(before).hexdigest()=='d3a7ee916c24cd2b6787382b83961d2def10a69f12dcdf9ee05c553220eea4e3'
  archive=B/'source_before_initialization_time_fix';archive.mkdir(exist_ok=True);(archive/path.name).write_bytes(before)
  shutil.copy2(B/'INITIALIZATION_BUFFER_DIAGNOSTIC.json',archive/'INITIALIZATION_BUFFER_DIAGNOSTIC.json')
  text=before.decode().replace('\r\n','\n')
  old='angular_sectors=None, moisture_policy="strict"):';assert text.count(old)==1
  text=text.replace(old,'angular_sectors=None, moisture_policy="strict", initial_time_h=None):')
  old='    names = set(hmap.values())';assert text.count(old)==1
  text=text.replace(old,'''    initial_time_h=float(env.t_h[0] if initial_time_h is None else initial_time_h)
    if not np.isfinite(initial_time_h) or not env.t_h[0]<=initial_time_h<=env.t_h[-1]:
        raise ValueError("Native moisture initialization time is outside supplied environment")
    names = set(hmap.values())''')
  old='env.theta_at(Y.ravel(), env.t_h[0])';assert text.count(old)==1
  text=text.replace(old,'env.theta_at(Y.ravel(), initial_time_h)')
  old='mdl, flags, sf = make_model(env, cfg, hmap, native_proxy=native_proxy, **model_kw)';assert text.count(old)==1
  text=text.replace(old,'''mdl, flags, sf = make_model(env, cfg, hmap, native_proxy=native_proxy, initial_time_h=-float(pre_h), **model_kw)
        out["initialization"]=dict(native_moisture_time_h=-float(pre_h) if model_kw.get("native_init","background")=="background" else None,thermal_start_h=-float(pre_h),native_mode=model_kw.get("native_init","background"),scope="Declared warm-up start for background initialization; scenario water retains its configured state")''')
  path.write_text(text);shutil.copy2(W/'test_initialization_time.py',R/'soilsens/tests/test_initialization_time.py')
  log=B/'full_verification_initialization.txt'
  with log.open('w') as stream:run=subprocess.run([sys.executable,'-m','pytest','soilsens/tests','proposal/code/07_local_ground_model','-q','-p','no:cacheprovider'],cwd=R,stdout=stream,stderr=subprocess.STDOUT)
  assert run.returncode==0,log
  from record_current_verification import record
  verification=record(log)
  # Preserve the pre-correction mechanism diagnostic, then repeat the same commands.
  check=subprocess.run([sys.executable,'soilsens/scripts/diagnose_initialization_buffer.py'],cwd=R,capture_output=True,text=True);assert check.returncode==0,check.stderr
  after=json.loads((B/'INITIALIZATION_BUFFER_DIAGNOSTIC.json').read_text());old=json.loads((archive/'INITIALIZATION_BUFFER_DIAGNOSTIC.json').read_text())
  assert abs(after['peak_difference_C'])<1e-10
  result=dict(before_peak_difference_C=old['peak_difference_C'],after_peak_difference_C=after['peak_difference_C'],tests_passed=verification['tests_passed'],
   old_service_sha256=hashlib.sha256(before).hexdigest(),new_service_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
   scope='Corrected native initial moisture time only. Thermal start, material parameters, conservation/convergence guards and active frozen-protocol service dependencies unchanged. Public-v2 source-bound studies completed before this change; no journal identities rewritten.')
  (B/'INITIALIZATION_CORRECTION_COMPLETED.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':main()
