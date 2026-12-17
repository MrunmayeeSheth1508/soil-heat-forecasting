from pathlib import Path
import shutil
p=Path('soilsens/experiments/darmstadt/electrical_correction_screen.py');dest=Path('soilsens/results/darmstadt/continuation_20261217/source_snapshots/issue_water_v2/electrical_correction_screen.py');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
s=p.read_text(encoding='utf8');line=next(x for x in s.splitlines() if x.startswith('def record(m,probe):return dict'))
body=line.split(':return ',1)[1]
replacement='''def record(m,probe):
    row='''+body+'''
    if hasattr(m.th,'angular_sectors'):
        from soilsens.src.physics.angular_cable import sector_surface_temperatures
        sectors=sector_surface_temperatures(m.th,m.th.T,physical=True)
        values=np.concatenate(sectors)
        row.update(T_sheath_sector_min_C=float(values.min()),T_sheath_sector_max_C=float(values.max()))
        for chain,temperatures in zip(m.th.chains,sectors):
            for sector,value in enumerate(temperatures):row['T_sheath_'+chain['cable']['cable_id']+'_sector'+str(sector)+'_C']=float(value)
    return row'''
s=s.replace(line,replacement);p.write_text(s,encoding='utf8')
