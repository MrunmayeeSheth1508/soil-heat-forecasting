from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
for rel in ['proposal/code/07_local_ground_model/cross_section_thermal_solver.py','soilsens/src/physics/coupled.py','soilsens/src/physics/initialization.py','soilsens/src/assessment/coupled_service.py']:
 p=r/rel;q=b/'source_snapshots/before_angular'/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
p=r/'proposal/code/07_local_ground_model/cross_section_thermal_solver.py';s=p.read_text()
s=s.replace('def build_model(cfg, refine=1.0, footprint_correction=None):','def build_model(cfg, refine=1.0, footprint_correction=None, angular_sectors=None):')
s=s.replace('G_surf_raw=G_surf_raw, r_eff_m=', 'radial_nodes_m=nodes_r.copy(), radial_edges_m=np.asarray(edges_all), radial_conductivity_W_mK=ks.copy(), G_surf_raw=G_surf_raw, r_eff_m=')
s=s.replace('    _assemble(mdl)\n    return mdl','''    if angular_sectors is not None:
        from soilsens.src.physics.angular_cable import activate
        activate(mdl,angular_sectors)
    _assemble(mdl)
    return mdl''',1)
s=s.replace('        return self.T[: self.g.N].reshape(self.g.Ny, self.g.Nx)','''        if hasattr(self,"angular_sectors"):
            from soilsens.src.physics.angular_cable import paint_field
            return paint_field(self,self.T)
        return self.T[: self.g.N].reshape(self.g.Ny, self.g.Nx)''',1)
point=s.index('    # ------------------------------------------------------------------ temperature field on grid')
s=s[:point]+'''    def surface_temperatures(self):
        """Physical outer-jacket mean temperatures, before contact/footprint corrections."""
        if hasattr(self,"angular_sectors"):
            from soilsens.src.physics.angular_cable import sector_surface_temperatures
            values=sector_surface_temperatures(self,self.T)
            return {ch["cable"]["cable_id"]:float(np.mean(t)) for ch,t in zip(self.chains,values)}
        out={}
        for ch in self.chains:
            q=ch["G_surf"]*(self.T[ch["idx"][-1]]-self.T[:self.g.N][ch["foot"].ravel()].mean())
            out[ch["cable"]["cable_id"]]=float(self.T[ch["idx"][-1]]-q/ch["G_surf_raw"])
        return out

    def conductor_hotspot_temperatures(self):
        """Maximum physical conductor-node T; optional angular assessment observable."""
        return {ch["cable"]["cable_id"]:float(self.T[ch["idx"][ch["is_cond"]]].max()) for ch in self.chains}

'''+s[point:]
s=s.replace('    g = m.g; k = m.k\n    ID = g.idx()','''    g = m.g; k = m.k
    if hasattr(m,"angular_sectors"):m.Cv[m.cable_footprint_mask]=0.
    ID = g.idx()''',1)
s=s.replace('    a, b = ID[:, :-1].ravel(), ID[:, 1:].ravel(); gv = GxL.ravel()','''    if hasattr(m,"angular_sectors"):
        GxL=np.where(m.cable_footprint_mask[:,:-1]|m.cable_footprint_mask[:,1:],0.,GxL)
    a, b = ID[:, :-1].ravel(), ID[:, 1:].ravel(); gv = GxL.ravel()''',1)
s=s.replace('    a, b = ID[:-1, :].ravel(), ID[1:, :].ravel(); gv = GyL.ravel()','''    if hasattr(m,"angular_sectors"):
        GyL=np.where(m.cable_footprint_mask[:-1,:]|m.cable_footprint_mask[1:,:],0.,GyL)
    a, b = ID[:-1, :].ravel(), ID[1:, :].ravel(); gv = GyL.ravel()''',1)
s=s.replace('    # cable chains\n    for ch in m.chains:\n        ii = ch["idx"]','''    # cable chains: the optional polar network has the same physical layer data.
    if hasattr(m,"angular_sectors"):
        from soilsens.src.physics.angular_cable import append_links
        append_links(m,rows,cols,vals)
    for ch in m.chains:
        if hasattr(m,"angular_sectors"):continue
        ii = ch["idx"]''',1)
s=s.replace('rec[f"T_surface_{ch[\'cable\'][\'cable_id\']}_C"] = float(T[:g.N][np.where(ch[\'foot\'].ravel())[0]].mean())','''rec[f"T_surface_{ch['cable']['cable_id']}_C"] = float((m.T_field() if hasattr(m,"angular_sectors") else T[:g.N].reshape(g.Ny,g.Nx))[ch['foot']].mean())''')
# simulate evolves a local T vector: avoid using the stale model.T when painting.
s=s.replace('float((m.T_field() if hasattr(m,"angular_sectors") else T[:g.N].reshape(g.Ny,g.Nx))[ch[\'foot\']].mean())','float(_display_field(m,T)[ch[\'foot\']].mean())')
anchor='def _series_at(s, t):'
s=s.replace(anchor,'''def _display_field(m,T):
    if hasattr(m,"angular_sectors"):
        from soilsens.src.physics.angular_cable import paint_field
        return paint_field(m,T)
    return T[:m.g.N].reshape(m.g.Ny,m.g.Nx)


'''+anchor,1);p.write_text(s)
p=r/'soilsens/src/physics/coupled.py';s=p.read_text().replace('from . import hydro as H','from . import angular_cable as ANG\nfrom . import hydro as H',1).replace('liquid_face="harmonic"):','liquid_face="harmonic", angular_sectors=None):',1).replace('        self.surface = surface','        if angular_sectors is not None:self.physical_options["cable_angular_sectors"]=int(angular_sectors)\n        self.surface = surface',1).replace('X2D.build_model(cfg, refine, footprint_correction=footprint_correction)','X2D.build_model(cfg, refine, footprint_correction=footprint_correction,angular_sectors=angular_sectors)',1)
s=s.replace('row = dict(t_h=self.t_h, T_conductor_max_C=float(loc.max()), T_conductor_mean_C=float(loc.mean()))','''hotspot=max(self.th.conductor_hotspot_temperatures().values()) if hasattr(self.th,"angular_sectors") else float(loc.max())
        row = dict(t_h=self.t_h, T_conductor_max_C=hotspot, T_conductor_mean_C=float(loc.mean()))''');p.write_text(s)
p=r/'soilsens/src/physics/initialization.py';s=p.read_text().replace("    model.hy._validate_theta(data['theta'],'imported issue field')","    if data['T'].shape!=model.th.T.shape or data['theta'].shape!=model.hy.theta.shape:raise ValueError('Initial field thermal/hydraulic state shape differs')\n    model.hy._validate_theta(data['theta'],'imported issue field')");p.write_text(s)
p=r/'soilsens/src/assessment/coupled_service.py';s=p.read_text().replace('from ..physics import integral_conductivity as _integral','from ..physics import integral_conductivity as _integral,angular_cable as _angular').replace('C.R.__file__,_integral.__file__)}','C.R.__file__,_integral.__file__,_angular.__file__)}').replace('liquid_face="harmonic"):','liquid_face="harmonic", angular_sectors=None):').replace('thermal_liquid_gain=thermal_liquid_gain,liquid_face=liquid_face)','thermal_liquid_gain=thermal_liquid_gain,liquid_face=liquid_face,angular_sectors=angular_sectors)').replace('"measured_gap_policy", "liquid_face")}','"measured_gap_policy", "liquid_face", "angular_sectors")}')
s=s.replace('        out["active_physical_options"]=mdl.physical_options','        out["active_physical_options"]=mdl.physical_options\n        out["limit_observable"]="maximum physical conductor-node temperature" if hasattr(mdl.th,"angular_sectors") else "maximum of per-cable conductor-volume-average temperatures (radial baseline)"');p.write_text(s)
print('optional angular finite-volume cable network integrated; legacy radial default and physical inputs preserved')
