from argparse import Namespace
from pathlib import Path
import pytest,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from soilsens.experiments.darmstadt.audit_reconstruction import execution_identity


@pytest.mark.parametrize('flag,value',[('surface_rain_only',True),('sand_cass_clay',.01)])
def test_optional_physics_cannot_share_an_execution_identity(flag,value):
    opts=Namespace(root=Path('first_clone'),out=Path('first_output'),dt=.5,hfine=.006,surface_rain_only=False,sand_cass_clay=None)
    def identity():return execution_identity({'geometry':'same'},'reconciled','liquid_vapour',opts,'interval_RMS',{'solver':'abc'})
    baseline=identity();opts.root=Path('other_clone');opts.out=Path('other_output')
    assert identity()==baseline
    setattr(opts,flag,value)
    assert identity()!=baseline
