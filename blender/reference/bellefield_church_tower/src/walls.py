"""Wall-face positions per height band from lidar side returns (analysis helper). python walls.py [theta]"""
import sys
import numpy as np
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
cx, cy = -539.4, 203.0
th = np.radians(float(sys.argv[1]) if len(sys.argv) > 1 else 20.0)
u = (P[:, 0] - cx) * np.cos(th) + (P[:, 1] - cy) * np.sin(th)
v = -(P[:, 0] - cx) * np.sin(th) + (P[:, 1] - cy) * np.cos(th)
z = P[:, 2]
faces = {"N(+v)": (v, u, 1.5, 4.0, -2.5, 2.5), "S(-v)": (-v, u, 2.5, 5.0, -2.0, 2.5),
         "E(+u)": (u, v, 2.0, 4.5, -3.0, 1.8), "W(-u)": (-u, v, 2.2, 4.5, -2.5, 1.8)}
for name, (d, t, d0, d1, t0, t1) in faces.items():
    print(name)
    for z0 in range(12, 44, 2):
        m = (d > d0) & (d < d1) & (t > t0) & (t < t1) & (z >= z0) & (z < z0 + 2)
        if m.sum():
            print(f"  z {z0}-{z0+2}: n {m.sum():3d}  d med {np.median(d[m]):.2f}  p10 {np.percentile(d[m],10):.2f}  p90 {np.percentile(d[m],90):.2f}")
