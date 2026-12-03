# Stats / raw points in a G box: pick.py u0 u1 v0 v1 [z0 z1] [list]
import math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/greek_house_27630242/src/_pts.npy")
TH = -24.2
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
a = list(map(float, sys.argv[1:5]))
z0, z1 = (float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (-1e9, 1e9)
m = (u >= a[0]) & (u < a[1]) & (v >= a[2]) & (v < a[3]) & (z >= z0) & (z < z1)
print("n", m.sum())
if m.sum():
    print("z pcts 5/25/50/75/95:", np.round(np.percentile(z[m], [5, 25, 50, 75, 95]), 2))
    print("u range", round(u[m].min(), 2), round(u[m].max(), 2), "v range", round(v[m].min(), 2), round(v[m].max(), 2))
if "list" in sys.argv:
    for i in np.argsort(u[m]):
        print(round(u[m][i], 2), round(v[m][i], 2), round(z[m][i], 2))
if "hu" in sys.argv:   # histogram along u, 0.25 m
    for b in np.arange(a[0], a[1], 0.25):
        k = m & (u >= b) & (u < b + 0.25)
        if k.any(): print(f"u {b:7.2f} n {k.sum():4d} z {np.percentile(z[k],50):6.2f} max {z[k].max():6.2f} min {z[k].min():6.2f}")
if "hv" in sys.argv:
    for b in np.arange(a[2], a[3], 0.25):
        k = m & (v >= b) & (v < b + 0.25)
        if k.any(): print(f"v {b:7.2f} n {k.sum():4d} z {np.percentile(z[k],50):6.2f} max {z[k].max():6.2f} min {z[k].min():6.2f}")
