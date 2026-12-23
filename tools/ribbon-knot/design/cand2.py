from cand import *
from concurrent.futures import ProcessPoolExecutor
def centre_brick(u,s):
    A=arms(u)[s];c=np.mean(A,0);bs={ow[a,b,u] for a,b in A}
    return min(bs,key=lambda i:np.hypot(B[i][0]+B[i][3]/2-c[0]-0,B[i][1]+B[i][4]/2-c[1])-.3*B[i][3]*B[i][4])
def cands(s,kr):
    R=[]
    for k in kr:
        S=set(arms(k)[s])
        for w,h in((2,2),(2,3),(3,2),(2,4),(4,2)):
            for x in range(4,68-w+1):
                for y in range(4,68-h+1):
                    if V[x:x+w,y:y+h,:k].any():continue
                    c=[(a,b) for a in range(x,x+w) for b in range(y,y+h) if (a,b) in S]
                    if len(c)>=2:
                        e=exits(x,y,w,h,k)
                        if e:R.append((len(c),k,x,y,w,h,e,c))
    return R
def job(a):
    u,s,pr=a;r=lp(u,centre_brick(u,s),pr);return a[0],s,[p[1] for p in pr],r[1]
if __name__=='__main__':
    T=[]
    for s in(0,1):
        R=cands(s,range(12,45))
        by={}
        for r in R:
            if r[1] not in by or r[0]>by[r[1]][0] or (r[0]==by[r[1]][0] and r[4]*r[5]>by[r[1]][4]*by[r[1]][5]):by[r[1]]=r
        print('arm',s,[(k,)+v[:1]+v[2:7] for k,v in sorted(by.items())])
        for u in(26,35,44):
            T.append((u,s,()))
            for k in sorted(by):
                if k<=u and k%5 in(0,3) and k>=u-16:T.append((u,s,((by[k][7],k),)))
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job,T):print(*r,flush=True)
