import re
base = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\src'

def patch(path, pairs):
    s = open(path, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in s else '\n'
    s = s.replace('\r\n', '\n')
    for a, b in pairs:
        assert a in s, a[:60]
        s = s.replace(a, b, 1)
    open(path, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))

patch(base + r'\physics\coupled.py', [
    ('theta_native0=None, backfill_init="scenario", surface=None, balanced=True):',
     'theta_native0=None, backfill_init="scenario", surface=None, balanced=True, k_scale=1.0):'),
    ('        self.cfg = cfg\n        self.th = X2D.build_model(cfg, refine)\n',
     '        self.cfg = cfg\n        self.th = X2D.build_model(cfg, refine)\n        self.k_scale = float(k_scale)          # sensitivity: uniform multiplier on ground thermal conductivity (1.0 = as configured)\n        self._k_base = self.th.k.copy()\n'),
    ('        k, Cv = th.k.copy(), th.Cv.copy()\n', '        k, Cv = self._k_base.copy(), th.Cv.copy()\n'),
    ('            k[sel], Cv[sel] = kk, cc\n', '            k[sel], Cv[sel] = kk, cc\n        k[self.ground] = k[self.ground] * self.k_scale\n'),
])
patch(base + r'\physics\hydro.py', [
    ('psi_sat_m=-0.01, specific_storage=1e-4, psi_max_pos=20.0):',
     'psi_sat_m=-0.01, specific_storage=1e-4, psi_max_pos=20.0, K_scale=1.0):'),
    ('        self.K_tab = 10.0 ** np.maximum(logK, -22)\n',
     '        self.K_tab = 10.0 ** np.maximum(logK, -22) * float(K_scale)     # K_scale: sensitivity multiplier on unsaturated hydraulic conductivity\n        self.K_scale = float(K_scale)\n'),
])
patch(base + r'\assessment\coupled_service.py', [
    ('native_proxy="sand", gravity=True, balanced=True, refine=1.0, native_init="background", e_pot_mm_h=0.0):',
     'native_proxy="sand", gravity=True, balanced=True, refine=1.0, native_init="background", e_pot_mm_h=0.0, k_scale=1.0, K_scale=1.0):'),
    ('    mats = {n: hyd(n) for n in names}\n', '    mats = {n: hyd(n, K_scale=K_scale) if K_scale != 1.0 else hyd(n) for n in names}\n'),
    ('backfill_init=backfill_init, balanced=balanced)\n    if use_surface',
     'backfill_init=backfill_init, balanced=balanced, k_scale=k_scale)\n    if use_surface'),
    ('"balanced", "refine", "native_init", "e_pot_mm_h")}', '"balanced", "refine", "native_init", "e_pot_mm_h", "k_scale", "K_scale")}'),
])
print("ok")
