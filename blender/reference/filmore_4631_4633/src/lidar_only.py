# Lists the verify's lidar-only cells (beyond 1 m) in grid G with DSM height above DEM. Run headless (no save).
import json, math
import bpy
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "filmore_4631_4633", "FILMORE_4631_4633"
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
TH = math.radians(6.08)
dsm, dem = g["dsm"], g["dem"]
only = sorted(g["cov_l"] - g["dilate"](g["cov_m"]))
rows = []
for i, j in only:
    x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
    k = j * dsm["nx"] + i
    u, v = x * math.cos(TH) + y * math.sin(TH), -x * math.sin(TH) + y * math.cos(TH)
    rows.append((round(u, 1), round(v, 1), round(dsm["z"][k], 2), round(dsm["z"][k] - dem["z"][k], 2), g["in_footprint"](x, y)))
rows.sort(key=lambda r: (r[1], r[0]))
print("LIDAR_ONLY", len(rows), "UNION", len(g["cov_m"] | g["cov_l"]), "MODEL_ONLY", len(g["cov_m"] - g["dilate"](g["cov_l"])))
for r in rows:
    print("LO", *r)
