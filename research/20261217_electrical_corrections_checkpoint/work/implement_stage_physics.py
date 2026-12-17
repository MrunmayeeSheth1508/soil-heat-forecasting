from pathlib import Path
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
p=r/'soilsens/src/physics/coupled.py';s=p.read_text(encoding='utf8')
s=s.replace('footprint_correction=True):\n        """hydraulic_map', 'footprint_correction=True, conductivity_convention="as_measured", property_reference_C=20.):\n        """hydraulic_map')
s=s.replace('        self.surface = surface\n', '''        if conductivity_convention not in ("as_measured","conductive_reference"):
            raise ValueError("Unknown conductivity measurement convention")
        if not np.isfinite(property_reference_C) or not 0.<=property_reference_C<=60.:
            raise ValueError("Property measurement reference must be between 0 and 60 C")
        self.conductivity_convention=conductivity_convention
        self.property_reference_C=float(property_reference_C)
        self.physical_options={} if conductivity_convention=="as_measured" else dict(conductivity_convention=conductivity_convention,property_reference_C=self.property_reference_C)
        self.surface = surface
''',1)
s=s.replace('            k[sel], Cv[sel] = kk, cc', '''            if self.conductivity_convention=="conductive_reference" and mats[nm].get("conductivity",{}).get("type")=="measured_curve":
                material=self.hmat[self.hy.mat_names[sel][0]]
                ref=self.property_reference_C
                latent=H.vapour_specific_enthalpy(ref)-H.C_W*ref
                correction=latent*material.D_vT(th_eval,np.full_like(th_eval,ref))
                if np.any(kk-correction<=0.):
                    raise DryRangeUnsupported("Measured apparent conductivity cannot support the specified vapour decomposition")
                kk=kk-correction
            k[sel], Cv[sel] = kk, cc''')
p.write_text(s,encoding='utf8')
p=r/'soilsens/experiments/darmstadt/checkpoint_io.py';s=p.read_text(encoding='utf8').replace('    return dict(config=_sha_bytes(_json(model.cfg).encode()),','    result=dict(config=_sha_bytes(_json(model.cfg).encode()),');s=s.replace('\ndef save_checkpoint(', '\n    if getattr(model,"physical_options",{}):result["physical_options"]=model.physical_options\n    return result\n\ndef save_checkpoint(');p.write_text(s,encoding='utf8')
print('Implemented optional reference-temperature latent decomposition with positive-conductivity guard and checkpoint signatures.')
