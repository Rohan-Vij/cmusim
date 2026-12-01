"""Lidar probe helper (plain Python, `uv run python` from pipeline/). Rotates REF lidar points into the building
grid frame G (u along TH deg CCW from east, v perpendicular) and prints quick statistics for a box.

    uv run python ../blender/reference/cyert_hall/src/lidar_probe.py box u0 u1 v0 v1 [zmin]   -> z percentiles + u/v extents
    uv run python ../blender/reference/cyert_hall/src/lidar_probe.py prof u|v c0 c1 a0 a1 [step] -> max-z profile along one axis
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

TH = -15.06
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]
mode = sys.argv[1]
if mode == "box":
    u0, u1, v0, v1 = map(float, sys.argv[2:6])
    zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -99
    m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= zmin)
    print("n", m.sum())
    if m.sum():
        print("z pct 5/50/95/max", np.percentile(Z[m], [5, 50, 95, 100]).round(2))
        print("u range", U[m].min().round(2), U[m].max().round(2), " v range", V[m].min().round(2), V[m].max().round(2))
elif mode == "prof":
    ax = sys.argv[2]
    c0, c1, a0, a1 = map(float, sys.argv[3:7])
    st = float(sys.argv[7]) if len(sys.argv) > 7 else 0.5
    A, Cc = (U, V) if ax == "u" else (V, U)
    sel = (Cc >= c0) & (Cc <= c1)
    out = []
    a = a0
    while a <= a1:
        m = sel & (A >= a) & (A < a + st)
        out.append("%.1f:%s" % (a, ("%.2f" % np.percentile(Z[m], 90)) if m.sum() else "-"))
        a += st
    print(" ".join(out))
elif mode == "fp":
    for x, y in r["footprint"][0]:
        print("(%.2f, %.2f) -> u %.2f v %.2f" % (x, y, x * c + y * s, -x * s + y * c))
elif mode == "grid":
    # max-z (p90) grid in G frame: grid u0 u1 v0 v1 step [zmin]
    u0, u1, v0, v1, st = map(float, sys.argv[2:7])
    zmin = float(sys.argv[7]) if len(sys.argv) > 7 else -99
    us = np.arange(u0, u1, st)
    print("      " + " ".join("%5.0f" % u for u in us))
    v = v1
    while v >= v0:
        row = []
        for u in us:
            m = (U >= u) & (U < u + st) & (V >= v) & (V < v + st) & (Z >= zmin)
            row.append("%5.1f" % np.percentile(Z[m], 90) if m.sum() else "    .")
        print("%6.1f " % v + " ".join(row))
        v -= st
elif mode in ("dem", "dsm"):
    # dem|dsm u0 u1 v0 v1 step : sample the 1 m raster at G-frame grid points
    g = r[mode]
    A = np.array(g["z"], float).reshape(g["ny"], g["nx"])
    u0, u1, v0, v1, st = map(float, sys.argv[2:7])
    us = np.arange(u0, u1 + 1e-6, st)
    print("      " + " ".join("%5.0f" % u for u in us))
    v = v1
    while v >= v0:
        row = []
        for u in us:
            x, y = u * c - v * s, u * s + v * c
            i, j = int(round(x - g["x0"])), int(round(y - g["y0"]))
            row.append("%5.1f" % A[j, i] if 0 <= i < g["nx"] and 0 <= j < g["ny"] else "    .")
        print("%6.1f " % v + " ".join(row))
        v -= st
elif mode == "chars":
    # chars u0 u1 v0 v1 [step]: p90 z per cell as a class char
    u0, u1, v0, v1 = map(float, sys.argv[2:6])
    st = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
    iu = np.floor((U - u0) / st).astype(int); iv = np.floor((V - v0) / st).astype(int)
    nu, nv = int((u1 - u0) / st), int((v1 - v0) / st)
    ok = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
    M = np.full((nv, nu), np.nan)
    from collections import defaultdict
    cells = defaultdict(list)
    for a, b, z in zip(iu[ok], iv[ok], Z[ok]):
        cells[(b, a)].append(z)
    for (b, a), zs in cells.items():
        M[b, a] = np.percentile(zs, 90)
    def ch(z):
        if np.isnan(z): return " "
        if z < 15: return "."
        if z < 19.5: return "a"
        if z < 21.6: return "L"
        if z < 24.4: return "b"
        if z < 25.6: return "M"
        if z < 26.4: return "c"
        if z < 27.5: return "P"
        return "Q"
    print("      " + "".join(("|" if (u0 + k * st) % 10 == 0 else " ") for k in range(nu)))
    for b in range(nv - 1, -1, -1):
        print("%6.1f " % (v0 + b * st) + "".join(ch(M[b, a]) for a in range(nu)))
    print("u0=%g step=%g ('|' every 10 m)" % (u0, st))
elif mode == "boxes":
    # boxes "u0 u1 v0 v1 [zmin [zmax]]" "..." : several box stats in one load
    for spec in sys.argv[2:]:
        a = list(map(float, spec.split()))
        u0, u1, v0, v1 = a[:4]; zmin = a[4] if len(a) > 4 else -99; zmax = a[5] if len(a) > 5 else 999
        m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= zmin) & (Z <= zmax)
        if m.sum():
            print("%-28s n %5d z5/50/95/max %s  u %.2f..%.2f v %.2f..%.2f" % (spec, m.sum(), np.percentile(Z[m], [5, 50, 95, 100]).round(2),
                  U[m].min(), U[m].max(), V[m].min(), V[m].max()))
        else:
            print("%-28s n 0" % spec)
