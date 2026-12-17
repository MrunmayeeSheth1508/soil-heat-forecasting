# Physical corrections following the Stage 2 audit

The frozen comparison is commit `b6e31bc7dfba6a46e7b47704497cd4ce39f650f2`.
The corrections retain the finite-volume thermal/ground architecture. Existing
experimental results are preserved; numerical verification does not establish
experimental agreement or a certified rating.

## State and enthalpy reference

All balances are per metre of cable route. Pressure head is in metres of water;
depth `y` increases downward. The hydraulic variable `theta` is water-equivalent
liquid storage. In the positive-pressure branch it includes assumed compressible
storage and may exceed porosity. Physical pore air is always `max(phi-theta,0)`.
It is never negative. The corresponding extra liquid mass has liquid sensible
heat capacity, while conductivity is evaluated at saturation.

At equilibrium vapour density is the Kelvin/saturation-density approximation
already used by the project. Total water-equivalent storage is

```
m(theta,T) = theta + max(phi-theta,0)*rho_v(theta,T)/rho_w
```

The vapour term is zero when storage is disabled. Liquid water at 0 C is the
enthalpy reference. Liquid specific enthalpy is `cw*T`. Vapour specific enthalpy
is `hv0 + cv*T`, using the declared constant `cv=1850 J/(kg K)`. The existing
latent heat at 20 C, `L20=2.45e6 J/kg`, sets `hv0=L20+(cw-cv)*20`. Thus the
liquid-to-vapour enthalpy difference at 20 C is exactly the stated latent heat.
This is a reduced constant-specific-heat approximation, not a boiling model.

```
H_total = Cv_bulk(theta)*T + rho_w*(m-theta)*h_v(T)
Cv_bulk = rho_dry*cs(30 C) + rho_w*cw*theta
```

The 2D model retains V4's solid heat capacity evaluated at 30 C. A configured
constant capacity remains constant by its explicit material definition. The
radial model now integrates its piecewise temperature-dependent capacity as a
true local material enthalpy and uses secant capacities during nonlinear solves.

## Phase fluxes and interface assumption

```
q_l = -Kl grad(f(T)*psi-y)
q_v = -Kv grad(psi) - DvT grad(T)/rho_w
```

Liquid gravity is separate from the isothermal vapour pressure-gradient term.
The optional thermal-liquid approximation acts on liquid reference pressure
head. It is not claimed as a complete temperature-dependent hydraulic model.
Thermal vapour coefficients/temperature gradients remain lagged in each water
step. The Newton Jacobian differentiates both implicit phase conductivities.

Each phase has a harmonic series conductance across its two half cells. The
discretisation assigns phase conversion to the cells, with each phase flux
continuous across that face. Liquid and vapour face flows are then summed in
the water equation and used separately in the energy equation. This explicitly
resolves the formerly inconsistent flow partition. It is a declared discrete
interface choice, not proof that an unresolved, sharply heterogeneous front is
accurate on a coarse mesh. Comparisons with combined-coefficient averaging and
spatial convergence remain required for those fronts.

The material assumptions (retention smoothing, dry/wet extensions, conductivity
continuation, specific storage, tortuosity and enhancement) are not fitted to
experimental temperatures by these changes. The V4/primary data remain their
provenance. No added heat/contact/vapour multiplier is used.

## Conservative sequential update

1. At old temperature, solve total-water finite-volume transport. Retain the
   previous accepted temperature when total storage is evaluated across steps.
2. Transfer liquid `rho_w*cw*T_donor*q_l` and vapour `rho_w*h_v(T_donor)*q_v`
   enthalpy through the same faces, with equal and opposite cell contributions.
   Return their divergence minus the change in stored vapour enthalpy. Do not
   add the former nonconservative local `-(L+cw*T)*EV` source.
3. Reassemble conductivity and moisture-dependent capacity. Solve sensible
   heat with `(C_new*T_new-C_old*T_old)/dt`, electrical sources and the returned
   conservative water heat source. Recompute the cable footprint correction
   from current surrounding conductivity during each assembly.
4. With vapour storage enabled, solve a *local* phase-equilibrium reaction after
   heating. For each active cell, preserve the transported total mass and the
   sum of sensible plus stored vapour enthalpy. This changes liquid moisture
   and temperature together without any additional face flux. Update properties
   and retain the resulting temperature as the next hydraulic old state.

This is first-order operator splitting. The local reaction preserves both
states but does not make the spatial heat/water solve simultaneous. Timestep
and mesh convergence are distinct requirements. Phase equilibrium outside
hydraulic/thermal curve support is refused rather than clipped into an accepted
state. Iteration bounding is distinct from clipping final conserved mass.

Closed-domain checks include changing temperature, changing moisture capacity
and vapour energy storage. Diagnostics include global/local mass defects,
coupled total-energy defect, boundary/balancing energy and gross balancing
water exchange. Accepted energy residual must be below `max(1e-5 J/m,
1e-9*energy_scale)`; hydraulic residual acceptance includes global and local
physical-volume limits. These numerical tolerances are not experimental error
bars. The unfrozen/sub-boiling transport model checks active-ground temperatures
from 0 to 95 C; a numerical failure does not demonstrate physical runaway.

## Boundaries, state and forcing

Head callbacks may supply `temperature(y,t)`. Environmental callbacks do so
from the declared external profile. For user callbacks without temperature,
incoming water is explicitly assumed at receiving-cell temperature and flagged.
Liquid head factors are consistent on both sides of a uniform thermal-liquid
boundary. The reduced vapour boundary still does not model an atmosphere.

Surface exchange separates infiltration and evaporative water loss, including
their liquid/vapour enthalpy fluxes. Rain temperature is an explicit optional
input; absent it, local soil temperature is an assumption. Potential evaporation
remains declared, default zero. Saturated-K infiltration capacity, no ponding,
and no atmospheric radiation/wind energy closure remain limitations. Hour-ending
rain intervals are integrated without linear interpolation of interval totals.
Surface counters integrate the accepted hydraulic exchanges, and all counters
are restored on rollback and search replay.

Warm-up duration and zero-current proposals propagate through the assessment
adapter. A batch load shape must include actual times, amperes and interpolation;
the names `diurnal_500A` and `evening_peak_500A` alone have no authoritative
waveforms in the supplied repository and are refused. Existing shape comparison
rows are not silently reinterpreted. Exact horizon endpoints and declared load
events are integrated, and accepted internal substep peaks are retained.

## Result acceptance

All thermal entry points refuse exhausted nonlinear solves. The current search
requires a successfully solved feasible/hot bracket at both the search and
refined timesteps. Unresolved candidates can help locate a solvable interval but
never constitute thermal exceedance. Without a resolved bracket, the result
contains a labelled tested lower bound and no successful maximum current.
Refined infeasibility cannot return plain `ok`. The candidate is feasible at both timesteps; peak, margin and trajectory use the worst verified run, replayed after diagnostic probes.
Statuses beginning with `ok_` are not treated as completed verification.

## Remaining scientific questions

The Southwire AC-resistance discrepancy still needs its loss/bonding definition
resolved from primary manufacturer evidence. It has not been patched with a heat
multiplier. Balanced-background sources remain an explicit option: liquid-only
invariance under fixed forcing cannot demonstrate negligible physical transport.
Exact Darmstadt sensor coordinates, cable identity at the sheath sensor,
full initial spatial moisture/temperature and months of prehistory are not
supplied. Figure-derived depth/spacing interpretations require scenario bounds.
Passive cables and changing contact/shrinkage remain omitted. These limitations
must accompany source-traceable reconstruction comparisons.

A first observed moisture value at hour 0 is not an observation at hour -96. The reconstruction runner explicitly distinguishes water evolved through the assumed prehistory from a thermal-only warm-up that preserves observed issue-time liquid moisture. Neither reconstructs months of unobserved history.

Event-aligned standalone runs also require round-off-safe forcing knots and LU reuse. Knots within 36 microseconds are treated as coincident (both horizon endpoints are preserved). Tiny timesteps use exact cache keys. Ordinary nearby timesteps may share an LU preconditioner, but residual refinement uses the actual duration and falls back to a fresh exact factorisation. Both standalone and coupled thermal steps accept only local energy residuals within tolerance. The first supplementary pass that exposed the old cache collision is explicitly invalidated and excluded from reported experimental evidence.


## Mechanism-investigation transaction follow-up

The late coarse Cass footprint guard exposed a nonretryable exception cleanup gap after water advancement. It was documented in `results/darmstadt/resumed_20261217/TRANSACTION_GUARD_ISSUE.md` before correction; ConfigError and cancellation regressions failed first. The current implementation contract `all_exits_restore_v2` restores then rethrows all other exits. Physical formulation, successful arithmetic and conservation tolerances are unchanged. The expanded complete suite passes 151 tests, and full field replays preserve accepted trajectories. The original failed final state is explicitly inadmissible and preserved, with a separate corrected rollback replay. Earlier test counts and defect dispositions above describe their original checkpoints.
