# Compact edge finder: outermost roof point per 0.5 m band (p-tile) and wall-return peak.
#   python edge2.py axis a0 a1 lo hi zr side(min|max)
import math, sys, numpy as np
P = np.load("_pts.npy"); TH = -24.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:,0]*c + P[:,1]*s; v = -P[:,0]*s + P[:,1]*c; z = P[:,2]
ax, a0, a1, lo, hi, zr = sys.argv[1], *map(float, sys.argv[2:7]); side = sys.argv[7]
zmax = float(sys.argv[8]) if len(sys.argv) > 8 else zr + 1.0
q, o = (u, v) if ax == "u" else (v, u)
m = (o >= a0) & (o <= a1) & (q >= lo) & (q <= hi)
roof = m & (z > zr) & (z < zmax)
ext = []
for b in np.arange(a0, a1, 0.5):
    k = roof & (o >= b) & (o < b + 0.5)
    if k.sum(): ext.append(q[k].min() if side == "min" else q[k].max())
wall = m & (z > 16.0) & (z < zr - 1.0)
h, e = np.histogram(q[wall], bins=np.arange(lo, hi + 0.1, 0.1))
pk = e[np.argsort(h)[-3:]]
print(f"{ax} {a0}-{a1}: roof edge per band {np.round(ext,2).tolist()}  median {np.median(ext) if ext else None:.2f}  wall peaks {np.round(pk,1).tolist()} ({sorted(h)[-3:]})")
