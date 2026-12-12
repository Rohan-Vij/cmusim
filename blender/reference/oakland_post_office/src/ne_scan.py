# NE side: march outward in +u along each 0.5 m v-row through 0.25 m cells; the roof ends at the first cell that is
# empty or not flat roof (z outside 0.9..1.75 or spread > 0.35). Trees overhang this side, so report both.
import sys
import numpy as np
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/src")
from frame import to_uv
B = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/"
P = np.load(B + "src/_pts.npy")
u, v = to_uv(P[:, 0], P[:, 1]); z = P[:, 2]
C = 0.25
for v0 in np.arange(140.0, 181.0, 0.5):
    rowk = (v >= v0) & (v < v0 + 0.5) & (u > -800) & (u < -755)
    uu, zz = u[rowk], z[rowk]
    last = None; reason = ""
    gaps = 0
    for u0 in np.arange(-792.0, -755.0, C):
        k = (uu >= u0) & (uu < u0 + C)
        if not k.any():
            gaps += 1
            if gaps >= 3: reason = "empty"; break
            continue
        gaps = 0
        zs = zz[k]
        if zs.max() > 1.85 or zs.min() < 0.85:
            reason = f"z {zs.min():.1f}..{zs.max():.1f}"; break
        last = u0 + C
    print(f"v {v0:6.1f}  roof to u {last if last is None else round(last, 2)}  stop: {reason}")
