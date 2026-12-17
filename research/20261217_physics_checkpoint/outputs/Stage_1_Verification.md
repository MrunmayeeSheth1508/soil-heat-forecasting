# Stage 1 verification record

Date: 17 December 2026. Repository snapshot: `b6e31bc7dfba6a46e7b47704497cd4ce39f650f2`.

## Fresh executions

Existing suite, from the repository root:

```text
python -B -m pytest soilsens/tests proposal/code/07_local_ground_model -q -p no:cacheprovider --basetemp=<chat workspace>/work/pytest_stage1
104 passed, 3 warnings in 45.47s
```

`PYTHONDONTWRITEBYTECODE=1` was set. The three warnings came from `hydro.py:156` during loam table tests: divide by zero encountered in `log10`. Tests passed; the warning was not repaired or silently removed.

The original `55_forecast_verification.py` was executed with its final output-file write redirected into the chat workspace; calculation logic was unchanged. It reported:

```text
development alpha: 4.322e-07 m2/s, 48 archived windows, 11 station medians
future-data corruption: all baseline forecasts unchanged, max difference 0.0
RECON positive control: max change 3.40 C
development-reference leakage check: PASS
hour-1 persistence alignment: PASS
periodic boundary rule: correlation 0.99968, amplitude 3.010 vs 3.0
analytic conduction test: RMS 0.0098 C
PCHIP initial-profile diagnostic: max initial error 0.692 C; h25–72 RMS 0.040 C
alpha-sensitivity control: PASS
OVERALL: ALL VERIFICATION CHECKS PASSED
```

Selected forecast metrics were recomputed directly from the saved **purged** `eval_all` prediction arrays, valid target masks and common persistence-moisture mask. All eight GRU/LightGBM variants' MAE/RMSE values agreed with their saved common-mask tables to reporting precision. Counts: 6,264,754 temperature cells and 5,619,314 moisture cells. This checks saved predictions and scoring; it is not fresh retraining.

Cached timestamps and every scaler field were inspected. The historical and purged scaler fields happen to be numerically identical at this snapshot. Thus the current inference path's historical scaler lookup is a version-coupling concern, but no numerical scaler mismatch was established here.

Actual cached periods are training 2012–2015, early-stopping validation 2016–2017 and retrospective evaluation 2018–2021. Purged counts are 14,030 / 6,674 / 17,999 / 779 for train / val / eval_all / eval_spell. The archive purging removed 39 training and 37 validation issues. See [machine-readable checks](stage1_verification.json).

## Source and result checks

- Local `HEAD` and GitHub `main` matched. GitHub returned one branch, `main`, and no issues or pull requests in the queried collections. No Git fetch, checkout, commit or push was performed.
- Inventoried 3,031 repository files including ignored/local assets, 108 ampacity files and 113 review-package files. Git tracks 1,651 files at the snapshot. Excluded Git internals, bytecode/cache directories, virtual environments and node_modules from these counts.
- Both dataset ZIPs passed ZIP integrity checking. On-disk v1.0 contains 46 non-directory files and 12 quality-flag rows; v1.1 contains 47 files and 18 quality-flag rows (17 distinct flag IDs because QF02 is repeated for two sensors).
- The real Darmstadt workbook in `proposal/data/`, the ampacity source copy and the differently named user-download copy have the same SHA-256: `8f438fee62e0895836a65414a6cc5766ed24b6977e4827fa7f75cbc1f9ce657e`.
- `ampacity/data/darmstadt_cable_experiment.xlsx` is a 279-byte HTML 403 response, not a workbook. The valid source is available elsewhere; this did not block understanding.
- Current result counts were read from JSONL records, including failures: pilot 24/24; expanded 203/360; expanded2 181/320; Phase 4–5 332/332 attempted, of which 314 have status `ok`.
- The consolidated Darmstadt master contains 66 rows: 6 MF_III, 16 MF_IV and 44 SF. The six MF_III rows are thermal-only; the coupled baseline is omitted by the `base`/`base2` selection mismatch. Table 03 is identical to this master.

The complete V4 PDF was text-read across all 98 pages. Equation-bearing pages and the primary Darmstadt geometry/long-term experiment pages were also visually inspected. No claim is made to have re-read every full literature PDF, every hourly observation or every historical simulation trajectory.

No full training or long reconstruction campaign was rerun. The 332-run engineering suite was inspected, not freshly reproduced. Source checkout status was clean after the review. The report's numerical claims explicitly distinguish fresh checks from preserved outputs.

Evidence files: [source snapshot](source_snapshot.json), [file inventory](file_inventory.csv), [external reconciliation](source_reconciliation.csv), [metric and cache checks](stage1_verification.json).
