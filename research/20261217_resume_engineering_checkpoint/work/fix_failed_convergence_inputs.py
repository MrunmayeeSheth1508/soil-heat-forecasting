from pathlib import Path
p=Path('soilsens/experiments/darmstadt/consolidate_continuation.py')
s=p.read_text(encoding='utf8').replace("for path in b.glob('sand_*/*.csv'):","for path in b.glob('sand_angular*/*.csv'):")
s=s.replace("  if path.stem!='cass_cond_gain7_integral' or 'prehistory'in path.parent.name:continue", "  if path.stem!='cass_cond_gain7_integral' or 'prehistory'in path.parent.name:continue")
p.write_text(s,encoding='utf8')
