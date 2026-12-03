"""Classify the lidar-only cells of the verify check (uv run python from pipeline/).

    uv run python ../blender/reference/west_wing/src/classify_cells.py

Rebuilds the verify masks without Blender: lidar structure = DSM - DEM > 2.5 m within 6 m of the OSM footprint;
model coverage = the plan of src/massing.py (body ledge outline + E pavilion, TH = -16.1 grid). Every lidar cell
more than one cell (8-neighbourhood) from the model is labelled:
  neighbour - inside the OSM outline of another building in ref.json
  tree      - raw REF returns penetrate (z p90 - p10 > 1.0 m, or max - min > 1.5 m)
  solid     - anything else (must be explained before the IoU gap is dismissed)
"""
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

TH = -16.1
REF = Path(__file__).resolve().parents[1] / "ref.json"
r = json.load(open(REF))
P = np.load(Path(__file__).with_name("_pts.npy"))
dsm, dem = r["dsm"], r["dem"]
nx, ny, cell = dsm["nx"], dsm["ny"], dsm["cell"]
DS = np.array(dsm["z"]).reshape(ny, nx)
DE = np.array(dem["z"]).reshape(ny, nx)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ring = r["footprint"][0]

# plan of massing.py in G (keep in sync)
BODY = [(423.35, -146.14), (431.50, -146.14), (431.50, -145.08), (466.90, -145.08), (466.90, -146.15),
        (475.37, -146.15), (475.37, -136.35), (469.65, -136.35), (469.65, -130.72), (432.15, -130.72),
        (432.15, -116.20), (423.35, -116.20)]
PAV = [(469.35, -136.95), (477.00, -136.95), (477.00, -125.75), (469.35, -125.75)]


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
        if pip(u, v, BODY) or pip(u, v, PAV):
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
    side = "S" if v < -146 else "N" if v > -116 else "W" if u < 423 else "E" if u > 476 else "courtyard"
    nb = next((n["name"] or n["id"] for n in r["neighbors"] if pip(x, y, n["outer"])), None)
    m = (np.abs(PX - x) <= 0.5) & (np.abs(PY - y) <= 0.5)
    if nb:
        k = "neighbour:" + nb
    elif m.sum() < 2:
        k = "no-returns"
    else:
        z = PZ[m]
        spread = np.percentile(z, 90) - np.percentile(z, 10)
        # dense crowns can be smooth inside one cell: also fit a plane to the returns within 1.5 m and call the cell
        # a tree when the rms is > 0.25 m (roofs, ledges and canopies here fit to 0.02-0.06 m)
        w = (np.abs(PX - x) <= 1.5) & (np.abs(PY - y) <= 1.5)
        A = np.c_[PX[w] - x, PY[w] - y, np.ones(w.sum())]
        co = np.linalg.lstsq(A, PZ[w], rcond=None)[0]
        rms = float(np.sqrt(np.mean((PZ[w] - A @ co) ** 2)))
        k = "tree" if spread > 1.0 or z.max() - z.min() > 1.5 or rms > 0.25 else "solid"
    kinds[(side, k)] += 1
    rows.append((side, k, round(x, 1), round(y, 1), round(u, 1), round(v, 1), round(DS[j, i] - DE[j, i], 1), int(m.sum()),
                 round(float(np.median(PZ[m])), 2) if m.sum() else None))
union = len(cov_m | cov_l)
print("model cells", len(cov_m), "lidar cells", len(cov_l), "lidar-only beyond 1 m", len(only), "union", union)
for k, n in sorted(kinds.items()):
    print("  ", k, n)
print("solid cells (side, kind, x, y, u, v, height above DEM, n points, z median):")
for rw in rows:
    if rw[1] == "solid":
        print("  ", rw)
explained = sum(1 for rw in rows if rw[1] != "solid")
print("tolerant IoU if neighbour / tree / no-return cells are excluded: %.4f"
      % (1 - (len(only) - explained) / max(union - explained, 1)))
