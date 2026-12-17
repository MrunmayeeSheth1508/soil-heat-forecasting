"""Past-only five-depth references; environmental models, not cable solvers."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))


def harmonic(past):
    from forecastlib import boundary_forecast
    return np.column_stack([boundary_forecast(pd.Series(past[:,d])) for d in range(5)])


def conduction(past,alpha=None):
    from heatsolver import make_grid,init_profile,simulate,sample
    if alpha is None:
        table=pd.read_csv(ROOT/'results/03_phase3_events_and_pilotA/archive_pre_diag/pilotA_part2_dev.csv')
        use=table.usable & pd.to_datetime(table.start).dt.year.le(2017) & table.w1_ident.astype(bool)
        alpha=float(np.exp(table.loc[use,'w1_lna'].median()))
    # Original C1 initialization accepts a last observation in the last4hours.
    profile=pd.DataFrame(past).ffill(limit=3).iloc[-1].to_numpy()
    if not np.isfinite(profile).all():raise ValueError('Operational conduction baseline lacks a valid issue profile')
    forecast=harmonic(past);z,_=make_grid(.05,1.,38)
    initial=init_profile(z,np.array([.05,.1,.2,.5,1.]),profile)
    result=sample(simulate(alpha,np.r_[profile[0],forecast[:,0]],np.r_[profile[4],forecast[:,4]],z,initial),z,[.05,.1,.2,.5,1.])[1:]
    return result,dict(alpha_m2_s=alpha,alpha_source='development-only archived identified pilot fits; median exp(logalpha)',
        scope='C1 environmental uniform-diffusivity column extended to five sampled depths; forecast top/bottom from past harmonic rule. Not a local cable model.')
