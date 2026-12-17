from pathlib import Path
import shutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');p=R/'soilsens/src/forecasting/development_residuals.py'
backup=R/'soilsens/results/framework_20261217/source_before_residual_extension';backup.mkdir(exist_ok=True);shutil.copy2(p,backup/p.name)
s=p.read_text().replace('import hashlib\n','import hashlib\nimport json\n')
s=s.replace("    base=model.removesuffix('+PM')", "    base=model.split('+')[0]\n    registered=None")
s=s.replace("    if base.startswith('GRUp_'):", "    if base.startswith('GRUr_'):\n        registry=root/'soilsens/models/verified/registry.json'\n        registered=json.loads(registry.read_text())['models'][base];name=None\n    elif base.startswith('GRUp_'):")
s=s.replace('    if name is not None:\n', '''    if registered is not None:
        path=root/registered['predictions']['val'].replace('\\\\','/')
        with np.load(path) as pred:
            pT,pM=pred['dT'],np.maximum(pred['M'],0.)
            if not np.array_equal(pred['station'],data['station']) or not np.array_equal(pred['time'],data['time']):
                raise ValueError('Registered residual station/issue alignment mismatch')
        files[str(path.relative_to(root))]=_sha(path);files[str(registry.relative_to(root))]=_sha(registry)
    elif name is not None:
''')
s=s.replace("    if model.endswith('+PM'):\n", '''    if model.endswith('+VM'):
        registry=root/'soilsens/models/verified/registry.json'
        entry=registered or json.loads(registry.read_text())['models'][base]
        if _sha(path)!=entry['moisture_blend']['prediction_sha256']:raise ValueError('Moisture-blend residual source mismatch')
        weights=np.asarray(entry['moisture_blend']['weights'])
        if weights.shape!=(3,5):raise ValueError('Invalid moisture-blend shape')
        for j,(lo,hi) in enumerate([(0,24),(24,48),(48,72)]):
            w=weights[j][None,None,:]
            pM[:,lo:hi]=np.maximum(w*pM[:,lo:hi]+(1-w)*data['SM0_persist'][:,None,:],0.)
        files[str(registry.relative_to(root))]=_sha(registry)
    if model.endswith('+PM'):
''')
s=s.replace('    return rT,rM,idx,data,metadata', '''    if registered is not None:
        metadata['checkpoint_sha256']=registered['model_sha256'];metadata['selected_seed']=registered['seed']
        metadata['checkpoint_protocol']=registered['protocol']
    return rT,rM,idx,data,metadata''')
p.write_text(s)
print('Extended purged paired residual pools to registered models and delivered moisture blends')
