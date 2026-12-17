from pathlib import Path
import ast
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
def edit(rel,fn):
 p=ROOT/rel;s=fn(p.read_text(encoding='utf-8-sig'));ast.parse(s);p.write_text(s,encoding='utf8')
def rep(s,a,b):
 assert a in s,a[:100]
 return s.replace(a,b)
def radial(s):
 s=rep(s,'    knots=sorted(set([float(start),float(end)]+[float(t) for t in events if start<t<end]))',
 '''    # Decimal measurement times can differ by round-off at nominally equal knots.
    # Merge within 1e-8 h (36 microseconds), far below these hourly/minute inputs.
    raw=sorted(set([float(start),float(end)]+[float(t) for t in events if start<t<end]))
    knots=[raw[0]]
    for value in raw[1:]:
        if value-knots[-1] > 1e-8:knots.append(value)
        elif value==end:knots[-1]=float(end)''')
 return s
edit('proposal/code/07_local_ground_model/radial_thermal_solver.py',radial)
def cross(s):
 s=rep(s,'    key = round(dt_s, 6)',
 '''    if not np.isfinite(dt_s) or dt_s<=0:
        raise ValueError("Positive finite thermal timestep required")
    key = float(dt_s)  # Exact duration: rounded keys can reuse a different mass matrix.''')
 s=rep(s,'        m._lu[key] = splu(A)',
 '''        if len(m._lu)>=8:
            m._lu.pop(next(iter(m._lu)))
        m._lu[key] = splu(A)''')
 s=rep(s,'        self.T = Tn\n        return self.T',
 '''        Tc=[float((Tn[ch["idx"][ch["is_cond"]]]*w).sum()) for ch,w in zip(self.chains,cond_w)]
        final_source,_=_sources(self,Ic,Tc,0.5*(t_old+t_new))
        if S_extra is not None:final_source=final_source+S_extra
        Cold=self.C if C_prev is None else C_prev
        residual=self.C*Tn-Cold*self.T-dt_s*(final_source+bnd-self.K@Tn)
        scale=np.maximum.reduce([np.abs(Cold*self.T),np.abs(dt_s*final_source),np.ones(self.Ntot)])
        if np.any(np.abs(residual[free])>np.maximum(1e-5,1e-9*scale[free])):
            raise RuntimeError("thermal_step: local energy residual exceeds tolerance")
        self.thermal_diagnostics=dict(local_energy_residual_max_J_per_m=float(np.abs(residual[free]).max()),
                                      energy_residual_J_per_m=float(residual[free].sum()))
        self.T = Tn
        return self.T''')
 s=rep(s,'        # heat leaving: Dirichlet-profile boundaries + fixed cells',
 '''        equation_residual=m.C*(Tn-T)-step_s*(S+bnd-m.K@Tn)
        energy_scale=np.maximum.reduce([np.abs(m.C*T),np.abs(step_s*S),np.ones(m.Ntot)])
        if np.any(np.abs(equation_residual[free])>np.maximum(1e-5,1e-9*energy_scale[free])):
            raise RuntimeError(f"simulate: local energy residual exceeds tolerance at t={t_new:g} h")
        # heat leaving: Dirichlet-profile boundaries + fixed cells''')
 return s
edit('proposal/code/07_local_ground_model/cross_section_thermal_solver.py',cross)
print('Fixed exact-duration LU caching, coalesced coincident forcing times and guarded every thermal step by local energy residuals.')
