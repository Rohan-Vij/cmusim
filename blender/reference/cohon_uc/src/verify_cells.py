"""Dump the verify mismatch cells (headless Blender, read-only, no save):
    blender -b blender/cohon_uc.blend --python blender/reference/cohon_uc/src/verify_cells.py -- <out.json>
Runs blender/scripts/verify_against_lidar.py and writes only_lidar / only_model cells as world (x, y, dsm-dem)."""
import json, sys
from pathlib import Path
ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
out = sys.argv[sys.argv.index("--") + 1]
g = {"REF_JSON": str(ROOT / "blender/reference/cohon_uc/ref.json"), "MODEL_COLLECTION": "COHON_UC",
     "__name__": "__verify__", "__file__": str(ROOT / "blender/scripts/verify_against_lidar.py")}
exec((ROOT / "blender/scripts/verify_against_lidar.py").read_text(encoding="utf-8"), g)
d = g["dsm"]; dm = g["dem"]; nx = d["nx"]
cell = lambda ij: (round(d["x0"] + ij[0] * d["cell"], 1), round(d["y0"] + ij[1] * d["cell"], 1),
                   round(d["z"][ij[1] * nx + ij[0]] - dm["z"][ij[1] * nx + ij[0]], 2), g["in_footprint"](d["x0"] + ij[0] * d["cell"], d["y0"] + ij[1] * d["cell"]))
json.dump({"only_lidar": [cell(c) for c in g["only_lidar"]], "only_model": [cell(c) for c in g["only_model"]]}, open(out, "w"))
print("dumped", len(g["only_lidar"]), len(g["only_model"]))
