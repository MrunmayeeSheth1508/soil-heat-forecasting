"""Additional conservation and convergence diagnostics; no source changes."""
from diagnostics import *

def closed_coupled():
    out=[]
    for dt_s in [60.,30.,15.]:
        c=thermal_cfg()
        for side in ['top','bottom','left','right']:
            c['domain']['cross_section'][side]='adiabatic'
        for mat in ['soil','soil2']:
            c['materials'][mat]['heat_capacity']=copy.deepcopy(pge_example()['materials']['native_sand']['heat_capacity'])
        m=C.CoupledModel(c,{'soil':'sand','soil2':'sand'},{'sand':M},transport=True,vapour=True,vapour_storage=False,balanced=False,gravity=False)
        m.initialise(0.)
        m.th.T[:m.g.N]=np.where(m.g.X<0.,80.,20.).ravel()
        m.th.T[m.g.N:]=20.
        E0=float(np.sum(m.th.C*m.th.T));w0=float(np.sum(m.hy.theta*m.hy.V))
        for _ in range(round(60/dt_s)):m.step(0,dt_s/3600)
        E1=float(np.sum(m.th.C*m.th.T));w1=float(np.sum(m.hy.theta*m.hy.V))
        out.append(dict(dt_s=dt_s,elapsed_s=60,closed_unforced_energy_change_J_per_m=E1-E0,relative_energy_change=(E1-E0)/abs(E0),liquid_water_change_m3_per_m=w1-w0))
    return out

def thermal_convergence():
    out=[]
    for fine in [.016,.008,.004]:
        for dt_s in [3600.,1800.,900.]:
            c=thermal_cfg();c['domain']['cross_section']['h_fine_m']=fine
            m=X.build_model(c);m.initialise(0.)
            for i in range(round(6*3600/dt_s)):
                m.thermal_step(300,i*dt_s/3600,(i+1)*dt_s/3600,dt_s,picard=14)
            out.append(dict(h_fine_m=fine,dt_s=dt_s,n_nodes=m.Ntot,T_conductor_C=float(m.conductor_temperatures()['C1'])))
    return out

def pressurised_storage():
    g=hydro(nx=1,ny=1,vapour=True,vapour_storage=True,gravity=False)
    u=np.array([[20.]])
    theta=g.theta_of_psi(u)
    return dict(porosity=float(g.phi[0,0]),positive_head_m=20,water_storage_variable=float(theta[0,0]),computed_air_volume_fraction=float((g.phi-theta)[0,0]),maximum_vapor_mass_density=float(((g.phi-theta)*M.rho_v(theta,np.array([[20.]])))[0,0]))

def overlapping_geometry():
    c=INS.build_cfg2d([-96,0,72],[[15]*3]*5,[.05,.1,.2,.5,1],arrangement='two_circuits',circuit_spacing_m=0.)
    m=X.build_model(c)
    overlaps=[dict(cable_a=i+1,cable_b=j+1,shared_cells=int((a['foot']&b['foot']).sum())) for i,a in enumerate(m.chains) for j,b in enumerate(m.chains) if j>i and (a['foot']&b['foot']).any()]
    return dict(builder_accepted=True,solver_builder_accepted=True,overlapping_pairs=overlaps)

def air_size_dependency():
    out=[]
    cat=INS.catalogue();ids=INS.supported_cables()
    for cid in [ids[0],ids[len(ids)//2],ids[-1]]:
        c=INS.build_cfg2d([-96,0,72],[[15]*3]*5,[.05,.1,.2,.5,1],cable_id=cid)
        d=2*R.val(c['cable_types']['SW350']['layers'][-1]['r_outer_m']);D=.1006
        eps=.9;sigma=5.67e-8;Tm=333.
        ee=1/(1/eps+d/D*(1/eps-1));Rc=math.log(D/d)/(2*math.pi*.026);Rr=1/(4*sigma*ee*Tm**3*math.pi*d)
        expected=math.log(D/d)/(2*math.pi)*(1/Rc+1/Rr)
        actual=R.val(c['materials']['duct_air']['conductivity']['k_W_per_mK'])
        out.append(dict(cable_id=cid,OD_m=d,stored_k_air_W_mK=actual,formula_k_for_actual_size_W_mK=expected,relative_difference=actual/expected-1))
    return out

def multicable_near_mask():
    c=INS.build_cfg2d([-96,0,72],[[15]*3]*5,[.05,.1,.2,.5,1],arrangement='two_circuits',circuit_spacing_m=.3)
    m=C.CoupledModel(c,{'backfill_FBF':'sand','native_sand':'sand'},{'sand':M},transport=False)
    wrong=m.near_cable_mask();near=np.zeros_like(wrong)
    for cab in c['cables']:
        x=R.val(cab['position']['x_m']);y=R.val(cab['position']['depth_m'])
        near|=(np.hypot(m.g.X-x,m.g.Y-y)<=.12)&m.ground
    return dict(reported_near_ground_cells=int(wrong.sum()),union_near_actual_axes_cells=int(near.sum()),overlap_cells=int((wrong&near).sum()),reported_volume_m3_per_m=float(m.hy.V[wrong].sum()),union_volume_m3_per_m=float(m.hy.V[near].sum()))

if __name__=='__main__':
    for name,fn in [('D17_closed_coupled_energy',closed_coupled),('D18_thermal_convergence',thermal_convergence),('D19_pressurised_storage',pressurised_storage),('D20_overlapping_geometry',overlapping_geometry),('D21_air_size_dependency',air_size_dependency),('D22_multicable_near_mask',multicable_near_mask)]:run(name,fn)
    Path('work/stage2/extra_results.json').write_text(json.dumps(RESULTS,indent=2,default=lambda x:np.asarray(x).tolist()),encoding='utf8')
