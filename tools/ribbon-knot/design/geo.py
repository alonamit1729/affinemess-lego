import numpy as np,json
from knot import *
from scipy.spatial import ConvexHull
V=np.load('V.npy');Z=V.shape[2]
print('slices per layer',[ndi.label(V[:,:,z],ST4)[1] for z in range(Z)])
i=np.argwhere(V);print('extent studs',i.min(0),i.max(0)+1)
c=(i+.5).mean(0);f=np.argwhere(V[:,:,0]);H=ConvexHull(np.concatenate([f,f+1,f+[0,1],f+[1,0]]))
m=-(H.equations[:,:2]@c[:2]+H.equations[:,2]).max();h=c[2]*1.2
B=json.load(open('bricks.json'))['B'];mass={(1,1):.43,(1,2):.81,(1,3):1.19,(1,4):1.57,(1,6):2.28,(1,8):3.03,(2,2):1.15,(2,3):1.65,(2,4):2.16,(2,6):3.23,(2,8):4.3}
kg=sum(mass[tuple(sorted(b[3:5]))] for b in B)/1000
print('com',c[:2],'height studs',h,'margin studs',m,'tip angle',np.degrees(np.arctan(m/h)),'kg',kg,'side push at top N',kg*9.81*m/(Z*1.2))
