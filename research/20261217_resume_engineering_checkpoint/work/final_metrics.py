from pathlib import Path
import pandas as pd
r=Path(r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting')
d=pd.read_csv(r/'soilsens/results/forecast/identical_event_vs_baselines.csv')
mask=(d.model=='GRU_V3 [purged]') & (((d.depth=='20 cm')&(d.baseline=='C2'))|((d.depth=='50 cm')&(d.baseline=='B1')))
print(d[mask].to_string(index=False))
c=pd.read_csv(r/'soilsens/results/forecast/common_mask/eval_all_overall.csv')
print(c[c.model.isin(['persistence','GRU_V3[purged]','GRU_V4[purged]','LGBM_V4[purged]'])].to_string(index=False))
print('DATASET FILE COUNTS')
for f in ['01_Soil_and_Climate/Soil_Properties.csv','01_Soil_and_Climate/Darmstadt_Soil_Moisture.csv','02_Electricity_and_Cables/Experimental_Loading.csv','02_Electricity_and_Cables/Experimental_Temperatures.csv','03_Installation_and_Materials/Material_Curves.csv','03_Installation_and_Materials/Sensor_Metadata.csv']:
    a=pd.read_csv(r/'SoilSens_Ampacity_Dataset'/f)
    print(f,a.shape)
print('RECON MASTER',pd.read_csv(r/'soilsens/results/darmstadt/darmstadt_all_configs_master.csv').groupby('experiment_id').size().to_dict())
print('UNIQUE EXTERNAL NON-REPO FILES')
s=pd.read_csv('outputs/source_reconciliation.csv')
print(s[s.status=='unique_name'][['source_root','source_path']].to_string(index=False))
