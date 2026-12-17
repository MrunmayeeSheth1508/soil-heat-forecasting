from pathlib import Path
import shutil
r=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
shutil.copy2(Path(__file__).with_name('pairwise_convergence.py'),r/'soilsens/experiments/darmstadt/pairwise_convergence.py')
p=r/'soilsens/experiments/darmstadt/consolidate_continuation.py';s=p.read_text(encoding='utf8')
s=s.replace("*b.glob('mfiv_*')", "*b.glob('mfiv_*'),*b.glob('continued_mfiv_*')")
s=s.replace("source=str(dfpath.relative_to(r)),case=path.parent.name,bed=bed,window=window)","source=str(dfpath.relative_to(r)),case=path.parent.name,bed=bed,window=window,numerical_budget_scope=d.get('numerical_budget_scope','Complete run'))")
s=s.replace("*b.glob('mfiv_*'),*b.glob('continued_mfiv_*')", "*b.glob('mfiv_*'),*b.glob('continued_mfiv_*')")
p.write_text(s,encoding='utf8')
