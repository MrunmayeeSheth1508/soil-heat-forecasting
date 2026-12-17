from pathlib import Path
import shutil,json,hashlib
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/resumed_20261217';p=r/'soilsens/src/physics/coupled.py'
dest=b/'source_snapshots/transaction_before/soilsens/src/physics/coupled.py';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
s=p.read_text(encoding='utf8').replace('T_CAP_REF = X2D.T_CAP_REF','TRANSACTION_CONTRACT_VERSION = "all_exits_restore_v2"\nT_CAP_REF = X2D.T_CAP_REF')
needle='                    raise CoupledInstability(f"coupled step failed even with {n // 2} sub-steps: {e!r}")'
assert needle in s;s=s.replace(needle,needle+'\n            except BaseException:\n                # Nonretryable guards and cancellation must also leave an accepted state.\n                self.restore(snap)\n                raise')
p.write_text(s,encoding='utf8')
p=r/'soilsens/tests/test_transaction_guards.py';s=p.read_text(encoding='utf8');s+='''

def test_successful_phase_coupled_steps_match_archived_implementation():
    import importlib.util,hashlib
    from test_coupled import small_cfg,HMAP
    from soilsens.src.physics import coupled as C
    source=ROOT/'soilsens/results/darmstadt/resumed_20261217/source_snapshots/transaction_before/soilsens/src/physics/coupled.py'
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='addf1763f43fb026c32be8057ed52f8f8e2d13e189859b9b19eaa1a28e9fcec6'
    name='soilsens.src.physics._pre_transaction_reference'
    spec=importlib.util.spec_from_file_location(name,ROOT/'soilsens/src/physics/coupled.py')
    old=importlib.util.module_from_spec(spec);sys.modules[name]=old
    exec(compile(source.read_bytes(),str(spec.origin),'exec'),old.__dict__)
    first=C.CoupledModel(small_cfg(),HMAP,{'sand':SAND},balanced=False)
    second=old.CoupledModel(small_cfg(),HMAP,{'sand':SAND},balanced=False)
    first.initialise(0.);second.initialise(0.)
    for current in [0.,100.,200.]:
        first.step(current,.01);second.step(current,.01)
        np.testing.assert_array_equal(first.th.T,second.th.T)
        np.testing.assert_array_equal(first.hy.theta,second.hy.theta)
        np.testing.assert_array_equal(first.hy.u,second.hy.u)
        assert first.hy.total_boundary_inflow==second.hy.total_boundary_inflow
''';p.write_text(s,encoding='utf8')
p=r/'soilsens/experiments/darmstadt/audit_reconstruction.py';s=p.read_text(encoding='utf8').replace('        info=dict(bed=bed,','        info=dict(transaction_contract=getattr(C,"TRANSACTION_CONTRACT_VERSION","known_retryable_only_v1"),bed=bed,');p.write_text(s,encoding='utf8')
p=r/'soilsens/experiments/darmstadt/checkpoint_io.py';s=p.read_text(encoding='utf8').replace('metadata=dict(format_version=1,','metadata=dict(format_version=1,transaction_contract=getattr(sys.modules[type(model).__module__],"TRANSACTION_CONTRACT_VERSION","known_retryable_only_v1"),');p.write_text(s,encoding='utf8')
bad=b/'cass_electrical_mfiii/sand_reconciled_liquid_vapour_final_state.npz'
(bad.parent/'FAILED_STATE_VALIDITY.json').write_text(json.dumps(dict(status='inadmissible_failed_step_state',path=bad.relative_to(r).as_posix(),sha256=hashlib.sha256(bad.read_bytes()).hexdigest(),reason='Pre-correction ConfigError escaped after water advancement without rollback. Do not restore or score this final NPZ as an accepted state.',accepted_scalar_trajectory_end_h=175.,valid_periodic_checkpoint='sand_reconciled_liquid_vapour_accepted_state.npz',preservation='Original file retained exactly; fixed-transaction rerun is separate.'),indent=2),encoding='utf8')
print('Rejected exits now restore and rethrow; successful physical arithmetic is unchanged.')
