"""Atomic, input-bound persistence of whole-horizon search warmups and candidates."""
from pathlib import Path
import hashlib,json,os,uuid
import numpy as np
import pandas as pd
from soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint,restore_checkpoint,signatures


def atomic_json(path,value):
    tmp=path.with_suffix(path.suffix+'.tmp')
    with tmp.open('w',encoding='utf8') as stream:
        stream.write(json.dumps(value,sort_keys=True,allow_nan=False,default=str));stream.flush();os.fsync(stream.fileno())
    os.replace(tmp,path)


class SearchCheckpointStore:
    def __init__(self,directory,identity,interval_h=12.):
        self.directory=Path(directory);self.identity=identity;self.interval_h=interval_h
        self.directory.mkdir(parents=True,exist_ok=True)
        self.reused=[]

    def bind(self,model,settings):
        from ..physics import coupled as C
        identity=dict(format=1,caller=self.identity,physical=signatures(model),settings=settings,
            implementation_sha256={name:hashlib.sha256(Path(path).read_bytes()).hexdigest() for name,path in
                [('search_checkpoint',__file__),('coupled',C.__file__)]})
        # Canonical JSON also normalizes tuple/list representations.
        identity=json.loads(json.dumps(identity,sort_keys=True,default=str))
        path=self.directory/'identity.json'
        if path.exists() and json.loads(path.read_text(encoding='utf8'))!=identity:
            raise ValueError('Search checkpoint identity mismatch; use a new directory')
        if not path.exists():atomic_json(path,identity)

    def _advance(self,model,key,initialize,current,end,dt_h,stop_above=None):
        folder=self.directory/key;folder.mkdir(exist_ok=True);pointer=folder/'latest.json'
        prefix=[];last_saved=None
        if pointer.exists():
            # A newly constructed model has no thermal state until initialized.
            # Establish the compatible destination before restoring all ledgers.
            initialize()
            state=json.loads(pointer.read_text(encoding='utf8'))
            restore_checkpoint(model,folder/state['state'],expected_sha=state['state_sha256'])
            rows_path=folder/state['rows']
            if hashlib.sha256(rows_path.read_bytes()).hexdigest()!=state['rows_sha256']:raise ValueError('Search checkpoint row checksum mismatch')
            prefix=json.loads(rows_path.read_text(encoding='utf8'))
            if abs(prefix[-1]['t_h']-model.t_h)>1e-9:raise ValueError('Search checkpoint state/rows time mismatch')
            last_saved=model.t_h
            self.reused.append(dict(key=key,t_h=model.t_h,complete=state['complete']))
            if state['complete']:return prefix
        else:initialize()
        origin=model.t_h
        def persist(rows,complete):
            nonlocal last_saved
            generation='t_'+float(model.t_h).hex().replace('-','m').replace('+','p').replace('.','_')+'_'+uuid.uuid4().hex[:12]
            state_path=folder/(generation+'.npz');rows_path=folder/(generation+'.json')
            saved=save_checkpoint(model,state_path,context=dict(search_key=key,complete=complete))
            atomic_json(rows_path,rows)
            atomic_json(pointer,dict(state=state_path.name,state_sha256=saved['sha256'],rows=rows_path.name,
                rows_sha256=hashlib.sha256(rows_path.read_bytes()).hexdigest(),complete=complete,t_h=model.t_h))
            last_saved=model.t_h
        def after_step(_model,segment):
            combined=prefix[:-1]+segment if prefix else segment
            if last_saved is None or model.t_h-last_saved>=self.interval_h-1e-9:persist(combined,False)
        # A callback observes accepted steps; it never inserts a new time boundary.
        segment,_=model.run(current,origin,end,dt_h,record=True,stop_above=stop_above,step_callback=after_step)
        combined=prefix[:-1]+segment if prefix else segment
        persist(combined,True)
        return combined

    def warm_up(self,model,prior_A,t0,dt_h):
        rows=self._advance(model,'warm_'+float(dt_h).hex(),lambda:model.initialise(t0),lambda t:prior_A,0.,dt_h)
        return model.snapshot(),rows

    def peak_for(self,model,snap,current,horizon_h,dt_h,record=False,stop_above=None):
        spec=dict(multiplier=getattr(current,'search_multiplier',None),samples=[float(current(t)) for t in np.unique(np.r_[np.linspace(0.,horizon_h,9),getattr(current,'events_h',())])],events=list(getattr(current,'events_h',())),dt=dt_h,stop=stop_above,record=record)
        key='candidate_'+hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:24]
        rows=self._advance(model,key,lambda:model.restore(snap),current,snap.t_h+horizon_h,dt_h,stop_above)
        peak=max(row['T_conductor_max_C'] for row in rows)
        return (peak,rows) if record else peak
