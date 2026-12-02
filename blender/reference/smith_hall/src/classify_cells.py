"""Classify the lidar-only cells of the verify check (uv run python from pipeline/).

Rebuilds the verify masks without Blender: lidar structure = DSM - DEM > 2.5 m within 6 m of the OSM footprint;
model coverage = the eave rectangle of src/massing.py (the roof covers everything the model covers). For every
lidar cell more than one cell (8-neighbourhood) from the model, it looks at the raw REF points in that cell and
calls it a tree when returns penetrate (z p90 - p10 > 1.0 m, or min return > 1.5 m below the top), else 'solid'.
"""
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

TH = 2.5
EAVE = dict(u0=-36.60, u1=19.42, v0=-124.18, v1=-104.46)
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
P = np.array(r["points"]).reshape(-1, 3)
dsm, dem = r["dsm"], r["dem"]
nx, ny, cell = dsm["nx"], dsm["ny"], dsm["cell"]
DS = np.array(dsm["z"]).reshape(ny, nx)
DE = np.array(dem["z"]).reshape(ny, nx)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ring = r["footprint"][0]


def near_fp(x, y, d):
    n = len(ring)
    for i in range(n):
        ax, ay = ring[i]
        bx, by = ring[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        if math.hypot(ax + t * dx - x, ay + t * dy - y) < d:
            return True
    return False


def pip(x, y):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
        if not pip(x, y) and not near_fp(x, y, 6.0):
            continue
        u, v = x * c + y * s, -x * s + y * c
        if EAVE["u0"] <= u <= EAVE["u1"] and EAVE["v0"] <= v <= EAVE["v1"]:
            cov_m.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5:
            cov_l.add((i, j))
dil = {(i + a, j + b) for (i, j) in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cov_l - dil)
PX, PY, PZ = P[:, 0], P[:, 1], P[:, 2]
kinds = Counter()
rows = []
for i, j in only:
    x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
    m = (np.abs(PX - x) <= 0.5) & (np.abs(PY - y) <= 0.5)
    u, v = x * c + y * s, -x * s + y * c
    side = "S" if v < EAVE["v0"] else "N" if v > EAVE["v1"] else "W" if u < EAVE["u0"] else "E"
    if m.sum() < 2:
        k = "no-returns"
    else:
        z = PZ[m]
        spread = np.percentile(z, 90) - np.percentile(z, 10)
        k = "tree" if spread > 1.0 or z.max() - z.min() > 1.5 else "solid"
    kinds[(side, k)] += 1
    rows.append((side, k, round(x, 1), round(y, 1), round(u, 1), round(v, 1), round(DS[j, i] - DE[j, i], 1), int(m.sum())))
union = len(cov_m | cov_l)
print("model cells", len(cov_m), "lidar cells", len(cov_l), "lidar-only beyond 1 m", len(only), "union", union)
for k, n in sorted(kinds.items()):
    print("  ", k, n)
solid = [rw for rw in rows if rw[1] == "solid"]
print("solid cells (side, kind, x, y, u, v, height above DEM, n points):")
for rw in solid:
    print("  ", rw)
print("tolerant IoU if trees / no-return cells are excluded: %.4f" % (1 - len(solid) / max(union - (len(only) - len(solid)), 1)))
