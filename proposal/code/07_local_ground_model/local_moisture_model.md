# Local moisture model: specification and parameter/source table

Status: **specification only. Moisture transport is NOT implemented.** The thermal radial solver (`radial_thermal_solver.py`) evaluates conductivity from a *prescribed* local moisture value, which is labelled `scenario` or `measured_near_cable`. It never evolves moisture and never reports a dry-out time or thermal runaway.

## 1. The intended feedback and which link each piece supplies

Cable heating → local temperature gradients → moisture redistribution (liquid and vapour) → changed local conductivity and heat capacity → changed heat dissipation → changed conductor temperature.

| Link | What describes it | Status in this project |
|---|---|---|
| Heat → temperature field | transient conduction with storage (done in the radial solver) | **implemented (thermal only)** |
| Moisture → conductivity | measured λ(θ) curves per Darmstadt material | **available**, with gaps (see §4) |
| Moisture → heat capacity | bulk $C_v=\rho_{dry}c_s(T)+\theta\rho_w c_w$ | **implemented** |
| Temperature gradient → vapour/liquid movement | thermally driven vapour and liquid flux (Philip–de Vries type) | **not implemented; closures missing** |
| Suction gradient → liquid movement | Richards equation with retention and unsaturated conductivity | **not implemented; data partial** |
| Water boundary conditions | rain/infiltration, evaporation, water table, far-field water state | **not implemented; no data for the reference sites** |
| Latent heat and advected heat | evaporation/condensation heat, liquid-borne heat | **not implemented** |

A conductivity–moisture curve is a **property relationship**. It gives λ at a given θ. It does not predict how θ changes.

## 2. Equations to implement (coupled water and energy, axisymmetric first, then 2D)

Liquid and vapour mass conservation (θ is volumetric liquid content, $\rho_v$ vapour density, $\theta_a=\phi-\theta$ air-filled porosity):

$$\rho_w\frac{\partial\theta}{\partial t}+\frac{\partial(\rho_v\theta_a)}{\partial t}=-\nabla\!\cdot\!\left(\mathbf q_l+\mathbf q_v\right)$$

Liquid flux (Darcy–Richards) with suction head $\psi$:

$$\mathbf q_l=-\rho_w K(\theta)\,\nabla(\psi+z)$$

Vapour flux (Philip–de Vries): isothermal part driven by $\nabla\psi$ and a thermal part driven by $\nabla T$, with a thermal enhancement factor on the vapour diffusion coefficient.

Energy (conduction, latent heat of vapour movement and heat advected by liquid water):

$$C_v(\theta,T)\frac{\partial T}{\partial t}=\nabla\!\cdot(k(\theta,T)\nabla T)-L\,\nabla\!\cdot\mathbf q_v-C_w\,\mathbf q_l\!\cdot\!\nabla T+\dot q_v$$

Coupling: $k(\theta,T)$ from the measured material curve; $\psi(\theta)$ from the measured retention curve; $K(\theta)$ from the measured unsaturated hydraulic conductivity.

Implementation order (each stage verified before the next):
1. **Stage A (done):** heat only, prescribed θ.
2. **Stage B:** isothermal liquid redistribution (Richards) between backfill and native soil with a prescribed temperature field. Needs retention and K(θ) over the working range.
3. **Stage C:** add thermally driven vapour and liquid flux and latent heat. Needs the vapour closures below.
4. **Stage D:** couple the far boundary and surface water boundary to background moisture from measurements or SoilSens.

## 3. Parameter and source table

| Parameter | Role | Needed range | Source available | Status |
|---|---|---|---|---|
| λ(θ) per material | conductivity | 0 to saturation | Darmstadt curve `thermal_conductivity_dryout` (sand 388, silt 306, loam 325, fluidized backfill 1,061 points) | **available**; every material has a large gap between its driest point and the dense part (sand 0.05→2.4 %, silt 0.04→11.7 %, loam 0.04→18.2 %, fluidized backfill 0.09→12.1 % volumetric); gaps are not interpolated |
| ψ(θ) retention | suction | full | Darmstadt `water_retention` (about 205 points, pF) | **available**; silt curve starts at 38.37 %, above the stated porosity 35.6 % (flag QF06); curve fit model not stated in the paper |
| K(θ) unsaturated hydraulic conductivity | liquid transport | full | Darmstadt `unsaturated_hydraulic_conductivity` | **partial**: fluidized backfill 17.7–31.4 %, sand 5.8–13.3 %, silt 15.7–35.9 %, loam 21.4–33.9 %; nothing in the dry range where drying happens |
| Saturated hydraulic conductivity, residual water content | closure of K(θ) and ψ(θ) | – | not stated in the paper text | **missing** |
| Vapour diffusion coefficient, tortuosity, thermal enhancement factor | vapour flux | – | none in the sources | **missing** (literature values would be assumptions and must be labelled) |
| Latent heat, vapour pressure vs T and ψ | latent heat, vapour density | – | physical constants (standard) | available as constants |
| Specific heat of solids, dry bulk density | bulk $C_v$ | – | Darmstadt Basic Bedding Properties (specific heat at 20 and 70 °C, dry density); native soil: V4 constants | **available** for Darmstadt materials; **assumed** for native soil |
| Initial moisture and temperature fields | initial state | – | Darmstadt: FDR at about 10 cm from the trefoils (MF_III sheet only); reference cases: none | **partial**; not available for MF_IV or the duct sheet |
| Water boundary conditions at the far field and surface | boundary | time series | Darmstadt weather block (precipitation, air and 0.8 m soil temperature); USCRN precipitation and moisture for reference cases | **partial**; no evaporation or runoff data |
| Contact and shrinkage (air gaps after drying) | interface conductance | – | not quantified in the paper | **missing** |

## 4. Heat-capacity basis (reconciled)
The source table's "volumetric heat capacity" (for example 2.0625×10⁶ J/(m³·K) for fluidized backfill) equals specific heat × **grain density** (0.75 J/(g·K) × 2.75 g/cm³): a solid-phase value, not a bulk porous value. The solver uses $C_v=\rho_{dry}c_s(T)+\theta\rho_w c_w$ with dry bulk density (fluidized backfill 1,640 kg/m³ → 1.23×10⁶ + θ·4.18×10⁶ J/(m³·K)); a unit test asserts the grain-based number is not used.

## 5. What may and may not be reported until transport exists
- Allowed: temperatures, heat flows, stored energy and conductor margin for **labelled wet/intermediate/dry scenarios**, and their sensitivity.
- Not allowed: predicted drying time, dry-zone radius, thermal runaway, or any statement that the cable "will dry" the soil, from the thermal-only model.
- Scenarios inside a curve gap are not interpolated; the solver raises an error.

## 6. Verification plan for the future transport stages
Isothermal infiltration against the Richards benchmark solutions; mass conservation to round-off; thermally driven moisture redistribution against a published coupled-model benchmark (for example Philip–de Vries column results) before use on Darmstadt; then reconstruction of the MF_III sand run (the only run with moisture sensors near the cables).
