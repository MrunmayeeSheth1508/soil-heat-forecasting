from pathlib import Path
import json,shutil
import pandas as pd
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/final_design_20261218';W=Path(__file__).parent
entries=json.loads((B/'DESIGN_ADOPTION_REGISTER.json').read_text())
if not any(r['id']=='D30' for r in entries):
 entries.append(dict(id='D30',discovery='Thermal reference inherits unused prehistory buffer',diagnosed=True,implemented=True,verified=True,integrated=True,enabled=True,rejected=False,unresolved=False,final_adoption_decision='Bind backfill/native thermal references and declared loading window to actual warm-up start, consistently with native water initialization. Preserve explicit research scenario temperatures outside this forecast factory.',evidence='Full72h48hwarmup buffer controls diagnosed0.208961Cpeak offset;233-test gate includes varying-temperature/fractional-start numerical checks. New complete72hcorrected pair separately queued.',previous_result_impact='Affected extra-buffer thermal initializations superseded; all exact96hpopulation inputs have first-profile time=-96h and are unchanged. Darmstadt runner does not call this assessment factory and its ongoing run is unaffected.'))
(B/'DESIGN_ADOPTION_REGISTER.json').write_text(json.dumps(entries,indent=2));pd.DataFrame(entries).to_csv(B/'DESIGN_ADOPTION_REGISTER.csv',index=False)
names=['initialization48_full_buffer','initialization48_cropped'];details=[]
for name in names:
 folder=B/'engineering'/name;d=json.loads((folder/'COMPLETED.json').read_text());cfg=json.loads((folder/'details'/d['run_id']/'config.json').read_text());details.append(dict(case=name,peak_C=d['peak_C_at_proposed'],declared_start_h=-48.,native_moisture_start_h=d['initialization']['native_moisture_time_h'],configured_initial_C=cfg['local_state']['backfill']['T_initial_C']['value'],grid=d['grid']))
(B/'THERMAL_BUFFER_DIAGNOSTIC.json').write_text(json.dumps(dict(diagnostic=details,peak_buffer_difference_C=details[0]['peak_C']-details[1]['peak_C'],cause='Local thermal reference was built from profile row0 despite a later declared warm-up start. Domain/grid are identical; native moisture already starts at-48h.',correction='Assessment factory explicitly builds initial local thermal references at the declared start, including fractional times.',scope='Diagnosed numerical/configuration defect, not a physical parameter fit. Before-correction runs are preserved; full corrected reruns use separate journals.'),indent=2))
for name in ['FINAL_API_HANDOVER.md','REPRODUCE_FINAL.md']:
 text=(W/name).read_text(encoding='utf8')
 if name.startswith('FINAL_API'):text+='\nThe final initialization correction also binds both local thermal reference temperatures to the declared warm-up start. An older unused temperature buffer formerly caused a0.208961Cfull72hpeak difference after the moisture-only correction. Old exact-window cases are unchanged; affected extra-buffer cases are preserved as diagnostics and rerun with separate final-source journals.\n'
 (B/('API_UI_HANDOVER.md' if name.startswith('FINAL_API') else name)).write_text(text,encoding='utf8')
print('THERMAL_INITIALIZATION_ADOPTION_RECORDED')
