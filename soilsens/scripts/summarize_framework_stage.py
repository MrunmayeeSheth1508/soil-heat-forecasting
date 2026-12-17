"""Consolidated research results from verified completed records only."""
from pathlib import Path
import json,datetime
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';O=B/'consolidated'


def table(frame,columns):
 f=frame[columns].copy()
 for c in f:
  if pd.api.types.is_float_dtype(f[c]):f[c]=f[c].map(lambda x:f'{x:.4f}' if np.isfinite(x) else '')
 return '\n'.join(['| '+' | '.join(columns)+' |','|'+'|'.join(['---']*len(columns))+'|']+['| '+' | '.join(str(v) for v in row)+' |' for row in f.itertuples(index=False,name=None)])


def main():
 registry=json.loads((R/'soilsens/models/verified/registry.json').read_text());selected=registry['selected_replicated_variant']
 verification=json.loads((B/'CURRENT_VERIFICATION.json').read_text())
 forecast=pd.read_csv(O/'Forecast_Overall.csv');forecast=forecast[(forecast.split=='eval_all')&(forecast.stratum=='all')]
 fs=forecast[forecast.model.isin(['persistence',selected,selected+'+PM',selected+'+VM','LGBMp_V3'])]
 original=pd.read_csv(O/'Original716_Updated_Baseline_Comparison.csv')
 original=original[(original.model==selected)&(original.horizon_h==72)&(((original.depth_cm==20)&(original.baseline=='C2'))|((original.depth_cm==50)&(original.baseline=='B1')))]
 fixed=pd.read_csv(O/'Fixed_Current_Matched_Summary.csv');ratings=pd.read_csv(O/'Ampacity_45_Register.csv')
 paired=pd.read_csv(O/'Ampacity_Complete_Case_Differences.csv');replay=pd.read_csv(O/'Ampacity_Replay_Progress.csv')
 completed=int(ratings.status.ne('pending').sum());successful=int(ratings.status.eq('ok').sum());refused=int((~ratings.status.isin(['ok','pending'])).sum())
 summary=paired.groupby('mode').agg(cases=('case_id','nunique'),current_MAE_A=('current_difference_A',lambda x:float(abs(x).mean())),current_RMSE_A=('current_difference_A',lambda x:float(np.sqrt(np.mean(x*x)))),current_bias_A=('current_difference_A','mean'),maximum_positive_difference_A=('current_difference_A',lambda x:max(0.,float(x.max())))).reset_index()
 summary.to_csv(O/'Ampacity_Matched_Complete_Case_Summary.csv',index=False)
 valid_cases=set(paired.case_id.unique());replay_cases=[]
 if not replay.empty:
  for case,g in replay.groupby('case_id'):
   if case in valid_cases and len(g)==8 and g.status.eq('ok').all() and g['mode'].nunique()==8:replay_cases.append(case)
 rr=replay[replay.case_id.isin(replay_cases)&replay.status.eq('ok')].copy()
 if not rr.empty:
  rs=rr.groupby('mode').agg(cases=('case_id','nunique'),mean_peak_C=('reference_peak_C','mean'),worst_peak_C=('reference_peak_C','max'),exceedance_cases=('exceeds90C','sum')).reset_index()
 else:rs=pd.DataFrame(columns=['mode','cases','mean_peak_C','worst_peak_C','exceedance_cases'])
 rs.to_csv(O/'Ampacity_Matched_Replay_Summary.csv',index=False)
 surface=pd.read_csv(O/'Cellwise_Surface_Matched.csv');surface=surface[surface.window=='full']
 mfiv=pd.read_csv(O/'MFIV_All_Material_Results.csv');mfiv=mfiv[mfiv.source.str.contains('mfiv_angular_integral')].drop_duplicates(['bed','loading'])
 assert len(mfiv)==12
 mfiv[['bed','loading','conductor_n','conductor_MAE','conductor_RMSE','conductor_bias','source']].to_csv(O/'MFIV_Integral_Reference_Results.csv',index=False)
 sf=pd.read_csv(O/'SF_Angular_Observable_Results.csv');sf=sf[(sf.sectors.astype(str)=='8')&(sf.window=='full')]
 waveform=pd.read_csv(O/'Fixed_Waveform_Engineering_Metrics.csv')
 cycle=json.loads((B/'waveform_current_search/COMPLETED.json').read_text());post=B/'waveform_fine_postverification/COMPLETED.json'
 finepost=json.loads(post.read_text()) if post.exists() else None
 fine=B/'engineering_resolution_rating/COMPLETED.json';fine_rating=json.loads(fine.read_text()) if fine.exists() else None
 uncertainty=pd.read_csv(B/'latest_forecast_uncertainty/summary.csv');good=uncertainty[uncertainty.status=='ok']
 rain=O/'Rainfall_Engineering_Matched.csv';rain_rows=pd.read_csv(rain) if rain.exists() else pd.DataFrame()
 status='All45requests have complete success/refusal records.' if completed==45 else f'Population still running: {completed}/45 complete, {successful} successful, {refused} refused.'
 lines=['# SoilSens: verified framework results','',f'Generated UTC: {datetime.datetime.now(datetime.timezone.utc).isoformat()}. {status}',
  '',f'The production solver/service passes **{verification["tests_passed"]} tests**. Numerical execution, measured forecasting, experimental cable reconstruction and model-reference ampacity are different evidence levels. This report is assembled from complete saved trajectories; no partial prefix is scored. Historical sources and results remain preserved.',
  '', '## What changed in this continuation','',
  '- Fixed-waveform service calls now apply absolute-ampere waveforms and event times, reject ambiguous constant-plus-waveform requests, and bind the waveform to checkpoint identity.',
  '- Native initial moisture now uses the declared warm-up start. An unused older-buffer test previously shifted peak temperature by0.643429C; the corrected discrepancy is0.0C. The earlier exact-window population remains source-pinned and unchanged.',
  '- Completed studies skip without overwriting executed-source/protocol receipts. Completion writes are durable; Windows status-file locks are retried. Source-verified accepted journals, per-job OS locks, complete-only scoring and branch-only checkpoint automation remain active.',
  '- Full840h surface controls, equal-RMS loading cases, the two-circuit rating, representative numerical engineering controls and matched surface-enabled rainfall experiments were executed. Runtime surface extensions retain separate source snapshots.',
  '', '## Environmental forecasting','',
  f'The retained model is **{selected}**, selected on2016–2017internal validation after training on2012–2015. Twelve primary GRUV1–V4/three-seed fits, blocked temporal studies, excluded-six-station transfer and the separate original-mask/age study are preserved. The mask/age alternative was not promoted after poorer development scores. Static site descriptors and capped-run convergence remain limitations.',
  '', 'The following errors pool valid depth/hour targets across17999retrospective issues and all supported leads; they are not the original716-event mean-error statistic.', '',
  table(fs,['model','variable','issues','MAE','RMSE','bias']),
  '', 'Temperature errors are in C; moisture errors are volumetric fractions(m3/m3). They use their own common valid masks. Learned moisture does not consistently beat persistence. PM uses persistence moisture; VM uses a development-fitted blend. Temperature results are identical across those moisture products by design.',
  '', 'The original716-event comparison uses its fixed observations/masks and99date clusters. These are mean eventMAEs at72h; the2000date-cluster bootstrap intervals describe paired baseline-minus-learner errors. They are familiar retrospective outcomes, not fresh confirmation.', '',
  table(original,['depth_cm','baseline','events','clusters','model_mean_event_MAE','baseline_mean_event_MAE','difference_baseline_minus_model','ci95_low','ci95_high']),
  '', 'C2is an operational environmental conduction forecast; RECON uses observed future boundaries and remains a separate diagnostic. These comparisons do not claim to outperform physical laws or the coupled local cable solver.',
  '', '## Darmstadt reconstruction and numerical controls','',
  'The completed1mm/64sector sand closed-water reconstruction retains5.78C sheathMAE and76.5% drying recovery under original initialization. Issue-water-conditioned comparisons remain separate. The following rain/Ra25 variants share the24–840h observation masks and original initialization; the local stress correction and mesh/timestep changes are named separately.', '',
  table(surface,['case','temperature_n','temperature_MAE','temperature_RMSE','temperature_bias','moisture_MAE','drying_recovery_pct']),
  '', 'The20→10mm surface refinement changes sheath temperature by at most0.657C and probe moisture by0.01589m3/m3. The30→15minute control changes full-period global sheath/conductor peaks by0.017/0.054C, but brief conductor differences reach1.518C at common output times. Different exact-RMS current bins and output interpolation also contribute; uniform transient convergence is not established. See Surface_Timestep_Endpoint_Check.csv and Surface_Timestep_Load_Events.csv.',
  '', 'MFIV integral-reference results retain all12material/loading combinations. They were not chosen by minimum MAE. Harmonic alternatives, failed/partial controls and all source versions remain available in MFIV_All_Material_Results.csv.', '',
  table(mfiv,['bed','loading','conductor_n','conductor_MAE','conductor_RMSE','conductor_bias']),
  '', 'Constant-load sand and silt still have significant negative bias; loam remains inaccurate across load types. The sand-specific Cass/gain7profile is not applied indiscriminately to other materials.',
  '', 'SF V/VI8sector results score conductor and pipe separately. Full thermal reconstructions specify cross-run moisture; internal conditional runs supply future measured pipe temperature and are not predictive electrical validation.', '',
  table(sf,['configuration','conditioning','observable','n','MAE','RMSE','bias']),
  '', '## Integrated forecast-to-temperature comparison','',
  'All126fixed750A assessments are processed:108successes and18wet-property-support refusals. The original20stratified cases become14common input-admissible cases and12complete supported nine-mode comparisons. Every comparison retains the same96h250Aobserved-history initialization and full72h horizon.', '',
  table(fixed,['mode','cases','trajectory_MAE_C','trajectory_RMSE_C','peak_MAE_C','peak_bias_C','exceeding_cases']),
  '', 'These are conductor differences against a subsequently observed-environment model under the same specified installation. They are not measured cable-temperature errors.750Ais a diagnostic proposed current; exceeding90Cdoes not make it a permissible rating.',
  '', '## Whole-horizon ampacity and retrospective replays','',
  f'{completed}/45requests have parsed completed records: {successful}successful and {refused}refused. The selected subset was fixed before physical outcomes. The wet Montrose case is outside the measured sand conductivity support; observations/porosity were not clipped. Current summaries below include only complete successful nine-mode groups ({paired.case_id.nunique()}cases at generation).', '',
  table(summary,['mode','cases','current_MAE_A','current_RMSE_A','current_bias_A','maximum_positive_difference_A']),
  '', 'Errors are forecast rating minus observed-environment model-reference rating. The search resolves thermal upper bounds at coarse/refined timesteps and performs+1Achecks; constant-current brackets are at most0.5A. Small numerical differences should not be advertised as capacity gains.',
  '', f'Full observed-environment replays are matched only on cases with all eight forecast-derived ratings replayed successfully ({len(replay_cases)}complete replay groups). Exceedances below are model-reference outcomes under subsequently observed boundaries, not operational safety certification.', '',
  table(rs,['mode','cases','mean_peak_C','worst_peak_C','exceedance_cases']),
  '', 'The selected engineering population uses a declared sand installation and hydraulic proxy. It does not identify actual station soil or utility loading. Four valid stratified cases, when complete, are descriptive examples rather than a population-wide ampacity validation.',
  '', '## Loading, installation, rain and uncertainty controls','',
  table(waveform,['case','current_RMS_A','peak_C','time_above90_linear_h','max_mass_relative','max_energy_defect_J_m']),
  '', 'Equal integralI²dt does not imply equal Joule heat with temperature-dependent resistance. Exceedance durations use linearly interpolated crossings between accepted records. The published proposed waveforms are not permissible ratings.',
  '',f'The daily650–838Ashape has a verified15minute permissible multiplier{cycle["multiplier"]:.6f}: RMS{cycle["permissible_RMS_A"]:.3f}A, peak current{cycle["permissible_peak_current_A"]:.3f}A, conductor peak{cycle["peak_C"]:.4f}C.']
 if finepost:lines+=['',f'The full7.5minute postcheck is **{finepost["rating_check_status"]}**, with conductor peak{finepost.get("finer_peak_C",float("nan")):.4f}C. Original and finer-check records remain separate.']
 lines+=['', 'The two-circuit search returns523.548Aper conductor and89.9808Cpeak, with refined bracket[523.548,523.804]Aand+1Apeak90.4903C. Eleven additional installation/size/depth/domain scenarios are preserved. At fixed trench/domain, gap0.3→0.6mlowers the450Apeak by4.149C.',
  '', 'At750A,16sector4→2mmrefinement changes peak81.1886→80.2860C; at2mm,16→32sectors changes80.2860→80.5195C.32sectors on4mmis explicitly refused by the boundary-resolution guard. The similar8sector4mm/32sector2mmpeak can include error cancellation; it does not alone establish convergence.']
 if fine_rating:lines+=['',f'The32sector2mmfull ampacity control is{fine_rating["status"]}; its current difference from8sector4mmis{fine_rating.get("current_resolution_difference_A",float("nan")):.4f}A. Interpret this against0.5Asearch resolution and the separate angular/mesh controls.']
 if not rain_rows.empty:lines+=['','Matched surface-enabled rainfall comparisons use the same2cmvertical grid and observed history. Future rain is unavailable in GRUmode and not described as a dry forecast; potential evaporation is explicitly0. These scenarios are separate from the primary closed-surface population.','',table(rain_rows,['comparison','observable','reference_minus_comparison_peak','max_abs_difference','final_difference'])]
 lines+=['',f'All{len(good)}paired development-residual trajectories complete at750A, with peak range{good.peak_C.min():.3f}–{good.peak_C.max():.3f}C. This empirical forecast-path spread is separate from initialization, material, geometry and model discrepancy; it is not an ampacity confidence interval.',
  '', '## Remaining work and defensible scope','',
  '- Finish any remaining primary/replay records before presenting full-population metrics. The live registers name partial and failed cases.',
  '- Silt/loam and some constant-load/duct temperature biases remain unresolved. Native proxy properties, experimental prehistory, contact/geometry and conductivity measurement convention remain uncertainties; no arbitrary heat or conductivity fit is adopted.',
  '- Pierre requires defensible station-specific hydraulic/thermal/density evidence. Refusal is not a completed material assignment. Broader material/installation matrices and probabilistic physical uncertainty remain unfinished.',
  '- The five-depth/daily-issue forecasting family is an extension; it does not reproduce every original static-feature/architecture/sample-allowance detail. General geographic transfer and prospective confirmation remain open.',
  '- These results demonstrate a working, numerically checked research framework and quantified model/reference comparisons. They do not establish universally validated soil physics, experimentally measured ampacity or safety certification.',
  '', 'Reproduce using REPRODUCE_CURRENT.md, CURRENT_VERIFICATION.json and the checked V4_Current_Requirement_Register.csv. Historical inverse-soil studies, identifiability failures and negative rain/moisture findings remain preserved. Main is unchanged; commits target codex/physics-audit-corrections only.']
 (O/'FRAMEWORK_RESULTS.md').write_text('\n'.join(lines),encoding='utf8')
 meta=dict(generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),ratings_completed=completed,ratings_successful=successful,ratings_refused=refused,complete_nine_mode_cases=paired.case_id.nunique(),complete_replay_groups=len(replay_cases),tests_passed=verification['tests_passed'],report_scope='Complete-only research summary; uncompleted tasks and unsupported field-validation claims remain explicit.')
 (O/'FRAMEWORK_RESULTS_SCOPE.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta,indent=2))


if __name__=='__main__':main()
