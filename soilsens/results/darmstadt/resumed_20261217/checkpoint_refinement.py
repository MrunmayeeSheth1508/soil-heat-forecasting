from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/resumed_20261217';w=Path.cwd()
shutil.copy2(w/'work/resumed/tests_final_148.log',b/'numerical_tests_final.txt')
note='''

## Refined hydraulics and predeclared closure transfer checkpoint

The full numerical suite now passes **148 tests**. Two additional regressions ensure optional rainfall/closure scenarios cannot share an execution fingerprint while output/checkout path changes leave the physical identity unchanged.

The 2 mm measured-sheath run completed all 648 h: drying 0.0179889 versus 0.0154734 at 4 mm and measured 0.10898923. The resolution change is material relative to the small model drop, but does not recover severe measured drying. Full convergence of all closures/domain sizes is not inferred.

Under the common unmeasured soil-temperature field, the predeclared clay=0.01 Cass/Saito scenario gives drying 0.1105357 and conditional moisture MAE 0.0136325. Its regional budget has vapour outflow and liquid inflow, unlike some baseline/probe regimes. This demonstrates conditional capability; it does not identify actual field clay or soil temperature. Other completed common-temperature controls include balanced background, gravity-off, retained-WRC K, thermal-liquid, beta=0/1, no vapour, and paired beta=1/no-liquid. No best-MAE parameter was selected.

The same already-declared central Cass scenario is being evaluated with evolving coupled soil temperature and under electrical heating. The 6 mm electrical version was refused at 175 h for nonpositive footprint resistance. Its partial score is not a completed evaluation; a 4 mm run retains the same physics and guard. Measured-sheath Cass, refined electrical Cass and the far-head common-temperature control remain active with saved accepted states at this checkpoint. The current physical defaults remain unchanged.
'''
for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
 p=r/'soilsens'/name;p.write_text(p.read_text(encoding='utf8')+note,encoding='utf8')
(b/'REFINEMENT_CHECKPOINT.md').write_text(note,encoding='utf8')
snap=b/'source_snapshots/assessment_and_identity';snap.mkdir(parents=True,exist_ok=True)
for name in ['audit_reconstruction.py','assess_mechanisms.py','write_mechanism_report.py']:
 shutil.copy2(r/'soilsens/experiments/darmstadt'/name,snap/name)
for name in ['verify_research_checkpoint.py','checkpoint_refinement.py']:
 shutil.copy2(w/'work/resumed'/name,b/name)
print('Refinement checkpoint prepared; active states remain explicitly partial.')
