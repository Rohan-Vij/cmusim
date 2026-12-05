# analysis helper: ascii occupancy grid (0.5 m) of a z band around a point; not part of the model
import sys, numpy as np
from uvgrid import U,V,Z
uc,vc,zlo,zhi=map(float,sys.argv[1:5]); R=float(sys.argv[5]) if len(sys.argv)>5 else 8
c=0.5; n=int(2*R/c)
m=(Z>zlo)&(Z<zhi)&(np.abs(U-uc)<R)&(np.abs(V-vc)<R)
g=np.zeros((n,n),int)
i=((U[m]-uc+R)/c).astype(int); j=((V[m]-vc+R)/c).astype(int)
np.add.at(g,(np.clip(j,0,n-1),np.clip(i,0,n-1)),1)
print('u from',uc-R,'to',uc+R,'step .5; v rows top=',vc+R)
for r in range(n-1,-1,-1):
    print(f'{vc-R+r*c:6.1f} '+''.join('#' if g[r,k] else '.' for k in range(n)))
