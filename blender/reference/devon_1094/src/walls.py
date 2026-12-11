# Wall returns under the eaves: lidar points well below the eave level (z 31.5..36.0) near each side of the main
# block, binned by distance across the wall line. Plain python on src/_pts.npy.
import numpy as np
from fit import U, V, Z
EAVE = dict(u0=373.80, u1=386.57, v0=15.12, v1=29.02)
def side(name, across, along, lo, hi, a0, a1):
    m = (along > a0) & (along < a1) & (across > lo) & (across < hi) & (Z > 31.5) & (Z < 36.0)
    print(f"{name}: {m.sum()} pts")
    if m.sum():
        h, e = np.histogram(across[m], bins=np.arange(lo, hi + 0.001, 0.2))
        for k in range(len(h)):
            if h[k]:
                zz = Z[m][(across[m] >= e[k]) & (across[m] < e[k + 1])]
                print(f"   {e[k]:7.2f}..{e[k+1]:7.2f}: {h[k]:3d}  z {zz.min():.2f}..{zz.max():.2f}")
side("E (front, u)", U, V, 384.5, 389.0, 16.0, 19.5)
side("E (front, u) N of portico", U, V, 384.5, 389.0, 24.8, 28.5)
side("W (rear, u)", U, V, 371.5, 376.0, 15.5, 28.5)
side("S (v)", V, U, 13.5, 17.0, 374.0, 386.0)
side("N (v)", V, U, 27.0, 29.6, 378.6, 386.0)
