import json,time,numpy as np
from knot import *
from scipy.optimize import milp,LinearConstraint,Bounds
from scipy.sparse import csr_matrix
SH=[(1,1),(1,2),(1,3),(1,4),(1,6),(2,2),(2,3),(2,4)]
def tile(cells,below,seed,weak=frozenset(),tl=4):
    """cells: list (x,y); below: dict (x,y)->brick id underneath (or absent); None below = baseplate"""
    ix={c:i for i,c in enumerate(cells)};pl=[];cost=[];r=[];q=[]
    rng=np.random.default_rng(seed)
    for (x,y) in cells:
        for (a,b) in SH:
            for (w,h) in {(a,b),(b,a)}:
                cs=[(x+i,y+j) for i in range(w) for j in range(h)]
                if any(c not in ix for c in cs):continue
                if below is None:c0=1.0
                else:
                    u=[below[c] for c in cs if c in below];n=len(cs);us=set(u);wk=us&weak
                    if not u:c0=60
                    else:
                        c0=1.0-.3*min(len(set(u))-1,3)+(1.5 if len(u)==1 and n>2 else 0)+(1.5 if len(u)<n*.34 else 0)+(4 if wk and wk==us else -2 if wk else 0)
                c0+= .35 if (a,b)==(1,1) else .12 if a==1 else 0
                for c in cs:r.append(ix[c]);q.append(len(pl))
                pl.append((x,y,w,h));cost.append(c0+rng.uniform(0,.01))
    A=csr_matrix((np.ones(len(r)),(r,q)),shape=(len(cells),len(pl)))
    s=milp(np.array(cost),constraints=LinearConstraint(A,1,1),integrality=np.ones(len(pl)),bounds=Bounds(0,1),options=dict(time_limit=tl,mip_rel_gap=.02))
    return [pl[i] for i in np.where(s.x>.5)[0]]
def quarter(V):
    """voxels of one U (component grown from one foot, stopping short of others)"""
    L,n=ndi.label(V,ST6);return L,n
def build(V,seed=0):
    X=V.shape[0];rot=lambda p:(X-1-p[1],p[0])
    lay=[];owner={}    # owner[(x,y,z)] = brick index in full list
    B=[];p=[]
    def f(a):
        while p[a]!=a:p[a]=p[p[a]];a=p[a]
        return a
    for z in range(V.shape[2]):
        L,n=ndi.label(V[:,:,z],ST4);done=set()
        S={}
        for b in range(len(B)):S[f(b)]=S.get(f(b),0)+1
        big=max(S.values()) if S else 0
        weak=frozenset(b for b in range(len(B)) if S[f(b)]<.5*big) if z>1 else frozenset()
        for i in range(1,n+1):
            if i in done:continue
            cs=[tuple(map(int,c)) for c in np.argwhere(L==i)]
            orb=[i];c=cs[0]
            for _ in range(3):c=rot(c);orb.append(int(L[c]))
            assert len(set(orb))==4,(z,orb)
            done|=set(orb)
            bel=None if z==0 else {c:owner[c+(z-1,)] for c in cs if c+(z-1,) in owner}
            for (x,y,w,h) in tile(cs,bel,z+seed*100,weak):
                for g in range(4):
                    B.append((x,y,z,w,h,g));p.append(len(p))
                    for a in range(w):
                        for b in range(h):
                            owner[(x+a,y+b,z)]=len(B)-1;c=owner.get((x+a,y+b,z-1))
                            if c is not None:p[f(len(B)-1)]=f(c)
                    x2=X-1-(y+h-1);x,y,w,h=x2,x,h,w
    return B,owner
def comps(B,owner,upto=None):
    p=list(range(len(B)))
    def f(a):
        while p[a]!=a:p[a]=p[p[a]];a=p[a]
        return a
    for (x,y,z),b in owner.items():
        if upto is not None and z>upto:continue
        c=owner.get((x,y,z-1))
        if c is not None:p[f(b)]=f(c)
    return f
if __name__=='__main__':
    P=json.load(open('P.json'));json.dump(P,open('final.json','w'))
    V,h=vox(P);V=V&np.rot90(V,1,(0,1));V=V&np.rot90(V,2,(0,1))   # exact 4-fold symmetry
    F=V[:,:,:4].any(2);V[:,:,0]=F;V[:,:,1]=F;V[:,:,2]|=V[:,:,3];print(F.sum(),ndi.label(F,ST4)[1]);print(brief(analyse(V)))
    t=time.time()
    for it in range(14):
        B,ow=build(V,it+1*50);f=comps(B,ow);S={}
        for i in range(len(B)):S.setdefault(f(i),[]).append(i)
        big=max(map(len,S.values()));bad={i for l in S.values() if len(l)<.5*big for i in l}
        fl={i for i,b in enumerate(B) if b[2]>0 and not any((b[0]+a,b[1]+c,b[2]-1) in ow for a in range(b[3]) for c in range(b[4]))}
        print(it,len(B),'floating',len(fl),'loose',len(bad),'pieces',len(S),round(time.time()-t))
        if not fl|bad:break
        for i in (fl if fl else bad):
            x,y,z,w,h,_=B[i];V[x:x+w,y:y+h,z]=False
    print(brief(analyse(V)));np.save('V.npy',V)
    from collections import Counter
    print(Counter(tuple(sorted(b[3:5])) for b in B))
    fl=[i for i,b in enumerate(B) if b[2]>0 and not any((b[0]+i1,b[1]+j,b[2]-1) in ow for i1 in range(b[3]) for j in range(b[4]))]
    print('unsupported',len(fl),Counter(B[i][2] for i in fl))
    for u in (10,20,30,None):
        f=comps(B,ow,u);S=Counter(f(i) for i,b in enumerate(B) if u is None or b[2]<=u);print(u,'pieces',len(S),sorted(S.values())[:12])
    json.dump(dict(B=B,X=V.shape[0]),open('bricks.json','w'))
