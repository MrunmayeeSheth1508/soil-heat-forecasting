from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');p=r/'soilsens/experiments/darmstadt/audit_reconstruction.py';s=p.read_text(encoding='utf8')
snap=r/'soilsens/results/darmstadt/resumed_20261217/source_snapshots/cass_executed';snap.mkdir(parents=True,exist_ok=True);shutil.copy2(p,snap/p.name)
function='''
def execution_identity(cfg,case,mode,options,loading_processing,source_hashes):
    """Identify physical execution, including optional scenarios, across output paths."""
    controls={k:v for k,v in vars(options).items() if k not in ('root','out')}
    return hashlib.sha256(json.dumps([2,cfg,case,mode,controls,loading_processing,source_hashes],sort_keys=True).encode()).hexdigest()

'''
s=s.replace('\ndef main(a):','\n'+function+'def main(a):')
old="hashlib.sha256(json.dumps([cfg,case,mode,a.dt,a.hfine,a.balanced,info['loading_processing'],{k:v for k,v in vars(a).items() if k not in ('root','out')},source_hashes],sort_keys=True).encode()).hexdigest()"
assert old in s;s=s.replace(old,"execution_identity(cfg,case,mode,a,info['loading_processing'],source_hashes)");p.write_text(s,encoding='utf8')
p=r/'soilsens/tests/test_darmstadt_execution_identity.py';p.write_text('''from argparse import Namespace
from pathlib import Path
import pytest
from soilsens.experiments.darmstadt.audit_reconstruction import execution_identity


@pytest.mark.parametrize('flag,value',[('surface_rain_only',True),('sand_cass_clay',.01)])
def test_optional_physics_cannot_share_an_execution_identity(flag,value):
    opts=Namespace(root=Path('first_clone'),out=Path('first_output'),dt=.5,hfine=.006,surface_rain_only=False,sand_cass_clay=None)
    def identity():return execution_identity({'geometry':'same'},'reconciled','liquid_vapour',opts,'interval_RMS',{'solver':'abc'})
    baseline=identity();opts.root=Path('other_clone');opts.out=Path('other_output')
    assert identity()==baseline
    setattr(opts,flag,value)
    assert identity()!=baseline
''',encoding='utf8')
