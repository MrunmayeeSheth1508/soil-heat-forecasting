from pathlib import Path
import hashlib,json,shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/resumed_20261217';w=Path.cwd();report=b/'final_report'
final='''## Completed Darmstadt mechanism investigation — 17 December 2026

All declared calculations have finished or recorded their numerical refusal; no investigation process remains active. The final [investigation report](results/darmstadt/resumed_20261217/final_report/Darmstadt_Investigation_Report.md), [hypothesis register](results/darmstadt/resumed_20261217/final_report/Darmstadt_Hypothesis_Register.csv) and reproducibility instructions in `results/darmstadt/resumed_20261217/REPRODUCE.md` supersede the provisional checkpoint statuses below. Historical numerical values and invalidations remain preserved.

The current complete numerical suite passes **148 tests**. All **501 historical result files** remain byte-for-byte unchanged. Source references, exact executed versions, configs, accepted states, diagnostics, failures and separate score windows accompany the final verification record. Current conservative formulation: `conservative_phase_enthalpy_v5_owned_materials`; no fitted contact, global heat factor, clay fraction or conductivity multiplier is adopted as a physical default.

Completed: four complete SF V/VI scenarios (joint conductor/pipe targets, 1224 h); all 12 supplied MF IV CL/EVU/PV bed/record combinations; three-bed MF III through 840 h with closed water boundaries and separate rain-only/Epot=0 sensitivities; eleven common-temperature hydraulic controls; full 2 mm sand continuation; frozen independent contact evaluation; measured-K holdout; and the predeclared Cass/Saito transfer tests. The failed coarse Cass electrical run and failed balanced coupled continuation remain failures, not successful full-record evaluations.

The two problems remain separate and interacting. Small electrical/current-processing errors do not explain the heat deficit; the contact calibration does not transfer reliably. At measured sheath, beta=4 sand drying is 0.01547 (4 mm) / 0.01799 (2 mm), versus measured 0.10899. The literature-shaped central Cass scenario gives 0.08065 with measured sheath and evolving soil temperature, and 0.11054 with the unmeasured locked full soil-temperature field. Under electrical heating, its matched 4 mm 0–648 h drying is only 0.01699 versus 0.01031 default; full-record sheath MAE remains 18.286 C versus 21.141 C default. These are mechanism/evaluation results, not field validation or an identified clay/contact parameter.

The default full-record three-bed MF III sheath MAE is 21.145/11.362/29.886 C (6 mm); 24–648 h drying and subsequent rain/rewetting scores are preserved separately. Rain-only uses declared Epot=0 and incoming rain temperature=air, not a measured atmospheric energy balance. The balanced coupled case fails at 598.5 h near its assumed dry endpoint with a local maintained sink. The 6 mm Cass electrical case fails at 175 h for nonpositive footprint resistance; the same physics completes at 4 mm with the guard unchanged. No score from a failed/truncated run is promoted to complete evaluation.

The user authorised checkpoint pushes **only to `codex/physics-audit-corrections`**, with no merge into main. This supersedes earlier manual-push restrictions in historical text. Checkpoints so far include `323a1e0`, `61c75ec`, `ed868c5` and `c7ff160`; the final receipt records the final commit/push. No operational rating or field validation is claimed.
'''
for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
 p=r/'soilsens'/name;old=p.read_text(encoding='utf8');p.write_text('# Current physical investigation status\n\n'+final+'\n\n---\n\n# Preserved prior progress and checkpoint history\n\n'+old,encoding='utf8')
p=r/'soilsens/V4_TRACEABILITY.md';s=p.read_text(encoding='utf8');s+='''

## Final V4 physical traceability update

| V4 scope | Current evidence and limit | Level |
| --- | --- | --- |
| 16.7 hydraulic transport | Conservative liquid/vapour mass, complete implicit derivatives, local/global acceptance, owned material state; dry tail/Cass remain explicit scenarios | I / NV, not EV |
| 16.8 thermal coupling | Conservative phase-face and boundary enthalpy, vapour storage, guarded sequential coupling and rollback; no fitted source multiplier | I / NV, not EV |
| 20.11 source reconstruction | Original workbook reconciled; SF/MF IV/MF III kept separate; full available MF III 840 h uses same-run current/weather and declared geometry/initial fields | Reconstruction with source limitations |
| 20.12 experimental agreement | Large default thermal errors and inadequate electrical-heating drying remain; conditional Cass success does not transfer to complete field agreement | Not EV |
| 20.13 numerical checks | 148-test suite, full 2 mm sand case, separate locked-field timestep check, verified old/current saved-state continuation; failures remain explicit | NV for stated equations and tested intervals |
| 20.14 further physics | Primary literature reviewed; no unidentifiable film/contact/clay fit is adopted; coincident soil T, dry K, sensor support and surface forcing remain decisive missing evidence | Open physical discrepancy |
''';p.write_text(s,encoding='utf8')
resume='''# Darmstadt: completed investigation and next handoff

Use branch `codex/physics-audit-corrections`; pushes are authorised, merging main is not. Read `../results/darmstadt/resumed_20261217/final_report/Darmstadt_Investigation_Report.md` and the final verification/case register. No simulation from this investigation remains active. Earlier pause instructions and partial states are preserved as historical evidence, not pending work to restart.

The numerical suite passes 148 tests. Source snapshots and SHA-checked full states resolve execution provenance. The original 501 historical result files remain unchanged. Default solver formulation is `conservative_phase_enthalpy_v5_owned_materials`. The reduced equations preserve their conservation/acceptance contracts. Optional contact, dry tail/thermal limit and Cass diagnostics are not silently promoted to defaults.

Both problems remain unresolved in predictive field reconstruction. Contact calibration failed reliable independent transfer. Source/current arithmetic errors are too small to explain large heat deficits. Measured sheath increases drying only to 0.01547/0.01799 in the beta=4 4/2 mm cases. The predeclared Cass scenario gives 0.08065 at measured sheath, and 0.11054 under a fully locked unmeasured soil-T history; measured drop is 0.10899. Its full electrical 4 mm evaluation still has 18.286 C sheath MAE and 0–648 h drying only 0.01699. This identifies interacting thermal-field/hydraulic deficiencies without validating a particular clay or contact value.

The previously paused 2 mm case is complete to 648 h. The balanced coupled continuation failed at 598.5 h. The 6 mm Cass electrical version was refused for nonpositive footprint resistance at 175 h; the unchanged physics completes at 4 mm. All eleven common-temperature controls completed. Complete SF V/VI, all supplied MF IV records, all three MF III beds through 840 h and separate rain-only sensitivities are preserved. Primary drying and post-648 h windows must remain separate. Closed/rain-only scenarios do not constitute a measured atmospheric energy balance.

The old `hydraulic_sand/INVALIDATED_SUBSET.json` remains authoritative: cached-material contaminated controls are excluded. The recovered locked-temperature baseline has a complete 648 h state/trajectory but lost phase/energy accumulators, which remain unavailable. Resume-only diagnostics from legacy fields cover the continued segment. See actual control settings in `Hydraulic_Execution_Settings.csv`; inherited material-description strings may mention baseline beta=4 in ablations.

Reproduction instructions are in `../results/darmstadt/resumed_20261217/REPRODUCE.md`. Do not select the smallest MAE among uncertainty scenarios. Further identification needs coincident soil-temperature fields, sensor coordinates/calibration, dry-range field-material conductivity/retention and sufficient atmospheric forcing. No field validation or operational ampacity claim is supported.
'''
(r/'soilsens/docs/DARMSTADT_RESUME.md').write_text(resume,encoding='utf8')
reproduce='''# Reproduce the completed investigation

Work from the repository root on `codex/physics-audit-corrections`. Use the recorded Python environment and fresh output directories for new runs. Existing numerical results are immutable evidence. The user authorised pushes to this branch only; do not merge main.

## Verify numerical contracts and regenerate the assessment

```powershell
python -m pytest soilsens/tests proposal/code/07_local_ground_model -q
python -B soilsens/experiments/darmstadt/assess_mechanisms.py --out work/reproduced_assessment
python -B soilsens/experiments/darmstadt/write_mechanism_report.py --root . --assessment work/reproduced_assessment --out work/reproduced_report
python -B soilsens/experiments/darmstadt/verify_research_checkpoint.py --root . --out work/reproduced_verification
```

Expected: 148 tests; four SF plus twelve MF IV thermal records; eleven common-temperature hydraulic records; 54 MF III observable/window rows, including partial/refused cases explicitly labelled; 501 historical files unchanged; all executed source references resolved.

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
'''
(b/'REPRODUCE.md').write_text(reproduce,encoding='utf8')
episodes=[('rain_only_mfiii/PREFLIGHT_FAILURE.json',dict(status='failed_preflight',error='Relative root could not contain the absolute executed-runner path during source hashing; no physical timesteps executed',completed_end_h=None)),('locked_temperature/POSTPROCESSING_FAILURE.json',dict(status='failed_report_only',error='Relative input path failed relative_to(ROOT) after completing all 648 h; trajectory/state recovered separately, unavailable accumulators not invented',completed_end_h=648.))]
for name,obj in episodes:(b/name).write_text(json.dumps(obj,indent=2),encoding='utf8')
logs=b/'execution_logs_final';logs.mkdir(exist_ok=True)
for f in (w/'work/resumed').glob('*.log'):shutil.copy2(f,logs/f.name)
snap=b/'source_snapshots/final_source';files=list((r/'soilsens/src/physics').glob('*.py'))+list((r/'soilsens/experiments/darmstadt').glob('*.py'))+[r/'soilsens/tests/test_diagnostic_checkpoint.py',r/'soilsens/tests/test_darmstadt_execution_identity.py']
for f in files:
 rel=f.relative_to(r);dest=snap/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
(snap/'manifest.json').write_text(json.dumps({f.relative_to(r).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in files},indent=2),encoding='utf8')
print('Final progress, V4 traceability, handoff, reproduction guide and executed sources frozen.')
