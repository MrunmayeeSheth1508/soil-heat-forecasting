from pathlib import Path
p=Path('soilsens/experiments/darmstadt/pairwise_convergence.py');s=p.read_text(encoding='utf8').replace('import argparse','import argparse,json')
s=s.replace("rows=[]\nfor kind", """def complete(path):
 if not path.exists() or not path.with_suffix('.json').exists():return False
 data=json.loads(path.with_suffix('.json').read_text(encoding='utf8'))
 return data.get('status')=='ok' and data.get('completed_end_h',-1)>=839.999 and data.get('requested_end_h',0)>=839.999

rows=[]
for kind""")
s=s.replace(" if not paths[name1].exists() or not paths[name2].exists():continue", " if not complete(paths[name1]) or not complete(paths[name2]):continue")
p.write_text(s,encoding='utf8')
