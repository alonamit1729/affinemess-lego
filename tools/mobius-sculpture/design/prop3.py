import sys
from prop import *
from concurrent.futures import ProcessPoolExecutor
lo=dict(low)
for x,y,z,w,h in H:
    for i in range(w):
        for j in range(h):lo[x+i,y+j]=min(lo.get((x+i,y+j),99),z)
prop=lambda c:[([(c[2]+i,c[3]+j) for i in range(c[4]) for j in range(c[5])],c[1])]
def cands():
    C=[]
    for x in range(22,56):
        for y in range(46,59):
            for w,h in((4,2),(2,4)):
                c=[(x+i,y+j) for i in range(w) for j in range(h)];k=min(lo.get(p,99) for p in c)
                n=sum(low.get(p,99)==k for p in c)          # studs of properly standing bricks in layer k
                if 9<=k<=17 and n>=2:C.append((n,k,x,y,w,h))
    return sorted(C,key=lambda c:(c[1],-c[0],-c[2]))
if __name__=='__main__':
    for c in cands():print(c,end=' ')
