from pathlib import Path
import shutil,json,hashlib
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/resumed_20261217';w=Path.cwd()
for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
 p=r/'soilsens'/name;s=p.read_text(encoding='utf8').replace('The current complete numerical suite passes **148 tests**.','The current complete numerical suite passes **151 tests**.');s+='''

## Final transaction-contract correction

The late footprint refusal exposed an additional rejected-state defect: `ConfigError` (a ValueError) and cancellation were not covered by the known retryable-exception cleanup. The issue was documented before correction, and both injected regressions failed before restore-and-rethrow cleanup was added. The physical formulation remains `conservative_phase_enthalpy_v5_owned_materials`; implementation contract is now **all_exits_restore_v2**. Three added regressions bring the complete passing suite to **151**. Accepted physical arithmetic/tolerances are unchanged. Full default/Cass trajectories and a corrected coarse refusal are replayed separately in the transaction-verification outputs.

The old `cass_electrical_mfiii/..._final_state.npz` is preserved but explicitly inadmissible: it may contain a partially advanced failed step. `FAILED_STATE_VALIDITY.json` identifies its exact SHA. Its accepted CSV prefix remains valid. The corrected coarse rerun restores the prior accepted state before propagating the same geometry refusal. Do not use an exception's unvalidated final NPZ as an accepted checkpoint.
''';p.write_text(s,encoding='utf8')
p=r/'soilsens/docs/DARMSTADT_RESUME.md';s=p.read_text(encoding='utf8').replace('passes 148 tests','passes 151 tests');s+='''

Final implementation contract: `all_exits_restore_v2`, with the same physical formulation. Read `Transaction_Contract_Verification.json` and `TRANSACTION_GUARD_ISSUE.md`. The original coarse Cass failed final NPZ is inadmissible and retained with an explicit validity warning; its accepted trajectory prefix is unchanged. The new rolled-back failed state is restorable. Full successful replay trajectories are compared exactly against their archived pre-correction outputs.
''';p.write_text(s,encoding='utf8')
p=b/'REPRODUCE.md';s=p.read_text(encoding='utf8').replace('Expected: 148 tests','Expected: 151 tests');s+='''

## Transaction implementation correction

Physical formulation is unchanged; implementation revision is `all_exits_restore_v2`. The original coarse failed final state is explicitly inadmissible and must not be restored; use its valid periodic checkpoint or the corrected transaction-verification rerun. Numerical equivalence and valid failure cleanup are checked with:

```powershell
python -B soilsens/experiments/darmstadt/verify_transaction_replays.py --root .
```

This verifies complete default/Cass 840 h CSV trajectories against the preserved implementation, the same coarse guard refusal and admissibility of its corrected final state. See `Transaction_Contract_Verification.json`.
''';p.write_text(s,encoding='utf8')
p=r/'soilsens/docs/PHYSICS_CORRECTIONS.md';s=p.read_text(encoding='utf8');s+='''

## Mechanism-investigation transaction follow-up

The late coarse Cass footprint guard exposed a nonretryable exception cleanup gap after water advancement. It was documented in `results/darmstadt/resumed_20261217/TRANSACTION_GUARD_ISSUE.md` before correction; ConfigError and cancellation regressions failed first. The current implementation contract `all_exits_restore_v2` restores then rethrows all other exits. Physical formulation, successful arithmetic and conservation tolerances are unchanged. The expanded complete suite passes 151 tests, and full field replays preserve accepted trajectories. The original failed final state is explicitly inadmissible and preserved, with a separate corrected rollback replay. Earlier test counts and defect dispositions above describe their original checkpoints.
''';p.write_text(s,encoding='utf8')
shutil.copy2(w/'work/resumed/tests_final_151.log',b/'numerical_tests_final.txt')
for name in ['install_transaction_regression.py','fix_transaction_guards.py','verify_transaction_replays.py','final_transaction_documents.py']:
 shutil.copy2(w/'work/resumed'/name,b/name)
snap=b/'source_snapshots/transaction_after';files=list((r/'soilsens/src/physics').glob('*.py'))+list((r/'soilsens/experiments/darmstadt').glob('*.py'))+[r/'soilsens/tests/test_transaction_guards.py']
for f in files:
 dest=snap/f.relative_to(r);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
(snap/'manifest.json').write_text(json.dumps({f.relative_to(r).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in files},indent=2),encoding='utf8')
print('151-test verification and implementation-contract correction documented.')
