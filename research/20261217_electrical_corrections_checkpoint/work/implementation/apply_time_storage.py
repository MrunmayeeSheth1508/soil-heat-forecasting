from pathlib import Path
import ast
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
def edit(rel,fn):
 p=ROOT/rel;s=fn(p.read_text(encoding='utf-8-sig'));ast.parse(s);p.write_text(s,encoding='utf8')
def rep(s,a,b):
 assert a in s,a[:100]
 return s.replace(a,b)
def radial(s):
 s=rep(s,'float(np.clip((T_C - 20.0) / 50.0, 0.0, 1.0))','np.clip((np.asarray(T_C) - 20.0) / 50.0, 0.0, 1.0)')
 i=s.index('# ----------------------------------------------------------------------------------------------- geometry / regions')
 s=s[:i]+'''def material_enthalpy(mat,theta,T_C):
    """Integral of Cv(T,theta)dT, referenced to 0 C (fixed local moisture)."""
    T=np.asarray(T_C,float);h=mat["heat_capacity"]
    if h["type"]=="constant_volumetric":
        return float(val(h["Cv_J_per_m3K"]))*T
    rho=float(val(h["dry_bulk_density_kg_per_m3"]))
    c0=float(val(h["solid_specific_heat_20C_J_per_kgK"]))
    slope=(float(val(h["solid_specific_heat_70C_J_per_kgK"]))-c0)/50.
    d=np.clip(T-20.,0.,50.)
    integral=.5*d*d+50.*np.maximum(T-70.,0.)
    return (rho*c0+theta*RHO_W*C_W)*T+rho*slope*integral


def event_time_grid(start,end,dt_s,events=()):
    if dt_s<=0 or end<start:
        raise ConfigError("Positive dt and ordered time bounds required")
    # Exact forcing events/endpoints, with nominal steps restarted at each event.
    knots=sorted(set([float(start),float(end)]+[float(t) for t in events if start<t<end]))
    times=[float(start)]
    for a,b in zip(knots[:-1],knots[1:]):
        while times[-1]+dt_s/3600.<b-1e-10:
            times.append(times[-1]+dt_s/3600.)
        times.append(b)
    return np.asarray(times)


''' +s[i:]
 a=s.index('    # heat capacities\n',s.index('def simulate'));b=s.index('    cond = ',a)
 s=s[:a]+'''    def enthalpy(Tvec):
        values=np.empty(N)
        for ri,region in enumerate(regions):
            mask=g["rid"]==ri
            values[mask]=material_enthalpy(mats[region["mat"]],region["theta"],Tvec[mask])*g["area"][mask]
        return values
    def capacities(Tvec):
        values=np.empty(N)
        for ri,region in enumerate(regions):
            mask=g["rid"]==ri
            values[mask]=heat_capacity(mats[region["mat"]],region["theta"],Tvec[mask])*g["area"][mask]
        return values
    events=list(hist["t_h"])+list(fut["t_h"])+list(bg["t_h"])
    t_grid=event_time_grid(t_hist0,t_end,dt_s,events)
    T_assessment=None
''' +s[b:]
 s=rep(s,'        t_old, t_new = t_grid[n - 1], t_grid[n]\n','        t_old, t_new = t_grid[n - 1], t_grid[n]\n        step_s=(t_new-t_old)*3600.\n')
 s=rep(s,'        C = capacities(T)\n','        H_old=enthalpy(T)\n        C = capacities(T)\n')
 s=rep(s,'        for _pic in range(picard):\n            Tc','        for _pic in range(picard):\n            delta=Tn-T\n            H_guess=enthalpy(Tn)\n            C=np.divide(H_guess-H_old,delta,out=capacities(T).copy(),where=np.abs(delta)>1e-7)\n            Tc')
 # Step-local partial durations throughout the transient function only.
 a=s.index('def simulate(');b=s.index('def steady_state(',a)
 part=s[a:b].replace('C / dt_s','C / step_s').replace('* dt_s','* step_s')
 part=part.replace('dE_cells = C * (Tn - T)','dE_cells = enthalpy(Tn)-H_old')
 a0=part.index('        if in_window and gen_a0 is None:');a1=part.index('        T = Tn',a0)
 part=part[:a0]+'''        if T_assessment is None and abs(t_new-t0)<1e-9:
            T_assessment=Tn.copy()
            gen_a0,out_a0,stored_a0=gen_cum,out_cum,stored_cum
        if t_old >= t0-1e-9:
            for ri in range(len(regions)):
                stored_reg_cum[ri]+=float(dE_cells[g["rid"]==ri].sum())
''' +part[a1:]
 c0=part.index('    # Enthalpy cross-check:');c1=part.index('    df.attrs.update(',c0)
 part=part[:c0]+'''    enthalpy_check={}
    if T_assessment is not None:
        change=enthalpy(T)-enthalpy(T_assessment)
        for ri,region in enumerate(regions):
            dH=float(change[g["rid"]==ri].sum());stored=stored_reg_cum[ri]
            enthalpy_check[region["name"]]=dict(dH_J_per_m=dH,stored_dE_J_per_m=stored,
                                              frac_diff=(dH-stored)/max(abs(dH),1e-12))
''' +part[c1:]
 s=s[:a]+part+s[b:]
 s=rep(s,'refine=1, I_lo=1.0,','refine=1, I_lo=0.0,')
 return s
edit('proposal/code/07_local_ground_model/radial_thermal_solver.py',radial)

def cross(s):
 s=rep(s,'    t_grid = np.arange(t_hist0, t_end + 1e-9, dt_s / 3600.0)',
 '''    bg=cfg["background"]
    bg_times=bg["temperature_profile"]["t_h"] if "temperature_profile" in bg else bg["temperature"]["t_h"]
    t_grid=R.event_time_grid(t_hist0,t_end,dt_s,list(hist["t_h"])+list(fut["t_h"])+list(bg_times))''')
 s=rep(s,'        t_old, t_new = t_grid[n - 1], t_grid[n]; tm = 0.5 * (t_old + t_new)',
 '        t_old, t_new = t_grid[n - 1], t_grid[n]; tm = 0.5 * (t_old + t_new)\n        step_s=(t_new-t_old)*3600.\n        lu=_lu(m,step_s)')
 a=s.index('def simulate(');b=s.index('def steady_state(',a)
 part=s[a:b].replace('m.C[free] / dt_s','m.C[free] / step_s').replace('gen * dt_s','gen * step_s').replace('out * dt_s','out * step_s')
 part=rep(part,'gen_a0, out_a0, stored_a0 = gen_cum - gen * step_s, out_cum - out * step_s, stored_cum - dE','gen_a0, out_a0, stored_a0 = gen_cum, out_cum, stored_cum')
 s=s[:a]+part+s[b:]
 return s
edit('proposal/code/07_local_ground_model/cross_section_thermal_solver.py',cross)
print('Applied exact endpoints/events and true radial material enthalpy with matched reporting intervals.')
