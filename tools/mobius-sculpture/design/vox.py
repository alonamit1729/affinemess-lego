import numpy as np
from fit5 import nc,nw,M,NB,np
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull
LAY=1.2
def fine(x,n=3000):
    """centre line C, half-width W, bow b of the band at n points"""
    k=np.arange(n)*2*np.pi/n
    fc=np.stack([np.ones(n)]+[f(j*k) for j in range(1,M+1) for f in(np.cos,np.sin)],1)
    fw=np.stack([f((j+.5)*k) for j in range(M) for f in(np.cos,np.sin)],1)
    return fc@x[:nc].reshape(-1,3),fw@x[nc:nc+nw].reshape(-1,3),fw[:,:NB]@x[nc+nw+32:]
def vox(C,W,b,s,th,core=0.,cut=1.0,SS=3,smooth=2):
    """C,W in fit units; s studs/unit; th studs"""
    C=C*s;W=W*s;b=b*s;n=len(C)
    We=np.r_[-W[-1:],W,-W[:1]];Ce=np.r_[C[-1:],C,C[:1]]
    dC=(Ce[2:]-Ce[:-2])/2;dW=(We[2:]-We[:-2])/2
    h=np.linalg.norm(W,axis=1).mean()
    u=np.linspace(-1,1,int(2*h/.25)+1);th=np.broadcast_to(th,n);q=np.linspace(-.5,.5,int((th.max()+core)/.25)+1)
    nn=np.cross(dC,W);nn/=np.linalg.norm(nn,axis=1)[:,None]
    P=C[:,None]+W[:,None]*u[None,:,None]+(b[:,None]*nn)[:,None]*(1-u*u)[None,:,None]
    T=np.concatenate([P[1:],P[:1,::-1]])-np.concatenate([P[-1:,::-1],P[:-1]]);Q=np.gradient(P,axis=1)
    N=np.cross(T,Q);N/=np.linalg.norm(N,axis=2)[...,None]+1e-9
    X=(P[:,:,None]+N[:,:,None]*(q*(th[:,None,None]+core*(1-u*u)[None,:,None]))[...,None]).reshape(-1,3)
    lo=X.min(0);lo[2]+=cut;o=np.floor(lo)-1;o[2]=lo[2]
    hi=X.max(0);sh=np.ceil((hi-o)/[1,1,LAY]).astype(int)+1
    I=np.floor((X-o)*SS/[1,1,LAY]).astype(int);I=I[I[:,2]>=0]
    A=np.zeros(sh*SS,bool);A[tuple(I.T)]=True
    A=ndi.binary_closing(A,iterations=1)
    if smooth:A=ndi.gaussian_filter(A.astype(np.float32),smooth)>.5
    V=A.reshape(sh[0],SS,sh[1],SS,sh[2],SS).mean((1,3,5))>.5
    V=V[:,:,:np.where(V.any((0,1)))[0].max()+1]
    return V,o
def margin(V,foot=None):
    xs,ys,zs=np.nonzero(V);c=np.array([xs.mean()+.5,ys.mean()+.5,(zs.mean()+.5)*LAY])
    fx,fy=np.nonzero(V[:,:,0]);p=np.concatenate([np.stack([fx+i,fy+j],1) for i in(0,1) for j in(0,1)])
    H=ConvexHull(p);d=-(H.equations[:,:2]@c[:2]+H.equations[:,2]);return d.min(),c,np.degrees(np.arctan(d.min()/c[2]))
def thick(C,W,th,add):
    """extra thickness where the band lies flat on the table"""
    f=np.clip(1-np.abs(W[:,2])/np.linalg.norm(W,axis=1)/.75,0,1)*np.clip(1-(C[:,2]-.3)/2.2,0,1);f=np.minimum(1,1.5*f)
    return th+add*f
