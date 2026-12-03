# Classify the verify's lidar-only cells (src/_lidar_only.json, written by iou_cells.py) from the raw points:
# a roof is flat (z spread in the cell < 0.3 m) and sits at a roof level; a crown is rough and spread out.
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/fifth_clyde"
cells = json.load(open(ROOT + "/src/_lidar_only.json"))
P = np.load(ROOT + "/src/_pts.npy")
c, s = math.cos(math.radians(5.55)), math.sin(math.radians(5.55))
rough = flat = empty = 0
groups = {}
for x, y, h in cells:
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[m, 2]
    u, v = x * c + y * s, -x * s + y * c
    side = "E (Clyde St, u>21.4)" if u > 21.4 else "S (Fifth Ave, v<261.8)" if v < 261.8 else \
           "N (v>314.7)" if v > 314.7 else "W / courtyard"
    g = groups.setdefault(side, [0, 0, 0, []])
    if len(z) < 2:
        g[2] += 1
        continue
    sp = np.percentile(z, 90) - np.percentile(z, 10)
    (g.__setitem__(0, g[0] + 1) if sp >= 0.3 else g.__setitem__(1, g[1] + 1))
    g[3].append(h)
for k, (r, f, e, hs) in groups.items():
    print(f"{k:24s} rough {r:3d} flat {f:3d} sparse {e:3d}  height above DEM p10/50/90 {np.round(np.percentile(hs, [10, 50, 90]), 1) if hs else None}")
print("total", len(cells))
