from pathlib import Path
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
p=r/'soilsens/src/assessment/coupled_service.py';s=p.read_text()
s=s.replace('def hyd(name, **kw):\n    key = (name, tuple(sorted(kw.items())))','''def hyd(name, *, vapour_model="constant", clay_fraction=None, **kw):
    if vapour_model not in ("constant","cass_saito"):raise ValueError("Unknown vapour model")
    if vapour_model=="cass_saito" and clay_fraction is None:raise ValueError("Cass/Saito requires an explicit clay mass fraction")
    key = (name, vapour_model, clay_fraction, tuple(sorted(kw.items())))''')
s=s.replace('        _HCACHE[key] = H.HydraulicMaterial(name, ds, ths, **kw)','''        factory=H.CassSaitoMaterial if vapour_model=="cass_saito" else H.HydraulicMaterial
        if vapour_model=="cass_saito":kw["clay_fraction"]=clay_fraction
        _HCACHE[key] = factory(name, ds, ths, **kw)''')
s=s.replace('K_scale=1.0, footprint_correction=True):','''K_scale=1.0, footprint_correction=True,
               vapour_model="constant", clay_fraction=None, conductivity_convention="as_measured", property_reference_C=20.,
               liquid_viscosity=False, stefan=False, thermal_liquid_gain=None, dry_endpoint_head_m=None):''')
s=s.replace('    mats = {n: hyd(n, K_scale=K_scale) if K_scale != 1.0 else hyd(n) for n in names}','''    mats = {n: hyd(n, K_scale=K_scale, vapour_model=vapour_model,
                   clay_fraction=clay_fraction.get(n) if isinstance(clay_fraction,dict) else clay_fraction,
                   liquid_viscosity=liquid_viscosity,stefan=stefan,dry_endpoint_head_m=dry_endpoint_head_m) for n in names}
    if dry_endpoint_head_m is not None:
        cfg=copy.deepcopy(cfg)
        for name in hmap:
            conductivity=cfg["materials"][name]["conductivity"]
            if conductivity["type"]=="measured_curve":
                conductivity["dry_extension"]="constant_to_zero"
                conductivity["dry_extension_source"]="Explicit unmeasured dry limit at lowest measured matrix conductivity; paired with adsorptive dry retention tail"''')
s=s.replace('k_scale=k_scale, footprint_correction=footprint_correction)','''k_scale=k_scale, footprint_correction=footprint_correction,
                       conductivity_convention=conductivity_convention,property_reference_C=property_reference_C,thermal_liquid_gain=thermal_liquid_gain)''')
s=s.replace('m.surface = sf; m.hy.bnd["top"]','m.surface = sf; m.top_flux=sf.flux; m.hy.bnd["top"]')
s=s.replace('"balanced", "refine", "native_init", "e_pot_mm_h", "k_scale", "K_scale", "footprint_correction")}','''"balanced", "refine", "native_init", "e_pot_mm_h", "k_scale", "K_scale", "footprint_correction",
                                                      "vapour_model", "clay_fraction", "conductivity_convention", "property_reference_C",
                                                      "liquid_viscosity", "stefan", "thermal_liquid_gain", "dry_endpoint_head_m")}''')
s=s.replace('{n: m.assumptions for n, m in {k: hyd(k) for k in set(hmap.values())}.items()}','{n: m.assumptions for n, m in mdl.hmat.items()}\n        out["active_physical_options"]=mdl.physical_options')
p.write_text(s)
p=r/'soilsens/src/physics/hydro.py';s=p.read_text().replace('        if self.dry_endpoint_head_m is not None:\n            self.assumptions["dry_endpoint"]','''        if self.liquid_viscosity:self.assumptions["liquid_viscosity"]="Incompressible viscosity-only K(T)/K(Tref), mu=2.414e-5*10**(247.8/(T_C+133.15)); reference="+str(self.mobility_reference_C)+" C"
        if self.stefan:self.assumptions["stefan"]="Stagnant noncondensable air correction p/(p-pv), gas pressure="+str(self.pressure_Pa)+" Pa"
        if self.dry_endpoint_head_m is not None:
            self.assumptions["dry_endpoint"]''');p.write_text(s)
# Regional-ledger helpers must use exactly the same new phase-face law too.
for rel in ['soilsens/experiments/darmstadt/diagnostic_campaign.py','soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py']:
 p=r/rel;s=p.read_text()
 s=s.replace("            ql=self._face_G(Kl,kind)*(ff[b]*ur[b]-ff[a]*ur[a]-dy)","            fa,fb=self._liquid_factors(temp.ravel()[a],temp.ravel()[b],ff[a],ff[b])\n            ql=self._face_G(Kl,kind)*(fb*ur[b]-fa*ur[a]-dy)")
 s=s.replace("        ql=self._face_G(kl,'x')*(ff[self.xb]*u[self.xb]-ff[self.xa]*u[self.xa])","        fa,fb=self._liquid_factors(T.ravel()[self.xa],T.ravel()[self.xb],ff[self.xa],ff[self.xb])\n        ql=self._face_G(kl,'x')*(fb*u[self.xb]-fa*u[self.xa])")
 p.write_text(s)
print('physical alternatives exposed through coupled assessment; actual material assumptions reported; surface callback retained')
