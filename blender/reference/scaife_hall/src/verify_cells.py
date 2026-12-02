# Dump every lidar-only / model-only cell of the verify (with grid-G coords, DSM, DEM) for diagnosis. Does not save.
#   blender -b blender/scaife_hall.blend --python blender/reference/scaife_hall/src/verify_cells.py
import json
import math

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + "/blender/reference/scaife_hall/ref.json", "MODEL_COLLECTION": "SCAIFE_HALL", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
dsm, dem = g["dsm"], g["dem"]
nx = dsm["nx"]
c, s = math.cos(math.radians(-15.8)), math.sin(math.radians(-15.8))
for label, cells in (("LIDAR_ONLY", g["only_lidar"]), ("MODEL_ONLY", g["only_model"])):
    print(label, len(cells))
    for i, j in cells:
        x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
        print("  %s w(%.0f,%.0f) G(%.1f,%.1f) dsm %.2f dem %.2f infp %d" % (
            label[0], x, y, x * c + y * s, -x * s + y * c, dsm["z"][j * nx + i], dem["z"][j * nx + i], g["in_footprint"](x, y)))
print("RESULT", json.dumps({k: v for k, v in g["result"].items() if k not in ("worst_cells", "lidar_only_sample_xy", "model_only_sample_xy")}))
