"""Kirchhoff integral mean for homogeneous unsaturated-flow links.

Warrick (1991), doi:10.1029/91WR00093; Szymkiewicz (2009),
doi:10.1029/2008WR007654. Exact steady horizontal capillary flux; for
vertical flow this integral mean is a consistency alternative, not an exact
gravity-inclusive Darcian integral. Spatial convergence must be demonstrated.
"""
import numpy as np


class IntegralMobility:
    def __init__(self, material):
        self.material=material
        self.smooth=material._smooth()
        # Subdivide each retention interval before integrating. Endpoints of
        # the constitutive interpolants are retained; no K parameter is fitted.
        head=material.psi_tab
        self.nodes=np.r_[np.concatenate([np.linspace(lo,hi,9)[:-1] for lo,hi in zip(head[:-1],head[1:])]),head[-1]]
        self.x,self.w=np.polynomial.legendre.leggauss(8)
        left=self.nodes[:-1];width=np.diff(self.nodes)
        values=self.K(left[:,None]+width[:,None]*(self.x[None,:]+1.)/2.)
        self.prefix=np.r_[0.,np.cumsum(width*np.sum(values*self.w,axis=-1)/2.)]

    def K(self,head):
        return self.material.K_of(self.material.theta_of(head))

    def primitive(self,head):
        u=np.asarray(head,float);flat=u.ravel()
        if np.any((flat<self.nodes[0])|(flat>self.nodes[-1])):raise ValueError('Integral mobility head outside material support')
        index=np.clip(np.searchsorted(self.nodes,flat,side='right')-1,0,len(self.nodes)-2)
        left=self.nodes[index];width=flat-left
        values=self.K(left[:,None]+width[:,None]*(self.x[None,:]+1.)/2.)
        return (self.prefix[index]+width*np.sum(values*self.w,axis=-1)/2.).reshape(u.shape)

    def mean(self,head_a,head_b):
        """Return K_int, dK_int/dhead_a, dK_int/dhead_b."""
        a,b=np.broadcast_arrays(np.asarray(head_a,float),np.asarray(head_b,float));delta=b-a
        ka,kb=self.K(a),self.K(b)
        close=np.abs(delta)<1e-5*np.maximum.reduce([np.abs(a),np.abs(b),np.ones_like(a)])
        safe=np.where(close,1.,delta)
        mean=(self.primitive(b)-self.primitive(a))/safe
        da=(mean-ka)/safe;db=(kb-mean)/safe
        mean=np.where(close,(ka+kb)/2.,mean)
        if close.any():
            ma=self.material;ta=ma.theta_of(a);tb=ma.theta_of(b)
            da=np.where(close,.5*ma.dK_of(ta)*ma.C_of(a),da)
            db=np.where(close,.5*ma.dK_of(tb)*ma.C_of(b),db)
        if np.any(mean<0.) or not np.isfinite(mean).all():raise ValueError('Nonphysical integral mobility')
        return mean,da,db


def integral_mean(material,head_a,head_b):
    cached=getattr(material,'_integral_mobility',None)
    if cached is None or cached.smooth is not material._smooth():
        cached=material._integral_mobility=IntegralMobility(material)
    return cached.mean(head_a,head_b)

