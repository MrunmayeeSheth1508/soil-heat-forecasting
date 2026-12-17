from pathlib import Path
import hashlib,shutil
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
snap=ROOT/'soilsens/results/darmstadt/mechanism_20261217/source_snapshots/physical_v3_contact'
for rel in ['soilsens/src/physics/hydro.py','soilsens/src/physics/coupled.py','proposal/code/07_local_ground_model/cross_section_thermal_solver.py','proposal/code/07_local_ground_model/radial_thermal_solver.py']:
 p=ROOT/rel;q=snap/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
p=ROOT/'soilsens/src/physics/hydro.py';s=p.read_text(encoding='utf8')
s=s.replace('psi_sat_m=-0.01, specific_storage=1e-4, psi_max_pos=20.0, K_scale=1.0):','psi_sat_m=-0.01, specific_storage=1e-4, psi_max_pos=20.0, K_scale=1.0, dry_endpoint_head_m=None):')
needle='        self.measured_retention_range = (float(r_th.min()), float(r_th.max()))\n'
extension='''        # Optional explicitly assumed adsorptive dry tail. Measured/retained
        # nodes and their existing K values are preserved; only the interval
        # below the original numerical endpoint is extended. This is not a PDI
        # fit or an identified dry film conductivity. h0=-1e5 m is the customary
        # oven-dry scale pF=7 (Peters 2013, doi:10.1002/wrcr.20548).
        self.dry_endpoint_head_m = None if dry_endpoint_head_m is None else float(dry_endpoint_head_m)
        if self.dry_endpoint_head_m is not None:
            h0=self.dry_endpoint_head_m
            if not np.isfinite(h0) or h0>=self.psi_tab[0]:
                raise ValueError("Dry endpoint head must be finite and drier than the retained curve")
            dry_theta=np.geomspace(1e-8,self.th_tab[0],80)[:-1]
            log_head=np.log10(-h0)+(np.log10(-self.psi_tab[0])-np.log10(-h0))*dry_theta/self.th_tab[0]
            self.psi_tab=np.r_[-10.**log_head,self.psi_tab]
            self.K_tab=np.r_[np.full(len(dry_theta),self.K_tab[0]),self.K_tab]
            self.th_tab=np.r_[dry_theta,self.th_tab]
            self.C_tab=np.gradient(self.th_tab,self.psi_tab)
            self.dK_tab=np.gradient(self.K_tab,self.th_tab)
'''
assert needle in s;s=s.replace(needle,needle+extension)
needle='    # --- vectorised relations.'
s=s.replace(needle,'        if self.dry_endpoint_head_m is not None:\n            self.assumptions["dry_endpoint"] = f"Unmeasured log-head adsorptive continuation below original endpoint to theta=1e-8 at h={self.dry_endpoint_head_m} m; original capillary K floor retained; not a film-flow fit"\n\n'+needle)
s=s.replace('            if v.size and (v.min() <= M.theta_r or v.max() >= M.theta_s):','            lower=0.0 if M.dry_endpoint_head_m is not None else M.theta_r\n            if v.size and (v.min() <= lower or v.max() >= M.theta_s):')
needle='        for it in range(1,max_iter+1):\n'
new='''        # A relative flux residual alone is unattainable when all physical
        # rates approach roundoff. Use tighter physical-volume tolerances than
        # final mass acceptance, without weakening any non-negligible flux.
        old_cell_mass=np.abs(m_n.ravel()*V)
        local_tolerance=np.maximum(1e-16,1e-12*old_cell_mass[active])
        global_tolerance=max(1e-15,1e-12*float(old_cell_mass[active].sum()))
        def physical_residual_small(residual):
            volume=residual[active]*dt
            return np.all(np.abs(volume)<=local_tolerance) and abs(float(volume.sum()))<=global_tolerance
'''
assert s.count(needle)==1;s=s.replace(needle,new+needle)
s=s.replace('            if r0<1e-10:\n','            if r0<1e-10 or physical_residual_small(R):\n')
s=s.replace('            if rt<1e-10 or (error<tol and rt<1e-7):break','            if rt<1e-10 or physical_residual_small(Rt) or (error<tol and rt<1e-7):break')
p.write_text(s,encoding='utf8')
p=ROOT/'proposal/code/07_local_ground_model/radial_thermal_solver.py';s=p.read_text(encoding='utf8')
needle='        xs, ys = curve\n        if not (xs.min() <= theta <= xs.max()):'
new='''        xs, ys = curve
        extension=c.get("dry_extension")
        if extension not in (None,"constant_to_zero"):
            raise ConfigError("Unknown dry thermal conductivity extension")
        if extension=="constant_to_zero" and 0.<=theta<xs.min():
            return float(ys[0])  # declared finite dry-matrix limit; theta is not clipped
        if not (xs.min() <= theta <= xs.max()):'''
assert needle in s;s=s.replace(needle,new);p.write_text(s,encoding='utf8')
p=ROOT/'soilsens/src/physics/coupled.py';s=p.read_text(encoding='utf8')
s=s.replace('FORMULATION_VERSION = "conservative_phase_enthalpy_v3_contact"','FORMULATION_VERSION = "conservative_phase_enthalpy_v4_dry_options"')
needle='        self.th = np.linspace(0.0005, phi_max, n)\n'
new='''        self.th = np.linspace(0.0005, phi_max, n)
        if any(M.get("conductivity",{}).get("dry_extension")=="constant_to_zero" for M in materials.values()):
            self.th=np.r_[np.geomspace(1e-8,self.th[0],40)[:-1],self.th]
'''
assert needle in s;s=s.replace(needle,new);p.write_text(s,encoding='utf8')
print('Added optional source-labelled dry endpoints and physical-unit near-equilibrium convergence.')
