# SoilSens physical solver audit — Stage 2

17 December 2026 · reviewed commit `b6e31bc7dfba6a46e7b47704497cd4ce39f650f2` · findings recorded before corrections

The conduction foundation is useful and has meaningful analytical verification. The coupled heat–water implementation and the acceptance of calculated current limits have confirmed defects. In particular, internal vapour redistribution can remove energy from a closed domain, temperature-dependent vapour storage is not conserved across the sequential steps, and the current search can return `ok` without a resolved thermal upper bracket or after failing its refined-temperature constraint. These findings prevent treating a successful run or passing test suite as sufficient evidence of a verified coupled assessment.

No project source, experimental data, calibration parameter or saved project result was changed. The new scripts and outputs belong to this audit workspace. This document records equations, evidence, affected paths and proposed acceptance criteria; it does not implement Stage 3 corrections or recalibrate Darmstadt.

## 1. Scope, sources and evidence strength

The review uses the three-folder reconciliation and complete V4 reading from [Stage 1](Stage_1_Project_Understanding.md), then traces the current physical code independently of forecasting performance. Local HEAD and GitHub `main` both remain at the reviewed commit. The frozen `ampacity` and `soil_review_package` copies provide historical source context; they are not independent validation of the December hydraulic implementation. The exact V4 continuation implementation was not found among those sources.

The governing references are V4 §§16.1–16.8 and its experimental/evidence chapters; the original Darmstadt workbook and Verschaffel-Drefke et al. paper, especially geometry and electrical-loss Tables 1–3; the Southwire SPEC 46319 Table 2 supplied locally; utility geometry documents; and the existing thermal/hydraulic verification tests. The independently checked [Liu et al. thermo-hydraulic paper](https://www.mdpi.com/1996-1073/15/23/8897) supports the distinction between liquid Darcy transport and vapour-density diffusion. The [HYDRUS technical manual](https://www.pc-progress.com/downloads/Pgm_Hydrus3D5/HYDRUS_Technical_Manual_1D_V5.pdf), §§2.1.2 and 4.1.2, provides a comparison for total-water storage and heat carried by both phases. The [openRE paper](https://gmd.copernicus.org/articles/16/659/2023/) provides a comparison for Richards mass accounting and numerical solution. These comparisons do not make SoilSens a HYDRUS implementation.

Twenty-two controlled diagnostic groups were executed. They include direct balance checks, finite differences, manufactured states, geometry checks, convergence sweeps and explicitly labelled fault injection. Search fault injection demonstrates acceptance-logic defects; it does not claim that a particular saved field run reached the manufactured failure. Sharp temperature contrasts used in conservation checks isolate mechanisms and are not Darmstadt fits.

Evidence classifications used below:

| Classification | Meaning |
|---|---|
| Confirmed defect | A code inconsistency or failed mathematical contract with a reproducible diagnostic or direct implementation evidence. |
| Confirmed modelling/interpretation limitation | The code implements the stated approximation, but an inference or a broader applicability claim needs qualification. |
| Unresolved physical choice | Competing closures or source interpretations need resolution; the diagnostic alone does not establish which is correct. |
| Verification gap | Required assurance is absent or narrower than the claimed use; this is not itself proof that every computed value is wrong. |

Priorities: **P0** blocks reporting a verified successful current limit; **P1** must be resolved or explicitly bounded before coupled experimental or engineering conclusions; **P2** requires correction, documentation or targeted sensitivity within its affected scope. Priority expresses consequence and dependency, not a quantified error in every experiment. The [issue register](Stage_2_Issue_Register.csv) makes these classifications explicit.

## 2. Equations actually represented

### 2.1 Units and state

The cross-section is per metre of cable route. Ground-cell area is therefore volume per route length, in m³/m. Cell capacity is J/(m K); face thermal conductance is W/(m K); electrical and transported heat sources are W/m. Hydraulic face flows are m³/(s m), and vapour mass transport is kg/(s m). Pressure head is metres of water. Spatial `y` is depth positive downward; elevation is `z_up = -y`. Temperatures are stored in °C and converted to kelvin for vapour relations.

This unit convention is internally sensible. The main failures concern the state and flux terms being combined, rather than a general metres-versus-centimetres error in the current solver.

### 2.2 Electrical source and thermal equations

For each cable, the implemented conductor loss is

\[
q_c=I_c^2 R_{dc,ref}[1+\alpha_R(T_c-T_{ref})](1+Y),\qquad I_c=I\,s_c.
\]

`Y` is a prescribed constant skin/proximity multiplier, not an electromagnetic solution that updates with circuit layout. `T_c` is the area-weighted mean of conductor cells. The reported maximum is the maximum of those cable means, not the hottest point inside a conductor.

The radial solver solves finite-volume heat conduction with exact logarithmic half-shell resistances, prescribed local moisture, backward Euler in time and Picard iteration for electrical resistance. Its actual storage increment is `C(T_old, regional_mean) × (T_new − T_old)`, rather than the difference of a material enthalpy state when capacity depends on temperature.

The 2D ground operator uses Cartesian finite volumes. For neighbouring ground cells,

\[
G_{ij}=\frac{A_f}{d_i/k_i+d_j/k_j},\qquad Q_{i\leftarrow j}=G_{ij}(T_j-T_i),
\]

where the distances are cell-centre to face distances. The code's `2A/(dx_i/k_i+dx_j/k_j)` is equivalent. Each cable has a radial chain connected to a nearly massless, highly conductive Cartesian footprint. Three cells represent the conductor and three each specified cable layer. Internal resistances are logarithmic; chain storage uses gross geometric annular areas.

For the coupled thermal step, the assembled equation is

\[
\frac{C_i^{n+1}T_i^{n+1}-C_i^nT_i^n}{\Delta t}
=\sum_jG_{ij}^{n+1}(T_j^{n+1}-T_i^{n+1})+S_{electric,i}+S_{water,i}+S_{boundary,i}.
\]

Using old and new capacities is the right structure for moisture-dependent sensible storage with fixed solid specific heat. The 2D approximation evaluates solid heat capacity at **30°C**, consistent with the reduced V4 approximation. It does not implement the full temperature-dependent enthalpy relation of the radial material function.

### 2.3 Constitutive relations

Porous bulk capacity is `rho_dry × c_s + theta × rho_w × c_w`; it correctly uses bulk dry density rather than multiplying grain density by solid specific heat. The water constants are 1000 kg/m³ and 4182 J/(kg K). Conductivity is either constant, a measured moisture curve or the declared Johansen approximation. The latter combines dry and saturated conductivities through a Kersten factor and a quartz proxy; it is not a measured native-soil property.

Measured thermal curves are converted from volumetric percent to fraction. The active loader rounds moisture coordinates to 0.005 m³/m and groups values, retains a dry endpoint, and applies gap/range guards. Thus the solver uses a processed curve, not every original point/branch. Coupled property tables further tabulate these relations on 1,500 moisture points from 0.0005 to 0.6, rejecting invalid intervals. This is defensible only as a declared processing approximation with the original observations retained separately.

Hydraulic retention uses a monotone envelope in log suction, wet/dry extensions, a minimum-slope isotonic adjustment and monotone cubic interpolation. `psi_of(theta)` numerically polishes the inverse. Hydraulic conductivity is interpolated in log units within measured support; outside it, an endpoint-anchored van Genuchten–Mualem continuation is used. Residual moisture, saturation approach, minimum slope, conductivity floor, tortuosity, thermal enhancement and positive-pressure storage remain assumptions. Retention does not independently identify hydraulic conductivity.

### 2.4 Water and vapour equations

The intended reduced V4 liquid flux is

\[
\mathbf q_l=-K_l\nabla(\psi-y).
\]

With the optional thermal-liquid effect, the code substitutes `f(T) psi`, where `f` is a surface-tension ratio. Vapour uses Kelvin relative humidity

\[
h=\exp\!\left(\frac{g\psi}{R_vT_K}\right),\quad
\rho_v=h\rho_{vs}(T),\quad
K_v=\frac{D_a\rho_vg}{\rho_wR_vT_K}.
\]

Its thermal coefficient is `beta × D_a × [rho_vs × dh/dT + h × d(rho_vs)/dT]`, with assumed tortuosity 0.66 and thermal enhancement `beta = 4`. Thermal vapour flux is evaluated explicitly from the old temperature and moisture; the pressure-driven component is implicit.

The actual internal face water flow combines the two conductivities:

\[
Q_{a\leftarrow b}=G(K_l+K_v)
[f_b\psi_b-f_a\psi_a-(y_b-y_a)]+Q_{v,T}.
\]

This applies the liquid gravity and optional thermal-liquid operator to the combined conductivity. It is not simply a separate Darcy liquid flux plus a separate Fickian vapour flux.

When vapour storage is enabled, the water state used inside one fixed-temperature solve is

\[
m(\psi,T)=\theta+(\phi-\theta)\rho_v(\theta,T)/\rho_w.
\]

The nonlinear residual uses `(m_new − m_old) V / dt − inflows − balance`. However, both old and new masses are evaluated at the **passed current water-step temperature**, which is the old thermal field. The later thermal temperature change is not carried into a conserved water state for the next step.

Liquid enthalpy is transported through internal faces with an upwind donor temperature. Phase change is inferred from the liquid balance:

\[
EV_i=\rho_w[Q_{l,in,i}+B_i-V_i\Delta\theta_i/\Delta t],\quad
S_{phase,i}=-(L_v+c_wT_i)EV_i.
\]

`EV` is kg/(s m) for a cell. There is no matching conservative vapour sensible-enthalpy face flux. V4 instead specifies a sensible-energy state balanced by liquid and vapour **face enthalpy transport**, with a declared vapour heat capacity. The implementation therefore does not fulfil that energy contract.

### 2.5 Component coverage and limits

| Component | Implementation and existing evidence | Applicability / issue |
|---|---|---|
| Conductor heating | Temperature-dependent DC resistance, constant `Y`, volume-weighted conductor source; analytical thermal tests. | Electrical constants and loss allocation need source reconciliation; F15. |
| Screen/sheath/dielectric/armour | Radial path supports prescribed screen factor and dielectric heat; 2D `_sources` refuses nonzero screen/dielectric inputs; no armour model. | Refusal is preferable to silent omission, but reference scenarios set zero by assumption. Radial screen lookup expects a `screen...` region while SW350 uses `shield_layer`. |
| Cable internal layers | Logarithmic series conductance and geometric heat capacity. | Perfect interfaces; no evolving contact/gaps; approximate strand and shield representation. |
| Radial conduction | Conservative shell operator; analytic resistance, line-source, interface, mesh and timestep tests. | Single cable/circular equivalent surroundings; no local drying; F17–F18. |
| Shared 2D conduction | Symmetric harmonic ground fluxes and radial chains; image source, mutual heating and layered/duct limiting tests. | Voxel geometry and footprint corrections; F09–F10, F14, F22. |
| Thermal storage | Bulk porous capacity; coupled old/new capacity state. | Fixed 30°C solid capacity in 2D; radial enthalpy/report issues F17. |
| Duct interior and wall | Effective air conduction plus linearised radiation, or configured fill; wall painted into Cartesian grid. | No resolved buoyant air flow, eccentric contact or temperature-updated radiation; F16, F22. |
| Material interfaces | Harmonic conduction and pressure-head based water transport; impermeable cables/ducts. | Perfect hydraulic/thermal contact; no shrinkage/contact evolution; phase allocation unresolved F05. |
| Liquid water/gravity | Mixed-form nonlinear implicit finite volume; hydrostatic and heterogeneous-pressure tests. | Correct liquid gravity sign for depth coordinates; balanced-background interpretation F08. |
| Vapour and phase energy | Kelvin density, isothermal conductivity and explicit thermal flux; direction/sign tests. | Conservation and phase-operator defects F01–F04; no passing full closed coupled-energy test. |
| Thermal-liquid cross-effect | Optional surface-tension scaling of pressure head. | Reduced approximation; boundary inconsistency F06; viscosity/density effects not comprehensively implemented. |
| Surface | Capacity-limited infiltration, runoff and moisture-limited declared potential evaporation. | Simplified water exchange, no surface energy balance; F11, F20. |
| Initial/external states | Forecast/measured background used for initial fields and boundary conditions; no interior overwrite. | Native hydraulic proxy, extrapolation below sensors, warm-up assumptions; F24–F25. |
| Nonlinear stepping/search | Hydraulic Newton/backtracking/substeps, guarded thermal API, coupled rollback and horizon search. | Divergent standalone path, incomplete rollback, weak acceptance/status contracts; F07, F09, F11–F13, F18, F26. |

The historical `local_moisture_transport.py` explicit prototype is not the current hydraulic integrator, although its curve-loading helpers remain in use. The original one-dimensional soil/forecast diffusion solvers solve a different problem and do not validate this coupled cable model. Their established analytic verification is retained; no architectural replacement is proposed.

## 3. Findings requiring attention

### F01 · P1 · Closed vapour redistribution creates a net energy sink — confirmed defect

**Where:** `hydro.py:535–573`, `coupled.py:231–244` ([hydraulic source][hydro], [coupling][coupled]). **Diagnostics:** D02 and D17.

Internal liquid enthalpy face contributions cancel in the domain sum. The local phase term does not: even when total evaporation equals total condensation, `sum(T_i EV_i)` need not vanish. A local `−(L_v+c_w T) EV` term cannot replace the divergence of vapour enthalpy flux without the remaining transport terms. The implementation also uses liquid `c_w` here, rather than the declared vapour heat-capacity face transport of V4.

In the closed two-cell case at 80°C/20°C, with vapour storage disabled, total liquid change is about `6.66e−17 kg/m` but the returned heat source sums to **−0.613565 W/m**, or **−36.8139 J/m in 60 s**. This is an internal source, not boundary heat loss.

An end-to-end closed, adiabatic, unforced coupled case with moisture-dependent capacity loses **3272.45, 3139.69 and 3066.45 J/m** over the same 60 s using 60, 30 and 15 s steps. Its liquid-water changes remain approximately round-off/small solver error. Refining time does not remove the structural energy sink. The absolute values belong to this manufactured temperature field; they are not an estimated error in the Darmstadt MAE.

**Required resolution:** choose one thermodynamic reference/state consistently; derive conservative liquid and vapour face enthalpy fluxes and phase storage from it. Require local and whole-domain energy closure, including changing moisture capacity, before experimental tuning.

### F02 · P1 · Vapour storage loses its temperature history — confirmed defect

**Where:** `hydro.py:327–335, 477–484`; `coupled.py:235–243`. **Diagnostic:** D01.

The model recomputes `m_old` from old liquid/head but the next water solve's temperature. Thus the temperature-induced change in stored vapour between thermal steps disappears from the water balance. In a sealed uniform cell, changing the temperature from 20°C to 80°C leaves liquid moisture unchanged and reports zero mass residual, while the full declared water state increases by **3.69236e−8 m³/m** in a 0.0004 m³/m cell — **3.69236e−5 kg/m**, about 0.154% of its initial total water.

This is not repaired by making each fixed-temperature hydraulic solve conservative. The conserved state must span the thermal update too. `total_water_m3_per_m()` currently sums only liquid water, so the named total-water test cannot detect it.

**Required resolution:** carry previous total mass or previous temperature explicitly, or solve the temperature/storage coupling consistently. Check sealed uniform heating with liquid plus vapour mass and associated energy storage.

### F03 · P1 · Positive-pressure water storage becomes negative pore-air volume — confirmed defect

**Where:** `hydro.py:123–131, 214–235, 332–335`; `coupled.py:157–158`. **Diagnostic:** D19.

The positive-pressure branch adds assumed specific storage to the variable named liquid volumetric moisture. That can be a legitimate compressible *water-equivalent storage variable*, but it is then reused as geometric pore occupancy. For sand at 20 m head, the variable is **0.392801** with porosity **0.391**. `(phi − theta)` is **−0.001801**, giving negative vapour mass. Air diffusivity separately clamps its air fraction to zero and thermal properties clamp moisture to porosity. These parts therefore describe different saturated states.

**Required resolution:** separate compressible water storage from physical liquid saturation/pore-air volume. Establish wet/saturated boundary tests and account for any compressibility assumptions in mass and energy. This affects saturated/infiltration cases; it is not evidence that every dry Darmstadt cell enters the branch.

### F04 · P2 · Vapour inherits liquid gravity and thermal-liquid scaling — confirmed equation inconsistency

**Where:** `hydro.py:218–223, 429–448, 535–544`. **Diagnostic:** D03.

The coefficient is explicitly derived/documented as acting on matric pressure-head gradients, but the solver applies `G(K_l+K_v)` to `f psi − y`. With equal temperature and equal head in two vertical cells, the declared Fick/Kelvin density-gradient component is zero; the combined operator assigns a vapour gravity component of **−1.34278e−16 m³/(s m)** in the diagnostic. It also scales the vapour head term by the optional liquid surface-tension factor.

The gravity-only value is tiny in this example. This is an equation-consistency finding, not a proposed explanation for a 21°C sand error. A different vapour gravitational/chemical-potential closure would need an explicit derivation, rather than inheriting the Darcy term by adding conductivities. HYDRUS §2.1.2 distinguishes gravitational liquid flow; its separate heat-chapter vapour equation should not be copied without reconciling conventions.

**Required resolution:** derive phase fluxes and gravitational terms explicitly from the adopted closure, then test uniform-density and hydrostatic limiting states appropriate to that closure.

### F05 · P2 · Combined face conductance and phase allocation need a derivation — unresolved physical choice

**Where:** `hydro.py:341–347, 429–448, 535–547`. **Diagnostic:** D04.

The water equation uses `G(K_l+K_v)`. The heat calculation subsequently partitions that flow using `G(K_l)/(G(K_l)+G(K_v))`. In heterogeneous wet/dry cells, `G(K_l+K_v)` is not `G(K_l)+G(K_v)`. A manufactured opposite-permeability pair gives a ratio about 250,000; a broad scan of actual sand constitutive states at 50°C finds a maximum about 622.

**Those ratios do not prove the total conductance is wrong.** Harmonic averaging of a combined coefficient can represent a locally equilibrated total-water equation; separately harmonic phase conductances imply a different half-cell phase-transfer treatment. What is missing is a consistent derivation linking the selected total-water face flow, the reported liquid fraction and the phase enthalpy budget. Simply replacing one average with the other would be an unjustified fix.

**Required resolution:** state the interface equilibrium/phase-conversion assumptions, derive the face phase fluxes, and verify a discontinuous-coefficient problem against an independent fine-grid/reference solution. Keep this unresolved item separate from confirmed F01.

### F06 · P1 · Thermal-liquid head boundaries fail uniform equilibrium — confirmed optional-path defect

**Where:** `hydro.py:350–375, 458–467, 550–554`. **Diagnostic:** D05.

The internal head is multiplied by `f(T)` but the supplied boundary head is multiplied by 1. At uniform 60°C and the same reference pressure head inside and outside, with gravity off, an equilibrium cell instead has **−1.99821e−8 m³/(s m)** boundary flow, equivalent to **−3.59678 mm/h** over the tested face. Default `thermal_liquid=False` avoids this path.

**Required resolution:** define whether external heads are reference-temperature or actual-temperature heads, transform both sides consistently and expose required boundary temperature. Verify zero flow for uniform head/temperature before using the option.

### F07 · P2 · The vapour-enabled Newton Jacobian is approximate — confirmed numerical limitation

**Where:** `hydro.py:425–467`. **Diagnostic:** D06.

The residual includes `K_l + K_v`; its coefficient derivative includes only `dK_l/dtheta × dtheta/dpsi`. A finite-difference comparison gives relative Frobenius error **2.95e−11** without vapour and **3.78e−4** with vapour for the audited pair. Boundary coefficient derivatives have the same omission. Constitutive clipping also needs derivative-consistency checks at support boundaries.

An approximate Jacobian is not inherently invalid if the residual is reliably converged. It does contradict an unqualified exact-Jacobian interpretation and can hurt robustness where vapour dominates. The existing `dK` tests check only the constitutive liquid derivative.

**Required resolution:** either include the complete derivative or explicitly use an approximate-Newton method with residual-based acceptance; add whole-residual directional derivative tests across dry/wet and boundary cases.

### F08 · P1 · Balanced background can freeze liquid redistribution by construction — confirmed interpretation limitation

**Where:** `hydro.py:577–593`; default `CoupledModel(... balanced=True)`; MF_III `run_one` ([MF_III source][mf3]). **Diagnostic:** D07.

`set_balance` constructs a fixed spatial water source/sink field that makes the initial hydraulic residual exactly zero. In a liquid-only, closed, temperature-independent hydraulic model, changing temperature alone does not change that equation. The initial moisture can therefore remain exactly fixed for every cable current.

The diagnostic changes temperature while the balanced liquid result has **zero** maximum moisture change. Without balancing, the same initial state changes by **0.0374855 m³/m** in one hour. The balancing field has approximately zero net source but a **gross absolute exchange of 0.000989517 m³/(m day)**. Reporting only its net hides the local artificial exchange. It also introduces local sensible-energy supply/removal by construction.

This is a deliberate background-maintenance device, not an implementation accident. However, equality of liquid-only and thermal-only trajectories under these conditions does **not** establish that physical liquid transport is negligible. The current MF_III liquid-only default has exactly the conditions making that inference unsafe.

**Required resolution:** retain the option as a labelled assumption, report gross/local as well as net forcing, compare balanced/unbalanced cases, and distinguish equilibrium initialisation from a maintained distributed source. Do not tune it silently to improve drying.

### F09 · P1 · Standalone 2D solves can return unconverged temperatures — confirmed defect

**Where:** `cross_section_thermal_solver.py:610–709` versus guarded `Model.thermal_step:175–266` ([2D source][cross]). **Diagnostic:** D08.

The standalone transient path uses a fixed Picard count, default four, and returns without requiring convergence. Its steady-state helper likewise lacks a final nonconvergence failure. The newer step API correctly raises. Historical reconstruction paths still call the standalone implementation, so these contracts differ in active research code.

At 800 A in a controlled temperature-dependent-resistance case, one Picard iteration returns **119.178°C**, while 40 iterations give **197.279°C**; the one-iteration energy residual is **268,695 J/m**. The default four-iteration answer is **6.144°C lower** than the converged reference. The guarded API refuses the one-iteration solve. This deliberately demanding case demonstrates the missing guard; it does not measure the error of all existing reconstruction rows.

**Required resolution:** enforce a common convergence contract for all thermal entry points, expose residuals and iteration counts, and refuse unresolved steady/transient solutions. Preserve old outputs with their implementation provenance.

### F10 · P1 · Footprint correction stays tied to initial surrounding conductivity — confirmed defect

**Where:** `cross_section_thermal_solver.py:429–440`; `coupled.py:149–169`. **Diagnostic:** D09.

The correction `log(r_eff/r_s)/(2 pi k_ring)` is computed only while building cable chains. Moisture/property updates reassemble ground conductances but do not update this chain-to-footprint resistance. In the diagnostic, drying changes the correction implied by the same formula from stored **−0.00283594** to **−0.00546479 K m/W**, yet `G_surf` stays **12.7684 W/(m K)**.

The sign can legitimately be negative when a voxel footprint is smaller than the physical cable; that alone is not a defect. The problem is stale dependence on `k_ring`, compounded by an empirical ring-average correction in heterogeneous material. The module-level switch is also mutable global state: constructing one model changes the default for subsequent standalone builds in that process.

**Required resolution:** update derived interface terms consistently with local material state, or derive a state-independent geometric alternative and justify it. Verify mesh refinement with drying and more than one cable, not only fixed-conductivity bookkeeping.

### F11 · P2 · Rejected/replayed steps contaminate surface accounting — confirmed defect

**Where:** `coupled.py:74–81, 194–224, 238–243`; `surface.py:40–46` ([surface source][surface]). **Diagnostic:** D10.

Snapshots preserve temperature, liquid/head, time and hydraulic boundary inflow, but not `SurfaceWater` cumulative infiltration/runoff/evaporation. Accounting occurs before the thermal solve. Forcing one thermal failure followed by two accepted half-steps advances one hour but records **2e−6 m** infiltration instead of **1e−6 m**. Replaying current-search candidates can accumulate surface counters across multiple trajectories as well.

There are additional state-contract gaps: `DryRangeUnsupported` is re-raised before restoring the pre-step state, and `step` returns only the last coupled substep's diagnostic rather than an aggregate of the accepted outer step. Surface evaporation accounting reevaluates moisture after the hydraulic step, so it need not exactly reproduce fluxes used across hydraulic substeps.

**Required resolution:** snapshot/restore all mutable accounting and physical state; integrate accepted fluxes rather than reevaluating them; return accepted-step aggregates. Use transactional failure tests at the water, property and thermal stages.

### F12 · P0 · A numerical failure can become the reported thermal upper bracket — confirmed defect

**Where:** `coupled.py:338–383, 397–409`. **Diagnostic:** D11, explicit search fault injection.

A failed candidate is recorded but treated as the high side of the bisection. The result may retain plain `status="ok"` even when no successfully solved current above the candidate exceeds the thermal limit. That is a numerical feasibility frontier, not a demonstrated maximum thermal current.

For a manufactured monotone response `T_peak = 20 + 0.001 I²`, limit 90°C, with numerical failures imposed above 100 A, the known physical limit is **264.575 A**. The search reports **`ok`, 99.9023 A**, peak **29.9805°C**, with its +1 probe unresolved and `plus_1_exceeds=False`. A feasible tested current may be retained as a lower bound, but it cannot be labelled a resolved maximum.

**Required resolution:** maintain separate feasible, proven-hot and unresolved sets. Require a successfully resolved thermal bracket for a verified maximum, or return an explicit lower-bound/unresolved status and suppress verified-rating language. An error list alone is insufficient.

### F13 · P0 · Failed refined constraint can still return plain `ok` — confirmed defect

**Where:** `coupled.py:391–408`. **Diagnostic:** D12, explicit search fault injection.

The refined-step shrinking loop stops after six attempts. If the refined peak still exceeds the limit, `satisfies_limit_refined` becomes false but status remains `ok`. In the diagnostic, the returned current is **43.0793 A**, coarse peak **21.8558°C**, refined peak **101.8558°C** for a **90°C** limit, and status is still **`ok`**. Even the reported positive coarse margin is misleading as an acceptance summary.

**Required resolution:** make refined feasibility a mandatory acceptance condition and return the verified trajectory/margin. If refinement remains unresolved or infeasible, return that explicit status with no certified maximum. Verify both the rejection path and the successful path.

### F14 · P1 · Clear spacing is misinterpreted and overlapping cables are accepted — confirmed defects

**Where:** `installation.py:114–121`; `cross_section_thermal_solver.py:321–331, 371–378` ([installation source][installation]). **Diagnostics:** D13, D20.

For two trefoils, offsets are `±(requested_spacing/2 + r)`. Since the trefoil extends another radius to each side and each cable has its own radius, the implemented nearest clear distance is `requested_spacing − 2r`. A declared **0.20 m clear gap becomes 0.165913 m** with the reference cable.

A zero declared gap, which should permit touching rather than interpenetrating groups, produces two coincident cable footprints sharing **13 Cartesian cells**; both installation and thermal builders accept them. Independent radial chains then share the same footprint cells. More general fit-in-domain, cable/duct containment and overlap checks are incomplete.

**Required resolution:** define spacing geometrically, calculate actual clear distances and validate every constructed object before discretisation. Add exact touching, just-separated, overlapping and out-of-domain cases.

### F15 · P1 · Reference electrical heating is not reconciled to the supplied cable AC resistance — unresolved physical source choice

**Where:** `make_examples.py:54–66`, catalogue conversion and `radial_thermal_solver.py:250–254` ([example sources][examples]). **Diagnostic:** D15.

Southwire Table 2 gives 350 kcmil DC resistance **0.031 ohm/1000 ft at 25°C** and AC resistance **0.043 ohm/1000 ft at 90°C**, approximately **0.10171** and **0.14108 ohm/km**. The implemented DC temperature correction plus `Y=0.0074` gives **0.128637 ohm/km at 90°C**, **8.82% lower** than the tabulated AC value. At 500 A this is **32.1592 versus 35.2700 W/m**.

The arithmetic discrepancy is confirmed. It is not enough evidence to multiply heat by 1.0967: the applicable catalogue AC-loss definition, frequency, shielding/bonding and selected installation need reconciliation. The copper coefficient's temperature reference and layout dependence of `Y` should also be explicit. General catalogue-size sweeps inherit reference assumptions.

For Darmstadt, zero dielectric/screen heating is much better justified: the paper states operation below 20 V with open screens and single-phase induction. Table 3 quantifies the difference from service conditions. These experimental conditions must not be replaced with normal-service sheath losses merely to raise predicted temperatures. Conversely, normal-voltage utility scenarios need their own loss justification. Armour is unsupported rather than an available fitted source.

### F16 · P2 · Duct air equivalent is frozen across temperatures and cable sizes — confirmed modelling/implementation limitation

**Where:** `make_examples.py:38–45, 79–80`; `installation.py:58–75`. **Diagnostic:** D21.

The reference air conductivity reproduces concentric conduction plus linearised radiation at 333 K, with emissivity 0.9 and no convection. Selecting another cable replaces cable radii but carries over the same **0.1605 W/(m K)** air equivalent, although its defining radiation/annulus formula depends on cable diameter. The tested 2 AWG and 1000 kcmil alternatives differ from their own recomputed formula by about **4.19%** and **3.79%** respectively. The 250 kcmil example differs by 0.48%.

This is separate from the broader approximation: the cable is concentric, radiation is linearised at one temperature, and natural convection/contact are omitted. These omissions may be acceptable for a declared scenario but do not establish actual duct performance.

**Required resolution:** regenerate equivalent properties when geometry changes; bound the operating-temperature approximation; compare against annular analytic limits and source-supported duct contact/convection assumptions. Do not infer those properties by unconstrained MAE fitting.

### F17 · P2 · Radial energy diagnostics mix intervals; temperature-dependent storage is approximate — confirmed defects/limitation

**Where:** `radial_thermal_solver.py:321–340, 365–413`. **Diagnostic:** D14.

The reported `enthalpy_check` compares an initial-history-to-final material enthalpy against storage accumulated only in the assessment window. It also includes the last warm-up step ending at issue time in that window. It integrates a regional mean temperature rather than summing local enthalpy states.

With **constant** capacity and a 24-hour history followed by one assessment hour, fractional differences are **92.4–99.7%** across regions. These cannot be interpreted as temperature-dependent-capacity error. At the issue-time row, assessment storage already includes about **5400 J/m**.

Separately, the radial equation uses old regional-mean capacity. Its small algebraic `C ΔT` balance verifies the discrete equation, but does not establish closure of `sum V integral(Cv(T)dT)` for temperature-dependent material. The code acknowledges that approximation; V4 requests the enthalpy check precisely to distinguish it.

**Required resolution:** align all initial/final states and reporting windows first; compute cellwise material enthalpy; quantify or correct the lagged-capacity approximation with a variable-capacity reference case.

### F18 · P1 · Time coverage and peak sampling do not fulfil a general whole-horizon contract — confirmed defect / verification gap

**Where:** radial `simulate:327`; `coupled.py:273–286, 298–302`. **Diagnostic:** D16.

`CoupledModel.run` rounds the step count; the radial solver uses a fixed `arange`. A requested 0–1 h coupled run with 0.3 h steps ends at **0.9 h**. A radial case requesting a 1 h future endpoint ends at **0.833333 h** with 1100 s steps. Depending on rounding, the coupled run can overshoot instead. Defaults 72 h/1 h and 72 h/0.25 h are divisible, so this is not a claim that all saved default horizons are truncated.

Loads are sampled once at the outer midpoint and held during retries. Load discontinuities are not generally used as step boundaries. Records used for peak detection omit accepted internal coupled substep peaks, and the +1 search probe uses the coarse step. A quarter-hour rerun improves checking but does not prove convergence of every transient peak or a narrow load pulse. Multiplier search also reuses `tol_A=0.5` as a dimensionless multiplier tolerance and probes +1 multiplier rather than +1 A.

**Required resolution:** take an exact final partial step; split at forcing events; retain peak values over accepted internal steps; give multiplier search its own units/tolerances. Establish a numerical peak/current uncertainty, rather than relying solely on completion.

### F19 · P2 · Near-cable moisture diagnostic is centred on the whole group — confirmed diagnostic limitation

**Where:** `coupled.py:251–271`. **Diagnostic:** D22.

`near_cable_mask` creates a 0.12 m circle about the mean footprint coordinates of **all** cables. For two separated trefoils this selects the space between groups and misses much of their actual surroundings. In the tested 0.30 m arrangement it selects **189 ground cells**, while the union of 0.12 m circles around the actual axes selects **767**; only **138** overlap. Volumes are **0.04420 versus 0.10760 m³/m**.

This does not alter the thermal solution, but it changes the meaning of reported drying. The explicit Darmstadt moisture probe is another separate mask and needs an experimental coordinate audit; it should not be equated with either spatial mean.

**Required resolution:** name diagnostics by their actual geometry, support per-cable/union masks and sample experimental sensor support separately. Preserve historical diagnostic definitions in old results.

### F20 · P1 · Open water boundaries and surface exchange lack a consistent heat boundary — confirmed scope limitation

**Where:** `hydro.py:550–560`; `surface.py`; `environment.py:123–147` ([environment][environment]).

Head-boundary inflow uses the receiving cell temperature for incoming liquid sensible heat; there is no independent incoming-water temperature. Surface rain/evaporation is passed as net liquid flux. Potential surface evaporation therefore removes water without the corresponding latent heat boundary term. Although the surface module declares omitted heat coupling, the generic hydraulic source still applies local-temperature sensible enthalpy to that net flux. This is not a complete surface or rain heat budget.

The infiltration capacity is taken from the top material's saturated table endpoint, without sorptivity, ponding, pressure feedback or spatial top-layer variation. Evaporation uses a top-row mean moisture and a declared potential demand, default zero. Hour-ending rain is linearly interpolated and sampled at substep endpoints rather than integrated as interval totals; changing the timestep can change the water amount represented around a pulse.

Future rain is correctly labelled unavailable and set to zero for forecast modes; recorded future rain is restricted to the retrospective mode. That provenance is sound, but the physical boundary is still a scenario. The top thermal boundary uses the shallowest measured soil temperature as a surface proxy, not an atmospheric energy balance.

**Required resolution:** either keep an explicitly water-only surface sensitivity with bounded interpretation, or define consistent incoming-fluid temperature and sensible/latent boundary fluxes. Integrate precipitation intervals consistently and test water plus energy over pulses.

### F21 · P2 · Constitutive processing and unsupported ranges need stronger provenance — confirmed modelling limitation

**Where:** radial `measured_curve:105–164`; `hydro.py:90–172`; coupled `PropertyTables:46–71`.

Thermal-curve binning/median processing discards within-bin structure. Retention monotone-envelope and minimum-slope adjustments alter observations. Wet/dry hydraulic continuation, `theta_r=0.001`, `psi_sat=−0.01 m`, `Ss=1e−4/m`, maximum positive head 20 m, minimum `K=1e−22 m/s` and vapour factors are assumptions. The hydraulic fit records a log-suction RMS but has no fit-success/quality refusal comparable to a declared scientific acceptance criterion. Passing `K_s` does not replace a measured K curve when one exists.

The existing loam tests emit three divide-by-zero warnings because eager `np.where` evaluation takes `log10` of an underflowed continuation branch. The final floor can still yield usable finite tables; these warnings alone do not prove a failed solve. Measured thermal support guards are valuable and should remain. Hydraulic extrapolation is broader and not accompanied by equivalent per-run exposure counts. No retention hysteresis or evolving dry contact is represented.

**Required resolution:** retain raw/processed curves and deviation metrics, record cells/time outside measured support, impose source-based fit acceptance, and distinguish numerical regularisation from measured physics. Do not use continuation to claim measured dry-range accuracy.

### F22 · P1 · Existing mesh/domain tests are narrower than the coupled installations — verification gap

**Where:** `cross_section_thermal_solver.py:315–403, 429–438`; installation domain defaults; existing thermal tests. **Diagnostic:** D18.

Analytical thermal tests meaningfully verify conduction and several interfaces. They do not establish mesh/domain independence for every drying, multi-cable and ducted case. Duct walls of roughly 4.8–6.85 mm are represented by cell-centre painting while commonly used fine spacings are 8–10 mm. Wall continuity, represented area, actual cable surface and narrow soil gaps need geometric convergence checks. Three footprint cells is an admissibility floor, not an accuracy criterion.

The audit's benign constant-property, 6-hour conduction case gives the following conductor temperatures:

| Fine spacing | 3600 s | 1800 s | 900 s |
|---|---:|---:|---:|
| 16 mm | 34.8182°C | 34.8961°C | 34.9340°C |
| 8 mm | 34.5824°C | 34.6596°C | 34.6971°C |
| 4 mm | 34.6508°C | 34.7278°C | 34.7652°C |

The time changes are consistent with first-order thermal stepping; spatial results are not monotone across these painted geometries. This small case is evidence about this numerical mechanism, not a universal error bound. The footprint correction's existing test establishes reduced spread for one case, rather than convergence to a known solution under evolving properties. No new full Darmstadt domain-convergence claim is made here.

**Required resolution:** vary mesh, time and domain separately on the actual installation; report maximum temperature, current limit, local moisture and both conservation budgets. Include cable-chain resolution and wall/gap topology, not only total cell count. Check wider/deeper boundaries after a long warm-up, since they act as prescribed heat/water reservoirs.

### F23 · P1 · Numerical physical-state gates exceed the model's validity — confirmed scope limitation

**Where:** `coupled.py:226–229`; unfrozen constitutive/vapour closures.

The generic gate accepts temperatures between −60°C and 500°C. The model has no freezing/thawing phase storage, no liquid-vapour boiling/pressure formulation and no temperature-dependent material damage model. The finite-value/range gate is a numerical sanity check, not a physical applicability check. Saturated vapour formulae and constant water properties should not be interpreted as covering that whole interval.

The prior-load divergence status can also assert thermal runaway/no converged physical state after numerical substep exhaustion. Such a numerical failure does not by itself prove a physical runaway. A separately demonstrated temperature limit exceedance is valid evidence of infeasibility; failure to solve is an unresolved case.

**Required resolution:** define supported temperature/moisture regimes and reject or explicitly qualify excursions; separate mathematical convergence failure from experimentally/analytically demonstrated physical instability.

### F24 · P1 · Darmstadt model/observable definitions remain inconsistent with governing evidence — confirmed reconstruction issues

**Where:** `mf_iii_coupled.py:40–44, 57–99`; historical `reconstruct_darmstadt.py` ([reconstruction][reconstruction]); V4 experimental chapters and original paper geometry.

This audit retains the Stage 1 discrepancies because they directly define the physical problem being solved:

- MF_III uses **3.5 m as cross-section bedding width**. The paper describes a 14 × 6 m field partitioned into four 3.5 m sections **along the route**; V4 specifies 6 m cross-section width. A longitudinal section length is not transverse width.
- `AXIS_DEPTH=0.623 m` is used as the lower cable axes in `trefoil_positions`, rather than the documented group-depth interpretation. Cable/sensor reference points must be reconciled explicitly.
- Initial bedding moisture averages the **first 24 hours of undisturbed** measurements; this differs from first valid same-run local initialisation. It incorporates post-start observations and does not establish a measured full spatial field.
- Prior thermal history is represented by **96 h at the first selected current**, despite the experiment having months of earlier operation. This is a scenario, not recovered history.
- `sheath_mean` averages chain indices **5 and 6**. In the current 3-cells-per-region chain, those are internal layer nodes, not the cable exterior prescribed for the sheath observable in V4.
- Passive neighbouring cables, along-route end conditions and sensor support are not fully reconstructed.

MF_III configuration II, MF_IV and SF V/VI retain different currents, arrangements, targets and moisture evidence. MF_III is a sheath comparison; MF_IV is a different conductor-temperature experiment; SF V/VI have separate air/grout and pipe/conductor cases. These are not interchangeable validation records.

The previously saved base2 MF_III errors — approximately 9.85°C silt, 21.12°C sand and 29.06°C loam MAE, plus deficient sand drying — remain baseline evidence. They were not recomputed as corrected results in Stage 2. Prescribed measured moisture improves sand thermal reconstruction substantially but is a diagnostic intervention, not a validated moisture prediction. The new numerical defects do not establish that fixing them will explain all of those experimental errors.

**Required resolution:** Stage 3A parameter/observable provenance before thermal and hydrothermal before/after runs. No fitted heat, contact or dry-crust multiplier should precede that reconstruction.

### F25 · P1 · Experiment adapters can solve a different load/history than the declared specification — confirmed adapter defects

**Where:** `coupled_service.py:58–65, 105–141`; `coupled.py:292–295`; `experiments/coupled/run_matched.py:44–63` ([assessment][assessment], [batch runner][runner]).

The service/batch path does not propagate the declared warm-up duration through all constructors and `warm_up` retains its 96 h default. The batch specification's load shape is not forwarded to `shape_fn`, although multiplier units/search settings are interpreted as if it were. Thus a completed constant-current search may not represent the intended shaped-current experiment. These were already identified in Stage 1/known implementation work; they are included here because the resulting physical initial/load problem changes.

The adapter also uses `proposed_A or prior_A`, so an explicit proposed zero-current assessment is replaced by prior current. This is direct source evidence, separate from the search's own valid zero-current feasibility test. `ok_refined_dt_unresolved` is distinguished by the service, but the retry runner keeps every status starting with `ok`, so unresolved verification can be retained as completed.

**Required resolution:** inspect constructed configurations/forcing against every experiment specification before execution; test zero current, custom warm-up and a nonconstant load. Preserve unresolved statuses through downstream selection. Do not rerun or reinterpret old comparison tables until the load/history mismatch is fixed.

### F26 · P1 · Conservation diagnostics are not comprehensive acceptance criteria — verification gap

**Where:** `hydro.py:491–524, 563–575, 596–598`; `coupled.py:205–249, 251–262`; current saved trajectories.

Newton can stop on a full-step moisture increment below tolerance without simultaneously requiring the scaled residual threshold. Some small-update stopping criteria are reasonable near representational limits, but must also establish acceptable local mass defect. The returned mass residual is a *global signed-balance defect normalised by total stored water*; equal and opposite local errors can cancel. It does not measure liquid-plus-vapour conservation across changing temperature (F02), and there is no automatic coupled total-energy acceptance gate (F01).

`last_resvec` exists but is not promoted into a complete per-accepted-step audit trail. Typical trajectory records contain mean moisture and conductor temperatures, not cellwise residual norms, enthalpy closure, vapour storage, gross balancing exchange, accepted retry depth and peak interpolation uncertainty. A sum of internal conservative face flows alone cannot validate the omitted energy/state terms.

**Required resolution:** report local and global mass/energy residuals in physical units and relative scales; distinguish numerical residual from model-omitted fluxes; aggregate over accepted steps and retain maxima. Establish tolerances before comparing corrections against experiment.

## 4. Verification executed and what it establishes

The unchanged existing physics suites returned **88 passed, 3 warnings in 16.86 s**. These include the radial, 2D, legacy moisture, thermal API, current hydraulic, coupled and numerical-fix tests. Stage 1's broader 104-test pass is retained as background; this stage reran the relevant physical subset. The [captured test log](Stage_2_Existing_Physics_Tests.txt) records the three loam continuation warnings and exact result.

The existing analytical tests establish substantial value: cylindrical/ground resistance, image-source and mutual heating, horizontal interface conduction, duct limiting cases, line-source response, constant-property algebraic heat balance, first-order thermal time convergence, hydrostatic liquid balance, heterogeneous pressure equilibrium, hydraulic boundary mass accounting, property reassembly and some search/status guards. They should be preserved.

They do not establish closed coupled energy with thermal vapour, conserved total water during heating, a complete vapour Jacobian, optional thermal-liquid boundary equilibrium, saturated pore-volume consistency, all-entry-point nonlinear failure, transactional surface accounting or a search refusal when all hot-side candidates are numerically unresolved. The existing search regression injects failure only **above an already resolved thermal limit**; that does not cover D11's failure below it. A test for the sign of evaporation cooling is also weaker than total-energy closure.

The diagnostic index is in [the verification record](Stage_2_Verification.md), with raw [JSON results](Stage_2_Diagnostic_Results.json) and reproducible scripts in [the diagnostic archive](Stage_2_Diagnostics.zip). No diagnostic group raised an unexpected harness error. D04 is intentionally retained as an unresolved averaging comparison, and D18 is an observation about a controlled convergence case; neither is counted as proof of a general physical defect.

## 5. What remains defensible

The thermal finite-volume foundation, correct bulk-capacity basis, head-based material coupling, explicit impermeable cable/duct masks, measured-curve guards and avoidance of interior background overwrites remain supported implementation strengths. Analytical verification of their stated simplified problems is meaningful. The reduced-model/scenario labels in the code are appropriate.

The passing suite does not establish accurate local dry-out, complete hydrothermal conservation, a verified maximum current in every `ok` row, or experimental validation of the integrated solver. Forecast temperature skill cannot answer these physical questions. Conversely, this audit does not show that every existing temperature or current is erroneous by a known amount: several defects are optional-path or diagnostic-only, while the manufactured balance failures establish mechanisms without quantifying their full field effect.

No source-grounded conclusion yet assigns the entire sand/silt/loam mismatch to electrical losses, contact resistance, vapour enhancement or geometry. Those hypotheses remain separate until controlled corrections and source reconciliation permit attribution.

## 6. Recommended correction and evaluation order — not implemented

1. **Enforce truthful result acceptance.** Resolve F12–F13, F09 and F23 status semantics; keep numerical failure separate from a proven thermal exceedance. Add regression cases from the manufactured search and nonlinear diagnostics.
2. **Establish conservative states and phase fluxes.** Derive and document F01–F06 together, including the interface choice in F05. Implement one coherent energy/mass formulation, then verify sealed heating, closed redistribution, saturated states and open-boundary energy. Add whole-residual Jacobian checks and reliable local/global convergence acceptance.
3. **Make state and geometry reliable.** Correct rollback/accounting, exact end times, load events, stale footprint terms, clear spacing and overlap/domain containment. Record numerical uncertainty and expose all accepted-step budgets.
4. **Reconstruct the actual experiment.** Execute Stage 3A provenance for geometry, cable electrical/construction data, sensor coordinates/observable, initial moisture and prior history. Resolve F15 from primary electrical definitions; avoid arbitrary source multipliers.
5. **Run thermal-only controlled comparisons first.** Hold source-defined geometry/losses fixed, compare measured/prescribed moisture, then vary only justified uncertain thermal/contact assumptions. Establish mesh/time/domain sensitivity for the selected installation.
6. **Assess moisture mechanisms separately.** Compare balanced and unbalanced liquid cases, then reduced vapour and any justified storage/cross-effects. Report temperature MAE/RMSE/bias/maxima, sensor-matched drying, moisture/enthalpy budgets, numerical uncertainty and source-support exposure. Keep calibration windows separate from evaluation and preserve every baseline.

This sequence retains the existing architecture and analytical tests. It supplies concrete acceptance conditions for subsequent work without changing the solver or claiming a corrected Darmstadt reconstruction in this stage.

## Source code at the reviewed commit

Line references above refer to the following immutable source snapshot. Source SHA-256 checks and local/remote identity are recorded in [source verification](Stage_2_Source_Verification.json).

- [Radial thermal solver][radial]
- [Cross-section thermal solver][cross]
- [Hydraulic and vapour implementation][hydro]
- [Coupling and current search][coupled]
- [Environmental boundaries][environment]
- [Installation builder][installation]
- [Surface exchange][surface]
- [Assessment adapter][assessment]
- [Source/example parameters][examples]
- [MF_III coupled reconstruction][mf3]
- [Historical Darmstadt reconstruction][reconstruction]
- [Matched experiment runner][runner]

[radial]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/proposal/code/07_local_ground_model/radial_thermal_solver.py
[cross]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/proposal/code/07_local_ground_model/cross_section_thermal_solver.py
[hydro]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/src/physics/hydro.py
[coupled]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/src/physics/coupled.py
[environment]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/src/physics/environment.py
[installation]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/src/physics/installation.py
[surface]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/src/physics/surface.py
[assessment]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/src/assessment/coupled_service.py
[examples]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/proposal/code/07_local_ground_model/make_examples.py
[mf3]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/experiments/darmstadt/mf_iii_coupled.py
[reconstruction]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/proposal/code/07_local_ground_model/reconstruct_darmstadt.py
[runner]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/experiments/coupled/run_matched.py
