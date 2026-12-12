# z percentiles of lidar returns inside G-rectangles (parapets, decks, rooftop units).
import sys
import numpy as np
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/src")
from frame import to_uv
B = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/"
P = np.load(B + "src/_pts.npy")
u, v = to_uv(P[:, 0], P[:, 1]); z = P[:, 2]
R = {
    "strip deck": (-812.5, -805.5, 152, 176),
    "strip par Bouquet (u -813.85..-813.3)": (-813.85, -813.3, 152, 176),
    "strip par NW (v 177.2..177.75)": (-813, -805, 177.2, 177.75),
    "strip par SE (v 150.1..150.6)": (-813, -805, 150.1, 150.6),
    "strip rear edge (u -804.6..-804.0)": (-804.6, -804.0, 152, 176),
    "main deck": (-800, -780, 153, 175),
    "main par NW (v 177.2..177.75)": (-800, -775, 177.2, 177.75),
    "main par SE (v 151.05..151.5)": (-803, -792, 151.05, 151.5),
    "main near step (u -803.5..-803.0)": (-803.5, -803.0, 152, 176),
    "canopy": (-807.5, -797, 143.2, 150),
    "canopy edge SE (v 142.6..143.0)": (-807.5, -797, 142.6, 143.0),
}
for n, (u0, u1, v0, v1) in R.items():
    k = (u >= u0) & (u <= u1) & (v >= v0) & (v <= v1)
    q = np.percentile(z[k], [5, 10, 50, 90, 95]) if k.sum() else []
    print(f"{n:42s} n={k.sum():5d}  p5/10/50/90/95 = {np.round(q, 2).tolist()}")
