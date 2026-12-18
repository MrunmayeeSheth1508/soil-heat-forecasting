p = r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\src\physics\coupled.py'
s = open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
s = s.replace('\r\n', '\n')
a = '''    def step(self, I, dt_h=1.0):
        t_old, t_new = self.t_h, self.t_h + dt_h'''
b = '''    def step(self, I, dt_h=1.0, _max_split=64):
        """One coupled step. If the water solver does not converge or the explicit liquid-enthalpy coupling makes the temperature field
        unphysical (found with large hydraulic conductivity: T below -200 C at a boundary cell), the step is rolled back and repeated with
        2, 4, ... coupled sub-steps (standard time-step halving of the sequential coupling)."""
        snap = self.snapshot()
        n = 1
        while True:
            try:
                d = None
                for _ in range(n):
                    d = self._step_once(I, dt_h / n)
                    self._check_physical()
                return d
            except (H.HydroError, CoupledInstability, RuntimeError) as e:
                if isinstance(e, DryRangeUnsupported):
                    raise
                self.restore(snap)
                n *= 2
                if n > _max_split:
                    raise CoupledInstability(f"coupled step failed even with {n // 2} sub-steps: {e!r}")

    def _check_physical(self):
        T = self.th.T
        if not np.all(np.isfinite(T)) or T.min() < -60.0 or T.max() > 500.0:
            raise CoupledInstability(f"non-physical temperature field (min {np.nanmin(T):.1f}, max {np.nanmax(T):.1f} C)")

    def _step_once(self, I, dt_h=1.0):
        t_old, t_new = self.t_h, self.t_h + dt_h'''
assert a in s
s = s.replace(a, b, 1)
c = 'class DryRangeUnsupported(RuntimeError):'
assert c in s
s = s.replace(c, 'class CoupledInstability(RuntimeError):\n    """The sequential heat-water coupling produced a non-physical state."""\n\n\n' + c, 1)
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))
print('ok')
