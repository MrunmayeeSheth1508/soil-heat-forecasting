# V4 methodology rewrite (replacement text)

Replaces the listed V4 sections. Wording is for integration into `SoilSens_Project_Synthesis_V4_Reviewed.docx`; numbers quoted from the reference scenario are illustrations, not station results.

## 1.2 What physically connects soil to electricity (replacement)
A conductor releases heat $q'=I^2R'_{ac}(T_c)$ per metre. That heat crosses, in order, the **conductor, the cable's insulation, screen and jacket, any duct and its interior, the engineered bedding or backfill, the nearby native soil, and finally reaches ground that the cable does not appreciably disturb**. The cable creates a **local hot zone** whose temperature, and possibly moisture, differ from the surrounding environment. SoilSens forecasts the environment *outside* that zone. It does not describe the zone itself. The conductor limit is therefore enforced on a calculated local temperature that combines the forecast background with the cable's own heating.

## 16 Cable and ground thermal model (replacement of 16.1, 16.3, 16.5, 16.7, 16.8)

### 16.1 Regions and states
The model is a transient conduction problem with distinct regions, each with its own material and its own state:

| Region | Material | State variables | Source of its initial state |
|---|---|---|---|
| Conductor | metal | temperature | previous loading |
| Insulation, screen, jacket | polymers | temperature | previous loading |
| Duct interior and wall (if present) | air or grout; PVC | temperature | previous loading |
| Engineered backfill/bedding | material-specific | temperature, **local moisture** | scenario or measurement; evolved by the model |
| Nearby native soil | own properties | temperature, **local moisture** | scenario or measurement; evolved by the model |
| Background (distant) ground | measured or SoilSens | temperature, moisture (time series) | measurements or forecast |

Background and local moisture are separate variables. The background never overwrites a local state.

### 16.3 Governing equation and interfaces
$$C_v\frac{\partial T}{\partial t}=\nabla\!\cdot(k\nabla T)+q_v$$
$q_v$ is electrical loss in the conductor (plus screen and dielectric loss where justified); $k$ and $C_v$ belong to each region. At every material interface temperature is continuous and the heat flow leaving one region equals the heat entering the next. For one long cable the foundation is the radial form, with thermal resistance per unit length of a shell $R'=\ln(r_o/r_i)/(2\pi k)$ and heat capacity $C'=C_v\pi(r_o^2-r_i^2)$. **Outward heat flux** is $q_r=-k\,\partial T/\partial r$ and heat flow per metre is $Q'=2\pi rq_r$; during a transient the heat flow differs between radii because energy accumulates in the material between them. Reported outputs: conductor and regional temperatures, interface heat flows, stored-energy change and conductor-temperature margin. A buried cable near a surface, rectangular trenches, trefoils and neighbouring circuits require the two-dimensional cross-section form.

### 16.5 Ground states and boundaries
The background temperature at cable depth is applied **only at a distant boundary**, chosen from geometry and the diffusion length, with the rationale recorded. Depth below ground and distance from the cable are different quantities, and a sensor at 100 cm is not automatically a distant boundary. In the radial foundation the far radius is $2L$, which reproduces the image-source steady resistance of a homogeneous soil; the diffusion length over a 30-day window is comparable to $L$, so this is a stated approximation replaced by an explicit surface in the 2D model.

### 16.7 Backfill, native soil and moisture
Backfill and nearby native soil use their own conductivity relations: the measured conductivity–moisture curve of the corresponding Darmstadt material for engineered materials, the declared Johansen approximation only where no measured curve exists. Heat capacity is **bulk**: $C_v=\rho_{dry}c_s(T)+\theta\rho_wc_w$; the grain-density-based table values are not used. Until local moisture transport is implemented, local moisture values are **labelled scenarios or measurements**, and no dry-out time or thermal-runaway claim is produced. A conductivity–moisture curve gives conductivity at a given moisture; predicting drying needs retention, unsaturated hydraulic conductivity, thermally driven liquid and vapour movement, latent heat and water boundary conditions (`code/07_local_ground_model/local_moisture_model.md`).

### 16.8 Depth treatment
SoilSens supplies depth-dependent background histories. Linear interpolation gives the background at the cable depth. That value applies at the far boundary and as the background reference. It is not assigned to the backfill or nearby soil.

## 17.4 Geometry fields (addition)
Each cable's coordinates, its circuit and phase, and an explicit **depth reference** (cover to duct top, duct centre, cable axis, bundle underside) are separate required fields. A multicore cable is not converted to one equivalent conductor without a documented model.

## 19.2–19.3 What the supplied code computes (addition)
The prototype used background temperature as the ambient and background moisture, through Johansen, to compute one external resistance for all ground outside the duct. It omitted the backfill and the cable-to-duct interior, had no thermal storage and no evolving state, and its earth resistance used $\ln(2L/D_e)$ instead of $\ln(u+\sqrt{u^2-1})$ with $u=2L/D_e$, about 0.08 K·m/W low (about 9 % of the reference chain). Results derived from it (static and dynamic ratings, headroom, the sensitivity tables) are historical shortcut results.

## 20.5 and 20.7 (replacement of the status of historical results)
Historical station ratings and the sensitivity tables are **shortcut results** and are not reliable in absolute value. Relative sensitivities change once the duct interior and backfill resistances enter the chain: in the reference ducted scenario the backfill plus native soil is about 17 % of the conductor-to-ground resistance.

## 21.3 table rows (replacement)
| Design element | Selected implementation | Reason or scope |
|---|---|---|
| Ground structure | Backfill, nearby native soil and background ground as three states | local heating differs from the background |
| Native soil near the cable | own properties and own local state; background does not overwrite it | the cable disturbs it |
| Cable core | transient multilayer model: radial foundation, then 2D cross-section | storage, surface, trench, mutual heating |
| Current calculation | whole-window bracketed search on the local conductor temperature | one constant current or multiplier |

## 22.1, 22.4, 22.5 (replacement)
**22.1 stage "Material assignment"**: local properties and local initial states are chosen separately for backfill and nearby native soil; the forecast background is not an input to them. **22.4** the cable network is initialised by simulating the previous load history from the background state; the history length is checked against the thermal time scale (several days). **22.5** the permitted current is the largest constant current (or profile multiplier) for which the *local* conductor temperature stays at or below its limit throughout the assessment window; independent hourly maxima cannot be combined because stored heat couples the hours. An initial state already above the limit is reported as infeasible, not rated.

## Open items this rewrite does not close
The 2D solver; the Darmstadt reconstruction; local moisture transport; the choice of the duct-interior model; the trench geometry for reference cases; and regeneration of every number derived from the shortcut.
