from pathlib import Path
import hashlib,json,shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217';snap=b/'source_snapshots/screen_v1';files=[r/'soilsens/src/physics'/x for x in ['coupled.py','hydro.py']]+[r/'soilsens/experiments/darmstadt/electrical_correction_screen.py']
for f in files:
 d=snap/f.relative_to(r);d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,d)
(snap/'manifest.json').write_text(json.dumps({f.relative_to(r).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in files},indent=2),encoding='utf8')
p=r/'soilsens/src/physics/hydro.py';s=p.read_text(encoding='utf8').replace('K_scale=1.0, dry_endpoint_head_m=None):','K_scale=1.0, dry_endpoint_head_m=None, liquid_viscosity=False, stefan=False, pressure_Pa=101325., mobility_reference_C=20.):')
s=s.replace('        self.name, self.dataset_id = name, dataset_id', '''        self.liquid_viscosity=bool(liquid_viscosity);self.stefan=bool(stefan)
        self.pressure_Pa=float(pressure_Pa);self.mobility_reference_C=float(mobility_reference_C)
        if not np.isfinite(self.pressure_Pa) or self.pressure_Pa<=0.:raise ValueError("Positive gas pressure required")
        if not 0.<=self.mobility_reference_C<=60.:raise ValueError("Invalid hydraulic measurement reference temperature")
        self.name, self.dataset_id = name, dataset_id''')
old='        return D_A0 * (TK / 273.15) ** 1.75 * self.tortuosity * np.maximum(self.phi - theta, 0.0)'
new='''        diffusivity=D_A0 * (TK / 273.15) ** 1.75 * self.tortuosity * np.maximum(self.phi - theta, 0.0)
        if self.stefan:
            pv=self.rho_v(theta,T_C)*R_V*TK
            if np.any(pv>=self.pressure_Pa):raise InvalidMoistureState("Vapour pressure reaches prescribed gas pressure")
            diffusivity=diffusivity/(1.-pv/self.pressure_Pa)
        return diffusivity

    def liquid_mobility(self,T_C):
        """Viscosity-only incompressible-water K(T)/K(Tref), not a fitted scale.

        mu=2.414e-5*10**(247.8/(T_C+133.15)) Pa s; constant density
        is retained consistently with the conserved water-equivalent storage.
        """
        if not self.liquid_viscosity:return np.ones_like(np.asarray(T_C,float))
        return 10.**(247.8/(self.mobility_reference_C+133.15)-247.8/(np.asarray(T_C,float)+133.15))'''
assert old in s;s=s.replace(old,new)
s=s.replace('K_l = self._by_mat(lambda M, m: M.K_of(theta[m]))','K_l = self._by_mat(lambda M, m: M.K_of(theta[m])*(M.liquid_mobility(T[m]) if M.liquid_viscosity else 1.))')
s=s.replace('dKl = self._by_mat(lambda M,m: M.dK_of(theta[m]))*C','dKl = self._by_mat(lambda M,m: M.dK_of(theta[m])*(M.liquid_mobility(T[m]) if M.liquid_viscosity else 1.))*C')
needle='        return Kl,Kv,Cm,mass,f,dKl,dKv'
s=s.replace(needle,'''        if self.vapour and any(M.stefan for M in self.materials.values()):
            pv=rho_vs(T)*np.exp(u*G/(R_V*(T+273.15)))*R_V*(T+273.15)
            correction=self._by_mat(lambda M,m: pv[m]/(M.pressure_Pa-pv[m])*G/(R_V*(T[m]+273.15)) if M.stefan else np.zeros(np.count_nonzero(m)))
            dKv+=Kv*correction
'''+needle)
p.write_text(s,encoding='utf8')
p=r/'soilsens/experiments/darmstadt/checkpoint_io.py';s=p.read_text(encoding='utf8').replace('    if getattr(model,"physical_options",{}):', '''    for name,material in model.hmat.items():
        if getattr(material,"stefan",False) or getattr(material,"liquid_viscosity",False):
            result['materials'][name]['transport_options']={key:getattr(material,key) for key in ['stefan','liquid_viscosity','pressure_Pa','mobility_reference_C']}
    if getattr(model,"physical_options",{}):''');p.write_text(s,encoding='utf8')
p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';s=p.read_text(encoding='utf8').replace("case=='baseline'","case.startswith('base')").replace("case!='baseline'","not case.startswith('base')")
s=s.replace("mats[name]=factory(name,'DARM_'+name.upper(),phi,dry_endpoint_head_m=", "mats[name]=factory(name,'DARM_'+name.upper(),phi,liquid_viscosity='visc' in case,stefan='stefan' in case,dry_endpoint_head_m=")
s=s.replace("    while model.t_h<-1e-9:model.step(float(I[0]),min(a.dt,-model.t_h))", """    while model.t_h<-1e-9:
        model.step(float(I[0]),min(a.dt,-model.t_h))
        if conditioned and abs(model.t_h/24-round(model.t_h/24))<1e-9:print('initializing',case,offset,model.t_h,float(model.hy.mean_theta_mask(probe)),flush=True)""")
s=s.replace("status='ok';error=None;rows=[];", "m=None;status='ok';error=None;rows=[];").replace("if 'm' in locals() else {}","if m is not None else {}")
p.write_text(s,encoding='utf8');compile(s,str(p),'exec')
print('Implemented optional viscosity and Stefan mobility with consistent implicit derivatives; preserved executed v1 sources.')
