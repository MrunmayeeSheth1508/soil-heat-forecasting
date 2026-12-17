from pathlib import Path
import json,shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');w=Path.cwd()
status='''

## Resumed mechanism investigation — 17 December 2026

The paused checkpoint `323a1e06f17556dade07d2900f61a7ccc285989a` is preserved and pushed. The user has explicitly authorised pushing **only** `codex/physics-audit-corrections`; no merge into main is authorised. This supersedes the earlier manual-push restriction above.

The current numerical suite passes **145 tests** (142 at the paused research checkpoint plus three checkpoint-restoration regressions). The 129-test count above belongs to the first correction checkpoint. Tests establish numerical contracts, not field validation.

The thermal investigation reconciles workbook columns/electrical losses, SF V/VI pipe-conditioned geometry, MF IV CL/EVU/PV, MF III prescribed-moisture/history/local dry layers, and a frozen independent resistance evaluation. The calibrated effective resistance **failed reliable transfer**, so zero contact remains default. Temperature-constrained hydraulics already show that fixing sheath temperature alone does not reproduce the measured sand drying: completed 4 mm diagnostic drop 0.01547 versus measured 0.10899. Unmeasured dry-range properties and source/sensor geometry remain uncertainties.

Checked, atomic full-state checkpoint I/O now preserves settings signatures and balance arrays. Legacy migration requires the recorded SHA256 and explicit opt-in. Independent old/current source processes reproduce accepted next steps from both paused full states: max temperature difference below 5e-14 C; water totals and balancing sources identical. The continued trajectories identify their inherited prefix and restrict new cumulative diagnostics to the continued segment.

Fresh results live in `results/darmstadt/resumed_20261217`; no historical output is overwritten. The balanced 4 mm continuation stops numerically at 598.5 h (partial, not successful 648 h). Fine 2 mm continuation and the identical-temperature hydraulic matrix are running. The locked-temperature helper now obtains the actual saved configuration's background profile rather than a provisional hardcoded profile. Its soil temperature field is conditional/unmeasured; observed sheath temperature is an input. No best-MAE physical parameter has been selected. Full reintegration/reconstruction remains pending this checkpoint.
'''
for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
 p=r/'soilsens'/name;p.write_text(p.read_text(encoding='utf8')+status,encoding='utf8')
p=r/'soilsens/docs/DARMSTADT_RESUME.md';s=p.read_text(encoding='utf8');s+='''

## Verified resume update

The new `checkpoint_io.py` and diagnostic CLI restoration path pass three dedicated tests and the full 145-test suite. Old/current source one-step checks at 216/576 h agree within floating-point roundoff; see `results/darmstadt/resumed_20261217/continuation_equivalence.json`. Legacy state hashes remain immutable. Prefix diagnostic accumulators are unavailable and are not invented. The balanced continuation failed at 598.5 h, with its last accepted field saved. Fine-grid and locked-temperature controls are active in fresh directories. The saved-profile background correction described above is implemented; no provisional-background balanced/head run is treated as completed evidence.
''';p.write_text(s,encoding='utf8')
out=r/'soilsens/results/darmstadt/resumed_20261217'
(out/'RESUME_CHECKPOINT.md').write_text(status,encoding='utf8')
shutil.copy2(w/'work/resumed/tests_resume.log',out/'numerical_tests_resume.txt')
shutil.copy2(w/'work/resumed/verify_continuation.py',out/'verify_continuation.py')
print('Status updated with 145-test evidence, verified migrations and the partial balanced failure.')
