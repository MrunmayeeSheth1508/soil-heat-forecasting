from pathlib import Path
p=Path('soilsens/experiments/darmstadt/consolidate_continuation.py');s=p.read_text(encoding='utf8')
old="row=dict(source=str(dfpath.relative_to(r)),case=path.parent.name,bed=bed,window=window,numerical_budget_scope=d.get('numerical_budget_scope','Complete run'))"
new="row=dict(source=str(dfpath.relative_to(r)),case=path.parent.name,bed=bed,window=window,numerical_budget_scope=d.get('numerical_budget_scope','Complete run'),evaluation_class='Issue-water-assimilated electrical hindcast' if d.get('initial_water_assimilated') else 'Electrical hindcast with declared initial state',initial_conditioned=d.get('initial_state_conditioning',False),warm_mode=d.get('warm_mode'),warm_h=d.get('warm_h'),h_fine_m=d.get('h_fine_m'),dt_h=d.get('dt_h'),angular_sectors=d.get('physical_options',{}).get('cable_angular_sectors'))"
assert old in s;p.write_text(s.replace(old,new),encoding='utf8')
