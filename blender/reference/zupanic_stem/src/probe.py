"""Lidar probes for the Zupancic Family STEM Center in a rotated grid frame G (TH deg, default 19.0).
Run from pipeline/:  uv run python ../blender/reference/zupanic_stem/src/probe.py [--th T] <cmd> ...
  box  "label u0 u1 v0 v1 [zmin]" ...     count, z percentiles and DEM ground of a plan box
  sec  u|v c0 c1 a0 a1 [step] [zmin]      section: walk axis a over band c, print n / p50 / p95 z per step
  dsm  u0 u1 v0 v1                         DSM - DEM map, 1 m cells, base36 metres
  med  u0 u1 v0 v1 [cell] [zbase] [scale]  median raw-point z per cell, base36 of (z - zbase) * scale
  fp                                       footprint vertices in G
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

args = sys.argv[1:]
TH = 19.0
if args and args[0] == "--th":
    TH = float(args[1])
    args = args[2:]
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]
dem, dsm = r["dem"], r["dsm"]
DG = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
DS = np.array(dsm["z"]).reshape(dsm["ny"], dsm["nx"])
digs = "0123456789abcdefghijklmnopqrstuvwxyz"


def W(u, v):
    return u * c - v * s, u * s + v * c


def grid_at(G, u, v):
    x, y = W(u, v)
    i = min(max(int(round((x - dem["x0"]) / dem["cell"])), 0), dem["nx"] - 1)
    j = min(max(int(round((y - dem["y0"]) / dem["cell"])), 0), dem["ny"] - 1)
    return G[j, i]


cmd = args[0]
if cmd == "fp":
    for x, y in r["footprint"][0]:
        print("%8.2f %8.2f   u %8.2f v %8.2f" % (x, y, x * c + y * s, -x * s + y * c))
elif cmd == "box":
    for b in args[1:]:
        lab, *nums = b.split()
        u0, u1, v0, v1 = map(float, nums[:4])
        zmin = float(nums[4]) if len(nums) > 4 else -1e9
        m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= zmin)
        g = grid_at(DG, (u0 + u1) / 2, (v0 + v1) / 2)
        if m.sum() == 0:
            print("%-10s n 0  ground %.2f" % (lab, g))
            continue
        q = np.percentile(Z[m], [5, 25, 50, 75, 95])
        print("%-10s n %5d  z p5 %.2f p25 %.2f p50 %.2f p75 %.2f p95 %.2f max %.2f  ground %.2f" % (lab, m.sum(), *q, Z[m].max(), g))
elif cmd == "sec":
    ax = args[1]
    c0, c1, a0, a1 = map(float, args[2:6])
    st = float(args[6]) if len(args) > 6 else 0.5
    zmin = float(args[7]) if len(args) > 7 else -1e9
    A, C = (U, V) if ax == "u" else (V, U)
    a = a0
    while a < a1 - 1e-9:
        m = (C >= c0) & (C <= c1) & (A >= a) & (A < a + st) & (Z >= zmin)
        cu = a + st / 2
        g = grid_at(DG, cu, (c0 + c1) / 2) if ax == "u" else grid_at(DG, (c0 + c1) / 2, cu)
        if m.sum():
            print("%s %7.2f  n %4d  p50 %.2f  p95 %.2f  min %.2f  max %.2f ground %.2f" % (ax, cu, m.sum(), np.median(Z[m]), np.percentile(Z[m], 95), Z[m].min(), Z[m].max(), g))
        else:
            print("%s %7.2f  n    0  ground %.2f" % (ax, cu, g))
        a += st
elif cmd == "dsm":
    u0, u1, v0, v1 = map(float, args[1:5])
    print("cols u from %.0f, 1 m; value = height above DEM (m, base36)" % u0)
    v = v1
    while v >= v0:
        row = ""
        u = u0
        while u <= u1:
            h = grid_at(DS, u, v) - grid_at(DG, u, v)
            row += "." if h < 2.5 else digs[min(35, int(round(h)))]
            u += 1
        print("%7.1f %s" % (v, row))
        v -= 1
elif cmd == "med":
    u0, u1, v0, v1 = map(float, args[1:5])
    cell = float(args[5]) if len(args) > 5 else 1.0
    zb = float(args[6]) if len(args) > 6 else 0.0
    sc = float(args[7]) if len(args) > 7 else 1.0
    m0 = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
    iu = ((U[m0] - u0) / cell).astype(int)
    iv = ((V[m0] - v0) / cell).astype(int)
    nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
    cells = {}
    for a, b, z in zip(iu, iv, Z[m0]):
        cells.setdefault((a, b), []).append(z)
    print("cols u from %.1f step %.1f; value = round((z - %.1f) * %.1f) base36" % (u0, cell, zb, sc))
    for b in range(nv - 1, -1, -1):
        row = ""
        for a in range(nu):
            zz = cells.get((a, b))
            row += "." if not zz else digs[max(0, min(35, int(round((np.median(zz) - zb) * sc))))]
        print("%7.1f %s" % (v0 + b * cell, row))
