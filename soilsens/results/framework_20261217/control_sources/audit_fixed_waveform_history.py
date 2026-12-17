"""Find historical fixed-waveform claims without altering historical evidence."""
from pathlib import Path
import subprocess,json,sys,hashlib
import pandas as pd
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';OLD='c12b24688cbb42e67282751b4f8bdda89f834bdbf107fc57eb6eb959eb71c1d6'


def main():
 result=subprocess.run(['rg','--no-ignore','-l','-F','load_shape','soilsens/results','-g','*.json'],cwd=R,capture_output=True,text=True)
 if result.returncode not in (0,1):raise RuntimeError(result.stderr)
 current=hashlib.sha256((R/'soilsens/src/assessment/coupled_service.py').read_bytes()).hexdigest()
 rows=[]
 for line in result.stdout.splitlines():
  path=R/line
  try:d=json.loads(path.read_text())
  except (ValueError,OSError):continue
  if not isinstance(d,dict) or not d.get('load_shape') or d.get('peak_C_at_proposed') is None:continue
  version=d.get('assessment_source_sha256')
  rows.append(dict(source=line,run_id=d.get('run_id'),status=d.get('status'),service_sha256=version,
   classification='confirmed_old_fixed_waveform_ignored' if version==OLD else ('corrected_waveform_service' if version==current else 'historical_source_review_required'),
   scope='Archived outputs preserved. Search multiplier experiments are excluded from this fixed-waveform audit. Classification is version-specific.'))
 pd.DataFrame(rows,columns=['source','run_id','status','service_sha256','classification','scope']).to_csv(B/'consolidated/Fixed_Waveform_Historical_Audit.csv',index=False)
 (B/'consolidated/Fixed_Waveform_Audit_Scope.json').write_text(json.dumps(dict(matching_result_files=len(rows),confirmed_old=sum(r['classification']=='confirmed_old_fixed_waveform_ignored' for r in rows),
  primary_population='All171 frozen assessments use constant loading and are unaffected. Exact old service is pinned for its journals; corrected fixed-waveform implementation has separate source identity.',
  integrity='No old result overwritten or silently rescored. Fixed and multiplier protocols are distinct.'),indent=2))
 print('MATCHED_FIXED_WAVEFORM_RESULT_FILES',len(rows))


if __name__=='__main__':main()
