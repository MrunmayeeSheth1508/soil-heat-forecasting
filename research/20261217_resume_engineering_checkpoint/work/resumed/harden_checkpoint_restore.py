from pathlib import Path
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
p=r/'soilsens/experiments/darmstadt/checkpoint_io.py';s=p.read_text(encoding='utf8')
s=s.replace("        if data['balance'].shape!=model.hy.balance.shape:raise ValueError('Checkpoint balancing-source shape mismatch')\n        model.hy.balance=data['balance'].copy();model.hy.balanced=bool(data['balanced'])", "        if data['balance'].shape!=model.hy.balance.shape:raise ValueError('Checkpoint balancing-source shape mismatch')\n        if not np.isfinite(data['balance']).all():raise ValueError('Nonfinite checkpoint balancing source')")
s=s.replace("    model.restore(snapshot);model._check_physical()", "    original=model.snapshot();original_balance=model.hy.balance.copy();original_balanced=model.hy.balanced\n    try:\n        if metadata is not None:model.hy.balance=data['balance'].copy();model.hy.balanced=bool(data['balanced'])\n        model.restore(snapshot);model._check_physical()\n    except Exception:\n        model.hy.balance=original_balance;model.hy.balanced=original_balanced;model.restore(original)\n        raise")
p.write_text(s,encoding='utf8')
p=r/'soilsens/tests/test_diagnostic_checkpoint.py';s=p.read_text(encoding='utf8');s+='''

def test_nonphysical_checkpoint_restore_is_transactional(tmp_path):
    m=model();m.step(100.,.25);original=m.snapshot();balance=m.hy.balance.copy()
    p=tmp_path/'bad_temperature.npz';save_checkpoint(m,p)
    with np.load(p) as archive:data={k:archive[k].copy() for k in archive.files}
    data['T'][:]=600.;data['balance'][:]=17.
    np.savez_compressed(p,**data)
    with pytest.raises(C.CoupledInstability):restore_checkpoint(m,p)
    np.testing.assert_array_equal(m.th.T,original.T)
    np.testing.assert_array_equal(m.hy.theta,original.theta)
    np.testing.assert_array_equal(m.hy.temperature,m.th.T_field())
    np.testing.assert_array_equal(m.hy.balance,balance)
    assert m.t_h==original.t_h and m.hy.total_boundary_inflow==original.water_in
''';p.write_text(s,encoding='utf8')
