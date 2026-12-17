from pathlib import Path
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
p=r/'soilsens/experiments/darmstadt/consolidate_continuation.py'
s=p.read_text();s=s.replace("table=pd.DataFrame(rows);table.to_csv(out/'mfiii_matched.csv',index=False)","""table=pd.DataFrame(rows)
legacy_path=r/'soilsens/results/darmstadt/correction_20261217/matched_evaluation/matched_metrics.csv'
legacy=pd.read_csv(legacy_path)
chosen=legacy['case'].str.split('/').str[0].isin(['transaction_verified_default4','transaction_verified_cass4','full_angular8','full_angular8_integral','full_angular8_integral_ra25'])
historical=legacy[chosen].copy();historical['version']='Preserved cc54921 reference'
historical=historical.rename(columns={'temperature_delta_change_error':'temperature_transient_delta_error','moisture_delta_change_error':'moisture_transient_delta_error'})
table['version']='Current continuation'
table=pd.concat([historical,table],ignore_index=True)
table.to_csv(out/'mfiii_matched.csv',index=False)""")
p.write_text(s)
print(p)
