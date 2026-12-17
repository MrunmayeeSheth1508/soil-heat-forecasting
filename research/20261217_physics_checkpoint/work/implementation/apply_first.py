from pathlib import Path
import ast
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
def edit(rel, fn):
 p=ROOT/rel; text=p.read_text(encoding='utf-8-sig');new=fn(text);ast.parse(new);p.write_text(new,encoding='utf8')
def rep(s,a,b):
 assert a in s,a[:100]
 return s.replace(a,b)

def coupled(s):
 s=s[:s.index('def find_current_limit(')]+Path('work/implementation/search_function.py').read_text()
 s=rep(s,'    water_in: float\n','    water_in: float\n    surface_state: dict | None = None\n    diagnostics: dict = None\n')
 s=rep(s,'return Snapshot(self.th.T.copy(), self.hy.theta.copy(), self.hy.u.copy(), self.t_h, self.hy.total_boundary_inflow)',
     'return Snapshot(self.th.T.copy(), self.hy.theta.copy(), self.hy.u.copy(), self.t_h, self.hy.total_boundary_inflow,\n                        self.surface.snapshot() if self.surface else None, copy.deepcopy(getattr(self, "last_diagnostics", {})))')
 s=rep(s,'        self.hy.total_boundary_inflow = s.water_in','        self.hy.total_boundary_inflow = s.water_in\n        if self.surface is not None and s.surface_state is not None:\n            self.surface.restore(s.surface_state)\n        self.last_diagnostics = copy.deepcopy(s.diagnostics or {})')
 s=rep(s,'                if isinstance(e, DryRangeUnsupported):\n                    raise\n                self.restore(snap)','                self.restore(snap)\n                if isinstance(e, DryRangeUnsupported):\n                    raise')
 s=rep(s,'        yy, xx = np.where(foot)\n        cx, cy = g.xc[xx].mean(), g.yc[yy].mean()\n        return self.ground & (np.hypot(g.X - cx, g.Y - cy) <= radius_m)',
 '''        near = np.zeros_like(foot)
        for cable in self.cfg["cables"]:
            cx, cy = R.val(cable["position"]["x_m"]), R.val(cable["position"]["depth_m"])
            near |= np.hypot(g.X-cx, g.Y-cy) <= radius_m
        return self.ground & near''')
 a=s.index('        n = int(round((t_end - t_start) / dt_h))');b=s.index('        return rows, fields',a)
 s=s[:a]+'''        if dt_h <= 0 or t_end < t_start:
            raise ValueError("Positive dt_h and ordered times are required")
        assert abs(self.t_h-t_start)<1e-9, "state time does not match t_start"
        if record:
            rows.append(self.record())
        next_field = t_start + fields_every_h if fields_every_h else float("inf")
        events = sorted(t for t in getattr(I_fn, "events_h", ()) if t_start < t < t_end)
        while self.t_h < t_end-1e-10:
            boundary = next((t for t in events if t > self.t_h+1e-10), t_end)
            end = min(self.t_h+dt_h, t_end, boundary)
            start = self.t_h
            self.step(I_fn(0.5*(start+end)), end-start)
            if record:
                rows.extend(self.accepted_records)
                if stop_above is not None and max(r["T_conductor_max_C"] for r in self.accepted_records)>stop_above:
                    break
            if self.t_h >= next_field-1e-10:
                fields.append((self.t_h, self.th.T_field().copy(), self.hy.theta.copy()))
                next_field += fields_every_h
''' +s[b:]
 s=rep(s,'                d = None\n                for _ in range(n):','                d = None\n                accepted = []\n                diagnostics = []\n                for _ in range(n):')
 s=rep(s,'                    self._check_physical()\n                return d','                    self._check_physical()\n                    accepted.append(self.record())\n                    diagnostics.append(d)\n                self.accepted_records = accepted\n                self.last_diagnostics = {"coupled_substeps": n, "mass_residual": max((r.get("mass_residual", 0.) for r in diagnostics), default=0.),\n                                         "iters": sum(r.get("iters", 0) for r in diagnostics), "substeps": sum(r.get("substeps", 0) for r in diagnostics)}\n                return self.last_diagnostics')
 return s
edit('soilsens/src/physics/coupled.py',coupled)

def surface(s):
 s += '''
    def snapshot(self):
        return {k: getattr(self, k) for k in ("runoff_m", "infiltrated_m", "evaporated_m", "_last_t")}

    def restore(self, state):
        for key, value in state.items():
            setattr(self, key, value)
'''
 return s
edit('soilsens/src/physics/surface.py',surface)

def cross(s):
 # Default budget now permits actual convergence; explicit small counts still fail.
 s=rep(s,'include_history=False, picard=4, model=None','include_history=False, picard=40, model=None')
 s=rep(s,'        for _ in range(picard):\n            Tc = [float((Tn[ch["idx"]', '        done = False\n        for _ in range(picard):\n            Tc = [float((Tn[ch["idx"]')
 s=rep(s,'            if done:\n                break\n        Tc = [','            if done:\n                break\n        if not done:\n            raise RuntimeError(f"simulate: Picard iteration did not converge at t={t_new:g} h")\n        Tc = [')
 s=rep(s,'    for _ in range(picard):\n        Tc = [float((T[ch["idx"]','    done = False\n    for _ in range(picard):\n        Tc = [float((T[ch["idx"]')
 s=rep(s,'    return T, m\n','    if not done:\n        raise RuntimeError("steady_state: Picard iteration did not converge")\n    return T, m\n')
 # Objects must physically fit, not just have three voxels.
 at='    for hb in inst.get("heat_bodies", []):\n'
 idx=s.index(at,s.index('def build_model'))
 s=s[:idx]+'''    for i, (cab, (cx, cy)) in enumerate(zip(cfg["cables"], cable_pos)):
        rs = val(cfg["cable_types"][cab["cable_type"]]["layers"][-1]["r_outer_m"])
        if cx-rs < x0 or cx+rs > x1 or cy-rs < 0 or cy+rs > H:
            raise R.ConfigError(f"cable {cab['cable_id']} lies outside the domain")
        if cab.get("duct_ref"):
            duct = ducts[cab["duct_ref"]]
            distance = math.hypot(cx-val(duct["centre_x_m"]), cy-val(duct["centre_depth_m"]))
            if distance+rs > val(duct["inner_diameter_m"])/2+1e-10:
                raise R.ConfigError(f"cable {cab['cable_id']} does not fit inside its duct")
        for j in range(i):
            other = cfg["cables"][j]
            rr = val(cfg["cable_types"][other["cable_type"]]["layers"][-1]["r_outer_m"])
            if math.hypot(cx-cable_pos[j][0],cy-cable_pos[j][1]) < rs+rr-1e-10:
                raise R.ConfigError(f"cables {other['cable_id']} and {cab['cable_id']} overlap")
''' +s[idx:]
 s=rep(s,'        foot.append(m); region[m] = f"cable:{cab[\'cable_id\']}"','        if any(np.any(m & previous) for previous in foot):\n            raise R.ConfigError("Cable voxel footprints overlap; refine the grid")\n        foot.append(m); region[m] = f"cable:{cab[\'cable_id\']}"')
 return s
edit('proposal/code/07_local_ground_model/cross_section_thermal_solver.py',cross)
def install(s):
 s=rep(s,'        offs = [0.0] if arrangement == "trefoil_direct" else [-(circuit_spacing_m / 2 + r), circuit_spacing_m / 2 + r]',
 '        if circuit_spacing_m < 0:\n            raise UnsupportedInstallation("Clear circuit spacing cannot be negative")\n        offs = [0.0] if arrangement == "trefoil_direct" else [-(circuit_spacing_m / 2 + 2*r), circuit_spacing_m / 2 + 2*r]')
 at='    rs = float(R.val(ctype["layers"][-1]["r_outer_m"]))'
 idx=s.index(at)
 s=s[:idx]+'''    # Same stated concentric/radiation approximation, regenerated for this OD.
    diameter = 2*float(R.val(ctype["layers"][-1]["r_outer_m"]))
    inner = float(R.val(cfg["installation"]["ducts"][0]["inner_diameter_m"]))
    emissivity, mean_K, sigma = 0.9, 333.0, 5.67e-8
    eps_eff = 1/(1/emissivity + diameter/inner*(1/emissivity-1))
    conductance = 2*math.pi*0.026/math.log(inner/diameter) + 4*sigma*eps_eff*mean_K**3*math.pi*diameter
    k_air = math.log(inner/diameter)*conductance/(2*math.pi)
    cfg["materials"]["duct_air"]["conductivity"]["k_W_per_mK"] = MX.sn(k_air,"W/mK","derived",
        "Concentric conduction plus radiation at 333 K, eps 0.9, recomputed for selected cable OD; convection omitted")
''' +s[idx:]
 return s
edit('soilsens/src/physics/installation.py',install)
print('Applied result acceptance, nonlinear guards, state accounting and geometry corrections.')
