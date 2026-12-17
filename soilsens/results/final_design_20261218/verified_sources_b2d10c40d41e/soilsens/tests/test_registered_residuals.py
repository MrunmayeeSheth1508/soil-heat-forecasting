from pathlib import Path
import json,shutil
import numpy as np
import pytest
from soilsens.src.forecasting.development_residuals import development_residuals
from soilsens.src.forecasting import train as T


def test_registered_residuals_use_selected_checkpoint_and_delivered_blend():
 a,b,idx,data,meta=development_residuals('GRUr_V4+VM')
 assert meta['selected_seed']==20260003 and meta['model']=='GRUr_V4+VM'
 assert meta['removed_boundary_rows']==37 and a.shape==b.shape==(4131,72,5)
 root=Path(__file__).resolve().parents[2];entry=json.loads((root/'soilsens/models/verified/registry.json').read_text())['models']['GRUr_V4']
 z=np.load(root/entry['predictions']['val']);row=int(idx[0]);pm=np.maximum(z['M'][row],0).copy()
 for j,(lo,hi) in enumerate([(0,24),(24,48),(48,72)]):
  w=np.asarray(entry['moisture_blend']['weights'])[j];pm[lo:hi]=np.maximum(w*pm[lo:hi]+(1-w)*data['SM0_persist'][row],0)
 np.testing.assert_allclose(b[0],data['yM'][row]-pm,atol=1e-7,rtol=0)
 assert np.datetime64(meta['last_issue'])<np.datetime64('2018-01-01')


def test_registered_residuals_refuse_permuted_station_issue_rows(tmp_path):
 root=Path(__file__).resolve().parents[2];entry=json.loads((root/'soilsens/models/verified/registry.json').read_text())['models']['GRUr_V4']
 val=tmp_path/'soilsens/models/cache/val.npz';val.parent.mkdir(parents=True);shutil.copy2(T.CACHE/'val.npz',val)
 z=np.load(root/entry['predictions']['val']);np.savez_compressed(tmp_path/'wrong.npz',dT=z['dT'],M=z['M'],station=z['station'][::-1],time=z['time'][::-1])
 reg=tmp_path/'soilsens/models/verified/registry.json';reg.parent.mkdir();entry['predictions']['val']='wrong.npz';reg.write_text(json.dumps(dict(models={'GRUr_V4':entry})))
 with pytest.raises(ValueError,match='alignment'):development_residuals('GRUr_V4',root=tmp_path)
