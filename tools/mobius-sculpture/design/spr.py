"""rigid bricks on springs: every stud joint is 4 springs (equal stiffness in pull and push); the table only pushes.
An equilibrium, so its largest pull is an upper estimate of what the studs need. python3 spr.py"""
import json,sys,time,numpy as np
from scipy.sparse import coo_matrix,diags
from pypardiso import spsolve as _ps
from scipy.sparse import csr_matrix
def spsolve(K,f):return _ps(csr_matrix(K),f)
from concurrent.futures import ProcessPoolExecutor
from lp import load,G
def solve(n,u=None,push=None,plate=False,props=(),raw=False,data=None):
    t0=time.time();B,ow=data or load(n);top=max(b[2] for b in B) if u is None else u
    m=sum(b[2]<=top for b in B);D=np.array(B[:m]);c=np.c_[D[:,0]+D[:,3]/2,D[:,1]+D[:,4]/2]
    a,q,X=[],[],[]
    for (x,y,z),b in ow.items():
        if z>top:continue
        k=-1 if z==0 else ow.get((x,y,z-1))
        if k is not None:a.append(b);q.append(k);X.append((x,y))
    np_=0
    for cells,k in props:
        for x,y in cells:
            if k<=top and (x,y,k) in ow:a.append(ow[x,y,k]);q.append(-2);X.append((x,y));np_+=1
    a=np.array(a);q=np.array(q);X=np.array(X,float);N=len(a)
    P=np.concatenate([X+[i,j] for i in(.2,.8) for j in(.2,.8)]);A=np.tile(a,4);Q=np.tile(q,4);r=np.arange(4*N)
    def rows(b,s):
        k=b>=0;d=P[k]-c[b[k]];return r[k],b[k],s*np.ones(k.sum()),s*d[:,0],s*d[:,1]
    I=[];J=[];W=[]
    for b,s in((A,1.),(Q,-1.)):
        i,bb,o,dx,dy=rows(b,s);I+=[i,i,i];J+=[3*bb,3*bb+1,3*bb+2];W+=[o,dx,dy]
    E=coo_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(J))),shape=(4*N,3*m)).tocsr()
    f=np.zeros(3*m);f[::3]=D[:,3]*D[:,4]*G
    if push:
        k,F,(x,y)=push;f[3*k:3*k+3]+=[F,F*(x-c[k,0]),F*(y-c[k,1])]
    one=(Q==-2)|((Q==-1)&(not plate));on=np.ones(4*N,bool)
    for it in range(25):
        K=(E.T@diags(on*1.)@E+diags(np.full(3*m,1e-7))).tocsc();x=spsolve(K,f);t=(E@x)      # x: downward; t>0 = pressed
        new=~one|(t>1e-7)
        if (new==on).all():break
        on=new
    T=-(t*on).reshape(4,N).sum(0);T[q<0]=0 if not plate else T[q<0]
    if raw:return T,a,B
    i=T.argsort()[::-1][:3];s=np.sort(T)[::-1]
    return n,u,push,'pull max %.2f N, 5th %.2f, 50th %.2f'%(s[0],s[4],s[49]),'at',[(int(X[j,0]),int(X[j,1]),B[a[j]][2]) for j in i],'sink %.1f'%x[::3].max(),'%ds'%(time.time()-t0),float(s[0])
def tip(n,u):
    """the block at the top layer u farthest from the support hull"""
    from scipy.spatial import ConvexHull
    B,ow=load(n);p=np.array([(b[0]+i,b[1]+j) for b in B if b[2]==0 for i in(0,b[3]) for j in(0,b[4])]);H=ConvexHull(p)
    best=max((max(H.equations[:,:2]@[b[0]+b[3]/2,b[1]+b[4]/2]+H.equations[:,2]),k) for k,b in enumerate(B) if b[2]==u);k=best[1];return k,(B[k][0]+B[k][3]/2,B[k][1]+B[k][4]/2)
def job(a):
    n,u,F=a
    k,xy=tip(n,u) if u is not None else (None,None);return solve(n,u,(k,F,xy) if F else None)
if __name__=='__main__':
    J=[(n,None,0) for n in('c6','a8','b8')]+[(n,u,F) for n in('c6','b8') for u in((12,17,22,30) if n=='c6' else (16,22,30,40)) for F in(0,10)]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job,J):print(*r[:-1],flush=True)
