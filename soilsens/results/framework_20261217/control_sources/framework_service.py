"""Exact service binding for the already-issued December17 constant-load protocol.

This preserves source-bound journals while the public API gains waveform support.
The archived service bytes and all dependencies are checked, never migrated.
"""
from pathlib import Path
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parents[3]
SNAPSHOT=ROOT/'soilsens/results/framework_20261217/frozen_assessment_service'


def service():
 name='soilsens.src.assessment._framework_20261217_service'
 manifest=json.loads((SNAPSHOT/'manifest.json').read_text())
 for path,expected in manifest['files_sha256'].items():
  if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=expected:
   raise ValueError('Frozen framework dependency changed: '+path)
 if name not in sys.modules:
  spec=importlib.util.spec_from_file_location(name,SNAPSHOT/'coupled_service.py')
  module=importlib.util.module_from_spec(spec);sys.modules[name]=module
  try:spec.loader.exec_module(module)
  except BaseException:sys.modules.pop(name,None);raise
 return sys.modules[name]
