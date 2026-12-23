from cand2 import *
def bestc(s,k):
    R=[r for r in cands(s,[k])];return max(R,key=lambda r:(r[0],r[4]*r[5]))
def top_brick(u):
    L,n=ndi.label(V[:,:,u]);l=L[tuple(np.argwhere(L)[0])];c=np.argwhere(L==l);m=c.mean(0)+.5
    return min({ow[tuple(map(int,q))+(u,)] for q in c},key=lambda i:np.hypot(B[i][0]+B[i][3]/2-m[0],B[i][1]+B[i][4]/2-m[1]))
def job(a):
    kind,u,s,ks=a
    pr=[(bestc(t,k)[7],k) for t,k in ks]
    b=centre_brick(u,s) if kind=='arm' else top_brick(u)
    return a,lp(u,b,pr)[1]
if __name__=='__main__':
    T=[('arm',44,s,p) for p in (((0,35),),((1,20),),((0,35),(1,20)),((0,39),(1,20)),((0,34),(1,16)),((0,37),(1,20))) for s in (0,1)]
    T+=[('arm',39,s,((0,35),(1,20))) for s in(0,1)]+[('arm',30,s,((1,20),)) for s in(0,1)]
    T+=[('top',u,0,()) for u in(47,49,52)]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job,T):print(*r,flush=True)
