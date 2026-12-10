# Which facade object moves the lidar roof residuals? Removes one object at a time (never saves) and re-runs verify.
import json
import bpy
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_317_319", "CRAIG_317_319"


def run():
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = g["result"]
    return r["roof_residual_median_abs"], r["roof_residual_p95_abs"], r["iou_lidar_tolerant"], r["cells_model_only_beyond_1m"]


print("ALL", run())
names = [o.name for c in bpy.data.collections[TOP].children if not c.name.endswith("_MASSING") for o in c.objects]
for n in names:
    o = bpy.data.objects[n]
    cs = list(o.users_collection)
    for c in cs:
        c.objects.unlink(o)
    print("WITHOUT", n, run())
    for c in cs:
        c.objects.link(o)
