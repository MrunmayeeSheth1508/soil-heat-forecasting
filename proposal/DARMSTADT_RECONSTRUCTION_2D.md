# Darmstadt Reconstruction — 2D Cross-Section Model

## Purpose

Validate the corrected local cable-ground model against the Darmstadt published
cable-heating experiment data. The experiment deliberately heated buried cables
in four different bedding materials under controlled conditions; the resulting
conductor temperatures are known. We use a **three-stage protocol** to separate
error sources into cable-internal and surrounding-ground contributions.

---

## Experimental Setup and Dimensions

> [!IMPORTANT]
> **Installed dimensions used in this reconstruction (from Verschaffel-Drefke et al. 2021):**
> - Duct internal diameter: **147.6 mm** (DUCT_ID = 0.1476 m); wall thickness 4.8 mm
> - Depth reference: the **lower outer edge of the duct** is at 0.75 m below grade
> - Cable-axis depth = 0.75 − outer_radius − wall_offset ≈ **0.698 m** (derived)
> - MV150 cable outer radius ≈ 17 mm (inferred from paper Table 1)
> - MF_IV trefoil cable axis ≈ 0.63 m depth below grade
>
> Earlier analyses sometimes cited 200 mm as the duct internal diameter or 0.75 m
> as the cable-axis depth; those differ from the values computed directly from
> published Sec 2.1.2 dimensions and are not used here.

---

## Three-Stage Protocol

Each stage isolates one part of the model by holding the other parts fixed to
measured data, so a bias found at stage N bears on that stage's physics alone.

| Stage | What is solved | What is imposed from measurement |
|-------|---------------|----------------------------------|
| **Stage 1 — Internal** | Conductor temperature inside the duct | Measured protection-pipe **outer wall** temperature at every timestep (Dirichlet) |
| **Stage 2 — External** | Soil/backfill temperature field around the duct | Measured conductor temperature, imposed as a lumped heat body replacing the cables |
| **Stage 3 — Complete** | Full coupled system; conductor and soil evolve together | Background temperature profile only (undisturbed 0.8 m depth and surface) |

> [!NOTE]
> Stage 1 and stage 2 do **not** establish independent error bounds that add
> for stage 3. The stages use different imposed boundary conditions; their biases
> can partially cancel or reinforce in stage 3 depending on sign and mechanism.
>
> **Stage 2 is a conditional reconstruction, not an isolated external validation.**
> Imposing the measured conductor temperature on a replacement heat body does not
> fully isolate external ground behaviour: the heat path from conductor to soil
> still depends on the assumed replacement geometry and heat flux distribution.
> No independent external soil temperature sensors are available to separate
> external model error from this conditioning. Stage 2 results are therefore
> labelled "external model, heat-body imposition" and treated as indicative.

---

## Experiment Configurations

### SF V / VI — Single trefoil in a protection pipe

- **SF V:** PVC duct, interior filled with **air** (free convection + radiation)
- **SF VI:** PVC duct, interior grouted (~2.5 W/(m·K) stated in paper)
- Native/backfill sand: near-cable median VWC ≈ 4.9 %, undisturbed median VWC ≈ 12.2 %
  — these moisture values come from **MF_III sand sensors, a different experiment
  on the same soil type**; they are scenarios, not direct measurements at SF V/VI cables
- Cable: 150 mm² Al/XLPE MV, trefoil bundle inside 147.6 mm ID duct

### MF_IV — Single trefoil, direct buried (no duct)

- Four section lengths, each with different bedding material: **silt, sand, loam, fluidized backfill (FBF)**
- Native soil everywhere: sand (undisturbed background)
- Bedding rectangle: 3.5 m wide × 2.5 m deep; cable axis ≈ 0.63 m depth
- **No moisture sensors in MF_IV**; moisture scenarios are drawn from MF_III sensors
  of the same bedding type (a different run); "curve median" and "dense-curve lower
  edge" are selected coordinates on the measured thermal-conductivity curve, not
  field-measured moisture values

---

## Stage 1 Results — Internal (SF only; MF_IV has no duct)

Scoring: all loaded rows (I > 50 A), n = 12 194.

**Published grout conductivity run (k = 2.5 W/(m·K) from paper text):**

| Config | Bundle position | Bias (K) | MAE (K) | RMSE (K) | P90 abs (K) | Mean meas. (°C) | Mean model (°C) |
|--------|----------------|---------|--------|---------|------------|----------------|----------------|
| SF V (air) | Bottom | −20.9 | 20.9 | 21.2 | 24.0 | 75.0 | 54.1 |
| SF V (air) | Concentric | +11.6 | 11.7 | 12.6 | 16.7 | 75.0 | 86.7 |
| SF VI (grout) | Bottom | −7.2 | 7.2 | 7.8 | 10.9 | 62.7 | 55.6 |
| SF VI (grout) | Concentric | −7.1 | 7.1 | 7.7 | 10.7 | 62.7 | 55.7 |

**Fitted grout conductivity run (k = 1.0 W/(m·K), calibrated):**

| Config | Bundle position | Bias (K) | MAE (K) | RMSE (K) | P90 abs (K) | Mean meas. (°C) | Mean model (°C) |
|--------|----------------|---------|--------|---------|------------|----------------|----------------|
| SF VI (grout) | Bottom | **−2.3** | **2.3** | 2.8 | 4.6 | 62.7 | 60.5 |
| SF VI (grout) | Concentric | **+1.8** | **2.2** | 2.6 | 4.5 | 62.7 | 64.5 |

> [!IMPORTANT]
> **SF V conclusion:** The concentric-annulus air effective-conductivity formula
> (0.21 W/(m·K)) is incompatible with the resting bundle position (−21 K bias).
> The concentric assumption overcorrects in the opposite direction (+12 K).
> No single concentric-annulus conductance fits both positions; this is an
> unresolved geometric uncertainty in SF V, not a physics error.
>
> **SF VI grout conductivity:** Better agreement at k = 1.0 W/(m·K) does not
> establish that the paper's stated value (≈ 2.5) is incorrect. The fitted
> value may compensate for contact resistance, assumed bundle geometry, or
> other omissions in the model. The k = 2.5 run is the **published-properties
> baseline**; k = 1.0 is a **calibrated** run shown separately.

---

## Stage 2 Results — External (SF only, conditional)

Scoring: all loaded rows, n = 12 194. Target: protection-pipe **outer** temperature.

| Config | Soil moisture scenario | Bias (K) | MAE (K) | RMSE (K) | P90 abs (K) | Mean meas. (°C) | Mean model (°C) |
|--------|----------------------|---------|--------|---------|------------|----------------|----------------|
| SF V | Undisturbed sand θ = 0.122¹ | −3.2 | 3.7 | 4.6 | 7.8 | 25.3 | 22.1 |
| SF V | Near-cable (dry) sand θ = 0.049¹ | **+1.3** | **3.0** | 3.4 | 4.5 | 25.3 | 26.5 |
| SF VI | Undisturbed sand θ = 0.122¹ | **−0.9** | **2.2** | 3.0 | 4.2 | 29.9 | 29.1 |
| SF VI | Near-cable (dry) sand θ = 0.049¹ | +5.2 | 5.6 | 6.0 | 8.4 | 29.9 | 35.1 |

¹ Moisture scenario from MF_III sand sensors (a different run on the same soil type).

> [!NOTE]
> Stage 2 does **not** prove that drying occurred. It shows which prescribed
> moisture scenario is consistent with the external temperature measurements
> under the heat-body imposition approximation. Moisture is fixed (non-evolving).

---

## Stage 3 Results — Complete Coupled System

Scoring convention throughout: **model − measured** (positive = model overpredicts).
Scoring: all loaded rows, n = 12 194 (SF), n = 5 598 (MF_IV).

### SF V (air duct)

| Bundle position | Soil θ | Cond bias (K) | Cond MAE (K) | Pipe bias (K) | Pipe MAE (K) |
|----------------|--------|--------------|-------------|--------------|-------------|
| Bottom | Undisturbed 0.122 | −17.4 | 17.4 | −4.0 | 4.2 |
| Concentric | Undisturbed 0.122 | +6.9 | 8.6 | −2.8 | 3.4 |
| **Bottom** | **Near-cable 0.049** | **−10.0** | **10.0** | **+0.8** | **2.8** |

SF V conductor error is dominated by the stage-1 internal uncertainty.
Pipe bias +0.8 K = model predicts pipe temperature **0.8 K above** measured.

### SF VI (grout, full run)

| Bundle position | Soil θ | Grout k | Cond bias (K) | Cond MAE (K) | Pipe bias (K) | Pipe MAE (K) | Solver time |
|----------------|--------|---------|--------------|-------------|--------------|-------------|------------|
| Bottom | Undisturbed 0.122 | 2.5 (published) | −9.9 | 9.9 | −2.0 | 2.6 | 41 s |
| Concentric | Undisturbed 0.122 | 2.5 (published) | −11.5 | 11.5 | −2.2 | 2.8 | 627 s ⚠ |
| **Bottom** | **Near-cable 0.049** | **1.0 (fitted)** | **−2.4** | **2.5** | **+4.7** | **4.8** | 40 s |

**Best complete result for SF:** conductor MAE ≈ 2.5 K (bottom bundle, dry sand,
fitted grout k=1.0). This run uses a **calibrated** grout conductivity combined
with a **scenario** moisture; the two adjustments each bring the result closer to
measurement, but their contributions are not independently verified.

Pipe bias = +4.7 K means the model **overpredicts** the protection-pipe temperature
by 4.7 K. With drier sand (lower conductivity), less heat flows away radially, so
the pipe runs hotter in the model than it does in the experiment.

> [!WARNING]
> The SF VI concentric + undisturbed-sand run took **627 s** versus ~40 s for all
> other runs. Picard iteration converged slowly in this geometry. The energy balance
> residual is 1.4 × 10⁻⁷ (acceptable), but slow convergence indicates numerical
> sensitivity in this specific configuration. The bottom-bundle runs do not share
> this issue.

### MF_IV — Trefoil direct buried (stage 3 only)

| Bedding | Moisture scenario² | θ (m³/m³) | Bias (K) | MAE (K) | RMSE (K) | P90 abs (K) | Mean meas. (°C) | Mean model (°C) |
|---------|-----------------|-----------|----------|---------|---------|------------|----------------|----------------|
| Silt | Undisturbed | 0.273 | −11.2 | 11.2 | 11.3 | 13.2 | 50.8 | 39.5 |
| Silt | Dense-curve lower edge | 0.128 | −5.9 | 5.9 | 6.1 | 7.9 | 50.8 | 44.9 |
| Sand | Undisturbed | 0.118 | −22.2 | 22.2 | 22.4 | 24.3 | 65.8 | 43.6 |
| Sand | Near-cable (gap, interpolated)³ | 0.019 | +26.8 | 26.8 | 27.0 | 29.2 | 65.8 | 92.7 |
| Loam | Undisturbed | 0.294 | −35.8 | 35.8 | 35.8 | 37.8 | 81.6 | 45.8 |
| Loam | Dense-curve lower edge | 0.190 | −29.7 | 29.7 | 29.7 | 31.8 | 81.6 | 51.9 |
| **FBF** | **Curve median** | **0.260** | **−3.4** | **3.4** | 3.6 | 5.0 | **45.1** | **41.6** |
| FBF | Dense-curve lower edge | 0.134 | +3.7 | 3.7 | 3.9 | 5.6 | 45.1 | 48.8 |

² All MF_IV moisture scenarios are drawn from MF_III sensors (a different run);
  "curve median" and "dense-curve lower edge" are selected coordinates on the
  measured thermal-conductivity curves, not field-measured values.

³ The sand near-cable scenario (θ = 0.019) crosses a gap in the DARM_SAND
  measured conductivity curve. This gap-interpolation is explicitly labelled in
  the config (`gap_policy: interpolate_labelled`); it would be rejected by the
  default `gap_policy: error`.

Bias convention: negative = model underpredicts conductor temperature.

**Energy balance residuals:** 1.9 × 10⁻¹⁰ to 3.0 × 10⁻¹⁰ W/m — numerically exact.

---

## Key Findings

### 1. FBF is the only MF_IV bedding where the model closes (MAE ≈ 3.5 K)

Fluidized backfill at the median measured moisture (θ ≈ 0.26) gives MAE ≈ 3.4 K.
The two FBF scenarios bracket the measured conductor temperature (−3.4 K and +3.7 K),
showing the physics is internally consistent and the true effective state lies between
these scenarios. This is comparable to the best SF VI result (conductor MAE 2.5 K,
but that uses a fitted grout k and a scenario moisture). FBF's high and stable
thermal conductivity makes it the least sensitive to moisture uncertainty.

### 2. Sand and loam show very large errors under every tested moisture scenario

**Sand (MF_IV):** MAE ≈ 22 K at undisturbed moisture (model too cold by 22 K on
average). The near-cable very-dry scenario grossly overcorrects (+27 K).
No tested moisture produces an acceptable result.

**Loam (MF_IV):** MAE ≈ 30–36 K across both moisture states. This is the largest
unresolved discrepancy in the dataset.

> [!WARNING]
> These large errors are **not attributed to soil drying** without direct evidence
> of moisture evolution. The model does not implement moisture transport and
> produces no dry-out time or thermal-runaway output. The discrepancy is an open
> problem. Potential contributing causes (not ranked, not confirmed): actual
> near-cable drying not modelled; geometric uncertainty in trefoil spacing and
> cable contact resistance; incorrect curve assignment; inter-cable mutual heating
> concentrated in a small bedding section.

### 3. Silt is intermediate (MAE ≈ 6 K at lower moisture)

Silt at θ = 0.128 gives MAE ≈ 5.9 K, suggesting that a more constrained moisture
estimate could close most of the gap.

### 4. Bundle geometry is the dominant uncertainty for SF V (air duct)

Stage 1 shows a 32 K spread between bottom and concentric bundle positions.
The air-duct effective thermal resistance depends strongly on contact geometry,
which is not published. This is a structural limitation of the SF V configuration.

### 5. Grout conductivity: published baseline versus calibrated run

Published (k = 2.5): conductor MAE ≈ 7 K at stage 1.
Fitted (k = 1.0): conductor MAE ≈ 2.3 K at stage 1.
Both runs are reported; only the fitted result enters stage 3. The improvement
from fitting may compensate for contact resistance, assumed geometry, or other
omissions that are not separately quantified.

### 6. External model (stage 2) is well-calibrated for sand under heat-body imposition

Stage 2 pipe MAE is 2–4 K for sand, showing the external field equations are
physically reasonable under the conditioning approximation. Stage 3 errors larger
than this are inherited from internal (stage 1) errors or from missing physics.

---

## Energy Balance and Numerical Accuracy

The 2D FV solver closes the discrete energy balance by construction. Residuals
(maximum absolute energy imbalance per metre, normalised by total generated heat
per metre per timestep):

| Experiment | Residual range |
|------------|---------------|
| SF V / SF VI (all stage 3) | 3.4 × 10⁻⁸ to 1.7 × 10⁻⁷ |
| MF_IV (all scenarios) | 1.9 × 10⁻¹⁰ to 3.0 × 10⁻¹⁰ |

> [!NOTE]
> Small conservation residuals establish **discrete conservation**. They do not
> exclude mesh errors, incorrectly placed boundaries, wrong heat-source geometry
> or material-assignment mistakes. Temperature accuracy under mesh and time-step
> refinement should be checked separately via convergence benchmarks.

---

## Model Limitations (Stated, Not Speculated)

| Limitation | Evidence / impact |
|------------|-----------------|
| No moisture transport | Cannot explain large sand/loam errors from first principles |
| Concentric-annulus air conductance not valid for resting bundles | Stage 1 spread of 32 K in SF V |
| Trefoil spacing in MF_IV not published | Cable positions assumed; could affect heating pattern |
| Three cables share a small bedding section; each heats the others' local soil | Not modelled as separate thermal zones |
| Starting conditions | 30-day warm-up at first measured current; paper notes starting state was not steady |
| Grout conductivity | Only k = 2.5 (published) and k = 1.0 (fitted) tested; true value and uncertainty not given |
| Moisture scenario source | All scenarios borrowed from MF_III sensors (a different run); "curve median/lower edge" are selected curve coordinates, not measured field values |
| Stage 2 conditioned on assumed heat-body geometry | Not a pure external isolation; labelled "conditional reconstruction" |
| Slow Picard convergence in one SF VI run | 627 s vs ~40 s elsewhere; informational flag, result is valid |

---

## Reproducibility

```powershell
cd C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\proposal
$env:PYTHONIOENCODING="utf-8"
python code/07_local_ground_model/reconstruct_darmstadt.py
```

Requires: `SoilSens_Ampacity_Dataset/` adjacent to `proposal/`.
Runtime: ~15 minutes on a laptop CPU (all 29 scored runs, full time series).
Plots saved to: `results/darmstadt_reconstruction_2d/`
