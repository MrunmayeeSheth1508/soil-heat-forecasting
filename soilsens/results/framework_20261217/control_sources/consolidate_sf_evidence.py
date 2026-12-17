"""Preserve SF conductor/pipe and conditional/full evidence as distinct comparisons."""
from pathlib import Path
import json,hashlib
import pandas as pd,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217';O=B/'consolidated';D=R/'soilsens/results/darmstadt/correction_20261217'


def main():
 rows=[];register=[]
 for scope in ['full','internal']:
  for path in (D/('angular_sf_'+scope)).glob('*.json'):
   if path.stem.endswith('_config'):continue
   d=json.loads(path.read_text());register.append(dict(source=str(path.relative_to(R)),status=d['status'],completed_end_h=d.get('completed_end_h'),requested_end_h=d.get('requested_end_h')))
   if d['status']!='ok' or d['completed_end_h']<d['requested_end_h']-1e-9:continue
   which=d['name'].split('_')[0]
   for window,m in d['conductor'].items():
    if m:rows.append(dict(configuration=which,conditioning=scope,sectors=str(d['sectors']),window=window,observable='conductor',**m,source=str(path.relative_to(R)),result_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),scope=d['scope']))
   if d.get('pipe'):rows.append(dict(configuration=which,conditioning=scope,sectors=str(d['sectors']),window='full',observable='pipe',**d['pipe'],source=str(path.relative_to(R)),result_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),scope=d['scope']))
 frame=pd.DataFrame(rows);frame.to_csv(O/'SF_Angular_Observable_Results.csv',index=False);pd.DataFrame(register).to_csv(O/'SF_Angular_Completion_Register.csv',index=False)
 fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
 order=['legacy','1','8','16'];x=np.arange(len(order))
 for ax,scope in zip(axes,['full','internal']):
  q=frame[(frame.conditioning==scope)&(frame.window=='full')]
  for (configuration,observable),f in q.groupby(['configuration','observable']):
   values=f.set_index('sectors').reindex(order);ax.plot(x,values.MAE,'o-',label=f'SF {configuration} {observable}')
  ax.set_xticks(x,order);ax.set_xlabel('Cable sectors (legacy radial node shown separately)');ax.set_ylabel('MAE against named observable (°C)');ax.legend(fontsize=8);ax.grid(alpha=.2)
  ax.set_title('Electrical thermal reconstruction' if scope=='full' else 'Measured-pipe conditional diagnostic')
 fig.suptitle('SF V / VI: complete1224h records, scoring24–1224h; unchanged published material inputs')
 fig.savefig(O/'SF_Angular_Observable_Comparison.png',dpi=160);fig.savefig(O/'SF_Angular_Observable_Comparison.pdf');plt.close(fig)
 (O/'SF_Evidence_Scope.json').write_text(json.dumps(dict(complete_result_files=sum(r['status']=='ok' and r['completed_end_h']>=r['requested_end_h']-1e-9 for r in register),
  limits='Existing completed experiments consolidated without rerunning or choosing sectors on evaluation MAE. Each row retains exact solver/source provenance. Full reconstruction is thermal with specified cross-run moisture; conditional internal runs supply future measured pipe temperature and are not electrical predictions. Conductor-volume mean remains the published-series matching convention; pipe scores are separate. These results do not establish all SF configurations below4C or universal field validation.'),indent=2))
 print(frame[(frame.sectors=='8')&(frame.window=='full')][['configuration','conditioning','observable','MAE','bias']].to_string(index=False))


if __name__=='__main__':main()
