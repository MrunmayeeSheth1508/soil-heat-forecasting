# Reproduce the completed investigation

Work from the repository root on `codex/physics-audit-corrections`. Use the recorded Python environment and fresh output directories for new runs. Existing numerical results are immutable evidence. The user authorised pushes to this branch only; do not merge main.

## Verify numerical contracts and regenerate the assessment

```powershell
python -m pytest soilsens/tests proposal/code/07_local_ground_model -q
python -B soilsens/experiments/darmstadt/assess_mechanisms.py --out work/reproduced_assessment
python -B soilsens/experiments/darmstadt/write_mechanism_report.py --root . --assessment work/reproduced_assessment --out work/reproduced_report
python -B soilsens/experiments/darmstadt/verify_research_checkpoint.py --root . --out work/reproduced_verification
```

Expected: 151 tests; four SF plus twelve MF IV thermal records; eleven common-temperature hydraulic records; 54 MF III observable/window rows, including partial/refused cases explicitly labelled; 501 historical files unchanged; all executed source references resolved.

## Full-record physical reruns

```powershell
python -B soilsens/experiments/darmstadt/full_sf_reconstruction.py --out work/new_sf
python -B soilsens/experiments/darmstadt/diagnostic_campaign.py --root . --out work/new_mfiv --stage mfiv --cases CL_baseline,EVU_baseline,PV_baseline --beds sand,silt,loam,fbf --hfine .004 --dt .5
python -B soilsens/experiments/darmstadt/audit_reconstruction.py --root . --out work/new_mfiii --cases reconciled --modes liquid_vapour --warmup-water fixed --end 840 --dt .5 --hfine .006
python -B soilsens/experiments/darmstadt/audit_reconstruction.py --root . --out work/new_mfiii_rain --cases reconciled --modes liquid_vapour --warmup-water fixed --end 840 --dt .5 --hfine .006 --surface-rain-only
python -B soilsens/experiments/darmstadt/audit_reconstruction.py --root . --out work/new_sand_4mm --cases reconciled --modes liquid_vapour --beds sand --warmup-water fixed --end 840 --dt .5 --hfine .004
python -B soilsens/experiments/darmstadt/audit_reconstruction.py --root . --out work/new_sand_cass_4mm --cases reconciled --modes liquid_vapour --beds sand --warmup-water fixed --end 840 --dt .5 --hfine .004 --sand-cass-clay .01
```

The Cass clay fraction is a predeclared unmeasured scenario, not an inferred optimum. Rain-only has Epot=0 and rain temperature=air; no complete atmospheric energy balance is claimed. The 6 mm Cass version failed the footprint-resistance guard and is preserved separately. Current rerun source identities may differ from historical runner versions after provenance-only fixes; exact executed sources are archived by SHA.

## Hydraulic isolation

```powershell
python -B soilsens/experiments/darmstadt/locked_temperature_hydraulics.py --out work/new_locked --field soilsens/results/darmstadt/mechanism_20261217/locked_temperature/temperature_field.npz --dt 1 --modes baseline,beta1,beta0,no_vapour,balanced,head_boundary,no_gravity,retention_mualem,thermal_liquid,beta1_no_liquid,cass_0p01
python -B soilsens/experiments/darmstadt/diagnostic_campaign.py --root . --out work/new_cass_sheath --stage hydraulic --cases dry_endpoint_cass_0p01 --beds sand --hfine .004 --dt .5
```

The full-temperature history is unmeasured conditional conduction driven by observed sheath. The common-temperature water/energy budgets include explicit distributed thermostat exchange. It is not an electrical prediction.

For legacy fine/balanced continuation, use `diagnostic_campaign.py --resume-state ... --resume-progress ... --resume-sha ...` with the exact original case, dt and grid. Original SHA values are in `mechanism_20261217/PAUSED_AT_USER_REQUEST.json`. One-step old/current source equivalence is recorded in `continuation_equivalence.json`. Do not reassemble missing legacy phase/energy accumulators from a scalar probe; those remain unavailable. Full new checkpoint format also validates settings and restores balance/source accounting.

## Evidence boundaries

Retain raw failed/preflight cases, `hydraulic_sand/INVALIDATED_SUBSET.json`, source snapshots, original workbook, original result manifests and all prior commits. Do not mix full-period scores with a failed prefix or combine the 0–648 h drying endpoint with the wet 840 h endpoint. The complete physical discrepancies and the next identifying measurements are stated in the report.


## Transaction implementation correction

Physical formulation is unchanged; implementation revision is `all_exits_restore_v2`. The original coarse failed final state is explicitly inadmissible and must not be restored; use its valid periodic checkpoint or the corrected transaction-verification rerun. Numerical equivalence and valid failure cleanup are checked with:

```powershell
python -B soilsens/experiments/darmstadt/verify_transaction_replays.py --root .
```

This verifies complete default/Cass 840 h CSV trajectories against the preserved implementation, the same coarse guard refusal and admissibility of its corrected final state. See `Transaction_Contract_Verification.json`.
