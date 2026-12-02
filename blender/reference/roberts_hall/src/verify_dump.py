"""Run the kit's lidar verify in-process and dump every disagreement cell (G frame) for diagnosis.

    blender -b blender/roberts_hall.blend --python blender/reference/roberts_hall/src/verify_dump.py

Writes blender/reference/roberts_hall/hero/verify_cells.json: lidar_only / model_only cells with
x, y, u, v, dsm, dem, dsm-dem. Read-only on the .blend (does not save).
"""
import json
import math
from pathlib import Path

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SCRIPTS = ROOT / "blender/scripts"
g = {"REF_JSON": str(ROOT / "blender/reference/roberts_hall/ref.json"), "MODEL_COLLECTION": "ROBERTS_HALL",
     "__name__": "__verify__", "__file__": str(SCRIPTS / "verify_against_lidar.py")}
exec((SCRIPTS / "verify_against_lidar.py").read_text(encoding="utf-8"), g)
dsm, dem = g["dsm"], g["dem"]
nx, c = dsm["nx"], dsm["cell"]
TH = math.radians(-15.5)
C, S = math.cos(TH), math.sin(TH)
out = {}
for key, cells in (("lidar_only", g["only_lidar"]), ("model_only", g["only_model"])):
    rows = []
    for i, j in cells:
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        rows.append(dict(x=x, y=y, u=round(x * C + y * S, 1), v=round(-x * S + y * C, 1), dsm=zd, dem=zg, h=round(zd - zg, 2)))
    out[key] = rows
out["result"] = {k: v for k, v in g["result"].items() if k not in ("worst_cells",)}
p = ROOT / "blender/reference/roberts_hall/hero/verify_cells.json"
p.write_text(json.dumps(out, indent=1))
print("dumped", {k: len(v) for k, v in out.items() if isinstance(v, list)}, "->", p)
# union size, for the masked IoU in classify_cells.py
p.write_text(json.dumps(dict(out, union=len(g["cov_m"] | g["cov_l"])), indent=1))
