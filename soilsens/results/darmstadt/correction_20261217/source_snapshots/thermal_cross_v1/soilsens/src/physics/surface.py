"""physics/surface.py - reduced surface water exchange for the TOP boundary of the water model.

This is deliberately a small, explicit formulation (V4 16.7 lists surface infiltration/evaporation as not yet represented; rainfall must
not become infiltration without a defined surface model):
    infiltration  = min(rain intensity, infiltration capacity)      capacity = saturated K of the top material; excess = RUNOFF (counted,
                                                                     removed; no ponding, no lateral surface flow)
    evaporation   = beta(theta_top) * E_pot                          beta = clip((theta_top - theta_w)/(theta_fc - theta_w), 0, 1),
                                                                     theta_w, theta_fc at heads -153 m and -3.4 m
Potential evaporation E_pot is a DECLARED input (default 0): the compact USCRN export holds no radiation/humidity/wind, so atmospheric demand
is unavailable and must not be invented. Rain comes from the Environment object, which holds zero future rain in every forecast mode.
Accepted infiltration and evaporation have separate sensible/vapour enthalpy boundary fluxes in hydro.py. Incoming rain temperature defaults to local soil temperature unless supplied explicitly; no atmospheric energy balance is inferred.
"""
from __future__ import annotations

import numpy as np

from . import hydro as H


class SurfaceWater:
    def __init__(self, t_h, rain_mm_h, material: "H.HydraulicMaterial", theta_top_fn, e_pot_mm_h=0.0, water_temperature_fn=None):
        self.t_h = np.asarray(t_h, float)
        self.rain = np.asarray(rain_mm_h, float) / 1000.0 / 3600.0          # m/s
        self.cap = float(material.K_tab[-1])                                 # m/s
        self.e_pot = float(e_pot_mm_h) / 1000.0 / 3600.0
        self.theta_w = float(material.theta_of(-153.0)); self.theta_fc = float(material.theta_of(-3.4))
        self.theta_top_fn = theta_top_fn
        self.water_temperature_fn = water_temperature_fn
        self.runoff_m = 0.0
        self.infiltrated_m = 0.0
        self.evaporated_m = 0.0
        self._last_t = None

    def rain_rate(self,t_h):
        # Hour-ending interval depth: rate at t[k] applies on (t[k-1],t[k]].
        i=int(np.clip(np.searchsorted(self.t_h,t_h,side="left"),0,len(self.t_h)-1))
        return max(float(self.rain[i]),0.)

    def exchange(self,t_h):
        inf=min(self.rain_rate(t_h),self.cap)
        beta=float(np.clip((self.theta_top_fn()-self.theta_w)/max(self.theta_fc-self.theta_w,1e-9),0.,1.))
        return inf,beta*self.e_pot

    def runoff_rate(self,t_h):
        return max(self.rain_rate(t_h)-self.cap,0.)

    def water_temperature(self,t_h,local):
        return np.asarray(self.water_temperature_fn(t_h) if self.water_temperature_fn else local,float)

    def flux(self,t_h):
        inf,ev=self.exchange(t_h)
        return inf-ev

    def account(self,t_h,dt_s):
        """Legacy explicit accounting; coupled runs integrate accepted hydraulic exchanges."""
        inf,ev=self.exchange(t_h)
        self.account_accepted(dict(infiltrated_depth_m=inf*dt_s,evaporated_depth_m=ev*dt_s,runoff_depth_m=self.runoff_rate(t_h)*dt_s))

    def account_accepted(self,diag):
        self.infiltrated_m+=diag.get("infiltrated_depth_m",0.)
        self.evaporated_m+=diag.get("evaporated_depth_m",0.)
        self.runoff_m+=diag.get("runoff_depth_m",0.)

    def reset(self):
        self.infiltrated_m=self.runoff_m=self.evaporated_m=0.
        self._last_t=None

    def snapshot(self):
        return {k: getattr(self, k) for k in ("runoff_m", "infiltrated_m", "evaporated_m", "_last_t")}

    def restore(self, state):
        for key, value in state.items():
            setattr(self, key, value)
