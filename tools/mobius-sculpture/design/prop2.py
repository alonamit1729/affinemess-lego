from prop import *
from concurrent.futures import ProcessPoolExecutor
lo=dict(low)
for x,y,z,w,h in H:
    for i in range(w):
        for j in range(h):lo[x+i,y+j]=min(lo.get((x+i,y+j),99),z)
C=[]
for x in range(22,54):
    for y in range(46,58):
        for w,h in((4,2),(2,4)):
            c=[(x+i,y+j) for i in range(w) for j in range(h)];l=[lo.get(p,99) for p in c];k=min(l)
            if 7<=k<=17 and l.count(k)>=2:C.append((l.count(k),k,x,y,w,h))
C.sort(key=lambda c:(-c[0],c[1]))
import collections
by=collections.defaultdict(list)
for c in C:by[c[1]].append(c)
E13=(42,54);E17=(52,54)
def f(c):
    n,k,x,y,w,h=c;p=[([(x+i,y+j) for i in range(w) for j in range(h)],k)]
    return c,[state(u,P,5,p) for u,P in((13,E13),(17,E17)) if u>=k]
if __name__=='__main__':
    for k in sorted(by):print(k,by[k][:5])
    J=[c for k in by for c in by[k][:3]]
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(f,J):print(*r,flush=True)
