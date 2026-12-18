"""One-off patch: make the 2D solver's property update real (re-assemble K and C) and let thermal_step take an
enthalpy-consistent previous capacity and an extra source vector. Idempotent."""
from pathlib import Path

P = Path(__file__).resolve().parents[2] / "proposal" / "code" / "07_local_ground_model" / "cross_section_thermal_solver.py"
src = P.read_bytes().decode("utf-8")
crlf = "\r\n" in src
s = src.replace("\r\n", "\n")

if "def update_properties" in s:
    print("already patched"); raise SystemExit

old_start = s.index("    def update_k_from_theta(self")
old_end = s.index("    # ------------------------------------------------------------------ single time step")
new_block = '''    def update_properties(self, theta_field: "np.ndarray", dry_policy: str = "error") -> None:
        """Recompute conductivity k AND bulk heat capacity Cv of every ground cell from a new LOCAL moisture field,
        then RE-ASSEMBLE the conductance matrix and capacity vector (the previous implementation changed self.k only,
        so the stored matrix, and hence the temperature solve, never saw the change).

        theta_field : (Ny, Nx) volumetric moisture (m3/m3). Only backfill/native cells use it; cable footprints keep
                      their isothermal surface treatment; duct cells keep their constant properties.
        dry_policy  : "error" (default) -> a theta outside the measured conductivity curve or inside an unsampled gap
                      raises ValueError (never interpolated silently); other values are passed through unchanged
                      because the curve guard is a property of the material configuration.
        Background rule: pass only locally measured/evolved moisture, never the background profile.
        """
        g = self.g
        mats = self.cfg["materials"]
        new_k = self.k.copy()
        new_Cv = self.Cv.copy()
        cache = {}
        for i in range(g.Ny):
            for j in range(g.Nx):
                kind = str(self.region[i, j]).split(":")[0]
                if kind not in ("backfill", "native"):
                    continue
                m_ref = self.mat[i, j]
                th = round(float(theta_field[i, j]), 6)
                key = (m_ref, th)
                if key not in cache:
                    M = mats[m_ref]
                    need = (M.get("conductivity", {}).get("type") != "constant"
                            or M.get("heat_capacity", {}).get("type") != "constant_volumetric")
                    cache[key] = (R.conductivity(M, th), R.heat_capacity(M, th, T_CAP_REF)) if need else (new_k[i, j], new_Cv[i, j])
                new_k[i, j], new_Cv[i, j] = cache[key]
        new_k[self.cable_footprint_mask] = 1.0e3
        new_Cv[self.cable_footprint_mask] = 1.0
        self.k, self.Cv = new_k, new_Cv
        T_keep = self.T.copy() if hasattr(self, "T") else None
        T0_keep = self.T_initial.copy() if hasattr(self, "T_initial") else None
        _assemble(self)                      # rebuilds K, C, factorisation cache
        if T_keep is not None:
            self.T = T_keep
            self.T_initial = T0_keep

    def update_k_from_theta(self, theta_field: "np.ndarray") -> None:
        """Backward-compatible name. Now a real update (k and Cv, matrix re-assembled)."""
        self.update_properties(theta_field)

'''
s = s[:old_start] + new_block + s[old_end:]

s = s.replace('''        dt_s: "float | None" = None,
        picard: int = 4,
    ) -> "np.ndarray":''', '''        dt_s: "float | None" = None,
        picard: int = 4,
        C_prev: "np.ndarray | None" = None,
        S_extra: "np.ndarray | None" = None,
    ) -> "np.ndarray":''')
s = s.replace('''        picard : Picard iterations for temperature-dependent conductor loss.
''', '''        picard : Picard iterations for temperature-dependent conductor loss.
        C_prev : capacity vector that belongs to the OLD temperature (enthalpy form: (C_new T_new - C_prev T_old)/dt).
                 Defaults to the current capacity (valid only when moisture did not change during the step).
        S_extra: extra heat source per node (W per metre of cable route), e.g. liquid-borne enthalpy and latent heat
                 supplied by the moisture solver. Must be zero at fixed nodes.
''')
s = s.replace('''            S, _gen = _sources(self, Ic, Tc, 0.5 * (t_old + t_new))
            rhs = (self.C[free] / dt_s) * self.T[free] + S[free] + bnd[free] + fixed_rhs''', '''            S, _gen = _sources(self, Ic, Tc, 0.5 * (t_old + t_new))
            if S_extra is not None:
                S = S + S_extra
            Cold = self.C if C_prev is None else C_prev
            rhs = (Cold[free] / dt_s) * self.T[free] + S[free] + bnd[free] + fixed_rhs''')
out = s.replace("\n", "\r\n") if crlf else s
P.write_bytes(out.encode("utf-8"))
print("patched", P)
