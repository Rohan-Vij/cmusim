"""Run the lidar check on HAMBURG_HALL (background Blender, read-only):
    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/verify.py
"""
import json

g = {"REF_JSON": r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/hamburg_hall/ref.json",
     "MODEL_COLLECTION": "HAMBURG_HALL", "__name__": "__v__"}
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/scripts/verify_against_lidar.py").read(), g)
print("VERIFY " + json.dumps(g["result"]))
import sys
if "--cells" in sys.argv:
    d, c = g["dsm"], g["c"]
    cells = [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_lidar"]]
    json.dump(cells, open(sys.argv[sys.argv.index("--cells") + 1], "w"))
