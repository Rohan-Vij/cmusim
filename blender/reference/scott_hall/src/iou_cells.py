"""Lidar-only cells of the verify IoU, labelled (uv run python from pipeline/).
Re-implements verify_against_lidar.py's lidar mask (dsm - dem > 2.5 within 6 m of the OSM footprint) and prints
each lidar-structure cell with its G-frame (u, v), dsm, dem and the nearest neighbour outline that contains it.
usage: iou_cells.py [model_polys.json]   (list of world-xy rings; cells inside/adjacent are skipped)"""
import json, math, sys
from pathlib import Path
import numpy as np
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
TH = -15.5
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
D, E = r["dsm"], r["dem"]
nx, ny, cell = D["nx"], D["ny"], D["cell"]


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def dseg(px, py, ring):
    best = 1e9
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
        best = min(best, math.hypot(ax + t * dx - px, ay + t * dy - py))
    return best


model = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else []
cov_m = set()
for j in range(ny):
    for i in range(nx):
        x, y = D["x0"] + i * cell, D["y0"] + j * cell
        if any(pip(x, y, m) for m in model):
            cov_m.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
rows = []
for j in range(ny):
    for i in range(nx):
        x, y = D["x0"] + i * cell, D["y0"] + j * cell
        ins = any(pip(x, y, f) for f in r["footprint"])
        if not ins and min(dseg(x, y, f) for f in r["footprint"]) >= 6.0:
            continue
        zd, zg = D["z"][j * nx + i], E["z"][j * nx + i]
        if zd - zg > 2.5 and (i, j) not in dil:
            nb = next((n["name"] or n["id"] for n in r["neighbors"] if pip(x, y, n["outer"]) and not n["id"].startswith(("way/1444791398", "relation/19755654"))), "-")
            rows.append((round(x * c + y * s, 1), round(-x * s + y * c, 1), round(zd, 1), round(zg, 1), nb, ins))
print(len(rows), "lidar-only cells")
from collections import Counter
print(Counter(r_[4] for r_ in rows))
for r_ in sorted(rows):
    print(*r_)
