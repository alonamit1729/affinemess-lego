import json,time,sys,numpy as np
from concurrent.futures import ProcessPoolExecutor
from vox import *
sys.path.insert(0,__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..','..','ribbon-knot','design'))
from brick0 import tile
S4=ndi.generate_binary_structure(2,1);S6=ndi.generate_binary_structure(3,1)
def clean(V):
    V=V.copy()
    for z in range(1,V.shape[2]):            # slices with nothing underneath, and single-cell whiskers
        L,n=ndi.label(V[:,:,z],S4)
        for i in range(1,n+1):
            m=L==i
            if not (m&V[:,:,z-1]).any():V[:,:,z]&=~m
        c=ndi.convolve(V[:,:,z].astype(int),S4.astype(int),mode='constant')-V[:,:,z]
        V[:,:,z]&=~((c<=1)&~V[:,:,z-1])
    return V
def build(V,seed=0,tl=3,old=None):
    """old=(V, tiles by layer): keep the layers whose cells did not change"""
    B=[];ow={};lay=[]
    for z in range(V.shape[2]):
        if old and (old[0][:,:,z]==V[:,:,z]).all():T=old[1][z]
        else:
            T=[];L,n=ndi.label(V[:,:,z],S4)
            for i in range(1,n+1):
                cs=[tuple(map(int,c)) for c in np.argwhere(L==i)]
                bel=None if z==0 else {c:ow[c+(z-1,)] for c in cs if c+(z-1,) in ow}
                T+=tile(cs,bel,z+seed*100,frozenset(),tl)
        lay.append(T)
        for (x,y,w,h) in T:
            B.append((x,y,z,w,h))
            for a in range(w):
                for b in range(h):ow[(x+a,y+b,z)]=len(B)-1
    return B,ow,(V.copy(),lay)
def pieces(B,ow,u=None):
    p=list(range(len(B)))
    def f(a):
        while p[a]!=a:p[a]=p[p[a]];a=p[a]
        return a
    for (x,y,z),b in ow.items():
        if u is not None and z>u:continue
        c=ow.get((x,y,z-1))
        if c is not None:p[f(b)]=f(c)
    S={}
    for i,b in enumerate(B):
        if u is None or b[2]<=u:S.setdefault(f(i),[]).append(i)
    return S
def make(s,th,core,add,cut,name,fill=1,seed=0,tl=2):
    x=np.load('shape.npy');C,W,b=fine(x);V,o=vox(C,W,b,s,thick(C,W,th,add),core,cut=cut)
    for z in range(fill-1,-1,-1):V[:,:,z]|=V[:,:,z+1]          # square foot: the lowest layers go straight down
    V=clean(V);old=None
    for it in range(30):
        B,ow,old=build(V,seed+it,tl,old);P=pieces(B,ow);big=max(map(len,P.values()))
        loose=[i for l in P.values() if len(l)<big for i in l]
        fl=[i for i,b in enumerate(B) if b[2]>0 and not any((b[0]+a,b[1]+c,b[2]-1) in ow for a in range(b[3]) for c in range(b[4]))]
        if not fl and not loose:break
        for i in set(fl) or set(loose):
            a=B[i];V[a[0]:a[0]+a[3],a[1]:a[1]+a[4],a[2]]=False
        V=clean(V)
    np.save(name+'.npy',V);json.dump(dict(B=B,s=s,th=th,add=add,cut=cut,o=list(map(float,o))),open(name+'.json','w'))
    from collections import Counter
    pp=[len(pieces(B,ow,u)) for u in range(8)]
    from spr import solve
    return name,'it',it,'bad',len(fl)+len(loose),V.shape,len(B),round(V.sum()*.328e-3,2),'margin %.1f tip %.0f'%(margin(V)[0],margin(V)[2]),pp,dict(Counter(tuple(sorted(b[3:5])) for b in B)),'FINISHED',solve(name)[3:5]
