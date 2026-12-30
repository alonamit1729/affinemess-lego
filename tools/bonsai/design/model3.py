"""Bonsai after Alon's ficus photos. Units: x (photo right), y (away from viewer) in studs; z in plates (3.2 mm = 0.4 stud)."""
import numpy as np,json,sys,random
from collections import Counter,defaultdict
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline
from scipy.optimize import milp,LinearConstraint,Bounds
from scipy.sparse import csr_matrix
S0=int(sys.argv[1]) if len(sys.argv)>1 else 1
rng=random.Random(S0);nr=np.random.default_rng(S0)
SOIL=20
def P(px,py,y):return np.array([(px-715)/27,y,(SOIL+(1465-py)/10.8)*.4])   # studs
def curve(pts,n=60):
    p=np.array([q[:3] for q in pts]);r=np.array([q[3] for q in pts]);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1)**.7)]
    t=np.linspace(0,d[-1],n*len(pts));return np.c_[CubicSpline(d,p)(t),np.interp(t,d,r)] if len(pts)>2 else np.c_[np.array([np.interp(t,d,p[:,i]) for i in range(3)]).T,np.interp(t,d,r)]
OX,OY=26,24;NX,NY,NZ=56,46,150
gx,gy,gz=np.meshgrid(np.arange(NX)-OX+.5,np.arange(NY)-OY+.5,(np.arange(NZ)+.5)*.4,indexing='ij')
def tube(c):
    V=np.zeros((NX,NY,NZ),bool)
    for x,y,z,r in c[::2]:
        i0,i1=int(x-r+OX)-1,int(x+r+OX)+2;j0,j1=int(y-r+OY)-1,int(y+r+OY)+2;k0,k1=max(0,int((z-r)/.4)-1),int((z+r)/.4)+2
        s=np.s_[i0:i1,j0:j1,k0:k1];V[s]|=(gx[s]-x)**2+(gy[s]-y)**2+(gz[s]-z)**2<r*r
    return V
q=lambda px,py,y,r:(*P(px,py,y),r)
TR=[q(665,1560,1,2.7),q(655,1440,1,2.6),q(650,1330,1.2,2.3),q(675,1225,1.6,2.2),q(790,1215,1.2,2.0),q(890,1262,-.4,2.0),q(965,1235,-2.2,2.0),q(975,1140,-3.4,2.0),q(925,1058,-3.8,2.0),q(830,1070,-3.8,2.0),q(735,1105,-3.6,2.1),q(655,1090,-3.2,2.1),q(622,1010,-2.8,2.1),q(665,910,-2.4,2.1),q(740,850,-2,2.0),q(768,770,-2,1.9),q(735,680,-2,1.6)]
trunkc=curve(TR);T=tube(trunkc)
for a,b in(((560,1500,-1),(640,1370,.8)),((800,1500,.5),(690,1330,1.2)),((610,1500,4),(655,1360,1.8)),((740,1500,-2.2),(670,1370,.5)),((720,1500,3.8),(680,1350,1.6))):T|=tube(curve([q(*a,1.0),q(*b,1.5)]))   # surface roots
T|=tube(curve([q(672,1235,1,1.9),q(652,1110,-2.4,1.5)]))   # the loop rests on the foot of the trunk, where the photo shows them touching
T[:,:,:2]=False
occ={};parts=[]   # part: dict t,x,y,z,w,h,H(height in plates),c, cells,top(studs),bot(clutch)
def add(t,cells,z,H,c,top=None,bot=None,**k):
    cells=[tuple(map(int,a)) for a in cells];n=len(parts)
    for (x,y) in cells:
        for d in range(H):
            assert (x,y,z+d) not in occ,(t,x,y,z+d,parts[occ[x,y,z+d]]['t']);occ[x,y,z+d]=n
    parts.append(dict(t=t,z=int(z),H=H,c=c,cells=cells,top=[list(map(int,a)) for a in (cells if top is None else top)],bot=[list(map(int,a)) for a in (cells if bot is None else bot)],**k));return n
def box(x,y,z,w,h,H,c,tile=False):return add('tile' if tile else 'box',[(x+i,y+j) for i in range(w) for j in range(h)],z,H,c,top=[] if tile else None,x=int(x),y=int(y),w=int(w),h=int(h))
SH=[(1,1),(1,2),(1,3),(1,4),(1,6),(2,2),(2,3),(2,4),(2,6),(2,8)]
def tile(cells,z,H,col,sizes=SH,tl=6,tiles=False):
    """cover cells with parts, preferring ones that bridge several parts below"""
    ix={c:i for i,c in enumerate(cells)};pl=[];cost=[];r=[];qq=[]
    for (x,y) in cells:
        for a,b in sizes:
            for w,h in {(a,b),(b,a)}:
                cs=[(x+i,y+j) for i in range(w) for j in range(h)]
                if any(c not in ix for c in cs):continue
                u=[occ[c+(z-1,)] for c in cs if c+(z-1,) in occ];n=len(cs)
                c0=1.0 if z==0 else 60 if not u else 1.0-.3*min(len(set(u))-1,3)+(1.2 if len(set(u))==1 and n>2 else 0)+(1.2 if len(u)<n*.34 else 0)
                c0+=(.35 if n==1 else .12 if a==1 else 0)
                for c in cs:r.append(ix[c]);qq.append(len(pl))
                pl.append((x,y,w,h));cost.append(c0+nr.uniform(0,.02))
    A=csr_matrix((np.ones(len(r)),(r,qq)),shape=(len(cells),len(pl)))
    s=milp(np.array(cost),constraints=LinearConstraint(A,1,1),integrality=np.ones(len(pl)),bounds=Bounds(0,1),options=dict(time_limit=tl,mip_rel_gap=.02))
    for i in np.where(s.x>.5)[0]:
        x,y,w,h=pl[i];box(x,y,z,w,h,H,col(x+w/2,y+h/2,z) if callable(col) else col,tiles)
def rect(x0,x1,y0,y1,notch=0):return {(x,y) for x in range(x0,x1) for y in range(y0,y1) if min(x-x0,x1-1-x)+min(y-y0,y1-1-y)>=notch}
TAN,DT,RB,DB,GR,DG,LG,SG,RIM,WH,YE='#D9C59A','#958A73','#582A12','#352100','#237841','#184632','#4B9F4A','#A0BCAC','#184632','#F4F4F4','#F2CD37'
trunk=lambda z:{(int(a)-OX,int(b)-OY) for a,b in np.argwhere(T[:,:,z])}
# --- tray and pot
X0,X1,Y0,Y1=-10,10,-6,8     # rim outline; trunk foot at y=1
tr=rect(X0-4,X1+4,Y0-3,Y1+3)
tile(sorted(tr),0,1,WH,[(2,4),(2,6),(2,8),(4,4),(4,6),(4,8),(4,10),(6,8),(6,10)])
edge=tr-rect(X0-3,X1+3,Y0-2,Y1+2)
body=rect(X0+1,X1-1,Y0+1,Y1-1,2)
feet={c for c in body if min(c[0]-X0-1,X1-2-c[0])<4 and min(c[1]-Y0-1,Y1-2-c[1])<3}
tile(sorted(body),1,1,WH,[(2,2),(2,4),(2,6),(2,8),(4,4),(4,6),(1,2),(1,4),(1,1)])
tile(sorted(edge),1,1,WH,[(1,1),(1,2),(1,4),(1,6)],tiles=True)
FL=(X1+1,Y0+1);box(*FL,1,1,1,1,WH);add('oval',[FL,(FL[0]+1,FL[1])],2,1,DT,top=[],x=FL[0],y=FL[1],w=2,h=1)
tile(sorted(tr-edge-body-{FL}),1,1,WH,[(1,1),(1,2),(1,4),(2,2),(2,4),(1,6)],tiles=True)
tile(sorted(feet),2,1,RB,[(1,1),(1,2),(2,2),(2,4),(2,3),(1,3)])
tile(sorted(body),3,1,SG,[(1,1),(1,2),(1,4),(2,2),(2,4),(2,6),(2,8),(4,4),(4,6)])
inner=rect(X0+2,X1-2,Y0+2,Y1-2,2);wall=body-inner
root={c for z in range(4,21) for c in trunk(z)}&inner
base={c for c in inner if -5<=c[0]<=1 and -2<=c[1]<=3}      # solid plug under the trunk
pil=set()
for (x,y) in((-7,-3),(-7,3),(-3,-4),(2,-4),(6,-3),(6,3),(2,4),(-3,4),(4,0),(-8,0),(7,0)):pil|={(x+i,y+j) for i in(0,1) for j in(0,1)}
pil=(pil&inner)-base
ribs={c for c in wall if sum((c[0]+i,c[1]+j) not in body for i,j in((1,0),(-1,0),(0,1),(0,-1)))>=2}
for k in range(4):
    z=4+3*k
    tile(sorted(ribs),z,3,DG,[(1,1)]);tile(sorted(wall-ribs),z,3,SG,[(1,1),(1,2),(1,3),(1,4)]);tile(sorted(base),z,3,DB,[(1,2),(2,2),(2,3),(2,4),(1,1)]);tile(sorted(pil),z,3,DB,[(2,2),(1,2),(1,1)])
rim=rect(X0,X1,Y0,Y1,2)
soilc=lambda x,y,z:rng.choices([RB,DB,DT],[4,4,1])[0]
z=16;tile(sorted(rim),z,1,lambda x,y,z:DG,[(1,2),(2,2),(2,3),(2,4),(2,6),(2,8),(1,1),(1,4),(4,4)])
ring=rim-inner
z=17;tile(sorted(ring),z,1,DG);tile(sorted(inner),z,1,soilc,[(1,1),(1,2),(2,2),(2,3),(2,4),(2,6)])
z=18;tile(sorted(ring),z,1,DG,[(1,1),(1,2),(1,4),(1,3)],tiles=True)
tk=trunk(18)&inner
tile(sorted(tk),z,1,TAN);tile(sorted(inner-tk),z,1,soilc,[(1,1),(1,2),(2,2),(2,3),(1,3)])
for z in(19,):
    tk=trunk(z)&inner;tile(sorted(tk),z,1,TAN)
    m=[c for c in inner-tk if c+(z,) not in occ and nr.random()<.3];tile(sorted(m),z,1,soilc,[(1,1),(1,2)])
for x,y in sorted(inner-tk):
    if (x,y,19) not in occ and (x,y,20) not in occ and nr.random()<.5:add('round',[(x,y)],19,1,soilc(0,0,0),x=x,y=y)
# --- branches: (start on trunk, via..., tip) ; tips carry rosettes.  px,py,y
BR=[ # crown
 ([(735,700,-2),(745,600,-2)],(745,330,-2),'L'),([(735,700,-2),(700,600,-1)],(590,430,-4),'L'),([(740,690,-2),(810,560,-2)],(900,440,-4),'L'),
 ([(735,700,-2),(720,560,2)],(690,400,6),'L'),([(740,690,-2),(830,540,1)],(900,370,4),'S'),([(735,690,-2),(740,580,-6)],(735,480,-10),'L'),
 ([(730,690,-2),(620,620,0)],(490,540,1),'L'),([(745,700,-2),(850,650,-5)],(950,560,-9),'S'),([(735,690,-2),(640,640,-5)],(540,610,-9),'S'),([(740,680,-2),(830,620,3)],(950,560,5),'S'),
 # left middle
 ([(630,1050,-3),(560,985,0)],(500,880,2),'L'),([(630,1050,-3),(540,1000,0),(430,960,3)],(300,900,4),'L'),([(630,1050,-3),(530,1010,-3)],(400,985,-4),'S'),([(630,1040,-3),(540,970,3)],(450,790,9),'S'),
 # right middle
 ([(765,840,-2),(880,800,-3)],(1000,745,-4),'L'),([(765,870,-2),(860,850,-1)],(960,785,3),'L'),([(765,850,-2),(900,830,-4)],(1120,760,-6),'S'),
 # right, off the loop
 ([(960,1100,-3.5),(1040,1080,-4)],(1100,990,-3),'L'),([(960,1100,-3.5),(1040,1090,-6)],(1110,1040,-10),'S'),([(965,1110,-3.5),(1100,1090,-3)],(1260,1040,-4),'L'),([(960,1110,-3.5),(1050,1070,0)],(1160,1000,5),'S'),
 # low left whip, yellow-leaf twig
 ([(640,1290,1),(520,1235,1),(400,1210,1)],(270,1130,1),'E'),([(735,720,-2),(560,690,-2),(420,670,-2)],(290,655,-2),'Y')]
TW=np.zeros_like(T);free=lambda cs,z:all((x,y,z) not in occ and not (T|TW)[x+OX,y+OY,z] for x,y in cs)
core=lambda x,y:[(x+i,y+j) for i in(0,1) for j in(0,1)]
def sizes(b):
    """one leaf place: a 2x4 oval, a 2x2 round leaf, or two young 1x2 leaves; b = 2x4 place, attached at its inner 2 studs"""
    x,y,w,h,s_=b;u=rng.random();G=GR if rng.random()<.8 else DG
    if u<.5:return [((x,y,w,h),GR)]
    if w==4:
        x0=x if s_>0 else x+2
        return [((x0,y,2,2),GR)] if u<.76 else [((x0,y,2,1),G),((x0,y+1,2,1),G)]
    y0=y if s_>0 else y+2
    return [((x,y0,2,2),GR)] if u<.76 else [((x,y0,1,2),G),((x+1,y0,1,2),G)]
def leaf(x,y,d):   # 2x4 oval; (x,y) = low corner of the 2x2-core; d direction; returns low corner + w,h
    return x,y
def swirl(x,y,m):
    """four leaves on the ring of the 4x4 plate at x-1..x+2: (x0,y0,w,h)"""
    a=[(x+2,y+1,4,2),(x-1,y+2,2,4),(x-4,y-1,4,2),(x+1,y-4,2,4)] if not m else [(x+2,y-1,4,2),(x+1,y+2,2,4),(x-4,y+1,4,2),(x-1,y-4,2,4)]
    return [(*b,sg) for b,sg in zip(a,(1,1,-1,-1))]
def baby(x,y,m):
    return [(x+2,y,2,1),(x+1,y+2,1,2),(x-2,y+1,2,1),(x,y-2,1,2)] if not m else [(x+2,y+1,2,1),(x,y+2,1,2),(x-2,y,2,1),(x+1,y-2,1,2)]
cel=lambda b:[(b[0]+i,b[1]+j) for i in range(b[2]) for j in range(b[3])]
L2423=[(0,0),(-1,-1),(0,-1),(1,-1),(-1,-2),(0,-2),(1,-2),(0,-3)]
L2417=[(0,0),(-1,0),(1,0),(-2,0),(2,0),(-2,1),(2,1),(-1,1),(1,1),(-2,2),(-1,2),(1,2),(2,2),(-1,-1),(0,-1),(1,-1),(-1,-2),(0,-2),(1,-2),(0,-3)]
rot=lambda c,k:[(lambda a,b:(a,b) if k==0 else (-b,a) if k==1 else (-a,-b) if k==2 else (b,-a))(*p) for p in c]
HINGE=float(sys.argv[3]) if len(sys.argv)>3 else .75
def plan(x,y,z,kind,m):
    """rosette at core (x,y), z = level of its base plate. list of (type,args)"""
    G=lambda:rng.choices([GR,DG,LG],[1,0,0])[0]
    o=[]
    pin=lambda mm:[(x+1,y+1,0),(x,y+1,1),(x,y,2),(x+1,y,3)] if mm else [(x+1,y,0),(x+1,y+1,1),(x,y+1,2),(x,y,3)]
    HB=lambda:GR
    if kind=='Y':return [('box',(x,y,2,2),z,RB),('clip',(x,y,2),z+1,RB,(20,45))]
    if kind=='E' or rng.random()<HINGE:
        two=kind=='L'
        o+=[('box',(x,y,2,2),z,DG),('box',(x,y,2,2),z+2,DG)]
        if two:o+=[('box',(x,y,2,2),z+4,DG),('round2',(x,y,2,2),z+5,GR)]
        else:o.append(('round2',(x,y,2,2),z+3,GR))
        o+=[('clip',c_,z+1,GR,(-70,-10) if kind!='s' else (-55,45)) for c_ in pin(m)]
        if two:o+=[('clip',c_,z+3,GR,(0,38)) for c_ in pin(not m)]
        return o
    if kind in'LS':
        o.append(('box',(x-1,y-1,4,4),z,DG))
        o+=[('oval',c_,z+1,g_) for b in swirl(x,y,m) for c_,g_ in sizes(b)]
        o+=[('oval',b,z+1,DG) for b in baby(x,y,m)]
        for k in range(4):  # drooping leaf parts pressed on from below
            if rng.random()<(.8 if kind=='L' else .55):
                e=[(x-1+rng.choice((0,3)),y-1),(x+2,y-1+rng.choice((0,3))),(x-1+rng.choice((0,3)),y+2),(x-1,y-1+rng.choice((0,3)))][k]
                o.append(('2423',(e[0],e[1],[0,1,2,3][k]),z-1,DG))
        o.append(('box',(x,y,2,2),z+1,DG))
        if kind=='L':
            o.append(('box',(x,y,2,2),z+2,DG));o.append(('box',(x-1,y-1,4,4),z+3,DG));o+=[('oval',c_,z+4,g_) for b in swirl(x,y,not m) for c_,g_ in sizes(b)]+[('oval',b,z+4,DG) for b in baby(x,y,not m)];o.append(('box',(x,y,2,2),z+4,DG));z+=3
        o.append(('box',(x,y,2,2),z+2,DG));o.append(('oval',(x,y-1,2,4) if m else (x-1,y,4,2),z+3,G()))
    elif kind=='E':
        o.append(('box',(x-1,y-1,4,4) ,z,DG));o+=[('oval',c_,z+1,g_) for b in swirl(x,y,m) for c_,g_ in sizes(b)]+[('oval',b,z+1,DG) for b in baby(x,y,m)]
        o.append(('box',(x,y,2,2),z+1,DG));o.append(('oval',(x,y-1,2,4),z+2,GR))
    elif kind=='s':   # sprig: four young leaves round a 2x2 plate
        o.append(('box',(x,y,2,2),z,DG));o+=[('oval',b,z+1,DG if rng.random()<.6 else DG) for b in ([(x+1,y+1,2,1),(x,y+1,1,2),(x-1,y,2,1),(x+1,y-1,1,2)] if m else [(x+1,y,2,1),(x+1,y+1,1,2),(x-1,y+1,2,1),(x,y-1,1,2)])]
    else:
        o.append(('oval',(x-2,y,4,2),z,YE))
    return o
def ocells(p):
    if p[0]=='clip':return [p[1][:2]]
    if p[0] in('box','oval','round2'):return cel(p[1])
    x,y,k=p[1];return [(x+a,y+b) for a,b in rot(L2423,k)]
def twig(vs,tip,r1=.68,r0=1.35):
    c=curve([(*P(*vs[0]),r0)]+[(*P(*v),.92) for v in vs[1:]]+[(*tip,r1)]);return tube(c)
plans=[];done=0;occR={}
# ---- hinged leaves: 1x1 clip plate (61252) + 1x2 plate with end bar (60478) + leaf tile. LDU: axis 20 from the clip cell's centre, 6 above its underside
DV=[(1,0),(0,1),(-1,0),(0,-1)]
def boxpts(u0,u1,v0,v1,h0,h1,rnd=0):
    f=lambda a,b,s_:np.linspace(a+.6,b-.6,max(2,int((b-a)/s_)+1))
    U,V_,H=np.meshgrid(f(u0,u1,3.2),f(v0,v1,3.2),f(h0,h1,2.6),indexing='ij');p=np.c_[U.ravel(),V_.ravel(),H.ravel()]
    if rnd:
        vc=(v0+v1)/2;du=np.maximum(0,np.maximum(u0+rnd-p[:,0],p[:,0]-(u1-rnd)));p=p[du**2+(p[:,1]-vc)**2<=(rnd-.5)**2+1e-6]
    return p
def leafpts(L,wd,side):
    v=(-10,10) if wd==1 else (-10,30) if side>0 else (-30,10)
    return np.r_[boxpts(10,10+20*L,*v,2,10,10 if wd==1 else 20),boxpts(10,50,-10,10,-6,2),boxpts(-6,10,-10,10,-6,5)]
LP_={(L,wd,sd):leafpts(L,wd,sd) for L,wd in((4,2),(2,2),(2,1)) for sd in(1,-1)}
def arm(cx,cy,z,d,L,wd,sd,ang):
    p=LP_[L,wd,sd];a=np.radians(ang);U=p[:,0]*np.cos(a)-p[:,2]*np.sin(a);H=p[:,0]*np.sin(a)+p[:,2]*np.cos(a);dx,dy=DV[d]
    X=cx+.5+dx*(1+U/20)-dy*p[:,1]/20;Y=cy+.5+dy*(1+U/20)+dx*p[:,1]/20;Z=z+(6+H)/8
    return np.unique(np.floor(np.c_[X*4,Y*4,Z*2]+1e-9).astype(int),axis=0)
fineR=set();hc=set()
def tryone(vs,tp,kind,t,fill=False):
    p=P(*tp);j=min(t/40,3.5)
    x=round(p[0]-1+rng.uniform(-j,j));y=round(p[1]-1+rng.uniform(-j,j));z=round(p[2]/.4+rng.uniform(-3*j,3*j));m=rng.random()<.5
    if not 25<z<140:return None
    hit=lambda a,b,c:(a,b,c) in hc or (a,b,c) in occR or (a,b,c) in occ or T[a+OX,b+OY,c] or TW[a+OX,b+OY,c]
    hit0=lambda a,b,c:(a,b,c) in occR or (a,b,c) in occ or not(-OX<=a<NX-OX and -OY<=b<NY-OY) or T[a+OX,b+OY,c] or TW[a+OX,b+OY,c]
    if any(hit(a,b,c) for a,b in core(x,y) for c in range(z-2,z+3)):return None
    used={};ok=[];no=0
    fu=set();nh=0;flats=set()
    for o in plan(x,y,z,kind,m):
        cs=ocells(o)
        if o[0]=='clip':
            cx,cy,d=o[1];
            if hit(cx,cy,o[2]) or (cx,cy,o[2]) in used:return None
            used[cx,cy,o[2]]=1;sp=None
            solid=lambda a,b,c:(a,b,c) in used or hit0(a,b,c)
            for q_ in range(7):
                L,wd,c_=rng.choices([(4,2,GR),(2,2,GR),(2,1,DG)],[6,2,2])[0] if kind!='Y' else (4,2,YE)
                if q_>4 and kind!='Y':L,wd,c_=2,1,DG
                sd=rng.choice((1,-1));an=round(rng.uniform(*o[4])/5)*5
                F=arm(cx,cy,o[2],d,L,wd,sd,an);ok_=True;K=[]
                for i_,j_,k_ in F.tolist():
                    if (i_,j_,k_) in fineR or (i_,j_,k_) in fu:ok_=False;break
                    c3=(i_//4,j_//4,k_//2)
                    if c3 in K and k_%2:continue
                    if solid(*c3) or (k_%2==0 and solid(c3[0],c3[1],c3[2]-1)):ok_=False;break
                    K.append(c3)
                if ok_ and F[:,2].min()>44:sp=dict(L=L,wd=wd,sd=sd,ang=an,c=c_);break
            if sp:nh+=1;fu|=set(map(tuple,F.tolist()));flats|=set(K)
            elif kind=='Y':return None
            ok.append((o[0],o[1],o[2],o[3] if sp else DG,sp));continue
        if any(hit(a,b,o[2]) or (a,b,o[2]) in used or (a,b,o[2]) in flats for a,b in cs):
            if o[0]=='2423':continue
            if o[0]=='oval' and o[1][2]*o[1][3]==2:continue
            if o[0]=='oval' and (fill or t>150 and rng.random()<.5) and kind!='Y':no+=1;continue
            return None
        for a,b in cs:used[a,b,o[2]]=1
        ok.append(o)
    hinged=any(o[0]=='clip' for o in ok)
    if hinged and nh<(1 if kind=='Y' else 2 if kind=='s' else 4 if t<900 and not fill else 3):return None
    if not hinged and sum(o[0]=='oval' and (kind=='s' or o[1][2]*o[1][3]>2) for o in ok)<(3 if kind=='s' else 4 if fill else 1):return None
    W=twig(vs,(x+1,y+1,(z-2.5)*.4),.55 if kind=='s' else .74,1.0 if fill else 1.35);W[:,:,z:]=False
    for a,b in core(x,y):W[a+OX,b+OY,z-(2 if kind=='s' else 3):z]=True
    W&=~T_deep
    for a,b,c in np.argwhere(W):
        k=(int(a)-OX,int(b)-OY,int(c))
        if k in occR or k in occ or k in used or k in hc or k in flats:
            return None
    fineR.update(fu);hc.update(flats)
    return W,ok,used
# deep trunk: cells well inside, stay trunk-coloured
T_deep=np.zeros_like(T)
for x_ in [trunkc]:
    c=x_.copy();c[:,3]=np.maximum(c[:,3]-1.0,.3);T_deep=tube(c)&T
order=sorted(range(len(BR)),key=lambda i:-1 if BR[i][2] in'YE' else rng.random())
nleaf=0
for i in order:
    for t in range(2500):
        r=tryone(*BR[i],t)
        if r:break
    else:print('FAILED',i,BR[i][1]);continue
    W,ok,used=r;TW|=W;plans+=ok;occR.update(used)
# extra rosettes filling the leaf clouds: centre (px,py,y), radii in studs, how many
CL=[((745,400,-2),(8.5,8,6),30),((410,880,3),(6.5,6,4.2),14),((1010,810,-1),(6,6,3.2),12),((1140,1040,-3.5),(6.5,6,3.8),14)]
SC=float(sys.argv[2]) if len(sys.argv)>2 else 1
for (cp,rad,n) in CL:
    c0=P(*cp);got=0
    for t in range(1700):
        if got>=n*SC:break
        u=nr.normal(size=3);u*=nr.random()**.25/np.linalg.norm(u);p=c0+u*np.array(rad)
        I=np.argwhere(TW&(((gx-c0[0])/rad[0])**2+((gy-c0[1])/rad[1])**2+((gz-c0[2])/rad[2])**2<3.2));w=np.c_[gx[tuple(I.T)],gy[tuple(I.T)],gz[tuple(I.T)]];d=p-w;h=np.hypot(d[:,0],d[:,1]);ok_=(d[:,2]>.8+.25*h)&(h<7)
        if not ok_.any():continue
        k=np.argmin(np.where(ok_,np.linalg.norm(d,axis=1),99));a=w[k]
        inv=lambda q_:(q_[0]*27+715,1465-(q_[2]/.4-SOIL)*10.8,q_[1])
        r=tryone([inv(a),inv((a+p)/2+[0,0,-.2])],inv(p),'L' if t<1200 else 'S',10,True)
        if r:W,ok,used=r;TW|=W;plans+=ok;occR.update(used);got+=1
    g2=0
    for t2 in range(2600):
        if g2>=1.6*n:break
        u=nr.normal(size=3);u*=nr.random()**.3/np.linalg.norm(u);p=c0+u*np.array(rad)*.98
        if t2%60==0:I=np.argwhere(TW&(((gx-c0[0])/rad[0])**2+((gy-c0[1])/rad[1])**2+((gz-c0[2])/rad[2])**2<3.2));w=np.c_[gx[tuple(I.T)],gy[tuple(I.T)],gz[tuple(I.T)]]
        d=p-w;h=np.hypot(d[:,0],d[:,1]);ok_=(d[:,2]>.8+.25*h)&(h<5)
        if not ok_.any():continue
        k=np.argmin(np.where(ok_,np.linalg.norm(d,axis=1),99));a=w[k]
        r=tryone([inv(a),inv((a+p)/2+[0,0,-.2])],inv(p),'s',10,True)
        if r:W,ok,used=r;TW|=W;plans+=ok;occR.update(used);g2+=1
    print('cloud',got,'tries',t,'sprigs',g2)
# --- fill trunk + twigs plate by plate
noise=ndi.gaussian_filter(nr.normal(size=T.shape),(1.6,1.6,3.5));noise/=noise.std()
fine=ndi.gaussian_filter(nr.normal(size=T.shape),(.8,.8,1.6));fine/=fine.std()
surf=T&~ndi.binary_erosion(T,ndi.generate_binary_structure(3,1),iterations=1)
crack=surf&((fine>1.25)|((noise>.8)&(fine>.1)))
SMALL=[(1,1),(1,2),(1,3),(1,4),(2,2),(2,3),(2,4)]
tc=lambda x,y,z:DT if crack[int(np.floor(x-.01))+OX,int(np.floor(y-.01))+OY,z] or crack[int(np.floor(x))+OX,int(np.floor(y))+OY,z] else TAN
twc=lambda x,y,z:RB if rng.random()<.8 else DB
V=T|TW
by=defaultdict(list)
for o in plans:by[o[2]].append(o)
droppedcells=0
for z in range(18,NZ):
    if z>=20 or True:
        A=TW[:,:,z];B=T[:,:,z]&~A
        for M,c in((B,tc),(A,twc)):
            if z<20 and c is tc:continue
            L,n=ndi.label(M)
            for k in range(1,n+1):
                cs=[(int(a)-OX,int(b)-OY) for a,b in np.argwhere(L==k)];cs=[c_ for c_ in cs if c_+(z,) not in occ]
                if cs:tile(cs,z,1,c,SMALL)
    for o in sorted(by[z],key=lambda o:o[0]!='box'):
        ty,a,_,c=o[:4]
        if ty=='clip':add('clip' if o[4] else 'box',[a[:2]],z,1,c,x=a[0],y=a[1],w=1,h=1,d=a[2],leaf=o[4]);continue
        if ty=='round2':ty='oval'
        if ty=='box':box(*a[:2],z,*a[2:],1,c)
        elif ty=='oval':add('oval',cel(a),z,1,c,top=[],x=a[0],y=a[1],w=a[2],h=a[3])
        else:
            cs=ocells(o);add('2423',cs,z,1,c,top=[(a[0]+p,a[1]+q_) for p,q_ in rot([(0,0),(-1,-1),(1,-1),(-1,-2),(1,-2),(0,-3)],a[2])],bot=[cs[0]],x=a[0],y=a[1],k=a[2])
# --- connectivity
def links():
    top={};E=[]
    for n,p in enumerate(parts):
        for c in p['top']:top[tuple(c)+(p['z']+p['H'],)]=n
    for n,p in enumerate(parts):
        for c in p['bot']:
            m=top.get(tuple(c)+(p['z'],))
            if m is not None:E.append((m,n,*c,p['z']))
    return E
def comps(E):
    f=list(range(len(parts)))
    def g(a):
        while f[a]!=a:f[a]=f[f[a]];a=f[a]
        return a
    for a,b,*_ in E:f[g(a)]=g(b)
    return [g(i) for i in range(len(parts))]
def repair():
    """join groups that aren't clutched to the rest: re-cut two neighbouring plates of one layer so that one plate spans the seam"""
    global parts
    for it in range(60):
        E=links();g=comps(E);cnt=Counter(g);big=cnt.most_common(1)[0][0];base=len(cnt)
        if base==1:return
        at={(*c,p['z']):i for i,p in enumerate(parts) if p['t']=='box' and p['c'] in(RB,DB,TAN,DT) and p['H']==1 and p['z']>=20 for c in p['cells']}
        cand=set()
        for (x,y,z),i in at.items():
            for d in((1,0),(0,1)):
                j=at.get((x+d[0],y+d[1],z))
                if j is not None and g[i]!=g[j]:cand.add((min(i,j),max(i,j)))
        fixed=False
        for i,j in sorted(cand):
            U=set(map(tuple,parts[i]['cells']))|set(map(tuple,parts[j]['cells']));z=parts[i]['z']
            opts=[]
            for (x,y) in U:
                for a,b in SH:
                    for w,h in {(a,b),(b,a)}:
                        cs={(x+p,y+q_) for p in range(w) for q_ in range(h)}
                        if cs<=U and any(c in cs for c in map(tuple,parts[i]['cells'])) and any(c in cs for c in map(tuple,parts[j]['cells'])):opts.append((-w*h,x,y,w,h,cs))
            save=parts
            for _,x,y,w,h,cs in sorted(opts,key=lambda o:o[:5]):
                col=parts[i]['c'] if len(cs&set(map(tuple,parts[i]['cells'])))*2>=len(cs) else parts[j]['c']
                new=[dict(t='box',x=x,y=y,w=w,h=h,z=z,H=1,c=col,cells=sorted(cs),top=sorted(cs),bot=sorted(cs))]
                R=U-cs
                while R:   # largest rectangles first
                    b_=max(((a*b,-p,-q_,w2,h2) for (p,q_) in R for a,b in SH for w2,h2 in {(a,b),(b,a)} if all((p+e,q_+f) in R for e in range(w2) for f in range(h2))))
                    p,q_=-b_[1],-b_[2];c2=[(p+e,q_+f) for e in range(b_[3]) for f in range(b_[4])];R-=set(c2)
                    new.append(dict(t='box',x=p,y=q_,w=b_[3],h=b_[4],z=z,H=1,c=parts[i]['c'] if c2[0] in set(map(tuple,parts[i]['cells'])) else parts[j]['c'],cells=c2,top=c2,bot=c2))
                parts=[p_ for n,p_ in enumerate(save) if n not in(i,j)]+new
                if len(set(comps(links())))<base:fixed=True;break
                parts=save
            if fixed:break
        if not fixed:print('repair stuck at',base,'cands',len(cand));return
print('groups before repair',len(set(comps(links()))));repair()
full={(*map(int,c),p['z']+d) for p in parts for c in p['cells'] for d in range(p['H'])}
ns=0
for i,p in list(enumerate(parts)):
    if p['t']!='box' or p['H']!=1 or p['z']<19 or p['c'] not in(TAN,DT):continue
    z=p['z']+1
    for x,y in map(tuple,p['cells']):
        if (x,y,z) in full or (x,y,z+1) in full or (x,y,z) in hc or (x,y,z+1) in hc or (x,y,z+2) in hc:continue
        ds=[d for d,(a,b) in enumerate(((1,0),(0,1),(-1,0),(0,-1))) if (x+a,y+b,z) in full and (x+a,y+b,z+1) in full and (x-a,y-b,z) not in full]
        if not ds:continue
        d=ds[0];n=len(parts);parts.append(dict(t='slope',x=x,y=y,z=z,H=2,d=d,c=p['c'],cells=[[x,y]],top=[],bot=[[x,y]]));full|={(x,y,z),(x,y,z+1)};ns+=1
print('slopes',ns)
# a fallen leaf on the tray, held by one stud
fx,fy=X1+1,Y0+1
E=links();g=comps(E);big=Counter(g).most_common(1)[0][0];loose=[i for i in range(len(parts)) if g[i]!=big]
print('parts',len(parts),'loose',len(loose),Counter(parts[i]['t']+parts[i]['c'] for i in loose),'groups',len(set(g))-1)
for h in set(g)-{big}:
    q_=[parts[i] for i in range(len(parts)) if g[i]==h];print(' loose group',len(q_),'z',min(p['z'] for p in q_),max(p['z'] for p in q_),'at',np.mean([p['cells'][0] for p in q_],0))
if loose: # drop loose bits
    keep=[p for i,p in enumerate(parts) if g[i]==big];parts[:]=keep;E=links();print('after dropping',len(parts),len(set(comps(E))))
sup={b for _,b,*_ in E};print('hung from above',sum(1 for i,p in enumerate(parts) if p['z']>0 and i not in sup),Counter(p['t'] for i,p in enumerate(parts) if p['z']>0 and i not in sup))
print(Counter(p['t'] for p in parts),Counter(p['c'] for p in parts));zs=max(p['z']+p['H'] for p in parts);cs=np.array([c for p in parts for c in p['cells']]);print('size studs',np.ptp(cs,0)+1,'cm',(np.ptp(cs,0)+1)*.8,'height cm',zs*.32)
json.dump(dict(parts=parts,E=E),open(f'h{S0}.json','w'))

n_=sum(p['t']=='clip' for p in parts);print('hinged leaves',n_,'flat',sum(p['t']=='oval' for p in parts),'TOTAL PIECES',len(parts)+2*n_)
