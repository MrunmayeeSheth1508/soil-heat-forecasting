# Stage 2 verification record

Audit date: 17 December 2026. Repository: `C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting`. Local HEAD and GitHub `main`: `b6e31bc7dfba6a46e7b47704497cd4ce39f650f2`.

This record supports the [physical solver audit](Stage_2_Physics_Numerics_Audit.md). It distinguishes controlled diagnostic evidence from experimental reconstruction and calibration. No solver correction was applied.

## Existing verification baseline

The unchanged physics subset returned **88 passed, 3 warnings in 16.86 seconds**. The warnings arise from `log10` evaluation of an underflowed loam hydraulic continuation branch in `hydro.py:156` during three table tests. They were retained, not suppressed in the pytest run. See [captured output](Stage_2_Existing_Physics_Tests.txt).

The command ran from the audit workspace, with bytecode writing disabled and pytest's cache redirected into that workspace:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
python -B -m pytest `
  'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\proposal\code\07_local_ground_model' `
  'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\tests\test_hydro.py' `
  'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\tests\test_hydro_tables.py' `
  'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\tests\test_coupled.py' `
  'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting\soilsens\tests\test_numerics_fixes.py' `
  -q -o cache_dir=work/stage2/pytest-cache
```

This subset includes the legacy explicit moisture tests because those tests reside in the thermal solver folder. Their passing result is not evidence that the current implicit coupled implementation conserves energy.

## Controlled diagnostic index

The [archive](Stage_2_Diagnostics.zip) contains the two scripts, their separate raw results, the initial source manifest and a README with extraction/running instructions. Extract into an audit workspace and run from its root. `diagnostics.py` has a `ROOT` constant for the repository; change that constant only if the source checkout is relocated.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
python -B work/stage2/diagnostics.py
python -B work/stage2/extra_diagnostics.py
```

The combined [result JSON](Stage_2_Diagnostic_Results.json) contains **22 diagnostic groups**, with no unexpected harness errors. A group may contain multiple temperature/mesh/options cases. Scripts use original solver/test-helper imports and write only diagnostic results in `work/stage2/`. The archive does not contain altered solver sources or replacement project results.

| ID | Method and scope | Observed evidence | Finding |
|---|---|---|---|
| D01 | Sealed single cell; compare full water state at 20°C and 80°C. | Liquid unchanged; reported residual zero; total state gains 3.69236e−5 kg/m. | F02 |
| D02 | Closed two-cell vapour redistribution, fixed nonuniform T, storage disabled. | Net heat source −0.613565 W/m despite negligible net liquid change. | F01 |
| D03 | Inspect equal-head/equal-T vertical vapour face operator. | Nonzero inherited gravity component −1.34278e−16 m³/(s m). | F04; small magnitude in this case. |
| D04 | Compare harmonic combined and separately harmonic phase conductances. | Large differences for opposite permeabilities and broad sand state pairs. | F05; comparison does not prove either averaging choice is wrong. |
| D05 | Uniform 60°C/reference head at a hydraulic boundary with thermal-liquid effect. | Nonzero boundary water flow, equivalent −3.59678 mm/h. | F06; option is off by default. |
| D06 | Central finite difference of whole hydraulic residual. | Relative Jacobian error 2.95e−11 liquid-only; 3.78e−4 with vapour. | F07 |
| D07 | Same nonuniform moisture, heated liquid-only model with/without balancing. | Balanced maximum moisture change zero; unbalanced 0.0374855 m³/m. | F08; interpretation/maintained-source limitation. |
| D08 | Standalone 2D low/default/high Picard counts; guarded API comparison. | One iteration returns; guarded API raises; default four differs by −6.144°C. | F09; demanding manufactured high-current case. |
| D09 | Change local soil moisture and compare derived footprint correction. | Stored correction/G_surf unchanged although defining ring conductivity changes. | F10 |
| D10 | Force one thermal failure after surface accounting, then allow retry. | One accepted hour records twice the prescribed infiltration. | F11; explicitly injected failure. |
| D11 | Mock known monotone temperature response; force numerical failure above 100 A. | `ok` at 99.9023 A although true thermal limit is 264.575 A. | F12; isolates search logic, not a measured field limit. |
| D12 | Mock coarse/fine temperature disagreement. | `ok` despite refined 101.8558°C exceeding 90°C after six shrinks. | F13; isolates final acceptance logic. |
| D13 | Calculate exact clear distance from generated two-trefoil coordinates. | Requested 0.20 m clear becomes 0.165913 m. | F14 |
| D14 | Constant-capacity radial run with history and assessment windows. | Enthalpy report differs 92.4–99.7%; issue-time reported storage is nonzero. | F17; interval/reporting defect rather than variable-Cv evidence. |
| D15 | Recompute model AC resistance at 90°C against supplied Southwire value. | 0.128637 versus 0.14108 ohm/km, −8.82%. | F15; source interpretation must be resolved before changing heat. |
| D16 | Request nondivisible integration horizons. | Coupled ends 0.9 h; radial ends 0.833333 h for requested 1 h. | F18; default divisible horizons not implicated by this example. |
| D17 | Closed adiabatic coupled model; zero electrical heat; evolve moisture-dependent capacity. | Energy changes −3272.45/−3139.69/−3066.45 J/m with 60/30/15 s steps over 60 s. | F01; persists as timestep decreases. |
| D18 | Benign 6-hour conduction; 3 spacings × 3 timesteps. | First-order-like time differences; nonmonotone geometric mesh changes. | F22; no universal error bound inferred. |
| D19 | Evaluate sand positive-head branch and pore-air/vapour storage. | Water-equivalent variable exceeds porosity; negative air/vapour amount. | F03; saturated branch only. |
| D20 | Generate zero-clear-gap two-trefoil arrangement and build model. | Both builders accept two overlapping footprints sharing 13 cells. | F14 |
| D21 | Recompute reference air-equivalent formula at selected catalogue sizes. | Carried air conductivity differs about 0.48–4.19% from size-specific formula. | F16; formula comparison, not measured duct validation. |
| D22 | Compare group-centred near-moisture mask with union around cable axes. | 189 versus 767 ground cells, 138 overlap for selected two-trefoil layout. | F19; diagnostic support differs. |

All numeric values above come from the archived results. Timing fields reflect this local execution and are not performance guarantees. The audited package versions and source hashes are in [source verification](Stage_2_Source_Verification.json).

## Preservation and remaining limits

All **13 explicitly snapshotted physical/adapter/reconstruction files** have identical before/after SHA-256 hashes. Git's tracked checkout is clean. Local HEAD matches the GitHub branch checked through the connected GitHub tool. The V4 hash remains `6c940628ea6a8774fa07fe88f9deaa02ee57c99e41c66d066a17cea5787c288f`.

The Stage 1 inventories and checksum reconciliation establish coverage of the scattered source roots. Stage 2 did not repeat a full inventory or claim to re-read every archived paper. It used the complete prior V4 reading, relevant primary experimental/source material, current code and tests, and targeted numerical checks. No fresh clone/install reproducibility claim is made.

This audit did not perform a new 27-day corrected Darmstadt reconstruction, fit uncertain loss/contact/vapour parameters, rerun all current-assessment campaigns or quantify each defect's contribution to recorded MAE/current. It also does not certify compliance with paywalled IEC/IEEE standard text not supplied in full. Those are distinct from the mathematical implementation and evidence problems established here.

The recommended subsequent acceptance checks are recorded under each issue and in the final sequence of the main audit. No additional permission or corrective implementation was assumed as part of Stage 2.
