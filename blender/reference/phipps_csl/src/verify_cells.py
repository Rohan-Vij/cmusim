"""CSL diagnostic (headless Blender): run the kit's verify_against_lidar.py and dump the lidar-only / model-only
cells beyond 1 m (world x, y, frame B u, v, inside OSM, DSM HAG) to renders/cells.json.
  blender -b blender/phipps_csl.blend --python blender/reference/phipps_csl/src/verify_cells.py"""
import json, math
from pathlib import Path
ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF_JSON = str(ROOT / "blender/reference/phipps_csl/ref.json")
MODEL_COLLECTION = "PHIPPS_CSL"
__file__ = str(ROOT / "blender/scripts/verify_against_lidar.py")
exec(open(__file__).read())
TH = math.radians(-31.0); C_, S_ = math.cos(TH), math.sin(TH)
def cell(i, j):
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    return (round(x, 1), round(y, 1), round(x * C_ + y * S_, 2), round(-x * S_ + y * C_, 2), in_footprint(x, y),
            round(dsm["z"][j * nx + i], 2), round(dsm["z"][j * nx + i] - dem["z"][j * nx + i], 2))
out = {"metrics": {k: result[k] for k in ("iou_lidar_tolerant", "roof_residual_median_abs", "roof_residual_p95_abs",
                                          "roof_bias_median", "cells_lidar_only_beyond_1m", "cells_model_only_beyond_1m")},
       "lidar_only": [cell(i, j) for i, j in only_lidar], "model_only": [cell(i, j) for i, j in only_model]}
(ROOT / "blender/reference/phipps_csl/renders/cells.json").write_text(json.dumps(out))
print("METRICS", out["metrics"], "inside", sum(1 for t in out["lidar_only"] if t[4]))
# building-only IoU: the tolerant comparison restricted to cells inside the OSM outline or within 2 m of it
# (the verify band is 6 m, and the CSL is ringed by tree crowns 3-6 m off every face)
def near(ij):
    x, y = dsm["x0"] + ij[0] * c, dsm["y0"] + ij[1] * c
    return in_footprint(x, y) or near_footprint(x, y, 2.0)
cm, cl = {k for k in cov_m if near(k)}, {k for k in cov_l if near(k)}
ol, om = cl - dilate(cm), cm - dilate(cl)
print("BUILDING_ONLY_2M", {"cells": len(cm | cl), "lidar_only": len(ol), "model_only": len(om),
                           "iou_tolerant": round(1 - (len(ol) + len(om)) / max(len(cm | cl), 1), 4)})
ins = lambda ij: in_footprint(dsm["x0"] + ij[0] * c, dsm["y0"] + ij[1] * c)
cm, cl = {k for k in cov_m if ins(k)}, {k for k in cov_l if ins(k)}
ol, om = cl - dilate(cm), cm - dilate(cl)
print("BUILDING_ONLY_INSIDE", {"cells": len(cm | cl), "lidar_only": len(ol), "model_only": len(om),
                               "iou_tolerant": round(1 - (len(ol) + len(om)) / max(len(cm | cl), 1), 4)})
