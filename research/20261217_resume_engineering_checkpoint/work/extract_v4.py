from pathlib import Path
import fitz, json
p=Path(r'C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf')
d=fitz.open(p)
texts=[]
for i,page in enumerate(d):
    s=page.get_text(sort=True)
    texts.append(f'\n\n===== PDF PAGE {i+1} =====\n{s}')
Path('work/v4-full.txt').write_text(''.join(texts),encoding='utf-8')
print('pages',len(d),'text_chars',sum(map(len,texts)))
for i,s in enumerate(texts):
    print(i+1, ' '.join(s.splitlines()[3:7])[:200])
for i in [0,5,20,40,60,80,97]:
    d[i].get_pixmap(matrix=fitz.Matrix(1.2,1.2)).save(f'work/v4-page-{i+1}.png')
