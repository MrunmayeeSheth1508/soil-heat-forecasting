"""Finish initial controls, then add an admissible orthogonal mesh/sector pair."""
from pathlib import Path
import time,json,shutil,subprocess,sys
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/framework_20261217/engineering_resolution'


def main():
 while not (B/'COMPLETED.json').exists():time.sleep(30)
 if (B/'sectors16_mesh2/COMPLETED.json').exists():print('FOLLOWUP_ALREADY_COMPLETED');return
 for name in ['protocol.json','executed_runner.py','COMPLETED.json','summary.csv']:
  dest=B/('initial_'+name)
  if not dest.exists():shutil.copy2(B/name,dest)
 p=R/'soilsens/experiments/coupled/engineering_resolution.py';text=p.read_text()
 old="dict(id='sectors32_mesh2',angular_sectors=32,h_fine_m=.002)]"
 new="dict(id='sectors32_mesh2',angular_sectors=32,h_fine_m=.002),dict(id='sectors16_mesh2',angular_sectors=16,h_fine_m=.002)]"
 if old in text:text=text.replace(old,new);p.write_text(text)
 else:assert new in text
 (B/'CONTROL_EXTENSION.json').write_text(json.dumps(dict(reason='32sectors at4mm is refused by the angular boundary resolution guard. Keep that failure; add16sectors at2mm to separate mesh refinement at16sectors from angular refinement at2mm.',
  unchanged='Materials, forcing, loading, time integration and numerical guards remain unchanged. Completed controls are read from receipts, not recomputed.'),indent=2))
 result=subprocess.run([sys.executable,'-u','soilsens/experiments/coupled/engineering_resolution.py'],cwd=R)
 raise SystemExit(result.returncode)


if __name__=='__main__':main()
