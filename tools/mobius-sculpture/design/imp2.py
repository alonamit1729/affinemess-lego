"""local search on a design with hanging bricks: retile the layers with the hardest-pulled studs; keep what lowers the pulls. imp2.py in out seconds seed"""
from brick import *
import spr
from improve import pack,tipb
STATES=[(None,0),(13,4),(18,4),(28,4)]
own=lambda T:{(x+i,y+j):n for n,(x,y,w,h) in enumerate(T) for i in range(w) for j in range(h)}
def score(lay,hang):
    for z in range(1,len(lay)):
        up=own([q for q in lay[z] if q not in hang[z]]);dn=own([q for q in lay[z-1] if q not in hang[z-1]])
        for q in lay[z]:
            if q not in hang[z] and not any((q[0]+i,q[1]+j) in dn for i in range(q[2]) for j in range(q[3])):return 1e9,None,None
        for q in hang[z-1]:
            if sum((q[0]+i,q[1]+j) in up for i in range(q[2]) for j in range(q[3]))<min(2,q[2]*q[3]):return 1e9,None,None
    s=0;H=np.zeros(len(lay));mx=[]
    for u,F in STATES:
        L=lay if u is None else lay[:u]+[[q for q in lay[u] if q not in hang[u]]]
        B,ow=pack(L);pu=None
        if F:k,xy=tipb(B,u);pu=(k,F,xy)
        T,a,_=spr.solve(None,u,pu,raw=True,data=(B,ow));T=np.maximum(T,0);t6=((1. if u is None else .7)*T)**6;s+=t6.sum();mx.append(round(float(T.max()),2));np.add.at(H,np.array([B[i][2] for i in a]),t6)
    return s**(1/6),H,mx
def trial(a):
    lay,hang,z,seed,noise,tl=a;lay=list(lay)
    for zz in z:
        dn=own([q for q in lay[zz-1] if q not in hang[zz-1]]);L=np.zeros((110,110),bool)
        for x,y,w,h in lay[zz]:
            if (x,y,w,h) not in hang[zz]:L[x:x+w,y:y+h]=True
        lb,n=ndi.label(L,S4);T=list(hang[zz])
        for i in range(1,n+1):
            cs=[tuple(map(int,c)) for c in np.argwhere(lb==i)];T+=tile(cs,{c:dn[c] for c in cs if c in dn},seed,frozenset(),tl,noise)
        lay[zz]=T
    return lay,*score(lay,hang)
if __name__=='__main__':
    n,out,sec=sys.argv[1],sys.argv[2],float(sys.argv[3]);D=json.load(open(n+'.json'));Z=max(b[2] for b in D['B'])+1
    lay=[[tuple(b[i] for i in(0,1,3,4)) for b in D['B'] if b[2]==z] for z in range(Z)];hang=[{tuple(b[i] for i in(0,1,3,4)) for b in D['hang'] if b[2]==z} for z in range(Z)]
    s,H,mx=score(lay,hang);print('start %.2f'%s,mx,flush=True);t=time.time();rng=np.random.default_rng(int(sys.argv[4]));k=0;lt=t
    from concurrent.futures import wait,FIRST_COMPLETED
    def new():
        p=H[1:]**.3;p/=p.sum();z=int(rng.choice(np.arange(1,Z),p=p));return (lay,hang,(z,) if rng.random()<.6 else tuple(q for q in(z-1,z) if q>0),int(rng.integers(1e9)),float(rng.choice([.1,.3,.6])),1.5)
    with ProcessPoolExecutor(4) as ex:
        P={}
        while time.time()-t<sec:
            while len(P):
                d,_=wait(P,return_when=FIRST_COMPLETED)
                for f in d:
                    z=P.pop(f);l,s2,H2,m2=f.result();k+=1
                    if s2<s-1e-3:
                        # merge the changed layers onto the current best, check again only if it moved meanwhile
                        L=list(lay)
                        for q in z:L[q]=l[q]
                        if L!=l:s2,H2,m2=score(L,hang)
                        if s2<s-1e-3:s,H,mx,lay=s2,H2,m2,L
                break
            while len(P)<4:
                a=new();P[ex.submit(trial,a)]=a[2]
            if time.time()-lt>60:
                lt=time.time();print(int(lt-t),k,'%.2f'%s,mx,sum(map(len,lay)),flush=True);D['B']=[(x,y,z,w,h) for z,T in enumerate(lay) for x,y,w,h in T];json.dump(D,open(out+'.json','w'))
    D['B']=[(x,y,z,w,h) for z,T in enumerate(lay) for x,y,w,h in T];json.dump(D,open(out+'.json','w'));print('end %.2f'%s,mx,k,sum(map(len,lay)))
