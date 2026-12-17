from pathlib import Path
import copy,sys
import numpy as np
import pytest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'proposal/code/07_local_ground_model')]
from soilsens.src.physics import coupled as C,hydro as H
from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial
from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint,restore_checkpoint

def model(convention='as_measured',beta=4.):
    import json
    cfg=json.loads((ROOT/'soilsens/results/darmstadt/resumed_20261217/transaction_verified_cass4/sand_reconciled_liquid_vapour_config.json').read_text(encoding='utf8'))
    material=H.HydraulicMaterial('sand','DARM_SAND',.391,beta_thermal=beta,dry_endpoint_head_m=-1e5)
    return C.CoupledModel(cfg,{'sand':'sand'},{'sand':material},balanced=False,conductivity_convention=convention)

def test_conductive_reference_restores_measured_effective_k_at_reference():
    measured=model();conductive=model('conductive_reference');mask=measured.ground
    theta=conductive.hy.theta[mask];m=conductive.hmat['sand'];latent=H.vapour_specific_enthalpy(20.)-H.C_W*20.
    np.testing.assert_allclose(conductive.th.k[mask]+latent*m.D_vT(theta,np.full_like(theta,20.)),measured.th.k[mask],atol=1e-13,rtol=0)
    assert np.all(conductive.th.k[mask]>0.)

def test_nonpositive_conductive_decomposition_is_refused():
    with pytest.raises(C.DryRangeUnsupported,match='decomposition'):model('conductive_reference',beta=10000.)

def test_reference_corrected_coupling_conserves_and_checkpoint_rejects_wrong_convention(tmp_path):
    m=model('conductive_reference');m.initialise(0.);m.step(300.,.125)
    assert abs(m.last_diagnostics['energy_residual_J_per_m'])<1e-4
    assert m.last_diagnostics['mass_residual']<1e-8
    path=tmp_path/'corrected.npz';save_checkpoint(m,path)
    other=model();other.initialise(0.)
    with pytest.raises(ValueError,match='configuration/material'):restore_checkpoint(other,path)
