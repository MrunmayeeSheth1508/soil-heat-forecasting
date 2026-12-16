base = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting'

def patch(path, pairs):
    s = open(path, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in s else '\n'
    s = s.replace('\r\n', '\n')
    for a, b in pairs:
        assert a in s, a[:70]
        s = s.replace(a, b, 1)
    open(path, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))

patch(base + r'\soilsens\src\physics\coupled.py', [
    ('        k[self.ground] = k[self.ground] * self.k_scale\n',
     '        k[self.ground] = k[self.ground] * self.k_scale\n        if getattr(self, "k_field_mult", None) is not None:      # diagnostic hypothesis tests: spatially varying conductivity multiplier (e.g. a dry crust)\n            k = k * self.k_field_mult\n'),
])
patch(base + r'\soilsens\experiments\darmstadt\mf_iii_coupled.py', [
    ('THETA_INIT = "undisturbed"\n',
     'THETA_INIT = "undisturbed"\n# --- diagnostic hypothesis parameters (all default to the base model). They are fitted ONLY in hypothesis_tests.py on a calibration window.\nCONTACT_R = 0.0     # K m/W, extra series thermal resistance between the cable surface and the ground\nLOSS_MULT = 1.0     # multiplier on all heat generation (1 = conductor losses only, as the base model)\nDRY_MULT = 1.0      # multiplier on ground conductivity inside DRY_R of a cable (dry crust)\nDRY_R = 0.05        # m, radius of that annulus beyond the cable outer surface\nCAL_END_H = 336.0   # calibration window 24..CAL_END_H, validation window CAL_END_H..end\n'),
    ('OVERRIDABLE = ("AXIS_DEPTH", "CLEAR_GAP", "SECTION_W", "BED_H", "DOMAIN_H", "WARM_H")',
     'OVERRIDABLE = ("AXIS_DEPTH", "CLEAR_GAP", "SECTION_W", "BED_H", "DOMAIN_H", "WARM_H", "CONTACT_R", "LOSS_MULT", "DRY_MULT", "DRY_R", "CAL_END_H")'),
    ('    g = model.g\n    px, py = 0.0, AXIS_DEPTH\n',
     '''    g = model.g
    if CONTACT_R > 0:
        for ch in model.th.chains:
            ch["G_surf"] = 1.0 / (1.0 / ch["G_surf"] + CONTACT_R)
    if DRY_MULT != 1.0:
        near = np.zeros((g.Ny, g.Nx), bool)
        for cx_, cy_ in [(float(c["position"]["x_m"]["value"]), float(c["position"]["depth_m"]["value"])) for c in cfg["cables"]]:
            near |= np.hypot(g.X - cx_, g.Y - cy_) <= D.R_S + DRY_R
        mult = np.ones((g.Ny, g.Nx)); mult[near & model.ground] = DRY_MULT
        model.k_field_mult = mult
    px, py = 0.0, AXIS_DEPTH
'''),
    ('    I_fn = lambda t: float(np.interp(t, tI, I))\n', '    I_fn = lambda t: float(np.interp(t, tI, I)) * float(np.sqrt(LOSS_MULT))\n'),
    ("model.step(I_fn(model.t_h + 0.5 * dt_h) if model.t_h >= t_start else I[0], dt_h)", "model.step(I_fn(model.t_h + 0.5 * dt_h) if model.t_h >= t_start else I[0] * float(np.sqrt(LOSS_MULT)), dt_h)"),
    ('                    sheath_P90_abs_C=float(np.quantile(np.abs(e), 0.9)),',
     '''                    sheath_P90_abs_C=float(np.quantile(np.abs(e), 0.9)),
                    sheath_MAE_cal_C=float(np.abs(e[ts[sel] <= CAL_END_H]).mean()), sheath_bias_cal_C=float(e[ts[sel] <= CAL_END_H].mean()),
                    sheath_MAE_val_C=float(np.abs(e[ts[sel] > CAL_END_H]).mean()), sheath_bias_val_C=float(e[ts[sel] > CAL_END_H].mean()),'''),
    ('AXIS_DEPTH=AXIS_DEPTH, CLEAR_GAP=CLEAR_GAP,', 'CONTACT_R=CONTACT_R, LOSS_MULT=LOSS_MULT, DRY_MULT=DRY_MULT, DRY_R=DRY_R, AXIS_DEPTH=AXIS_DEPTH, CLEAR_GAP=CLEAR_GAP,'),
])
print("ok")
