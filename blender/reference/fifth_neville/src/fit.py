# Lidar analysis in the building grid G (rotated TH deg CCW). usage:
#   fit.py grid u0 u1 v0 v1 [zbase]   -> max-z map, 0.5 m cells; char = round((z - zbase)), '+' > 35
#   fit.py edge u|v min|max a0 a1 zlo zhi lo hi -> per-1 m slice extreme of the axis
#   fit.py hist u0 u1 v0 v1 zlo zhi   -> z histogram (0.25 m bins)
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/fifth_neville/src/_pts.npy")
TH = 5.70
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
mode = sys.argv[1]
if mode == "grid":
    cell = 0.5
    u0, u1, v0, v1 = [float(a) for a in sys.argv[2:6]]
    zb = float(sys.argv[6]) if len(sys.argv) > 6 else 4.0
    nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
    m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    G = np.full((nv, nu), np.nan)
    for a, b, h in zip(u[m], v[m], z[m]):
        i, j = int((a - u0) / cell), int((b - v0) / cell)
        G[j, i] = h if np.isnan(G[j, i]) else max(G[j, i], h)
    al = "0123456789abcdefghijklmnopqrstuvwxyz"
    for j in range(nv - 1, -1, -1):
        row = "".join(" " if np.isnan(x) else al[min(35, max(0, int(round(x - zb))))] for x in G[j])
        print(f"{v0 + j * cell:7.1f} {row}")
    print("u from", u0, "step", cell, "char = z -", zb)
elif mode == "edge":
    ax, side = sys.argv[2], sys.argv[3]
    a0, a1, zlo, zhi, lo, hi = [float(x) for x in sys.argv[4:10]]
    A, B = (u, v) if ax == "u" else (v, u)
    m = (B >= a0) & (B < a1) & (z >= zlo) & (z < zhi) & (A >= lo) & (A < hi)
    vals = []
    for b in np.arange(a0, a1, 1.0):
        mm = m & (B >= b) & (B < b + 1)
        if mm.sum():
            vals.append(A[mm].min() if side == "min" else A[mm].max())
    vals = np.array(vals)
    print("n", len(vals), "p10/50/90", np.round(np.percentile(vals, [10, 50, 90]), 2) if len(vals) else None)
    print(np.round(vals, 2))
elif mode == "hist":
    u0, u1, v0, v1, zlo, zhi = [float(x) for x in sys.argv[2:8]]
    m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= zlo) & (z < zhi)
    h, e = np.histogram(z[m], bins=np.arange(zlo, zhi + 0.25, 0.25))
    for k, n in zip(e, h):
        if n: print(f"{k:6.2f} {n}")
    if m.sum(): print("n", m.sum(), "p5/50/95", np.round(np.percentile(z[m], [5, 50, 95]), 2))
