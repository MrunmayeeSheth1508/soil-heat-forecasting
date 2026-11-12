# SoilSens Source Manifest

> Project: Dynamic Ampacity Assessment of Underground Power Cables  
> Using Soil Hydrothermal Forecasting  
> Generated: 2026-11-12

---

## Primary Data Sources

| ID | Name | URL / Access | Version / Date | Notes |
|---|---|---|---|---|
| D01 | USCRN Hourly Archive | https://www.ncei.noaa.gov/pub/data/uscrn/products/hourly02/ | 2024 download | 39 stations, 2012–2021 |
| D02 | Darmstadt cable experiment | Published in Freitas (2008) thesis + Hameyer et al. | — | Digitised from figures in workbook |
| D03 | Southwire cable specifications | Southwire Engineering Handbook | 2014 edition | 500 kcmil 15 kV XLPE, Southwire product docs |
| D04 | PG&E installation document | PG&E Underground Cable Standards | — | 30 in burial depth, 4 in Sch 40 PVC duct |
| D05 | SnoPUD installation document | SnoPUD Engineering Standards | — | Alternative installation geometry |

---

## Literature and Computation References

| ID | Citation | Used for |
|---|---|---|
| L01 | Johansen (1975). Thermal conductivity of soils. PhD thesis, Trondheim. | Soil conductivity model (C02) |
| L02 | Wilson et al. (2016). Soil texture thermal property table. | Wilson T1 lookup (C02) |
| L03 | Neher & McGrath (1957). The calculation of the temperature rise and load capability of cable systems. AIEE Trans. | Steady-state ampacity reference (C03) |
| L04 | IEC 60287. Electric cables — calculation of current rating. | Standard rating formula |
| L05 | Anders (1997). Rating of Electric Power Cables. IEEE Press. | Ampacity calculation methods |
| L06 | Hameyer et al. (2010/2011). Darmstadt coupled thermal-hydrodynamic cable experiment. | Validation target (C01/C05) |
| L07 | Freitas (2008). Thermally optimised cable systems. PhD thesis. | Darmstadt geometry reference |
| L08 | Bracale et al. (2019). IEEE Access. Dynamic thermal modelling for underground cables. | Survey context |
| L09 | Dai et al. (2019). JAMES. Soil thermodynamic models review. | Physical model context |

---

## Software and Model Versions

| Component | Version / Commit | Location |
|---|---|---|
| Radial thermal solver | Commit in repo | `proposal/code/07_local_ground_model/radial_thermal_solver.py` |
| 2D cross-section solver | Commit in repo | `proposal/code/07_local_ground_model/cross_section_thermal_solver.py` |
| Moisture transport module | Commit in repo | `proposal/code/07_local_ground_model/local_moisture_transport.py` |
| GRU V1 weights | ep17 | `soilsens/models/gru_V1.pt` |
| GRU V2–V4 weights | ep18 (cap) | `soilsens/models/gru_V{2,3,4}.pt` |
| LightGBM + scaler | — | `soilsens/models/cache/` |
| Phase 3 NPY archive | Build date in `build_info.json` | `soilsens/models/cache/build_info.json` |

---

## Reproduction Commands

```bash
# Full test suite (52 solver tests + 9 data tests)
python -m pytest proposal/code/07_local_ground_model/ soilsens/tests/ -v

# Forecast evaluation
python soilsens/scripts/evaluate_forecasts.py

# Matched 4-mode comparison
python soilsens/scripts/matched_comparison.py

# Darmstadt reconstruction
python proposal/code/07_local_ground_model/reconstruct_darmstadt.py

# Launch application
streamlit run soilsens/app/main.py
```

> [!IMPORTANT]
> Run all commands from the repository root: `C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\`
