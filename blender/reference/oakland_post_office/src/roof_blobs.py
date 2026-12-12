# Rooftop objects: 0.5 m cells whose max z stands > 0.35 m over the deck, grouped into connected blobs (grid G).
import sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/src")
from frame import to_uv
B = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/"
P = np.load(B + "src/_pts.npy")
u, v = to_uv(P[:, 0], P[:, 1]); z = P[:, 2]
C = 0.5
for name, (u0, u1, v0, v1, deck, inset) in {
        "strip": (-813.85, -804.0, 150.1, 177.75, 4.43, 0.6),
        "main": (-803.6, -768.0, 151.05, 177.75, 1.18, 0.6)}.items():
    nu, nv = int((u1 - u0) / C), int((v1 - v0) / C)
    M = np.full((nv, nu), -99.0)
    k = (u >= u0 + inset) & (u < u1 - inset) & (v >= v0 + inset) & (v < v1 - inset)
    iu = ((u[k] - u0) / C).astype(int); iv = ((v[k] - v0) / C).astype(int)
    np.maximum.at(M, (iv, iu), z[k])
    mask = (M > deck + 0.35) & (M < deck + 4.0)
    lab, n = ndimage.label(mask)
    print("==", name, "blobs", n)
    for i in range(1, n + 1):
        jj, ii = np.where(lab == i)
        if len(jj) < 2: continue
        zs = M[jj, ii]
        print(f"  u {u0 + ii.min() * C:8.2f}..{u0 + (ii.max() + 1) * C:8.2f}  v {v0 + jj.min() * C:7.2f}..{v0 + (jj.max() + 1) * C:7.2f}"
              f"  cells {len(jj):3d}  z med {np.median(zs):.2f} max {zs.max():.2f}")
