"""finished model, one quarter with 4-fold symmetric forces; argv1=1: feet clutched to a baseplate, 0: just standing on a table"""
import json,sys,numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
D=json.load(open('bricks.json'));B=D['B'];X=D['X'];G=.328e-3*9.81;plate=int(sys.argv[1])
ow={(b[0]+i,b[1]+j,b[2]):n for n,b in enumerate(B) for i in range(b[3]) for j in range(b[4])}
def back(x,y,g):
    for _ in range(g):x,y=y,X-x
    return x,y
for n in range(0,len(B),4):   # the four bricks of an orbit are consecutive
    for g in range(4):
        b=B[n+g];cx,cy=back(b[0]+b[3]/2,b[1]+b[4]/2,g);a=B[n];assert abs(cx-a[0]-a[3]/2)+abs(cy-a[1]-a[4]/2)<1e-9 and b[5]==g
I=[];J=[];W=[];nv=1;T=[];K=[];m=len(B)//4;rhs=np.zeros(3*m)
def F(b,x,y,v,s):
    x,y=back(x,y,b%4);k=b//4;I.extend([3*k,3*k+1,3*k+2]);J.extend([v]*3);W.extend([s,s*x,s*y])
for k in range(m):
    x,y,z,w,h,_=B[4*k];wt=w*h*G;rhs[3*k:3*k+3]=[wt,wt*(x+w/2),wt*(y+h/2)]
    for a in range(w):
        for c in range(h):
            q=ow.get((x+a,y+c,z-1))
            if z>0 and q is None:continue
            for dx in(.1,.9):
                for dy in(.1,.9):
                    F(4*k,x+a+dx,y+c+dy,nv,1)
                    if z:F(q,x+a+dx,y+c+dy,nv,-1)
                    nv+=1
            if z==0 and not plate:continue
            F(4*k,x+a+.5,y+c+.5,nv,-1)
            if z:F(q,x+a+.5,y+c+.5,nv,1)
            T.append(nv);K.append((x+a,y+c,z));nv+=1
A=coo_matrix((W,(I,J)),shape=(3*m,nv)).tocsr();n=len(T);r=np.arange(n)
U=coo_matrix((np.r_[np.ones(n),-np.ones(n)],(np.r_[r,r],np.r_[T,np.zeros(n,int)])),shape=(n,nv)).tocsr()
c=np.zeros(nv);c[0]=1
s=linprog(c,A_ub=U,b_ub=np.zeros(n),A_eq=A,b_eq=rhs,method='highs-ipm',options=dict(time_limit=150))
print('plate',plate,'status',s.status,'max pull N per stud',None if s.x is None else s.x[0],None if s.x is None else K[int(np.argmax(s.x[T]))])
