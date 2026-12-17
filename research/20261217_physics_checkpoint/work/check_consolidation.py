from pathlib import Path
import pandas as pd
r=Path(r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting')
s=pd.read_csv(r/'soilsens/results/darmstadt/mf_iii_sensitivity.csv')
print('SENSITIVITY TAGS',s.groupby(['tag','mode']).size().to_string())
m=pd.read_csv(r/'soilsens/results/darmstadt/darmstadt_all_configs_master.csv')
print('MF_III MASTER',m[m.experiment_id=='MF_III_CL'][['bedding_or_duct','stage_or_mode','MAE_C','provenance_note']].to_string(index=False))
print('MASTER EQUAL TABLE03',m.equals(pd.read_csv(r/'soilsens/results/tables/table03_darmstadt_validation_summary.csv')))
