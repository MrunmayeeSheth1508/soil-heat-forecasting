# Validation v2 findings (corrected sensor mapping, units, currents, duct model)

Script: `code/03_darmstadt_validation_v2/validate_v2.py`  Outputs: `results/darmstadt_validation_v2/` (`validation_v2_summary.csv`, per-case CSVs, `sensors_used.csv`).
The earlier scripts and results (`code/03_darmstadt_validation/`, `results/darmstadt_validation/`) are kept unchanged as evidence and are **superseded** by this note.

Error = model − measured, in °C. **Negative = model colder than measured.** Rows are *quasi-steady* only (current relative std < 3 % over 24 h, measured drift < 0.5 °C/24 h, I > 50 A), a rule fixed before comparing.

## What the corrected script does differently
Explicit sensor IDs (printed and asserted); % → m³/m³ with range assertion and no silent clipping or 0.20 fallback; conductivity from the **measured lab curve of the same bedding**; each configuration's **own current**; duct centre = lower edge − OD/2; MV150 loss model per the paper (open screen, < 20 V: conductor loss only, skin+proximity from Table 3), with insulation T1 and jacket T3; trefoil earth resistance by line-source superposition with images (within 4.6 % of the IEC touching-trefoil expression); duct interior modelled (air bounded, grout by conduction). Built-in tests: zero load returns ambient, monotonicity, single-cable limit, round trips, duct sign, unit guard, IEC cross-check. One test caught an inconsistency in my first version, which was fixed before any number was used.

## Results (quasi-steady)

| Case | n | Model − measured (°C) | Measured / model mean (°C) | Soil resistivity the data require vs lab curve at the used moisture (°C·cm/W) |
|---|---|---|---|---|
| MF_III config II sheath, **sand** (own moisture, mean θ 0.049) | 493 | **−1.8** (MAE 10.9) | 61.1 / 59.2 | 148 required vs 141 curve |
| MF_III config II sheath, **silt** (θ ≈ 0.31) | 2,322 | −17.6 | 47.2 / 29.6 | 110 vs 51 |
| MF_III config II sheath, **loam** (θ ≈ 0.28) | 2,035 | **−37.9** | 72.5 / 34.6 | 181 vs 68 |
| MF_IV conductor, **fluidized backfill** (curve median, θ 0.26) | 4,021 | −2.8 | 45.3 / 42.5 | 64 required |
| MF_IV conductor, silt (θ 0.27 … dry end 0.12) | 4,273 | −10.8 … −4.9 | 50.9 / 40.2 … 46.0 | 76 required |
| MF_IV conductor, **sand** (undisturbed θ 0.118 … near-cable θ 0.019) | 3,637 | **−22.1 … +31.8** | 66.5 / 44.4 … 98.3 | 107 required (curve 62 … 161) |
| MF_IV conductor, loam (θ 0.29 … dry end 0.185) | 3,611 | −34.7 … −27.8 | 81.7 / 47.0 … 53.9 | 134 required (curve 67 … 82) |
| SF V conductor, interior air (conduction + radiation, no convection), native sand θ 0.12 / 0.05 | 1,759 | −8.3 / −3.2 | 78.5 / 70.3 / 75.3 | – |
| SF V pipe surface (ground only, independent of interior) | 1,759 | −6.2 / −2.0 | 26.7 / 20.5 / 24.7 | 87 required vs 61–77 |
| SF VI conductor, grout by conduction | 1,357 | −18.4 / −13.5 | 55.7 / 37.3 / 42.1 | 120 required |
| SF VI pipe surface | 1,357 | −7.1 / −2.6 | 28.4 / 21.3 / 25.8 | 85 required vs 61–77 |

## Compared with the earlier saved results

| | Earlier (mapping errors) | Now |
|---|---|---|
| MF_III | −52 % (silt data vs sand model, % as fraction) | sand −1.8 °C; silt −17.6; loam −37.9 |
| SF V | −68 % | −8.3 / −3.2 °C once the duct interior is modelled; the lower bound without it is −50 °C, so most of the earlier gap was the missing interior |
| SF VI | −39 % (V's current used) | −18.4 / −13.5 °C using VI's own current |
| MF_IV | −21 % to −51 % | −3 to −11 °C for fluidized backfill, silt, sand (dry end); loam −28 to −35 °C |

## What can and cannot be concluded
- **Supported:** for sand, the data are consistent with drying near the cable. The resistivity the measurement requires (148) matches the lab curve at the measured near-cable moisture (141). In MF_IV the sand run lies between the undisturbed-moisture case (−22 °C) and the near-cable-dried case (+32 °C).
- **Supported:** a duct interior must be modelled. Without one, V is wrong by about 50 °C.
- **Not explained:** loam is under-predicted by 28–38 °C in both MF_III and MF_IV even at the dry end of its lab curve, while its moisture stays near 28 %. Silt in MF_III is −17.6 vs −5…−11 in MF_IV; the extra gap is consistent with the second trefoil (not modelled) but this is an inference. Grouted duct VI is cooler than measured by 13–18 °C.
- **Not established:** that every earlier large error was caused by drying. It was not.

## Limitations of v2 (still present)
Quasi-steady, no thermal capacitance; config II has two trefoils and the second one is **not** modelled (spacing only in paper figures); trefoil coordinates, 18 mm conductor diameter, XLPE/PE resistivities and emissivity 0.9 are inferred or assumed; moisture is measured about 10 cm from the cables and MF_IV and SF have **no** moisture sensors, so their moisture values are labelled scenarios from MF_III sand/silt/loam sensors of a different run; ambient is the undisturbed 0.8 m soil temperature; natural convection in the air duct is omitted; the scenario list was fixed in code but the sand near-cable label was added after a first run showed the sand sensors differ. This code has not been independently reviewed.
