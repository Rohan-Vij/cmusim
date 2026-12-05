# analysis helper: per row, the u-gaps (no points with z>zlo) inside the building; not part of the model
import sys, numpy as np
from uvgrid import U,V,Z
zlo=float(sys.argv[1]); v0,v1,st=map(float,sys.argv[2:5]); col=len(sys.argv)>5
A,B=(V,U) if col else (U,V)
for k in np.arange(v0,v1,st):
    lo,hi=((170,270) if col else (-480,-388)); m=(Z>zlo)&(B>=k)&(B<k+st)&(A>lo)&(A<hi)
    x=np.sort(A[m]); d=np.diff(x); g=np.nonzero(d>1.2)[0]
    print(f'{k:6.1f} '+'  '.join(f'[{x[i]:.2f},{x[i+1]:.2f}]' for i in g))
