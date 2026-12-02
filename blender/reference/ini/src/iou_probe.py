"""Classify the verify's lidar-only cells (neighbour footprint / tree / unexplained). Headless:
   blender -b blender/ini.blend --python blender/reference/ini/src/iou_probe.py"""
import json
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + "/blender/reference/ini/ref.json", "MODEL_COLLECTION": "INI", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
ref, dsm, dem = g["ref"], g["dsm"], g["dem"]
nx, c = dsm["nx"], dsm["cell"]
only = sorted(g["cov_l"] - g["dilate"](g["cov_m"]))
pir = g["point_in_ring"]
def near_ring(x, y, ring, d=1.0):
    return any(pir(x + dx, y + dy, ring) for dx in (-d, 0, d) for dy in (-d, 0, d))
cls = {}
for i, j in only:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
    nb = next((n["id"] for n in ref["neighbors"] if near_ring(x, y, n["outer"])), None)
    k = nb or ("tree?" if zd - zg > 13 else "other")
    cls.setdefault(k, []).append((x, y, round(zd, 1), round(zd - zg, 1)))
for k, v in sorted(cls.items(), key=lambda kv: -len(kv[1])):
    print("ONLY", k, len(v), v[:40])
print("TOTAL", len(only), "union", len(g["cov_m"] | g["cov_l"]))
# tolerant IoU with neighbour-footprint, tree (HAG > 13 m outside the walls) and street-clutter (HAG < 5 m) cells
# taken out of the lidar mask
skip = set()
for i, j in g["cov_l"]:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
    if (i, j) in g["cov_m"]:
        continue
    if any(near_ring(x, y, n["outer"]) for n in ref["neighbors"]) or zd - zg > 13 or zd - zg < 5:
        skip.add((i, j))
cl = g["cov_l"] - skip
ol = cl - g["dilate"](g["cov_m"]); om = g["cov_m"] - g["dilate"](cl)
print("MASKED tolerant IoU", round(1 - (len(ol) + len(om)) / max(len(g["cov_m"] | cl), 1), 4), "left", sorted(ol)[:20], "model-only", len(om))
print("LEFT xy", [(dsm["x0"] + i * c, dsm["y0"] + j * c, round(dsm["z"][j * nx + i], 1)) for i, j in sorted(ol)])
