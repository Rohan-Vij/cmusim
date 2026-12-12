# Max-z map of raw points in grid G (TH=5.5, O=(-445,-35)), 1 m cells, tenths dropped. Args: u0 u1 v0 v1 [step]
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/pps_admin_building/src/_pts.npy")
TH, OX, OY = 5.5, -445.0, -35.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
x, y, z = P.T
u = (x - OX) * c + (y - OY) * s
v = -(x - OX) * s + (y - OY) * c
u0, u1, v0, v1 = map(float, sys.argv[1:5])
st = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
nu, nv = int((u1 - u0) / st), int((v1 - v0) / st)
M = np.full((nv, nu), np.nan)
iu = ((u - u0) / st).astype(int); iv = ((v - v0) / st).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv) & (u >= u0) & (v >= v0)
for a, b, h in zip(iv[m], iu[m], z[m]):
    if not (M[a, b] >= h): M[a, b] = h
print("      " + "".join("%4d" % round(u0 + i * st) for i in range(0, nu, 1)))
for j in range(nv - 1, -1, -1):
    print("%6.1f" % (v0 + j * st) + "".join("   ." if np.isnan(q) else "%4.0f" % q for q in M[j]))
