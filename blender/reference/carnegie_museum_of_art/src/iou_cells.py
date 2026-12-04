"""Carnegie Museum of Art: classify the lidar-only DSM cells that hero.py verify counts (dsm - dem > 2.5 within 6 m of
the OSM outline, beyond one cell of the model).  Model coverage comes from src/_plan.json (written by massing.py).
Run from pipeline/:  uv run python ../blender/reference/carnegie_museum_of_art/src/iou_cells.py
Prints counts per cause with the point roughness (std of z per cell: trees are rough, roofs are flat)."""
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import shapely

D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
plan = json.load(open(Path(__file__).with_name("_plan.json")))
TH = math.radians(18.5); C, S = math.cos(TH), math.sin(TH)
ds, de = r["dsm"], r["dem"]; nx, ny = ds["nx"], ds["ny"]
DS = np.array(ds["z"]).reshape(ny, nx); DE = np.array(de["z"]).reshape(ny, nx)
P = np.array(r["points"]).reshape(-1, 3)
fp = shapely.Polygon(r["footprint"][0])
model = shapely.union_all([shapely.Polygon(v) for v in plan.values()])
xs = ds["x0"] + np.arange(nx); ys = ds["y0"] + np.arange(ny)
X, Y = np.meshgrid(xs, ys)
near = shapely.contains_xy(fp.buffer(6.0), X, Y)
cov_m = shapely.contains_xy(model, X, Y) & near
cov_l = (DS - DE > 2.5) & near
from scipy.ndimage import binary_dilation
only_l = cov_l & ~binary_dilation(cov_m, np.ones((3, 3), bool))
only_m = cov_m & ~binary_dilation(cov_l, np.ones((3, 3), bool))
union = (cov_m | cov_l).sum()
print(f"tolerant IoU (plan approx) {1 - (only_l.sum() + only_m.sum()) / union:.4f}  union {union}  lidar-only {only_l.sum()}  model-only {only_m.sum()}")


def cause(x, y):
    u, v = x * C + y * S, -x * S + y * C
    if -398.6 < u < -363.6 and -62.2 < v < -24.4:
        return "Sculpture Court trees (inside the court)"
    if u <= -393.0 and v < -24.4 or u <= -398.6:
        return "Carnegie Institute (abutting, out of scope)"
    if v > -4.1:
        return "north: Forbes trees / Fountain Plaza"
    if u > -296.6:
        return "east: trees along the parking lot"
    if v < -78.05:
        return "south: trees / entrance plaza"
    return "inside the plan (check!)"


cnt, rough = Counter(), {}
inside_fp = Counter()
for j, i in zip(*np.nonzero(only_l)):
    x, y = xs[i], ys[j]
    c = cause(x, y); cnt[c] += 1
    inside_fp[c] += bool(shapely.contains_xy(fp, x, y))
    m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    rough.setdefault(c, []).append(float(np.std(P[m, 2])) if m.sum() > 2 else -1)
for c, n in cnt.most_common():
    rr = np.array(rough[c]); rr = rr[rr >= 0]
    print(f"{n:5d}  {c:45s} inside OSM outline {inside_fp[c]:4d}  median z-std {np.median(rr) if len(rr) else -1:.2f}")
