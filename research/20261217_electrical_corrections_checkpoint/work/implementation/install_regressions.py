from pathlib import Path
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
p=ROOT/'soilsens/tests/test_hydro.py';s=p.read_text()
s=s.replace('    w0 = g.total_water_m3_per_m()\n    for k in range(48):','    g.temperature = T.copy()\n    w0 = g.total_water_m3_per_m()\n    for k in range(48):')
s=s.replace('assert rel < 5e-4        # theta-volume only; vapour storage is a separate small reservoir','assert rel < 1e-8        # full liquid-plus-vapour storage, at the actual temperature')
p.write_text(s,encoding='utf8')
p=ROOT/'soilsens/tests/test_coupled.py';s=p.read_text().replace('"infeasible_prior_load_diverged"','"prior_load_solver_failure"');p.write_text(s,encoding='utf8')
(ROOT/'soilsens/tests/test_physics_audit_regressions.py').write_text(Path('work/implementation/test_physics_audit_regressions.py').read_text(),encoding='utf8')
print('Installed physical audit regressions and updated total-water/status test contracts.')
