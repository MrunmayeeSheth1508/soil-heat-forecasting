"""Name the retained internal-validation policy; do not change models or inputs."""
from pathlib import Path
import json,hashlib,datetime
R=Path(__file__).resolve().parents[2];B=R/'soilsens/results/framework_20261217'


def main():
 registry_path=R/'soilsens/models/verified/registry.json';registry=json.loads(registry_path.read_text());splits=json.loads((B/'training/split_manifest.json').read_text())
 selected=registry['selected_replicated_variant'];model=registry['models'][selected]
 for pathkey,shakey in [('model_path','model_sha256'),('scaler_path','scaler_sha256')]:
  assert hashlib.sha256((R/model[pathkey]).read_bytes()).hexdigest()==model[shakey]
 policy=dict(recorded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),selected_model=selected,selected_model_metadata=model,
  registry_sha256=hashlib.sha256(registry_path.read_bytes()).hexdigest(),
  final_training_policy='Retain the development-selected checkpoint trained on2012–2015.2016–2017 is an internal chronological validation/selection period, not an untouched test. No all-development refit is performed for this frozen engineering evaluation.',
  split_summary={name:{k:d[k] for k in ['n','first','last'] if k in d} for name,d in splits.items() if isinstance(d,dict)},
  selection_evidence=model['selection'],
  engineering_freeze='The171engineering requests and their environmental arrays were frozen before physical outcomes. Do not replace their forecast checkpoint in place.',
  alternatives='The separate original-mask/age study is retained after poorer development scores. Historical models and all declared seeds remain retained; seed spread is reported separately.',
  conformance='The five-depth/daily-issue family is a documented extension. It is not an exact reproduction of every original24.6static-feature, sample-allowance and two-depth architecture detail. The716event benchmark retains exact event/hour masks and names its retrospective scope.',
  unresolved=['Static site/soil descriptors remain absent.','Some bounded60epoch runs did not early-stop; no training convergence guarantee.','Learned moisture does not reliably beat persistence; VM weights are development-fitted.','No prospective experimental temperature or ampacity validation is implied.'])
 (B/'FORECAST_SELECTION_POLICY.json').write_text(json.dumps(policy,indent=2))
 text=f'''# Retained forecast selection and refit policy

The frozen engineering population uses **{selected}**, selected using development validation evidence. Its checkpoint and scaler hashes match the registry. Model parameters remain trained on 2012–2015; 2016–2017 remains the internal chronological selection period. This explicitly chooses the retained-checkpoint policy rather than an all-development refit. Neither policy is itself proof of forecast convergence or independent validation.

The original-mask/age alternative is preserved after worse development scores and is not substituted into the frozen engineering cases. Evaluation outcomes and cable/ampacity results do not change the selected checkpoint. The 171 requests retain their original environmental-array checksums.

The current five-depth, daily-issue family is a documented extension, with a larger training population than the original two-depth event-only protocol. The original 716-event comparison keeps its named masks and retrospective scope; it is not an exact reproduction of every original feature/architecture detail. Static soil/site descriptors and capped-run training convergence remain gaps. Existing held-out-station experiments, seed results and negative moisture findings remain separate evidence.

See FORECAST_SELECTION_POLICY.json for the checked checkpoint, scaler, registry, period counts and exact selection metadata. No checkpoint or operational registry was modified by this policy record.
'''
 (B/'FORECAST_SELECTION_POLICY.md').write_text(text,encoding='utf8');print('CHECKED_AND_RECORDED_POLICY',selected)


if __name__=='__main__':main()
