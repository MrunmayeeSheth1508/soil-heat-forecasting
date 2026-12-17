    def vapour_water(self, theta, T):
        if not (self.vapour and self.vapour_storage):
            return np.zeros_like(theta)
        rv = self._by_mat(lambda M, m: M.rho_v(theta[m], T[m]))
        return np.maximum(self.phi-theta, 0.)*rv/RHO_W

    def water_content(self, theta, T):
        return theta + self.vapour_water(theta, np.asarray(T, float))

    def vapour_enthalpy(self, theta, T):
        """Stored vapour energy density, referenced to liquid water at 0 C."""
        return RHO_W*self.vapour_water(theta, T)*vapour_specific_enthalpy(T)

    def theta_at_mass(self, mass, T, guess=None):
        """Invert total water at fixed T; bounded iterates, never clipped accepted mass."""
        theta = self.theta.copy() if guess is None else guess.copy()
        for _ in range(24):
            u = self.psi_of_theta(theta)
            C = self._by_mat(lambda M, m: M.C_of(u[m]))
            rv = self._by_mat(lambda M, m: M.rho_v(theta[m], T[m]))/RHO_W
            air = np.maximum(self.phi-theta, 0.)
            slope = 1.-np.where(theta<self.phi, rv, 0.) + air*rv*G/(R_V*(T+273.15))/np.maximum(C, 1e-30)
            error = self.water_content(theta,T)-mass
            if np.max(np.abs(error[self.active])) < 2e-13:
                return theta
            theta -= np.where(self.active, error/np.maximum(slope,1e-12),0.)
            for name,M in self.materials.items():
                mask=self._mask[name]
                if np.any((theta[mask]<M.th_tab[0]) | (theta[mask]>M.theta_max)):
                    raise InvalidMoistureState("Phase equilibrium lies outside the hydraulic support")
        raise HydroConvergenceError("Local phase mass equilibrium did not converge")

    def _phase_coefficients(self, theta, u, T):
        Kl, Kv, Cm, mass, f = self._fields(theta,u,T)
        C = self._by_mat(lambda M,m: M.C_of(u[m]))
        dKl = self._by_mat(lambda M,m: M.dK_of(theta[m]))*C
        air = np.maximum(self.phi-theta,0.)
        dKv = np.where(air>0., Kv*(G/(R_V*(T+273.15))-C/np.maximum(air,1e-30)),0.)
        return Kl,Kv,Cm,mass,f,dKl,dKv

    def _bc_terms(self, t_h, K_l, f, K_v=None, T=None):
        """Separate liquid/vapour conductances and explicit boundary enthalpy data.

        A head callback may expose .temperature(y,t). Otherwise incoming water
        is explicitly assumed at receiving-cell temperature (reported in diag).
        """
        diag,rhs=np.zeros(self.N),np.zeros(self.N)
        info={};ID=np.arange(self.N).reshape(self.Ny,self.Nx)
        kl=K_l.ravel();kv=np.zeros(self.N) if K_v is None else K_v.ravel()
        ff=f.ravel();Tr=np.full(self.N,20.) if T is None else T.ravel()
        for side,spec in self.bnd.items():
            if spec[0]=="closed":continue
            if side=="left":cells,d,A,yb=ID[:,0],self.dx[0],self.dy,self.yc
            elif side=="right":cells,d,A,yb=ID[:,-1],self.dx[-1],self.dy,self.yc
            elif side=="bottom":cells,d,A,yb=ID[-1,:],self.dy[-1],self.dx,np.full(self.Nx,self.ye[-1])
            else:cells,d,A,yb=ID[0,:],self.dy[0],self.dx,np.zeros(self.Nx)
            ok=self.active.ravel()[cells];cells,A,yb=cells[ok],np.asarray(A)[ok],np.asarray(yb)[ok]
            if not len(cells):continue
            if spec[0]=="head":
                ub=np.broadcast_to(np.asarray(spec[1](yb,t_h),float),cells.shape)
                temp_fn=getattr(spec[1],"temperature",None)
                Tb=np.broadcast_to(np.asarray(temp_fn(yb,t_h),float),cells.shape) if temp_fn else Tr[cells]
                fb=surface_tension_ratio(Tb) if self.thermal_liquid else np.ones_like(Tb)
                Gl,Gv=2*kl[cells]*A/d,2*kv[cells]*A/d
                dy=(yb-self.Y.ravel()[cells])*(1. if self.gravity else 0.)
                diag[cells]+=Gl*ff[cells]+Gv
                rhs[cells]+=Gl*(fb*ub-dy)+Gv*ub
                info[side]=dict(kind="head",cells=cells,Gl=Gl,Gv=Gv,ub=ub,fb=fb,dy=dy,
                                Tin=Tb,assumed_temperature=temp_fn is None)
            elif spec[0]=="flux" and side=="top":
                owner=getattr(spec[1],"__self__",None)
                if owner is not None and hasattr(owner,"exchange"):
                    inf,ev=owner.exchange(t_h)
                    ql,qv=inf*A,-ev*A
                    Tin=owner.water_temperature(t_h,Tr[cells])
                    info[side]=dict(kind="surface",cells=cells,ql=ql,qv=qv,Tin=Tin,
                                    infiltration_m_s=inf,evaporation_m_s=ev,runoff_m_s=owner.runoff_rate(t_h))
                    rhs[cells]+=ql+qv
                else:
                    ql=float(spec[1](t_h))*A
                    info[side]=dict(kind="flux",cells=cells,ql=ql,qv=np.zeros_like(ql),Tin=Tr[cells],assumed_temperature=True)
                    rhs[cells]+=ql
            else:raise HydroError(f"unsupported boundary {side}:{spec[0]}")
        return diag,rhs,info

    def _vapour_face_flux(self, theta_n, T, kind):
        a,b,d1,d2,A=self._face_geometry(kind)
        if not self.vapour:return np.zeros(len(a))
        D=self._by_mat(lambda M,m:M.D_vT(theta_n[m],T[m])).ravel()
        Dh=2*A/(d1/np.maximum(D[a],1e-30)+d2/np.maximum(D[b],1e-30))
        return Dh*(T.ravel()[b]-T.ravel()[a])/RHO_W

    def _face_geometry(self,kind):
        if kind=="x":return self.xa,self.xb,self.x_d1,self.x_d2,self.x_A
        return self.ya,self.yb,self.y_d1,self.y_d2,self.y_A

    def _vapour_rhs(self,theta_n,T):
        out=np.zeros(self.N)
        for kind in ("x","y"):
            a,b,*_=self._face_geometry(kind)
            q=self._vapour_face_flux(theta_n,T,kind)
            np.add.at(out,a,q);np.add.at(out,b,-q)
        return out

    def _newton_system(self,u,T,m_n,vap_rhs,t_h,dt,jac=True):
        theta=self.theta_of_psi(u)
        Kl,Kv,Cm,mass,f,dKl,dKv=self._phase_coefficients(theta,u,T)
        V=self.V.ravel();active=self.active.ravel();ur=u.ravel();ff=f.ravel()
        residual=V*(mass.ravel()-m_n.ravel())/dt-vap_rhs-self.balance
        absflux=np.abs(vap_rhs).copy();diag=V*Cm.ravel()/dt
        rows,cols,vals=[],[],[]
        for kind in ("x","y"):
            a,b,d1,d2,A=self._face_geometry(kind)
            dy=self.y_dy if kind=="y" and self.gravity else np.zeros(len(a))
            for K,dK,fac,gravity in [(Kl,dKl,ff,dy),(Kv,dKv,np.ones(self.N),np.zeros(len(a)))]:
                Gf=self._face_G(K,kind);kf=K.ravel();dk=dK.ravel()
                head=fac[b]*ur[b]-fac[a]*ur[a]-gravity;q=Gf*head
                np.add.at(residual,a,-q);np.add.at(residual,b,q)
                np.add.at(absflux,a,np.abs(q));np.add.at(absflux,b,np.abs(q))
                if jac:
                    da=Gf**2*d1/(2*A*np.maximum(kf[a],1e-30)**2)*dk[a]
                    db=Gf**2*d2/(2*A*np.maximum(kf[b],1e-30)**2)*dk[b]
                    np.add.at(diag,a,Gf*fac[a]-da*head);np.add.at(diag,b,Gf*fac[b]+db*head)
                    rows.extend([a,b]);cols.extend([b,a]);vals.extend([-db*head-Gf*fac[b],da*head-Gf*fac[a]])
        bd,br,info=self._bc_terms(t_h,Kl,f,Kv,T)
        residual+=bd*ur-br
        if jac:
            diag+=bd
            for inf in info.values():
                if inf["kind"]!="head":continue
                cells=inf["cells"]
                hl=inf["fb"]*inf["ub"]-ff[cells]*ur[cells]-inf["dy"]
                hv=inf["ub"]-ur[cells]
                diag[cells]-=inf["Gl"]*dKl.ravel()[cells]/np.maximum(Kl.ravel()[cells],1e-30)*hl
                diag[cells]-=inf["Gv"]*dKv.ravel()[cells]/np.maximum(Kv.ravel()[cells],1e-30)*hv
        residual[~active]=0.
        scale=max(float(np.abs(V*(mass.ravel()-m_n.ravel())/dt)[active].max()),
                  float(absflux[active].max()),float(np.abs(br).max()),float(np.abs(self.balance).max()),1e-16)
        J=None
        if jac:
            rows.append(np.arange(self.N));cols.append(np.arange(self.N));vals.append(np.where(active,diag,1.))
            J=sp.coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(self.N,self.N)).tocsc()
        return residual,J,scale

    def _substep(self,dt,T,t_h,tol,max_iter,T_previous=None):
        theta_n,u_n=self.theta.copy(),self.u.copy()
        Told=T if T_previous is None else T_previous
        m_n=self.water_content(theta_n,Told)
        vap_rhs=self._vapour_rhs(theta_n,T)
        active=self.active.ravel();V=self.V.ravel();Tr=T.ravel()
        u=u_n.copy();theta=theta_n.copy();self.last_trace=[]
        lo=min(M.psi_tab[0] for M in self.materials.values());hi=max(M.psi_max for M in self.materials.values())
        for it in range(1,max_iter+1):
            R,J,scale=self._newton_system(u,T,m_n,vap_rhs,t_h,dt)
            r0=float(np.max(np.abs(R)))/scale
            if r0<1e-10:
                self.last_resvec=R/scale;break
            try:du=splu(J).solve(-R).reshape(self.Ny,self.Nx)
            except RuntimeError as e:raise HydroConvergenceError(f"singular Newton Jacobian ({e})") from e
            du=np.where(self.active,du,0.)
            if np.max(np.abs(du))<1e-9 and r0<1e-7:
                self.last_resvec=R/scale;break
            alpha=1.
            for _ in range(16):
                trial=np.clip(u+alpha*du,lo,hi)
                Rt,_,_=self._newton_system(trial,T,m_n,vap_rhs,t_h,dt,False)
                rt=float(np.max(np.abs(Rt)))/scale
                if rt<(1-1e-4*alpha)*r0 or rt<1e-10:break
                alpha*=.5
            theta_try=self.theta_of_psi(trial)
            error=float(np.max(np.abs(theta_try-theta)[self.active]))
            u,theta=trial,theta_try
            self.last_trace.append((it,error,rt,alpha));self.last_resvec=Rt/scale
            if rt<1e-10 or (error<tol and rt<1e-7):break
        else:raise HydroConvergenceError(f"Newton did not converge (scaled residual {rt:.3e})")
        theta=self.theta_of_psi(u)
        Kl,Kv,_,mass,f=self._fields(theta,u,T)
        inflow=np.zeros(self.N);liq_in=np.zeros(self.N);heat=np.zeros(self.N);ff=f.ravel();ur=u.ravel()
        for kind in ("x","y"):
            a,b,*_=self._face_geometry(kind)
            dy=self.y_dy if kind=="y" and self.gravity else np.zeros(len(a))
            ql=self._face_G(Kl,kind)*(ff[b]*ur[b]-ff[a]*ur[a]-dy)
            qv=self._face_G(Kv,kind)*(ur[b]-ur[a])+self._vapour_face_flux(theta_n,T,kind)
            enthalpy=RHO_W*(C_W*np.where(ql>0,Tr[b],Tr[a])*ql
                            +vapour_specific_enthalpy(np.where(qv>0,Tr[b],Tr[a]))*qv)
            np.add.at(inflow,a,ql+qv);np.add.at(inflow,b,-ql-qv)
            np.add.at(liq_in,a,ql);np.add.at(liq_in,b,-ql)
            np.add.at(heat,a,enthalpy);np.add.at(heat,b,-enthalpy)
        _,_,info=self._bc_terms(t_h,Kl,f,Kv,T)
        bflow,bheat=0.,0.;surf={};assumed=False
        for inf in info.values():
            cells=inf["cells"]
            if inf["kind"]=="head":
                ql=inf["Gl"]*(inf["fb"]*inf["ub"]-ff[cells]*ur[cells]-inf["dy"])
                qv=inf["Gv"]*(inf["ub"]-ur[cells])
            else:ql,qv=inf["ql"],inf["qv"]
            Tin=inf["Tin"]
            hb=RHO_W*(C_W*np.where(ql>0,Tin,Tr[cells])*ql
                       +vapour_specific_enthalpy(np.where(qv>0,Tin,Tr[cells]))*qv)
            np.add.at(inflow,cells,ql+qv);np.add.at(liq_in,cells,ql);np.add.at(heat,cells,hb)
            bflow+=float(np.sum(ql+qv));bheat+=float(np.sum(hb));assumed|=inf.get("assumed_temperature",False)
            if inf["kind"]=="surface":
                surf={k:inf[k]*dt for k in ("infiltration_m_s","evaporation_m_s","runoff_m_s")}
        balance_heat=RHO_W*C_W*Tr*self.balance
        vap_dE=(self.vapour_enthalpy(theta,T)-self.vapour_enthalpy(theta_n,Told)).ravel()*V
        heat+=balance_heat-vap_dE/dt
        dm=(mass-m_n).ravel()*V
        local_mass=dm-dt*(inflow+self.balance)
        mass_abs=abs(float(local_mass[active].sum()))
        denom=max(float(np.sum(mass.ravel()[active]*V[active])),1e-12)
        if mass_abs/denom>1e-8 or np.max(np.abs(local_mass[active]))>max(1e-12,denom*1e-9):
            raise HydroConvergenceError("Water residual exceeds the local/global acceptance tolerance")
        EV=RHO_W*(liq_in+self.balance-(theta-theta_n).ravel()*V/dt)
        self.theta,self.u=theta,u
        diag=dict(mass_residual_m3_per_m=mass_abs,local_mass_residual_max_m3_per_m=float(np.abs(local_mass[active]).max()),
                  boundary_heat_J_per_m=bheat*dt,balance_heat_J_per_m=float(balance_heat[active].sum())*dt,
                  vapour_storage_change_J_per_m=float(vap_dE[active].sum()),
                  boundary_temperature_assumed_local=assumed,**surf)
        return dict(S=np.where(self.active,heat.reshape(self.Ny,self.Nx),0.),its=it,res=mass_abs/denom,
                    bflow=bflow,evap=float(EV[active].sum()),diag=diag)

    def step(self,dt_s,T_field,t_new_h,max_depth=7,tol_theta=1e-8,max_iter=30):
        if dt_s<=0:raise ValueError("Positive hydraulic timestep required")
        theta0,u0=self.theta.copy(),self.u.copy();T=np.asarray(T_field,float)
        previous=None if self.temperature is None else self.temperature.copy()
        for depth in range(max_depth+1):
            self.theta,self.u=theta0.copy(),u0.copy()
            S_acc=np.zeros_like(self.theta);tot_its,tot_res,tot_b,tot_e=0,0.,0.,0.;diag={}
            times=np.linspace(t_new_h-dt_s/3600,t_new_h,2**depth+1)
            events=[]
            for spec in self.bnd.values():
                owner=getattr(spec[1],"__self__",None) if len(spec)>1 else None
                if owner is not None and hasattr(owner,"t_h"):events.extend(owner.t_h)
            times=np.unique(np.r_[times,[t for t in events if times[0]<t<times[-1]]])
            try:
                for i,(a,b) in enumerate(zip(times[:-1],times[1:])):
                    dt=(b-a)*3600
                    r=self._substep(dt,T,b,tol_theta,max_iter,previous if i==0 else T)
                    S_acc+=r["S"]*dt;tot_its+=r["its"];tot_res=max(tot_res,r["res"])
                    tot_b+=r["bflow"]*dt;tot_e+=r["evap"]*dt
                    for key,value in r["diag"].items():
                        if isinstance(value,bool):diag[key]=diag.get(key,False) or value
                        elif "max_" in key:diag[key]=max(diag.get(key,0.),value)
                        else:diag[key]=diag.get(key,0.)+value
                self.total_boundary_inflow+=tot_b;self.temperature=T.copy()
                return StepResult(self.theta.copy(),S_acc/dt_s,tot_res,tot_its,len(times)-1,tot_b,tot_e,diag)
            except HydroConvergenceError:pass
        self.theta,self.u=theta0,u0;self.temperature=previous
        raise HydroConvergenceError(f"water step did not converge after {max_depth} halvings (dt={dt_s} s)")

    def set_balance(self,T_field,t_h):
        """Declared maintained background: report gross exchange as well as net."""
        self.balance=np.zeros(self.N);T=np.asarray(T_field,float)
        m0=self.water_content(self.theta,T)
        R,_,_=self._newton_system(self.u,T,m0,self._vapour_rhs(self.theta,T),t_h,1.,False)
        self.balance=np.where(self.active.ravel(),R,0.);self.balanced=True
        self.temperature=T.copy()

    def balance_total_m3_per_s(self):
        return float(self.balance[self.active.ravel()].sum())

    def balance_gross_m3_per_s(self):
        return float(np.abs(self.balance[self.active.ravel()]).sum())

    def liquid_water_m3_per_m(self):
        return float((self.theta*self.V)[self.active].sum())

    def total_water_m3_per_m(self,T_field=None):
        T=self.temperature if T_field is None else np.asarray(T_field,float)
        if T is None:
            if self.vapour and self.vapour_storage:
                raise ValueError("Temperature is required for total liquid-plus-vapour water")
            return self.liquid_water_m3_per_m()
        return float((self.water_content(self.theta,T)*self.V)[self.active].sum())

