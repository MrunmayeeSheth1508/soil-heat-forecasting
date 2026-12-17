from pathlib import Path
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=Path.cwd();b=r/'soilsens/results/darmstadt/continuation_20261217';out=b/'matched_evaluation';out.mkdir(exist_ok=True)
d=b/'engineering_angular_modes_retry1'
observed=pd.read_csv(d/'observed_future_environment.csv');future=observed.t_h>0;rows=[]
fig,axs=plt.subplots(2,1,figsize=(10,6),sharex=True)
for mode in ['fixed_reference','persistence','trained_forecast']:
 df=pd.read_csv(d/(mode+'_environment.csv'))
 assert np.array_equal(df.t_h,observed.t_h)
 for depth in [.05,.1,.2,.5,1.]:
  for var,col in [('temperature',f'T_{depth}m_C'),('moisture',f'theta_{depth}m')]:
   e=(df.loc[future,col]-observed.loc[future,col]).to_numpy()
   rows.append(dict(mode=mode,depth_m=depth,variable=var,n=len(e),MAE=float(abs(e).mean()),RMSE=float(np.sqrt(np.mean(e*e))),bias=float(e.mean())))
 axs[0].plot(df.loc[future,'t_h'],df.loc[future,'T_0.5m_C'],label=mode)
 axs[1].plot(df.loc[future,'t_h'],df.loc[future,'theta_0.5m'])
axs[0].plot(observed.loc[future,'t_h'],observed.loc[future,'T_0.5m_C'],'k',label='Subsequently observed environment')
axs[1].plot(observed.loc[future,'t_h'],observed.loc[future,'theta_0.5m'],'k')
axs[0].legend(fontsize=8);axs[0].set_ylabel('50 cm background T (C)');axs[1].set_ylabel('50 cm background water fraction');axs[1].set_xlabel('Forecast lead (h)')
fig.tight_layout();fig.savefig(out/'Distinct_Forecast_Inputs.png',dpi=150)
pd.DataFrame(rows).to_csv(out/'environment_forecast_matched.csv',index=False)
print(pd.DataFrame(rows).groupby(['mode','variable']).MAE.mean().to_string())
