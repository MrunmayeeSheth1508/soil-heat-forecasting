"""physics/surface.py - reduced surface water exchange for the TOP boundary of the water model.

This is deliberately a small, explicit formulation (V4 16.7 lists surface infiltration/evaporation as not yet represented; rainfall must
not become infiltration without a defined surface model):
    infiltration  = min(rain intensity, infiltration capacity)      capacity = saturated K of the top material; excess = RUNOFF (counted,
                                                                     removed; no ponding, no lateral surface flow)
    evaporation   = beta(theta_top) * E_pot                          beta = clip((theta_top - theta_w)/(theta_fc - theta_w), 0, 1),
                                                                     theta_w, theta_fc at heads -153 m and -3.4 m
Potential evaporation E_pot is a DECLARED input (default 0): the compact USCRN export holds no radiation/humidity/wind, so atmospheric demand
is unavailable and must not be invented. Rain comes from the Environment object, which holds zero future rain in every forecast mode.
Soil heat carried by infiltrating water and the latent cooling of surface evaporation are not applied to the thermal side (declared omission).
"""
from __future__ import annotations

import numpy as np

from . import hydro as H


class SurfaceWater:
    def __init__(self, t_h, rain_mm_h, material: "H.HydraulicMaterial", theta_top_fn, e_pot_mm_h=0.0):
        self.t_h = np.asarray(t_h, float)
        self.rain = np.asarray(rain_mm_h, float) / 1000.0 / 3600.0          # m/s
        self.cap = float(material.K_tab[-1])                                 # m/s
        self.e_pot = float(e_pot_mm_h) / 1000.0 / 3600.0
        self.theta_w = float(material.theta_of(-153.0)); self.theta_fc = float(material.theta_of(-3.4))
        self.theta_top_fn = theta_top_fn
        self.runoff_m = 0.0
        self.infiltrated_m = 0.0
        self.evaporated_m = 0.0
        self._last_t = None

    def flux(self, t_h):
        r = float(np.interp(t_h, self.t_h, self.rain))
        inf = min(r, self.cap)
        beta = float(np.clip((self.theta_top_fn() - self.theta_w) / max(self.theta_fc - self.theta_w, 1e-9), 0.0, 1.0))
        ev = beta * self.e_pot
        return inf - ev

    def account(self, t_h, dt_s):
        """book-keeping of water that was infiltrated, shed as runoff or evaporated during a step ending at t_h."""
        r = float(np.interp(t_h, self.t_h, self.rain))
        beta = float(np.clip((self.theta_top_fn() - self.theta_w) / max(self.theta_fc - self.theta_w, 1e-9), 0.0, 1.0))
        self.infiltrated_m += min(r, self.cap) * dt_s
        self.runoff_m += max(r - self.cap, 0.0) * dt_s
        self.evaporated_m += beta * self.e_pot * dt_s
