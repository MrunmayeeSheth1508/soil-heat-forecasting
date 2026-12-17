from pathlib import Path
import argparse,json,shutil
import numpy as np,pandas as pd
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--assessment',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
r=a.root.resolve();b=r/'soilsens/results/darmstadt/resumed_20261217';old=r/'soilsens/results/darmstadt/mechanism_20261217';a.out.mkdir(exist_ok=True,parents=True)
def load(p):return json.loads(p.read_text(encoding='utf8'))
def table(f):
    f=f.copy()
    for c in f:
        if pd.api.types.is_float_dtype(f[c]):f[c]=f[c].map(lambda x:f'{x:.6g}' if np.isfinite(x) else '')
    return '| '+' | '.join(f.columns)+' |\n| '+' | '.join(['---']*len(f.columns))+' |\n'+'\n'.join('| '+' | '.join(map(str,row))+' |' for row in f.fillna('').itertuples(index=False,name=None))
S=load(a.assessment/'Assessment_Summary.json');V=load(a.assessment/'Numerical_Comparisons.json');C=pd.read_csv(a.assessment/'Locked_Temperature_Hydraulic_Controls.csv');W=pd.read_csv(a.assessment/'MFIII_Separate_Windows.csv');F=pd.read_csv(a.assessment/'Full_Thermal_Reconstruction.csv')
fine=load(b/'fine/sand_dry_endpoint.json');balanced=load(b/'balanced/sand_dry_endpoint_balanced.json')
register=pd.read_csv(old/'hypothesis_register.csv')
changes={
'T01':('Workbook source columns and I-squared-R arithmetic agree; integrated-current processing changes checked heat inputs by less than 0.3%.','No source-supported order-one heat multiplier; the electrical audit does not validate the whole thermal reconstruction.'),
'T02':('Cable polymer envelope resistance is about 0.5023 K m/W and includes unresolved layers as polymer. Exterior sheath and conductor observables are scored separately.','No arbitrary extra internal layer resistance is adopted to explain an exterior-sheath error.'),
'T03':('Individual min/mean/max conductor/sheath temperatures are retained; tested mean-to-max changes are small. Joint SF conductor and pipe targets are retained.','Cable identity and sensor angle remain unknown; an averaged target is a declared approximation.'),
'T04':('SF V pipe-conditioned bottom/concentric biases are about -21.08/+11.88 C; fine bottom MAE is 20.82 C. Complete SF reruns retain four declared moisture scenarios with both conductor and pipe scores.','Duct placement/homogenised air are important unresolved thermal assumptions; no scenario is selected by lowest error.'),
'T05':('Issue-matched 720 h prescribed-moisture thermal histories still leave sand/silt/loam errors about 7.44/9.02/23.85 C. Full 840 h corrected default runs remain biased low.','Tested histories do not recover the actual spatial initial field; a fitted issue offset is not a reconstructed initial state.'),
'T06':('R=0.50605746 K m/W was calibrated on MF IV CL silt; frozen EVU MAE worsens from 4.87 to 5.90 C, and issue-offset dynamic scores worsen on both EVU/PV.','Independent transfer is insufficient; no calibrated contact resistance is adopted as default.'),
'T07':('Prescribed measured moisture with 20 mm local dry layers changes MF III MAE to about 5.82/6.88/21.71 C; fixed gap scenarios also help some cases.','A possible mechanism, not identified dry-layer/contact geometry or predictive drying.'),
'H01':(f'Electrical heating drop about 0.01015; measured-sheath coupled-soil-T drop 0.0154734; locked full soil-T drop {S["locked_drop_from_initial"]:.8f}; measured drop 0.10898923. The two conditional probe temperatures differ by {V["probe_temperature_difference_end_C"]:.3f} C at 648 h.','Sheath underprediction alone is insufficient; the spatial thermal field and hydraulic response interact strongly. Actual soil T is unmeasured, so a unique hydraulic defect is not identified.'),
'H02':('Full identical-temperature beta=0/1/4, no-vapour and Cass/Saito controls are recorded alongside earlier radial clay-fraction uncertainty scenarios. See the full control table, including failures.','Vapour closure is influential but no clay fraction/enhancement is chosen by field MAE; unmeasured thermal field prevents a validation claim.'),
'H03':('Paired beta=1 and beta=1/no-liquid controls share the exact full soil-T history. The no-liquid case wets the nominal probe; phase budgets distinguish liquid outflow and vapour inflow.','The simple explanation that liquid replenishment alone prevents probe drying is not supported at this nominal sensor region. Near-cable depletion and FDR drying differ.'),
'H04':('Sand withheld measured-K RMS is 0.1165 decades for retained-WRC Mualem versus 1.0095 for the VG shape; full common-temperature continuation control is reported.','Measured-range holdout supports a sand shape alternative there; K below measured theta=0.0584 and film transport remain unidentified. No universal replacement is adopted.'),
'H05':(f'Coupled balanced continuation fails at {balanced["completed_end_h"]:g} h near the assumed dry-head endpoint, with a maintained sink at the driest cell. Clean common-temperature balanced control is reported separately.','Old aliased cases remain invalid. Maintained background is a distributed assumed forcing, not measured recharge or an automatically harmless equilibrium correction.'),
'H06':(f'2 mm run status={fine["status"]}, accepted end={fine["completed_end_h"]:g} h; max overlapping 2/4 mm probe difference={V["max_probe_theta_difference_2mm_4mm"]:.6g}. Locked dt 0.5/1 h difference <=1.82e-5 through 432 h.','Numerical refinement is bounded by its completed interval and case status; it cannot identify sensor support or prove every boundary/constitutive scenario converged.'),
'H07':('Full common-temperature gravity-off and thermal-liquid scenarios are compared against the identical baseline temperature field with phase/mass/thermostat ledgers.','Large responses under an unmeasured fixed thermal field demonstrate interacting transport assumptions, not an independently selected field correction.'),
'H08':('Full 840 h closed and measured-rain/Epot=0 cases are preserved; atmospheric energy balance, field evaporation, hysteresis and dry film conductivity remain unconstrained.','Rainfall alone is not a complete atmospheric closure; no invented meteorology or fitted evaporation is used.'),
'N01':('Model-owned mutable hydraulic materials prevent cross-case beta/K inheritance; invalid historical subsets remain explicitly excluded.','Regression preserved; do not reuse invalidated controls.'),
'N02':('Tight physical-volume convergence is combined with unchanged final local/global acceptance and rollback. New checkpoint restoration also rolls back after nonphysical-state rejection.','No moisture clipping or relaxed conservation acceptance was introduced.'),
'N03':('Optional assumed dry tail and thermal dry limit remain off by default. One-step old/current continuations from both saved states agree within roundoff, with matching water and balance arrays.','Numerical equivalence and conservation are distinct from experimental validation.')}
for key,(evidence,disposition) in changes.items():
 register.loc[register.id==key,['evidence_so_far','disposition']]=[evidence,disposition]
register=pd.concat([register,pd.DataFrame([
dict(id='T08',hypothesis='Apparent thermal conductivity with explicit latent flux',evidence_so_far='The field thermal curves are effective measurements; the related tank paper distinguishes conductive from apparent conductivity. A source-only proxy was recorded earlier, not used as an exact subtraction.',disposition='Do not double count latent heat knowingly, but the field measurement decomposition and reference conditions are not identified sufficiently for an exact correction.'),
dict(id='H09',hypothesis='FDR observable and uncertainty',evidence_so_far='The field paper identifies EC-5 FDR sensors and nominal +/-0.03 water-fraction accuracy; exact coordinates/orientation/calibration and coincident probe temperature are absent.',disposition='The assumed 3 cm-radius arithmetic/volume support is not the sensor sensitivity kernel. Preserve severe drying as observed evidence; do not correct observations using simulated temperatures.')])],ignore_index=True)
register=pd.concat([register,pd.DataFrame([dict(id='N04',hypothesis='Rejected guard/cancellation state transaction',evidence_so_far='ConfigError and KeyboardInterrupt could escape after water advancement without rollback. Failing regressions were recorded before adding restore-and-rethrow cleanup. Three new regressions and complete default/Cass trajectory replays verify the correction.',disposition='Fixed under implementation contract all_exits_restore_v2 with unchanged physical formulation and accepted arithmetic. Original coarse failed final NPZ remains preserved but inadmissible; corrected rerun final state is restorable.')])],ignore_index=True)
register.to_csv(a.out/'Darmstadt_Hypothesis_Register.csv',index=False)
closed=W[(W.run=='full_mfiii')&(W.observable=='sheath_C')][['bed','window','n','MAE','bias']]
rain=W[(W.run=='rain_only_mfiii_v2')&(W.observable=='theta_fraction')][['bed','window','n','MAE','bias']]
sf=F[F.case.str.startswith('SF_')][['case','theta_scenario','conductor_MAE_C','pipe_MAE_C']]
mfiv=F[~F.case.str.startswith('SF_')][['case','end_h','conductor_MAE_C']]
ct=C[['mode','status','end_h','drying_drop','theta_end','moisture_MAE']]
follow=[]
for folder,name in [('full_mfiii_sand_4mm','default electrical 4 mm'),('cass_measured_sheath','measured sheath / evolving soil T'),('cass_electrical_mfiii','electrical 6 mm'),('cass_electrical_4mm','electrical 4 mm')]:
    files=[f for f in (b/folder).glob('*.json') if '_config' not in f.name and f.name not in ['request.json']]
    for f in files:
        d=load(f)
        if d.get('status') not in ['ok','failed']:continue
        frame=pd.read_csv(f.with_suffix('.csv'));complete=d['status']=='ok' and d['completed_end_h']>=648
        column='theta_probe' if 'theta_probe' in frame else 'theta_probe_model'
        dry=float(np.interp(0.,frame.t_h,frame[column])-np.interp(648.,frame.t_h,frame[column])) if complete else None
        heat=W[(W.run==folder)&(W.bed=='sand')&(W.window=='drying_24_648')&(W.observable=='sheath_C')]
        heatmae=float(heat.MAE.iloc[0]) if complete and len(heat) and folder!='cass_measured_sheath' else None
        follow.append(dict(evaluation=name,status=d['status'],end_h=d['completed_end_h'],drying_0_648=dry,sheath_MAE_24_648_C=heatmae,error=d.get('error')))
follow=pd.DataFrame(follow)
follow.to_csv(a.out/'Cass_Transfer_Evaluations.csv',index=False)
register.loc[register.id=='H02','evidence_so_far']=register.loc[register.id=='H02','evidence_so_far'].iloc[0]+' The predeclared clay=0.01 locked-field scenario gives drying 0.1105357 and conditional moisture MAE 0.0136325. Transfer evaluations are recorded separately, including numerical refusals.'
register.to_csv(a.out/'Darmstadt_Hypothesis_Register.csv',index=False)
report=f'''# SoilSens: Darmstadt physical mechanism investigation

The conservative solver executes the complete available reconstruction records, but **field validation remains unestablished**. The thermal source audit did not uncover a missing order-one electrical heating factor. A calibrated static contact correction did not transfer reliably. The hydraulic experiments show that the unmeasured spatial soil-temperature field changes predicted drying substantially, even when the same measured sheath history is imposed. Neither problem can be reduced to one fitted parameter.

This report extends the preserved physical audit and paused checkpoint `323a1e0`, with resumption checkpoints `61c75ec` and `ed868c5`. Work is confined to `codex/physics-audit-corrections`; no merge to main is authorised. Historical results retain their original source versions. The final receipt records the exact subsequent checkpoint and file hashes.

## 1. Experimental separation and evidence

The original [Darmstadt field paper](https://doi.org/10.3390/en14217189) and [workbook dataset](https://doi.org/10.48328/tudatalib-665) govern experiment identity, electrical loading and observables. SF V/VI, MF IV CL/EVU/PV, and MF III are separate records. Same-run current and weather are used. MF IV and SF lack coincident local moisture in the supplied records, so their MF III-derived moisture values remain labelled cross-run scenarios. Conductor, exterior sheath and outer-pipe measurements are never treated as interchangeable targets.

V4 sections 16.7–16.8 and 20.11–20.14 define the reduced equations, reconstruction limitations and claim boundaries. The exact unavailable V4 continuation bundle is not claimed as reproduced. The corrected solver uses conservative liquid-plus-vapour mass, phase enthalpy and boundary exchange, guarded nonlinear acceptance, rollback and material ownership. Its existing architecture and default physical closures are retained. Optional contact, dry-tail and dry thermal limits are explicit scenarios; none is silently enabled to improve field error.

The original 24–648 h drying score remains distinct from the new full 24–840 h score and post-648 h rain/rewetting period. Serial sensor samples are not independent experiments. Moisture values are fractions in m3/m3, so a drop 0.10899 is 10.899 volumetric percentage points. Invalid negative observations remain preserved and are excluded from valid-target scores.

## 2. Thermal source, resistance, geometry and observables

The source audit checks 15 workbook/current/sensor mappings exactly and reproduces the electrical loss formula independently. At 300 A and 90 C the MV150 model gives 23.85095 W/m per cable. Checked legacy current-processing differences in integrated I-squared-R forcing are below 0.3%. Experimental open screens and low applied voltage do not justify adding normal-service screen/dielectric heat to these tests. These checks constrain the source hypothesis; they do not establish that all spatial and boundary assumptions are correct.

The model's polymer envelope is approximately 0.5023 K m/W and already includes unresolved semiconductive/screen/water-blocking layers as polymer. Increasing internal resistance arbitrarily is unsupported, especially when the target is the external sheath. Cable min/mean/max targets are retained. Their tested differences do not account for the general deficit, while unknown instrumented cable/angle remains a limitation.

The nominal MF III model uses the reconciled 6 m transverse width, two MV trefoils, 7 cm clear gaps, about 0.823 m centroid depth and a probe near 0.723 m. Figure-derived coordinates, passive inclusions, sensor support and initial spatial fields remain assumptions. The surface temperature follows air as a scenario, not a measured radiative/convective surface-energy balance. A 96 h heated prehistory and longer issue-conditioned histories do not recover the actual months of prehistory. A constant issue-temperature offset is not equivalent to a measured spatial initial field.

SF measured-pipe-boundary controls isolate internal cable/duct behaviour. For SF V, bottom-resting and concentric placement give roughly -21.08 and +11.88 C bias; refining the bottom mesh changes MAE only from 21.08 to 20.82 C. SF VI is less placement-sensitive. This leaves SF V placement, radiation/convection and homogenised-air treatment as substantial uncertainty. The molecular-air-only limit was refused where its footprint resistance was inadmissible; it is not a simulated physical success.

The complete SF rerun retains joint conductor/pipe errors:

{table(sf)}

For example, the lower-moisture SF VI scenario improves the conductor score while worsening the pipe score. This prevents selection from one observable alone. The assumed air closure and bottom placement are not validated by these scores.

## 3. Contact, dry layers, calibration and independent evaluation

The optional massless nonnegative contact resistance carries identical heat on both sides. Analytical tests verify the fixed-heat limit DeltaT=qR and unchanged steady ground heat flow. Its zero value preserves the corrected baseline. Thin-air-annulus equivalents use a declared conduction-only k_air=0.026 W/(m K); neither complete gaps nor their thickness are measured. Radiation/partial contact are unresolved.

The declared MF IV CL-silt calibration uses a heat-normalised mean discrepancy over 24–336 h. It yields R=0.50605746 K m/W, frozen before separate EVU/PV evaluation. EVU MAE becomes about 5.90 C versus 4.87 baseline; PV becomes 4.72 versus 4.87. Both issue-offset dynamic scores worsen. The effective resistance **fails reliable independent transfer** and is not adopted as a default physical contact correction.

With prescribed MF III measured moisture, a declared 20 mm dry zone gives sand/silt/loam sheath MAE about 5.82/6.88/21.71 C; a 1 mm air-gap equivalent gives 3.74/4.78/22.63 C. These interventions demonstrate possible thermal sensitivity. They supply a spatial moisture/contact state and therefore do not predict the dry zone or identify its true extent. The large loam deficit persists. No geometry, contact, conductivity or heat factor is chosen by minimum evaluation MAE.

The new complete supplied MF IV records cover 935.833 h for CL and 120 h each for EVU/PV; the paper's longer narrative is not synthetically extended beyond the supplied traces. Their defaults give:

{table(mfiv)}

These are conditional reconstructions using cross-run moisture and an assumed prehistory. Their heterogeneous errors do not establish a universal thermal resistance correction.

## 4. Isolating hydraulics from thermal underprediction

The completed electrical-heating sand experiment gives drying around 0.01015. Imposing measured sheath temperature, while letting the soil heat and water equations evolve together, increases drying to 0.0154734 with the optional explicit dry endpoint. This remains much smaller than measured 0.10898923. Low sheath temperature alone is therefore insufficient under this model and geometry.

A stronger experiment prescribes the **same complete spatial temperature history** to every hydraulic variant. That history comes from fixed-initial-moisture conduction driven by measured sheath; it is **not measured soil temperature**. A distributed thermostat supplies/removes the energy needed to maintain it, so it cannot be interpreted as a self-consistent I-squared-R prediction.

Under that temperature history, baseline drying is {S['locked_drop_from_initial']:.8f}, substantially larger than the sheath-only constraint. The nominal probe-region maximum temperature rises from {V['probe_temperature_max_coupled_C']:.3f} to {V['probe_temperature_max_locked_C']:.3f} C; the end difference is {V['probe_temperature_difference_end_C']:.3f} C. Thus a matched sheath temperature does not imply a matched soil thermal field. Thermal resistance changes, latent/sensible transport and phase redistribution can move the drying front relative to the probe. Missing coincident soil temperatures prevent unique attribution to the hydraulic law.

All declared identical-temperature controls, including any partial failures, are retained below. A drying drop below zero means net wetting:

{table(ct)}

![Conditional hydraulic mechanisms](Hydraulic_Mechanisms.png)

The predeclared clay=0.01 Cass/Saito scenario produces drying **0.110536** under the locked full soil-temperature history, with conditional moisture MAE **0.013633**. This demonstrates that this hydraulic family can produce severe sensor-region drying under that imposed temperature field. The phase ledger switches to vapour outflow with liquid inflow, showing that the direction of the probe's phase fluxes is state dependent. The clay fraction remains unmeasured, and this is not a parameter identified from the experiment.

With evolving coupled soil temperature but measured sheath, the same Cass scenario produces drying **0.0806465**, compared with **0.0154734** for beta=4 at the same 4 mm resolution. This independently shows that the hydraulic closure matters even after sheath temperature is constrained. It still misses the severe-drying trajectory.

The same already-declared scenario was therefore transferred out of the full-temperature reservoir, with no clay-fraction search or new contact/geometry fit:

{table(follow)}

The table uses a matched 0–648 h moisture drop and 24–648 h temperature window whenever those intervals complete. Prescribed sheath is an input, so its tiny residual is not reported as predictive temperature skill. Failed/partial transfer runs have no full-window score. The refined electrical Cass run completes 840 h, with full-record sheath MAE 18.286 C and substantial remaining underprediction; this is improvement without validation.

The 6 mm electrical case is a numerical footprint-resistance refusal, not a completed thermal or hydraulic evaluation. Its low partial MAE must not be compared against a full-record score. Refinement retains the physical scenario and the guard, without adding a contact resistance to hide an inadmissible subgrid connection. A conditional match under prescribed full soil temperature cannot be promoted to a self-consistent electrical reconstruction.

Some historical material `assumptions` strings describe the baseline beta=4 even for ablations. `Hydraulic_Execution_Settings.csv` reconstructs the actual constructor beta, vapour flags, gravity, liquid-K changes and Cass enhancement from the preserved runner. Those explicit settings and source versions govern control identity; the inherited baseline-description string does not override the executed mode.

The beta=1 reference is paired with beta=1/no-liquid so that suppressing liquid transport does not also silently change the vapour coefficient. At the nominal probe, suppressing liquid flow can produce net wetting, and ledgers can show liquid outflow with vapour inflow. This rules out the blanket interpretation that liquid replenishment always prevents the measured probe from drying. It does not imply liquid replenishment is absent immediately next to a hot cable.

Gravity-off and thermal-liquid scenarios are transport sensitivities under an unmeasured imposed thermal field. A closer endpoint in one such scenario is not an independent calibration or evidence to disable gravity. The far-head common-temperature run gives drying 0.0791896 versus baseline 0.0791858 despite net boundary loss 0.09324 m3/m; the distant boundary choice has little effect on this probe over this interval. The retained-WRC dry-K alternative gives 0.0794268. These bounded comparisons do not rule out nearer or different field replenishment. The complete trajectory, declared thermostat heat, phase budgets and measurement support matter. The common-temperature results are conditional mechanism tests, not competing validated physical fits.

## 5. Constitutive laws and primary literature

[Philip and de Vries (1957)](https://doi.org/10.1029/TR038i002p00222) and [Saito et al. (2006)](https://doi.org/10.2136/vzj2006.0007) motivate separate head- and temperature-driven liquid/vapour transport with sensible/latent heat and a specified surface balance. The implemented reduced model is not advertised as complete HYDRUS. The Cass/Saito diagnostic uses a moisture-dependent enhancement shape with explicitly unmeasured clay fraction, not a fitted heat multiplier.

[Peters and Durner (2008)](https://doi.org/10.1029/2008WR007136), [Peters (2013)](https://doi.org/10.1002/wrcr.20548) and the [dry-range identifiability study](https://doi.org/10.1029/2020WR028513) motivate separating capillary, adsorptive and film processes. The optional log-head tail to -1e5 m only removes the previous numerical moisture endpoint under a declared dry-state assumption. It does not identify film conductivity or constitute a complete PDI model. The dry thermal extension holds the driest measured conductivity to zero moisture; it does not clip moisture.

The measured sand K data cover theta approximately 0.0584–0.1325, whereas the severe-drying record extends far below that range. A source-only wet-calibration/dry-holdout test, with no temperature/FDR fitting, gives withheld log10-K RMS 0.1165 decades for the retained-WRC Mualem shape versus 1.0095 for the VG shape. This supports the former shape within that measured holdout, not its unmeasured dry continuation or a universal change across materials. The earlier radial alternative changes drying only from about 0.00732 to 0.00714.

[The related tank study](https://doi.org/10.1002/vzj2.20173) distinguishes apparent from conductive thermal conductivity and highlights temperature-dependent hydraulic measurements and hysteresis. Its separate parameters are not transplanted into the field. Combining measured effective conductivity with explicit latent flux remains a source-decomposition concern. The available field measurements do not justify an exact latent-conductivity subtraction; no proxy subtraction is promoted to a correction.

## 6. Numerical verification and failure boundaries

The final complete suite passes **151 tests**; logs and source provenance accompany the final receipt. No local/global acceptance tolerance was relaxed to obtain the reported field results. A failed numerical run remains failed, even when its partial score is attractive.

Old/current source processes take equivalent accepted next steps from both paused fields: max temperature difference below 5e-14 C, and identical water totals/balancing sources. Legacy restoration requires an externally recorded SHA256 and explicit migration opt-in. New checkpoints preserve settings signatures, balance arrays, thermal/moisture/head/time state and accepted accounting. Physical rejection restores the original live state. Prefix phase/energy maxima missing from legacy files are not manufactured; resumed cumulative diagnostics cover only the continued segment.

The 2 mm measured-sheath run finishes with status **{fine['status']}** at **{fine['completed_end_h']:g} h**. Its maximum overlapping 2/4 mm probe-moisture difference is **{V['max_probe_theta_difference_2mm_4mm']:.6g}**. This is the measured scope of the comparison, not a general domain/constitutive convergence proof. Radial refinement and the locked-temperature 0.5/1 h check provide separate limiting checks; the latter differs by at most 1.82e-5 through 432 h.

The clean balanced coupled run fails at 598.5 h after adaptive retries. Its last accepted head is -99930.98 m near the assumed -1e5 m endpoint, with a maintained local sink at the driest cell. The sink is an assumed distributed forcing, not measured recharge. Endpoint proximity and imposed withdrawal diagnose the failure context; they do not prove a unique numerical or constitutive cause. Neither endpoint clipping nor an arbitrary further tail was added to force completion.

The old aliased balanced and subsequent controls in `mechanism_20261217/hydraulic_sand/INVALIDATED_SUBSET.json` remain invalid and excluded. They are preserved as execution evidence. Model ownership of mutable materials and dedicated regressions prevent that cross-case inheritance in the new controlled matrix.

A final audit identified a separate transaction defect: `ConfigError` (a `ValueError`) and cancellation could escape after a hydraulic advance without cleanup. It was documented and reproduced before correction. The current implementation adds restore-and-rethrow cleanup for nonretryable exits, named **all_exits_restore_v2**; the physical formulation remains unchanged. The old coarse Cass failed final NPZ is explicitly **inadmissible** and preserved with `FAILED_STATE_VALIDITY.json`; its accepted CSV prefix remains valid. Complete default/Cass replays and a corrected coarse refusal are recorded in `Transaction_Contract_Verification.json`. This repair changes rejected-state handling, not the successful numerical equations or acceptance tolerances.

The original common-temperature baseline completed 648 h, then report generation failed on a relative-path conversion. Its SHA-verified 648 h water state and complete scalar history recover that trajectory. Global water defect is about 1.54e-13 m3/m. Lost local/phase/thermostat accumulators remain unavailable. The code now resolves paths before execution; other common-temperature controls retain their full ledgers. SF metadata and rain-run path preflights are preserved separately from valid reruns.

## 7. Full MF III reconstruction, including rain period

Separate closed-water temperature windows are:

{table(closed)}

![Complete MF III time histories](MFIII_Full_Record.png)

The full 24–840 h MAEs are approximately 21.145/11.362/29.886 C. Large systematic deficits remain despite numerical conservation. The default closed-water model cannot claim to reconstruct rainfall-driven rewetting.

A separate measured-rain/Epot=0 scenario uses the existing surface contract: infiltration=min(rain,Ksat), excess runoff, no ponding, and incoming rain temperature equal to air as an assumption. Hour-ending precipitation rates are used; 95.2 mm is supplied after issue through 840 h. Potential evaporation is an explicit zero scenario, not measured demand. No surface atmospheric energy balance is inferred. These runs retain accepted exchange counters and phase enthalpy. Their moisture scores are:

{table(rain)}

The rainfall sensitivity changes replenishment and rewetting, but does not validate the complete atmosphere–soil–cable problem. In particular, a model that already fails to dry before rain cannot be declared successful because its final wet state resembles a later measurement.

## 8. What is established and what remains unresolved

The audit establishes corrected conservation and nonlinear/numerical contracts, trustworthy case isolation, preserved execution provenance, independent contact-transfer testing, and strong conditional sensitivity to the soil thermal field. It excludes the tested small current-processing errors and a universally transferable fitted contact resistance as complete explanations.

It does not establish actual cable/soil contact, the spatial dry front, the real initial field, the FDR sensitivity kernel, dry-range film conductivity, field clay fraction, complete atmospheric demand or a valid universal temperature-dependent conductivity decomposition. The [EC-5 manufacturer specification](https://metergroup.com/products/ech20-ec-5-soil-moisture-sensor/) documents calibration and temperature limits; the field paper's nominal +/-0.03 moisture accuracy is not a Gaussian error bar or a basis for altering observations. No temperature correction is inferred using a simulated soil temperature. The severe-drying time history remains evidence to explain.

The decisive next evidence would be coincident spatial soil temperatures and sensor coordinates/orientation/calibration; field-material drying/wetting retention and K below theta=0.0584; conductive-versus-apparent thermal measurements across relevant temperatures; actual contact/placement observations; and the surface forcing needed for an independently specified water/energy balance. These measurements would distinguish a wrongly placed/insulated thermal field from an inadequate dry-range hydraulic closure. Additional unconstrained MAE fitting cannot make that distinction.

All hypotheses, failures, partial intervals, source snapshots, numerical results and historical outputs are retained. No operational rating, certified ampacity or field validation is claimed.
'''
(a.out/'Darmstadt_Investigation_Report.md').write_text(report,encoding='utf8')
for name in ['Full_Thermal_Reconstruction.csv','MFIII_Separate_Windows.csv','Locked_Temperature_Hydraulic_Controls.csv','Numerical_Comparisons.json','Assessment_Summary.json','Hydraulic_Execution_Settings.csv','MFIII_Full_Record.png','Hydraulic_Mechanisms.png']:
 shutil.copy2(a.assessment/name,a.out/name)
print('Investigation report, hypothesis register and numerical exhibits written.')
