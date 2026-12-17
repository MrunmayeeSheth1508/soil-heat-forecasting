from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
for rel in ['soilsens/src/physics/hydro.py','soilsens/src/physics/coupled.py','soilsens/src/assessment/coupled_service.py','soilsens/experiments/darmstadt/electrical_correction_screen.py','soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py','soilsens/experiments/darmstadt/diagnostic_campaign.py']:
 p=r/rel;q=b/'source_snapshots/before_integral'/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
p=r/'soilsens/src/physics/hydro.py';s=p.read_text().replace('thermal_liquid_gain=None):','thermal_liquid_gain=None, liquid_face="harmonic"):')
s=s.replace('        self.thermal_liquid_gain=thermal_liquid_gain','''        if liquid_face not in ("harmonic","integral"):raise ValueError("Unknown liquid face mobility")
        self.liquid_face=liquid_face
        self.thermal_liquid_gain=thermal_liquid_gain''')
i=s.index('    # --- boundary heads')
s=s[:i]+'''    def _liquid_face_coefficients(self, K, u, T, kind, dK=None):
        a,b,d1,d2,A=self._face_geometry(kind)
        Gf=self._face_G(K,kind);kf=K.ravel()
        da=db=None
        if dK is not None:
            dk=dK.ravel()
            da=Gf**2*d1/(2*A*np.maximum(kf[a],1e-30)**2)*dk[a]
            db=Gf**2*d2/(2*A*np.maximum(kf[b],1e-30)**2)*dk[b]
        if self.liquid_face=="harmonic":return Gf,da,db
        from .integral_conductivity import integral_mean
        names=self.mat_names.ravel();ur=u.ravel();tr=T.ravel()
        for name,M in self.materials.items():
            mask=(names[a]==name)&(names[b]==name)
            if not mask.any():continue
            mean,der_a,der_b=integral_mean(M,ur[a[mask]],ur[b[mask]])
            scale=2*A[mask]/(d1[mask]+d2[mask])*M.liquid_mobility((tr[a[mask]]+tr[b[mask]])/2.)
            Gf[mask]=scale*mean
            if dK is not None:da[mask]=scale*der_a;db[mask]=scale*der_b
        # Different-material half-cells retain separate harmonic resistances.
        return Gf,da,db

'''+s[i:]
s=s.replace('def _bc_terms(self, t_h, K_l, f, K_v=None, T=None):','def _bc_terms(self, t_h, K_l, f, K_v=None, T=None, u=None):')
s=s.replace('                dy=(yb-self.Y.ravel()[cells])', '''                dGl=None
                if self.liquid_face=="integral":
                    from .integral_conductivity import integral_mean
                    dGl=np.zeros_like(Gl);current=(self.u if u is None else u).ravel()
                    for name,M in self.materials.items():
                        mask=self.mat_names.ravel()[cells]==name
                        if not mask.any():continue
                        mean,derivative,_=integral_mean(M,current[cells[mask]],ub[mask])
                        scale=2*A[mask]/d*M.liquid_mobility((Tr[cells[mask]]+Tb[mask])/2.)
                        Gl[mask]=scale*mean;dGl[mask]=scale*derivative
                dy=(yb-self.Y.ravel()[cells])''')
s=s.replace('Tin=Tb,assumed_temperature=temp_fn is None)','Tin=Tb,assumed_temperature=temp_fn is None,dGl_du=dGl)')
s=s.replace('            for K,dK,fa,fb,gravity in [(Kl,dKl,la,lb,dy),(Kv,dKv,np.ones(len(a)),np.ones(len(a)),np.zeros(len(a)))]:\n                Gf=self._face_G(K,kind);kf=K.ravel();dk=dK.ravel()', '''            Gl,dal,dbl=self._liquid_face_coefficients(Kl,u,T,kind,dKl if jac else None)
            for K,dK,fa,fb,gravity,pre in [(Kl,dKl,la,lb,dy,(Gl,dal,dbl)),(Kv,dKv,np.ones(len(a)),np.ones(len(a)),np.zeros(len(a)),None)]:
                Gf=self._face_G(K,kind) if pre is None else pre[0];kf=K.ravel();dk=dK.ravel()''')
s=s.replace('                    da=Gf**2*d1/(2*A*np.maximum(kf[a],1e-30)**2)*dk[a]\n                    db=Gf**2*d2/(2*A*np.maximum(kf[b],1e-30)**2)*dk[b]', '''                    if pre is None:
                        da=Gf**2*d1/(2*A*np.maximum(kf[a],1e-30)**2)*dk[a]
                        db=Gf**2*d2/(2*A*np.maximum(kf[b],1e-30)**2)*dk[b]
                    else:da,db=pre[1],pre[2]''')
s=s.replace('self._bc_terms(t_h,Kl,f,Kv,T)','self._bc_terms(t_h,Kl,f,Kv,T,u)')
s=s.replace('                diag[cells]-=inf["Gl"]*dKl.ravel()[cells]/np.maximum(Kl.ravel()[cells],1e-30)*hl','''                if inf.get("dGl_du") is None:diag[cells]-=inf["Gl"]*dKl.ravel()[cells]/np.maximum(Kl.ravel()[cells],1e-30)*hl
                else:diag[cells]-=inf["dGl_du"]*hl''')
s=s.replace('ql=self._face_G(Kl,kind)*(fb*ur[b]-fa*ur[a]-dy)','ql=self._liquid_face_coefficients(Kl,u,T,kind)[0]*(fb*ur[b]-fa*ur[a]-dy)')
p.write_text(s)
p=r/'soilsens/src/physics/coupled.py';s=p.read_text().replace('property_reference_C=20., thermal_liquid_gain=None):','property_reference_C=20., thermal_liquid_gain=None, liquid_face="harmonic"):').replace('        self.surface = surface','        if liquid_face!="harmonic":self.physical_options["liquid_face"]=liquid_face\n        self.surface = surface',1).replace('gravity=gravity, thermal_liquid_gain=thermal_liquid_gain)','gravity=gravity, thermal_liquid_gain=thermal_liquid_gain, liquid_face=liquid_face)');p.write_text(s)
p=r/'soilsens/src/assessment/coupled_service.py';s=p.read_text().replace('measured_gap_policy="error"):','measured_gap_policy="error", liquid_face="harmonic"):').replace('property_reference_C=property_reference_C,thermal_liquid_gain=thermal_liquid_gain)','property_reference_C=property_reference_C,thermal_liquid_gain=thermal_liquid_gain,liquid_face=liquid_face)').replace('"dry_endpoint_head_m", "measured_gap_policy")}','"dry_endpoint_head_m", "measured_gap_policy", "liquid_face")}');p.write_text(s)
p=r/'soilsens/experiments/darmstadt/electrical_correction_screen.py';s=p.read_text().replace("ROOT/'soilsens/src/physics/initialization.py',","ROOT/'soilsens/src/physics/initialization.py',ROOT/'soilsens/src/physics/integral_conductivity.py',").replace("balanced=False,gravity=True,backfill_init=","liquid_face='integral' if 'integral' in case else 'harmonic',balanced=False,gravity=True,backfill_init=")
s=s.replace("surface_assumptions='Measured hour-ending rainfall, no ponding, Epot=0 (unmeasured); rain temperature=air' if 'rain' in case else 'Closed water boundaries'", "surface_assumptions=('Measured hour-ending rainfall, no ponding; estimated reference demand scenario' if a.evap_ra is not None else 'Measured hour-ending rainfall, no ponding, Epot=0 (unmeasured)')+'; rain temperature=air' if 'rain' in case else 'Closed water boundaries'")
p.write_text(s)
p=r/'soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py';s=p.read_text().replace('def _bc_terms(self,t_h,K_l,f,K_v=None,T=None):','def _bc_terms(self,t_h,K_l,f,K_v=None,T=None,u=None):').replace('super()._bc_terms(t_h,K_l,f,K_v,T)','super()._bc_terms(t_h,K_l,f,K_v,T,u)').replace("inf['Gl']*=ratio;inf['Gv']*=ratio","inf['Gl']*=ratio;inf['Gv']*=ratio\n            if inf.get('dGl_du') is not None:inf['dGl_du']*=ratio").replace("ql=self._face_G(kl,'x')*(fb*u[self.xb]-fa*u[self.xa])","ql=self._liquid_face_coefficients(kl,self.u,T,'x')[0]*(fb*u[self.xb]-fa*u[self.xa])");p.write_text(s)
p=r/'soilsens/experiments/darmstadt/diagnostic_campaign.py';s=p.read_text().replace('ql=self._face_G(Kl,kind)*(fb*ur[b]-fa*ur[a]-dy)','ql=self._liquid_face_coefficients(Kl,self.u,temp,kind)[0]*(fb*ur[b]-fa*ur[a]-dy)');p.write_text(s)
print('integral face alternative integrated consistently into residual, Jacobian, boundaries, accepted phase enthalpy and diagnostics; default harmonic retained')
