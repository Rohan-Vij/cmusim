"""Carnegie Music Hall: classify the lidar-only DSM cells that hero.py verify counts (dsm - dem > 2.5 within 6 m of
the OSM outline, beyond one cell of the model).  Model coverage comes from src/_plan.json (written by massing.py).
Run from pipeline/:  uv run python ../blender/reference/carnegie_music_hall/src/iou_cells.py
Causes are by position in the TH 18.5 plan frame; z-std per cell separates trees (rough) from roofs (flat)."""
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


def cause(x, y, zstd):
    u, v = x * C + y * S, -x * S + y * C
    # export pass: the auditorium now runs to the Library face v -64.6; Dippy is at the NW corner (u ~ -526.5, v 8.4)
    if v < -64.6 and u > -521:
        return "south: Carnegie Library (abutting, other lane)"
    if u > -483.6 and v < -4.4:
        return "east: Natural History (abutting, other lane)"
    if v > -4.7 and u < -512.6 and (u - -526.5) ** 2 + (v - 8.4) ** 2 < 4.0 ** 2:
        return "north-west: Dippy the Dinosaur (statue)"
    if v > -4.7 and u > -488.5:
        return "north-east: Forbes Ave trees"
    if v > 8.5 or (v > -4.7 and u < -512.6):
        return "north: Forbes Ave / Schenley Dr Ext trees"
    if u < -518.9:
        return "west: trees along Schenley Dr Ext"
    return "inside the plan (check!)"


cnt, rough, inside_fp, zs = Counter(), {}, Counter(), {}
for j, i in zip(*np.nonzero(only_l)):
    x, y = xs[i], ys[j]
    m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    sd = float(np.std(P[m, 2])) if m.sum() > 2 else -1
    c = cause(x, y, sd); cnt[c] += 1
    inside_fp[c] += bool(shapely.contains_xy(fp, x, y))
    rough.setdefault(c, []).append(sd)
    zs.setdefault(c, []).append(float(DS[j, i] - DE[j, i]))
for c, n in cnt.most_common():
    rr = np.array(rough[c]); rr = rr[rr >= 0]
    print(f"{n:5d}  {c:48s} inside OSM outline {inside_fp[c]:4d}  median z-std {np.median(rr) if len(rr) else -1:.2f}"
          f"  median HAG {np.median(zs[c]):.1f}")
