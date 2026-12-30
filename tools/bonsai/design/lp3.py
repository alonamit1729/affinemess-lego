import json,sys,numpy as np
from collections import Counter
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
"""least possible worst stud pull (N) in the finished tree under its own weight; optional extra downward push at a leaf cluster"""
D=json.load(open(sys.argv[1]));B=D['parts'];E=D['E'];H=.4
def grams(p):
    n=len(p['cells'])
    return {'box':(.15 if p['H']==1 else .30)*n,'tile':.14*n,'oval':.14*n,'2423':.8,'slope':.2,'round':.12,'clip':.2}[p['t']]
W=[grams(p)*9.81e-3 for p in B];cg=[np.mean([(c[0]+.5,c[1]+.5) for c in p['cells']],0) for p in B]
DV=[(1,0),(0,1),(-1,0),(0,-1)]
for i,p in enumerate(B):   # hinged leaf: its weight acts out on the arm
    if p['t']=='clip':
        f=p['leaf'];wl=(.35+.14*f['L']*f['wd'])*9.81e-3;d=DV[p['d']];u=1+(10+10*f['L'])/20*np.cos(np.radians(f['ang']))
        g2=cg[i]+np.array(d)*u;cg[i]=(cg[i]*W[i]+g2*wl)/(W[i]+wl);W[i]+=wl
tot=sum(W)
def solve(extra=None,upto=999):
    ids=[i for i,p in enumerate(B) if p['z']<=upto];ix={i:k for k,i in enumerate(ids)}
    I=[];J=[];V=[];nv=1;tens=[];keys=[];rhs=np.zeros(3*len(ids))
    def F(b,x,y,v,s):k=3*ix[b];I.extend((k,k+1,k+2));J.extend((v,)*3);V.extend((s,s*x,s*y))
    for i in ids:
        w=W[i];rhs[3*ix[i]:3*ix[i]+3]=[w,w*cg[i][0],w*cg[i][1]]
        if extra and i==extra[0]:rhs[3*ix[i]:3*ix[i]+3]+=np.array([1,*cg[i]])*extra[1]
    def con(lo,hi,x,y):
        nonlocal nv
        for dx in(.1,.9):
            for dy in(.1,.9):
                F(hi,x+dx,y+dy,nv,1)
                if lo is not None:F(lo,x+dx,y+dy,nv,-1)
                nv+=1
        if lo is not None:
            F(hi,x+.5,y+.5,nv,-1);F(lo,x+.5,y+.5,nv,1);tens.append(nv);keys.append((x,y,B[hi]['z']));nv+=1
    for a,b,x,y,z in E:
        if a in ix and b in ix:con(a,b,x,y)
    for i in ids:
        if B[i]['z']==0:
            c=np.array(B[i]['cells']);
            for x,y in {(c[:,0].min(),c[:,1].min()),(c[:,0].max(),c[:,1].max()),(c[:,0].min(),c[:,1].max()),(c[:,0].max(),c[:,1].min())}:con(None,i,x,y)
    A=coo_matrix((V,(I,J)),shape=(3*len(ids),nv)).tocsr();n=len(tens)
    U=coo_matrix((np.r_[np.ones(n),-np.ones(n)],(np.r_[np.arange(n),np.arange(n)],np.r_[tens,np.zeros(n)])),shape=(n,nv)).tocsr()
    c=np.zeros(nv);c[0]=1;s=linprog(c,A_ub=U,b_ub=np.zeros(n),A_eq=A,b_eq=rhs,method='highs-ipm',options=dict(time_limit=50))
    if s.x is None:return s.status,None
    mu=-s.ineqlin.marginals;t=s.x[tens];o=np.argsort(-mu)[:6];return s.status,round(float(s.x[0]),2),[(keys[k],round(float(mu[k]),2)) for k in o]
c=sum(w*g for w,g in zip(W,cg))/tot;print(sys.argv[1],'parts',len(B),'weight g',round(tot/9.81e-3),'centre of gravity (x,y)',c.round(1))
print('own weight',solve(),flush=True)
if len(sys.argv)>2:
    far=max((i for i,p in enumerate(B) if p['t'] in('oval','clip') and p['c']!='#F2CD37'),key=lambda i:cg[i][0]);print('1 N (100 g) on outermost right leaf',solve((far,1.0)))
