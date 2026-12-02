"""Lidar-only cells near the OSM outline that the massing plan does not cover (mirrors verify's masks).
Prints them as a G-frame map: '#' lidar-only beyond 1 cell, 'm' model, 'L' lidar covered by model, '.' buffer."""
import json, math
from pathlib import Path
import numpy as np
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
D, E = r["dsm"], r["dem"]; nx, ny, c = D["nx"], D["ny"], D["cell"]
dz = np.array(D["z"]).reshape(ny, nx); ez = np.array(E["z"]).reshape(ny, nx)
TH = -15.5; C, S = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ring = r["footprint"][0]
def pip(x, y, rg):
    ins = False
    for i in range(len(rg)):
        x1, y1 = rg[i]; x2, y2 = rg[(i + 1) % len(rg)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
def segd(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)
RECTS = [(-49.0, -31.7, -348.4, -272.5), (-50.6, -29.85, -320.4, -299.95), (-29.85, 13.3, -320.9, -299.4),
         (-31.7, 10.2, -329.8, -320.9), (-31.7, -30.1, -299.95, -290.8)]
import sys
for extra in sys.argv[1:]:
    RECTS.append(tuple(map(float, extra.split(","))))
cells = {}
for j in range(ny):
    for i in range(nx):
        x, y = D["x0"] + i * c, D["y0"] + j * c
        ins = pip(x, y, ring)
        if not ins and min(segd(x, y, ring[k], ring[(k + 1) % len(ring)]) for k in range(len(ring))) >= 6: continue
        u, v = x * C + y * S, -x * S + y * C
        m = any(a <= u <= b and cc <= v <= d for a, b, cc, d in RECTS)
        l = dz[j, i] - ez[j, i] > 2.5
        cells[(i, j)] = (m, l, u, v, dz[j, i], ez[j, i])
M = {k for k, t in cells.items() if t[0]}; L = {k for k, t in cells.items() if t[1]}
dil = lambda s: {(i + a, j + b) for i, j in s for a in (-1, 0, 1) for b in (-1, 0, 1)}
lo = L - dil(M); mo = M - dil(L)
print("lidar-only", len(lo), "model-only", len(mo), "union", len(M | L), "iou_tol %.4f" % (1 - (len(lo) + len(mo)) / len(M | L)))
from collections import Counter
bins = Counter((round(cells[k][2] / 4) * 4, round(cells[k][3] / 4) * 4) for k in lo)
for (u, v), n in sorted(bins.items(), key=lambda t: -t[1])[:30]:
    ks = [k for k in lo if round(cells[k][2] / 4) * 4 == u and round(cells[k][3] / 4) * 4 == v]
    print("u~%4d v~%5d n %2d  dsm %.1f dem %.1f" % (u, v, n, np.median([cells[k][4] for k in ks]), np.median([cells[k][5] for k in ks])))

# cells explained by neighbours: inside (or within 1.5 m of) another building's OSM outline
def near_nb(x, y):
    for n in r["neighbors"]:
        o = n["outer"]
        if pip(x, y, o) or min(segd(x, y, o[k], o[(k + 1) % len(o)]) for k in range(len(o))) < 1.5:
            return n["name"] or n["id"]
    return None
own = Counter()
rest = []
for k in lo:
    x, y = D["x0"] + k[0] * c, D["y0"] + k[1] * c
    nb = near_nb(x, y)
    if nb: own[nb] += 1
    else: rest.append((round(cells[k][2], 1), round(cells[k][3], 1), round(cells[k][4], 1), round(cells[k][5], 1)))
print("lidar-only explained by neighbours:", dict(own))
print("unexplained", len(rest), sorted(rest))
