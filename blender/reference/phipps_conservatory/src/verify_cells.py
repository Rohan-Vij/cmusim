"""Phipps diagnostic (headless Blender): run the kit's verify_against_lidar.py and dump the lidar-only / model-only
cells beyond 1 m and the residual cells (frame P u, v) to renders/cells.json.
  blender -b blender/phipps_conservatory.blend --python blender/reference/phipps_conservatory/src/verify_cells.py"""
import json, math
from pathlib import Path
ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF_JSON = str(ROOT / "blender/reference/phipps_conservatory/ref.json")
MODEL_COLLECTION = "PHIPPS_CONSERVATORY"
__file__ = str(ROOT / "blender/scripts/verify_against_lidar.py")
exec(open(__file__).read())
TH = math.radians(43.0); C_, S_ = math.cos(TH), math.sin(TH)
def uv(i, j):
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    return round(x * C_ + y * S_, 2), round(x * -S_ + y * C_, 2), in_footprint(x, y), round(dsm["z"][j * nx + i] - dem["z"][j * nx + i], 2)
out = {"metrics": {k: result[k] for k in ("iou_lidar_tolerant", "roof_residual_median_abs", "roof_residual_p95_abs", "roof_bias_median", "cells_lidar_only_beyond_1m", "cells_model_only_beyond_1m")},
       "lidar_only": [uv(i, j) for i, j in only_lidar], "model_only": [uv(i, j) for i, j in only_model]}
(ROOT / "blender/reference/phipps_conservatory/renders/cells.json").write_text(json.dumps(out))
print("METRICS", out["metrics"])
