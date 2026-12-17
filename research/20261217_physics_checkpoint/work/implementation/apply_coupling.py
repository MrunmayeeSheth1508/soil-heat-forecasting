from pathlib import Path
import ast
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
def edit(rel,fn):
 p=ROOT/rel;s=fn(p.read_text(encoding='utf-8-sig'));ast.parse(s);p.write_text(s,encoding='utf8')
def rep(s,a,b):
 assert a in s,a[:100]
 return s.replace(a,b)

def coupled(s):
 s=rep(s,'        X2D.FOOTPRINT_AREA_CORRECTION = bool(footprint_correction)\n','')
 s=rep(s,'self.th = X2D.build_model(cfg, refine)','self.th = X2D.build_model(cfg, refine, footprint_correction=footprint_correction)')
 s=rep(s,'            k[sel], Cv[sel] = kk, cc','            cc += H.RHO_W*H.C_W*np.maximum(theta[sel]-self.hy.phi[sel],0.)\n            k[sel], Cv[sel] = kk, cc')
 s=rep(s,'        self._apply_props(self.theta0)\n        if self.transport','        self._apply_props(self.theta0)\n        self.hy.temperature=self.th.T_field().copy()\n        if self.surface is not None:\n            self.surface.reset()\n        if self.transport')
 s=rep(s,'        self.th.T = s.T.copy()','        self.th.T = s.T.copy()\n        self.hy.temperature=self.th.T_field().copy()')
 s=rep(s,'                    accepted.append(self.record())','                    self.last_diagnostics = d\n                    accepted.append(self.record())')
 a=s.index('                self.last_diagnostics = {"coupled_substeps"');b=s.index('                return self.last_diagnostics',a)
 s=s[:a]+'''                aggregate={"coupled_substeps":n}
                for item in diagnostics:
                    for key,value in item.items():
                        if isinstance(value,bool):aggregate[key]=aggregate.get(key,False) or value
                        elif key in ("total_water_m3_per_m","balance_gross_m3_per_s"):aggregate[key]=value
                        elif "residual" in key:aggregate[key]=max(abs(aggregate.get(key,0.)),abs(value))
                        else:aggregate[key]=aggregate.get(key,0.)+value
                self.last_diagnostics=aggregate
''' +s[b:]
 a=s.index('    def _step_once(');b=s.index('    def record(',a)
 s=s[:a]+Path('work/implementation/coupled_methods.py').read_text()+s[b:]
 s=rep(s,'        return row\n','        row.update(getattr(self,"last_diagnostics",{}))\n        return row\n')
 s=rep(s,'        if not np.all(np.isfinite(T))','        if self.transport and (self.th.T_field()[self.hy.active].min()<0. or self.th.T_field()[self.hy.active].max()>95.):\n            raise CoupledInstability("Unfrozen, sub-boiling soil model supports active ground temperatures from 0 to 95 C")\n        if not np.all(np.isfinite(T))')
 return s
edit('soilsens/src/physics/coupled.py',coupled)

def surface(s):
 a=s.index('    def flux(');b=s.index('    def snapshot(',a)
 s=s[:a]+'''    def rain_rate(self,t_h):
        # Hour-ending interval depth: rate at t[k] applies on (t[k-1],t[k]].
        i=int(np.clip(np.searchsorted(self.t_h,t_h,side="left"),0,len(self.t_h)-1))
        return max(float(self.rain[i]),0.)

    def exchange(self,t_h):
        inf=min(self.rain_rate(t_h),self.cap)
        beta=float(np.clip((self.theta_top_fn()-self.theta_w)/max(self.theta_fc-self.theta_w,1e-9),0.,1.))
        return inf,beta*self.e_pot

    def runoff_rate(self,t_h):
        return max(self.rain_rate(t_h)-self.cap,0.)

    def water_temperature(self,t_h,local):
        return np.asarray(self.water_temperature_fn(t_h) if self.water_temperature_fn else local,float)

    def flux(self,t_h):
        inf,ev=self.exchange(t_h)
        return inf-ev

    def account(self,t_h,dt_s):
        """Legacy explicit accounting; coupled runs integrate accepted hydraulic exchanges."""
        inf,ev=self.exchange(t_h)
        self.account_accepted(dict(infiltration_m_s=inf*dt_s,evaporation_m_s=ev*dt_s,runoff_m_s=self.runoff_rate(t_h)*dt_s))

    def account_accepted(self,diag):
        self.infiltrated_m+=diag.get("infiltration_m_s",0.)
        self.evaporated_m+=diag.get("evaporation_m_s",0.)
        self.runoff_m+=diag.get("runoff_m_s",0.)

    def reset(self):
        self.infiltrated_m=self.runoff_m=self.evaporated_m=0.
        self._last_t=None

''' +s[b:]
 s=rep(s,'theta_top_fn, e_pot_mm_h=0.0):','theta_top_fn, e_pot_mm_h=0.0, water_temperature_fn=None):')
 s=rep(s,'        self.theta_top_fn = theta_top_fn','        self.theta_top_fn = theta_top_fn\n        self.water_temperature_fn = water_temperature_fn')
 s=rep(s,'Soil heat carried by infiltrating water and the latent cooling of surface evaporation are not applied to the thermal side (declared omission).',
 'Accepted infiltration and evaporation have separate sensible/vapour enthalpy boundary fluxes in hydro.py. Incoming rain temperature defaults to local soil temperature unless supplied explicitly; no atmospheric energy balance is inferred.')
 return s
edit('soilsens/src/physics/surface.py',surface)

def cross(s):
 s=rep(s,'def build_model(cfg, refine=1.0):','def build_model(cfg, refine=1.0, footprint_correction=None):\n    footprint_correction = FOOTPRINT_AREA_CORRECTION if footprint_correction is None else bool(footprint_correction)')
 s=rep(s,'        if FOOTPRINT_AREA_CORRECTION:','        if footprint_correction:')
 s=rep(s,'R_footprint_corr=R_corr))','R_footprint_corr=R_corr, footprint_correction=footprint_correction))')
 start=s.index('def _assemble(m):')+len('def _assemble(m):')
 s=s[:start]+'''
    # Recompute geometry corrections whenever moisture changes the ring conductivity.
    from scipy.ndimage import binary_dilation
    for ch in m.chains:
        correction=0.
        if ch.get("footprint_correction",False):
            ring=binary_dilation(ch["foot"]) & ~m.cable_footprint_mask & ~m.fixed
            conductivity=float(m.k[ring].mean()) if ring.any() else float(m.k[~m.cable_footprint_mask].mean())
            correction=math.log(ch["r_eff_m"]/ch["r_s_m"])/(2*math.pi*conductivity)
            if 1/ch["G_surf_raw"]+correction<=0:
                raise R.ConfigError("Footprint correction gives nonpositive resistance; refine geometry")
        ch["R_footprint_corr"]=correction
        ch["G_surf"]=1/(1/ch["G_surf_raw"]+correction+ch.get("R_contact",0.))
''' +s[start:]
 return s
edit('proposal/code/07_local_ground_model/cross_section_thermal_solver.py',cross)

def environment(s):
 idx=s.index('    def theta_at(')
 s=s[:idx]+'''    def T_at(self,y,t):
        col=np.array([np.interp(t,self.t_h,self.T[i]) for i in range(5)])
        return np.interp(y,DEPTHS_M,col)

''' +s[idx:]
 s=rep(s,'        return material.psi_of(np.clip(th, lo, hi))\n    return f','        return material.psi_of(np.clip(th, lo, hi))\n    f.temperature = env.T_at\n    return f')
 return s
edit('soilsens/src/physics/environment.py',environment)
print('Applied conserved phase equilibration, energy diagnostics, phase-aware surface exchange and dynamic footprint terms.')
