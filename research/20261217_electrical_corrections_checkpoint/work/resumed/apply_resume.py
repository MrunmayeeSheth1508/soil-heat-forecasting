from pathlib import Path

ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
p=ROOT/'soilsens/experiments/darmstadt/diagnostic_campaign.py';s=p.read_text(encoding='utf8')
s=s.replace("P.add_argument('--hfine',type=float,default=.004)","P.add_argument('--hfine',type=float,default=.004)\nP.add_argument('--resume-state',type=Path)\nP.add_argument('--resume-progress',type=Path)\nP.add_argument('--resume-sha')\nP.add_argument('--setup-only',action='store_true')")
s=s.replace("import mf_iii_coupled as M3", "import mf_iii_coupled as M3\nfrom soilsens.experiments.darmstadt.checkpoint_io import save_checkpoint,restore_checkpoint,file_sha")
s=s.replace("SOURCE['diagnostic_campaign.py']=", "SOURCE['soilsens/experiments/darmstadt/checkpoint_io.py']=file_sha(ROOT/'soilsens/experiments/darmstadt/checkpoint_io.py')\nSOURCE['diagnostic_campaign.py']=")
needle="    status='ok';error=None\n    try:\n        while model.t_h<A.end-1e-9:"
new='''    status='ok';error=None;resume_context=None;diagnostics_start_h=-warm_h
    def activate_water():
        model.transport=True;model.hy.temperature=model.th.T_field().copy()
        if physical_case=='balanced':
            real=model.hy.temperature.copy();model.hy.set_balance(X.background_T(cfg,model.g.Y,0.),0.);model.hy.temperature=real
        if physical_case=='head_boundary':
            def head(y,t):return np.full_like(np.asarray(y),float(model.hmat[bed].psi_of(model.theta0[probe].mean())))
            head.temperature=lambda y,t:X.background_T(cfg,y,t)
            model.far_head=head;model._set_boundaries()
    def row_now(diag=None):
        ss=surface_temperatures(model);field=model.th.T_field()
        return dict(t_h=model.t_h,sheath_C=float(np.mean(ss)),sheath_min_C=min(ss),sheath_max_C=max(ss),theta_probe=float(model.hy.mean_theta_mask(probe)),theta_probe_min=float(model.hy.theta[probe].min()),theta_near_mean=float(model.hy.mean_theta_mask((distance<=.02)&model.ground)),temperature_probe_C=float(field[probe].mean()),required_reservoir_power_W_m=float((model.th.K@model.th.T)[model.th.fixed_idx].sum()) if forced else 0.,**{k:float('nan') if diag is None else diag.get(k,0.) for k in ['region_liquid_in_m3','region_vapour_in_m3','region_balance_in_m3','region_mass_defect_m3']})
    if A.resume_state:
        if not hydraulic or len(A.beds.split(','))!=1 or len(A.cases.split(','))!=1:
            raise ValueError('A saved state must select exactly one hydraulic case and bedding')
        if not A.resume_progress or not A.resume_sha:raise ValueError('Resume requires the saved progress and recorded state SHA256')
        original=json.loads((A.resume_state.parent/'request.json').read_text(encoding='utf8'))
        if case not in original['cases'].split(',') or bed not in original['beds'].split(',') or original['hfine']!=A.hfine or original['dt']!=A.dt:
            raise ValueError('Saved experiment request differs from resume parameters')
        activate_water();started=True
        inherited=restore_checkpoint(model,A.resume_state,expected_sha=A.resume_sha,allow_legacy=True)
        if len(model.th.fixed_idx) and np.max(abs(model.th.T[model.th.fixed_idx]-X._fixed_values(model.th,model.t_h)))>1e-7:
            raise ValueError('Saved thermal boundary values disagree with the reconstructed forcing')
        prefix=pd.read_csv(A.resume_progress)
        if prefix.empty or prefix.t_h.max()>model.t_h+1e-9 or prefix.t_h.max()<model.t_h-A.dt-1e-9:
            raise ValueError('Saved scalar trajectory does not reach the accepted-state time')
        rows=prefix.to_dict('records')
        if rows[-1]['t_h']<model.t_h-1e-9:rows.append(row_now())
        diagnostics_start_h=model.t_h
        resume_context=dict(state_path=str(A.resume_state.resolve()),state_sha256=file_sha(A.resume_state),progress_path=str(A.resume_progress.resolve()),progress_sha256=file_sha(A.resume_progress),resumed_at_h=model.t_h,inherited_metadata=inherited,scope='Full trajectory combines the preserved prefix and the checked continuation. Diagnostic maxima, phase ledgers and reservoir heat cover the continued segment only; missing prefix diagnostics are not replaced with zero.')
        fields_t.append(model.t_h);fields_theta.append(model.hy.theta[local].copy());fields_temp.append(model.th.T_field()[local].copy())
    write_json(OUT/f'{bed}_{case}_setup_config.json',cfg)
    if A.setup_only:return model
    accepted=model.snapshot()
    try:
        while model.t_h<A.end-1e-9:'''
assert s.count(needle)==1;s=s.replace(needle,new)
old="""                model.transport=True;model.hy.temperature=model.th.T_field().copy();started=True
                if physical_case=='balanced':
                    real=model.hy.temperature.copy();model.hy.set_balance(X.background_T(cfg,model.g.Y,0.),0.);model.hy.temperature=real
                if physical_case=='head_boundary':
                    def head(y,t):
                        y=np.asarray(y);value=np.full_like(y,float(model.hmat[bed].psi_of(model.theta0[probe].mean())))
                        return value
                    head.temperature=lambda y,t:X.background_T(cfg,y,t)
                    model.far_head=head;model._set_boundaries()"""
assert old in s;s=s.replace(old,"                activate_water();started=True")
s=s.replace("            model.step(current,dt);diag=model.last_diagnostics", "            model.step(current,dt);diag=model.last_diagnostics;accepted=model.snapshot()")
old="""                pd.DataFrame(rows).to_csv(OUT/f'{bed}_{case}_accepted_progress.csv',index=False)
                np.savez_compressed(OUT/f'{bed}_{case}_accepted_state.npz',t_h=model.t_h,T=model.th.T,theta=model.hy.theta,u=model.hy.u,water_in=model.hy.total_boundary_inflow)"""
assert old in s;s=s.replace(old,'')
start=s.index("            if new_t>=-1e-9:\n                ss=surface_temperatures(model)")
end=s.index('    except Exception as exc:',start)
s=s[:start]+'''            if new_t>=-1e-9:rows.append(row_now(diag))
            if new_t>=0 and abs(new_t/24-round(new_t/24))<1e-8:
                frame=pd.DataFrame(rows);temporary=OUT/f'{bed}_{case}_accepted_progress.csv.tmp';frame.to_csv(temporary,index=False);temporary.replace(OUT/f'{bed}_{case}_accepted_progress.csv')
                save_checkpoint(model,OUT/f'{bed}_{case}_accepted_state.npz',context=dict(case=case,bed=bed,request=vars(A),source_sha256=SOURCE,resume=resume_context),accumulators=dict(phase_ledger=ledger,max_energy_residual_J_m=energymax,max_mass_residual_relative=massmax,diagnostics_start_h=diagnostics_start_h))
    except KeyboardInterrupt:
        model.restore(accepted);status='paused';error='Interrupted at user request; last accepted state restored'
        if not rows or rows[-1]['t_h']<model.t_h-1e-9:rows.append(row_now())
''' + s[end:]
s=s.replace("    np.savez_compressed(OUT/f'{bed}_{case}_fields.npz'", "    save_checkpoint(model,OUT/f'{bed}_{case}_final_state.npz',context=dict(case=case,bed=bed,status=status,resume=resume_context,source_sha256=SOURCE))\n    np.savez_compressed(OUT/f'{bed}_{case}_fields.npz'")
s=s.replace("dict(status=status,error=error,hydraulic_material_assumptions=", "dict(status=status,error=error,resume=resume_context,diagnostics_start_h=diagnostics_start_h,diagnostics_scope='Continued segment only' if resume_context else 'Entire executed run',hydraulic_material_assumptions=")
s=s.replace("temperature_reservoir_heat_including_warmup_J_m=input_heat", "temperature_reservoir_heat_including_warmup_J_m=None if resume_context else input_heat,temperature_reservoir_heat_segment_J_m=input_heat")
s=s.replace("else:m3(case,bed,hydraulic=A.stage=='hydraulic')", "else:LAST_MODEL=m3(case,bed,hydraulic=A.stage=='hydraulic')")
p.write_text(s,encoding='utf8')

p=ROOT/'soilsens/experiments/darmstadt/locked_temperature_hydraulics.py';s=p.read_text(encoding='utf8')
s=s.replace("    names=data['names'].astype(object);names[names=='']=None", "    names=data['names'].astype(object);names[names=='']=None\n    cfg=json.loads((path.parent/'temperature_field_config.json').read_text(encoding='utf8'))")
s=s.replace("head.temperature=lambda y,t:np.interp(y,[0,.8,3],[7.7,10.,14.])", "head.temperature=lambda y,t:X.background_T(cfg,y,t)")
s=s.replace("actual=g.temperature.copy();background=np.interp(data['depth_m'],[0.,.8,3.],[7.7,10.,14.])", "actual=g.temperature.copy();background=X.background_T(cfg,data['depth_m'],0.)")
s=s.replace("                pd.DataFrame(rows).to_csv(out/(mode+'_accepted_progress.csv'),index=False)", "                pd.DataFrame(rows).to_csv(out/(mode+'_accepted_progress.csv'),index=False)\n                temporary=out/(mode+'_accepted_state.npz.tmp')\n                with temporary.open('wb') as stream:np.savez_compressed(stream,theta=g.theta,u=g.u,T_C=g.temperature,t_h=end,balance=g.balance,water_in=g.total_boundary_inflow,temperature_field_sha256=np.asarray(hashlib.sha256(path.read_bytes()).hexdigest()))\n                temporary.replace(out/(mode+'_accepted_state.npz'))")
s=s.replace("material_assumptions=material.assumptions,runtime_s=", "material_assumptions=material.assumptions,background_profile_source=str((path.parent/'temperature_field_config.json').relative_to(ROOT)),runtime_s=")
p.write_text(s,encoding='utf8')

p=ROOT/'soilsens/tests/test_diagnostic_checkpoint.py';s=p.read_text(encoding='utf8').replace("    m=C.CoupledModel(cfg,", "    cfg['installation']['backfill']['width_m']['value']=.08\n    m=C.CoupledModel(cfg,");p.write_text(s,encoding='utf8')
print('Checked resume support and saved-profile background controls are ready.')
