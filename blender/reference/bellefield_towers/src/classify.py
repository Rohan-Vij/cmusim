"""Classify verify's lidar-only cells (beyond 1 cell of the model) by owner: OSM neighbours, bell tower, trees.
Model coverage is approximated by the plan polygons in _plan.json (written by massing.py)."""
import json
from pathlib import Path
import numpy as np


class MPath:
    """minimal even-odd point-in-polygon (numpy), radius = also inside if any of 8 offsets is inside"""
    def __init__(self, ring):
        self.r = np.asarray(ring, float)

    def _in(self, p):
        x, y = p[:, 0], p[:, 1]
        r = self.r; ins = np.zeros(len(p), bool)
        for k in range(len(r)):
            (x1, y1), (x2, y2) = r[k], r[(k + 1) % len(r)]
            cond = (y1 > y) != (y2 > y)
            xi = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            ins ^= cond & (x < xi)
        return ins

    def contains_points(self, p, radius=0.0):
        m = self._in(p)
        if radius:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)):
                m |= self._in(p + np.array([dx, dy]) * radius)
        return m
HERE = Path(__file__).resolve().parents[1]
ref = json.load(open(HERE / "ref.json"))
plan = json.load(open(HERE / "src" / "_plan.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
D = np.array(dsm["z"]).reshape(ny, nx); G = np.array(dem["z"]).reshape(ny, nx)
xs = dsm["x0"] + np.arange(nx) * c; ys = dsm["y0"] + np.arange(ny) * c
XX, YY = np.meshgrid(xs, ys); pts = np.c_[XX.ravel(), YY.ravel()]
fp = MPath(ref["footprint"][0])
inside = fp.contains_points(pts).reshape(ny, nx)
# near footprint 6 m
ring = np.array(ref["footprint"][0]); near = np.zeros(len(pts), bool)
for i in range(len(ring)):
    a, b = ring[i], ring[(i + 1) % len(ring)]
    ab = b - a; t = np.clip(((pts - a) @ ab) / (ab @ ab), 0, 1)
    near |= np.hypot(*(a + t[:, None] * ab - pts).T) < 6.0
near = near.reshape(ny, nx) | inside
model = np.zeros(len(pts), bool)
for k, poly in plan.items():
    model |= MPath(poly).contains_points(pts)
model = model.reshape(ny, nx) & near
lid = (D - G > 2.5) & near
def dil(m):
    o = m.copy()
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            o |= np.roll(np.roll(m, dj, 0), di, 1)
    return o
lo = lid & ~dil(model); mo = model & ~dil(lid)
print("lidar-only", lo.sum(), "model-only", mo.sum(), "union", (lid | model).sum(),
      "tolerant iou ~", 1 - (lo.sum() + mo.sum()) / (lid | model).sum())
owners = {}
for n in ref["neighbors"]:
    owners.setdefault(n["name"], []).append(MPath(n["outer"]))
lab = np.full(len(pts), "", object)
for name, paths in owners.items():
    for p in paths:
        lab[p.contains_points(pts, radius=1.5)] = name
lab = lab.reshape(ny, nx)
from collections import Counter
cnt = Counter()
rest = []
for j, i in zip(*np.nonzero(lo)):
    L = lab[j, i]
    if not L:
        # Webster's hero gap structures (u -418.75..-414.3) or trees
        u = xs[i] * 0.9466 + ys[j] * 0.3223
        if -419.5 < u < -413.5:
            L = "gap structures (Webster hero M_WestAnnex / M_WestPassage)"
        else:
            L = "unassigned (trees?)"; rest.append((xs[i], ys[j], round(D[j, i] - G[j, i], 1)))
    cnt[L] += 1
for k, v in cnt.most_common():
    print(f"  {v:4d}  {k}")
import math
for x, y, h in rest:
    u = x * math.cos(math.radians(18.8)) + y * math.sin(math.radians(18.8)); v = -x * math.sin(math.radians(18.8)) + y * math.cos(math.radians(18.8))
    print(f"  ({x:.0f},{y:.0f}) u {u:.0f} v {v:.0f} h {h}", end=";")
print()
