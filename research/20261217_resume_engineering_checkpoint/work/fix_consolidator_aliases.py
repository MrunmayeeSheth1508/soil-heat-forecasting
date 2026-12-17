from pathlib import Path
p=Path('soilsens/experiments/darmstadt/consolidate_continuation.py')
s=p.read_text()
old='df=pd.read_csv(r/row.source);axs[0].plot(df.t_h,df.T_sheath_C,label=row.case);axs[1].plot(df.t_h,df.theta_probe)'
new="df=pd.read_csv(r/row.source);tc=next(c for c in ['T_sheath_C','sheath_mean_C','T_sheath_model_C'] if c in df);mc=next(c for c in ['theta_probe','theta_probe_mean','theta_probe_model'] if c in df);axs[0].plot(df.t_h,df[tc],label=row.case);axs[1].plot(df.t_h,df[mc])"
assert old in s;p.write_text(s.replace(old,new))
