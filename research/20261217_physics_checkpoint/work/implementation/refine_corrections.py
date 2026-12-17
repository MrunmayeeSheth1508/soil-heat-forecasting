from pathlib import Path
import ast
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
def edit(rel,fn):
 p=ROOT/rel;s=fn(p.read_text(encoding='utf-8-sig'));ast.parse(s);p.write_text(s,encoding='utf8')
def rep(s,a,b):
 assert a in s,a[:100]
 return s.replace(a,b)

def tests(s):
 # A zero residual now legitimately avoids a factorisation. Exercise a real non-equilibrium solve.
 return rep(s,'transport=True)\n    m.initialise(-2.0)','transport=True, balanced=False)\n    m.initialise(-2.0)')
edit('soilsens/tests/test_numerics_fixes.py',tests)

def coupled(s):
 s=rep(s,'        pk, rows = peak_for(model, snapshots[verify_dt_h], scale(candidate), horizon_h, verify_dt_h, record=True)',
 '''        max_shape = max(float(shape_fn(t)) for t in np.linspace(0,horizon_h,289)) if shape_fn else 1.
        plus = peak(candidate+1./max(max_shape,1e-12),verify_dt_h)
        coarse_peak=peak(candidate,dt_h)
        # Replay the accepted trajectory LAST so counters/state belong to it, not a probe.
        pk, rows = peak_for(model, snapshots[verify_dt_h], scale(candidate), horizon_h, verify_dt_h, record=True)''')
 s=rep(s,'        plus = peak(candidate + 1.0 / max(max_shape, 1e-12), verify_dt_h)\n','')
 s=rep(s,'peak_coarse_C=peak(candidate, dt_h)','peak_coarse_C=coarse_peak')
 s=rep(s,'                    raise\n                n *= 2','                    raise\n                n *= 2')
 return s
edit('soilsens/src/physics/coupled.py',coupled)
def hydro(s):
 s=rep(s,'fb=surface_tension_ratio(Tb) if self.thermal_liquid else np.ones_like(Tb)',
 'fb=(ff[cells] if T is None and temp_fn is None else surface_tension_ratio(Tb)) if self.thermal_liquid else np.ones_like(Tb)')
 s=rep(s,'            except HydroConvergenceError:pass\n','            except HydroConvergenceError:pass\n            except Exception:\n                self.theta,self.u=theta0,u0;self.temperature=previous\n                raise\n')
 return s
edit('soilsens/src/physics/hydro.py',hydro)
print('Refined search replay/accounting, failure restoration and a non-equilibrium retry regression.')
