from pathlib import Path
import ast
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
def edit(rel,fn):
 p=ROOT/rel;s=fn(p.read_text(encoding='utf-8-sig'));ast.parse(s);p.write_text(s,encoding='utf8')
def rep(s,a,b):
 assert a in s,a[:100]
 return s.replace(a,b)
def coupled(s):
 s=rep(s,'        expected=dt_s*float((source+boundary_rate)[th.free].sum())',
 '''        expected_vector=dt_s*(source+boundary_rate+extra)
        before_vector=C_before*T_before
        before_vector[:self.g.N]+=(Hv_before*self.hy.V).ravel()
        if self.transport:
            Hv_transport=self.hy.vapour_enthalpy(self.hy.theta,T_old)
            expected_vector[:self.g.N]+=((Hv_transport-Hv_before)*self.hy.V).ravel()
        expected=dt_s*float((source+boundary_rate)[th.free].sum())''')
 s=rep(s,'        defect=E_after-E_before-expected',
 '''        after_vector=th.C*th.T
        after_vector[:self.g.N]+=(Hv_after*self.hy.V).ravel()
        residual_vector=after_vector-before_vector-expected_vector
        local_scale=np.maximum.reduce([np.abs(before_vector),np.abs(expected_vector),np.ones(th.Ntot)])
        if np.any(np.abs(residual_vector[th.free])>np.maximum(1e-5,1e-9*local_scale[th.free])):
            raise CoupledInstability("Local coupled energy residual exceeds acceptance tolerance")
        defect=E_after-E_before-expected''')
 s=rep(s,'energy_residual_J_per_m=defect,energy_residual_rel=abs(defect)/scale,',
 'energy_residual_J_per_m=defect,energy_residual_rel=abs(defect)/scale,\n                  local_energy_residual_max_J_per_m=float(np.abs(residual_vector[th.free]).max()),')
 s=rep(s,'        candidate = refined[0]','        candidate = min(refined[0],coarse[0])')
 s=rep(s,'        coarse_peak=peak(candidate,dt_h)',
 '''        coarse_peak=peak(candidate,dt_h)
        if isinstance(coarse_peak,tuple) or coarse_peak>T_limit_C+1e-6:
            return {**out,"status":"coarse_candidate_unresolved_or_infeasible"}
        plus_coarse=peak(candidate+1./max(max_shape,1e-12),dt_h)''')
 s=rep(s,'        index = int(np.argmax([r["T_conductor_max_C"] for r in rows]))',
 '''        if coarse_peak>pk and dt_h!=verify_dt_h:
            pk,rows=peak_for(model,snapshots[dt_h],scale(candidate),horizon_h,dt_h,record=True)
            accepted_dt=dt_h
        else:accepted_dt=verify_dt_h
        index = int(np.argmax([r["T_conductor_max_C"] for r in rows]))''')
 s=rep(s,'multiplier=candidate if shape_fn else None, peak_C=pk, peak_refined_C=pk,',
 'multiplier=candidate if shape_fn else None, peak_C=pk, peak_refined_C=peak(candidate,verify_dt_h),')
 s=rep(s,'thermal_bracket=list(refined), coarse_thermal_bracket=list(coarse),',
 'thermal_bracket=[candidate,min(coarse[1],refined[1])], refined_thermal_bracket=list(refined), coarse_thermal_bracket=list(coarse),')
 s=rep(s,'verified_dt_h=verify_dt_h,','verified_dt_h=verify_dt_h, accepted_trajectory_dt_h=accepted_dt,')
 s=rep(s,'plus_1_exceeds=bool(not isinstance(plus, tuple) and plus>T_limit_C),',
 'plus_1_exceeds=bool((not isinstance(plus, tuple) and plus>T_limit_C) or (not isinstance(plus_coarse,tuple) and plus_coarse>T_limit_C)),')
 return s
edit('soilsens/src/physics/coupled.py',coupled)

def hydro(s):
 s=rep(s,'        self.vg_alpha, self.vg_n = float(ft.x[0]), float(ft.x[1])',
 '''        if not ft.success or not np.isfinite(ft.x).all() or not np.isfinite(ft.fun).all():
            raise HydroError(f"Hydraulic continuation fit failed for {dataset_id}: {ft.message}")
        self.vg_alpha, self.vg_n = float(ft.x[0]), float(ft.x[1])''')
 s=rep(s,'        diag=dict(mass_residual_m3_per_m=mass_abs,',
 '''        k_exposure=retention_exposure=0
        for name,material in self.materials.items():
            values=theta[self._mask[name]]
            if material.measured_K_range is not None:
                lower,upper=material.measured_K_range
                k_exposure+=int(((values<lower)|(values>upper)).sum())
            lower,upper=material.measured_retention_range
            retention_exposure+=int(((values<lower)|(values>upper)).sum())
        diag=dict(extrapolated_K_cell_seconds=k_exposure*dt,extrapolated_retention_cell_seconds=retention_exposure*dt,
                  mass_residual_m3_per_m=mass_abs,''')
 s=rep(s,'surf={k:inf[k]*dt for k in ("infiltration_m_s","evaporation_m_s","runoff_m_s")}',
 'surf={out:inf[key]*dt for key,out in [("infiltration_m_s","infiltrated_depth_m"),("evaporation_m_s","evaporated_depth_m"),("runoff_m_s","runoff_depth_m")]}')
 return s
edit('soilsens/src/physics/hydro.py',hydro)
def surface(s):
 s=s.replace('dict(infiltration_m_s=inf*dt_s,evaporation_m_s=ev*dt_s,runoff_m_s=self.runoff_rate(t_h)*dt_s)',
             'dict(infiltrated_depth_m=inf*dt_s,evaporated_depth_m=ev*dt_s,runoff_depth_m=self.runoff_rate(t_h)*dt_s)')
 for a,b in [('"infiltration_m_s"','"infiltrated_depth_m"'),('"evaporation_m_s"','"evaporated_depth_m"'),('"runoff_m_s"','"runoff_depth_m"')]:s=s.replace(a,b)
 return s
edit('soilsens/src/physics/surface.py',surface)
print('Added local energy acceptance, hydraulic support exposure and conservative two-timestep current acceptance.')
