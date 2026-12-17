    def _capacity_field(self,theta):
        C=self.th.Cv.copy()
        for name in self.tables.ok:
            sel=self.ground & (self.th.mat==name)
            if not sel.any():continue
            value=np.minimum(theta[sel],self.hy.phi[sel])
            _,cc,bad=self.tables.evaluate(name,value)
            if bad.any():raise DryRangeUnsupported(f"material {name}: phase state outside thermal property support")
            # theta above phi represents compressible water mass, not negative air.
            cc+=H.RHO_W*H.C_W*np.maximum(theta[sel]-self.hy.phi[sel],0.)
            C[sel]=cc
        return C

    def _equilibrate_phase(self,mass,energy):
        """Local conservative reaction split after spatial heat/water transport.

        Solve m(theta,T)=target and Cv(theta)*T+Hv(theta,T)=target per
        active cell. No face flux occurs in this phase-equilibrium update.
        """
        hy=self.hy;T=self.th.T_field().copy();theta=hy.theta.copy()
        for _ in range(32):
            theta=hy.theta_at_mass(mass,T,theta)
            C=self._capacity_field(theta)
            update=(energy-hy.vapour_enthalpy(theta,T))/C
            new=np.where(hy.active,update,T)
            if np.max(np.abs(new[hy.active]-T[hy.active]))<1e-10:
                T=new
                theta=hy.theta_at_mass(mass,T,theta)
                break
            T=new
        else:raise CoupledInstability("Local mass/enthalpy phase equilibrium did not converge")
        hy.theta=theta;hy.u=hy.psi_of_theta(theta);hy.temperature=T.copy()
        self.th.T[:self.g.N]=T.ravel()
        self._apply_props(theta)
        error=(self.th.Cv*T+hy.vapour_enthalpy(theta,T))-energy
        return float(np.max(np.abs(error[hy.active])))

    def _step_once(self,I,dt_h=1.0):
        t_old,t_new=self.t_h,self.t_h+dt_h;dt_s=dt_h*3600.;th=self.th
        T_before=th.T.copy();C_before=th.C.copy();T_old=th.T_field().copy()
        Hv_before=self.hy.vapour_enthalpy(self.hy.theta,T_old) if self.transport else np.zeros_like(T_old)
        E_before=float((C_before*T_before)[th.free].sum())+float((Hv_before*self.hy.V)[self.hy.active].sum())
        water_before=self.hy.total_water_m3_per_m(T_old)
        extra=np.zeros(th.Ntot);r=None
        if self.transport:
            r=self.hy.step(dt_s,T_old,t_new)
            self._apply_props(self.hy.theta)
            extra[:self.g.N]=r.heat_source_W_per_m.ravel()
            if self.surface is not None:self.surface.account_accepted(r.diag)
        th.thermal_step(I,t_old,t_new,dt_s,picard=40,C_prev=C_before,S_extra=extra)
        # Independently account heat entering free cells through prescribed thermal boundaries.
        scales=[float(c.get("load_scale",1.)) for c in self.cfg["cables"]]
        Tc=list(th.conductor_temperatures().values())
        source,_=X2D._sources(th,[I*s for s in scales],Tc,.5*(t_old+t_new))
        boundary_rate=-th.K@th.T+X2D._bnd_rhs(th,t_new)
        expected=dt_s*float((source+boundary_rate)[th.free].sum())
        projection=0.
        if self.transport:
            expected+=r.diag["boundary_heat_J_per_m"]+r.diag["balance_heat_J_per_m"]
            mass=self.hy.water_content(self.hy.theta,T_old)
            energy=th.Cv*th.T_field()+self.hy.vapour_enthalpy(self.hy.theta,T_old)
            if self.hy.vapour and self.hy.vapour_storage:
                projection=self._equilibrate_phase(mass,energy)
            self.hy.temperature=th.T_field().copy()
        Hv_after=self.hy.vapour_enthalpy(self.hy.theta,th.T_field()) if self.transport else np.zeros_like(T_old)
        E_after=float((th.C*th.T)[th.free].sum())+float((Hv_after*self.hy.V)[self.hy.active].sum())
        defect=E_after-E_before-expected
        scale=max(abs(E_before),abs(expected),1.)
        if abs(defect)>max(1e-5,1e-9*scale):
            raise CoupledInstability(f"Coupled energy residual {defect:g} J/m exceeds acceptance tolerance")
        diag=dict(mass_residual=0. if r is None else r.mass_residual_rel,
                  iters=0 if r is None else r.iterations,substeps=0 if r is None else r.substeps,
                  energy_residual_J_per_m=defect,energy_residual_rel=abs(defect)/scale,
                  phase_energy_residual_max_J_per_m3=projection,
                  total_water_m3_per_m=self.hy.total_water_m3_per_m(th.T_field()),
                  total_water_change_m3_per_m=self.hy.total_water_m3_per_m(th.T_field())-water_before,
                  balance_gross_m3_per_s=self.hy.balance_gross_m3_per_s())
        if r is not None:diag.update(r.diag)
        self.t_h=t_new
        return diag

