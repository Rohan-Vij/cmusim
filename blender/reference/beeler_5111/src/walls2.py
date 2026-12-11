# Wall-return histograms: points with z in [zlo, zhi] (under the eaves), binned along one axis in a strip.
import numpy as np
A = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/beeler_5111/src/_pts.npy")
u, v, z = A[:, 0], A[:, 1], A[:, 5]
def hist(axis, lo, hi, other, olo, ohi, zlo=23.0, zhi=27.3, step=0.1):
    a = u if axis == "u" else v
    b = v if axis == "u" else u
    m = (a > lo) & (a < hi) & (b > olo) & (b < ohi) & (z > zlo) & (z < zhi)
    print(f"--- {axis} in [{lo},{hi}], {other} in [{olo},{ohi}], z {zlo}..{zhi}: {m.sum()} pts")
    bins = np.arange(lo, hi + step, step)
    c, _ = np.histogram(a[m], bins)
    for k in range(len(c)):
        if c[k]:
            zz = z[m][(a[m] >= bins[k]) & (a[m] < bins[k + 1])]
            print("  %6.2f %3d %s  z %.1f-%.1f" % (bins[k], c[k], "#" * min(c[k], 50), zz.min(), zz.max()))
hist("u", 3.0, 5.5, "v", -3, 3.5)           # NE wall
hist("u", -4.5, -2.5, "v", 1.0, 3.5)       # SW wall of rear block
hist("u", -7.0, -4.5, "v", -3, 0.3)         # SW wall of front wing
hist("v", 3.0, 5.5, "u", -3, 3.5)           # rear wall
hist("v", -5.0, -2.5, "u", -3, -0.5)        # front wall (SW part)
hist("v", -5.5, -3.0, "u", 0.8, 3.6)        # front of the gable bay
hist("u", -1.0, 1.5, "v", -4.5, -3.2)       # SW side wall of the bay
