#!/bin/sh
# rebuild the massing and run the lidar check (analysis helper)
cd C:/Users/Rohan/Documents/code/2026/cmusim
timeout 300 "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/cathedral_of_learning.blend --python blender/reference/cathedral_of_learning/src/massing.py 2>&1 | grep -E "massing:|Error|Traceback|line "
timeout 500 node scripts/hero.mjs verify cathedral_of_learning >/dev/null 2>&1
python -c "
import json;d=json.load(open('blender/reference/cathedral_of_learning/hero/verify.json'))
for k in ('cells_compared','roof_residual_median_abs','roof_residual_p95_abs','roof_bias_median','iou_lidar','iou_lidar_tolerant','cells_lidar_only_beyond_1m','cells_model_only_beyond_1m','lidar_only_sample_xy','model_only_sample_xy','model_max_z','dsm_max_in_footprint','targets_missed'): print(k, d.get(k))
print('worst', d['worst_cells'][:15])
"
