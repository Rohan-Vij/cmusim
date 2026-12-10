# Dump every lidar-only / model-only cell of the verify (beyond 1 m) with G coords, DSM-DEM and point spread.
# Run in Blender after massing.py:  blender -b blender/neville_apartments.blend --python .../src/iou_cells.py
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + "/blender/reference/neville_apartments/ref.json", "MODEL_COLLECTION": "NEVILLE_APARTMENTS",
     "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
ref = g["ref"]; dsm, dem = ref["dsm"], ref["dem"]
P = np.array(ref["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(5.71)), math.sin(math.radians(5.71))
for lbl, cells in (("LIDAR_ONLY", g["only_lidar"]), ("MODEL_ONLY", g["only_model"])):
    for i, j in cells:
        x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
        k = j * dsm["nx"] + i
        m = (abs(P[:, 0] - x) <= 0.5) & (abs(P[:, 1] - y) <= 0.5)
        z = P[m, 2]
        sp = f"pts n {len(z)} p10 {np.percentile(z,10):.2f} p90 {np.percentile(z,90):.2f}" if len(z) else "no pts"
        print(lbl, f"xy ({x:.0f},{y:.0f}) G ({x*c+y*s:.1f},{-x*s+y*c:.1f}) h {dsm['z'][k]-dem['z'][k]:.2f} dsm {dsm['z'][k]:.2f}", sp)
