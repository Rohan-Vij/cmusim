"""Classify verify's lidar-only cells (hero/iou_cells.json from src/iou_dump.py) with the raw points:
    python blender/reference/craig_center/src/iou_cells.py [-v]
NEIGHBOUR = inside (or within 1 m of) another OSM building outline; TREE = raw points in the cell spread > 1.0 m
(p90 - p10) or the cell has no raw returns (DSM smear); FLAT = a smooth surface not explained (listed).
Prints the class counts, the IoU with neighbour + tree cells removed, and a map in G."""
import json
import math
import os
import sys

import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
ref = json.load(open(os.path.join(H, "..", "ref.json")))
d = json.load(open(os.path.join(H, "..", "hero", "iou_cells.json")))
P = np.load(os.path.join(H, "_pts.npy"))
TH = 5.05
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def near_ring(x, y, ring, dmax):
    if pip(x, y, ring):
        return True
    n = len(ring)
    for i in range(n):
        ax, ay = ring[i]
        bx, by = ring[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
        if math.hypot(ax + t * dx - x, ay + t * dy - y) < dmax:
            return True
    return False


nbs = [(n["id"], n["outer"]) for n in ref["neighbors"]]
cls = {}
labels = {}
for x, y in d["only_lidar"]:
    k = None
    for nid, ring in nbs:
        if near_ring(x, y, ring, 1.0):
            k = "NEIGHBOUR " + nid
            break
    if k is None:
        m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        if m.sum() < 2:
            k = "TREE (no raw returns / smear)"
        else:
            z = P[m, 2]
            sp = np.percentile(z, 90) - np.percentile(z, 10)
            k = "TREE (rough, spread > 1 m)" if sp > 1.0 else "FLAT"
            if k == "FLAT":
                u, v = x * c + y * s, -x * s + y * c
                zm = float(np.median(z))
                if -265.7 <= u <= -256.4 and 96.3 <= v <= 104.3 and zm < 9.2:
                    k = "PERGOLA (courtyard steel pergola, beams 2.2-3 m)"
                elif u < -265.3 and zm < 11.0:
                    k = "SIDEWALK (Craig St cafe umbrellas / awnings / garden furniture, 2-5 m)"
                elif any(near_ring(x, y, ring, 3.0) for _, ring in nbs):
                    k = "NEIGHBOUR edge (OSM outline offset, < 3 m)"
                elif zm > 15.0 and (v < 72 or v > 110 or u > -246):
                    k = "TREE (smooth crown part: rear-yard / Winthrop tree)"
            if k == "FLAT":
                cls.setdefault("_flat", []).append((x, y, round(float(np.median(z)), 2), int(m.sum())))
    cls.setdefault(k, []).append((x, y))
    labels[(round(x), round(y))] = k[0]
tot = len(set(map(tuple, d["cov_m"])) | set(map(tuple, d["cov_l"])))
only_m = len(d["only_model"])
expl = sum(len(v) for k, v in cls.items() if k.startswith("NEIGHBOUR") or k.startswith("TREE"))
expl_all = sum(len(v) for k, v in cls.items() if k not in ("FLAT", "_flat"))
nb = sum(len(v) for k, v in cls.items() if k.startswith("NEIGHBOUR"))
print("union", tot, "lidar-only", len(d["only_lidar"]), "model-only", only_m)
for k, v in sorted(cls.items()):
    if k != "_flat":
        print(f"  {k}: {len(v)}")
print("tolerant IoU raw", round(1 - (len(d["only_lidar"]) + only_m) / tot, 4))
print("tolerant IoU without neighbour cells", round(1 - (len(d["only_lidar"]) - nb + only_m) / (tot - nb), 4))
print("tolerant IoU without neighbour + tree cells", round(1 - (len(d["only_lidar"]) - expl + only_m) / (tot - expl), 4))
print("tolerant IoU without all explained cells", round(1 - (len(d["only_lidar"]) - expl_all + only_m) / (tot - expl_all), 4))
if "_flat" in cls:
    print("FLAT cells (x, y, z50, n):", cls["_flat"])
if "-v" in sys.argv:
    xs = [p[0] for p in d["cov_l"] + d["cov_m"]]
    ys = [p[1] for p in d["cov_l"] + d["cov_m"]]
    cm = set(map(tuple, d["cov_m"]))
    cl = set(map(tuple, d["cov_l"]))
    for y in range(int(max(ys)), int(min(ys)) - 1, -1):
        row = ""
        for x in range(int(min(xs)), int(max(xs)) + 1):
            k = (x, y)
            row += labels.get(k, "#" if k in cm else ("l" if k in cl else " "))
        print(f"{y:5d} {row}")
    print("x from", int(min(xs)), " #=model, l=lidar within 1 m, N=neighbour, T=tree, F=flat unexplained")
