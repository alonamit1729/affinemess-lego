"""local search: retile the layers with the hardest-pulled studs, keep a tiling when the pulls drop. python3 improve.py name out seconds"""
from brick import *
import spr
def pack(lay):
    B=[];ow={}
    for z,T in enumerate(lay):
        for (x,y,w,h) in T:
            B.append((x,y,z,w,h))
            for a in range(w):
                for b in range(h):ow[(x+a,y+b,z)]=len(B)-1
    return B,ow
STATES=[(None,0),(24,4),(28,4),(33,4),(12,4),(18,4)]
def tipb(B,u):
    p=np.array([(b[0]+i,b[1]+j) for b in B if b[2]==0 for i in(0,b[3]) for j in(0,b[4])]);H=ConvexHull(p)
    v,k=max((max(H.equations[:,:2]@[b[0]+b[3]/2,b[1]+b[4]/2]+H.equations[:,2]),k) for k,b in enumerate(B) if b[2]==u);return k,(B[k][0]+B[k][3]/2,B[k][1]+B[k][4]/2)
def score(lay):
    B,ow=pack(lay)
    for i,b in enumerate(B):
        if b[2]>0 and not any((b[0]+p,b[1]+q,b[2]-1) in ow for p in range(b[3]) for q in range(b[4])):return 1e9,None,None
    if len(pieces(B,ow))>1:return 1e9,None,None
    s=0;H=np.zeros(len(lay));mx=[]
    for u,F in STATES:
        pu=None
        if F:k,xy=tipb(B,u);pu=(k,F,xy)
        T,a,BB=spr.solve(None,u,pu,raw=True,data=(B,ow));T=np.maximum(T,0);wt=1 if u is None else .75
        t6=(wt*T)**6;s+=t6.sum();mx.append(round(float(T.max()),2))
        np.add.at(H,np.array([B[i][2] for i in a]),t6)
    return s**(1/6),H,mx
def trial(a):
    lay,z,seed,noise=a;lay=list(lay)
    for zz in z:
        ow={(x+i,y+j):n for n,(x,y,w,h) in enumerate(lay[zz-1]) for i in range(w) for j in range(h)}
        L=np.zeros((110,110),bool)
        for x,y,w,h in lay[zz]:L[x:x+w,y:y+h]=True
        lb,n=ndi.label(L,S4);T=[]
        for i in range(1,n+1):
            cs=[tuple(map(int,c)) for c in np.argwhere(lb==i)];T+=tile(cs,{c:ow[c] for c in cs if c in ow},seed,frozenset(),2,noise)
        lay[zz]=T
    return lay,*score(lay)
if __name__=='__main__':
    n,out,sec=sys.argv[1],sys.argv[2],float(sys.argv[3]);D=json.load(open(n+'.json'));Z=max(b[2] for b in D['B'])+1
    lay=[[tuple(b[i] for i in(0,1,3,4)) for b in D['B'] if b[2]==z] for z in range(Z)]
    s,H,mx=score(lay);print(n,'start %.2f'%s,mx,flush=True);t=time.time();rng=np.random.default_rng(1);k=0
    with ProcessPoolExecutor(2) as ex:
        while time.time()-t<sec:
            p=H[1:]**.35;p/=p.sum();J=[]
            for i in range(8):
                z=int(rng.choice(np.arange(1,Z),p=p));J.append((lay,(z,) if i%2 else tuple(q for q in(z-1,z) if q>0),int(rng.integers(1e9)),float(rng.choice([.1,.4,.8]))))
            for l,s2,H2,m2 in ex.map(trial,J):
                k+=1
                if s2<s-1e-3:s,H,mx,best=s2,H2,m2,l;lay=best
            D['B']=[(x,y,z,w,h) for z,T in enumerate(lay) for x,y,w,h in T];json.dump(D,open(out+'.json','w'))
    print(out,'end %.2f'%s,mx,'trials',k,'bricks',sum(map(len,lay)))
    D['B']=[(x,y,z,w,h) for z,T in enumerate(lay) for x,y,w,h in T];json.dump(D,open(out+'.json','w'))
