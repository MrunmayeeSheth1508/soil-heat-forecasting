# SoilSens — project understanding and source reconciliation

**Stage 1 only · 17 December 2026 · snapshot `b6e31bc7dfba6a46e7b47704497cd4ce39f650f2`**

SoilSens uses measured subsurface histories to forecast the undisturbed environment, then uses an installation-specific physical model to assess how electrical loading heats and redistributes moisture around a cable. The final loading constraint is a calculated consequence of that model. Environmental prediction, numerical verification, experimental temperature agreement and engineering assessment are separate evidence questions.

The project has progressed well beyond its root README. It has also accumulated overlapping implementations, historical claims and documentation errors. The present research bottleneck is physical reconstruction, especially Darmstadt sand drying and thermal underprediction. Better environmental temperature forecasts are a supported result within the executed retrospective protocol; they do not validate the cable model.

Read the [initial audit](Stage_1_Initial_Audit.md) for the short assessment and [verification record](Stage_1_Verification.md) for what was executed in this review.

## 1. Sources, authority and completeness

The governing document is `C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf`, 98 pages, dated 4 November 2026. All pages were read, including the historical evidence register and the superseded two-depth AI protocol in §24.6. Its chapter 15 contract takes precedence over that older protocol. Representative equation pages were visually inspected to recover equations absent from text extraction.

V4 is both a research specification and a dated evidence synthesis. Its “AI not trained” status was correct for that revision and has been overtaken by December implementation. Its requirements and scientific distinctions remain governing; its old implementation counts are not a description of today's checkout. Conversely, a later implementation does not satisfy V4 merely because a handoff says it does.

| Source | Role established by this review | Reconciliation |
|---|---|---|
| GitHub repository and local `soil-heat-forecasting` | Main implementation/history and current experiments | Same commit on local HEAD and remote main; 1,651 tracked files. Local inventory has 3,031 files including ignored assets and the reproduction workspace. |
| `soil_review_package` | Frozen historical soil-review handoff | 113 files. 93 byte-identical to same-named repository files, one identical under another name and 19 differing script copies. Inspected diffs show the historical script differences are workspace/path adaptation, rather than a separate new scientific experiment. |
| `ampacity` | Earlier source gathering, original documents and ampacity drafts | 108 files. 84 identical by name/content, one renamed identical workbook, three differing audit files and 20 additional source-retrieval/archive/landing-page files. |
| V4 PDF | Governing methodology, corrections and evidence boundaries | Read completely; used to distinguish intended methodology from actual execution. |

The 20 additional ampacity files preserve how sources were obtained; they do not reveal an additional trained model or experimental campaign. The real Darmstadt workbook is available in multiple identical copies. A similarly named 279-byte `.xlsx` is actually an HTML 403 response. It must not be mistaken for missing experimental data or used as the source workbook.

GitHub showed only `main` and returned no issues or pull requests in the queried collections. The local and remote commit identity makes the local tracked code an appropriate working copy of that remote snapshot. Local ignored papers, result trajectories and purged caches are additional evidence; remote commit equality does not imply that a fresh clone contains every local asset.

The [file inventory](file_inventory.csv) enumerates all 3,252 non-Git files across the three roots under the stated exclusions. The [checksum reconciliation](source_reconciliation.csv) records each external file, SHA-256 and repository matches. Enumeration covers all folders; detailed reading concentrated on the governing specification, research-defining reports, source transformations, current forecasting/physics/assessment paths, experimental scripts and result summaries. This was not a row-by-row reanalysis of every observation or a fresh full reading of every literature PDF.

## 2. How the research reached the current design

### October: the original physical inference question

The initial question was whether moisture-dependent thermal diffusivity explains subsurface temperatures better than a constant effective diffusivity. USCRN provides measured temperatures and volumetric moisture at nominal 5, 10, 20, 50 and 100 cm, but conductivity and heat capacity are not measured directly in those station time series. Fitting `alpha = k/Cv` cannot separately identify `k` and `Cv`.

Initial access and episode screens established usable records, not physical identifiability. The first Selma shallow pilot used measured T5/T20 throughout and evaluated T10. It forced the moisture coefficient positive. A coefficient collapsing toward zero therefore rejected only that sign-restricted alternative. It could not establish that moisture has no effect.

A 33% amplitude excess from one transfer interval was initially overgeneralised to structural solver failure. Analytic and harmonic checks subsequently showed that the uniform solver behaved accurately on its stated numerical problems. Field mismatch remained, particularly in the upper layer, but one interval did not invalidate all conduction modelling.

The corrected four-model experiment allowed signed moisture and temperature terms. The moisture coefficient changed sign after temperature was included, intervals spanned zero, and the constant model was best or tied on the three later episodes. A six-station transfer study with equal local calibration also failed to establish a useful shared linear moisture response. This is an identifiability/transfer limitation under those designs, not a universal absence of moisture physics. See [the four-model report][four-model], [project history][history] and V4 §§6–8.

Soil-property retrieval then corrected another mistaken conclusion: station properties did exist in the Wilson supplement. The table covers 70 stations, with depth-specific texture, bulk density and retention information. Coverage is incomplete, estimated porosity can disagree with sensor moisture, and station identity/depth mapping matter. A proposed 14-candidate established-formulation comparison was not fully executed; later Johansen ratios and layered diagnostics are different studies.

### October: events, rain inference and the forecasting transition

Direction A examined heat penetration and persistence; B concerned antecedent history; C concerned ecological recovery. A was selected. B had feasibility counts but no established material hysteresis result. C lacked adequate matching ecological measurements and temporal resolution.

The recovery inventory produced 490 hot-dry spells and 156 complete sequences. Selected events showed progressively smaller, later temperature anomalies with depth. Development median peak anomalies were about 3.8°C at 5 cm, 2.8°C at 20 cm and 1.3°C at 100 cm. These are measured descriptive findings under retrospective event/climatology rules, not new heat-transport laws or ecological damage measurements.

The rain-linked inverse pilot fitted effective diffusivity before and after wetting. It failed its frozen confirmation rule. The subsequent identification-screen diagnostic showed that “identified” mainly meant the uniform model fitted well; it was not an independent sensor-quality classification. The retained test contrast was about +0.141 log units, but all-usable-pair analysis was −0.223 with wide uncertainty. Weak fixed-layer simulations did not recreate the original all-station point estimate, yet same-population comparisons could not exclude fixed-layer explanations. This branch was closed as unresolved. See [selection diagnostic][ident] and V4 §§9–12.

Forecasting changed the supervised target from uncertain inferred material coefficients to future measured temperatures. The original benchmark retained 20 cm primary and 50 cm secondary targets, 168 hours of past information and 72-hour forecasts. B1 persistence, B2 seasonal anomaly and C1–C3 conduction were causal forecasts; RECON deliberately used future measured boundary temperatures as a diagnostic.

### November: cable extension and correction of a shortcut model

The first ampacity extension combined observed station conditions, interpolation, Johansen conductivity and an algebraic Neher–McGrath-style rating. Its changing-environment branch differed from its static reference in conductor limit, cable count, diameter and load-factor treatment. It had no evolving local ground state or thermal storage. Calling its hourly outputs “dynamic” did not make them horizon-constrained transient ratings.

The reported approximately 86–145% gains could not be attributed to soil. A fixed-environment code trace generated about a 109% difference from structural assumption changes alone. The MF_III validation also mixed material/sensor mappings and percent/fraction units; SF VI was driven using SF V's current and omitted a proper duct interior. These claims remain withdrawn. V2 revisions improved mapping and quasi-steady selection but did not constitute the final transient local model. See [clarification][clarification], [local-ground correction][ground-correction] and [V2 findings][v2].

Radial thermal storage and then a shared 2D cross-section were added. Historical SF/MF_IV reconstruction reports explored prescribed moisture and fitted grout. The V4 continuation described a more conservative same-run MF_III coupled implementation, but that exact continuation bundle was not found in the supplied roots. The current December `soilsens` hydraulic/coupling implementation is a subsequent reimplementation, not an independently reproduced copy of V4's 55-pass continuation.

### November–December: the integrated implementation

November added a forecast/assessment prototype. December added multiseed historical GRUs, corrected purged training, saved LightGBM models, broader forecast evaluation, a six-station transfer exercise, implicit hydraulic transport, environmental boundaries, installation comparisons, constrained current search and matched experiment suites.

The latest commits deliberately distinguish valid completed summaries from caveated warm-up/residual/ranking outputs. The dated root README, launch guide and November implementation status are historical descriptions. `PROGRESS.md` and `V4_TRACEABILITY.md` are more current, but this review found additional gaps in them. They are navigation aids, not substitutes for code and results.

## 3. The architecture and the meaning of its outputs

```mermaid
flowchart LR
  H[168 h measured environmental history] --> F[GRU / LightGBM / persistence]
  F --> B[72 h background T and moisture profiles]
  B --> E[Initial and environmental boundary conditions]
  I[Cable, installation, material and prior-load scenario] --> P[Local thermal or coupled model]
  E --> P
  P --> S[Whole-horizon current search]
  S --> O[Calculated temperatures and permissible current]
  D[Separate Darmstadt load and temperature observations] --> V[Experimental reconstruction evaluation]
  P --> V
```

USCRN stations are not measured cable installations. Southwire specifications, utility geometry and Darmstadt materials define reference scenarios combined with station environments. “Observed future” in those scenarios means later measured environmental conditions supplied to the same cable model; it is not a measured true ampacity.

| Module | What it actually contributes |
|---|---|
| `src/heatsolver.py`, `pilotA_estimator.py`, `layeredsolver.py`, `forecastlib.py` | Historical soil solvers, effective-alpha inference and the original B1–C3/RECON benchmark. |
| `soilsens/src/data/loader.py` | Loads the actual 22-column station/year NPY archive into complete LST hourly indexes; preserves gaps. |
| `soilsens/src/forecasting/{data,train,baselines,inference}.py` | Causal features/targets, GRU training, anchor-lead trees and saved-model serving. |
| `proposal/code/07_local_ground_model/radial_thermal_solver.py` | Multilayer single-cable thermal foundation, prescribed local moisture and horizon search. |
| `cross_section_thermal_solver.py` in the same folder | Shared Cartesian ground/duct field with a radial cable chain per cable. |
| `soilsens/src/physics/{environment,installation}.py` | Background profile/boundary mapping and supported physical layouts. |
| `soilsens/src/physics/{hydro,coupled,surface}.py` | Reduced water/vapour transport, sequential property/energy coupling and optional simplified surface exchange. |
| `soilsens/src/assessment/service.py` | Older radial, thermal-only assessment route; local moisture is prescribed and forecast moisture is not applied. |
| `soilsens/src/assessment/coupled_service.py` | Current integrated 2D assessment route, with environment provenance, hydraulic proxies and explicit search statuses. |
| `soilsens/experiments/coupled/` and `.../darmstadt/` | Batch specifications, reconstruction diagnostics, saved numerical results and summaries. |

The old explicit `local_moisture_transport.py` is retained, and some curve-loading helpers are reused. Its existence and passing legacy tests should not be confused with the current implicit `hydro.py` solver. Likewise, the interrupted historical `evaluate_mf_iii_coupled.py` is not the current same-run evaluator.

## 4. Data populations and time conventions

| Population | Meaning |
|---|---|
| 131 stations × 2019–2021 | Early multistation archive, 393 NPZ files; not the five-depth forecast training archive. |
| 39 stations × 2012–2021 | Forecast/research archive, 390 NPY station-year files. |
| 156 complete recovery sequences | Direction A descriptive/recovery study, with stricter preceding/following-window conditions. |
| 1,907 detected forecast spells | A different online event population. |
| 973 development + 716 later benchmark issues | Original T20/T50 common set; later set spans 38 stations and 99 recorded date clusters. |
| 17,999 `eval_all` + 779 `eval_spell` issues | Wider five-depth forecast caches; `eval_all` uses sampled 08:00 issues, not every hour. `eval_spell` is not identical to the 716-event benchmark. |
| 536 moisture-admissible assessment cases | From 727 assessed candidates; 534 overlap the 716 original benchmark. |
| 20 stratified coupled cases | Four cases in each of five strata, 17 stations; completed subsets are smaller because some runs failed/stalled. |
| 13 station package × three historical depths | 39 scenario combinations, not 39 stations; only four stations overlap the earlier 39-station set. |

The package contains 341,952 USCRN rows, 36,599 experimental loading rows, 97,284 cable-temperature rows, 10,074 experimental moisture rows, 3,156 material-curve rows and 2,450 long-format Wilson property rows. Rows and curve points are not independent experiments.

USCRN times are local standard time, without daylight-saving conversion. Source UTC year files can begin on the previous LST calendar date. Darmstadt experiment series have elapsed hours/days; independent runs cannot be joined merely because their elapsed times match. The exact experiment calendar alignment and prehistory are not recovered by inventing dates.

The actual NPY schema starts with LST date/hour, logger version, air temperature, hourly extremes, precipitation, solar radiation, surface temperature and RH, followed by five moisture and five soil-temperature columns and two quality indicators. `31_phase3_download.py` records this transformation. `soilsens/data/DICTIONARY.md` instead describes a different/raw-like schema and UTC basis; it is unsuitable as the authoritative parser specification.

Actual cached training ends in 2015; early-stopping validation spans 2016–2017. The purged cached counts are 14,030 training and 6,674 validation issues, after removing 39 and 37 crossing target windows. The population CSV's 2012–2016/2017 labels are incorrect. Scaler and inference-version coupling deserves clearer metadata, although all scaler fields were identical between the two cache families in this snapshot.

One unresolved wording mismatch is the event trigger. V4 and some histories say “third consecutive hot day,” but executable `detect_spells` counts the third hot day in an active spell while permitting one/two non-hot-day gaps. Preserve the executed inventory and name the implemented rule explicitly before any protocol change.

## 5. Environmental forecasting: actual implementation and evidence

The implemented GRU has one hidden-64 recurrent layer, dropout 0.1 and two direct 72×5 linear heads. Temperature predicts change from issue temperature; moisture predicts absolute volumetric content. Loss sums separately normalised masked L1 errors. Inputs are causal, with limited forward filling and standardisation from training years. Missing targets are excluded rather than filled as observations.

The variants are nested: V1 has soil-temperature history plus common meteorological/calendar context; V2 adds past rainfall; V3 adds the same current five-depth moisture context; V4 adds hourly moisture history. Feature counts are 25/27/37/47. Thus “temperature only” is shorthand: V1 also includes past air temperature, solar radiation and RH. These exist in the larger NPY archive, although absent from the smaller 13-station CSV package. Current training omits the specified static coordinates/soil descriptors and their missingness features.

Current moisture context is the preceding 24-clock-hour mean with at least 12 valid readings, repeated across sequence steps, plus a binary availability flag. V3/V4 prefix equality is tested. However, ST/meteorological/SM masks are built from forward-filled arrays, so they do not preserve all original observation-validity information; only temperature has explicit age features. Negative moisture is not constrained in the delivered predictions. These are real departures from V4, even though future-input leakage tests pass.

LightGBM fits eight anchor leads × five depths × two variables = 80 scalar regressors per variant, interpolating intermediate leads. It uses last value, 24-hour mean, full-history mean and 24-hour change summaries. This is a documented computational adaptation from V4's 720 direct models and richer summary contract, not the literal specified benchmark.

There are three checkpoint generations: original short-cap models, historical unpurged three-seed models/ensembles, and corrected purged one-seed models. The original split let 39 training and 37 validation target windows cross chronological boundaries. Corrected purged models must therefore be used for corrected-protocol conclusions. Historical three-seed variability does not establish seed robustness of the purged result. Training uses a fixed chronological early-stopping split, not V4's blocked-fold procedure, and does not refit on all development data.

### Observed forecast performance

Selected values below are from preserved tables, with the wider purged MAE/RMSE values independently recomputed from saved predictions in this review.

| Comparison | Result | Interpretation |
|---|---|---|
| 716 events, 20 cm | Purged GRU V3 mean event MAE 0.5789°C vs C2 0.9412°C; paired improvement 0.3623°C, recorded 95% date-cluster interval [0.2951, 0.4391] | Retrospective temperature improvement on the original population. Median errors are separately 0.4559/0.6735°C. |
| Same 716 events, 50 cm | Purged GRU V3 mean event MAE 0.2946°C vs B1 0.3951°C; paired improvement 0.1005°C [0.0712, 0.1299] | Improves on strong deep persistence under the executed model/protocol. |
| 17,999 issues, pooled five-depth temperature | Persistence 1.07608°C; purged GRU V3 0.63304°C; purged GRU V4 0.64427°C | Pooled valid-cell MAE, not an event-median statistic. |
| Same wider mask, moisture MAE | Persistence 0.01039; purged LGBM V4 0.01099; GRU V4 0.01256; GRU V3 0.01325 m³/m³ | Learned moisture forecasting does not beat persistence overall on MAE. |
| Moisture RMSE | LGBM V4 0.02281 vs persistence 0.02337 m³/m³ | Small metric-specific advantage; do not restate as an overall MAE win. |
| Six excluded stations, 2,672 later issues | Held-out GRU V3 T MAE 0.83814°C vs persistence 1.43453°C; in-network counterpart 0.76320°C | A separate geographic-transfer exercise, with one split/seed and limited stations. |

Current moisture context adds preliminary temperature information; full moisture history does not show a general additional temperature benefit. This distinguishes an input-context benefit from future-moisture skill and from local physical water transport. None establishes intrinsic hysteresis or causation.

Empirical intervals use signed residual quantiles from the purged early-stopping validation cache and evaluate later observations. GRU V3+PM has approximately 88.4% temperature coverage at 90% nominal on `eval_all`. This is marginal empirical interval coverage, not calibrated joint 72-hour coverage or the development out-of-fold residual protocol V4 requested. The same validation period also selected model stopping. Documentation saying only “2017 calibration” is wrong: that cache spans 2016–2017.

## 6. Physical model: represented mechanisms and unresolved scope

Electrical conductor heat is based on `I²Rac(Tc)`, with a temperature coefficient and declared skin/proximity factor. The radial foundation can allocate configured additional losses; the 2D solver explicitly rejects nonzero screen/dielectric losses because their layer allocation is unimplemented. Catalogue coverage must not be mistaken for verified electrical-loss coverage of every construction.

The radial model uses conservative shell conductances, bulk heat capacities, backward Euler and temperature-loss iteration. Its far radius `2×burial depth` is a homogeneous steady-resistance approximation, not an exact transient ground surface. The 2D model represents a graded Cartesian field, rectangular backfill, native ground, ducts and multiple cable coordinates. Each cable has a separate radial internal chain connected to an almost massless Cartesian footprint. Mutual heating emerges from the shared field. Air-duct transport uses an effective conductivity rather than resolved convection/radiation flow.

Measured bedding conductivity curves and bulk porous capacity are distinct from the native mineral-soil Johansen approximation. A conductivity curve states `k(theta)`; it does not predict theta. Curve gaps, range limits and percent-to-fraction conversion matter. Current curve preprocessing bins/aggregates points, and Darmstadt configurations permit labelled interpolation across some gaps. Generic reference cases otherwise reject unsupported dry ranges.

Current `hydro.py` evolves pressure-head-based water transport with gravity, harmonic face conductances and nonlinear implicit Newton steps with shorter-step retries. It uses measured retention envelopes smoothed for numerical invertibility, measured hydraulic conductivity in-range and fitted/assumed continuation outside it. Reduced isothermal/thermal vapour transport, optional vapour storage and optional thermal-liquid terms are available. This differs from V4's continuation, including its retention parameterisation and omission of vapour storage. Hydraulic parameters at USCRN reference installations are Darmstadt proxies, not site measurements.

`coupled.py` advances water using the old temperature, updates local conductivity and capacity, then advances heat with old/new capacity and water-carried energy terms. It reassembles thermal matrices after property changes. Coupling is first-order sequential, not a simultaneously converged multiphysics solution. The optional balanced-background source maintains the initial observed profile against otherwise unmodelled processes; it is an explicit modelling device that can supply/remove water and carries sensible energy. A run with closed external water boundaries is therefore not necessarily source-free redistribution.

The optional surface scheme limits infiltration by conductivity, counts runoff and prescribes moisture-limited potential evaporation. It has no complete atmospheric surface energy balance; its own documentation omits the thermal contributions of surface infiltration/evaporation. Future recorded rainfall is available only to the observed-future diagnostic; forecast modes explicitly use zero for unavailable future rainfall. This is an information limitation, not a forecast that no rain will occur.

Background profiles initialise and drive boundaries; they do not overwrite heated local cells. In the current coupled reference path, values outside observed depths are held at the nearest sensor, including below 100 cm, with declared provenance. That is a boundary assumption. A deep installation can be numerically supported while its environment is not directly measured at its depth.

The whole-horizon search warms the installation under declared prior loading, then searches a constant current or an intended load-shape multiplier. It checks initial feasibility, brackets, bisects, probes monotonicity and attempts finer time integration. Numerical failures and unsupported ranges have explicit statuses. Passing these checks is evidence for specified numerical problems, not a certified safe current. Full physical/numerical auditing of energy closure, rollback, peak sampling and convergence remains outside Stage 1.

## 7. Darmstadt: what has and has not been reconstructed

| Campaign | Required identity | Current evidence |
|---|---|---|
| MF_III / Configuration II | Six energised MV cables in two trefoils; same-run `LOAD_II`, weather, sheath temperatures and moisture | Current reduced coupled evaluation exists for sand/silt/loam. |
| MF_IV / Configuration IV | One trefoil; own current/weather; conductor temperatures | Legacy thermal-only 2D prescribed-moisture scenarios. |
| SF V | Air-filled protection pipe; its own current; conductor and pipe targets | Legacy conditional/full thermal cases with geometry/interior uncertainty. |
| SF VI | Grouted pipe; distinct VI current; conductor and pipe targets | Published-grout and fitted-grout scenarios must remain separate. |

The primary paper's Figure 2 and §3.3 confirm that MF_III's long-term experiment concerns Configuration II, despite conflicting workbook labelling. Sheath measurements are the available thermal targets; they are not conductor temperatures. The published five-week window follows months of prior operation. Approximately 75°C plateaus are associated with load control. The exact pre-window thermal/moisture fields and prior loading are not recovered.

The current script uses six MV sources but its assumptions differ materially from V4's corrected continuation: `SECTION_W=3.5`, lower cable axes at 0.623 m, first-24-hour undisturbed moisture by default, a 96-hour first-current warm-up, and a sheath value from internal chain nodes 5/6 averaged over six cables. The primary paper states a 14×6 m field divided into 3.5 m **along-route** sections. V4 explicitly distinguishes those dimensions. Its continuation also describes first-valid same-run initial moisture and exterior sheath sampling. These discrepancies require provenance/sensor reconciliation before claiming an identical reconstruction. Passive LV inclusions, exact probe coordinates and prehistory remain approximations.

The saved `base2` coupled runs evaluate hours 24–648, before the major rewetting around day 28. They are 27-day experimental reconstructions, not 72-hour forecasts. Their sheath MAEs are silt 9.8543°C, sand 21.1175°C and loam 29.0560°C, each on 3,716 paired temperature records with systematic negative bias. Sand's moisture response is much too weak. Loam's relatively small moisture error coexists with a large thermal error, preventing a moisture-only explanation.

The footprint-corrected `fp_base` file contains **thermal-only** runs, not a newly corrected coupled trio. The prescribed-moisture diagnostic gives sand MAE 9.6896°C versus footprint thermal-only 20.1851°C, while silt/loam remain about 9.82/28.69°C. It imposes one measured moisture history over an assumed 10 cm zone and clips to a declared property range. It neither predicts the moisture response nor establishes that the imposed spatial field is correct. Its stored `moisture_MAE` refers to the unchanged hydraulic state, so that column is not accuracy of the moisture field imposed on thermal properties.

Single-parameter contact-resistance, heat-loss-multiplier and dry-crust hypotheses were selected on hours 24–336 and assessed on 336–648. Some fits improve temperature error strongly, with material-dependent parameters. They remain calibrated within-run diagnostics. They do not identify the true mechanism, justify adopting arbitrary multipliers or constitute independent experimental validation.

The consolidation script has an additional omission: it filters sensitivity `tag == base`, but actual rows use `base2`. The current master and Table 03 therefore contain only thermal-only/prescribed MF_III rows. Their “all configurations” title is incomplete evidence for the actual coupled campaign.

Historical SF results also need bounded interpretation: good fitted-grout conductor agreement can accompany larger pipe errors; opposing biases across moisture scenarios do not prove the true state lies between them; conditional internal/external stages do not provide additive independent error bounds. The old reconstruction narrative still contains some of those overstatements despite nearby corrective notes. V4's interpretation is more cautious than that report.

## 8. Integrated experiments and evidence that must remain qualified

| Suite | Files/attempts | Status observed here |
|---|---|---|
| Pilot | `pilot.jsonl`, 24/24 | 24 `ok`; small feasibility exercise. |
| Expanded | `expanded.jsonl`, 203/360 | 191 `ok`, 10 solver failures, two unsupported/failed. |
| Expanded2 | `expanded2.jsonl`, 181/320 | 173 `ok`, eight solver failures; incomplete. |
| Phase 4–5 | `phase45.jsonl`, 332/332 | 314 `ok`, nine prior-load divergence statuses, six missing upper brackets, three unsupported dry ranges. Some `ok` runs execute the wrong specification. |

Phase labels are historical experiment labels, not stages newly undertaken in this review. The incomplete expanded campaigns cannot be described as completed 20-case evidence. Pairwise matched tables are necessary: for example, fixed-climatology vs purged GRU V3 uses eight common liquid/vapour cases, with model-reference current errors 2.8861 A vs 1.1599 A; persistence vs GRU uses nine, 2.7360 vs 1.0310 A. Comparing unmatched summary means mixes populations.

`GRUp_V3` and `GRUp_V3+PM` have effectively identical current assessments at the recorded precision. This provides no demonstrated added rating benefit from learned future moisture in these cases. It does not imply moisture physics is irrelevant: local coupling changes modelled current relative to thermal-only by approximately +1.34 to −11.28 A across selected cases.

Engineering and climate groups record plausible model sensitivities, including a mean −16.02 A under a declared +4°C background perturbation across five reference cases. These are calculated conditional effects. They are not climate projections, measured capacity gains or independent tests of field-accurate drying. The 130-row Kennelly calculation is an analytical reference, not full IEC compliance.

Three experiment families require explicit exclusion from their advertised conclusions: warm-up-duration tests ignore requested `pre_h`; shape tests fail because `shape` is not forwarded; residual propagation ignores the requested purged protocol and loads historical residuals. The affected ranking perturbations are also compromised. The standalone purged forecast interval tables are a different calculation and are not invalidated by that particular residual-pool bug.

Mesh footprint and domain experiments exist, with reduced reported mesh spread after footprint correction and limited domain comparisons. They are useful numerical evidence on their selected problems, not full 27-day hydrothermal convergence across all materials. The figure/table generation pipeline remains partial. A `status=ok` flag cannot substitute for checking that the intended inputs and treatment were actually used.

## 9. Claim ledger, source problems and the Stage 1 boundary

| Claim or shorthand | Current defensible interpretation |
|---|---|
| “Moisture has no effect” | The tested inverse designs did not identify a transferable independent effect; physical absence was not established. |
| “33% amplitude error broke conduction” | One transfer interval was overgeneralised; numerical checks and broader diagnostics corrected it. |
| “Rain changed material properties” | Confirmation failed and selection/forcing sensitivity remained; unresolved branch. |
| “82% AI headroom” | Invalid mean/median ratio; RECON demonstrates conditional information sensitivity only. |
| “86–145% soil capacity gain” | Unmatched legacy calculations; withdrawn attribution and absolute-rating claims. |
| “Good grout fit validates the model” | Same-data calibration plus scenario moisture; conductor/pipe errors must both remain visible. |
| “104 tests validate Darmstadt” | Tests verify their defined numerical/data problems; measured reconstruction errors remain large. |
| “Moisture history improves forecasts” | Current context can help temperature; future-moisture MAE still loses to persistence and history gives no general added T benefit. |
| “First forecast-driven cable rating” | Bracale and other prior art already cover the core concept; a specific comparative contribution remains to be demonstrated. |

The close literature roles are clear from V4 and the preserved review: Bracale is direct prior art for forecast environmental conditions feeding buried-cable assessment; Espedal tests learned thermal-model correction under supplied future drivers; Liu provides coupled-ground modelling precedent; the Darmstadt paper supplies real experimental evidence. Widyastuti is a daily Tasmanian hybrid profile-modelling precedent, not the incorrectly described USCRN 72-hour study. Architecture, moisture coupling, horizon length and dashboard features alone do not establish novelty. This review did not conduct a new comprehensive literature search.

Provenance documents still need reconciliation. `soilsens/data/MANIFEST.md` attributes Darmstadt to unrelated Freitas/Hameyer sources and misstates the Southwire reference. Its dictionary conflicts with the actual archive. The dataset source manifest retains bibliographic errors corrected in V4. Its README still starts at v1.0 but appends a v1.1 changelog. QF12–QF17 are already present in the current CSV/v1.1 archive; rebuilding `part4_documentation.py` without the subsequent patch removes them. The latest handoff's “flags not regenerated” should be read as a canonical rebuild deficiency, not absence of the current flags.

Requirements/environment records also belong to different generations: root requirements describe torch as planned and do not by themselves specify every dependency used by the current test/solver suite. Local test success is stronger than an untested fresh-environment installation claim. No package rebuild, dependency change, archive rewrite or source cleanup was performed.

The facts established in Stage 1 are sufficient to preserve the existing architecture and research history. Later solver auditing should start from the current reduced model and its exact executable assumptions, while later Darmstadt work must reconcile geometry, target sensor definitions, initial fields, source provenance and scoring before changing uncertain transport parameters. Stage 1 has identified that work; it has not performed the Stage 2 derivation audit or Stage 3 corrective campaign.

## Source navigation

All repository links below are pinned to the inspected commit. Paths in the body are relative to the repository unless a full local path is given.

- [Project history][history], [run order][run-order], [latest progress][progress], [V4 traceability][traceability].
- [Original soil reports][soil-reports], [frozen protocols][specs], [current forecasting code][forecast-code], [forecast result tables][forecast-results].
- [Proposal correction][ground-correction], [legacy clarification][clarification], [thermal solver folder][thermal], [current physics][physics], [assessment services][assessment].
- [Darmstadt experiment scripts][darmstadt-code], [Darmstadt results][darmstadt-results], [coupled experiments][coupled-exp], [coupled results][coupled-results], [relational dataset][dataset].
- [Fresh checks](Stage_1_Verification.md), [recomputed metrics](stage1_verification.json), [snapshot/checksum metadata](source_snapshot.json), [complete inventory](file_inventory.csv), [external-source reconciliation](source_reconciliation.csv).

[history]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/docs/PROJECT_HISTORY.md
[run-order]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/RUN_ORDER.md
[progress]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/PROGRESS.md
[traceability]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/V4_TRACEABILITY.md
[four-model]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/reports/01_early_project/soil_four_model_rerun.md
[ident]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/reports/03_pilots_and_diagnostics/ident_screen_diagnostic_report.md
[soil-reports]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/reports
[specs]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/specs
[clarification]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/proposal/V4_CLARIFICATION_RESPONSE.md
[ground-correction]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/proposal/LOCAL_GROUND_CORRECTION.md
[v2]: https://github.com/Tanishi1/soil-heat-forecasting/blob/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/proposal/notes/VALIDATION_V2_FINDINGS.md
[forecast-code]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/src/forecasting
[forecast-results]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/results/forecast
[thermal]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/proposal/code/07_local_ground_model
[physics]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/src/physics
[assessment]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/src/assessment
[darmstadt-code]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/experiments/darmstadt
[darmstadt-results]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/results/darmstadt
[coupled-exp]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/experiments/coupled
[coupled-results]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/soilsens/results/coupled
[dataset]: https://github.com/Tanishi1/soil-heat-forecasting/tree/b6e31bc7dfba6a46e7b47704497cd4ce39f650f2/SoilSens_Ampacity_Dataset
