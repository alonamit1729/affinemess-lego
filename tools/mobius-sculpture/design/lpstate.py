"""python3 lpstate.py name layer|- newton sec : best-case largest stud pull (rigid bricks, table only pushes); bricks that hang wait for the layer above"""
import sys,json,lp,spr
n,u,F,tl=sys.argv[1],None if sys.argv[2]=='-' else int(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4])
D=json.load(open(n+'.json'))
if u is not None:
    H={tuple(h) for h in D['hang'] if h[2]>=u};D['B']=[b for b in D['B'] if b[2]<=u and tuple(b) not in H]
m='/tmp/%s_%s_%d'%(n.split('/')[-1],u,F);json.dump(D,open(m+'.json','w'))
print(*lp.solve(m,u,(spr.tip(m,u)[0],F) if F else None,tl=tl)[1:])
