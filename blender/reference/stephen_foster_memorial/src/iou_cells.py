"""Stephen Foster Memorial: map the lidar-only DSM cells that hero.py verify counts (dsm - dem > 2.5 within 6 m of
the OSM outline, beyond one cell of the model), from src/_plan.json (written by massing.py).
Run from pipeline/:  uv run python ../blender/reference/stephen_foster_memorial/src/iou_cells.py
Prints each cell in the TH 14 plan frame with HAG and the z-std of its points (trees are rough, roofs flat)."""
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
TH = math.radians(14); C, S = math.cos(TH), math.sin(TH)
ds, de = r["dsm"], r["dem"]; nx, ny = ds["nx"], ds["ny"]
DS = np.array(ds["z"]).reshape(ny, nx); DE = np.array(de["z"]).reshape(ny, nx)
P = np.array(r["points"]).reshape(-1, 3)
fp = shapely.Polygon(r["footprint"][0])
TH_ = math.radians(14)


def _w(u, v):
    return (u * math.cos(TH_) - v * math.sin(TH_), u * math.sin(TH_) + v * math.cos(TH_))


# the Forbes steps + cheek walls (facades.py: bay front v 1.65, W_FOOT 8.25 out, cheeks 0.45 each side)
STEPS = shapely.Polygon([_w(u, v) for u, v in ((-630.05, -6.60), (-618.85, -6.60), (-618.85, 1.65), (-630.05, 1.65))])
model = shapely.union_all([shapely.Polygon(v) for v in plan.values()] + [STEPS])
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


def cause(u, v, sd, hag):
    if sd > 0.8:
        return "tree (rough)"
    if u < -650 and v > 22:
        return "west: trees"
    if v < 0.3:
        return "south: Forbes front (trees / steps)"
    if v > 30 and u > -617.5:
        return "east: wall along the loading-dock ramp"
    if u > -614:
        return "east: other"
    return "other (check!)"


cnt, rows = Counter(), []
for j, i in zip(*np.nonzero(only_l)):
    x, y = xs[i], ys[j]
    u, v = x * C + y * S, -x * S + y * C
    m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    sd = float(np.std(P[m, 2])) if m.sum() > 2 else -1
    hag = float(DS[j, i] - DE[j, i])
    c = cause(u, v, sd, hag); cnt[c] += 1
    rows.append((c, u, v, hag, sd, int(m.sum()), bool(shapely.contains_xy(fp, x, y))))
for c, n in cnt.most_common():
    print(f"{n:5d}  {c}")
import sys
if "-v" in sys.argv:
    for c, u, v, hag, sd, n, ins in sorted(rows):
        print(f"  {c:40s} u {u:7.1f} v {v:5.1f}  hag {hag:5.1f}  zstd {sd:5.2f}  n {n:3d}  in_fp {ins}")
