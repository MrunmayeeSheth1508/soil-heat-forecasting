"""Inventory saved coupled assessments by actual declared/buffer/state times."""
from pathlib import Path
import json,hashlib
import numpy as np,pandas as pd
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218'


def number(x):return float(x['value'] if isinstance(x,dict) else x)


def main():
 rows=[];seen=set()
 for p in (R/'soilsens/results').rglob('result.json'):
  if any(s in p.parts for s in ['baseline_sources','verified_sources']):continue
  try:d=json.loads(p.read_text())
  except (OSError,ValueError):continue
  if not isinstance(d,dict) or 'pre_h' not in d or 'physics_version' not in d:continue
  cfgp=p.parent/'config.json'
  if not cfgp.exists():continue
  key=str(p.parent.resolve())
  if key in seen:continue
  seen.add(key)
  try:
   cfg=json.loads(cfgp.read_text());profile=cfg['background']['temperature_profile'];times=np.asarray(profile['t_h'],float);depths=np.asarray(profile['depths_m'],float);values=np.asarray(profile['values'],float)
   pre=float(d['pre_h']);start=-pre;L=number(cfg['installation']['burial']['depth_m']);expected=float(np.interp(L,depths,[np.interp(start,times,row) for row in values]));actual=number(cfg['local_state']['backfill']['T_initial_C'])
  except (KeyError,ValueError,TypeError):continue
  native=d.get('initialization',{}).get('native_moisture_time_h');thermal_offset=actual-expected;extra=bool(times[0]<start-1e-9)
  status='exact_window_unaffected' if not extra else ('affected_thermal_reference' if abs(thermal_offset)>1e-9 else ('declared_start_correct' if native is not None and abs(float(native)-start)<1e-9 else 'extra_buffer_native_start_requires_review'))
  rows.append(dict(result=str(p.relative_to(R)),result_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),status=d.get('status'),station=d.get('station'),issue=d.get('issue'),tag=d.get('tag'),pre_h=pre,buffer_start_h=float(times[0]),declared_start_h=start,configured_thermal_C=actual,correct_declared_thermal_C=expected,thermal_reference_offset_C=thermal_offset,native_moisture_start_h=native,impact=status,assessment_source_sha256=d.get('assessment_source_sha256'),I_star_A=d.get('I_star_A'),peak_C=d.get('peak_C_at_proposed',d.get('peak_C'))))
 f=pd.DataFrame(rows);f.to_csv(B/'INITIALIZATION_EVIDENCE_IMPACT_AUDIT.csv',index=False)
 affected=f[~f.impact.isin(['exact_window_unaffected','declared_start_correct'])];affected.to_csv(B/'INITIALIZATION_AFFECTED_RESULTS.csv',index=False)
 (B/'INITIALIZATION_IMPACT_SCOPE.json').write_text(json.dumps(dict(saved_coupled_assessments_with_config=len(f),counts=f.impact.value_counts().to_dict(),scope='Inventory of saved coupled result.json/config.json pairs. Exact-window classification addresses this initialization defect only, not other historical solver/runner validity. Extra-buffer cases with unknown native initialization remain review-required. Failed or unsupported results are retained; source/results are not overwritten.'),indent=2))
 print('ASSESSED',len(f));print(f.impact.value_counts().to_string());print(affected[['result','pre_h','buffer_start_h','thermal_reference_offset_C','impact']].to_string(index=False))


if __name__=='__main__':main()
