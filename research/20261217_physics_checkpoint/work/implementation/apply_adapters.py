from pathlib import Path
import ast
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
def edit(rel,fn):
 p=ROOT/rel;s=fn(p.read_text(encoding='utf-8-sig'));ast.parse(s);p.write_text(s,encoding='utf8')
def rep(s,a,b):
 assert a in s,a[:100]
 return s.replace(a,b)
def service(s):
 s=rep(s,'x_half_m=x_half_m, depth_m=depth_m, circuit_spacing_m=circuit_spacing_m)',
 'x_half_m=x_half_m, depth_m=depth_m, circuit_spacing_m=circuit_spacing_m, pre_h=-float(env.t_h[0]), horizon_h=float(env.t_h[-1]))')
 s=rep(s,'env_override=None, tag="", I_guess=500.0, dt_h=1.0, **kw):','env_override=None, tag="", I_guess=500.0, dt_h=1.0, pre_h=PRE_H, horizon_h=HORIZON_H, **kw):')
 s=rep(s,'    scen = kw.pop("scenario", None)','    scen = kw.pop("scenario", None)\n    if kw:\n        raise ValueError(f"Unsupported assessment options: {sorted(kw)}")')
 s=rep(s,'prior_A=prior_A, case=case_kw','prior_A=prior_A, pre_h=pre_h, horizon_h=horizon_h, load_shape=getattr(shape_fn,"spec",None), case=case_kw')
 s=rep(s,'            env = E.build_environment(fc, mode)','            env = E.build_environment(fc, mode, pre_h=pre_h, horizon_h=horizon_h)')
 s=rep(s,'        if scen:\n','        if env.t_h[0] > -pre_h or env.t_h[-1] < horizon_h:\n            raise ValueError("Environment does not cover declared prior-load and assessment windows")\n        if scen:\n')
 s=s.replace('proposed_A or prior_A','prior_A if proposed_A is None else proposed_A')
 s=rep(s,'shape_fn=shape_fn, I_guess=I_guess, dt_h=dt_h)','shape_fn=shape_fn, I_guess=I_guess, dt_h=dt_h, pre_h=pre_h, horizon_h=horizon_h)')
 s=rep(s,'snap, warm = C.warm_up(mdl, prior_A, dt_h=dt_h)','snap, warm = C.warm_up(mdl, prior_A, t0=-pre_h, dt_h=dt_h)')
 s=rep(s,'lambda t: prior_A if proposed_A is None else proposed_A, HORIZON_H','lambda t: prior_A if proposed_A is None else proposed_A, horizon_h')
 s=rep(s,'out["balance_total_m3_per_s"] = mdl.hy.balance_total_m3_per_s()','out["balance_total_m3_per_s"] = mdl.hy.balance_total_m3_per_s()\n        out["balance_gross_m3_per_s"] = mdl.hy.balance_gross_m3_per_s()')
 s=rep(s,'scen, T_limit_C, prior_A, proposed_A, tag]','scen, T_limit_C, prior_A, proposed_A, pre_h, horizon_h, out["load_shape"], tag]')
 return s
edit('soilsens/src/assessment/coupled_service.py',service)

def environment(s):
 s=rep(s,'    t_h = np.arange(-pre_h, horizon_h + 1, dtype=float)',
 '''    if not isinstance(pre_h,int) or pre_h<1 or pre_h+1>len(fc["hist_T"]):
        raise ValueError("Declared warm-up requires available complete hourly history")
    t_h = np.arange(-pre_h, horizon_h + 1, dtype=float)''')
 return s
edit('soilsens/src/physics/environment.py',environment)

def runner(s):
 idx=s.index('def work(spec):')
 s=s[:idx]+'''class UnsupportedLoadShape(ValueError):
    pass


def load_shape(spec):
    """Explicit waveform only: historical named shapes have no stored definition."""
    if spec is None:return None
    if not isinstance(spec,dict):
        raise UnsupportedLoadShape(f"No authoritative waveform is supplied for {spec!r}; provide t_h, values_A and interpolation")
    import numpy as np
    times=np.asarray(spec["t_h"],float);values=np.asarray(spec["values_A"],float)
    kind=spec.get("interpolation","hold")
    if len(times)!=len(values) or len(times)<2 or not np.isfinite(times).all() or not np.isfinite(values).all() or np.any(np.diff(times)<=0) or np.any(values<0) or kind not in ("hold","linear"):
        raise UnsupportedLoadShape("Invalid explicit loading waveform")
    def current(t):
        if t<times[0] or t>times[-1]:raise UnsupportedLoadShape("Load shape does not cover requested horizon")
        return float(np.interp(t,times,values)) if kind=="linear" else float(values[max(0,np.searchsorted(times,t,side="right")-1)])
    current.events_h=times.tolist();current.spec=spec
    return current


''' +s[idx:]
 s=rep(s,'        env_override = None','        env_override = None\n        shape_fn=load_shape(spec.get("shape"))')
 s=rep(s,'dt_h=spec.get("dt_h", 1.0), tag=spec["id"], env_override=env_override, **kw)',
 'dt_h=spec.get("dt_h", 1.0), pre_h=spec.get("pre_h",96), shape_fn=shape_fn, tag=spec["id"], env_override=env_override, **kw)')
 s=rep(s,'    except Exception as e:                       # keep the failure',
 '    except UnsupportedLoadShape as e:\n        row=dict(id=spec["id"],status="unsupported_load_shape",error=str(e),group=spec.get("group"))\n    except Exception as e:                       # keep the failure')
 s=rep(s,'json.loads(ln)["status"].startswith("ok")','json.loads(ln)["status"] == "ok"')
 return s
edit('soilsens/experiments/coupled/run_matched.py',runner)
print('Applied explicit history/load propagation, zero-current handling and strict completion statuses.')
