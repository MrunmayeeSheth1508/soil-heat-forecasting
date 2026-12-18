p = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\experiments\darmstadt\mf_iii_coupled.py'
s = open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
s = s.replace('\r\n', '\n')
a = '''    th_und = float(M[(M.sensor_id == f"MF_III_CL_VWC_{bed}_undisturbed") & (M.elapsed_time_h <= 24)].volumetric_water_content_pct.mean() / 100)
'''
assert a in s
s = s.replace(a, a + '''    if THETA_INIT == "near":     # sensitivity: start the bedding at the near-cable sensor's first-day mean instead of the undisturbed sensor
        th_und = float(M[(M.sensor_id == f"MF_III_CL_VWC_{bed}") & (M.elapsed_time_h <= 24)].volumetric_water_content_pct.mean() / 100)
''')
s = s.replace('WARM_H = 96.0\n', 'WARM_H = 96.0\nTHETA_INIT = "undisturbed"\nOVERRIDABLE = ("AXIS_DEPTH", "CLEAR_GAP", "SECTION_W", "BED_H", "DOMAIN_H", "WARM_H")\n', 1)
b = '''    ap.add_argument("--hfine", type=float, default=0.006); ap.add_argument("--tag", default="base")
    a = ap.parse_args()
'''
assert b in s
s = s.replace(b, '''    ap.add_argument("--hfine", type=float, default=0.006); ap.add_argument("--tag", default="base")
    ap.add_argument("--set", action="append", default=[], help="override a declared constant, e.g. --set CLEAR_GAP=0.03")
    ap.add_argument("--theta-init", default="undisturbed", choices=["undisturbed", "near"])
    a = ap.parse_args()
    for kv in a.set:
        k, v = kv.split("="); assert k in OVERRIDABLE, k; globals()[k] = float(v)
    globals()["THETA_INIT"] = a.theta_init
''')
c = 'n_cells=int(g.N),'
assert c in s
s = s.replace(c, 'n_cells=int(g.N), AXIS_DEPTH=AXIS_DEPTH, CLEAR_GAP=CLEAR_GAP, SECTION_W=SECTION_W, BED_H=BED_H, DOMAIN_H=DOMAIN_H, WARM_H=WARM_H, theta_init=THETA_INIT,', 1)
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))
print('patched')
