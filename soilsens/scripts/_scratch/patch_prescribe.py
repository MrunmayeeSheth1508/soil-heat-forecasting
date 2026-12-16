p = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\experiments\darmstadt\mf_iii_coupled.py'
s = open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
s = s.replace('\r\n', '\n')

s = s.replace('CONTACT_R = 0.0 ', 'PRESCRIBE_MOISTURE = False   # DIAGNOSTIC ONLY: drive ground conductivity near the cables with the MEASURED same-run moisture (no transport, no free parameter)\nPRESCRIBE_R = 0.10          # m from any cable surface: zone that takes the measured near-cable (about 10 cm) sensor value\nCONTACT_R = 0.0 ', 1)
a = '''    I_fn = lambda t: float'''
assert a in s
b = '''    if PRESCRIBE_MOISTURE:
        tm_, mv_ = D.ser_of(M, f"MF_III_CL_VWC_{bed}", "volumetric_water_content_pct"); mv_ = mv_ / 100.0
        zone = np.zeros((g.Ny, g.Nx), bool)
        for c_ in cfg["cables"]:
            zone |= np.hypot(g.X - float(c_["position"]["x_m"]["value"]), g.Y - float(c_["position"]["depth_m"]["value"])) <= D.R_S + PRESCRIBE_R
        zone &= model.ground
        okc = model.tables.ok[bed]; th_valid = model.tables.th[okc]
        th_lo, th_hi = float(th_valid.min()), float(th_valid.max())
        clipped_hours = [0, 0]
'''
s = s.replace(a, b + a, 1)
c = '''        for k in range(n):
            model.step('''
assert c in s
d = '''        for k in range(n):
            if PRESCRIBE_MOISTURE:
                th_t = float(np.interp(max(model.t_h, 0.0), tm_, mv_))
                th_c = min(max(th_t, th_lo), th_hi); clipped_hours[0] += int(th_c != th_t); clipped_hours[1] += 1
                fld = model.theta0.copy(); fld[zone] = th_c
                model._apply_props(fld)
            model.step('''
s = s.replace(c, d, 1)
e = "    summ = dict(bed=bed,"
assert e in s
s = s.replace(e, '    pres_info = dict(prescribed_fraction_clipped=(clipped_hours[0] / max(clipped_hours[1], 1)), prescribed_valid_range=[th_lo, th_hi]) if PRESCRIBE_MOISTURE else {}\n' + e, 1)
s = s.replace('footprint_corr=FOOTPRINT_CORR,', 'footprint_corr=FOOTPRINT_CORR, prescribe_moisture=PRESCRIBE_MOISTURE, **pres_info,', 1)
f = '    ap.add_argument("--no-footprint-corr", action="store_true")\n'
assert f in s
s = s.replace(f, f + '    ap.add_argument("--prescribe-moisture", action="store_true")\n', 1)
g = '    globals()["FOOTPRINT_CORR"] = not a.no_footprint_corr\n'
assert g in s
s = s.replace(g, g + '    globals()["PRESCRIBE_MOISTURE"] = a.prescribe_moisture\n', 1)
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))
print('ok')
