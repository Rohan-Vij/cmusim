# Stats of raw lidar points in a G box: python pick.py u0 u1 v0 v1 [z0 z1] [list]
import math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/greek_house_27630262/src/_pts.npy")
TH = -23.7
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
u0, u1, v0, v1 = map(float, sys.argv[1:5])
z0, z1 = (float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (-1e9, 1e9)
m = (u >= u0) & (u <= u1) & (v >= v0) & (v <= v1) & (z >= z0) & (z <= z1)
if not m.any():
    print("none"); sys.exit()
zz = z[m]
print(f"n {m.sum()} z min {zz.min():.2f} p5 {np.percentile(zz,5):.2f} p50 {np.median(zz):.2f} p95 {np.percentile(zz,95):.2f} max {zz.max():.2f}  u {u[m].min():.2f}-{u[m].max():.2f} v {v[m].min():.2f}-{v[m].max():.2f}")
if "list" in sys.argv:
    for i in np.argsort(-z[m])[:40]:
        print(f"  u {u[m][i]:.2f} v {v[m][i]:.2f} z {z[m][i]:.2f}")
