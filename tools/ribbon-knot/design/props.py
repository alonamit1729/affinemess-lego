"""push capacity of each arm at each build height, with and without a temporary prop (4-fold symmetric LP on one quarter)"""
import json,sys,numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from scipy import ndimage as ndi
D=json.load(open('bricks.json'));B=D['B'];X=D['X'];G=.328e-3*9.81;V=np.load('V.npy');Z=V.shape[2];CAP=2.94
ow={(b[0]+i,b[1]+j,b[2]):n for n,b in enumerate(B) for i in range(b[3]) for j in range(b[4])}
def back(x,y,g):
    for _ in range(g):x,y=y,X-x
    return x,y
# leg id of every brick: connected pieces of the first 45 layers
par=list(range(len(B)))
def f(a):
    while par[a]!=a:par[a]=par[par[a]];a=par[a]
    return a
for (x,y,z),b in ow.items():
    if 0<z<=44 and (x,y,z-1) in ow:par[f(b)]=f(ow[x,y,z-1])
legs=sorted({f(i) for i,b in enumerate(B) if b[2]==0});leg0=legs[0]
def tips(u):
    """the two arms of leg 0 at top layer u: outermost brick of each"""
    L,n=ndi.label(V[:,:,u]);out={}
    ft=np.array([(b[0]+b[3]/2,b[1]+b[4]/2) for i,b in enumerate(B) if b[2]==0 and f(i)==leg0]).mean(0)
    for i,b in enumerate(B):
        if b[2]==u and f(i)==leg0:
            r=L[b[0],b[1]];d=np.hypot(b[0]+b[3]/2-ft[0],b[1]+b[4]/2-ft[1])
            if b[3]*b[4]>=2 and d>out.get(r,(-1,0))[0]:out[r]=(d,i)
    return [v[1] for _,v in sorted(out.items(),key=lambda t:ang(B[t[1][1]],ft))]
def ang(b,ft):
    """which side of the foot (tangential direction)"""
    c=np.array([b[0]+b[3]/2,b[1]+b[4]/2]);r=ft-X/2;t=np.array([-r[1],r[0]]);return float((c-ft)@t)
def lp(u,push=None,props=()):
    """props: list of (cells, k): cells of leg-0 frame resting on a prop whose top is the underside of layer k"""
    reps=[k for k in range(len(B)//4) if B[4*k][2]<=u];ix={k:i for i,k in enumerate(reps)};m=len(reps)
    I=[];J=[];W=[];nv=0;ub=[];rhs=np.zeros(3*m)
    def F(b,x,y,v,s):
        x,y=back(x,y,b%4);k=ix[b//4];I.extend([3*k,3*k+1,3*k+2]);J.extend([v]*3);W.extend([s,s*x,s*y])
    for k in reps:
        x,y,z,w,h,_=B[4*k];wt=w*h*G;i=ix[k];rhs[3*i:3*i+3]=[wt,wt*(x+w/2),wt*(y+h/2)]
        for a in range(w):
            for c in range(h):
                q=ow.get((x+a,y+c,z-1))
                if z>0 and q is None:continue
                for dx in(.1,.9):
                    for dy in(.1,.9):
                        F(4*k,x+a+dx,y+c+dy,nv,1)
                        if z:F(q,x+a+dx,y+c+dy,nv,-1)
                        nv+=1;ub.append(None)
                F(4*k,x+a+.5,y+c+.5,nv,-1)
                if z:F(q,x+a+.5,y+c+.5,nv,1)
                nv+=1;ub.append(CAP)
    for cells,k in props:
        if k>u:continue
        for (x,y) in cells:
            if (x,y,k) in ow:F(ow[x,y,k],x+.5,y+.5,nv,1);nv+=1;ub.append(None)
    c=np.zeros(nv+(push is not None))
    if push is not None:
        b=B[push];F(push,b[0]+b[3]/2,b[1]+b[4]/2,nv,-1);ub.append(200);c[-1]=-1;nv+=1
    A=coo_matrix((W,(I,J)),shape=(3*m,nv)).tocsr()
    s=linprog(c,A_eq=A,b_eq=rhs,bounds=[(0,x) for x in ub],method='highs-ipm',options=dict(time_limit=100))
    return s.status,(None if s.x is None else round(float(s.x[-1]),1) if push is not None else 'ok')
def job(a):
    u,j=a;t=tips(u);return u,j,B[t[j]] if j<len(t) else None,lp(u,t[j]) if j<len(t) else None
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(1) as ex:
        for r in ex.map(job,[(u,j) for u in (26,38,44) for j in (0,1)]):print(*r,flush=True)
