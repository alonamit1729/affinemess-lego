import json,sys,numpy as np,spr
from imp2 import pack
from spr import *
n=sys.argv[1];D=json.load(open(n+'.json'));H=[tuple(h) for h in D['hang']]
low={}
for x,y,z,w,h in D['B']:
    if (x,y,z,w,h) in H:continue
    for i in range(w):
        for j in range(h):low[x+i,y+j]=min(low.get((x+i,y+j),99),z)
hc={(h[0]+i,h[1]+j) for h in H for i in range(h[3]) for j in range(h[4])}
def state(u,pt,F,props):
    B=[b for b in D['B'] if b[2]<=u and not(b[2]==u and tuple(b) in H)];B.sort(key=lambda b:b[2]);B=[tuple(b) for b in B]
    ow={(b[0]+i,b[1]+j,b[2]):k for k,b in enumerate(B) for i in range(b[3]) for j in range(b[4])}
    top=[(abs(b[0]+b[3]/2-pt[0])+abs(b[1]+b[4]/2-pt[1]),k) for k,b in enumerate(B) if b[2]==u];k=min(top)[1];b=B[k]
    T,_,_=spr.solve(None,u,(k,F,(b[0]+b[3]/2,b[1]+b[4]/2)) if F else None,raw=True,data=(B,ow),props=props);return round(float(T.max()),1)
# candidates: 2x4 or 4x2 footprints whose cells mostly share the same lowest layer, no hanging bricks
C=[]
for x in range(15,75):
    for y in range(44,58):
        for w,h in((4,2),(2,4)):
            c=[(x+i,y+j) for i in range(w) for j in range(h)];l=[low.get(p,99) for p in c]
            k=min(l)
            if 6<=k<=19 and not any(p in hc for p in c) and l.count(k)>=4:C.append((l.count(k),k,x,y,w,h))
C.sort(reverse=True);print(len(C),C[:60])
if __name__=='__main__':
    ends={11:[(43,53),(72,43)],13:[(41,53),(72,46)],15:[(43,54),(71,49)],17:[(51,54),(62,53)]}
    for u in ends:print(u,[ [state(u,p,F,()) for F in(0,5,10)] for p in ends[u]])
