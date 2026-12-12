# ray-march the eave edge on a 0.4 m min-z raster: walk out from r0 while the canopy keeps descending;
# python src/ray.py cx cy step
import sys, numpy as np
P = np.load("src/_pts.npy")
cx, cy, st = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
c = 0.4; x0, y0 = cx - 16, cy - 16; n = int(32 / c)
G = np.full((n, n), np.inf)
m = (np.abs(P[:, 0] - cx) < 16) & (np.abs(P[:, 1] - cy) < 16)
for x, y, z in P[m]:
    i, j = int((x - x0) / c), int((y - y0) / c)
    if 0 <= i < n and 0 <= j < n: G[j, i] = min(G[j, i], z)
def g(x, y):
    i, j = int((x - x0) / c), int((y - y0) / c)
    # 3x3 min to bridge sparse cells
    return G[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2].min()
res = []
for b in np.arange(0, 360, st):
    th = np.radians(b); r = 6.0; last = g(cx + r * np.sin(th), cy + r * np.cos(th)); edge = None; lowz = last
    while r < 14:
        r += 0.1
        z = g(cx + r * np.sin(th), cy + r * np.cos(th))
        if not np.isfinite(z) or z > lowz + 0.6:   # empty, or a tree crown rising above the canopy
            edge = r - 0.25; break                    # 3x3 min bridges ~0.4 m past the last return
        lowz = min(lowz, z)
    res.append((b, edge, lowz))
    print(f"{b:5.0f} edge {edge if edge is None else round(edge,2)} lowz {lowz:.2f}")
np.save("src/_edge.npy", np.array([(b, e if e else np.nan, z) for b, e, z in res]))
