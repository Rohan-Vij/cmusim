"""Carnegie Library (Oakland): classify the lidar-only DSM cells that hero.py verify counts (dsm - dem > 2.5 within
6 m of the OSM outline, beyond one cell of the model).  Model coverage comes from src/_plan.json (written by massing.py).
Run from pipeline/:  uv run python ../blender/reference/carnegie_library_oakland/src/iou_cells.py
Prints counts per cause, how many of them lie inside the library's OSM outline, and the point roughness
(std of z per cell: trees are rough, roofs are flat)."""
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import shapely
from scipy.ndimage import binary_dilation

D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
plan = json.load(open(Path(__file__).with_name("_plan.json")))
TH = math.radians(18.5); C, S = math.cos(TH), math.sin(TH)
ds, de = r["dsm"], r["dem"]; nx, ny = ds["nx"], ds["ny"]
DS = np.array(ds["z"]).reshape(ny, nx); DE = np.array(de["z"]).reshape(ny, nx)
P = np.array(r["points"]).reshape(-1, 3)
fp = shapely.Polygon(r["footprint"][0])
model = shapely.union_all([shapely.Polygon(v) for v in plan.values()])
nbrs = [(n["name"] or n["id"], shapely.Polygon(n["outer"]).buffer(0)) for n in r["neighbors"]]
xs = ds["x0"] + np.arange(nx); ys = ds["y0"] + np.arange(ny)
X, Y = np.meshgrid(xs, ys)
near = shapely.contains_xy(fp.buffer(6.0), X, Y)
cov_m = shapely.contains_xy(model, X, Y) & near
cov_l = (DS - DE > 2.5) & near
only_l = cov_l & ~binary_dilation(cov_m, np.ones((3, 3), bool))
only_m = cov_m & ~binary_dilation(cov_l, np.ones((3, 3), bool))
union = (cov_m | cov_l).sum()
print(f"tolerant IoU (plan approx) {1 - (only_l.sum() + only_m.sum()) / union:.4f}  union {union}  "
      f"lidar-only {only_l.sum()}  model-only {only_m.sum()}")


def cause(x, y):
    u, v = x * C + y * S, -x * S + y * C
    for name, poly in nbrs:
        if poly.buffer(2.0).contains(shapely.Point(x, y)):   # 2 m: their walls / pediments at the party line
            return f"abutting {name} (separate hero lane)"
    if u < -522.0 and -114 < v < -79:
        return "west entrance court: stair / terrace walls, trees"
    if v < -131.0:
        return "south: Schenley Dr trees and shrubs"
    if u < -522.0:
        return "west: Schenley Drive Extension trees"
    return "other (check)"


cnt, rough, inside_fp = Counter(), {}, Counter()
for j, i in zip(*np.nonzero(only_l)):
    x, y = xs[i], ys[j]
    c = cause(x, y); cnt[c] += 1
    inside_fp[c] += bool(shapely.contains_xy(fp, x, y))
    m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    rough.setdefault(c, []).append(float(np.std(P[m, 2])) if m.sum() > 2 else -1)
for c, n in cnt.most_common():
    rr = np.array(rough[c]); rr = rr[rr >= 0]
    print(f"{n:5d}  {c:55s} inside OSM outline {inside_fp[c]:4d}  median z-std {np.median(rr) if len(rr) else -1:.2f}")
in_fp_only = [(round(float(xs[i]), 1), round(float(ys[j]), 1)) for j, i in zip(*np.nonzero(only_l))
              if shapely.contains_xy(fp, xs[i], ys[j])]
print("lidar-only cells inside the OSM outline:", len(in_fp_only), in_fp_only[:40])
