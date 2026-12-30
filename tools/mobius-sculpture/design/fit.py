import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import CubicSpline
A=[(215,857),(300,798),(400,748),(500,698),(600,660),(700,640),(800,638),(900,650),(1000,688),(1100,748),(1170,820),(1220,900),(1240,980),(1243,1030),(1230,1100),(1200,1170),(1150,1240),(1100,1290),(1050,1320),(1000,1333),(900,1345),(800,1355),(700,1362),(600,1370),(500,1367),(400,1358),(335,1342)]
Bb=[(730,1042),(800,1018),(900,998),(950,997),(1000,1000),(1050,1018),(1100,1055),(1135,1115),(1135,1160),(1115,1205),(1070,1235),(1020,1247),(950,1240),(900,1215),(850,1170),(800,1120),(730,1045),(680,990),(640,950),(600,920),(550,897),(480,880),(400,868),(300,867),(225,868)]
def dens(p,s=20):
    p=np.array(p,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];c=CubicSpline(d,p);return c(np.linspace(0,d[-1],int(d[-1]/s)))
A=dens(A);Bb=dens(Bb)
KC=np.array([(-4.6,.6,2.6),(-1.5,2.2,4.6),(2,1.5,5),(4.9,1,2.8),(3.1,0,.3),(0,-1.2,1.6),(-3,-1.2,2.4)])
KW=np.array([(-.4,0,2.4),(0,-.3,2.2),(.2,-1.2,1.7),(.4,-2.3,.3),(0,-2.3,0),(0,-.9,-1.8),(.1,-.1,-2.4)])
n=len(KC);tk=np.arange(n)*2*np.pi/n
N=180;t=np.arange(N)*2*np.pi/N
M=6
Fc=np.c_[[np.ones(N)]+[f(k*t) for k in range(1,M+1) for f in(np.cos,np.sin)]].T if 0 else np.stack([np.ones(N)]+[f(k*t) for k in range(1,M+1) for f in(np.cos,np.sin)],1)
Fw=np.stack([f((k+.5)*t) for k in range(M) for f in(np.cos,np.sin)],1)
c0=CubicSpline(np.r_[tk,2*np.pi],np.r_[KC,KC[:1]],bc_type='periodic')(t)
w0=CubicSpline(np.r_[tk,tk+2*np.pi,4*np.pi],np.r_[KW,-KW,KW[:1]],bc_type='periodic')(t)
x0=np.r_[np.linalg.lstsq(Fc,c0,rcond=None)[0].ravel(),np.linalg.lstsq(Fw,w0,rcond=None)[0].ravel(),[np.radians(11),0,55.,2.3,0,0]]
nc=Fc.shape[1]*3;nw=Fw.shape[1]*3
def unp(x):return Fc@x[:nc].reshape(-1,3),Fw@x[nc:nc+nw].reshape(-1,3),x[nc+nw:]
def proj(P,cam):
    el,roll,D,_,u0,v0=cam;ce,se=np.cos(el),np.sin(el)
    P=P-np.array([0,0,3.])
    up=P[...,2]*ce+P[...,1]*se;dep=D+P[...,1]*ce-P[...,2]*se;s=D/dep
    a=P[...,0]*s;b=up*s;c,r=np.cos(roll),np.sin(roll)
    return np.stack([700+100*(a*c-b*r+u0),1050-100*(b*c+a*r+v0)],-1)
def cs(E,Q,lo,hi):
    """order-aware correspondence by DP"""
    S=E[lo:hi];d=((Q[:,None]-S[None])**2).sum(-1);c=d.copy();n,m=d.shape;bk=np.zeros((n,m),int)
    for i in range(1,n):
        r=np.minimum.accumulate(c[i-1]);j=np.where(c[i-1]<=r,np.arange(m),0);bk[i]=np.maximum.accumulate(j);c[i]+=r
    j=int(c[-1].argmin());o=[j]
    for i in range(n-1,0,-1):j=bk[i,j];o.append(j)
    return np.array(o[::-1])+lo
SIL=np.array([(200,870),(205,950),(222,1050),(245,1150),(280,1250),(305,1310)],float)
def D1(a):return (np.roll(a,-1,0)-np.roll(a,1,0))*N/4/np.pi
def res(x,ia,ib,lam):
    C,W,cam=unp(x);E=np.r_[C+W,C-W];p=proj(E,cam);p2=np.r_[p,p]
    h=cam[3]
    dC=D1(C);sp=np.linalg.norm(dC,axis=1);T=dC/sp[:,None]
    We=np.r_[W[-1:]*-1,W,-W[:1]];dW=(We[2:]-We[:-2])*N/4/np.pi
    ddC=(np.roll(C,-1,0)-2*C+np.roll(C,1,0))*(N/2/np.pi)**2;ddW=(We[2:]-2*W+We[:-2])*(N/2/np.pi)**2
    dt=1/np.sqrt(N)
    u=np.linspace(-1,1,7)
    S=proj(C[:,None]+W[:,None]*u[None,:,None],cam).reshape(-1,2)
    sil=[]
    for q in SIL:
        k=np.abs(S[:,1]-q[1])<14;sil.append((S[k,0].min()-q[0])/100 if k.any() else 1)
    zmin=np.minimum(E[:,2],0)
    dev=(np.cross(T,W)*dW).sum(1)/h/h
    # bottom resting: front-bottom edge lies on table
    base=E[ia[-26:],2]
    return np.r_[(p2[ia]-A).ravel()/100*1.,(p2[ib]-Bb).ravel()/100,np.array(sil)*1.5,
      (np.linalg.norm(W,axis=1)/h-1)*dt*6,(W*T).sum(1)/h*dt*2.5,(sp/sp.mean()-1)*dt*1,
      zmin*3*dt*6,base*.5/np.sqrt(26)*3,dev*dt*lam*3,(ddC*dt*lam/12).ravel(),(ddW*dt*lam/12).ravel(),
      [(cam[0]-np.radians(11))/np.radians(2.5),cam[1]/np.radians(1.5),(cam[2]-55)/8,cam[4]/3,cam[5]/3]]
def run(lam=1.,it=14,x=None):
    x=x0.copy() if x is None else x
    for k in range(it):
        C,W,cam=unp(x);p=proj(np.r_[C+W,C-W],cam);p2=np.r_[p,p]
        ia=cs(p2,A,0,N+40);ib=cs(p2,Bb,N-10,2*N+15)
        r=least_squares(res,x,args=(ia,ib,lam),max_nfev=6);x=r.x
    e1=np.linalg.norm(p2[ia]-A,axis=1);e2=np.linalg.norm(p2[ib]-Bb,axis=1)
    print('lam',lam,'cost',r.cost,'px err',e1.mean(),e1.max(),e2.mean(),e2.max(),'cam',np.degrees(cam[:2]),cam[2:],flush=True)
    return x
if __name__=='__main__':
    x=None
    for lam in(1.,.5,.25):x=run(lam,10,x)
    np.save('x.npy',x)
    C,W,cam=unp(x);print('extent',(np.r_[C+W,C-W]).min(0),(np.r_[C+W,C-W]).max(0));print('width',2*np.linalg.norm(W,axis=1).min(),2*np.linalg.norm(W,axis=1).max())
    from PIL import Image,ImageDraw
    im=Image.open('ph.png');d=ImageDraw.Draw(im);p=proj(np.r_[C+W,C-W],cam);p=[tuple(q) for q in p]
    d.line(p+p[:1],fill=(255,0,60),width=4)
    for i in range(0,N,6):d.line([p[i],p[i+N]],fill=(0,160,255),width=1)
    im.crop((150,580,1300,1420)).save('ov.png')
