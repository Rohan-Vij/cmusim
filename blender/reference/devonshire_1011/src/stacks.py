"""Returns standing > 0.4 m above the roof envelope (chimneys, dormers) and near-house tall returns."""
import sys, numpy as np
sys.path.insert(0,'blender/reference/devonshire_1011/src')
from fit import u,v,z,box
FW=(-146.964,1.0199); FE=(188.831,-1.0454); MS=(-180.050,0.9805); MN=(221.182,-0.9997); WS=(-183.375,0.9968); WN=(214.680,-0.9983)
front=np.minimum(FW[0]+FW[1]*u, FE[0]+FE[1]*u)
main=np.minimum(MS[0]+MS[1]*v, MN[0]+MN[1]*v)
wing=np.minimum(WS[0]+WS[1]*v, WN[0]+WN[1]*v)
inF=box(158.2,166.9,197.0,206.6); inM=box(162,170.9,198.4,206.0); inW=box(170.5,177.2,195.5,203.4)
env=np.where(inF,front,-99); env=np.maximum(env,np.where(inM,main,-99)); env=np.maximum(env,np.where(inW,wing,-99))
d=z-env
m=(env>0)&(d>0.4)&(d<4)
import collections
cells=collections.defaultdict(list)
for i in np.where(m)[0]: cells[(round(u[i]*2)/2,round(v[i]*2)/2)].append((z[i],d[i]))
for k in sorted(cells, key=lambda k:(-k[1],k[0])):
    zz=[a for a,b in cells[k]]; dd=[b for a,b in cells[k]]
    print(f'u {k[0]:6.1f} v {k[1]:6.1f} n {len(zz):3d} z {min(zz):.2f}-{max(zz):.2f} above {min(dd):.2f}-{max(dd):.2f}')
