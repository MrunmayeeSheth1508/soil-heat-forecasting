"""Controlled convergence increments, separating mesh, sector and timestep effects."""
from pathlib import Path
import argparse,json
import numpy as np,pandas as pd

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();r=a.root.resolve()
b=r/'soilsens/results/darmstadt/continuation_20261217';old=r/'soilsens/results/darmstadt/correction_20261217'
paths={
 '16s_1mm_05h':b/'continued_sand_angular16_h1/cass_cond_gain7_integral.csv',
 '8s_4mm_05h':old/'full_angular8_integral/cass_cond_gain7_integral.csv',
 '16s_4mm_05h':b/'sand_angular16_h4_retry1/cass_cond_gain7_integral.csv',
 '8s_2mm_05h':b/'sand_angular8_h2_retry1/cass_cond_gain7_integral.csv',
 '16s_2mm_05h':b/'sand_angular16_h2_retry1/cass_cond_gain7_integral.csv',
 '32s_2mm_05h':b/'sand_angular32_h2_retry1/cass_cond_gain7_integral.csv',
 '8s_4mm_025h':b/'sand_angular8_dt025_retry1/cass_cond_gain7_integral.csv',
 '8s_4mm_0125h':b/'continued_sand_angular8_dt0125_retry1_continued/cass_cond_gain7_integral.csv',
 '32s_1mm_05h':b/'sand_angular32_h1/cass_cond_gain7_integral.csv',
 '64s_1mm_05h':b/'sand_angular64_h1/cass_cond_gain7_integral.csv',
 '32s_2mm_025h':b/'sand_angular32_h2_dt025/cass_cond_gain7_integral.csv',
}
pairs=[('mesh','16s_2mm_05h','16s_1mm_05h'),('sectors','16s_1mm_05h','32s_1mm_05h'),('sectors','8s_4mm_05h','16s_4mm_05h'),('sectors','8s_2mm_05h','16s_2mm_05h'),('sectors','16s_2mm_05h','32s_2mm_05h'),('sectors','32s_1mm_05h','64s_1mm_05h'),('mesh','8s_4mm_05h','8s_2mm_05h'),('mesh','16s_4mm_05h','16s_2mm_05h'),('mesh','32s_2mm_05h','32s_1mm_05h'),('timestep','8s_4mm_05h','8s_4mm_025h'),('timestep','8s_4mm_025h','8s_4mm_0125h'),('timestep','32s_2mm_05h','32s_2mm_025h')]
def complete(path):
 if not path.exists() or not path.with_suffix('.json').exists():return False
 data=json.loads(path.with_suffix('.json').read_text(encoding='utf8'))
 return data.get('status')=='ok' and data.get('completed_end_h',-1)>=839.999 and data.get('requested_end_h',0)>=839.999

rows=[]
for kind,name1,name2 in pairs:
 if not complete(paths[name1]) or not complete(paths[name2]):continue
 d1=pd.read_csv(paths[name1]);d2=pd.read_csv(paths[name2])
 if d1.t_h.min()!=0 or d2.t_h.min()!=0 or min(d1.t_h.max(),d2.t_h.max())<839.999:continue
 t=np.union1d(d1.t_h,d2.t_h)
 for window,lo,hi in [('full',0,840),('primary',24,648),('rewetting',648,840)]:
  times=t[(t>=lo)&(t<=hi)]
  for field in ['T_sheath_C','T_conductor_max_C','theta_probe']:
   x=np.interp(times,d1.t_h,d1[field]);y=np.interp(times,d2.t_h,d2[field]);delta=y-x
   rows.append(dict(kind=kind,coarser=name1,finer=name2,window=window,observable=field,n=len(times),max_abs_difference=float(abs(delta).max()),time_mean_abs_difference=float(np.trapezoid(abs(delta),times)/(hi-lo)),bias=float(np.trapezoid(delta,times)/(hi-lo)),peak_delta=float(y.max()-x.max()),initial_delta=float(delta[0]),final_delta=float(delta[-1])))
out=b/'matched_evaluation';out.mkdir(exist_ok=True);df=pd.DataFrame(rows);df.to_csv(out/'controlled_convergence.csv',index=False)
print(df[(df.window=='full')&(df.observable=='T_sheath_C')][['kind','coarser','finer','max_abs_difference','time_mean_abs_difference']].to_string(index=False))
