"""Classify the lidar-only cells of the verify check (uv run python from pipeline/).

    uv run python ../blender/reference/posner_hall/src/classify_cells.py

Rebuilds the verify masks without Blender: lidar structure = DSM - DEM > 2.5 m within 6 m of the OSM footprint;
model coverage = the massing plan of src/massing.py (body + cornice ledge outline, TH = -15.8 grid). Every lidar cell
more than one cell (8-neighbourhood) from the model is labelled:
  neighbour - inside the OSM outline of another building in ref.json (Hall of the Arts, CFA, ...)
  tree      - raw REF returns penetrate (z p90 - p10 > 1.0 m, or max - min > 1.5 m)
  solid     - anything else (must be explained before the IoU gap is dismissed)
"""
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

TH = -15.8
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
_npy = Path(__file__).with_name("_pts.npy")
P = np.load(_npy) if _npy.exists() else np.array(r["points"]).reshape(-1, 3)
dsm, dem = r["dsm"], r["dem"]
nx, ny, cell = dsm["nx"], dsm["ny"], dsm["cell"]
DS = np.array(dsm["z"]).reshape(ny, nx)
DE = np.array(dem["z"]).reshape(ny, nx)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ring = r["footprint"][0]


def U_E(v):
    return 398.44 + 0.04956 * (v + 355.0)


def V_N(u):
    return -284.0 + 0.0134 * (u - 372.1)


def model_cov(u, v):
    """Plan of the massing: walls, plus the 1.5 m cornice ledge on W (v > -343.6), N and E (v > -357)."""
    if v < -359.35 or v > V_N(u) + 1.5:
        return False
    if v < -343.6:
        uw = 373.0
    else:
        uw = 370.6
    ue = U_E(v) + (1.5 if v > -357.0 else 0.0)
    return uw <= u <= ue


def pip(x, y, rg):
    ins = False
    n = len(rg)
    for i in range(n):
        x1, y1 = rg[i]
        x2, y2 = rg[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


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


cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * cell, dsm["y0"] + j * cell
        if not pip(x, y, ring) and not near_fp(x, y, 6.0):
            continue
        u, v = x * c + y * s, -x * s + y * c
        if model_cov(u, v):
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
    u, v = x * c + y * s, -x * s + y * c
    side = "S" if v < -359.35 else "N" if v > -283.6 else "W" if u < 380 else "E"
    nb = next((n["name"] or n["id"] for n in r["neighbors"] if pip(x, y, n["outer"])), None)
    m = (np.abs(PX - x) <= 0.5) & (np.abs(PY - y) <= 0.5)
    if nb:
        k = "neighbour:" + nb
    elif m.sum() < 2:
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
print("solid cells (side, kind, x, y, u, v, height above DEM, n points):")
for rw in rows:
    if rw[1] == "solid":
        print("  ", rw)
explained = sum(1 for rw in rows if rw[1] != "solid")
print("tolerant IoU if neighbour / tree / no-return cells are excluded: %.4f"
      % (1 - (len(only) - explained) / max(union - explained, 1)))
