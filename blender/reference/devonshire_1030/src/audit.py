# Sorts verify's lidar-only cells (run in Blender): trees / neighbours / other, from the raw returns in each 1 m cell.
#   blender -b blender/devonshire_1030.blend --python blender/reference/devonshire_1030/src/audit.py
# tree: returns spread > 1.5 m (multi-return crown) or p90 above the chimney tops (18.6) or a single cluster > 18.6;
# neighbour: cell centre inside (or within 0.75 m of) a neighbour outline from ref.json; other: the rest (listed).
import json
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "devonshire_1030"
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": SLUG.upper(), "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
ref, dsm, dem = g["ref"], g["dsm"], g["dem"]
P = np.load(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy")
nx, c = dsm["nx"], dsm["cell"]


def pip(x, y, ring):
    ins = False
    for k in range(len(ring)):
        x1, y1 = ring[k]
        x2, y2 = ring[(k + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


cls = {"tree": [], "neighbour": [], "other": []}
for i, j in g["only_lidar"]:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    zg, zd = dem["z"][j * nx + i], dsm["z"][j * nx + i]
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    Z = P[m, 2]
    nb = next((n["id"] for n in ref["neighbors"]
               if any(pip(x + dx, y + dy, n["outer"]) for dx, dy in ((0, 0), (.75, 0), (-.75, 0), (0, .75), (0, -.75)))), None)
    if nb:
        cls["neighbour"].append((x, y, nb))
    elif len(Z) and (Z.max() - Z.min() > 1.5 or np.percentile(Z, 90) > 18.6):
        cls["tree"].append((x, y, round(float(np.percentile(Z, 90)), 1)))
    else:
        cls["other"].append((x, y, round(zd, 2), round(zg, 2), len(Z), round(float(Z.min()), 2) if len(Z) else None,
                             round(float(Z.max()), 2) if len(Z) else None))
print("AUDIT", json.dumps({k: len(v) for k, v in cls.items()}), "of", len(g["only_lidar"]))
nbc = {}
for _, _, n in cls["neighbour"]:
    nbc[n] = nbc.get(n, 0) + 1
print("NEIGHBOURS", nbc)
for o in cls["other"]:
    print("OTHER x %.0f y %.0f dsm %.2f dem %.2f n %d zmin %s zmax %s" % o)
# building-only tolerant IoU: drop tree / neighbour cells from the lidar mask (and every lidar cell whose returns say
# tree, also those touching the model), then redo verify's edge-tolerant comparison
drop = set()
for i, j in g["cov_l"]:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    Z = P[m, 2]
    if (i, j) in g["only_lidar"] and any(abs(x - t[0]) < .01 and abs(y - t[1]) < .01 for t in cls["tree"] + cls["neighbour"]):
        drop.add((i, j))
cov_l = g["cov_l"] - drop
only_l = cov_l - g["dilate"](g["cov_m"])
only_m = g["cov_m"] - g["dilate"](cov_l)
print("BUILDING_ONLY iou_tolerant %.4f (lidar-only %d, model-only %d, union %d)" % (
    1 - (len(only_l) + len(only_m)) / max(len(g["cov_m"] | cov_l), 1), len(only_l), len(only_m), len(g["cov_m"] | cov_l)))
