# Lidar probes for the Tartans Pavilion massing (run from pipeline/: uv run python ../blender/reference/tartans_pavilion/src/probe.py <cmd> ...)
#   dsm x0 x1 y0 y1          DSM - 17.0 per 1 m cell, coded 0-9a-z at 0.5 m steps ('.' below 0.5 m)
#   pts x0 x1 y0 y1 cell     max raw point z per cell, same coding (base 17.0, step 0.5)
#   stat x0 x1 y0 y1         raw point z percentiles in a box
import json, sys
import numpy as np
R = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/tartans_pavilion/ref.json"))
P = np.array(R["points"]).reshape(-1, 3)
codes = "0123456789abcdefghijklmnopqrstuvwxyz"
def code(h, base=17.0, step=0.5):
    if np.isnan(h): return " "
    if h < base + 0.5: return "."
    return codes[min(35, int((h - base) / step))]
cmd = sys.argv[1]
a = [float(x) for x in sys.argv[2:]]
if cmd == "dsm":
    d = R["dsm"]; nx = d["nx"]; Z = np.array(d["z"]).reshape(d["ny"], nx)
    x0, x1, y0, y1 = a
    print("      " + "".join(str(int(d["x0"] + i) % 10) for i in range(nx) if x0 <= d["x0"] + i <= x1))
    for j in range(d["ny"] - 1, -1, -1):
        y = d["y0"] + j
        if not (y0 <= y <= y1): continue
        print(f"{y:6.0f} " + "".join(code(Z[j, i]) for i in range(nx) if x0 <= d["x0"] + i <= x1))
elif cmd == "pts":
    x0, x1, y0, y1, c = a
    m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
    nx, ny = int((x1 - x0) / c), int((y1 - y0) / c)
    G = np.full((ny, nx), np.nan)
    for x, y, z in P[m]:
        i, j = int((x - x0) / c), int((y - y0) / c)
        if np.isnan(G[j, i]) or z > G[j, i]: G[j, i] = z
    for j in range(ny - 1, -1, -1):
        print(f"{y0 + j * c:7.1f} " + "".join(code(h) for h in G[j]))
elif cmd == "stat":
    x0, x1, y0, y1 = a
    m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
    z = P[m, 2]
    print(len(z), np.percentile(z, [0, 5, 25, 50, 75, 95, 100]).round(2) if len(z) else "")
# --- frame R (Resnik's grid, TH = -15.9 deg): u = x cos + y sin, v = -x sin + y cos ---
import math
TH = math.radians(-15.9)
CR, SR = math.cos(TH), math.sin(TH)
def to_uv(x, y): return x * CR + y * SR, -x * SR + y * CR
U = P[:, 0] * CR + P[:, 1] * SR
Vv = -P[:, 0] * SR + P[:, 1] * CR
if cmd == "fp":
    for ring in R["footprint"]:
        for x, y in ring: print(f"({x:.2f},{y:.2f}) -> u {to_uv(x, y)[0]:.2f} v {to_uv(x, y)[1]:.2f}")
elif cmd == "uvgrid":     # u0 u1 v0 v1 cell [base step]
    u0, u1, v0, v1, c = a[:5]
    base, step = (a[5], a[6]) if len(a) > 6 else (17.0, 0.5)
    m = (U >= u0) & (U < u1) & (Vv >= v0) & (Vv < v1)
    nu, nv = int(round((u1 - u0) / c)), int(round((v1 - v0) / c))
    G = np.full((nv, nu), np.nan)
    for uu, vv, z in zip(U[m], Vv[m], P[m, 2]):
        i, j = min(nu - 1, int((uu - u0) / c)), min(nv - 1, int((vv - v0) / c))
        if np.isnan(G[j, i]) or z > G[j, i]: G[j, i] = z
    print("        " + "".join(str(int(u0 + i * c) % 10) if abs((u0 + i * c) % 5) < 1e-6 else " " for i in range(nu)))
    for j in range(nv - 1, -1, -1):
        print(f"{v0 + j * c:7.1f} " + "".join(code(h, base, step) for h in G[j]))
elif cmd == "vprof":      # u0 u1 v0 v1 dv : percentiles of z per v strip
    u0, u1, v0, v1, dv = a
    v = v0
    while v < v1:
        m = (U >= u0) & (U < u1) & (Vv >= v) & (Vv < v + dv)
        z = P[m, 2]
        print(f"v {v:7.2f} n {len(z):4d} " + (" ".join(f"{q:6.2f}" for q in np.percentile(z, [5, 25, 50, 75, 95])) if len(z) else ""))
        v += dv
elif cmd == "uprof":      # u0 u1 v0 v1 du
    u0, u1, v0, v1, du = a
    u = u0
    while u < u1:
        m = (U >= u) & (U < u + du) & (Vv >= v0) & (Vv < v1)
        z = P[m, 2]
        print(f"u {u:7.2f} n {len(z):4d} " + (" ".join(f"{q:6.2f}" for q in np.percentile(z, [5, 25, 50, 75, 95])) if len(z) else ""))
        u += du
