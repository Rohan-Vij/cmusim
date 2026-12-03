# Roof / wall edge finder in grid G (TH -24.3 deg): for strips across the building, print the extreme u / v of
# roof-level returns (z band) and wall-face return histograms.
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/greek_house_27630031/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
TH = -24.3
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
zlo, zhi = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (27.9, 29.2)
R = (z > zlo) & (z < zhi)
print("== v extents of roof returns per 1 m u strip")
for uu in np.arange(268, 306, 1.0):
    m = R & (u >= uu) & (u < uu + 1)
    if m.sum() > 3:
        vv = np.sort(v[m]); print(f"u {uu:5.0f}: n {m.sum():4d} v {vv[0]:7.2f} {vv[1]:7.2f} .. {vv[-2]:7.2f} {vv[-1]:7.2f}")
print("== u extents of roof returns per 1 m v strip")
for vv in np.arange(117, 145, 1.0):
    m = R & (v >= vv) & (v < vv + 1)
    if m.sum() > 3:
        uu = np.sort(u[m]); print(f"v {vv:5.0f}: n {m.sum():4d} u {uu[0]:7.2f} {uu[1]:7.2f} .. {uu[-2]:7.2f} {uu[-1]:7.2f}")
