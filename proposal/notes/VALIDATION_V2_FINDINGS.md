# Validation v2, revision 1 (corrected after independent review)

Script: `code/03_darmstadt_validation_v2/validate_v2.py` (revision 1). Outputs: `results/darmstadt_validation_v2_rev1/`.
Kept as evidence and **not edited**: revision 0 (`validate_v2_rev0_first_run.py`, `results/darmstadt_validation_v2/`) and the original v1 scripts/results (superseded).

Error = model − measured (°C); **negative = model colder**. "Quasi-steady" rows only, unless stated.

> [!IMPORTANT]
> Revision 0 of this note contained statements that the review showed to be wrong or unsupported. They are **withdrawn**:
> (1) "sand −1.8 °C" presented as accuracy; (2) "even the dry end of the lab curve cannot explain loam"; (3) "required resistivity matches the curve, so drying is supported for sand"; (4) the quasi-steady filter lacked a coverage requirement; (5) invalid moisture still produced calculated temperatures; (6) the VI mismatch was attributed to the outer soil without separating the interior. Each is addressed below.

## Review points and what was done

| # | Review finding | Response in revision 1 |
|---|---|---|
| 1 | −1.8 °C is a signed mean; MAE 10.9, RMSE 12.7, P90 21.9 for 493 of 4,657 rows | Every row now reports **MAE, RMSE, P90 absolute error and the share of loaded rows**. Under the stricter rules below, sand has MAE 18.7 (n = 167, 3.6 % of loaded rows) |
| 2 | "dry end" was the 5th percentile of sampled coordinates, not the driest point | Scenario split: *lower edge of the dense part of the curve* vs the *driest curve point* (an isolated point separated by a large gap). Loam: ρ 81 vs 234 °C·cm/W; the inferred 134–182 lies **between** them |
| 3 | `rho_eff` is an inferred effective parameter | Renamed `rho_eff_inferred`; documented as absorbing every model error; no longer used as support for a mechanism |
| 4 | Quasi-steady filter lacked coverage | Window must span ≥ 23.5 h, contain **no gap > 1 h**, current relative std < 3 %, **temperature range inside the window < 1.0 °C**, endpoint drift < 0.5 °C, and no invalid-moisture row. Unit tests: a 3 h gap rejects a window; an inner excursion with equal endpoints rejects a window |
| 5 | Invalid moisture still scored | Rows with θ ≤ 0, outside the curve range, or **inside a curve gap (neighbouring points > 2 percentage points apart)** are excluded from observation-driven scores and counted |
| 6 | Isolate the duct interior | Added an *internal-only* diagnostic using the measured pipe temperature as the boundary |

## Results (revision 1, quasi-steady)

| Case | n (of loaded rows) | Signed | MAE | RMSE | P90 | Measured / model mean |
|---|---|---|---|---|---|---|
| MF_III sheath **silt** | 1,699 (36 %) | −17.6 | 17.6 | 17.7 | 18.4 | 47.2 / 29.5 |
| MF_III sheath **sand** | **167 (3.6 %)** | **−18.7** | 18.7 | 18.9 | 22.1 | 51.9 / 33.2 |
| MF_III sheath **loam** | 1,321 (28 %) | −38.1 | 38.1 | 38.2 | 39.4 | 72.6 / 34.5 |
| MF_IV silt (undisturbed θ 0.27 … dense-curve lower edge θ 0.13) | 3,980 | −10.7 … −5.2 | 10.7 … 5.2 | – | 11.3 … 5.8 | 50.9 / 40.2 … 45.8 |
| MF_IV sand (undisturbed θ 0.118 … θ 0.041 … near-cable θ 0.019, **inside curve gap**) | 2,629 | −22.1 … −9.8 … +31.4 | – | – | 23 … 11 … 33 | 66.5 / 44.4 … 56.8 … 97.9 |
| MF_IV loam (θ 0.29 … dense lower edge 0.19 … driest point) | 1,085 | −34.7 … −28.2 … **+71.7** | – | – | 35 … 29 … 75 | 81.7 / 47.0 … 53.5 … 153.4 |
| MF_IV fluidized backfill (median θ 0.26 … lower edge 0.13) | 3,942 | −2.8 … +4.7 | 2.8 … 4.7 | – | 3.8 … 5.7 | 45.3 / 42.5 … 50.0 |
| SF V conductor, air interior upper bound (cond.+rad., no convection) | **53 (0.4 %)** | −7.3 (θ 0.12) / −2.7 (θ 0.05) | 7.3 / 2.7 | – | 9.2 / 4.7 | 73.1 / 65.8 / 70.4 |
| SF V pipe surface (ground only) | 53 | −4.7 / −0.9 | 4.7 / 1.0 | – | 6.0 / 2.3 | 24.4 / 19.7 / 23.4 |
| SF V **internal only** (measured pipe T as boundary) | 53 | **−1.2** | 1.2 | 1.2 | 1.5 | 73.1 / 71.9 |
| SF VI conductor, grout by conduction | 869 (7 %) | −12.1 / −8.7 | 12.1 / 8.7 | 12.3 / 8.9 | 14.1 / 10.6 | 41.9 / 29.8 / 33.2 |
| SF VI pipe surface (ground only) | 869 | −4.1 / −0.8 | 4.2 / 2.1 | – | 5.9 / 2.9 | 22.3 / 18.2 / 21.5 |
| SF VI **internal only** | 869 | **−6.9** | 6.9 | 6.9 | 7.1 | 41.9 / 35.0 |

(Blank cells were not tabulated here; all values are in `validation_v2_summary.csv`.)

## What can and cannot be concluded

**Sand (MF_III).** The measured sand moisture produces an average bias of about −19 °C with errors of 22 °C at the 90th percentile on the 167 rows that pass. Of 4,657 loaded sand rows, 2,370 (51 %) have **invalid moisture**: negative readings (150) or readings in the lab-curve gap below 2.4 % where the curve has no data. The earlier "required 148 vs curve 141" agreement came from a different, looser row selection and **does not hold** under the stricter rules (inferred 111 vs curve 65 °C·cm/W). The data show that the near-cable sand dries (θ reaches about 0 % while sheath temperature rises), but the model cannot reproduce the temperature record from the lab curve, because most dried states lie in a gap of that curve. **Not established: that drying explains the sand record.**

**Loam.** At the measured moisture (θ ≈ 0.28) and at the lower edge of the dense part of the lab curve (θ 0.19, ρ 81) the model is 28–38 °C too cold. The curve also contains a driest point (ρ 234, θ ≈ 0.0004), where the model is 72 °C too hot, and nothing between θ 0.0004 and 0.18. The inferred effective ρ (134–182) lies between the two. **The earlier claim that loam cannot be explained even at the dry end is withdrawn. Its explanation is unresolved; drying is neither excluded nor supported.**

**Silt and fluidized backfill.** MF_IV silt is within 5–11 °C and fluidized backfill within 3–5 °C across the moisture scenarios, but these scenarios come from sensors of a different run, so closeness is **consistent with, not proof of, the material curves**. MF_III silt is worse (−17.6) than MF_IV silt; the extra gap is consistent with the unmodelled second trefoil, which is an inference.

**Duct V.** Modelling the air interior removes most of the earlier error. With the measured pipe temperature as boundary, the conductor error is **−1.2 °C** (interior resistance inferred 0.547 vs modelled 0.530 K·m/W), but only **53 rows** qualify, so this is weak evidence.

**Duct VI.** The measured conductor-to-pipe rise averages 19.6 °C; the grout-by-conduction model gives 12.7 °C, a **6.9 °C internal deficit**. Of the 8.7–12.1 °C conductor error, the ground part (pipe-surface error −0.8 to −4.1) is smaller than the interior part. Inferred interior resistance is 0.159 vs 0.045 K·m/W modelled, equivalent to an effective grout conductivity near 0.7 instead of 2.5 W/(m·K). **This effective value is inferred, not measured**; plausible causes (grout dryness or cracking, contact, off-centre cable bundle, bundle geometry) are untested.

**Moisture-scenario spread.** In sand, the model result changes by about 53 °C between the undisturbed-moisture and near-cable-moisture cases (−22 vs +31). That shows how strongly the answer depends on the moisture state assumed; it is not evidence of which state occurred.

## Model status
V2 is a better **diagnostic** quasi-steady model with homogeneous effective surroundings. It is not a validated dynamic cable model and does not contain the explicit backfill–native-soil transient system. The built-in tests establish internal consistency (zero load, monotonicity, round trips, unit and gap guards, coverage-filter behaviour), not experimental accuracy. The cross-check against an "IEC touching-trefoil" expression uses a formula **recalled from the standard and not verified against its text**; it is a plausibility check only (within 4.6 %), not evidence of IEC compliance.

## Limitations still present
Quasi-steady; config II has two trefoils and the second is not modelled; trefoil coordinates, 18 mm conductor diameter, XLPE/PE resistivities, emissivity 0.9 are inferred or assumed; moisture sensors are about 10 cm from the cables; MF_IV and the duct sheet have no moisture sensors (scenarios come from MF_III sensors of another run); ambient is the undisturbed 0.8 m soil temperature; natural convection in the air duct is omitted; the sand near-cable scenario was added after a first run; the quasi-steady selection cuts duct V to 53 rows. This code has had one independent review but no replication on separate data.

## Consequence for the project
These results are diagnostics. They give **no basis for a project change or for turning the discrepancies into a novelty claim.** The proposal text should say: after correcting the mappings, units, currents and duct model, a quasi-steady model is within about 3–11 °C for fluidized backfill and silt (MF_IV) and for duct V, but loam (−28 to −38 °C), MF_III sand and silt (−18 °C) and duct VI (−7 to −12 °C) remain unexplained; the next step is a transient model with explicit backfill and native-soil regions, a cable-to-pipe interior diagnostic for VI, and moisture treated with the lab-curve gaps in mind.
