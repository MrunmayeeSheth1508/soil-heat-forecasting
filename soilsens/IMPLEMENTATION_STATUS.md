# SoilSens Phase 2 — Implementation Status

_Last updated: 2026-11-12_

---

## What is implemented and tested

### Data layer (`soilsens/src/data/loader.py`)

| Capability | Status |
|-----------|--------|
| Load 39-station phase3 hourly archive (NPY, 2012–2021) | ✅ tested |
| Column layout: SM cols 10-14 (m³/m³), ST cols 15-19 (°C), rainfall col 6 (mm/h) | ✅ confirmed |
| `available_stations()` — returns 39 stations | ✅ |
| `load_event_inventory()` — 1,802 primary heat spells | ✅ |
| `load_issue_inventory()` — 1,907 forecast issues | ✅ |
| `load_forecast_scores()` — reads evaluation CSVs | ✅ |

**Known boundary:** the 131-station `multistation_npz/` archive covers only 2019-2021 and 18 stations lack soil probes. It is not used by the Phase 2 app.

---

### Soil analysis (`soilsens/src/soil_analysis/analysis.py`)

| Capability | Status |
|-----------|--------|
| `events_for_station()` — filter heat spells by station | ✅ |
| `peak_metrics()` — peak anomaly, timing, persistence by depth | ✅ |
| `depth_response_summary()` — mean peak anomaly 3.71→3.23→2.67→1.86→1.19 °C at 5→100 cm | ✅ verified against data |
| Four research findings stated from real data (not asserted from literature) | ✅ |

**Research findings (data-derived, not claimed beyond this dataset):**
1. Heat anomalies became smaller and peaked later with depth (5 cm peak: 3.71 °C mean; 100 cm: 1.19 °C).
2. A single moisture–diffusivity relationship did not transfer consistently between stations.
3. These findings motivated forecasting observed environmental conditions rather than estimating them from a formula.
4. Sand-dominated stations showed faster drying; a simple uniform relationship did not capture this.

---

### Forecast models (`soilsens/src/forecasting/`)

#### Dataset (`data.py`)
| Item | Detail |
|------|--------|
| Input variants | V1: 25 features (temperature history), V2: 27 (+ rainfall), V3: 37 (+ current moisture), V4: 47 (+ moisture history) |
| Leakage/integrity tests | 9/9 pass (target never in input; scaling from train years only; no future time steps) |
| Split sizes | train=14,069, val=6,711, eval_all=17,999, eval_spell=779 issues |

#### GRU (`train.py`, `inference.py`)
| Variant | Stopped at | Note |
|---------|-----------|------|
| V1 | epoch 17 (early stopping) | Converged |
| V2 | epoch 18 (cap) | May not be fully converged — **stated limitation** |
| V3 | epoch 18 (cap) | May not be fully converged — **stated limitation** |
| V4 | epoch 18 (cap) | May not be fully converged — **stated limitation** |

Weights: `soilsens/models/gru_V1.pt` through `gru_V4.pt`

#### LightGBM (`baselines.py`)
- Anchor-lead approach (8 anchors, interpolated to full h1-72 lead set) — documented adaptation
- `eval_set` deprecation warnings present but non-fatal (cosmetic)

#### Evaluation results (eval_all, temperature MAE averaged h1-72)

| Model | 5 cm | 10 cm | 20 cm | 50 cm | 100 cm |
|-------|------|-------|-------|-------|--------|
| GRU V1 | 1.221 | 0.950 | 0.637 | 0.301 | 0.159 |
| GRU V3 | 1.209 | 0.915 | 0.612 | 0.293 | 0.155 |
| LGBM V1 | 1.451 | 0.994 | 0.636 | 0.290 | 0.155 |
| Persistence | 2.288 | 1.549 | 0.850 | 0.392 | 0.231 |

#### Evaluation results (eval_all, moisture MAE averaged h1-72)

| Model | 5 cm | 10 cm | 20 cm | 50 cm | 100 cm |
|-------|------|-------|-------|-------|--------|
| GRU V1 (no SM) | 0.072 | 0.079 | 0.079 | 0.070 | 0.067 |
| GRU V3 (SM context) | 0.009 | 0.011 | 0.013 | 0.012 | 0.021 |
| Persistence | 0.005 | 0.007 | 0.010 | 0.013 | 0.018 |

Adding current moisture (V3) reduces moisture MAE by ~83% at 5 cm vs V1. Temperature improvement from V3 vs V2 is small (0.005 °C at 20 cm; CI includes zero).

---

### Physics adapter (`soilsens/src/physics/adapter.py`)

| Capability | Status |
|-----------|--------|
| Four background modes: `fixed_reference`, `persistence`, `trained_forecast`, `observed_future` | ✅ |
| Interpolates background T to burial depth (linear, within [5,100] cm measured range) | ✅ |
| Refuses burial depths outside measured range — no silent extrapolation | ✅ |
| `observed_future` always labelled retrospective diagnostic | ✅ |

---

### Assessment service (`soilsens/src/assessment/service.py`)

| Capability | Status |
|-----------|--------|
| End-to-end pipeline: forecast → adapter → build_cfg → simulate → current search → verify | ✅ smoke tested |
| Independent +1 A verification of I\* | ✅ |
| SQLite run registry with per-run config/result/trajectory files | ✅ |

**Smoke test results (NE_Lincoln_8_ENE, 2018-05-08):**

| Background mode | I\* (A) | Peak T (°C) | Verified |
|----------------|---------|------------|---------|
| fixed_reference (25 °C) | 517.7 | 90.0 | ✅ |
| persistence | 573.3 | 90.0 | ✅ |
| trained_forecast (GRU V3) | 573.2 | 90.0 | ✅ |
| observed_future | 573.2 | 90.0 | ✅ |

> **Interpretation:** For this mild May event, the actual background temperature was well below 25 °C. The forecast-informed modes provide ~55 A additional headroom. This number is specific to this event and installation; it is not a universal estimate.

---

### Streamlit app (`soilsens/app/main.py`)

| Page | Status |
|------|--------|
| 1 Soil observations | ✅ loads, plots depth curves, shows research findings |
| 2 Forecasts | ✅ loads GRU/LGBM/persistence, comparison table |
| 3 Installation | ✅ installation config controls |
| 4 Simulation & ampacity | ✅ assessment pipeline, temperature trajectory plot |
| 5 Evidence | ✅ evaluation tables, finding cards |
| 6 Export | ✅ run log download |

AppTest smoke test: 0 exceptions, 0 errors across all 6 pages.

> **Note:** AppTest only checks page load without button presses. Page 4 "Run assessment" button requires real browser interaction to exercise end-to-end. Verify this manually in a browser before a live demo.

---

### Physical solvers (`proposal/code/07_local_ground_model/`)

| Component | Status | Tests |
|-----------|--------|-------|
| `radial_thermal_solver.py` | ✅ complete | 46/46 pass |
| `cross_section_thermal_solver.py` | ✅ assembly working; `Model` class has step-by-step interface | 6 step-interface tests added |
| `evaluate_mf_iii_coupled.py` | ✅ updated to use Model step interface | requires coupling run |

---

## Known limitations and open items

### Numerical / solver

| Item | Status |
|------|--------|
| GRU V2–V4 hit 18-epoch cap (may not be fully converged) | Stated limitation; raising epochs to 25–30 would help |
| `R_far = 2×L` is a radial steady-resistance approximation — not an exact surface boundary | Stated in solver docstring |
| No explicit convergence failure path in temperature-dependent loss iteration | Open |
| Energy balance test checks discrete bookkeeping; enthalpy integral not separately verified | Open |
| LightGBM `eval_set` deprecation warnings | Non-fatal; fix by replacing with `eval_X`/`eval_y` API |

### Physical model

| Item | Status |
|------|--------|
| No moisture transport — local moisture is a prescribed scenario | By design for this stage; stated |
| Radial model only: single cable, circular backfill equivalent | Trefoil/multicore excluded; stated |
| No dry-out time output | Correct — moisture transport is absent |
| Sand-station drying behaviour not reproduced | Stated research finding |

### Application

| Item | Status |
|------|--------|
| App page 4 "Run assessment" button not tested by AppTest | Manual browser test required |
| Do not retrain inside UI — load saved weights only | Enforced |
| GRU weights (~100 MB total) — consider git-lfs before pushing | Open |

---

## What is intentionally outside this prototype

- Trefoil and multicore cable configurations through the radial model (geometry mismatch)
- Interactive 2D temperature map with time slider (needs 2D solver step interface — now implemented)
- Moisture evolution maps (requires moisture transport, not yet modelled)
- Station-wide ampacity comparison (beyond scope of single-event demo)
- Drying time claims (require moisture transport evidence)
