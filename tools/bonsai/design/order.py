import json,sys
from collections import Counter,defaultdict
import numpy as np
D=json.load(open('h7.json'));B=D['parts'];E=D['E'];N=len(B)
G={'#237841','#184632'}
def green(p):return p['z']>=20 and (p['t'] in('oval','2423','clip','box') and p['c'] in G)
gr=[i for i in range(N) if green(B[i])];S=set(gr);f=list(range(N))
def g(a):
    while f[a]!=a:f[a]=f[f[a]];a=f[a]
    return a
for a,b,*_ in E:
    if a in S and b in S:f[g(a)]=g(b)
R=defaultdict(list)
for i in gr:R[g(i)].append(i)
R=sorted(R.values(),key=lambda r:min(B[i]['z'] for i in r))
print('rosettes',len(R),Counter(len(r) for r in R))
info=[]
for r in R:
    s=set(r);z=min(B[i]['z'] for i in r);att=[(a,b) for a,b,*_ in E if (a in s)!=(b in s)];below=[(a,b) for a,b in att if b in s];above=[(a,b) for a,b in att if a in s]
    info.append((z,len(r),sum(B[i]['t']=='clip' for i in r),len(below),len(above),min(B[b]['z'] for a,b in below) if below else None))
print(info)
main=[i for i in range(N) if i not in S];M=set(main)
bel=defaultdict(list);ab=defaultdict(list)
for a,b,*_ in E:bel[b].append(a);ab[a].append(b)
hang=[i for i in main if B[i]['z']>0 and not bel[i]];print('main',len(main),'hang',len(hang),Counter(B[i]['z'] for i in hang))
# layers by count
c=Counter(B[i]['z'] for i in main);print(sorted(c.items()))
# connectivity by layer: main parts with z<=k not joined to the pot yet
for k in range(20,max(c)+1):
    ids=[i for i in main if B[i]['z']<=k];q=[i for i in ids if B[i]['z']==0];seen=set(q)
    ok=set(ids)
    while q:
        a=q.pop()
        for b in bel[a]+ab[a]:
            if b in ok and b not in seen:seen.add(b);q.append(b)
    un=[i for i in ids if i not in seen]
    if un:print(k,'unjoined',len(un),end='; ')

print()
def joined(ids):
    ok=set(ids);q=[i for i in ids if B[i]['z']==0];seen=set(q)
    while q:
        a=q.pop()
        for b in bel[a]+ab[a]:
            if b in ok and b not in seen:seen.add(b);q.append(b)
    return seen
Z=max(c);on={}      # layer at which each main part becomes part of the tree
prev=set()
subs=[]
for k in range(Z+1):
    j=joined([i for i in main if B[i]['z']<=k])
    new=j-prev
    late=[i for i in new if B[i]['z']<k]
    if late:
        L=set(late);h=list(late);comp=[]
        while L:
            q=[L.pop()];co=[q[0]]
            while q:
                a=q.pop()
                for b in bel[a]+ab[a]:
                    if b in L:L.discard(b);q.append(b);co.append(b)
            comp.append(co)
        for co in comp:
            hold={b for a in co for b in ab[a] if b in new and B[b]['z']==k}; both=[b for b in hold if any(x in prev for x in bel[b])]
            subs.append((k,min(B[i]['z'] for i in co),len(co),len(hold),len(both)))
    for i in new:on[i]=k
    prev=j
print('late comps (join layer, bottom, size, plates on top of it, of which also on the tree):');print([s for s in subs if s[2]>1]);print('single',sum(s[2]==1 for s in subs))
# is anything of trunk/branches above a cluster's rigid cells?
top={}
for i in main:
    for c_ in B[i]['cells']:top.setdefault(tuple(c_),[]).append(B[i]['z'])
bl=[]
for n,r in enumerate(R):
    z1=max(B[i]['z'] for i in r);cs={tuple(c_) for i in r for c_ in B[i]['cells']}
    ups=[z for c_ in cs for z in top.get(c_,[]) if z>B[r[0]]['z']]
    if ups:bl.append((n,min(B[i]['z'] for i in r),z1,min(ups)))
print('blocked clusters',len(bl),bl)

print('----')
prev=set()
for k in range(Z+1):
    new={i for i in main if on[i]==k};late={i for i in new if B[i]['z']<k}
    L=set(late)
    while L:
        q=[L.pop()];co=[q[0]]
        while q:
            a=q.pop()
            for b in bel[a]+ab[a]:
                if b in L:L.discard(b);q.append(b);co.append(b)
        if len(co)<5:continue
        z0=min(B[i]['z'] for i in co);print('comp',len(co),'z',z0,'join',k)
        for z in range(z0,k):
            it=[i for i in co if B[i]['z']==z];print('  z',z,[(B[i]['x'],B[i]['y'],B[i]['w'],B[i]['h'],'HANG' if not bel[i] else '') for i in it])
        for z in (z0,):
            for i in co:
                if B[i]['z']==z:
                    print('   under',B[i]['x'],B[i]['y'],{c_ :max([zz for zz in [B[m]['z']+B[m]['H'] for m in main if tuple(c_) in map(tuple,B[m]['cells'])] if zz<=z] or [0]) for c_ in map(tuple,B[i]['cells'])})
