# sec.py TH ax a0 a1 b0 b1 step : along axis ax (u|v) from a0..a1 in slices of step, for other axis in b0..b1: n, max z, p90 z, extreme other-axis
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/the_atrium/src/_pts.npy")
TH=float(sys.argv[1]); ax=sys.argv[2]; a0,a1,b0,b1,st=[float(x) for x in sys.argv[3:8]]
zlo=float(sys.argv[8]) if len(sys.argv)>8 else -99
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
A,B=(u,v) if ax=='u' else (v,u)
m=(B>=b0)&(B<b1)&(z>=zlo)
for a in np.arange(a0,a1,st):
    mm=m&(A>=a)&(A<a+st)
    if mm.sum(): print(f"{a:8.1f} n{mm.sum():4d} zmax {z[mm].max():6.2f} p50 {np.median(z[mm]):6.2f} p10 {np.percentile(z[mm],10):6.2f} Bmin {B[mm].min():7.2f} Bmax {B[mm].max():7.2f}")
    else: print(f"{a:8.1f} -")
