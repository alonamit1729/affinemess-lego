"""determinant and Alexander values of the centreline knot, from a projection"""
import json,numpy as np
from knot import *
def det(C,t):
    n=len(C);rng=np.random.default_rng(1);Q,_=np.linalg.qr(rng.normal(size=(3,3)));P=C@Q
    a=P;b=np.roll(P,-1,0);cr=[]
    for i in range(n):
        d1=b[i]-a[i];j=np.arange(i+2,n if i else n-1)
        if len(j)==0:continue
        d2=b[j]-a[j];w=a[j]-a[i];den=d1[0]*d2[:,1]-d1[1]*d2[:,0]
        s=(w[:,0]*d2[:,1]-w[:,1]*d2[:,0])/den;u=(w[:,0]*d1[1]-w[:,1]*d1[0])/den
        for k in np.where((s>=0)&(s<1)&(u>=0)&(u<1))[0]:
            z1=a[i,2]+s[k]*d1[2];z2=a[j[k],2]+u[k]*d2[k,2]
            o,un=((i+s[k]),(j[k]+u[k]));over1=z1>z2;sg=np.sign(den[k])*(1 if over1 else -1)
            cr.append((o,un,sg) if over1 else (un,o,sg))
    un=np.sort([c[1] for c in cr]);m=len(un);arc=lambda x:np.searchsorted(un,x)%m
    M=np.zeros((m,m),complex)
    for r,(o,uu,sg) in enumerate(cr):
        i=np.searchsorted(un,uu);k=i;l=(i+1)%m;q=arc(o)
        M[r,q]+=1-t
        if sg>0:M[r,k]+=t;M[r,l]+=-1
        else:M[r,k]+=-1;M[r,l]+=t
    return m,abs(np.linalg.det(M[:-1,:-1]))
C=curve(json.load(open('P.json')),900)[1]
print('crossings in random projection, |Alexander(-1)|:',det(C,-1+0j))
for t in (np.exp(.7j),np.exp(2j)):
    # 8_18: -t^6+5t^5-10t^4+13t^3-10t^2+5t-1
    print(det(C,t)[1],abs(np.polyval([-1,5,-10,13,-10,5,-1],t)))
