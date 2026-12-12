import json, sys, bpy
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + "/blender/reference/pitt_alumni_hall/ref.json", "MODEL_COLLECTION": "PITT_ALUMNI_HALL", "__name__": "__v__", "__file__": ROOT + "/blender/scripts/verify_against_lidar.py"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
out = sys.argv[sys.argv.index("--") + 1]
json.dump({"only_lidar": g["only_lidar"], "cov_m": sorted(g["cov_m"])}, open(out, "w"))
