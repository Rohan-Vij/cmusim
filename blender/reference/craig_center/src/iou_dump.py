"""Run verify_against_lidar inside Blender and dump the disagreement cells for src/iou_cells.py:
    blender -b blender/craig_center.blend --python blender/reference/craig_center/src/iou_dump.py
Writes blender/reference/craig_center/hero/iou_cells.json (never saves the .blend)."""
import json
import os
import sys
from pathlib import Path

import bpy

ROOT = Path(bpy.data.filepath).resolve().parents[1]
S = ROOT / "blender/scripts"
g = {"REF_JSON": str(ROOT / "blender/reference/craig_center/ref.json"), "MODEL_COLLECTION": "CRAIG_CENTER",
     "__name__": "__verify__", "__file__": str(S / "verify_against_lidar.py")}
exec((S / "verify_against_lidar.py").read_text(encoding="utf-8"), g)
D = g["dsm"]
out = {"only_lidar": [[D["x0"] + i * D["cell"], D["y0"] + j * D["cell"]] for i, j in g["only_lidar"]],
       "only_model": [[D["x0"] + i * D["cell"], D["y0"] + j * D["cell"]] for i, j in g["only_model"]],
       "cov_m": [[D["x0"] + i * D["cell"], D["y0"] + j * D["cell"]] for i, j in g["cov_m"]],
       "cov_l": [[D["x0"] + i * D["cell"], D["y0"] + j * D["cell"]] for i, j in g["cov_l"]],
       "residuals": [list(w) for w in g["worst"]],
       "result": g["result"]}
(ROOT / "blender/reference/craig_center/hero").mkdir(exist_ok=True)
json.dump(out, open(ROOT / "blender/reference/craig_center/hero/iou_cells.json", "w"))
print("dumped", len(out["only_lidar"]), "lidar-only", len(out["only_model"]), "model-only")
sys.stdout.flush()
os._exit(0)
