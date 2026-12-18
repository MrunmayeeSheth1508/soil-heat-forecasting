# LOCAL_GROUND_CORRECTION

Written 2026-11-04. Scope: restore the intended **local cable–ground model**. The forecasting architecture, the moisture ablation and the topic are not touched. No station-wide ampacity comparison has been run or will be run until this distinction is fixed.

## 1. The correction in one paragraph
The intended system is **conductor → insulation/sheath/jacket → bedding or backfill → nearby native soil → distant, approximately undisturbed ground**. A cable heats, and may dry, its immediate surroundings. SoilSens/USCRN describes the **background without that heating**. The earlier code used the background temperature and moisture as if they described the ground beside the cable, and replaced backfill and nearby soil by one fixed resistance. Backfill and nearby native soil each need their **own temperature and moisture state**, evolving under the cable's heat, with the background applied only at a distant boundary.

## 2. Audit: where the distinction disappeared

### 2.1 The ampacity prototype (`code/05_dynamic_ampacity/dynamic_ampacity_pipeline.py`)
| Function | What it does | Distinction lost |
|---|---|---|
| `run_station` | interpolates 50/100 cm **background** temperature (`interpolate_to_depth`) and moisture (`interpolate_moisture_linear`) to cable depth | none by itself: this is a background profile. The error is in how it is used next |
| `compute_dynamic_ampacity_series` | `Ta = T_cable[i]` is used as the cable's ambient and `th = theta_cable[i]` goes through `johansen_lambda` to `rho`, then `T_soil(rho, ...)` | **background moisture is assigned directly to all ground outside the duct**; background temperature is the ambient; no local temperature exists |
| `T_duct` (module level `_Td`) | PVC duct **wall** only | **the cable-to-duct interior is omitted** (air), found now to be about 54 % of the reference chain (§3) |
| `ThermalRho` / `PGEInstallation.ftb_*` | fluidized-backfill limits are stored but **never used** | **backfill is not represented at all** (docstring: "no thermal backfill modelled") |
| `ampacity`, `load_factor_correction` | steady-state rating divided by √(LF²) | **no thermal storage**; no initial thermal state; no evolving states |
| `T_soil` with `n_cables=1` (dynamic) or `3` (static) | one image-source term | neighbouring cables only through an unsourced term; the dynamic branch has none |
| `neher_mcgrath.T_soil` | `ln(2L/De)` | **the image-source/IEC form is `ln(u+sqrt(u²-1))`, u=2L/De, about `ln(4L/De)`**; the earth resistance is low by ρ·ln2/(2π) = 0.079 K·m/W (9.4 % of the reference chain) |

Moisture is **not evolved** anywhere: conductivity is evaluated from a prescribed hourly background moisture.

### 2.2 The validation scripts
| File | How background/local were mixed |
|---|---|
| `03_darmstadt_validation/validate_*.py` (v1, superseded) | undisturbed 0.8 m soil temperature as ambient; one homogeneous resistivity for the whole external region |
| `03_darmstadt_validation_v2/validate_v2.py` | same ambient; **moisture measured ~10 cm from the trefoils** (or a scenario) assigned to the **whole** external region; bedding and native soil not separated (MF), native sand constant in the duct case; **no thermal storage** (quasi-steady rows only) |

The v2 earth term uses the Kennelly form `ln(4L/D)` (correct), so the ln2 defect does not affect v2. It does affect the prototype pipeline, the sensitivity tables, and every static/dynamic rating and "headroom" number built on them.

### 2.3 V4 (`SoilSens_Project_Synthesis_V4_Reviewed.docx`)
V4 states the right principle in places (chapter 21.4: "a predicted background state is not the locally heated cable environment"; 16.7: separate backfill state), but its method text reintroduces the conflation:
- **16.3** updates **native** soil k and C_v "from prescribed environmental state scenarios at each step": the background forecast sets the nearby native soil.
- **16.1** gives the native region a connection to "an undisturbed background" without saying where or why it is far.
- **16.8, 22.1 (material assignment), 22.4** pass forecast background T and θ at cable depth as the native-soil input.
- **16.3** "approximates the influence of a spatially varying background by a depth-appropriate reference" without defining the far boundary; the old reading treated the 100 cm sensor as a distant boundary.
- **21.3** table row "Native soil properties: Johansen" does not separate nearby from distant.

## 3. What the correction changes (reference scenario, numbers from the new radial solver)

These come from a **selected reference scenario**, not a station, and depend on the labelled assumptions in the example configuration. They show the size of the effect, not a result.

| Quantity (Southwire 350 kcmil, 4 in PVC duct, 30 in cover, 15 °C background) | Old shortcut | New radial model |
|---|---|---|
| Steady conductor rise at 450 A | 18.0 K (R_ca 0.84 K·m/W) | **47.2 K** (R 1.98 K·m/W) |
| Steady rating at 105 °C | 892 A | **580 A** |
| Constant-current limit over 72 h (previous load 250 A) | – | **596 A** (+2.7 % over steady) |

Composition of the 1.98 K·m/W chain: insulation + shield layer 0.36, jacket 0.11, **duct air interior 1.07 (54 %)**, duct wall 0.10, fluidized-backfill region 0.15, nearby native soil 0.19. So **soil plus backfill is only about 17 % of the chain** in this ducted installation, not the 70–90 % quoted for direct burial.

Caveats on that composition: the duct air interior is a **concentric-equivalent** annulus with an effective conductivity from conduction in parallel with linearised radiation (k_eff = 0.16 W/(m·K)); a cable resting on the duct bottom has a lower resistance, natural convection is omitted. The size of the interior term is therefore uncertain. That it was omitted entirely is not.

Local states (450 A, cold start): after 72 h the conductor has reached 94 % of the steady rise, the backfill region has warmed by about 3 K on average and the nearby native soil by only about 0.3 K. Local moisture scenarios change the steady conductor rise by 1.4–3.0 K (backfill 0.26→0.13 and native 0.15→0.08 together: +3.0 K, about 6 %): moisture matters less here because the interior dominates.

Consequences:
1. **Absolute ratings and headroom from the prototype are not reliable**, independently of the static/dynamic assumption mismatch: the duct interior and the earth-resistance defect both bias the rating upward. The sensitivity table and v3 sections 1.2, 4.2, 4.5, 6 and 10 must be regenerated.
2. The dependence of the rating on soil moisture is **diluted** by the series resistances in a ducted installation; any v3 statement that soil moisture "dominates" needs a per-installation breakdown.
3. Storage matters for the first hours (the conductor reaches 85 % of the steady rise in 6 h, 94 % in 72 h), and the 72 h window barely warms the native soil near the cable under these loads.
4. **Validation errors must not be attributed to drying wholesale.** The earlier duct comparison errors were largely a missing interior. The V2 loam, silt and sand discrepancies remain unexplained; none is explained here.

## 4. Corrected model interface

| Part | Required information | Where it lives |
|---|---|---|
| Cable | construction type, conductor area and resistance with reference temperature, layer radii, loss factors (skin/proximity, screen λ1, dielectric), temperature limit | `cable_types` |
| Installation | each cable's coordinates **with an explicit depth reference**, circuit and phase, ducts (inner diameter, wall, interior treatment), backfill shape and size, burial depth | `cables`, `installation` |
| Backfill | material-specific conductivity (measured curve), bulk heat capacity, **own** initial temperature and moisture | `materials`, `local_state.backfill` |
| Nearby native soil | its own properties, **own** initial temperature and moisture | `materials`, `local_state.native_near` |
| Background environment | depth-dependent temperature and moisture histories from measurements or SoilSens, each with a basis | `background` |
| Domain boundaries | far radius, boundary type, rationale for negligible cable heating there, depth versus distance note | `domain`, `background.applied_at` |
| Loading | previous load (initialisation) and the future load or search | `loading` |

Rules enforced by the validator and tests: background may be applied only at the far boundary; every number carries `basis` and `source`; a missing number is an error; a solver refuses configurations it is not listed for; a moisture value inside a curve gap or outside the curve range is an error, not an interpolation.

**Depth versus distance.** The background temperature is applied at the *far boundary*, chosen from geometry and diffusion length, not because a sensor happens to sit at 100 cm. In the radial foundation R_far = 2L reproduces the steady image-source resistance of a homogeneous soil. The diffusion length for 30 days (about 2 m) is comparable to L, so this boundary is *not* negligibly far in time; it is a stated approximation that the 2D solver replaces with an explicit surface and domain.

## 5. Exact code changes

**Added (nothing existing was edited, so earlier results stay reproducible):**
| File | Purpose |
|---|---|
| `code/07_local_ground_model/installation_schema.json` | configuration schema with provenance on every number and separate local/background states |
| `code/07_local_ground_model/make_examples.py` and `examples/*.json` | one runnable reference scenario; two schema-only examples (Darmstadt trefoil; LV multicore) that the radial solver refuses |
| `code/07_local_ground_model/radial_thermal_solver.py` | transient multilayer-cylinder solver, loss model, initialisation from load history, interface heat flows, stored energy, energy-balance residual, whole-window current search |
| `code/07_local_ground_model/test_radial_thermal_solver.py` | 20 tests (all pass) |
| `code/07_local_ground_model/local_moisture_model.md` | moisture-extension specification, parameter/source table |

**Proposed edits to existing files, not applied:**
| File / function | Edit |
|---|---|
| `neher_mcgrath.T_soil` | replace `ln(2L/De)` by `ln(u+sqrt(u²−1))`; remove the 60 Hz `Dx` expression; record that the mutual term is unsourced |
| `dynamic_ampacity_pipeline.compute_dynamic_ampacity_series`, `run_station`, `run_all_stations.py` | retire for new results; keep as historical |
| `PGEInstallation.ftb_*` | the unused backfill fields are replaced by the configuration schema; fix the 75 vs 90 °C·cm/W attribution |
| `validate_v2.py` | add a thermal-storage and separate bedding/native structure when the 2D solver exists |

**Verification (20 tests, all pass).** Steady cylindrical resistance for a two-layer series (≤0.2 %); heat-flow continuity across every interface (1e-9); log-profile in a uniform medium; **energy balance to round-off (≤1e-9 of the heat generated)**; transient agreement with the infinite line-source solution (≤1 %, volume-mean offset q/8πk accounted for); first-order time-step convergence; mesh convergence; zero load returns background exactly; the background moisture series changes **no** local result while the local backfill moisture does; background enters only through the far boundary; background at the cable surface is rejected; bulk (not grain) heat capacity; curve gaps and range refused; unsupported geometries refused; no dry-out output; current search monotone and respecting the limit; infeasible initial state reported, not rated. One test documents the `ln2` defect in `T_soil`. Two failures during development were errors in my test design (a surface-versus-volume-mean comparison, and exact convergence ratios against a finite reference), not in the solver.

These tests establish internal consistency and agreement with analytic solutions for the stated problem. They do **not** establish experimental accuracy, and the radial solver cannot represent the ground surface, rectangular trenches, trefoils or neighbouring circuits.

## 6. V4 sections requiring integrated rewriting
**16.1, 16.3, 16.5, 16.7, 16.8** (model structure, native-soil state, backfill state, depth treatment); **17.4** (geometry fields: add coordinates and depth reference); **19.2, 19.3** (document the interior omission and the earth-resistance defect); **20.5, 20.7** (historical ratings and sensitivity: mark as shortcut results); **21.3** (table rows for native soil, ground structure, current calculation); **22.1, 22.4, 22.5** (material assignment, thermal initialisation, search); **1.2** (the physical statement of the chain). Replacement text is in `V4_METHODOLOGY_REWRITE.md`.

## 7. Not done yet (in the requested order)
Next: 2D cross-section solver (surface, finite trench, real cable positions, mutual heating, duct interior), Darmstadt reconstruction in three progressive steps (internal rise using measured sheath/pipe temperature, external transfer, complete transient), correction of the V2 "dry-end" scenario definition in the new results, moisture stage B. Then: SoilSens connection and matched-assumption comparisons. The V2 revision-1 results already use the corrected scenario definitions (lower edge of the dense curve versus the actual driest point).
