# analysis helper: extents of points in a z band, per row (v) or column (u); not part of the model
import sys, numpy as np
from uvgrid import U,V,Z
zlo,zhi=float(sys.argv[1]),float(sys.argv[2]); mode=sys.argv[3]; a,b,st=map(float,sys.argv[4:7])
lim=(float(sys.argv[7]),float(sys.argv[8])) if len(sys.argv)>8 else (-1e9,1e9)
m0=(Z>zlo)&(Z<zhi)
for k in np.arange(a,b,st):
    if mode=='row': m=m0&(V>=k)&(V<k+st)&(U>lim[0])&(U<lim[1]); q=U[m]
    else: m=m0&(U>=k)&(U<k+st)&(V>lim[0])&(V<lim[1]); q=V[m]
    if len(q)>3: print(f'{k:7.1f} n{len(q):4d} min {np.sort(q)[1]:8.2f} max {np.sort(q)[-2]:8.2f}')
