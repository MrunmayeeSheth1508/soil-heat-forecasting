from pathlib import Path
import hashlib, json, shutil
import pandas as pd

base=Path.cwd(); out=base/'outputs'; work=base/'work/implementation'
source=work/'supplementary_final_verified'
shutil.copyfile(source/'summary.csv',out/'Supplementary_Reconstruction_Scores.csv')
table='''The final supplementary campaign completed **28 SF V/VI score rows and two MF_IV silt score rows**. These include overlapping loaded/quasi-steady subsets and conditional internal/external solves, not 30 independent experiments. The [complete score table](Supplementary_Reconstruction_Scores.csv) retains every reported target and subset. The following table uses all loaded rows (current >50 A) from the complete models, without selecting a favourable time segment:

| Experiment and soil scenario | Conductor/sheath bias | Conductor/sheath MAE | Pipe bias | Pipe MAE |
|---|---:|---:|---:|---:|
| SF V, undisturbed sand theta=0.122 | -17.37 C | 17.37 C | -4.03 C | 4.21 C |
| SF V, drier sand theta=0.049 | -10.00 C | 10.00 C | +0.76 C | 2.77 C |
| SF VI, undisturbed sand theta=0.122 | -9.91 C | 9.92 C | -1.95 C | 2.56 C |
| SF VI, drier sand theta=0.049 | -2.44 C | 2.54 C | +4.67 C | 4.77 C |
| MF_IV silt, cross-run theta=0.273 | -11.41 C | 11.41 C | unavailable | unavailable |

SF V and SF VI retain their separate measured currents and conductor/pipe targets (12194 serial loaded rows each); MF_IV silt has 5598 loaded rows. SF VI's drier scenario improves the conductor but worsens the pipe prediction. Choosing it on conductor MAE alone would conceal that conflict. MF_IV remains substantially underpredicted. These results do not establish a unique contact, grout or soil state.

Conditional stage-1 internal checks, driven by measured pipe temperature, give conductor MAEs 20.89 C for SF V and 7.15 C for SF VI. Conditional stage-2 external checks, driven by measured conductor temperature, give pipe MAEs 3.73/3.00 C for SF V and 2.19/5.56 C for SF VI under the undisturbed/drier soil scenarios. Both use observed boundary information and must not be described as complete independent predictions. The quick campaign tests the declared bottom-resting trefoil and nominal grout only; broader concentric/grout alternatives mentioned in the inherited assumption inventory were not run here.

For the five complete-model supplementary runs, the maximum absolute cumulative energy residual divided by total generated energy lies between approximately 1.5e-12 and 3.3e-11. The executed console log and final source hashes are archived. These check numerical accounting of the adopted model, not experimental energy closure or mesh convergence of every duct detail.'''
p=out/'Stage_3_Reconstruction_Findings.md'; s=p.read_text(encoding='utf8')
assert '<!-- SUPPLEMENTARY_RESULTS -->' in s
p.write_text(s.replace('<!-- SUPPLEMENTARY_RESULTS -->',table),encoding='utf8')
p=out/'Physics_Corrections_Implementation_Report.md'; s=p.read_text(encoding='utf8')
needle='## Remaining limits and disposition'
add='The supplementary SF V/VI and MF_IV silt thermal campaign also completed. Joint conductor/pipe comparisons preserve conflicting scenario effects: drier sand improves SF VI conductor MAE but worsens pipe MAE. The [full supplementary table](Supplementary_Reconstruction_Scores.csv) and reconstruction report retain all score rows; these cross-run moisture scenarios do not validate drying.\n\n'
assert needle in s
p.write_text(s.replace(needle,add+needle),encoding='utf8')
root=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
records=[]
for folder in ['soilsens/src/physics','proposal/code/07_local_ground_model']:
 for p in sorted((root/folder).glob('*.py')):
  records.append(dict(path=p.relative_to(root).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(source/'final_source_hashes.json').write_text(json.dumps(records,indent=2),encoding='utf8')
print('Final supplementary findings and source hashes recorded.')
