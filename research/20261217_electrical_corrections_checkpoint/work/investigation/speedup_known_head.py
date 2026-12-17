from pathlib import Path
import shutil
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
snapshot=ROOT/'soilsens/results/darmstadt/mechanism_20261217/source_snapshots/physical_before_head_reuse'
for rel in ['soilsens/src/physics/hydro.py','soilsens/src/physics/coupled.py']:
    p=ROOT/rel;q=snapshot/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
p=ROOT/'soilsens/src/physics/hydro.py';s=p.read_text(encoding='utf8')
start=s.index('    def _fields(self, theta, u, T):');end=s.index('    def _face_G',start)
replacement='''    def _fields(self, theta, u, T):
        K_l = self._by_mat(lambda M, m: M.K_of(theta[m]))
        C_th = self._by_mat(lambda M, m: M.C_of(u[m]))
        TK = T + 273.15
        # u is already the pressure-head iterate and theta=theta_of(u).
        # Reuse it in the Kelvin law instead of numerically inverting theta
        # several times per residual/Jacobian. Equations and custom material
        # overrides are preserved; only redundant inverse work is removed.
        if self.vapour:
            kelvin_density=rho_vs(T)*np.exp(u*G/(R_V*TK))
            def vapour_conductivity(M,m):
                if getattr(M.K_vapour_iso,"__func__",None) is HydraulicMaterial.K_vapour_iso:
                    return M.D_air(T[m],theta[m])*kelvin_density[m]*G/(R_V*TK[m])/RHO_W
                return M.K_vapour_iso(theta[m],T[m])
            K_v=self._by_mat(vapour_conductivity)
        else:
            K_v=np.zeros_like(K_l)
        if self.vapour and self.vapour_storage:
            def vapour_density(M,m):
                if getattr(M.rho_v,"__func__",None) is HydraulicMaterial.rho_v:
                    return kelvin_density[m]
                return M.rho_v(theta[m],T[m])
            rv=self._by_mat(vapour_density)
            air = np.maximum(self.phi-theta,0.)
            m_tot = theta + air*rv/RHO_W
            Cm = (1 - np.where(theta < self.phi, rv/RHO_W, 0.)) * C_th + air * (rv/RHO_W) * G/(R_V*TK)
        else:
            m_tot, Cm = theta.copy(), C_th
        f = surface_tension_ratio(T) if self.thermal_liquid else np.ones_like(T)
        return K_l, K_v, Cm, m_tot, f

'''
s=s[:start]+replacement+s[end:];s=s.replace('theta_r={M.theta_r}, theta_s={M.theta_s}', 'lower={lower}, theta_s={M.theta_s}')
p.write_text(s,encoding='utf8')
p=ROOT/'soilsens/src/physics/coupled.py';s=p.read_text(encoding='utf8').replace('conservative_phase_enthalpy_v4_dry_options','conservative_phase_enthalpy_v5_owned_materials');p.write_text(s,encoding='utf8')
print('Removed repeated head inversion from the hydraulic residual; retained custom material dispatch.')
