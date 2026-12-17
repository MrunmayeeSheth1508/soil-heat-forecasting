"""physics/surface.py - reduced surface water exchange for the TOP boundary of the water model.

This is deliberately a small, explicit formulation (V4 16.7 lists surface infiltration/evaporation as not yet represented; rainfall must
not become infiltration without a defined surface model):
    infiltration  = min(rain intensity, infiltration capacity)      capacity = saturated K of the top material; excess = RUNOFF (counted,
                                                                     removed; no ponding, no lateral surface flow)
    evaporation   = beta(theta_top) * E_pot                          beta = clip((theta_top - theta_w)/(theta_fc - theta_w), 0, 1),
                                                                     theta_w, theta_fc at heads -153 m and -3.4 m
Potential evaporation E_pot is a DECLARED input (default 0). Historical solar radiation and humidity are available in the22-column USCRN archive,
but this assessment has no future atmospheric-demand/weather forecast product. An evaporation forecast must not be invented from future observations. Rain comes from the Environment object, which holds zero future rain in every forecast mode.
Accepted infiltration and evaporation have separate sensible/vapour enthalpy boundary fluxes in hydro.py. Incoming rain temperature defaults to local soil temperature unless supplied explicitly; no atmospheric energy balance is inferred.
"""
from __future__ import annotations

import numpy as np

from . import hydro as H


SURFACE_EXCHANGE_VERSION = 'cellwise_lagged_surface_stress_v1'


class SurfaceWater:
    """Local moisture-limited fluxes; accepted depth counters are area means.

    A scalar material/callback describes a uniform analytic boundary. Coupled
    grids attach per-cell materials, water contents and physical face areas.
    Stress is evaluated from the accepted old state, as in the verified
    experimental correction. This is not a full atmospheric energy balance.
    """
    def __init__(self,t_h,rain_mm_h,material,theta_top_fn,e_pot_mm_h=0.,water_temperature_fn=None,cell_areas=None):
        self.t_h=np.asarray(t_h,float)
        self.rain=np.asarray(rain_mm_h,float)/1000./3600.
        materials=list(material) if isinstance(material,(list,tuple,np.ndarray)) else None
        if materials is not None:
            if not materials:raise ValueError('Surface needs at least one active material')
            self.cap=np.asarray([float(m.K_tab[-1]) for m in materials])
            self.theta_w=np.asarray([float(m.theta_of(-153.)) for m in materials])
            self.theta_fc=np.asarray([float(m.theta_of(-3.4)) for m in materials])
        else:
            self.cap=float(material.K_tab[-1]);self.theta_w=float(material.theta_of(-153.));self.theta_fc=float(material.theta_of(-3.4))
        demand=np.asarray(e_pot_mm_h,float)
        if demand.ndim and demand.shape!=self.t_h.shape:raise ValueError('Evaporation demand series must match surface times')
        if not np.isfinite(demand).all() or np.any(demand<0.):raise ValueError('Evaporation demand must be finite and nonnegative')
        self.e_pot=demand/1000./3600.;self.theta_top_fn=theta_top_fn;self.water_temperature_fn=water_temperature_fn
        self.cell_areas=None if cell_areas is None else np.asarray(cell_areas,float)
        if self.cell_areas is not None:
            if self.cell_areas.ndim!=1 or not np.isfinite(self.cell_areas).all() or np.any(self.cell_areas<=0.):raise ValueError('Surface face areas must be positive finite values')
            if materials is not None and len(materials)!=len(self.cell_areas):raise ValueError('One hydraulic material is required per surface face')
        self.runoff_m=self.infiltrated_m=self.evaporated_m=0.;self._last_t=None
        self.exchange_version=SURFACE_EXCHANGE_VERSION

    def rain_rate(self,t_h):
        i=int(np.clip(np.searchsorted(self.t_h,t_h,side='left'),0,len(self.t_h)-1))
        return max(float(self.rain[i]),0.)

    def exchange(self,t_h):
        theta=np.asarray(self.theta_top_fn(),float)
        if theta.ndim>1:raise ValueError('Surface water callback must return a scalar or active top-face vector')
        if self.cell_areas is not None and theta.shape!=self.cell_areas.shape:raise ValueError('Surface water callback does not match active top faces')
        infiltration=np.minimum(self.rain_rate(t_h),self.cap)
        beta=np.clip((theta-self.theta_w)/np.maximum(self.theta_fc-self.theta_w,1e-9),0.,1.)
        demand=float(self.e_pot) if self.e_pot.ndim==0 else float(np.interp(t_h,self.t_h,self.e_pot))
        return infiltration,beta*demand

    def runoff_rate(self,t_h):
        return np.maximum(self.rain_rate(t_h)-self.cap,0.)

    def water_temperature(self,t_h,local):
        return np.asarray(self.water_temperature_fn(t_h) if self.water_temperature_fn else local,float)

    def flux(self,t_h):
        inf,ev=self.exchange(t_h);return inf-ev

    def area_mean(self,value):
        values=np.asarray(value,float)
        if values.ndim==0:return float(values)
        if self.cell_areas is None:raise ValueError('Area-weighted surface accounting requires face areas for spatial fluxes')
        values=np.broadcast_to(values,self.cell_areas.shape)
        return float(np.dot(values,self.cell_areas)/self.cell_areas.sum())

    def account(self,t_h,dt_s):
        inf,ev=self.exchange(t_h)
        self.account_accepted(dict(infiltrated_depth_m=self.area_mean(inf)*dt_s,evaporated_depth_m=self.area_mean(ev)*dt_s,runoff_depth_m=self.area_mean(self.runoff_rate(t_h))*dt_s))

    def account_accepted(self,diag):
        self.infiltrated_m+=self.area_mean(diag.get('infiltrated_depth_m',0.))
        self.runoff_m+=self.area_mean(diag.get('runoff_depth_m',0.))
        self.evaporated_m+=self.area_mean(diag.get('evaporated_depth_m',0.))

    def reset(self):
        self.infiltrated_m=self.runoff_m=self.evaporated_m=0.;self._last_t=None

    def snapshot(self):
        return {k:getattr(self,k) for k in ('runoff_m','infiltrated_m','evaporated_m','_last_t')}

    def restore(self,state):
        for key,value in state.items():setattr(self,key,value)


def attach_surface(model,t_h,rain_mm_h,*,e_pot_mm_h,water_temperature_fn=None):
    """Attach the production law using the actual active top-cell materials."""
    active=model.hy.active[0];names=model.hy.mat_names[0,active]
    if not len(names):raise ValueError('Model has no active soil surface')
    materials=[model.hmat[str(name)] for name in names]
    surface=SurfaceWater(t_h,rain_mm_h,materials,lambda:model.hy.theta[0,model.hy.active[0]].copy(),
        e_pot_mm_h=e_pot_mm_h,water_temperature_fn=water_temperature_fn,cell_areas=model.hy.dx[active])
    surface.material_names=tuple(str(name) for name in names)
    model.surface=surface;model.top_flux=surface.flux
    model.physical_options['surface_water_exchange']=SURFACE_EXCHANGE_VERSION
    model._set_boundaries()
    return surface


def hargreaves_reference_mm_day(Tmean_C,Tmin_C,Tmax_C,Ra_MJ_m2_day):
    """FAO56 Eq52 reference-grass demand, not a measured bare-soil flux.

    Ra is extraterrestrial radiation in MJ/m2/day; .408 converts to mm/day.
    No regional calibration is inferred. Bare-soil use and unknown calendar
    radiation must be declared as scenarios, with soil-water limitation applied.
    """
    mean,lo,hi,ra=np.broadcast_arrays(*[np.asarray(x,float) for x in (Tmean_C,Tmin_C,Tmax_C,Ra_MJ_m2_day)])
    if not all(np.isfinite(x).all() for x in (mean,lo,hi,ra)) or np.any(hi<lo) or np.any(ra<0.):raise ValueError("Invalid temperature/radiation for reference evaporation")
    return .0023*np.maximum(mean+17.8,0.)*np.sqrt(hi-lo)*.408*ra
