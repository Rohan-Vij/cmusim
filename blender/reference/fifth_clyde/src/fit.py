# Edge fitting in the building grid. usage: fit.py angle   -> prints rotated roof-point grid (0.5 m) & edge stats
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/fifth_clyde/src/_pts.npy")
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 5.55
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
mode = sys.argv[2] if len(sys.argv) > 2 else "grid"
if mode == "grid":
    cell = 0.5
    u0, u1, v0, v1 = [float(a) for a in sys.argv[3:7]]
    nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
    m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    G = np.full((nv, nu), np.nan)
    for a, b, h in zip(u[m], v[m], z[m]):
        i, j = int((a - u0) / cell), int((b - v0) / cell)
        G[j, i] = h if np.isnan(G[j, i]) else max(G[j, i], h)
    chars = " .:-=+*#%@"
    for j in range(nv - 1, -1, -1):
        row = ""
        for val in G[j]:
            if np.isnan(val): row += " "
            elif val < 20: row += "."
            else:
                # 20..30 -> digit = int(val-20) ; letters for sub-25
                row += "0123456789ABCDEF"[min(15, max(0, int(round((val - 22) * 2))))]
        print(f"{v0 + j * cell:7.1f} {row}")
    print("u from", u0, "step", cell)
elif mode == "edge":
    # edge stats: axis (u|v), side (min|max), range of other axis, z range
    ax, side, a0, a1, zlo, zhi = sys.argv[3], sys.argv[4], *[float(x) for x in sys.argv[5:9]]
    A, B = (u, v) if ax == "u" else (v, u)
    lo, hi = float(sys.argv[9]), float(sys.argv[10])  # search window on axis
    m = (B >= a0) & (B < a1) & (z >= zlo) & (z < zhi) & (A >= lo) & (A < hi)
    vals = []
    for b in np.arange(a0, a1, 1.0):
        mm = m & (B >= b) & (B < b + 1)
        if mm.sum():
            vals.append(A[mm].min() if side == "min" else A[mm].max())
    vals = np.array(vals)
    print("n", len(vals), "p10/50/90", np.round(np.percentile(vals, [10, 50, 90]), 2) if len(vals) else None)
if mode == "low":
    # low grid: max z over 0.5 m cells, printed as (z - base) rounded to int (0-9, '+' >9)
    cell = 0.5
    u0, u1, v0, v1, base = [float(a) for a in sys.argv[3:8]]
    nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
    m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    G = np.full((nv, nu), np.nan)
    for a, b, h in zip(u[m], v[m], z[m]):
        i, j = int((a - u0) / cell), int((b - v0) / cell)
        G[j, i] = h if np.isnan(G[j, i]) else max(G[j, i], h)
    for j in range(nv - 1, -1, -1):
        print(f"{v0 + j * cell:7.1f} " + "".join(" " if np.isnan(x) else ("+" if x - base > 9.5 else str(max(0, int(round(x - base))))) for x in G[j]))
if mode == "fine":
    # max z per 0.5 m cell, coded (z - base) / step -> 0-9 a-z
    cell = 0.5
    u0, u1, v0, v1, base, step = [float(a) for a in sys.argv[3:9]]
    nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
    m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    G = np.full((nv, nu), np.nan)
    for a, b, h in zip(u[m], v[m], z[m]):
        i, j = int((a - u0) / cell), int((b - v0) / cell)
        G[j, i] = h if np.isnan(G[j, i]) else max(G[j, i], h)
    code = "0123456789abcdefghijklmnopqrstuvwxyz"
    for j in range(nv - 1, -1, -1):
        print(f"{v0 + j * cell:7.1f} " + "".join(" " if np.isnan(x) else ("_" if x < base else code[min(35, int((x - base) / step))]) for x in G[j]))
    print("        " + "".join("|" if abs((u0 + i * cell) % 5) < 1e-6 else " " for i in range(nu)), "u from", u0)
