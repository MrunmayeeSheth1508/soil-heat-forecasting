from pathlib import Path
import hashlib,json,shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
(b/'.gitattributes').write_text('* -text -diff -whitespace\n')
archive=b/'source_snapshots/before_thermal_cross'
for p in [r/'soilsens/src/physics/hydro.py',r/'soilsens/src/physics/coupled.py',r/'soilsens/experiments/darmstadt/electrical_correction_screen.py',r/'soilsens/experiments/darmstadt/checkpoint_io.py',r/'soilsens/src/physics/initialization.py']:
 q=archive/p.relative_to(r);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
p=r/'soilsens/src/physics/hydro.py';s=p.read_text()
s=s.replace('thermal_liquid=False, gravity=True, max_dtheta_iter=0.01):','thermal_liquid=False, gravity=True, max_dtheta_iter=0.01, thermal_liquid_gain=None):')
s=s.replace('        self.max_dtheta_iter = float(max_dtheta_iter)','''        if thermal_liquid_gain is not None and (not np.isfinite(thermal_liquid_gain) or thermal_liquid_gain < 0.):
            raise ValueError("Thermal liquid gain must be finite and nonnegative")
        self.thermal_liquid_gain=thermal_liquid_gain
        self.max_dtheta_iter = float(max_dtheta_iter)''')
s=s.replace('surface_tension_ratio(T) if self.thermal_liquid else np.ones_like(T)','surface_tension_ratio(T) if self.thermal_liquid and self.thermal_liquid_gain is None else np.ones_like(T)')
idx=s.index('    def _face_G(self, K, kind):')
s=s[:idx]+'''    def _liquid_factors(self, T_a, T_b, f_a, f_b):
        """Face integral of grad(h)+h*GwT/gamma25*dgamma/dT*grad(T).

        Saito 2006 Eq10/11; gain 7 is published for sand, not fitted here.
        Head is the reference-temperature retention potential. The cross term
        uses centred face head and the exact quadratic surface-tension change.
        No gain multiplies the ordinary head gradient. Old option is preserved.
        """
        if self.thermal_liquid_gain is None:return f_a,f_b
        def gamma(T):return 75.6-.1425*T-2.38e-4*T*T
        tau=self.thermal_liquid_gain*(gamma(T_b)-gamma(T_a))/gamma(25.)
        if np.any(np.abs(tau)>=2.):
            raise HydroError("Thermal liquid cross gradient requires finer spatial resolution")
        return 1.-tau/2.,1.+tau/2.

'''+s[idx:]
s=s.replace('                Gl,Gv=2*kl[cells]*A/d,2*kv[cells]*A/d','                fa,fb=self._liquid_factors(Tr[cells],Tb,ff[cells],fb)\n                Gl,Gv=2*kl[cells]*A/d,2*kv[cells]*A/d')
s=s.replace('diag[cells]+=Gl*ff[cells]+Gv','diag[cells]+=Gl*fa+Gv')
s=s.replace('ub=ub,fb=fb,dy=dy','ub=ub,fa=fa,fb=fb,dy=dy')
s=s.replace('            for K,dK,fac,gravity in [(Kl,dKl,ff,dy),(Kv,dKv,np.ones(self.N),np.zeros(len(a)))]:','''            la,lb=self._liquid_factors(T.ravel()[a],T.ravel()[b],ff[a],ff[b])
            for K,dK,fa,fb,gravity in [(Kl,dKl,la,lb,dy),(Kv,dKv,np.ones(len(a)),np.ones(len(a)),np.zeros(len(a)))]:''')
s=s.replace('fac[b]*ur[b]-fac[a]*ur[a]-gravity','fb*ur[b]-fa*ur[a]-gravity').replace('Gf*fac[a]','Gf*fa').replace('Gf*fac[b]','Gf*fb')
s=s.replace('inf["fb"]*inf["ub"]-ff[cells]*ur[cells]-inf["dy"]','inf["fb"]*inf["ub"]-inf["fa"]*ur[cells]-inf["dy"]')
s=s.replace('            ql=self._face_G(Kl,kind)*(ff[b]*ur[b]-ff[a]*ur[a]-dy)','            fa,fb=self._liquid_factors(Tr[a],Tr[b],ff[a],ff[b])\n            ql=self._face_G(Kl,kind)*(fb*ur[b]-fa*ur[a]-dy)')
p.write_text(s)
p=r/'soilsens/src/physics/coupled.py';s=p.read_text().replace('property_reference_C=20.):','property_reference_C=20., thermal_liquid_gain=None):').replace('thermal_liquid=thermal_liquid, gravity=gravity)','thermal_liquid=thermal_liquid, gravity=gravity, thermal_liquid_gain=thermal_liquid_gain)')
s=s.replace('        self.surface = surface','        if thermal_liquid_gain is not None:self.physical_options["thermal_liquid_gain"]=float(thermal_liquid_gain)\n        self.surface = surface',1);p.write_text(s)
p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';s=p.read_text().replace("thermal_liquid='tl' in case,balanced=False","thermal_liquid='tl' in case,thermal_liquid_gain=7. if 'gain7' in case else None,balanced=False");p.write_text(s)
print('saved pre-change sources and implemented optional conservative Saito thermal liquid cross flux')
