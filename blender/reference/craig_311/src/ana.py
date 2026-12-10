# Lidar helpers for craig_311 in grid G (rotated +5.05 deg CCW from world, the S Craig St grid shared with craig_center).
#   u = x cos + y sin (east, away from Craig St), v = -x sin + y cos (north).
# Usage: python ana.py map <cell> <u0> <u1> <v0> <v1> [max|med|min]   (ASCII heights, base-36 of floor(z - 4))
#        python ana.py box <u0> <u1> <v0> <v1>                          (z percentiles of points in a box)
#        python ana.py fp                                               (footprint + neighbours in G)
import json, math, os, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
D = ROOT + "/blender/reference/craig_311"
TH = math.radians(5.05); C, S = math.cos(TH), math.sin(TH)
def toG(x, y): return x * C + y * S, -x * S + y * C
cache = D + "/src/_pts.npy"
if not os.path.exists(cache):
    r = json.load(open(D + "/ref.json"))
    p = np.array(r["points"]).reshape(-1, 3)
    u, v = toG(p[:, 0], p[:, 1])
    np.save(cache, np.c_[u, v, p[:, 2]])
A = np.load(cache); u, v, z = A.T
cmd = sys.argv[1]
if cmd == "fp":
    r = json.load(open(D + "/ref.json"))
    for ring in r["footprint"]:
        print("footprint", [tuple(round(c, 2) for c in toG(*q)) for q in ring])
    for n in r["neighbors"]:
        ring = [toG(*q) for q in n["outer"]]
        us = [q[0] for q in ring]; vs = [q[1] for q in ring]
        if min(us) < -200 and max(us) > -280 and min(vs) < 120 and max(vs) > 20:
            print(n["id"], n.get("name", "")[:40], [tuple(round(c, 2) for c in q) for q in ring][:12])
elif cmd == "map":
    cell = float(sys.argv[2]); u0, u1, v0, v1 = map(float, sys.argv[3:7])
    stat = sys.argv[7] if len(sys.argv) > 7 else "max"
    nu, nv = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
    iu = np.floor((u - u0) / cell).astype(int); iv = np.floor((v - v0) / cell).astype(int)
    m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
    cells = {}
    for a, b, zz in zip(iu[m], iv[m], z[m]):
        cells.setdefault((a, b), []).append(zz)
    dig = "0123456789abcdefghijklmnopqrstuvwxyz"
    print("       " + "".join(("|" if abs(((u0 + i * cell) + 1000) % 5) < 1e-6 else " ") for i in range(nu)))
    for j in range(nv - 1, -1, -1):
        row = ""
        for i in range(nu):
            zs = cells.get((i, j))
            if not zs: row += " "; continue
            q = max(zs) if stat == "max" else float(np.median(zs)) if stat == "med" else min(zs)
            row += dig[min(35, max(0, int(q - 4)))]
        print("%7.2f %s" % (v0 + (j + 0.5) * cell, row))
    print("u0", u0, "cell", cell, "| marks every 5 m; digit = floor(z - 4)")
elif cmd == "box":
    u0, u1, v0, v1 = map(float, sys.argv[2:6])
    m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    zz = z[m]
    if len(zz) == 0: print("no points"); sys.exit()
    print("n", len(zz), "pct 5/10/25/50/75/90/95/max", [round(float(np.percentile(zz, q)), 2) for q in (5, 10, 25, 50, 75, 90, 95, 100)])
