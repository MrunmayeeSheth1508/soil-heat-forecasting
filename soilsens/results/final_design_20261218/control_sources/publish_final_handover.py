from pathlib import Path
import json,shutil
import pandas as pd
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');B=R/'soilsens/results/final_design_20261218';W=Path(__file__).parent
shutil.copy2(W/'FINAL_API_HANDOVER.md',B/'API_UI_HANDOVER.md')
entries=json.loads((B/'DESIGN_ADOPTION_REGISTER.json').read_text())
if not any(r['id']=='D29' for r in entries):
 entries.append(dict(id='D29',discovery='Registered forecast API whole-hour normalization',diagnosed=True,implemented=True,verified=True,integrated=True,enabled=True,rejected=False,unresolved=False,final_adoption_decision='Normalize whole-valued operational windows to integers; reject fractional operational windows and retain explicit fractional research overrides.',evidence='231-test full gate including actual registered forecast→environment→physical factory test; subsequent full operational72h replay.',previous_result_impact='Only the new no-override API path was affected. Completed override replays and all forecast/physical operators are unchanged; their exact source receipts are retained.'))
(B/'DESIGN_ADOPTION_REGISTER.json').write_text(json.dumps(entries,indent=2));pd.DataFrame(entries).to_csv(B/'DESIGN_ADOPTION_REGISTER.csv',index=False)
for name in ['final_design_campaign.py','consolidate_final_design.py','publish_final_handover.py','FINAL_API_HANDOVER.md']:
 shutil.copy2(W/name,B/'control_sources'/name)
print('FINAL_INTEGRATION_HANDOVER_PUBLISHED')
