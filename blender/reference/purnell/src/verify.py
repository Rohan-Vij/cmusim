"""Run the lidar check on PURNELL (background Blender, read-only):
    blender -b blender/purnell.blend --python blender/reference/purnell/src/verify.py
"""
import json
from pathlib import Path

import bpy

ROOT = Path(bpy.data.filepath).resolve().parents[1]

g = {"REF_JSON": str(ROOT / "blender/reference/purnell/ref.json"),
     "MODEL_COLLECTION": "PURNELL", "__name__": "__v__"}
exec(open(ROOT / "blender/scripts/verify_against_lidar.py").read(), g)
print("VERIFY " + json.dumps(g["result"]))
import sys
if "--cells" in sys.argv:
    d, c = g["dsm"], g["c"]
    cells = [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_lidar"]]
    json.dump(cells, open(sys.argv[sys.argv.index("--cells") + 1], "w"))
if "--worst" in sys.argv:
    for w in g["result"].get("worst_cells", [])[:25]:
        print("WORST", w)
    d, c = g["dsm"], g["c"]
    print("ONLY_MODEL", [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_model"]][:40])
    print("ONLY_LIDAR", [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_lidar"]][:60])
print("UNION", len(g["cov_m"] | g["cov_l"]), "ONLY_LIDAR_N", len(g["only_lidar"]), "ONLY_MODEL_N", len(g["only_model"]))
