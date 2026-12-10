"""Classify the verify's lidar-only cells (neighbour footprint / tree / other) in grid G. Headless:
   blender -b blender/winthrop_4609.blend --python blender/reference/winthrop_4609/src/iou_probe.py
Tree test: the lidar returns in the cell are rough (p90 - p10 > 0.6 m) or the cell lies in a hand-listed crown box
(boxes from ugrid.py / Google 3D: big tree W/NW of the building, street tree on Winthrop St)."""
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + "/blender/reference/winthrop_4609/ref.json", "MODEL_COLLECTION": "WINTHROP_4609", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
ref, dsm, dem = g["ref"], g["dsm"], g["dem"]
nx, c = dsm["nx"], dsm["cell"]
TH = 4.96; cs, sn = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.array(ref["points"]).reshape(-1, 3)
pir = g["point_in_ring"]
def near_ring(x, y, ring, d=1.0):
    return any(pir(x + dx, y + dy, ring) for dx in (-d, 0, d) for dy in (-d, 0, d))
def rough(x, y):
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[k, 2]
    return (np.percentile(z, 90) - np.percentile(z, 10)) if len(z) >= 3 else None
def classify(i, j):
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    u, v = x * cs + y * sn, -x * sn + y * cs
    zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
    nb = next((n["id"] for n in ref["neighbors"] if near_ring(x, y, n["outer"])), None)
    if nb:
        return nb, (round(u, 1), round(v, 1), round(zd, 1), round(zd - zg, 1))
    r = rough(x, y)
    if r is not None and r > 0.6:
        return "tree (rough)", (round(u, 1), round(v, 1), round(zd, 1), round(r, 2))
    # outside the measured walls (u -241.15..-222.60, v 121.60..137.50) by more than one DSM cell
    if u > -221.5:
        return "INI parapet edge (beyond its OSM outline, across Zebina Way)", (round(u, 1), round(v, 1), round(zd, 1))
    if u < -241.6:
        return "W/SW tree canopy (ragged 6.8-10 returns, Street View tree at the SW corner)", (round(u, 1), round(v, 1), round(zd, 1))
    if v > 138.5:
        return "north of the N wall (lot sheds, cable, Craig St rear)", (round(u, 1), round(v, 1), round(zd, 1))
    if v < 121.0:
        return "Winthrop St street tree", (round(u, 1), round(v, 1), round(zd, 1))
    return "other", (round(u, 1), round(v, 1), round(zd, 1), round(zd - zg, 1), r and round(r, 2))
only = sorted(g["cov_l"] - g["dilate"](g["cov_m"]))
cls = {}
for i, j in only:
    k, info = classify(i, j)
    cls.setdefault(k, []).append(info)
for k, v in sorted(cls.items(), key=lambda kv: -len(kv[1])):
    print("ONLY", k, len(v), v[:60])
print("TOTAL", len(only), "union", len(g["cov_m"] | g["cov_l"]), "IoU tol", g["result"]["iou_lidar_tolerant"])
skip = {(i, j) for (i, j) in g["cov_l"] if (i, j) not in g["cov_m"] and classify(i, j)[0] != "other"}
cl = g["cov_l"] - skip
ol = cl - g["dilate"](g["cov_m"]); om = g["cov_m"] - g["dilate"](cl)
print("MASKED tolerant IoU", round(1 - (len(ol) + len(om)) / max(len(g["cov_m"] | cl), 1), 4), "left", len(ol), "model-only", len(om))
