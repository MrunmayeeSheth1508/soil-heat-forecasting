"""Verify corrected three-seed weights, predictions, provenance and Git blobs without training."""
from pathlib import Path
import argparse,ast,datetime,hashlib,json,struct,subprocess,zipfile


def sha(path):
 digest=hashlib.sha256()
 with path.open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
 return digest.hexdigest()


def array_header(archive,name):
 with archive.open(name) as stream:
  magic=stream.read(8);assert magic[:6]==b'\x93NUMPY'
  size=struct.unpack('<H' if magic[6]==1 else '<I',stream.read(2 if magic[6]==1 else 4))[0]
  return ast.literal_eval(stream.read(size).decode('latin1'))


def archive_members(path):
 hashes={}
 with zipfile.ZipFile(path) as archive:
  for name in archive.namelist():
   digest=hashlib.sha256()
   with archive.open(name) as stream:
    for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
   hashes[name]=digest.hexdigest()  # Reading every member also verifies ZIP CRCs.
 return hashes


def main():
 parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);parser.add_argument('--revision',default='HEAD');parser.add_argument('--write-manifest',type=Path)
 args=parser.parse_args();root=args.root.resolve()
 def git(*parts):return subprocess.check_output(['git',*parts],cwd=root,stderr=subprocess.PIPE).decode().strip()
 revision=git('rev-parse','--verify',args.revision+'^{commit}');base=root/'soilsens/results/framework_20261217';training=base/'training'
 protocol=json.loads((training/'protocol.json').read_text());assert protocol['protocol']=='purged_replicated_v2'
 manifest=json.loads((training/'split_manifest.json').read_text());registry=json.loads((root/'soilsens/models/verified/registry.json').read_text())['models']
 records=[];runs=[];alignments={};predicted={};paths=set(training.rglob('*'));paths={p for p in paths if p.is_file()}
 paths.update(root/'soilsens/models/cache'/(name+'.npz') for name in ['train','val','eval_all','eval_spell'])
 paths.update([root/'soilsens/models/cache/scaler.pkl',root/'soilsens/models/cache_purged/scaler.pkl',root/'soilsens/models/verified/registry.json',base/'FORECAST_SELECTION_POLICY.json',base/'FORECAST_SELECTION_POLICY.md'])
 paths.update(base/'consolidated'/name for name in ['Three_Seed_Metrics.csv','Three_Seed_Spread.csv','Forecast_Overall.csv'])
 for name in ['train','val','eval_all','eval_spell']:archive_members(root/'soilsens/models/cache'/(name+'.npz'))
 for variant in ['V1','V2','V3','V4']:
  variant_runs=[]
  for seed in [20260001,20260002,20260003]:
   folder=training/f'{variant}_s{seed}';done=json.loads((folder/'COMPLETED.json').read_text());request=json.loads((folder/'request.json').read_text())
   assert request['variant']==variant and request['seed']==seed and request['protocol']==protocol['protocol']
   for name in ['model.pt','latest.pt','learning_curve.csv','request.json','COMPLETED.json','pred_val.npz','pred_eval_all.npz','pred_eval_spell.npz']:assert (folder/name).is_file(),str(folder/name)
   checkpoint_sha=sha(folder/'model.pt');assert checkpoint_sha==done['model_sha256'];archive_members(folder/'model.pt');archive_members(folder/'latest.pt')
   run=dict(variant=variant,seed=seed,model_path=(folder/'model.pt').relative_to(root).as_posix(),model_sha256=checkpoint_sha,best_epoch=done['best_epoch'],epochs_run=done['epochs'],best_validation_loss=done['best_val_loss'],predictions={})
   for split in ['val','eval_all','eval_spell']:
    path=folder/f'pred_{split}.npz';members=archive_members(path)
    with zipfile.ZipFile(path) as archive:
     headers={name:array_header(archive,name) for name in ['dT.npy','M.npy','station.npy','time.npy']}
    shape=headers['dT.npy']['shape'];assert shape==headers['M.npy']['shape'] and shape[1:]==(72,5)
    assert headers['station.npy']['shape']==headers['time.npy']['shape']==(shape[0],)
    if split=='val':assert shape[0]==manifest['val']['n']
    alignment=(members['station.npy'],members['time.npy']);assert alignments.setdefault(split,alignment)==alignment,'Prediction issue/depth alignment differs'
    predicted.setdefault((variant,split),set()).add(members['dT.npy'])
    run['predictions'][split]=dict(path=path.relative_to(root).as_posix(),shape=shape,array_sha256=members)
   variant_runs.append(run);runs.append(run)
  assert len({r['model_sha256'] for r in variant_runs})==3,'Seeds share a checkpoint'
  assert all(len(predicted[(variant,split)])==3 for split in ['val','eval_all','eval_spell']),'Seeds share temperature predictions'
  selected=registry['GRUr_'+variant];best=min(r['best_validation_loss'] for r in variant_runs)
  assert selected['protocol']==protocol['protocol'] and abs(selected['validation_loss']-best)<1e-12
  assert selected['model_sha256']==next(r['model_sha256'] for r in variant_runs if r['seed']==selected['seed'])
 source_bindings=[]
 for relative,expected in protocol['source_sha256'].items():
  current=root/relative.replace('\\','/');candidates=[training/current.name,base/'control_sources'/current.name,current]
  matching=next((p for p in candidates if p.is_file() and sha(p)==expected),None)
  assert matching is not None,'No exact training source/data snapshot: '+relative
  paths.add(matching);source_bindings.append(dict(original_path=relative.replace('\\','/'),verified_snapshot=matching.relative_to(root).as_posix(),sha256=expected,current_source_matches=sha(current)==expected))
 # Stream one Git object at a time: no network, pickle loading or huge output buffer.
 process=subprocess.Popen(['git','cat-file','--batch'],cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  for path in sorted(paths):
   relative=path.relative_to(root).as_posix();assert path.is_file()
   process.stdin.write((revision+':'+relative+'\n').encode());process.stdin.flush()
   header=process.stdout.readline().split();assert len(header)==3 and header[1]==b'blob','Missing committed artifact: '+relative
   remaining=int(header[2]);size=remaining;digest=hashlib.sha256()
   while remaining:
    chunk=process.stdout.read(min(1024*1024,remaining));assert chunk;digest.update(chunk);remaining-=len(chunk)
   assert process.stdout.read(1)==b'\n';expected=digest.hexdigest();assert sha(path)==expected,'Committed bytes differ: '+relative
   records.append(dict(path=relative,bytes=size,git_blob_oid=header[0].decode(),sha256=expected))
  process.stdin.close();assert process.wait()==0
 finally:
  if process.poll() is None:process.terminate();process.wait()
 older=git('ls-tree','-r','--name-only',revision,'--','soilsens/models/multiseed','soilsens/results/forecast/multiseed').splitlines()
 selected={name:dict(seed=registry[name]['seed'],model_path=registry[name]['model_path'].replace('\\','/'),model_sha256=registry[name]['model_sha256']) for name in ['GRUr_V1','GRUr_V2','GRUr_V3','GRUr_V4']}
 report=dict(audited_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),audited_revision=revision,branch=git('branch','--show-current'),protocol=protocol['protocol'],variants=4,seeds=[20260001,20260002,20260003],completed_training_runs=len(runs),best_checkpoints=12,restart_checkpoints=12,prediction_archives=36,all_archives_crc_checked=True,distinct_checkpoints_and_temperature_predictions_per_variant=True,all_files_match_committed_git_blobs=True,selected_models=selected,training_source_bindings=source_bindings,historical_family=dict(checkpoints=sum(p.endswith('.pt') for p in older),prediction_archives=sum(p.endswith('.npz') for p in older),scope='Older family retained separately; not the corrected current campaign.'),dataset_note='Corrected runner reads committed models/cache/*.npz and applies chronological train/validation purging on load. Ignored cache_purged/*.npz files are not required by this runner; the required purged scaler is committed.',files=records,runs=runs,scope='Artifact integrity and development-selection provenance audit; does not retrain models or change the frozen physical/engineering evaluation. One development-selected checkpoint is deployed per variant, not an ensemble of all seeds.')
 if args.write_manifest:
  destination=args.write_manifest if args.write_manifest.is_absolute() else root/args.write_manifest
  destination.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({k:report[k] for k in ['audited_revision','completed_training_runs','best_checkpoints','restart_checkpoints','prediction_archives','all_files_match_committed_git_blobs','selected_models','historical_family']},indent=2));print('Verified committed files:',len(records))


if __name__=='__main__':main()
