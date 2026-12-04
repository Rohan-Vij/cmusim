# Fit a plane to the upper points of a rooftop dish: usage dish.py u0 u1 v0 v1 zmin
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/wqed/src/_pts.npy")
TH = 1.30
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
u0, u1, v0, v1, zmin = [float(a) for a in sys.argv[1:6]]
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= zmin)
Q = np.c_[u[m], v[m], z[m]]
cen = Q.mean(0)
_, sv, vt = np.linalg.svd(Q - cen)
n = vt[2]
if n[2] < 0: n = -n
tilt = math.degrees(math.acos(n[2]))
az = math.degrees(math.atan2(n[0], n[1])) % 360   # grid azimuth of the face normal (0 = +v)
d = Q - cen
inpl = d - np.outer(d @ n, n)
r = np.percentile(np.linalg.norm(inpl, axis=1), 97)
print("n", len(Q), "centre", np.round(cen, 2), "normal", np.round(n, 3), "tilt", round(tilt, 1), "az", round(az, 1),
      "radius", round(r, 2), "planar rms", round(float(np.sqrt(((d @ n) ** 2).mean())), 2), "zmax", Q[:, 2].max())
