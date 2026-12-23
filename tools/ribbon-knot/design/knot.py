"""Ribbon knots on a waisted surface of revolution. All minima on the floor. Units: studs (z too), layer=1.2 studs."""
import numpy as np, numba as nb
from scipy import ndimage as ndi
LAY=1.2; SS=3; G=0.3e-3; g=9.81; S=0.008
P0=dict(p=3,b=4,R=15,H=44,a=3.3,flare=2.5,w0=7,w1=4,th=4,cut=2.5,tw=0.0,tilt=0.0,zp=0.0,lean=0.0,topf=None)
def curve(P,n=6000):
    t=np.linspace(0,2*np.pi,n,endpoint=False);p,b=P['p'],P['b']
    c=-np.cos(b*t)                       # -1 floor, +1 top
    u=b*t+P['zp']*np.sin(2*b*t)         # sharpen/round loops
    c=-np.cos(u)
    fl=P['flare']+(((P['topf'] if P['topf'] is not None else P['flare'])-P['flare'])*(c>0))
    r=P['R']+fl*c*c+P['a']*np.sin((p-1)*b*t)
    th=p*t+P['lean']*np.sin(2*b*t)
    C=np.stack([r*np.cos(th),r*np.sin(th),P['H']*(c+1)/2],1)
    return t,C,c,th
def frame(P,n=6000):
    t,C,c,th=curve(P,n)
    T=np.roll(C,-1,0)-np.roll(C,1,0);T/=np.linalg.norm(T,axis=1)[:,None]
    e=np.stack([np.cos(th),np.sin(th),0*th],1)
    N=e-(e*T).sum(1)[:,None]*T;N/=np.linalg.norm(N,axis=1)[:,None]
    B=np.cross(T,N)
    b=P['b']; ph=P['tw']*np.sin(b*t)+P['tilt']*c*np.abs(c)
    # tilt: at loops B is vertical-ish; rotate so faces open up/out
    N2=np.cos(ph)[:,None]*N+np.sin(ph)[:,None]*B;B2=np.cross(T,N2)
    w=P['w0']+P['w1']*np.abs(c)**3
    return t,C,T,N2,B2,w
def surf(P,n=1200,m=16):
    """rounded-rect cross-section mesh"""
    t,C,T,N,B,w=frame(P,n)
    k=np.linspace(0,2*np.pi,m*2,endpoint=False);e=0.35
    x=np.sign(np.cos(k))*np.abs(np.cos(k))**e;y=np.sign(np.sin(k))*np.abs(np.sin(k))**e
    V=C[:,None]+B[:,None]*(w[:,None]*x/2)[...,None]+N[:,None]*(P['th']*y/2)[:,None].T.reshape(1,-1,1)
    return V
@nb.njit(cache=True)
def raster(C,N,B,w,th,o,sh,SS,LAY):
    A=np.zeros(sh,np.bool_)
    for i in range(len(C)):
        nw=int(w[i]/0.2)+1;nt=int(th/0.2)+1
        for a in range(nw+1):
            s=(a/nw-.5)*w[i]
            for q in range(nt+1):
                d=(q/nt-.5)*th
                x=(C[i,0]+B[i,0]*s+N[i,0]*d-o[0])*SS;y=(C[i,1]+B[i,1]*s+N[i,1]*d-o[1])*SS;z=(C[i,2]+B[i,2]*s+N[i,2]*d-o[2])*SS/LAY
                if x>=0 and y>=0 and z>=0 and x<sh[0] and y<sh[1] and z<sh[2]:A[int(x),int(y),int(z)]=True
    return A
def vox(P,n=None):
    t,C,T,N,B,w=frame(P,6000)
    ext=np.abs(C[:,:2]).max()+w.max()/2+P['th']; h=int(np.ceil(ext/2)*2)
    corner=(np.abs(B[:,2])*w/2+np.abs(N[:,2])*P['th']/2)
    zlo=(C[:,2]-corner).min()+P['cut']; zhi=(C[:,2]+corner).max()
    nz=int(np.ceil((zhi-zlo)/LAY))+1
    A=raster(C,N,B,w,P['th'],np.array([-h,-h,zlo]),(2*h*SS,2*h*SS,nz*SS),SS,LAY)
    V=A.reshape(2*h,SS,2*h,SS,nz,SS).mean((1,3,5))>0.5
    k=np.where(V.any((0,1)))[0]
    return V[:,:,:k.max()+1],h
ST6=ndi.generate_binary_structure(3,1);ST4=ndi.generate_binary_structure(2,1)
def analyse(V,verbose=False):
    X,Y,Z=V.shape
    lab=np.zeros(V.shape,int);sl=[]     # slices
    for z in range(Z):
        L,n=ndi.label(V[:,:,z],ST4)
        for i in range(1,n+1):
            m=L==i;lab[:,:,z][m]=len(sl)+1;x,y=np.nonzero(m);sl.append((z,len(x),x.mean()+.5,y.mean()+.5,x,y))
    below={i:set() for i in range(len(sl))}
    for z in range(1,Z):
        q=(lab[:,:,z]>0)&(lab[:,:,z-1]>0)
        for a,b in set(zip(lab[:,:,z][q],lab[:,:,z-1][q])):below[a-1].add(b-1)
    islands=[(sl[i][0],sl[i][1]) for i in range(len(sl)) if sl[i][0]>0 and not below[i]]
    # reach: cells further than r from anything below, chebyshev
    reach=0;nov=0
    for z in range(1,Z):
        if not V[:,:,z].any():continue
        d=ndi.distance_transform_cdt(~V[:,:,z-1],'chessboard') if V[:,:,z-1].any() else np.full((X,Y),99)
        dd=d[V[:,:,z]].max();reach=max(reach,dd)
    # balance of each partial component: margin of CoM inside foot hull
    from scipy.spatial import ConvexHull
    marg=[];ncomp=[];worst=(9e9,0)
    for h in range(Z):
        L,n=ndi.label(V[:,:,:h+1],ST6);ncomp.append(n);mm=9e9
        for i in range(1,n+1):
            m=L==i;fx,fy=np.nonzero(m[:,:,0])
            if len(fx)==0:mm=-99;continue
            xs,ys,_=np.nonzero(m);c=np.array([xs.mean()+.5,ys.mean()+.5])
            pts=np.concatenate([np.stack([fx+i1,fy+j1],1) for i1 in(0,1) for j1 in(0,1)])
            H=ConvexHull(pts);mm=min(mm,-(H.equations[:,:2]@c+H.equations[:,2]).max())
        marg.append(mm)
    # bending tension at each slice, for a state h just before merge at top: loads above through single slice
    above={i:[] for i in range(len(sl))}
    for i,bs in below.items():
        for b in bs:above[b].append(i)
    ten=[]
    for h in range(4,Z):
        # propagate forest upward (only slices<=h); accumulate mass, moments
        acc={}
        ok={}
        for i in range(len(sl)-1,-1,-1):
            z,n,cx,cy,x,y=sl[i]
            if z>h:continue
            M=np.array([n,n*cx,n*cy],float);good=True
            for a in above[i]:
                if sl[a][0]>h:continue
                if len([b for b in below[a]])>1 or not ok[a]:good=False
                else:
                    M+=acc[a]
                    ov=(lab[:,:,z]==i+1)&(lab[:,:,z+1]==a+1);ox,oy=np.nonzero(ov);k=len(ox);ox=ox+.5;oy=oy+.5
                    # linear pressure fit
                    W=acc[a][0]*G*g;ex=acc[a][1]/acc[a][0]-ox.mean();ey=acc[a][2]/acc[a][0]-oy.mean()
                    J=np.array([[((ox-ox.mean())**2).sum(),((ox-ox.mean())*(oy-oy.mean())).sum()],[0,((oy-oy.mean())**2).sum()]]);J[1,0]=J[0,1]
                    J+=np.eye(2)*k/12
                    q=np.linalg.solve(J,[W*ex,W*ey]);pr=W/k+q[0]*(ox-ox.mean())+q[1]*(oy-oy.mean())
                    ten.append((-pr.min(),h,z))
            acc[i]=M;ok[i]=good
    tmax=max(ten) if ten else (0,0,0)
    tops=[z for z in range(Z)]
    return dict(size=(X,Y,Z),cells=int(V.sum()),kg=V.sum()*G,islands=islands,reach=int(reach),comps=ncomp,minmargin=min(marg),marg=marg,tension=tmax,foot=int(V[:,:,0].sum()))
def brief(r):
    c=r['comps'];z1=next((i for i in range(len(c)) if c[i]!=c[0]),None)
    return f"L{r['size'][2]} cells{r['cells']} {r['kg']:.2f}kg isl{r['islands'][:3]} reach{r['reach']} comps{c[0]}->{c[-1]}@{z1} margin{r['minmargin']:.1f}@{int(np.argmin(r['marg']))} tens{r['tension'][0]:.2f}N@{r['tension'][1:]} foot{r['foot']}"
