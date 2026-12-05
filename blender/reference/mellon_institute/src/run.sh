#!/bin/sh
# rebuild the massing and run the lidar check (analysis helper)
cd C:/Users/Rohan/Documents/code/2026/cmusim
timeout 300 "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mellon_institute.blend --python blender/reference/mellon_institute/src/massing.py 2>&1 | grep -E "massing:|Error|Traceback" 
timeout 400 node scripts/hero.mjs verify mellon_institute >/dev/null 2>&1
python -c "
import json;d=json.load(open('blender/reference/mellon_institute/hero/verify.json'))
for k in ('cells_compared','roof_residual_median_abs','roof_residual_p95_abs','roof_bias_median','iou_lidar_tolerant','cells_lidar_only_beyond_1m','cells_model_only_beyond_1m','lidar_only_sample_xy','model_only_sample_xy','targets_missed'): print(k, d.get(k))
print('worst', d['worst_cells'][:10])
"
