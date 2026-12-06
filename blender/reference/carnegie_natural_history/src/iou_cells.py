"""Attribute the lidar-only cells of the tolerant IoU (same masks as blender/scripts/verify_against_lidar.py).
Needs src/_model_top.npy (src/_dump_top.py in Blender after massing).  Run from pipeline/:
    uv run python ../blender/reference/carnegie_natural_history/src/iou_cells.py"""
import json, math
import numpy as np
import shapely
from scipy import ndimage
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
r = json.load(open(HERE / "ref.json")); d, e = r["dsm"], r["dem"]; nx, ny = d["nx"], d["ny"]
DS = np.array(d["z"]).reshape(ny, nx); DE = np.array(e["z"]).reshape(ny, nx); M = np.load(HERE / "src" / "_model_top.npy")
X, Y = np.meshgrid(d["x0"] + np.arange(nx), d["y0"] + np.arange(ny))
TH = math.radians(18.5); C, S = math.cos(TH), math.sin(TH)
U, V = X * C + Y * S, -X * S + Y * C
fp = shapely.Polygon(r["footprint"][0])
near = shapely.contains_xy(fp.buffer(6.0), X, Y)
inside = shapely.contains_xy(fp, X, Y)
lid = (DS - DE > 2.5) & near
mod = np.isfinite(M) & (M - DE > 2.0) & near
dil = ndimage.binary_dilation(mod, structure=np.ones((3, 3)))
only_l = lid & ~dil
only_m = mod & ~ndimage.binary_dilation(lid, structure=np.ones((3, 3)))
uni = (lid | mod).sum()
print(f"tolerant IoU {1 - (only_l.sum() + only_m.sum()) / uni:.4f}  lidar-only {only_l.sum()}  model-only {only_m.sum()}  union {uni}")
left = only_l.copy()
groups = []
names = {"way/154257484": "Carnegie Music Hall (way/154257484, other lane)", "way/31899524": "Carnegie Library (way/31899524, other lane)",
         "way/31899525": "Carnegie Museum of Art hero (way/31899525)", "way/329218882": "Alcohol House (way/329218882, out of scope)"}
for key, label in names.items():
    polys = [shapely.Polygon(n["outer"]).buffer(2.0) for n in r["neighbors"] if n["id"].split("#")[0] == key]
    if not polys: continue
    m = left & shapely.contains_xy(shapely.union_all(polys), X, Y)
    groups.append((label, m)); left &= ~m
terr = left & (U > -486) & (U < -405) & (V > -7.5) & (V < 17) & (DS - DE < 9)
groups.append(("the 8.6 m clipped hedge (a block of pleached trees, Street View Sep 2026) in front of the west Forbes range and the portico surroundings (outside the outline)", terr)); left &= ~terr
# vegetation: rough DSM (3x3 range > 1.5 m) or low (HAG < 12) outside the outline
rough = (ndimage.maximum_filter(DS, 3) - ndimage.minimum_filter(DS, 3)) > 1.5
veg = left & ~inside & (rough | (DS - DE < 12))
groups.append(("trees and shrubs around the building (rough or low canopy, outside the outline)", veg)); left &= ~veg
groups.append(("other / unexplained", left))
for label, m in groups:
    print(f"{m.sum():5d}  inside outline {int((m & inside).sum()):4d}  {label}")
rest = np.argwhere(left)
for j, i in rest[:: max(len(rest) // 15, 1)][:15]:
    print(f"   other: u {U[j, i]:7.1f} v {V[j, i]:7.1f} dsm {DS[j, i]:6.2f} hag {DS[j, i] - DE[j, i]:5.1f} model {M[j, i]:.2f}")
