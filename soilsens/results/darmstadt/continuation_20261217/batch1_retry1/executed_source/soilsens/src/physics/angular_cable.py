"""Optional polar finite-volume cable layers in the Cartesian ground solver.

All material k, volumetric capacity, layer radii and electrical losses are the
existing inputs. This resolves angular heat spreading without a fitted contact
resistance. Cartesian cable footprints become nonphysical, fixed ghost cells;
the physical polar cells connect directly to adjacent material half-cells.
"""
import math
import numpy as np


def activate(model,sectors):
    if not isinstance(sectors,(int,np.integer)) or sectors<1:raise ValueError('Positive integer cable sector count required')
    if hasattr(model,'T'):raise ValueError('Select angular cable geometry before initialization')
    model.angular_sectors=int(sectors);ns=int(sectors);g=model.g
    owner=np.full(g.N,-1,int);sector=np.full(g.N,-1,int);off=g.N
    for ci,ch in enumerate(model.chains):
        foot=np.flatnonzero(ch['foot'].ravel());cx=float(ch['cable']['position']['x_m']['value']);cy=float(ch['cable']['position']['depth_m']['value'])
        angle=np.mod(np.arctan2(g.Y.ravel()[foot]-cy,g.X.ravel()[foot]-cx)+math.pi/ns,2*math.pi)
        owner[foot]=ci;sector[foot]=np.floor(angle*ns/(2*math.pi)).astype(int)
        nr=ch['n'];ch['radial_n']=nr;ch['radial_G']=ch['G'].copy();ch['idx']=np.arange(off,off+ns*nr);off+=ns*nr
        ch['C']=np.tile(ch['C']/ns,ns);ch['area']=np.tile(ch['area']/ns,ns);ch['is_cond']=np.tile(ch['is_cond'],ns);ch['n']=ns*nr
    model.Ntot=off;model.angular_owner=owner;model.angular_sector=sector
    model.fixed=model.fixed|model.cable_footprint_mask
    model.Cv[model.cable_footprint_mask]=0. # removed ghost capacity, never physical storage
    ID=g.idx();faces=[];perimeter=np.zeros((len(model.chains),ns))
    for aa,bb,area,da,db in [(ID[:,:-1].ravel(),ID[:,1:].ravel(),g.DY[:,:-1].ravel(),g.DX[:,:-1].ravel(),g.DX[:,1:].ravel()),(ID[:-1,:].ravel(),ID[1:,:].ravel(),g.DX[:-1,:].ravel(),g.DY[:-1,:].ravel(),g.DY[1:,:].ravel())]:
        mask=(owner[aa]!=owner[bb])&((owner[aa]>=0)|(owner[bb]>=0))
        for a,b,A,d1,d2 in zip(aa[mask],bb[mask],area[mask],da[mask],db[mask]):
            faces.append((int(a),int(b),float(A),float(d1),float(d2)))
            for cell in [a,b]:
                if owner[cell]>=0:perimeter[owner[cell],sector[cell]]+=A
    if np.any(perimeter==0):raise ValueError('Cable angular boundary is unresolved; refine Cartesian geometry or reduce sector count')
    model.angular_faces=faces;model.angular_perimeter=perimeter


def append_pair(rows,cols,vals,a,b,G):
    a,b,G=np.broadcast_arrays(np.asarray(a,int),np.asarray(b,int),np.asarray(G,float));a=a.ravel();b=b.ravel();G=G.ravel()
    if not np.isfinite(G).all() or np.any(G<=0):raise ValueError('Nonpositive angular thermal conductance')
    rows.extend([a,b,a,b]);cols.extend([a,b,b,a]);vals.extend([G,G,-G,-G])


def append_links(model,rows,cols,vals):
    ns=model.angular_sectors;dphi=2*math.pi/ns;owner=model.angular_owner;sector=model.angular_sector
    for ch in model.chains:
        nr=ch['radial_n'];idx=ch['idx'].reshape(ns,nr)
        append_pair(rows,cols,vals,idx[:,:-1],idx[:,1:],np.broadcast_to(ch['radial_G']/ns,(ns,nr-1)))
        if ns>1:
            edges=np.asarray(ch['radial_edges_m']);r=np.asarray(ch['radial_nodes_m']);k=np.asarray(ch['radial_conductivity_W_mK'])
            angular=k*(edges[:,1]-edges[:,0])/(r*dphi)
            # Periodic sector-face fluxes; two distinct faces connect the pair when ns=2.
            append_pair(rows,cols,vals,idx,np.roll(idx,-1,axis=0),np.broadcast_to(angular,(ns,nr)))
    links=[]
    for a,b,A,da,db in model.angular_faces:
        ends=[];resistance=0.;participants=[]
        for cell,width in [(a,da),(b,db)]:
            ci=owner[cell]
            if ci>=0:
                s=sector[cell];ch=model.chains[ci];weight=A/model.angular_perimeter[ci,s]
                node=int(ch['idx'].reshape(ns,ch['radial_n'])[s,-1]);conductance=ch['G_surf']/ns*weight
                resistance+=1/conductance;ends.append(node);participants.append((int(ci),int(s),node))
            else:
                resistance+=width/(2*model.k.ravel()[cell]*A);ends.append(cell)
        conductance=1/resistance;append_pair(rows,cols,vals,ends[0],ends[1],conductance)
        for ci,s,node in participants:
            other=ends[1] if node==ends[0] else ends[0]
            links.append((ci,s,node,other,conductance))
    model.angular_interface_links=links


def sector_surface_temperatures(model,T,physical=True):
    ns=model.angular_sectors;out=[];q=np.zeros((len(model.chains),ns))
    for ci,s,node,other,G in model.angular_interface_links:q[ci,s]+=G*(T[node]-T[other])
    for ci,ch in enumerate(model.chains):
        last=T[ch['idx'].reshape(ns,ch['radial_n'])[:,-1]]
        G=ch['G_surf_raw'] if physical else ch['G_surf']
        out.append(last-q[ci]/(G/ns))
    return out


def paint_field(model,T):
    field=T[:model.g.N].copy();surfaces=sector_surface_temperatures(model,T,physical=False)
    for ci,values in enumerate(surfaces):
        mask=model.angular_owner==ci;field[mask]=values[model.angular_sector[mask]]
    return field.reshape(model.g.Ny,model.g.Nx)
