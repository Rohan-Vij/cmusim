"""Run verify_against_lidar inside Blender and dump the disagreement cells for src/iou_cells.py:
    blender -b blender/highmark_center.blend --python blender/reference/highmark_center/src/iou_dump.py
Writes blender/reference/highmark_center/hero/iou_cells.json (never saves the .blend)."""
import json, sys
from pathlib import Path
ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
S = ROOT / "blender/scripts"
g = {"REF_JSON": str(ROOT / "blender/reference/highmark_center/ref.json"), "MODEL_COLLECTION": "HIGHMARK_CENTER",
     "__name__": "__verify__", "__file__": str(S / "verify_against_lidar.py")}
exec((S / "verify_against_lidar.py").read_text(encoding="utf-8"), g)
D = g["dsm"]
out = {"only_lidar": [[D["x0"] + i * D["cell"], D["y0"] + j * D["cell"]] for i, j in g["only_lidar"]],
       "only_model": [[D["x0"] + i * D["cell"], D["y0"] + j * D["cell"]] for i, j in g["only_model"]],
       "residuals": [list(w) for w in g["worst"]],
       "result": g["result"]}
(ROOT / "blender/reference/highmark_center/hero").mkdir(exist_ok=True)
json.dump(out, open(ROOT / "blender/reference/highmark_center/hero/iou_cells.json", "w"))
print("dumped", len(out["only_lidar"]), "lidar-only", len(out["only_model"]), "model-only")
sys.stdout.flush()
import os; os._exit(0)
