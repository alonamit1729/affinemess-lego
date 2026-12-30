"""Refit to all five photos: full pinhole cameras, shape = Fourier centre line + half-width vector."""
import numpy as np,time
from fit import A as A0,Bb as B0,SIL as SIL0,dens,cs,Fc as _,unp as unp1,proj as proj1
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
import os
N=180;M=int(os.environ.get("HM","8"));t=np.arange(N)*2*np.pi/N;L=2*N
Fc=np.stack([np.ones(N)]+[f(k*t) for k in range(1,M+1) for f in(np.cos,np.sin)],1)
Fw=np.stack([f((k+.5)*t) for k in range(M) for f in(np.cos,np.sin)],1)
nc=Fc.shape[1]*3;nw=Fw.shape[1]*3
# (photo, points in order of increasing edge parameter, param range) ; edge: left top 0 -> back rim -> right -> front bottom -> 180 left bottom -> back bottom -> hole -> front top -> 360
K=[(0,A0,-20,215),(0,B0,165,380),
(1,dens([(330,900),(320,850),(320,800),(350,735),(400,684),(500,630),(600,603),(700,598),(850,613),(950,646),(1050,705),(1150,808),(1190,880),(1218,950),(1248,1050),(1250,1150),(1245,1200),(1218,1250),(1150,1290),(1080,1313)]),-25,170),
(1,dens([(505,950),(530,890),(570,845),(600,800),(650,758),(700,735),(750,712),(800,697),(850,680),(900,668),(935,664)]),170,280),
(1,dens([(1180,930),(1100,956),(1000,960),(900,957),(800,962),(700,974),(600,980),(500,981),(450,976),(400,960)]),240,372),
(2,dens([(400,1166),(350,1150),(305,1100),(302,1050),(312,1000),(335,930),(370,900-15),(400,862),(450,821),(500,789),(550,766),(600,753),(650,748),(700,751),(750,762),(800,782),(850,810),(900,855),(950,938),(973,1000),(981,1050),(983,1100),(981,1150),(975,1200),(967,1250)]),-25,165),
(2,dens([(403,1150),(415,1110),(440,1050),(470,1000),(515,950),(560,922),(600,910),(650,912),(700,950),(722,1000),(722,1030),(715,1070),(700,1100)]),170,310),
(2,dens([(640,1076),(600,1101),(550,1132),(500,1152),(450,1165),(400,1166)]),270,375),
(2,dens([(900,1395),(850,1435),(800,1457),(750,1470),(700,1478),(650,1479),(600,1475),(550,1465),(500,1450),(450,1425)]),110,215),
(3,dens([(600,695),(650,690),(700,685),(750,687),(800,700),(847,728),(861,750),(868,800),(854,850),(824,900),(785,950),(742,1000),(698,1050),(651,1100),(608,1150),(562,1200),(523,1250),(486,1300),(437,1350),(410,1368),(375,1350),(358,1310)]),-30,165),
(3,dens([(665,1050),(646,1000),(624,950),(600,900),(577,850),(564,800),(556,750),(568,715),(600,695)]),260,375),
(3,dens([(660,985),(700,984),(738,992)]),165,240),
(4,dens([(1112,983),(1060,985),(1000,977),(950,970),(900,959),(850,951),(800,945),(750,938),(690,931)]),-15,90),
(4,dens([(960,970),(1000,960),(1050,959),(1100,975),(1115,983)]),300,375),
(4,dens([(1040,1325),(1000,1334),(950,1337),(900,1333),(850,1327),(800,1321),(750,1312),(700,1303),(650,1293),(600,1287),(550,1282),(500,1279),(450,1284),(415,1294),(406,1310),(420,1333),(450,1348),(500,1356),(550,1355),(600,1348),(650,1328),(680,1307)]),165,330)]
SL=[(0,0,-1,SIL0),(4,0,1,[(1118,1000),(1120,1050),(1112,1100),(1100,1200),(1075,1280)]),(4,0,-1,[(470,1000),(440,1100),(410,1200),(395,1270)]),
(3,0,-1,[(500,800),(400,985),(350,1100),(333,1180)]),(3,0,1,[(950,900),(1000,1050),(1040,1150),(1048,1220),(1030,1300)]),(1,0,-1,[(350,975),(450,1125),(520,1240)]),(1,0,1,[(1240,750),(1285,850),(1290,950)]),(1,1,-1,[(1000,600),(1100,632),(1200,690)]),(1,1,1,[(620,1325),(700,1360),(800,1368),(900,1360),(1000,1342)]),(3,1,1,[(500,1420),(600,1440),(700,1457),(850,1476),(950,1448)]),(2,0,-1,[(290,1100),(310,1210),(350,1300)]),(2,0,1,[(970,1240),(950,1320)]),(4,1,-1,[(550,940),(600,932),(650,930)])]
SL=[(k,a,s,np.array(p,float)) for k,a,s,p in SL]
def cs(E,Q,lo,hi,mu=.25):
    """order-keeping match; also penalises stretching (model arc length between matches vs traced arc length)"""
    S=E[lo:hi];n,m=len(Q),len(S);d=((Q[:,None]-S[None])**2).sum(-1);al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S,axis=0),axis=1))]
    c=d[0].copy();bk=np.zeros((n,m),int);J=36
    for i in range(1,n):
        g=np.linalg.norm(Q[i]-Q[i-1]);b=np.full((J,m),1e12)
        for j in range(J):b[j,j:]=c[:m-j]+mu*(al[j:]-al[:m-j]-g)**2
        bk[i]=np.arange(m)-b.argmin(0);c=b.min(0)+d[i]
    j=int(c.argmin());o=[j]
    for i in range(n-1,0,-1):j=bk[i,j];o.append(j)
    return np.array(o[::-1])+lo
# contours that run on through the left end of the top rim are one contour
def join(a,b):
    k,q1,lo,_=K[a];_,q2,_,hi=K[b];return (k,np.r_[q1,q2[1:]],lo-L,hi)
K=[join(1,0),join(4,2),K[3],join(7,5),K[6],K[8],join(10,9),K[11],join(13,12),K[14]]
K=[(k,q,lo,hi) for k,q,lo,hi in K]
def cam0(eye,tgt,f):
    eye=np.array(eye,float);z=np.array(tgt,float)-eye;z/=np.linalg.norm(z);x=np.cross(z,[0,0,1]);x/=np.linalg.norm(x);y=np.cross(z,x)
    R=np.stack([x,y,z]);return np.r_[Ro.from_matrix(R).as_rotvec(),-R@eye]
def pr(P,c,f):
    Q=P@Ro.from_rotvec(c[:3]).as_matrix().T+c[3:6];return np.stack([756+f*Q[...,0]/Q[...,2],1008+f*Q[...,1]/Q[...,2]],-1)
def unp(x):return Fc@x[:nc].reshape(-1,3),Fw@x[nc:nc+nw].reshape(-1,3),x[nc+nw:nc+nw+30].reshape(5,6),np.exp(x[nc+nw+30:nc+nw+32])
NB=8
def bow(x):return Fw[:,:NB]@x[nc+nw+32:nc+nw+32+NB]
def nrm(C,W):
    n=np.cross(D1(C),W);return n/np.linalg.norm(n,axis=1)[:,None]
def D1(a):return (np.roll(a,-1,0)-np.roll(a,1,0))*N/4/np.pi
WC=[float(v) for v in os.environ.get("WC","5,1.5,1.5").split(",")]
U=np.linspace(-1,1,7);SCL=np.array([100,85,65,75,65.])   # rough px per unit in each photo
def res(x,I,lam,wsil,only=None):
    C,W,cam,F=unp(x);E=np.r_[C+W,C-W];r=[]
    f=[F[0]]+[F[1]]*4;p=[pr(E,cam[k],f[k]) for k in range(5)]
    for (k,Q,lo,hi),i in zip(K,I):r.append(((p[k][i%L]-Q)/SCL[k]).ravel()*(20/len(Q))**.5*.5)
    S3=C[:,None]+W[:,None]*U[None,:,None]+((bow(x)[:,None]*nrm(C,W))[:,None]*(1-U*U)[None,:,None] if len(x)>nc+nw+32 else 0);S=[pr(S3,cam[k],f[k]).reshape(-1,2) for k in range(5)]
    for k,a,s,q in SL:
        d=S[k][:,1-a][None]-q[:,1-a][:,None];v=(s*S[k][:,a][None]-d*d/8).max(1)+12;r.append(np.clip((v-s*q[:,a])/SCL[k],-1,1)*wsil)
    pc=np.r_[((cam-CAM0)[:,:3]*.02).ravel(),[(np.log(F[0])-np.log(5500))/.4*.2,(np.log(F[1])-np.log(1450))/.06*.2]]
    r.append(pc)
    if len(x)>nc+nw+32:r.append(x[nc+nw+32:]*.15)
    if only is None:
        h=2.56;dC=D1(C);sp=np.linalg.norm(dC,axis=1);T=dC/sp[:,None];dt=N**-.5
        We=np.r_[-W[-1:],W,-W[:1]];ddC=(np.roll(C,-1,0)-2*C+np.roll(C,1,0))*(N/2/np.pi)**2;ddW=(We[2:]-2*W+We[:-2])*(N/2/np.pi)**2
        dd3=(np.roll(ddC,-1,0)-np.roll(ddC,1,0))*N/4/np.pi
        r+=[(np.linalg.norm(W,axis=1)/h-1)*dt*WC[0],(W*T).sum(1)/h*dt*WC[1],(sp/sp.mean()-1)*dt*WC[2],np.minimum(E[:,2],0)*dt*15,[E[:,2].min()*3,(C[:,0].mean())*.3,C[:,1].mean()*.3-.45],(ddC*dt*lam/12).ravel(),(ddW*dt*lam/12).ravel()]
    return np.concatenate(r)
def corr(x):
    C,W,cam,F=unp(x);E=np.r_[C+W,C-W];E3=np.r_[E,E,E];o=[]
    for k,Q,lo,hi in K:o.append(cs(pr(E3,cam[k],F[0] if k==0 else F[1]),Q,lo+L,hi+L))
    return o
def report(x,I):
    C,W,cam,F=unp(x);E=np.r_[C+W,C-W]
    for (k,Q,lo,hi),i in zip(K,I):
        p=pr(E,cam[k],F[0] if k==0 else F[1]);e=np.array([np.linalg.norm(p-q,axis=1).min() for q in Q]);print(k,'mean %.1f max %.1f px'%(e.mean(),e.max()),'range',i.min()-L,i.max()-L)
    print('f',F,'eyes',[np.round(-Ro.from_rotvec(c[:3]).as_matrix().T@c[3:],1).tolist() for c in cam])
xo=np.load('x.npy')
C1,W1,cm=unp1(xo)
c0=np.array([.3,1.4,2.6])
CAM0=np.stack([cam0([0,-54,13.5],[.5,0,3.2],5500),cam0([.6,-6.5,19],[.5,2.5,1],1450),cam0([-17,-2,13.5],[4,1.,3.6],1450),cam0([17,-1.5,16],[-2,1,2],1450),cam0([3,22,7],[-.5,0,3],1450)])
if __name__=='__main__':
    t0=time.time()
    x=np.r_[np.linalg.lstsq(Fc,C1,rcond=None)[0].ravel(),np.linalg.lstsq(Fw,W1,rcond=None)[0].ravel(),CAM0.ravel(),np.log([5500,1450])]
    I=corr(x);report(x,I)
    n0=nc+nw
    for it in range(12):                                         # cameras only
        g=lambda c:res(np.r_[x[:n0],c],I,1,0,1)
        r=least_squares(g,x[n0:],max_nfev=8,loss='soft_l1',x_scale=np.r_[np.tile([.05,.05,.05,1,1,1],5),.1,.1]);x=np.r_[x[:n0],r.x];I=corr(x)
    print('cameras',r.cost,time.time()-t0);report(x,I);np.save('x5c.npy',x)
