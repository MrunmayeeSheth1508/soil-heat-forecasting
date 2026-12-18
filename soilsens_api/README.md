# SoilSens: website ↔ back end connection

This folder connects the SoilSens website (front end) to the repository's Python code (back end).
It adds files only. It changes nothing in `soilsens/` and nothing is committed.

## Run it (Windows, from the repository root)

1. Copy this `soilsens_api` folder into the repository root, next to `soilsens/`.
2. Check out the final-design branch: `git checkout codex/physics-audit-corrections`.
3. Start the server:

```powershell
python soilsens_api\soilsens_api.py
```

You can also double-click `run_soilsens.bat`.

4. Open **http://127.0.0.1:8765**. The header shows **● Live back end · GRUr_V4 · <commit>**.

The server uses only the Python standard library plus the repository's own requirements (numpy, pandas, scipy).
If PyTorch is installed, the GRU runs in PyTorch. If not, a NumPy copy of the same GRU is used. The NumPy copy matches the stored predictions within 5e-8.

## What is live

| Website part | Back-end call | Speed |
|---|---|---|
| Header badge | `GET /api/health`, which calls `design_manifest()` | instant |
| Location & date → **Live forecast** (any station, any day 2012–2021) | `GET /api/forecast`, which calls `forecast_issue(..., 'GRUr_V4')` on the archive | about 1 s |
| Soil & weather for a live day | uses the forecast above (168 h history + 72 h forecast, 5 depths) | instant |
| **Final ratings** table | `GET /api/results`, which reads `Ampacity_45_Register.csv` and the `final_design_20261218` tables | instant |
| **Final ratings** → Run rating | `POST /api/assess`, which calls `assess_final(...)` in a background worker; the page then polls `GET /api/jobs/<id>` | benchmark days are instant (cached from the repository); other days take about 5–15 min |

Ratings use the final design settings:

- `material_profile='darmstadt_sand_study'`
- `water_boundary='closed'`
- `arrangement='single_direct'`
- 250 A prior load for 96 h
- 90 °C limit
- screening or reference fidelity

As `API_UI_HANDOVER.md` requires:

- One numerical job runs at a time.
- A rating is shown as usable only when `status == 'ok'` and all three verification flags pass.
- If the soil is wet (outside the measured sand curve), the refusal is shown as **"Wet soil · future scope"**, not as a failure.

Check: a live `assess_final` run for Northgate ND on 2021-08-17 (GRU V4, screening) returned **776.3026 A**. This is identical to the repository's register value.

## Without the server

`SoilSens_Website.html` still opens on its own and shows the embedded snapshot with an **○ Offline snapshot** badge.
If the server is running on the same laptop, the file version also connects to it automatically.

## Endpoints

```
GET  /api/health      GET /api/design      GET /api/stations      GET /api/results
GET  /api/forecast?station=CO_La_Junta_17_WSW&issue=2020-08-12%2008:00&model=GRUr_V4
POST /api/assess      {"station":"CO_La_Junta_17_WSW","issue":"2020-08-12 08:00","mode":"trained_forecast","fidelity":"screening"}
GET  /api/jobs/<id>
```

`mode` is one of `fixed_reference`, `persistence`, `trained_forecast` or `observed_future`.
Results of finished jobs are cached in `soilsens/results/api_jobs/`.
