"""Consolidated final-system report; never marks incomplete experiments complete."""
from pathlib import Path
import sys,json,hashlib,datetime
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
if not R.exists():R=Path(__file__).resolve().parents[4]
B=R/'soilsens/results/final_design_20261218';OLD=R/'soilsens/results/framework_20261217/consolidated'


def md(frame):
 def val(x):
  if pd.isna(x):return '—'
  return f'{x:.6g}' if isinstance(x,(float,np.floating)) else str(x)
 if frame.empty:return 'No complete records yet.'
 return '| '+' | '.join(frame.columns)+' |\n| '+' | '.join(['---']*len(frame.columns))+' |\n'+'\n'.join('| '+' | '.join(val(v) for v in row)+' |' for row in frame.itertuples(index=False,name=None))


def main():
 verification=json.loads((B/'CURRENT_VERIFICATION.json').read_text());register=pd.read_csv(B/'Final_Engineering_Register.csv');equivalence=pd.read_csv(B/'Final_Matched_Equivalence.csv')
 main_complete=(B/'ENGINEERING_COMPLETED.json').exists();physical_complete=json.loads((B/'FINAL_RESULTS_SCOPE.json').read_text())['physical_reference840h_complete'];replays_complete=(B/'REFERENCE_REPLAYS_COMPLETED.json').exists();initialization_complete=(B/'INITIALIZATION_REVALIDATION_COMPLETED.json').exists();surface_complete=(B/'SURFACE_REFERENCE_COMPLETED.json').exists();complete=main_complete and physical_complete and replays_complete and initialization_complete and surface_complete
 now=datetime.datetime.now(datetime.timezone.utc).isoformat();status='Targeted adoption/revalidation stage completed' if complete else 'Targeted adoption/revalidation is still running'
 adopted=pd.read_csv(B/'DESIGN_ADOPTION_REGISTER.csv')
 forecasts=pd.read_csv(OLD/'Forecast_Overall.csv');forecast=forecasts[(forecasts.split=='eval_all')&(forecasts.stratum=='all')&forecasts.model.isin(['persistence','LGBMp_V3','GRUr_V4','GRUr_V4+PM','GRUr_V4+VM'])]
 forecast=forecast[['model','variable','issues','n','MAE','RMSE','bias']]
 forecast.to_csv(B/'Final_Forecast_Metrics_Unchanged_Model.csv',index=False)
 fixed=pd.read_csv(OLD/'Fixed_Current_Matched_Summary.csv');ratings=pd.read_csv(OLD/'Ampacity_Matched_Complete_Case_Summary.csv');replays=pd.read_csv(OLD/'Ampacity_Matched_Replay_Summary.csv')
 for name,f in [('Final_Compatible_Screening_Fixed',fixed),('Final_Compatible_Screening_Ratings',ratings),('Final_Compatible_Screening_Replays',replays)]:
  f=f.copy();f['physical_profile']='sand_closed_screening_v2 compatible';f['evidence_status']='Reused unchanged operators/input windows, with production equivalence';f.to_csv(B/(name+'.csv'),index=False)
 newratings=register[register.case.str.endswith('_rating')].copy();newreplays=register[register.case.str.endswith('_observed_replay')].copy()
 reference_text=md(pd.read_csv(B/'Final_Reference_Rating_Comparison.csv')[['mode','current_A','current_error_A','refined_lower_A','refined_upper_A','observed_replay_peak_C','observed_replay_exceedance_C','observed_replay_time_above_limit_h']]) if (B/'Final_Reference_Rating_Comparison.csv').exists() else 'Reference rating and replay comparison is not complete yet.'
 trajectory_text=md(pd.read_csv(B/'Final_Reference_Rating_Comparison.csv')[['mode','same_current_temperature_MAE_C','same_current_temperature_RMSE_C','same_current_temperature_bias_C','same_current_temperature_peak_error_C']]) if (B/'Final_Reference_Rating_Comparison.csv').exists() else ''
 environmental_text=''
 if (B/'Final_Reference_Environmental_Metrics.csv').exists():
  environmental=pd.read_csv(B/'Final_Reference_Environmental_Metrics.csv')
  environmental_text=md(environmental[environmental.depth_cm=='all'][['mode','variable','unit','n','MAE','RMSE','bias']])
 surface_text=md(pd.read_csv(B/'Final_Surface_Reference_Matched.csv')[['observable','n','MAE','RMSE','bias','peak_difference']]) if (B/'Final_Surface_Reference_Matched.csv').exists() else 'Fine surface engineering pair is not complete yet.'
 physical_text='The final reference840h run is not complete and is not scored. Historical full840h controls remain explicitly versioned.';physical_caveat=''
 if physical_complete:
  p=pd.read_csv(B/'Final_Darmstadt_Matched_Metrics.csv');physical_text=md(p[p.window=='full'][['case','temperature_n','temperature_MAE','temperature_RMSE','temperature_bias','temperature_peak_error','moisture_MAE','moisture_RMSE','drying_recovery_pct','rewetting_delta']])
  final=p[(p.window=='full')&p['case'].str.startswith('Final')].iloc[0]
  physical_caveat=f"The final weather-forced run has sheath bias {final.temperature_bias:.2f} C and peak error {final.temperature_peak_error:.2f} C over the matched full window. Drying recovery of {final.drying_recovery_pct:.1f}% describes the amount at 648 h; it does not establish accurate onset or trajectory. Drying remains delayed, modeled moisture is biased high, and rewetting timing/overshoot are imperfect. The numerical correction and measured-error improvement therefore do not constitute complete physical validation."
 fig,axes=plt.subplots(1,3,figsize=(13,4.8),layout='constrained')
 for ax,var,label in [(axes[0],'T','Temperature MAE (°C)'),(axes[1],'M','Moisture MAE (m³/m³)')]:
  f=forecast[forecast.variable==var];ax.bar(f.model,f.MAE);ax.set_ylabel(label);ax.set_title('Environmental forecasts',fontsize=10);ax.tick_params(axis='x',rotation=55,labelsize=9);ax.grid(axis='y',alpha=.2)
 f=ratings[ratings['mode'].isin(['fixed_reference','persistence','LGBMp_V3','GRUr_V4'])];axes[2].bar(f['mode'],f.current_MAE_A);axes[2].set_ylabel('Permissible-current MAE (A)');axes[2].set_title('Screening model reference',fontsize=10);axes[2].tick_params(axis='x',rotation=55,labelsize=9);axes[2].grid(axis='y',alpha=.2)
 fig.suptitle('Retained environmental forecasting and final-compatible closed screening\n17,999 forecast issues across depths/leads; four complete matched rating cases',fontsize=12)
 fig.savefig(B/'Final_Forecast_Engineering_Context.png',dpi=175);fig.savefig(B/'Final_Forecast_Engineering_Context.pdf');plt.close(fig)
 report=f'''# SoilSens consolidated design and verified results

Generated UTC: {now}. **{status}.** The full original V4 scope and field validation remain incomplete; see FINAL_V4_SCOPE.json. This report distinguishes experimental cable reconstruction, environmental forecasting, scenario studies and retrospective model-reference ampacity.

## Implemented final design

The production implementation retains conservative water/phase enthalpy accounting, transaction rollback, bounded nested work, temperature-dependent electrical losses, bulk cable/material storage, angular cable spreading and actual conductor-hotspot limits. Kirchhoff integral liquid mobility and the published thermal-liquid/vapour mechanisms are retained within their declared material scope. No artificial electrical heating factor, arbitrary porosity, evaluation-fitted conductivity or static contact resistance is introduced.

The existing moisture-limited evaporation law now uses the accepted moisture **at each actual top cell**, instead of the row mean. This prevents a moist neighbour from imposing evaporation on a locally dry cell. Local liquid/vapour boundary fluxes and their separate enthalpy remain local; scalar water counters integrate physical surface-face areas. The correction is production code, not a runtime patch. Manufactured dry/wet, unequal-area, mixed-material, conservation and regression checks passed. This reduced boundary is not an atmospheric energy-balance model.

Native moisture and the local thermal reference initialize at the declared warm-up start rather than the earliest unused environment buffer. The expanded full72hcheck diagnosed a further0.208961Cthermal offset after the moisture-only correction; the earlier two runs remain diagnostic controls. Temperature-varying and fractional-start regression tests and new complete72hcorrected cases distinguish the final fix from that historical result. Absolute-amperes fixed waveforms and exact events reach the solver; a waveform search returns a dimensionless multiplier. Ambiguous loading is refused. Whole-horizon current searches retain refined thermal brackets, a+1Acheck and numerical-failure refusal. Default operational-hour normalization is verified through the registered forecaster and environment factory.

The exact options are in RECOMMENDED_CONFIGURATIONS.json and DEFAULT_INSTALLATION_GEOMETRY.json. Four named profiles distinguish closed/surface and screening/reference:4mm/8sectors versus2mm/32sectors; surface vertical caps20mm versus10mm. Sand-specific Cass/Saito clay0.01, published gain7, conductive-reference20C, labelled curve gaps and dry continuation are explicit study assumptions. They are not assigned to silt/loam or inferred from station location. The measurement convention and native hydraulic proxy remain uncertain. The explicit gain7cross term is distinct from the disabled legacy head-scaling flag.

Constant-current reference search uses1h/.25h verification; waveform verification uses.125h. Prior250A/96h is a declared comparable initialization scenario, not identified site history or guaranteed thermal equilibrium. Supported installations retain their actual cable construction and depth convention. The main engineering benchmark explicitly uses single_direct; omission of arrangement retains the builder's single_ducted default, documented in DEFAULT_INSTALLATION_GEOMETRY.json. Surface forcing requires explicit evaporation demand/source; future rain is unavailable in deployable forecast modes. Closed and weather-forced results are never combined as one configuration.

## Adoption, evidence and numerical verification

DESIGN_ADOPTION_REGISTER.csv contains {len(adopted)} decisions with separate diagnosed/implemented/verified/integrated/enabled/rejected/unresolved fields. EVIDENCE_IMPACT_REGISTER.csv distinguishes retained, superseded, invalidated, diagnostic and unresolved evidence. CURRENT_VERIFICATION.json binds the **{verification['tests_passed']} passing tests** to exact source bytes; the 223-, 230- and 231-test checkpoints remain archived. VERIFIED_SOURCE_ARCHIVE.json preserves byte-exact sources for strict replay, including line endings. No convergence or conservation guard was relaxed. Current searches choose the lower feasible current from coarse and refined brackets, requiring feasibility on both. The reported peak/trajectory uses the larger of their tested peaks; accepted_trajectory_dt_h records its timestep. The +1 A flag may be established by either member of this conservative envelope; peak_plus_1_C reports the finer probe alone. Distinct brackets and timesteps remain exported.

EVIDENCE_REUSE_VERIFICATION.json establishes unchanged closed operators, identical hydraulic AST outside the top-flux branch, exact96h input windows, unchanged selected model/scaler, and full72h output equivalence. Thus the old closed matched campaign is final-compatible **screening** evidence, not newly executed fine-reference/field validation. Old row-mean evaporation results are controls; affected unused-buffer, ignored-waveform and shared-GRU-mode results are not final predictions. Contact/temperature/dry-zone interventions remain conditional or rejected defaults.

The following complete-run differences use identical output times and0–72h windows. Temperature and moisture equality do not by themselves prove general physical accuracy.

{md(equivalence[['comparison','observable','n','max_abs_difference','RMSE','bias']])}

## Final public implementation: executed engineering cases

{md(register[['case','status','evidence_status','profile','peak_C','I_star_A','multiplier','max_mass_relative','max_energy_defect_J_m']])}

Only complete72h trajectories are scored. Rows marked superseded thermal-buffer diagnostics are preserved before-correction controls and are excluded as final-model predictions. Earlier exact-window source revisions are retained only with the explicit equivalence proof. Positive current or multiplier is usable only when the numerical search verification flags pass. Refusals/errors remain in the register; a failed candidate never becomes a rating. Fixed proposed-load temperatures above90C are diagnostics of excessive loading, not permissible limits.

The final-reference matched rain-case searches and subsequent observed-environment replays are below. Their environmental inputs differ by information mode, while physical settings and observed prehistory are matched. Small current differences must be interpreted against the thermal brackets and numerical sensitivity.

{md(newratings[['case','status','I_star_A','multiplier','waveform_rms_A','waveform_peak_A','peak_C']])}

Waveform RMS is integrated exactly over its declared 0–72 h piecewise loading. Its RMS and peak amperes describe the scaled waveform; they do not imply thermal equivalence to a constant current.

{md(newreplays[['case','status','peak_C']])}

{reference_text}

Current errors above use the subsequently observed-environment rating as the model reference. The replay column applies each forecast-derived current to the identical observed environmental arrays over the complete 72 h. Equal forecast-derived currents produce coincident observed-environment replays by construction. The CSV also reports complete-trajectory temperature MAE/RMSE/bias/peak error for each forecast versus its replay at the identical current; these are model-reference errors, not instrumented cable errors. Time above the limit uses linear crossings between accepted 0.25 h output samples. These results cover one final-reference case; they supplement the broader screening population without establishing a general forecast ranking or field safety.

{trajectory_text}

In this case GRU reduces the conductor-trajectory MAE from about 0.105 to 0.071 C while producing the same resolved permissible current as persistence. Both exceed the observed-environment model limit by about 0.207 C for 0.857 h; the peak underprediction remains slightly larger for GRU. Improved average trajectory error does not establish safer current limits.

The exact environmental inputs for this same issue are scored below at leads 1–72 h over five observed depths; depth-specific metrics remain in Final_Reference_Environmental_Metrics.csv. Past arrays are identical across modes, and this case has no filled moisture observations. These are one-issue environmental forecast errors, not measured cable errors or a new independent forecasting benchmark. Unavailable future rain is not scored as a predicted zero.

{environmental_text}

The exact recommended surface-reference engineering profile is checked separately at750A using observed and GRU environmental inputs. Both runs retain identical past forcing and the explicit zero-demand scenario. These engineering equivalence runs test rainfall/routing/initialization; zero demand does not exercise the evaporation limiter. Nonzero evaporation is covered by the manufactured tests and the complete 840 h weather-forced reconstruction, whose numerical settings differ from historical controls. The following are modeled-state differences, not measured cable/moisture errors; future rain is unavailable in the GRU mode, so differences are not attributed solely to temperature forecasting.

{surface_text}

## Darmstadt: measured experiments and material transfer

The final production weather-forced comparison below uses all24–840h measured observation times, with separate original thermal-only96h experimental initialization. Measured electrical current drives every future step. Hargreaves/Ra25is an explicit demand scenario using the experimental weather; it is not an operational future-weather product or a parameter fitted to temperature MAE. Earlier4mm/8sector results and final2mm/32sector/.25h results are named separately; changes are not attributed solely to evaporation. Primary24–648h drying and648–840h rewetting metrics are in Final_Darmstadt_Matched_Metrics.csv.

{physical_text}

{physical_caveat}

The closed-water1mm64sector5.78C/76.5%drying result remains same-formulation numerical/measured evidence under its original initialization, not the score of the weather-forced profile. Full840h32sector2→1mm and1mm32→64sector sheath differences were at most0.26C and0.23C. Surface10/20mm fronts remain moisture-sensitive. Brief conductor transients are less uniformly converged than global peaks, partly because exact-RMS electrical bins change with timestep. No universal convergence claim follows.

All12MFIV integral-reference transfers remain visible in the original matched table; no per-case selection by lower MAE was made.

{md(pd.read_csv(OLD/'MFIV_Integral_Reference_Results.csv').drop(columns=['source']))}

Constant-load sand/silt and loam remain inaccurate. SF V/VI full thermal conductor MAEs are8.49/6.65C and pipe MAEs3.91/2.32C; those reconstructions specify cross-run moisture. Conditional measured-pipe results are not predictive electrical validation. These configurations are not silently assigned the sand feedback coefficients. The final design is material-scoped rather than a claim of solved cohesive-soil physics.

## Environmental forecasts retained without retraining

No adopted change alters forecast inputs, features, targets, loss or training. The selected GRUr_V4seed20260003checkpoint/scaler and2012–2015training/2016–2017internal-validation protocol are unchanged. Twelve primary GRUV1–V4/three-seed fits, blocked temporal and six-station exclusion evaluations remain preserved. The original-mask/age alternative is not promoted after worse development evidence. Static site features, capped-run convergence and an all-development refit remain gaps; retrospective evaluation is not fresh prospective confirmation.

{md(forecast)}

These pool valid depth/hour targets across17999retrospective issues; they are not the original716-event statistic. Original716events/99clusters retain20cm72h mean eventMAE0.5855C versus operational environmental conduction0.9412C, and50cm0.2966C versus persistence0.3951C. Those reduced environmental baselines are distinct from the local cable solver and physical laws. Learned moisture does not consistently beat persistence; PM/VM products remain explicit.

## Integrated engineering value: preserved matched screening population

The126fixed750Arequests yielded108successes/18wet-property refusals, leaving12complete nine-mode cases. All45rating requests are terminal:36valid and9wet-end measured-property refusals, giving4complete nine-mode cases and32observed-environment replays. No observations or porosity were clipped to force Montrose/Pierre through a sand proxy.

{md(fixed)}

{md(ratings)}

{md(replays)}

These temperature/current errors compare forecast-driven outputs with the same model under subsequently observed boundaries. They are not measured cable/ampacity errors or certified safety margins. GRUcurrent MAE0.806A versus persistence1.506A is a small scenario-dependent model-reference improvement, alongside much larger material/model/prehistory uncertainties. All12paired forecast-residual paths remain complete, with750Apeak79.947–80.829C; that spread excludes physical uncertainty and is not an ampacity confidence interval.48/96/144hprehistory effects are reported separately rather than pooled into an unsupported confidence interval.

The prior two-circuit523.548A/conductor, installation/spacing controls, transport ablations and cyclic sensitivity remain versioned closed-operator evidence. Full-factorial material/climate/installation uncertainty is not complete. Similar8sector4mm and32sector2mm currents at.5Asearch resolution can include error cancellation; separate16sector and full840hcontrols remain necessary.

## Reproduce and integrate

Use REPRODUCE_FINAL.md for exact commands and resume procedures, API_UI_HANDOVER.md for the request/status/units/provenance contract, and FINAL_V4_TRACEABILITY.csv for implemented/executed/unresolved scope. Figures are generated from the cited complete tables and state signatures. UI files are unchanged. Verified commits are pushed only to codex/physics-audit-corrections; main is not merged.
'''
 # Improve prose spacing without touching numeric values or tabulated identifiers.
 for before,after in {
  'full72hcheck':'full 72 h check','further0.208961Cthermal':'further 0.208961°C thermal',
  'new complete72hcorrected':'new complete 72 h corrected','a+1Acheck':'a +1 A check',
  'screening/reference:4mm/8sectors versus2mm/32sectors':'screening/reference: 4 mm/8 sectors versus 2 mm/32 sectors',
  'caps20mm versus10mm':'caps 20 mm versus 10 mm','clay0.01':'clay fraction 0.01',
  'conductive-reference20C':'conductive reference at 20°C','gain7cross':'gain 7 cross',
  'uses1h/.25h':'uses 1 h/0.25 h','uses.125h':'uses 0.125 h',
  'Prior250A/96h':'Prior 250 A/96 h','identical96h':'identical 96 h',
  'exact96h':'exact 96 h','full72h':'full 72 h','Only complete72h':'Only complete 72 h',
  'and0–72h':'and 0–72 h','above90C':'above 90°C','at750A':'at 750 A',
  'all24–840h':'all 24–840 h','thermal-only96h':'thermal-only 96 h',
  'Hargreaves/Ra25is':'Hargreaves/Ra25 is','Earlier4mm/8sector':'Earlier 4 mm/8 sector',
  'final2mm/32sector/.25h':'final 2 mm/32 sector/0.25 h',
  'Primary24–648h':'Primary 24–648 h','and648–840h':'and 648–840 h',
  'closed-water1mm64sector5.78C/76.5%drying':'closed-water 1 mm/64 sector result (5.78°C MAE, 76.5% drying)',
  'Full840h32sector2→1mm and1mm32→64sector':'Full 840 h checks at 32 sectors (2→1 mm) and 1 mm (32→64 sectors)',
  'most0.26C and0.23C':'most 0.26°C and 0.23°C','Surface10/20mm':'Surface 10/20 mm',
  'All12MFIV':'All 12 MF IV','are8.49/6.65C':'are 8.49/6.65°C','MAEs3.91/2.32C':'MAEs 3.91/2.32°C',
  'GRUr_V4seed20260003checkpoint/scaler and2012–2015training/2016–2017internal-validation':'GRUr_V4 seed 20260003 checkpoint/scaler and 2012–2015 training/2016–2017 internal-validation',
  'across17999retrospective':'across 17,999 retrospective','original716-event':'original 716-event',
  'Original716events/99clusters retain20cm72h mean eventMAE0.5855C':'Original 716 events/99 clusters retain a 20 cm/72 h mean event MAE of 0.5855°C',
  'conduction0.9412C, and50cm0.2966C versus persistence0.3951C':'conduction at 0.9412°C, and 50 cm MAE of 0.2966°C versus persistence at 0.3951°C',
  'The126fixed750Arequests yielded108successes/18wet-property refusals, leaving12complete':'The 126 fixed 750 A requests yielded 108 successes/18 wet-property refusals, leaving 12 complete',
  'All45rating requests are terminal:36valid and9wet-end':'All 45 rating requests are terminal: 36 valid and 9 wet-end',
  'giving4complete nine-mode cases and32observed-environment':'giving 4 complete nine-mode cases and 32 observed-environment',
  'GRUcurrent MAE0.806A versus persistence1.506A':'GRU current MAE of 0.806 A versus persistence at 1.506 A',
  'All12paired':'All 12 paired','with750Apeak79.947–80.829C':'with 750 A peaks of 79.947–80.829°C',
  'interval.48/96/144hprehistory':'interval. The 48/96/144 h prehistory',
  'two-circuit523.548A/conductor':'two-circuit 523.548 A/conductor',
  'Similar8sector4mm and32sector2mm currents at.5Asearch':'Similar 8 sector/4 mm and 32 sector/2 mm currents at 0.5 A search',
  'separate16sector and full840hcontrols':'separate 16 sector and full 840 h controls'
 }.items():report=report.replace(before,after)
 (B/'FINAL_DESIGN_RESULTS.md').write_text(report,encoding='utf8')
 state=dict(generated_utc=now,targeted_stage_complete=complete,main_engineering_complete=main_complete,physical_reference_complete=physical_complete,reference_replays_complete=replays_complete,initialization_revalidation_complete=initialization_complete,surface_reference_engineering_complete=surface_complete,full_V4_or_field_validation_complete=False)
 (B/'FINAL_DELIVERY_STATUS.json').write_text(json.dumps(state,indent=2))
 print(json.dumps(state))


if __name__=='__main__':main()
