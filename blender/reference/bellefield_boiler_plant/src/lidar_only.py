# Lists the verify's lidar-only / model-only cells in frame P with DSM/DEM heights (diagnostic, no save).
#   blender -b blender/bellefield_boiler_plant.blend --python blender/reference/bellefield_boiler_plant/src/lidar_only.py
import math
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + "/blender/reference/bellefield_boiler_plant/ref.json", "MODEL_COLLECTION": "BELLEFIELD_BOILER_PLANT",
     "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
t = math.radians(68.95); c, s = math.cos(t), math.sin(t)
dsm, dem, nx = g["dsm"], g["dem"], g["nx"]
for tag in ("only_lidar", "only_model"):
    rows = []
    for (i, j) in g[tag]:
        x, y = dsm["x0"] + i, dsm["y0"] + j
        rows.append((round(x * c + y * s, 1), round(-x * s + y * c, 1), round(dsm["z"][j * nx + i], 1),
                     round(dem["z"][j * nx + i], 1), g["in_footprint"](x, y)))
    rows.sort()
    print(tag.upper(), len(rows))
    for r in rows:
        print("  u %7.1f v %6.1f dsm %6.1f dem %6.1f in %s" % r)
