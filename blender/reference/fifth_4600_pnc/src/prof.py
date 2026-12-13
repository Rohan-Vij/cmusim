# Writes src/_pts.npy (u, v, Z) in grid G and prints a max-Z map (lidar points), or the DSM with "dsm".
#   python prof.py [res] [U0 U1 V0 V1] [zmin] [dsm|dem]
# Grid G: origin O = (-279.23, 160.42) (OSM SW corner), rotated TH = 5.5 deg.
#   u = dx cos + dy sin (+u = east, toward S Craig St); v = -dx sin + dy cos (+v = north, toward Fifth Ave).
#   Heights are absolute Z (NAVD88 - 272).
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY, TH = -279.23, 160.42, 5.5
d = json.load(open(ROOT + "/blender/reference/fifth_4600_pnc/ref.json"))
P = np.array(d["points"], float).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def G(x, y):
    dx, dy = x - OX, y - OY
    return dx * c + dy * s, -dx * s + dy * c
u, v = G(P[:, 0], P[:, 1])
A = np.stack([u, v, P[:, 2]], 1)
np.save(ROOT + "/blender/reference/fifth_4600_pnc/src/_pts.npy", A)
fp = d["footprint"][0]
print("OSM footprint G:", [tuple(round(float(t), 2) for t in G(x, y)) for x, y in fp])
args = [a for a in sys.argv[1:] if a not in ("dsm", "dem")]
mode = "dsm" if "dsm" in sys.argv else "dem" if "dem" in sys.argv else "pts"
res = float(args[0]) if args else 0.5
U0, U1, V0, V1 = (map(float, args[1:5]) if len(args) > 4 else (-4, 28, -4, 50))
zmin = float(args[5]) if len(args) > 5 else -99
if mode == "pts":
    m = (u >= U0) & (u < U1) & (v >= V0) & (v < V1) & (P[:, 2] >= zmin)
    S = A[m]
else:
    g = d[mode]; Z = np.array(g["z"], float).reshape(g["ny"], g["nx"])
    xs = g["x0"] + (np.arange(g["nx"]) + 0.5) * g["cell"]; ys = g["y0"] + (np.arange(g["ny"]) + 0.5) * g["cell"]
    X, Y = np.meshgrid(xs, ys); uu, vv = G(X, Y)
    S = np.stack([uu.ravel(), vv.ravel(), Z.ravel()], 1)
    S = S[(S[:, 0] >= U0) & (S[:, 0] < U1) & (S[:, 1] >= V0) & (S[:, 1] < V1)]
nu, nv = int(round((U1-U0)/res)), int(round((V1-V0)/res))
grid = np.full((nv, nu), np.nan)
for (uu, vv, hh) in S:
    i, j = int((uu-U0)/res), int((vv-V0)/res)
    if i >= nu or j >= nv: continue
    if np.isnan(grid[j, i]) or hh > grid[j, i]:
        grid[j, i] = hh
print(mode, "max Z per cell; rows v desc; cols u from", U0)
print("      " + "".join(f"{U0+i*res:>5.1f}" for i in range(0, nu)))
for j in range(nv-1, -1, -1):
    print(f"{V0+j*res:6.1f}" + "".join("    ." if np.isnan(x) else f"{x:5.1f}" for x in grid[j]))
