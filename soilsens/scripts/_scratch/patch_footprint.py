base = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting'

def patch(path, pairs):
    s = open(path, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in s else '\n'
    s = s.replace('\r\n', '\n')
    for a, b in pairs:
        assert a in s, a[:70]
        s = s.replace(a, b, 1)
    open(path, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))

patch(base + r'\proposal\code\07_local_ground_model\cross_section_thermal_solver.py', [
    ('def build_model(cfg, refine=1.0):',
     '''# Cable footprints are painted on a Cartesian grid, so their area (and hence the radius at which the ground starts) is snapped to the
# cell size: r_eff = sqrt(A_cells / pi) differs from the true outer radius r_s (large at coarse cells, and non-monotone in the mesh).
# With FOOTPRINT_AREA_CORRECTION the missing/extra radial conduction resistance ln(r_eff/r_s)/(2 pi k_ring) between the cable surface and
# the isothermal footprint is added to G_surf (series), so the ground sees the cable at its true radius to first order.  Default OFF
# (historical behaviour, kept for reproducibility); the CoupledModel switches it on explicitly.
FOOTPRINT_AREA_CORRECTION = False


def build_model(cfg, refine=1.0):'''),
    ('        chains.append(dict(cable=cab, ct=ct, idx=np.arange(off, off + n_c), G=Gc, G_surf=G_surf, C=Cs, area=areas, is_cond=isc, foot=foot[ci], n=n_c))',
     '''        G_surf_raw = G_surf; r_eff = math.sqrt(float((g.DX * g.DY)[foot[ci]].sum()) / math.pi); R_corr = 0.0
        if FOOTPRINT_AREA_CORRECTION:
            from scipy.ndimage import binary_dilation
            ring = binary_dilation(foot[ci], iterations=1) & ~allfoot & ~fixed
            k_ring = float(k[ring].mean()) if ring.any() else float(k[~allfoot].mean())
            R_corr = math.log(r_eff / r_s) / (2 * math.pi * k_ring)
            if 1.0 / G_surf + R_corr > 0:
                G_surf = 1.0 / (1.0 / G_surf + R_corr)
            else:
                R_corr = 0.0
        chains.append(dict(cable=cab, ct=ct, idx=np.arange(off, off + n_c), G=Gc, G_surf=G_surf, C=Cs, area=areas, is_cond=isc, foot=foot[ci], n=n_c,
                           G_surf_raw=G_surf_raw, r_eff_m=r_eff, r_s_m=r_s, R_footprint_corr=R_corr))'''),
])
patch(base + r'\soilsens\src\physics\coupled.py', [
    ('balanced=True, k_scale=1.0):', 'balanced=True, k_scale=1.0, footprint_correction=True):'),
    ('        self.cfg = cfg\n        self.th = X2D.build_model(cfg, refine)\n',
     '        self.cfg = cfg\n        X2D.FOOTPRINT_AREA_CORRECTION = bool(footprint_correction)\n        self.footprint_correction = bool(footprint_correction)\n        self.th = X2D.build_model(cfg, refine)\n'),
])
patch(base + r'\soilsens\src\assessment\coupled_service.py', [
    ('e_pot_mm_h=0.0, k_scale=1.0, K_scale=1.0):', 'e_pot_mm_h=0.0, k_scale=1.0, K_scale=1.0, footprint_correction=True):'),
    ('balanced=balanced, k_scale=k_scale)', 'balanced=balanced, k_scale=k_scale, footprint_correction=footprint_correction)'),
    ('"k_scale", "K_scale")}', '"k_scale", "K_scale", "footprint_correction")}'),
])
print("ok")
