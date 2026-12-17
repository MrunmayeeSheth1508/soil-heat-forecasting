from pathlib import Path
p=Path('soilsens/experiments/darmstadt/consolidate_continuation.py');s=p.read_text(encoding='utf8')
s=s.replace("peak_error=float(v.max()-y[s].max()),transient_delta_error=", "peak_error=float(v.max()-y[s].max()),peak_time_error_h=float(t[s][np.argmax(v)]-t[s][np.argmax(y[s])]),transient_delta_error=")
needle="  trans.append(dict(source=str(path.relative_to(r))"
replacement="""  series='MF_IV_'+d['loading']+'_conductor_'+('fluidized_backfill' if d['bed']=='fbf' else d['bed'])
  ts,ys=D.ser_of(T,series,'temperature_C');frame=pd.read_csv(path.with_suffix('.csv'))
  d['conductor']=score(ts,ys,frame,'T_conductor_mean_C',24.,d['requested_end_h'])
  trans.append(dict(source=str(path.relative_to(r))"""
assert needle in s;s=s.replace(needle,replacement)
p.write_text(s,encoding='utf8')
