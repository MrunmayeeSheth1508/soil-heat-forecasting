# SoilSens Phase 2 — Evaluator Demo Script

**Premise:** A heat spell is approaching. We want to know how much current an underground cable at a specific site can safely carry over the next 72 hours, given what the soil is about to do.

Launch the app:

```powershell
cd C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting
streamlit run soilsens/app/main.py
```

---

## Step 1 — Examine the heat spell in the soil (Page 1)

**Goal:** show that the same weather episode looks different at different depths, and that shallow ground responds faster but also recovers faster.

1. Open **Page 1 · Soil observations** in the sidebar.
2. Station: `NE_Lincoln_8_ENE`
3. Event: `2018-05-08` (a moderate mid-spring warm episode)
4. Period: 240 h (10 days)
5. Depths: all five (5, 10, 20, 50, 100 cm)

**Observe:**
- The temperature anomaly is largest at 5 cm and decreases consistently with depth.
- Peak timing shifts later at greater depth (thermal diffusion lag).
- By 100 cm the anomaly has almost disappeared.

Scroll down to the **Research findings** panel. Read the four bullet points aloud or summarise them:

> "Heat anomalies became smaller and later with depth. A single moisture–diffusivity relationship did not transfer between stations. These results motivated forecasting observed environmental conditions rather than estimating them from a formula."

---

## Step 2 — Forecast ground conditions (Page 2)

**Goal:** show that the ML model can anticipate the temperature evolution better than naive persistence, and that adding moisture context (V3) dramatically improves moisture forecasting.

1. Open **Page 2 · Forecasts**.
2. Station: `NE_Lincoln_8_ENE`, issue date: `2018-05-08`, issue hour: `00`
3. Depth: **5 cm**, variable: **Soil temperature**
4. Toggle between **Persistence** and **GRU V3**.

**Observe:** GRU V3 tracks the warming trend better at h+24 and h+48 where persistence diverges.

5. Switch variable to **Soil moisture**, same depth.
6. Toggle between **GRU V1** (no moisture input) and **GRU V3** (with moisture context).

**Observe:** V1 flatlines near the climatological mean; V3 closely follows the observed trajectory. This is the key benefit of including current soil moisture as an input.

7. Open the **Model comparison** expander → show the MAE table.

> "Temperature: GRU beats persistence by ~47% at 5 cm. Moisture: adding current moisture (V3) cuts MAE by ~70% vs V1."

---

## Step 3 — Define the cable installation (Page 3)

**Goal:** set up the physical cable installation that will be thermally assessed.

1. Open **Page 3 · Installation**.
2. Accept the default: 240 mm² Al conductor, 1.0 m burial depth, sandy backfill (k = 1.0 W/m·K), no duct.
3. Note the displayed cross-section summary (conductor radius, insulation thickness, backfill region).

> "We are placing a medium-voltage distribution cable at 1 m depth in moderately conductive backfill — a typical urban installation."

---

## Step 4 — Run the thermal assessment (Page 4)

**Goal:** show how background mode changes the rated current, and what the cable's temperature trajectory looks like.

**Run A — Conservative static limit**

1. Open **Page 4 · Simulation & ampacity**.
2. Background mode: **Fixed 25 °C reference**
3. Station / issue: `NE_Lincoln_8_ENE`, `2018-05-08`
4. Click **Run assessment**.
5. Note I\* (≈ 518 A) and the 90 °C conductor peak.

**Run B — Forecast-informed limit**

6. Change background mode to **GRU V3 forecast**.
7. Click **Run assessment**.
8. Note I\* (≈ 573 A).

**Compare:**

> "Using the forecast actual ground temperature — which starts below 25 °C in early May — the model permits ~55 A more than a fixed worst-case reference. That is about 10% additional headroom on this mild day. The difference grows when the background is significantly cooler than 25 °C."

9. Expand the **Temperature trajectory** plot. Show that the cable reaches 90 °C at the end of the horizon for the limiting current in both cases, confirming the search is correct.

---

## Step 5 — Review evidence and export (Pages 5–6)

1. Open **Page 5 · Evidence**.
   - Show the forecast evaluation table (MAE by model and depth).
   - Show the paired difference table (V3 vs V2 improvement with 95% bootstrap CI).
   - Click through the research-finding cards.

2. Open **Page 6 · Export**.
   - Click **Download run log (CSV)** — saves the two runs just performed.
   - Show the downloaded file contains I\*, mode, background series path, timestamps.

---

## Key numbers to cite

| Quantity | Value | Source |
|----------|-------|--------|
| Temperature MAE at 5 cm, GRU V3, eval_all | 1.21 °C | `forecast_scores_expanded.csv` |
| Improvement over persistence at 5 cm | 47% MAE reduction | same |
| Moisture MAE at 20 cm, GRU V3 vs V1 | 0.013 vs 0.079 m³/m³ | same |
| Ampacity, fixed 25 °C reference | ~518 A | smoke_assess run |
| Ampacity, GRU V3 forecast | ~573 A | smoke_assess run |
| Forecast-informed headroom (this event) | ~55 A (+10%) | matched_comparison.csv |
| Radial solver time per simulation | ~0.4 s | assessment/service.py timing |

---

## Limitations to acknowledge

- **GRU V2–V4 convergence:** hit 18-epoch cap; may not be fully converged. Additional training epochs would improve these.
- **Radial solver geometry:** circular boundary at R = 2×burial depth is a steady-state resistance approximation, not a surface boundary.
- **No moisture transport:** local moisture is a prescribed scenario. Drying from cable heating is not modelled.
- **Single-cable radial only:** trefoil and multicore configurations are excluded.
- **Background modes `persistence` and `trained_forecast` produce similar I\*** for mild events; forecast advantage grows when the actual background deviates significantly from the fixed reference.
