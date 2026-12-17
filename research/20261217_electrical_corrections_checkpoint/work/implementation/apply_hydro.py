from pathlib import Path
import ast
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
def edit(rel,fn):
 p=ROOT/rel;s=fn(p.read_text(encoding='utf-8-sig'));ast.parse(s);p.write_text(s,encoding='utf8')
def rep(s,a,b):
 assert a in s,a[:100]
 return s.replace(a,b)

def update(s):
 a=s.index('    def _bc_terms(');b=s.index('    def mean_theta_mask(',a)
 s=s[:a]+open('work/implementation/hydro_methods.py',encoding='utf8').read()+s[b:]
 s=rep(s,'        self.balanced = False\n','        self.balanced = False\n        self.temperature = None\n')
 s=rep(s,'m_tot = theta + (self.phi - theta) * rv / RHO_W\n            Cm = (1 - rv / RHO_W) * C_th + (self.phi - theta) * (rv / RHO_W) * G / (R_V * TK)',
 '''air = np.maximum(self.phi-theta,0.)
            m_tot = theta + air*rv/RHO_W
            Cm = (1 - np.where(theta < self.phi, rv/RHO_W, 0.)) * C_th + air * (rv/RHO_W) * G/(R_V*TK)''')
 s=rep(s,'np.log10(K_vg(th))','np.log10(np.maximum(K_vg(th),1e-300))')
 s=rep(s,'np.log10(K_vg(lo))','np.log10(np.maximum(K_vg(lo),1e-300))')
 s=rep(s,'np.log10(K_vg(hi))','np.log10(np.maximum(K_vg(hi),1e-300))')
 idx=s.index('# ---------------------------------------------------------------------------------------------- material')
 s=s[:idx]+'''# Enthalpy reference: liquid water at 0 C. L_VAP is the latent heat at 20 C.
C_VAP = 1850.0  # J/(kg K), declared constant vapour specific heat approximation
H_VAP_REF = L_VAP + (C_W-C_VAP)*20.0

def vapour_specific_enthalpy(T_C):
    return H_VAP_REF + C_VAP*np.asarray(T_C,float)

''' +s[idx:]
 a=s.index('Formulation (');b=s.index('Everything that is not measured',a)
 s=s[:a]+'''Formulation (water-equivalent volumes per metre of route; depth y positive downward):
    dm/dt = -div(q_l + q_v) + B
    q_l = -K_l grad(f(T) psi - y)
    q_v = -K_v grad(psi) - D_vT grad(T)/rho_w
    m = theta_storage + max(phi-theta_storage,0)*rho_v/rho_w (optional vapour storage)
Faces use separately harmonic phase conductances: phase conversion is assigned to cells,
with each phase flux continuous across its two half-cell resistances. Thermal vapour flux
is lagged. A damped mixed-form Newton solve accepts local/global mass residuals.
Positive-pressure theta is water-equivalent compressible storage, not pore occupancy.

Heat coupling is conservative face transport, liquid rho_w*c_w*T_donor*q_l and vapour
rho_w*h_v(T_donor)*q_v, minus the change in stored vapour enthalpy. h_v uses liquid water
at 0 C as reference. No local phase source is added on top of these face/storage terms.
See soilsens/docs/PHYSICS_CORRECTIONS.md for the state equations and splitting.

''' +s[b:]
 return s
edit('soilsens/src/physics/hydro.py',update)
print('Applied separately derived phase fluxes, mass storage and conservative face enthalpy.')
