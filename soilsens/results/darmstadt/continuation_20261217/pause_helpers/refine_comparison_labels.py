from pathlib import Path
p=Path('soilsens/experiments/darmstadt/consolidate_continuation.py');s=p.read_text(encoding='utf8')
s=s.replace("historical=legacy[chosen].copy();", "chosen |= legacy['case'].isin(['transfer_silt/base','transfer_silt/base_cond_gain1','transfer_loam/base','transfer_loam/base_cond_gain1'])\nhistorical=legacy[chosen].copy();")
s=s.replace("group=tf[tf.loading==load].copy();group['label']=group['case']+'/'+group.variant", "group=tf[tf.loading==load].copy();group['label']=np.where(group['case']=='transfer_mfiv',np.where(group.variant=='base','Original baseline','Previous radial correction'),np.where(group['case'].str.contains('harmonic'),'Angular8 + harmonic','Angular8 + integral'));group=group.drop_duplicates(['bed','loading','label'])")
p.write_text(s,encoding='utf8')
