from pathlib import Path
import ast
p=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting\proposal\code\07_local_ground_model\cross_section_thermal_solver.py')
s=p.read_text();a=s.index('def _lu(m, dt_s):');b=s.index('\ndef ',a+5)
s=s[:a]+'''class _RefinedThermalSolve:
    """Reuse a nearby-duration LU as a preconditioner, solving the ACTUAL system.

    No rounded-duration matrix is accepted as the physical equation. Residual
    corrections use the requested duration; a fresh exact LU is the fallback.
    """
    def __init__(self,factor,capacity_rate,conductance):
        self.factor=factor;self.capacity_rate=capacity_rate;self.conductance=conductance

    def solve(self,rhs):
        value=self.factor.solve(rhs)
        for _ in range(4):
            residual=rhs-self.capacity_rate*value-self.conductance@value
            if np.max(np.abs(residual))<=1e-12*max(float(np.max(np.abs(rhs))),1.):
                return value
            value+=self.factor.solve(residual)
        exact=(sp.diags(self.capacity_rate)+self.conductance).tocsc()
        return splu(exact).solve(rhs)


def _lu(m, dt_s):
    if not np.isfinite(dt_s) or dt_s<=0:
        raise ValueError("Positive finite thermal timestep required")
    # Tiny steps have exact keys. Ordinary nearby steps may SHARE ONLY A
    # PRECONDITIONER; their RHS/matrix/energy equations retain exact durations.
    key=float(dt_s) if dt_s<1e-3 else round(float(dt_s),6)
    if key not in m._lu:
        A=(sp.diags(m.C[m.free]/dt_s)+m.K_FF).tocsc()
        if len(m._lu)>=8:m._lu.pop(next(iter(m._lu)))
        m._lu[key]=(float(dt_s),splu(A))
    cached_dt,factor=m._lu[key]
    if cached_dt==dt_s:return factor
    return _RefinedThermalSolve(factor,m.C[m.free]/dt_s,m.K_FF)

''' +s[b:]
ast.parse(s);p.write_text(s,encoding='utf8')
print('Nearby timesteps reuse only a preconditioner; exact-system residual refinement and fallback preserve the physical solve.')
