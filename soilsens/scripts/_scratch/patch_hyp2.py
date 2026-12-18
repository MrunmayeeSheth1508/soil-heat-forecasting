p = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\experiments\darmstadt\mf_iii_coupled.py'
s = open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
s = s.replace('\r\n', '\n')
a = 'balanced=True, **kw)'
assert a in s
s = s.replace(a, 'balanced=True, footprint_correction=FOOTPRINT_CORR, **kw)', 1)
s = s.replace('CONTACT_R = 0.0 ', 'FOOTPRINT_CORR = True   # cable-footprint area correction (base2 and earlier results were produced with it OFF)\nCONTACT_R = 0.0 ', 1)
b = '    ap.add_argument("--theta-init"'
assert b in s
s = s.replace(b, '    ap.add_argument("--no-footprint-corr", action="store_true")\n' + b, 1)
c = '    globals()["THETA_INIT"] = a.theta_init\n'
assert c in s
s = s.replace(c, c + '    globals()["FOOTPRINT_CORR"] = not a.no_footprint_corr\n', 1)
s = s.replace('theta_init=THETA_INIT,', 'theta_init=THETA_INIT, footprint_corr=FOOTPRINT_CORR,', 1)
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))
print('ok')
