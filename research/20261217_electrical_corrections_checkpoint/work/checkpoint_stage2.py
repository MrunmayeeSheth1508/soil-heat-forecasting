from pathlib import Path
import json,shutil,hashlib
import numpy as np,pandas as pd
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
dest=b/'source_snapshots/atmosphere_and_transfer_v1'
for folder in ['soilsens/src/physics','soilsens/src/assessment','soilsens/experiments/darmstadt','soilsens/experiments/coupled']:
 for src in (r/folder).glob('*.py'):
  if src.name=='integral_conductivity.py':continue # isolated alternative not yet executed/verified
  out=dest/src.relative_to(r);out.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(src,out)
shutil.copyfile(Path(__file__).parent/'correction_all_tests_v3.log',b/'numerical_tests_166.txt')
def comparison(path1,path2,hi):
 a=pd.read_csv(b/path1);c=pd.read_csv(b/path2);t=a.t_h[(a.t_h>=0)&(a.t_h<=hi)].to_numpy();result={'window_h':[0,hi]}
 for key in ['T_sheath_C','theta_probe']:
  x=np.interp(t,a.t_h,a[key]);y=np.interp(t,c.t_h,c[key]);result[key]=dict(max_abs=float(abs(x-y).max()),mean_abs=float(abs(x-y).mean()),final_difference=float(y[-1]-x[-1]))
 return result
numeric={'time_step_half_vs_quarter_h':comparison('full_gain7/cass_cond_gain7.csv','timestep_gain7/cass_cond_gain7.csv',840.),'mesh_4_vs_2_mm_same_0_336_window':comparison('full_gain7/cass_cond_gain7.csv','refined_gain7/cass_cond_gain7.csv',336.),'scope':'No incomplete prefix is compared against a different-duration full record; 2mm is a completed 336h control, not full severe-drying convergence.'}
(b/'matched_evaluation/numerical_sensitivity.json').write_text(json.dumps(numeric,indent=2))
register=[
('P01','Missing electrical heating multiplier','Previously rejected','Original open screens, DC+small AC source arithmetic retained; no source inflation.','Prior physical audit'),
('P02','Measured apparent conductivity plus explicit latent flux double counts reference contribution','Implemented explicit conductive-reference alternative','Sand primary MAE 19.0373 to15.0449 C for Cass alone; reference20 C scenario; field measurement temperature not identified.','full_conductive'),
('P03','Temperature dependence of liquid retention affects dry-front feedback','Implemented published sand gain7, no parameter search','With conductive reference: primary MAE8.9708 C; drying75.0914%, same full electrical simulation.','full_gain7'),
('P04','Weaker dry capillary K alone resolves missing feedback','Not sufficient','Retention-Mualem alternative: MAE13.4788 C, drying18.1%; inferior to source-specified thermal cross term.','full_retention'),
('P05','Viscosity and Stefan mobility improve the electrical solution jointly','Not adopted as accuracy solution','Combined gain7 variant MAE11.3367 C, drying55.2%; both inferior to no-mobility variant; options preserved and verified.','full_gain7_mobility'),
('P06','Closed boundary explains complete drying/rewetting record','Rejected as complete reconstruction','Measured rain/Epot0 recovers26.35% drying despite MAE9.6918 C; full rain forcing changes mechanism.','full_gain7_rain'),
('P07','Physically estimated atmospheric demand restores drying with rain','Scenario-supported; no independent atmospheric identification','Predeclared Ra8/25/42: primary MAE10.1019/10.9741/11.1680 C, drying74.95/76.49/76.23%. High-demand rewetting fails; low-demand rewetting partial.','full_evap_ra8,full_evap_ra25,full_evap_ra42'),
('P08','Improvement is a timestep artifact','Not supported on tested full record','0.5 vs0.25h full840 differences are quantified separately in numerical_sensitivity.json.','timestep_gain7'),
('P09','Same nominal correction resolves cohesive-bed thermal errors','Rejected as broad resolution','Silt/loam original-initial-field temperature improvement is small; issue-only initial-state experiments remain separately labelled.','transfer_silt,transfer_loam,transfer_issue_silt,transfer_issue_loam'),
('P10','Sand correction transfers to other cable geometry','Promising, limited','MFIV CL sand full matched conductor MAE22.7626 to13.7767 C; remaining beds and variable loads continue.','transfer_mfiv'),
('P11','Fully coupled SF record lies inside existing physical validity scope','Rejected','All four SF attempts stop near128h when shallow active soil drops below0 C. Guard retained; prefixes are failures, not full evaluations.','transfer_sf'),
('P12','Assessment uses identical measured-property continuation','Integration omission corrected explicitly','Strict first search unresolved on gaps; explicit interpolate_labelled policy now matches verified Darmstadt, with counted exposure; default rejection preserved.','engineering_preflight,engineering_modes'),
('P13','Harmonic K may bottleneck rewetting at sharp fronts','New controlled numerical hypothesis','Primary Darcy averaging literature reviewed; isolated Kirchhoff alternative under analytic verification before coupling. Vertical convergence remains essential.','Warrick1991;Szymkiewicz2009')]
pd.DataFrame(register,columns=['id','hypothesis','decision','evidence','result_or_source']).to_csv(b/'HYPOTHESIS_REGISTER.csv',index=False)
(b/'METADATA_NOTES.md').write_text('''# Metadata clarifications (original records preserved)

The early imported-field results under full_issue_gain7/full_issue_retention/full_issue_conductive_tl and issue_field_screen recorded an initial_state_trials row before importing the common field. That row is a pre-import placeholder, not the actual initial state. The CSV t=0, initial error fields, source checkpoint and source SHA are authoritative; future runner rows explicitly replace that placeholder. No numerical state is altered by this clarification.

The first three full_evap_ra8/25/42 JSON records retain a stale surface_assumptions phrase Epot=0. Their explicit evaporation_Ra_MJ_m2_day, evaporation_scope, demand CSVs and nonzero accepted evaporated_m counters identify the actual nonzero-demand experiment. This is a text-only metadata defect; original bytes are preserved.

The exploratory silt Cass .15 scenario in transfer_silt is inadmissible as a material estimate: the primary grain-size table has D10=.007mm, which bounds the clay fraction below .10 at .002mm. Its results are preserved as an invalid material-property scenario and must not be cited as physical transfer. The baseline and constant-beta4 alternatives in that folder do not use a clay fraction. Loam .20 remains an unmeasured, bounded texture scenario, not a fit or validation.

Ra8/25/42 are predeclared extraterrestrial-radiation scenarios spanning approximately the annual range at Darmstadt latitude. The exact experimental calendar dates are unavailable. Hargreaves reference-grass demand is used as a bare-soil demand scenario and limited by surface moisture; it is not measured evaporation or a complete atmospheric energy balance. Source: FAO56 Eq52 and Hargreaves/Samani1985 (doi:10.13031/2013.26773). No best-error Ra is identified as the true radiation.
''')
text='''\n\n## Electrical correction transfer and atmosphere checkpoint\n\nComplete numerical suite: **166 passed**. With measured rainfall and explicit Hargreaves demand scenarios Ra8/25/42 (unmeasured radiation/date; no parameter-error fit), complete electrical MF III sand primary sheath MAE is10.1019/10.9741/11.1680 C and drying recovery74.95/76.49/76.23%. High-demand rewetting remains poor; no full field validation. Matched MF IV sand CL conductor MAE improves22.7626 to13.7767 C. Original-initial-field silt/loam thermal errors remain largely unresolved. All full coupled SF attempts hit the unchanged freezing guard near128 h; these are failures, not successful full comparisons. The assessment now explicitly accepts the same labelled conductivity-gap interpolation as the verified Darmstadt configuration and records gap exposure; strict default rejection remains. Current searches are unresolved unless both thermal brackets and refined full-horizon checks succeed. Preserved metadata notes distinguish initial pre-import placeholders, stale Epot wording and the inadmissible silt .15 clay exploratory scenario. Numerical mesh/timestep comparisons and hypothesis register are under correction_20261217. Engineering and remaining transfer runs continue; main is untouched.\n'''
for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
 with (r/'soilsens'/name).open('a') as f:f.write(text)
print(json.dumps(numeric,indent=2));print('checkpoint evidence saved')
