"""Lidar probe helper (plain Python, `uv run python` from pipeline/). Rotates REF lidar points into the building
grid frame G (u along TH deg CCW from east = the wing axis toward ESE, v = 90 deg further = the long NNE slab axis).

    uv run python ../blender/reference/morewood_gardens/src/lidar_probe.py box u0 u1 v0 v1 [zmin]   -> z percentiles + u/v extents
    uv run python ../blender/reference/morewood_gardens/src/lidar_probe.py prof u|v c0 c1 a0 a1 [step] [zmin] -> p90-z profile along one axis
    uv run python ../blender/reference/morewood_gardens/src/lidar_probe.py hist u0 u1 v0 v1 [zmin]  -> z histogram (0.25 m bins)
    uv run python ../blender/reference/morewood_gardens/src/lidar_probe.py img out.png [zmin zmax] [px_per_m]  -> max-z raster in G
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

TH = -24.3
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
Z = P[:, 2]


def g(x, y):
    return x * c + y * s, -x * s + y * c


mode = sys.argv[1]
if mode == "multi":   # multi zmin "u0 u1 v0 v1" "u0 u1 v0 v1" ...  -> one line per box: n, z p5/p25/p50/p75/p95, u/v extents
    zmin = float(sys.argv[2])
    for b in sys.argv[3:]:
        u0, u1, v0, v1 = map(float, b.split())
        m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= zmin)
        if m.sum():
            print("%-26s n %5d  z %s  u %.2f..%.2f v %.2f..%.2f" % (b, m.sum(), np.percentile(Z[m], [5, 25, 50, 75, 95]).round(2),
                  U[m].min(), U[m].max(), V[m].min(), V[m].max()))
        else:
            print(b, "n 0")
elif mode == "box" or mode == "hist":
    u0, u1, v0, v1 = map(float, sys.argv[2:6])
    zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -99
    m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= zmin)
    print("n", m.sum())
    if m.sum():
        print("z pct 5/25/50/75/95/max", np.percentile(Z[m], [5, 25, 50, 75, 95, 100]).round(2))
        print("u range", U[m].min().round(2), U[m].max().round(2), " v range", V[m].min().round(2), V[m].max().round(2))
        if mode == "hist":
            h, e = np.histogram(Z[m], bins=np.arange(np.floor(Z[m].min()), Z[m].max() + 0.25, 0.25))
            print(" ".join("%.2f:%d" % (e[i], h[i]) for i in range(len(h)) if h[i] >= max(3, m.sum() // 200)))
elif mode == "prof":
    ax = sys.argv[2]
    c0, c1, a0, a1 = map(float, sys.argv[3:7])
    st = float(sys.argv[7]) if len(sys.argv) > 7 else 0.5
    zmin = float(sys.argv[8]) if len(sys.argv) > 8 else -99
    A, Cc = (U, V) if ax == "u" else (V, U)
    sel = (Cc >= c0) & (Cc <= c1) & (Z >= zmin)
    out = []
    a = a0
    while a <= a1:
        m = sel & (A >= a) & (A < a + st)
        out.append("%.1f:%s" % (a, ("%.2f" % np.percentile(Z[m], 90)) if m.sum() else "-"))
        a += st
    print(" ".join(out))
elif mode == "img":
    import colorsys
    from PIL import Image, ImageDraw
    out = sys.argv[2]
    zmin, zmax = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (10.0, 40.0)
    S = float(sys.argv[5]) if len(sys.argv) > 5 else 4.0
    fp = r["footprint"][0]
    fu = [g(*p) for p in fp]
    u0 = min(p[0] for p in fu) - 8
    u1 = max(p[0] for p in fu) + 8
    v0 = min(p[1] for p in fu) - 8
    v1 = max(p[1] for p in fu) + 8
    W_, H_ = int((u1 - u0) * S), int((v1 - v0) * S)
    grid = np.full((H_, W_), -1e9)
    ii = ((U - u0) * S).astype(int)
    jj = ((v1 - V) * S).astype(int)
    ok = (ii >= 0) & (ii < W_) & (jj >= 0) & (jj < H_)
    np.maximum.at(grid, (jj[ok], ii[ok]), Z[ok])
    rgb = np.zeros((H_, W_, 3))
    for j in range(H_):
        for i in range(W_):
            z = grid[j, i]
            if z < -1e8:
                continue
            t = min(max((z - zmin) / (zmax - zmin), 0), 1)
            rgb[j, i] = colorsys.hsv_to_rgb((t * 0.85) % 1.0, 0.8, 0.95)
    img = Image.fromarray((rgb * 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    for gu in range(int(u0 // 5 * 5), int(u1) + 1, 5):
        X = (gu - u0) * S
        dr.line([(X, 0), (X, H_)], fill=(255, 255, 255) if gu % 10 == 0 else (90, 90, 90), width=1)
        if gu % 10 == 0:
            dr.text((X + 2, H_ - 12), str(gu), fill=(255, 255, 255))
    for gv in range(int(v0 // 5 * 5), int(v1) + 1, 5):
        Y = (v1 - gv) * S
        dr.line([(0, Y), (W_, Y)], fill=(255, 255, 255) if gv % 10 == 0 else (90, 90, 90), width=1)
        if gv % 10 == 0:
            dr.text((2, Y - 12), str(gv), fill=(255, 255, 255))
    pts = [((a - u0) * S, (v1 - b) * S) for a, b in fu]
    dr.line(pts + [pts[0]], fill=(0, 0, 0), width=1)
    img.save(out)
    print("saved", out, img.size, "u", round(u0, 1), round(u1, 1), "v", round(v0, 1), round(v1, 1))
