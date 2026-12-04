"""Central Catholic diagnostic (headless Blender): run the kit's verify_against_lidar.py, then list every
lidar-only / model-only cell beyond 1 m in grid G (u, v) with DSM height above ground, and the residual cells.
  blender -b blender/central_catholic.blend --python blender/reference/central_catholic/src/verify_cells.py"""
import math
from pathlib import Path
ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF_JSON = str(ROOT / "blender/reference/central_catholic/ref.json")
MODEL_COLLECTION = "CENTRAL_CATHOLIC"
__file__ = str(ROOT / "blender/scripts/verify_against_lidar.py")
exec(open(__file__).read())
TH = math.radians(5.1); C_, S_ = math.cos(TH), math.sin(TH)
def uv(i, j):
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    return x * C_ + y * S_, -x * S_ + y * C_
print("METRICS", {k: result[k] for k in ("iou_lidar_tolerant", "roof_residual_median_abs", "roof_residual_p95_abs", "roof_bias_median", "cells_lidar_only_beyond_1m", "cells_model_only_beyond_1m")})
for name, cells in (("LIDAR_ONLY", only_lidar), ("MODEL_ONLY", only_model)):
    for i, j in cells:
        u, v = uv(i, j)
        print(name, "u %6.1f v %6.1f hag %5.1f dsm %5.1f" % (u, v, dsm["z"][j * nx + i] - dem["z"][j * nx + i], dsm["z"][j * nx + i]))
