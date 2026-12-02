"""Classify the lidar-only cells of hero.py verify for Hunt Library (run from pipeline/:
uv run python ../blender/reference/hunt_library/src/iou_cells.py).

Re-implements verify_against_lidar.py's masks in numpy (cells inside or within 6 m of the OSM outline; lidar
structure = DSM - DEM > 2.5; model cover = the massing's plan rectangles from massing.py, G frame TH=-15.5) and
sorts each lidar-only cell (> 1 cell from model cover) into: neighbour (inside/within 1.5 m of another OSM outline),
tree (raw returns spread p90-p10 > 1.2 m, or < 4 returns), or unexplained. Prints the IoU with trees removed."""
import json, math
from collections import Counter
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parents[1]
r = json.load(open(H / "ref.json"))
P = np.load(H / "src/_pts.npy")
TH = -15.5
C, S = math.cos(math.radians(TH)), math.sin(math.radians(TH))
G = lambda x, y: (x * C + y * S, -x * S + y * C)
# plan rectangles of the massing (u0, u1, v0, v1): cornice outer edge, entrance canopy
RECTS = [(230.2, 289.85, -394.0, -359.9), (248.3, 254.55, -361.05, -349.0)]


def pip(x, y, rg):
    ins = False
    for i in range(len(rg)):
        x1, y1 = rg[i]; x2, y2 = rg[(i + 1) % len(rg)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def segd(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def ring_d(x, y, o):
    return min(segd(x, y, o[k], o[(k + 1) % len(o)]) for k in range(len(o)))


fp = r["footprint"][0]
DS, DE = r["dsm"], r["dem"]
nx, ny, c = DS["nx"], DS["ny"], DS["cell"]
cov_l, cov_m = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = DS["x0"] + i * c, DS["y0"] + j * c
        if not pip(x, y, fp) and ring_d(x, y, fp) >= 6.0:
            continue
        if DS["z"][j * nx + i] - DE["z"][j * nx + i] > 2.5:
            cov_l.add((i, j))
        u, v = G(x, y)
        if any(a <= u <= b and cc <= v <= d for a, b, cc, d in RECTS):
            cov_m.add((i, j))
dil = {(i + a, j + b) for (i, j) in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil)
X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
kinds, rows = Counter(), []
for i, j in only_l:
    x, y = DS["x0"] + i * c, DS["y0"] + j * c
    m = (np.abs(X - x) <= c / 2) & (np.abs(Y - y) <= c / 2)
    nbn = next((n["name"] or n["id"] for n in r["neighbors"] if pip(x, y, n["outer"]) or ring_d(x, y, n["outer"]) < 1.5), None)
    if nbn:
        k = "neighbour"
    elif m.sum() < 4 or np.percentile(Z[m], 90) - np.percentile(Z[m], 10) > 1.2:
        k = "tree"
    else:
        k = "unexplained"
    kinds[k] += 1
    u, v = G(x, y)
    rows.append((k, round(u, 1), round(v, 1), round(DS["z"][j * nx + i], 2), int(m.sum())))
print("lidar-only cells", len(only_l), dict(kinds))
for row in rows:
    if row[0] == "unexplained":
        print("  ", row)
expl = {(i, j) for (i, j), row in zip(only_l, rows) if row[0] != "unexplained"}
only_m = cov_m - {(i + a, j + b) for (i, j) in cov_l for a in (-1, 0, 1) for b in (-1, 0, 1)}
uni = len((cov_m | cov_l) - expl)
print("model-only", len(only_m), " tolerant IoU without trees/neighbours %.4f" % (1 - (len(only_l) - len(expl) + len(only_m)) / max(uni, 1)))
