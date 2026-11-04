# Darmstadt Reconstruction — 2D Cross-Section Model

## Purpose

Validate the corrected local cable-ground model against the Darmstadt published
cable-heating experiment data. The experiment deliberately heated buried cables
in four different bedding materials under controlled conditions; the resulting
conductor temperatures are known. We use a **three-stage protocol** to separate
error sources: internal cable geometry, external soil response, and the complete
coupled system.

---

## Three-Stage Protocol

Each stage isolates one part of the model by holding the other parts fixed to
measured data, so a bias found at stage N cannot contaminate the analysis of
earlier stages.

| Stage | What is solved | What is imposed from measurement |
|-------|---------------|----------------------------------|
| **Stage 1 — Internal** | Conductor temperature inside the duct | Measured protection-pipe outer temperature at every timestep |
| **Stage 2 — External** | Soil/backfill temperature field around the duct | Measured conductor temperature (lumped heat body replacing cables) |
| **Stage 3 — Complete** | Full coupled system; conductor and soil evolve together | Background temperature profile only (undisturbed 0.8 m depth and surface) |

> [!NOTE]
> Stage 1 and 2 bound the error budget independently. If stage 1 gives 2 K and
> stage 2 gives 3 K, the stage 3 conductor error cannot be less than ~5 K unless
> the two errors cancel by coincidence. MF_IV uses stage 3 only (no duct).

---

## Experiment Configurations

### SF V / VI — Single trefoil in a protection pipe

- **SF V:** PVC duct, interior filled with **air** (free convection + radiation)
- **SF VI:** PVC duct, interior grouted (~2.5 W/(m·K) stated in paper)
- Native/backfill: dry sand (measured near-cable VWC ≈ 4.9 %, undisturbed ≈ 12.2 %)
- Cable: 150 mm² Al/XLPE MV, trefoil bundle inside 200 mm ID duct; cable axis ≈ 0.75 m depth

### MF_IV — Single trefoil, direct buried (no duct)

- Four section lengths, each with different bedding material: **silt, sand, loam, fluidized backfill (FBF)**
- Native soil everywhere: sand (undisturbed background)
- Bedding rectangle: 3.5 m wide × 2.5 m deep; cable axis ≈ 0.63 m depth

---

## Stage 1 Results — Internal (SF only; MF_IV has no duct)

Scoring: all loaded rows (I > 50 A), n = 12 194.

| Config | Bundle position | Grout k (W/m·K) | Bias (K) | MAE (K) | RMSE (K) | P90 abs (K) | Mean meas. (°C) | Mean model (°C) |
|--------|----------------|-----------------|---------|--------|---------|------------|----------------|----------------|
| SF V (air) | Bottom | — | −20.9 | 20.9 | 21.2 | 24.0 | 75.0 | 54.1 |
| SF V (air) | Concentric | — | +11.6 | 11.7 | 12.6 | 16.7 | 75.0 | 86.7 |
| SF VI (grout) | Bottom | 2.5 (paper) | −7.2 | 7.2 | 7.8 | 10.9 | 62.7 | 55.6 |
| SF VI (grout) | Bottom | **1.0** | **−2.3** | **2.3** | 2.8 | 4.6 | 62.7 | 60.5 |
| SF VI (grout) | Concentric | 2.5 (paper) | −7.1 | 7.1 | 7.7 | 10.7 | 62.7 | 55.7 |
| SF VI (grout) | Concentric | **1.0** | **+1.8** | **2.2** | 2.6 | 4.5 | 62.7 | 64.5 |

> [!IMPORTANT]
> **SF V conclusion:** The concentric-annulus air effective-conductivity formula
> (0.21 W/(m·K)) is incompatible with the resting bundle position (−21 K).
> The concentric-bundle assumption overcorrects in the opposite direction (+12 K).
> No single concentric-annulus conductance fits both positions; this is an
> unresolved geometric uncertainty in the SF V model.
>
> **SF VI conclusion:** The paper's stated grout conductivity ≈ 2.5 W/(m·K)
> over-predicts conductor cooling by ~7 K. k = 1.0 W/(m·K) gives MAE ≈ 2.3 K.
> This may reflect grout curing, air inclusions, or measurement uncertainty.

---

## Stage 2 Results — External (SF only)

Scoring: all loaded rows (I > 50 A), n = 12 194. The target is the
protection-pipe outer temperature.

| Config | Soil moisture scenario | Bias (K) | MAE (K) | RMSE (K) | P90 abs (K) | Mean meas. (°C) | Mean model (°C) |
|--------|----------------------|---------|--------|---------|------------|----------------|----------------|
| SF V | Undisturbed sand θ = 0.122 | −3.2 | 3.7 | 4.6 | 7.8 | 25.3 | 22.1 |
| SF V | Near-cable (dry) sand θ = 0.049 | **+1.3** | **3.0** | 3.4 | 4.5 | 25.3 | 26.5 |
| SF VI | Undisturbed sand θ = 0.122 | **−0.9** | **2.2** | 3.0 | 4.2 | 29.9 | 29.1 |
| SF VI | Near-cable (dry) sand θ = 0.049 | +5.2 | 5.6 | 6.0 | 8.4 | 29.9 | 35.1 |

The external field is well-calibrated: 2–4 K using the undisturbed sand scenario.
Near-cable (drier) sand improves SF V external but worsens SF VI.

> [!NOTE]
> Stage 2 does **not** prove that drying occurred. It shows which assumed
> moisture is consistent with the external temperatures. Moisture is prescribed
> as a fixed scenario; no transport is modelled.

---

## Stage 3 Results — Complete Coupled System

Scoring: all loaded rows, n = 12 194 (SF), n = 5 598 (MF_IV).

### SF V (air duct)

| Bundle position | Soil θ | Cond bias (K) | Cond MAE (K) | Pipe bias (K) | Pipe MAE (K) |
|----------------|--------|--------------|-------------|--------------|-------------|
| Bottom | Undisturbed 0.122 | −17.4 | 17.4 | −4.0 | 4.2 |
| Concentric | Undisturbed 0.122 | +6.9 | 8.6 | −2.8 | 3.4 |
| **Bottom** | **Near-cable 0.049** | **−10.0** | **10.0** | **+0.8** | **2.8** |

SF V conductor error is dominated by the stage-1 bundle-position uncertainty.
The external (pipe) model performs at 3–4 K regardless.

### SF VI (grout, full run)

| Bundle position | Soil θ | Cond bias (K) | Cond MAE (K) | Pipe bias (K) | Pipe MAE (K) | Solver time |
|----------------|--------|--------------|-------------|--------------|-------------|------------|
| Bottom | Undisturbed 0.122 | −9.9 | 9.9 | −2.0 | 2.6 | 41 s |
| Concentric | Undisturbed 0.122 | −11.5 | 11.5 | −2.2 | 2.8 | 627 s ⚠ |
| **Bottom** | **Near-cable 0.049** | **−2.4** | **2.5** | **+4.7** | **4.8** | 40 s |

**Best complete result for SF:** conductor MAE ≈ 2.5 K (bottom bundle, dry sand,
grout k=1.0). Pipe error is larger (~5 K) because dry sand conducts less heat
outward, leaving the pipe warmer than the model predicts.

> [!WARNING]
> The SF VI concentric + undisturbed-sand run took **627 s** versus ~40 s for
> all other runs. This indicates slow Picard convergence, likely because the
> grout + concentric bundle creates a near-uniform internal temperature that
> causes near-singular sensitivity of the conductor temperature to the heat
> source. The result is physically valid (energy balance residual 1.4 × 10⁻⁷)
> but the slow convergence is flagged as a numerical sensitivity. The bottom-
> bundle runs do not share this issue.

### MF_IV — Trefoil direct buried (stage 3 only)

| Bedding | Moisture scenario | θ (m³/m³) | Bias (K) | MAE (K) | RMSE (K) | P90 abs (K) | Mean meas. (°C) | Mean model (°C) |
|---------|-----------------|-----------|----------|---------|---------|------------|----------------|----------------|
| Silt | Undisturbed | 0.273 | −11.2 | 11.2 | 11.3 | 13.2 | 50.8 | 39.5 |
| Silt | Dense-curve lower edge | 0.128 | −5.9 | 5.9 | 6.1 | 7.9 | 50.8 | 44.9 |
| Sand | Undisturbed | 0.118 | −22.2 | 22.2 | 22.4 | 24.3 | 65.8 | 43.6 |
| Sand | Near-cable (gap, interpolated) | 0.019 | +26.8 | 26.8 | 27.0 | 29.2 | 65.8 | 92.7 |
| Loam | Undisturbed | 0.294 | −35.8 | 35.8 | 35.8 | 37.8 | 81.6 | 45.8 |
| Loam | Dense-curve lower edge | 0.190 | −29.7 | 29.7 | 29.7 | 31.8 | 81.6 | 51.9 |
| **FBF** | **Curve median** | **0.260** | **−3.4** | **3.4** | 3.6 | 5.0 | **45.1** | **41.6** |
| FBF | Dense-curve lower edge | 0.134 | +3.7 | 3.7 | 3.9 | 5.6 | 45.1 | 48.8 |

**Energy balance residuals:** 1.9 × 10⁻¹⁰ to 3.0 × 10⁻¹⁰ W/m — numerically exact.

---

## Key Findings

### 1. FBF is the only MF_IV bedding where the model closes (MAE ≈ 3.5 K)

Fluidized backfill at the median measured moisture (θ ≈ 0.26) gives MAE ≈ 3.4 K.
The two FBF scenarios bracket the measured conductor temperature from below and
above (−3.4 K and +3.7 K), confirming that the physics is internally consistent
and the true moisture lies between 0.134 and 0.260 m³/m³. This is comparable to
the best SF VI result (2.5 K) and demonstrates that the external model is capable
of sub-5 K accuracy when material properties and moisture are well-constrained.

### 2. Sand and loam show very large errors under every tested moisture scenario

**Sand (MF_IV):** MAE ≈ 22 K at undisturbed moisture (model too cold). The
near-cable very-dry scenario (θ = 0.019) grossly overcorrects (+27 K, model too
hot). No tested moisture produces an acceptable result. The measured mean
conductor temperature (65.8 °C) is not reproduced by any scenario.

**Loam (MF_IV):** MAE ≈ 30–36 K across both moisture states. Measured mean
conductor temperature ≈ 82 °C; model produces ≈ 46–52 °C. This is the largest
unresolved discrepancy in the dataset.

> [!WARNING]
> These large errors are **not attributed to soil drying** without direct
> evidence of moisture evolution. The model does not implement moisture transport
> and produces no dry-out time or thermal-runaway output. The discrepancy is
> documented as an open problem. Potential causes (not ranked, not confirmed):
> (a) actual near-cable drying not modelled; (b) geometric uncertainty in trefoil
> spacing and cable contact resistance; (c) incorrect thermal-conductivity curve
> assignment; (d) inter-cable mutual heating concentrated in a small bedding
> section.

### 3. Silt sits between FBF and sand/loam

Silt at its lower-moisture scenario (θ = 0.128) gives MAE ≈ 5.9 K. The model
underpredicts conductor temperature by about 6 K, which is marginal — a moderate
increase in effective conductivity resistance (e.g. from a moisture state between
the two tested values, or from contact resistance) could close this gap.

### 4. Bundle geometry is the dominant uncertainty for SF V (air duct)

Stage 1 shows a 32 K spread between the two bundle positions tested (bottom vs.
concentric). The air duct's effective thermal resistance changes fundamentally
depending on whether the bundle rests on the floor or floats concentrically;
the actual position is not published. This is a structural limitation of the
air-duct configuration, not a physics error.

### 5. Grout k = 1.0 W/(m·K) versus the paper's 2.5 W/(m·K)

Stage 1 (SF VI) isolates the internal problem: the paper's value
overpredicts conductor cooling by ~7 K. k = 1.0 gives MAE ≈ 2.3 K.
This is a material uncertainty that must be declared as an assumption.

### 6. External model is well-calibrated for sand (stage 2)

Stage 2 pipe MAE is 2–4 K for sand, demonstrating the external field
computation is physically consistent. Stage 3 errors larger than this inherit
from the cable-internal model (stage 1 error) or from missing physics
(moisture evolution).

### 7. Slow convergence in SF VI concentric + undisturbed-sand run

One run required 627 s vs. ~40 s for all others. The energy balance closes
(residual 1.4 × 10⁻⁷), so the result is valid, but the solver's Picard
iteration converges slowly in this geometry. This suggests a numerical
improvement is needed (e.g. a better linearisation of the conductor loss
sensitivity) before this configuration is used in a real-time application.

---

## Energy Balance Verification

The 2D FV solver closes the energy balance by construction (backward-Euler,
sparse LU). Residuals (maximum absolute energy imbalance per metre, normalised
by total generated heat per metre per timestep):

| Experiment | Residual range |
|------------|---------------|
| SF V / SF VI (all stage 3) | 3.4 × 10⁻⁸ to 1.7 × 10⁻⁷ |
| MF_IV (all scenarios) | 1.9 × 10⁻¹⁰ to 3.0 × 10⁻¹⁰ |

Apparent temperature errors are physical discrepancies, not solver artefacts.

---

## Model Limitations (Stated, Not Speculated)

| Limitation | Evidence / impact |
|------------|-----------------|
| No moisture transport | Cannot explain large sand/loam errors from first principles; documented as open |
| Concentric-annulus air conductance not valid for resting bundles | Stage 1 spread of 32 K in SF V |
| Trefoil spacing in MF_IV not published | Cable positions assumed; could affect heating pattern |
| Three cables share a small bedding section; each heats the others' local soil | Not modelled as separate thermal zones; one effective conductor temperature reported |
| Starting conditions | 30-day warm-up at first measured current; actual pre-experiment history not fully reconstructed (paper notes starting state was not steady) |
| Grout conductivity | Only k=2.5 and k=1.0 tested; true value and uncertainty range not published |
| Moisture scenario source | SF sand moisture from MF_III sensors (a different run on same soil type); MF_IV moisture from same-bedding MF_III rows; neither is a direct measurement at the heated cables |

---

## Reproducibility

```powershell
cd C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\proposal
$env:PYTHONIOENCODING="utf-8"
$env:MPLCONFIGDIR="<scratch_dir>"
python code/07_local_ground_model/reconstruct_darmstadt.py
```

Requires: `SoilSens_Ampacity_Dataset/` adjacent to `proposal/`.
Runtime: ~15 minutes on a laptop CPU (all 29 scored runs, full time series).
Plots saved to: `results/darmstadt_reconstruction_2d/`

---

## Files Produced

| File | Description |
|------|-------------|
| `results/darmstadt_reconstruction_2d/reconstruction_summary.csv` | All scored runs (stage, bias, MAE, RMSE, P90, n) |
| `results/darmstadt_reconstruction_2d/reconstruction_summary_partial_mf_iv.csv` | MF_IV subset |
| `results/darmstadt_reconstruction_2d/sf_stage1_internal_timeseries.png` | Stage 1 conductor time series |
| `results/darmstadt_reconstruction_2d/sf_stage2_external_timeseries.png` | Stage 2 pipe time series |
| `results/darmstadt_reconstruction_2d/sf_stage3_complete_timeseries.png` | Stage 3 complete time series |
| `results/darmstadt_reconstruction_2d/mf_iv_stage3_timeseries.png` | MF_IV conductor time series |
| `results/darmstadt_reconstruction_2d/ASSUMPTIONS.txt` | Full assumption list with provenance |
