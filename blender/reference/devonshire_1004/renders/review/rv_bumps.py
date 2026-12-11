"""Read-only: lidar residuals around roof fixtures seen in the top-down imagery (never saves)."""
import bpy, math, numpy as np
from mathutils import Vector
exec(open("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1004/renders/review/rv_checks.py").read().split("parts = {")[0])
for nm, (uc, vc) in {"S-slope square": (122.6, 229.0), "skylight": (122.6, 232.6), "img vent": (122.2, 233.6), "model vent": (123.4, 236.0)}.items():
    rows = []
    for x, y, z in P:
        u, v = G(x, y)
        if abs(u - uc) < 1.0 and abs(v - vc) < 1.0:
            h = bvh.ray_cast(Vector((x, y, 40.0)), Vector((0, 0, -1)))
            if h[0] is not None: rows.append((u, v, z - h[0].z))
    rows = np.array(rows)
    big = rows[rows[:, 2] > 0.12]
    print(nm, "n", len(rows), "median %+.3f" % np.median(rows[:, 2]), "n>0.12:", len(big), [tuple(round(a, 2) for a in r) for r in big[:8]])
