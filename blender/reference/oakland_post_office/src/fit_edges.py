# Edge slices in grid G: outermost lidar returns of each roof level per slice (see NOTES.md).
import json, sys
import numpy as np
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/src")
from frame import to_uv
B = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/"
P = np.load(B + "src/_pts.npy")
u, v = to_uv(P[:, 0], P[:, 1]); z = P[:, 2]

def sl(name, zr, axis, rng, other, step, fn):
    print("==", name)
    a, b = (u, v) if axis == "v" else (v, u)   # slice along 'axis'; report extreme of the other coordinate
    for s0 in np.arange(rng[0], rng[1], step):
        k = (z >= zr[0]) & (z <= zr[1]) & (a >= s0) & (a < s0 + step) & (b >= other[0]) & (b <= other[1])
        if axis == "v":
            k = (z >= zr[0]) & (z <= zr[1]) & (v >= s0) & (v < s0 + step) & (u >= other[0]) & (u <= other[1])
            vals = u[k]
        else:
            k = (z >= zr[0]) & (z <= zr[1]) & (u >= s0) & (u < s0 + step) & (v >= other[0]) & (v <= other[1])
            vals = v[k]
        if k.sum():
            q = np.sort(vals)
            ext = q[:3] if fn == "min" else q[-3:]
            print(f"  {axis} {s0:7.1f}  n={k.sum():4d}  {fn}={ext.round(2).tolist()}  z~{np.median(z[k]):.2f}")

sl("Bouquet face (strip roof, min u)", (3.8, 5.6), "v", (151, 178), (-820, -800), 2, "min")
sl("strip rear edge (max u of strip)", (3.8, 5.6), "v", (151, 178), (-815, -795), 2, "max")
sl("main roof min u (strip/main step)", (0.8, 1.8), "v", (152, 178), (-806, -790), 2, "min")
sl("NW face strip (max v)", (4.0, 5.6), "u", (-814, -803), (170, 186), 1.5, "max")
sl("NW face main (max v)", (0.8, 1.8), "u", (-803, -768), (170, 186), 2, "max")
sl("main SE face (min v)", (0.8, 1.8), "u", (-804, -780), (140, 160), 2, "min")
sl("NE diagonal (max u, main)", (0.8, 1.9), "v", (150, 180), (-800, -760), 1.5, "max")
sl("canopy min v", (1.8, 2.4), "u", (-812, -788), (138, 152), 2, "min")
sl("canopy max v", (1.8, 2.4), "u", (-812, -788), (138, 153), 2, "max")
sl("canopy min u", (1.8, 2.4), "v", (142, 151), (-815, -795), 1, "min")
sl("canopy max u", (1.8, 2.4), "v", (142, 151), (-800, -780), 1, "max")
sl("strip min v (SE end)", (3.8, 5.6), "u", (-815, -803), (145, 160), 1.5, "min")
