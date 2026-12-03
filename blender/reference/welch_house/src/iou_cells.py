"""Lidar-only cells of the verify IoU (approximation outside Blender, same rules as verify_against_lidar.py): DSM cells
inside or within 6 m of the OSM outline whose dsm - dem > 2.5 and that are > 1 cell from the model plan (the roof
rectangle in G, hard-coded from src/massing.py). Each cell is classed by the raw points in it:
  NEIGHBOUR  inside a neighbour's OSM outline (Scobell House N, Henderson House S)
  MECH       the low flat enclosure W of the W gable (u < 220.6, returns flat within 0.5 m at 27.4-28.7)
  TREE       raw-point spread p90 - p10 > 1.0 m, or in-cell std > 0.25
  FLAT       anything else (planar).
python src/iou_cells.py [-v]"""
import json, math, sys
from collections import Counter
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
P = np.load(D / "src" / "_pts.npy")
c, s = math.cos(math.radians(29.0)), math.sin(math.radians(29.0))
RECTS = [(220.58, 257.44, -627.60, -615.92)]          # roof outline (src/massing.py)


def in_model(u, v, d=0.0):
    return any(u0 - d <= u <= u1 + d and v0 - d <= v <= v1 + d for u0, u1, v0, v1 in RECTS)


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins


ring = r["footprint"][0]


def near(x, y, d):
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-9)))
        if math.hypot(ax + (bx - ax) * t - x, ay + (by - ay) * t - y) < d: return True
    return False


ds, de = r["dsm"], r["dem"]
nx = ds["nx"]
out = []
for j in range(ds["ny"]):
    for i in range(nx):
        x, y = ds["x0"] + i * ds["cell"], ds["y0"] + j * ds["cell"]
        if not (pip(x, y, ring) or near(x, y, 6.0)): continue
        zd, zg = ds["z"][j * nx + i], de["z"][j * nx + i]
        if zd - zg <= 2.5: continue
        u, v = x * c + y * s, -x * s + y * c
        if in_model(u, v, 1.45): continue
        k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        z = P[k, 2]
        nb = next((n["name"] or n["id"] for n in r["neighbors"] if pip(x, y, n["outer"])), None)
        p10, p90 = (np.percentile(z, 10), np.percentile(z, 90)) if z.size else (0, 0)
        if nb:
            cls = "NEIGHBOUR " + nb
        elif u < 220.6 and z.size >= 3 and p90 - p10 < 0.5 and 27.4 < np.median(z) < 28.7:
            cls = "MECH"
        elif z.size >= 3 and (p90 - p10 > 1.0 or z.std() > 0.25):
            cls = "TREE"
        else:
            cls = "FLAT"
        out.append((u, v, zd, zg, z.size, p10, p90, cls))
print(len(out), "lidar-only cells")
print(Counter(o[-1] for o in out))
if "-v" in sys.argv:
    for u, v, zd, zg, n, p10, p90, cls in sorted(out, key=lambda t: (t[-1], round(t[1]), t[0])):
        print("u %6.1f v %7.1f  dsm %5.1f dem %5.1f hag %4.1f  n %3d p10 %5.1f p90 %5.1f %s" % (u, v, zd, zg, zd - zg, n, p10, p90, cls))
