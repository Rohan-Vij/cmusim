"""Lidar check of the NEWELL_SIMON collection (read-only; never saves).
    blender -b blender/newell_simon.blend --python blender/reference/newell_simon/src/verify.py
"""
import json
g = {"REF_JSON": r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/newell_simon/ref.json",
     "MODEL_COLLECTION": "NEWELL_SIMON", "__name__": "__v__"}
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
print("VERIFY", json.dumps({k: v for k, v in r.items() if k not in ("worst_cells",)}))
print("WORST", r["worst_cells"])
