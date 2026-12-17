"""Locate transient timestep differences and distinguish output/load averaging."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R),str(R/'proposal/code/07_local_ground_model')];B=R/'soilsens/results/framework_20261217';O=B/'consolidated'


def main():
 import reconstruct_darmstadt as D
 _,L,_,_=D.load();ti,current=D.ser_of(L,'MF_III_CL_LOAD_II','electrical_load_A');current=np.maximum(current,0.)
 def rms(lo,hi):
  t=np.r_[lo,ti[(ti>lo)&(ti<hi)],hi];v=np.interp(t,ti,current)
  return float(np.sqrt(np.sum(np.diff(t)*(v[:-1]**2+v[:-1]*v[1:]+v[1:]**2)/3)/(hi-lo)))
 case='cass_cond_gain7_integral_rain.csv';coarse=pd.read_csv(B/'local_surface_20mm_full'/case);fine=pd.read_csv(B/'local_surface_20mm_quarter'/case)
 rows=[];summary=[]
 for column in ['T_sheath_C','T_conductor_max_C','theta_probe']:
  for sample,t in [('union_with_linear_interpolation',np.union1d(coarse.t_h,fine.t_h)),('common_output_endpoints',np.intersect1d(coarse.t_h,fine.t_h))]:
   e=np.interp(t,fine.t_h,fine[column])-np.interp(t,coarse.t_h,coarse[column]);j=int(abs(e).argmax())
   summary.append(dict(observable=column,sample=sample,max_abs_difference=float(abs(e).max()),worst_time_h=float(t[j]),bias=float(np.trapezoid(e,t)/840.)))
   if column=='T_conductor_max_C':
    selected=[]
    for i in np.argsort(abs(e))[::-1]:
     if any(abs(t[i]-old)<2. for old in selected):continue
     hour=float(t[i]);selected.append(hour);end=.5*np.ceil(hour/.5-1e-10);lo=end-.5
     rows.append(dict(sample=sample,time_h=hour,fine_minus_coarse_C=float(e[i]),coarse_interval_start_h=lo,coarse_interval_end_h=end,
      coarse_RMS_A=rms(lo,end),fine_first_RMS_A=rms(lo,lo+.25),fine_second_RMS_A=rms(lo+.25,end),
      raw_current_at_time_A=float(np.interp(hour,ti,current))))
     if len(selected)==5:break
 pd.DataFrame(summary).to_csv(O/'Surface_Timestep_Endpoint_Check.csv',index=False);pd.DataFrame(rows).to_csv(O/'Surface_Timestep_Load_Events.csv',index=False)
 (O/'Surface_Timestep_Event_Scope.json').write_text(json.dumps(dict(scope='Same raw measured current, but each solver step uses its own exact intervalRMS. Halving dt changes both implicit integration and the heat-source binning. Union-time interpolation errors and common endpoint differences are distinguished. These are calculated conductor/sheath differences, not conductor measurements from MFIII. Full840h global peak differences and moisture errors remain in the primary convergence table.'),indent=2))
 print(pd.DataFrame(summary).to_string(index=False));print(pd.DataFrame(rows).head(5).to_string(index=False))


if __name__=='__main__':main()
