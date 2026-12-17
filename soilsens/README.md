# SoilSens Phase 2 — Historical Launch Guide

> **Current research models:** [MODEL_ARTIFACTS.md](MODEL_ARTIFACTS.md) identifies the corrected three-seed V1–V4 campaign, all checkpoints/predictions and the selected `GRUr_V4` model. Use `codex/physics-audit-corrections`; main retains the earlier state. [Final design/results](results/final_design_20261218/FINAL_DESIGN_RESULTS.md) and [API handover](results/final_design_20261218/API_UI_HANDOVER.md) govern the consolidated research implementation.
>
> This launch guide is historical. Its `models/gru_V*.pt` files and training commands describe the original single-seed family and legacy UI, not the current corrected campaign. Learned moisture has not consistently beaten persistence; see current results. No UI changes are included in this update.

## Quick start

```powershell
cd C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting
streamlit run soilsens/app/main.py
```

The app opens at **http://localhost:8501** in your browser.
All trained models and evaluation tables are already on disk — no retraining needed.

---

## Prerequisites

Python 3.12, all packages in `requirements.txt`.

```powershell
pip install -r requirements.txt
```

Confirm the models exist before launching:

```powershell
Get-ChildItem soilsens\models\gru_V*.pt
```

You should see `gru_V1.pt` through `gru_V4.pt`.

---

## If models are missing (first-time setup)

Run these once, in order, from the repository root:

```powershell
# 1. Build and cache the forecast dataset splits
python -m soilsens.src.forecasting.train build

# 2. Train GRU variants (takes ~20–60 min on CPU)
python -m soilsens.src.forecasting.train gru V1 V2 V3 V4

# 3. Train LightGBM baselines and generate evaluation tables
python soilsens/scripts/evaluate_forecasts.py
```

Then launch the app as above.

---

## Five-page demo sequence

| Page | What to do |
|------|-----------|
| **1 Soil observations** | Select a station (e.g. `NE_Lincoln_8_ENE`), pick the 2018-05-08 heat spell, observe depth attenuation of the temperature anomaly |
| **2 Forecasts** | Same station, same date — compare GRU V3 against persistence; note moisture forecast improves with V3/V4 |
| **3 Installation** | Accept defaults or adjust conductor size, burial depth, backfill |
| **4 Simulation & ampacity** | Choose background mode (try *Fixed 25 °C* then *GRU V3 forecast*); press **Run assessment**; compare I\* |
| **5 Evidence** | Review evaluation tables and research findings |
| **6 Export** | Download the run log as CSV |

Full scripted walkthrough: [`DEMO_SCRIPT.md`](DEMO_SCRIPT.md)

---

## Running tests

```powershell
# Forecast data integrity (9 tests)
python -m pytest soilsens/tests/test_forecast_data.py -v

# Radial thermal solver (46 tests)
python -m pytest proposal/code/07_local_ground_model/ -v

# App page smoke test (0 exceptions across all 6 pages)
python soilsens/scripts/test_app_pages.py
```

---

## Matched comparison script

Runs all four background modes under identical installation and reports I\* side by side:

```powershell
python soilsens/scripts/matched_comparison.py
```

Output: `soilsens/results/matched_comparison.csv`

---

## Repository layout

```
soil-heat-forecasting/
  data/                     raw USCRN phase3 hourly archives (39 stations)
  proposal/code/            physical solver library (radial + 2D)
    07_local_ground_model/
      radial_thermal_solver.py
      cross_section_thermal_solver.py
  soilsens/                 Phase 2 package
    app/main.py             Streamlit application (6 pages)
    src/
      data/loader.py        station/event/forecast-score loading
      soil_analysis/        heat-spell metrics and research findings
      forecasting/          GRU + LightGBM training, inference, evaluation
      physics/adapter.py    forecast-to-cable background adapter
      assessment/service.py end-to-end assessment pipeline + run registry
      evaluation/           paired difference tables
    models/                 saved GRU weights + scaler
    results/forecast/       evaluation CSVs (scores, by-lead, paired diffs)
    results/runs/           per-run saved configs, trajectories, registry.sqlite
    scripts/                standalone analysis scripts
    tests/                  pytest suite
  IMPLEMENTATION_STATUS.md  detailed capability and limitation log
  DEMO_SCRIPT.md            evaluator walkthrough
```
