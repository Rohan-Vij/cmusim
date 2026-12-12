# Fit the grid angle and edges of the main block and the low NW block from the raw lidar.
import math, sys
import numpy as np
P = np.load("blender/reference/schenley_place/src/_pts.npy")
z = P[:, 2]
# world-space prefilter: around the building centre
cx, cy = -673.0, 262.0
near = np.hypot(P[:, 0] - cx, P[:, 1] - cy) < 42
def frame(th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return P[:, 0] * c + P[:, 1] * s, -P[:, 0] * s + P[:, 1] * c
res = []
for th in np.arange(42.0, 47.01, 0.1):
    u, v = frame(th)
    m = near & (z > 43.5)
    uu, vv = u[m], v[m]
    w = (np.percentile(uu, 99.7) - np.percentile(uu, 0.3)) * (np.percentile(vv, 99.7) - np.percentile(vv, 0.3))
    res.append((w, th))
res.sort(); print("min-area th", [(round(a, 1), round(b, 1)) for a, b in res[:4]])
th = float(sys.argv[1]) if len(sys.argv) > 1 else res[0][1]
u, v = frame(th)
print("TH", th)
def pct(m, label):
    uu, vv = u[m], v[m]
    print(label, "n", m.sum(), "u %.2f %.2f %.2f .. %.2f %.2f %.2f | v %.2f %.2f %.2f .. %.2f %.2f %.2f" % (
        *np.percentile(uu, [0, 0.5, 2, 98, 99.5, 100]), *np.percentile(vv, [0, 0.5, 2, 98, 99.5, 100])))
pct(near & (z > 43.5), "main>43.5")
pct(near & (z > 27.8) & (z < 30.5), "27.8-30.5")
np.save("blender/reference/schenley_place/src/_uv.npy", np.stack([u, v, z], 1))
