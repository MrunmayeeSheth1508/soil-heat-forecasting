from pathlib import Path
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
p=R/'soilsens/scripts/consolidate_surface_variants.py';s=p.read_text()
assert "('10mm cellwise stress',B/'local_surface_10mm_full')]" in s
s=s.replace("('10mm cellwise stress',B/'local_surface_10mm_full')]","('10mm cellwise stress',B/'local_surface_10mm_full'),('20mm cellwise15min',B/'local_surface_20mm_quarter')]")
s=s.replace(" pd.DataFrame(rows).to_csv(O/'Cellwise_Surface_Matched.csv',index=False)",""" pd.DataFrame(rows).to_csv(O/'Cellwise_Surface_Matched.csv',index=False)
 results=dict(complete);pairs=[]
 for kind,coarse,fine in [('vertical mesh','20mm cellwise stress','10mm cellwise stress'),('timestep','20mm cellwise stress','20mm cellwise15min')]:
  if coarse not in results or fine not in results:continue
  a,b=results[coarse],results[fine]
  for window,lo,hi in [('primary',24,648),('rewetting',648,840),('full',0,840)]:
   t=np.unique(np.r_[a.t_h[(a.t_h>=lo)&(a.t_h<=hi)],b.t_h[(b.t_h>=lo)&(b.t_h<=hi)],lo,hi])
   for column in ['T_sheath_C','T_conductor_max_C','theta_probe']:
    if column not in a or column not in b:continue
    va=np.interp(t,a.t_h,a[column]);vb=np.interp(t,b.t_h,b[column]);error=vb-va
    pairs.append(dict(kind=kind,coarser=coarse,finer=fine,window=window,observable=column,
     max_abs_difference=float(abs(error).max()),time_mean_abs_difference=float(np.trapezoid(abs(error),t)/(hi-lo)),
     bias=float(np.trapezoid(error,t)/(hi-lo)),final_difference=float(error[-1]),peak_difference=float(vb.max()-va.max())))
 pd.DataFrame(pairs).to_csv(O/'Cellwise_Surface_Convergence.csv',index=False)""")
s=s.replace('same parameters/forcing and0.5h timestep','same parameters/forcing; timestep named explicitly')
p.write_text(s)
folder=R/'soilsens/results/framework_20261217/local_surface_20mm_quarter_provenance'
source=R/'soilsens/experiments/darmstadt/local_surface_diagnostic.py'
import hashlib,json
manifest=json.loads((folder/'INTERVENTION.json').read_text())
assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['runtime_patch_sha256']
(folder/'runtime_patch_at_start.py').write_bytes(source.read_bytes())
print('INSTALLED_COMPLETE_ONLY_SPATIAL_TIMESTEP_TABLES')
