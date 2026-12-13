# Returns below the eaves (z 10.0-14.2) near each candidate wall line, to locate walls under the overhangs.
import math
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1020/src/_pts.npy")
OX, OY, TH = 125.0, 180.0, 0.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
X, Y = P[:, 0] - OX, P[:, 1] - OY
U = X * c + Y * s + OX; V = -X * s + Y * c + OY; Z = P[:, 2]
def show(name, m, key):
    k = m & (Z > 9.6) & (Z < 14.3)
    if k.sum() == 0: print(name, "none"); return
    a = key[k]
    print(f"{name}: n={k.sum()} {key is U and 'u' or 'v'} p10/50/90 {np.percentile(a,10):.2f}/{np.median(a):.2f}/{np.percentile(a,90):.2f} z {Z[k].min():.2f}-{Z[k].max():.2f}")
show("N wall", (V > 185.8) & (V < 187.3) & (U > 121) & (U < 130.5), V)
show("E wall main", (U > 130.3) & (U < 131.8) & (V > 179.5) & (V < 186.5), U)
show("W wall main", (U > 119.3) & (U < 120.8) & (V > 180) & (V < 186.5), U)
show("S wall main E", (V > 178.6) & (V < 180) & (U > 128.6) & (U < 131), V)
show("E wall wing", (U > 127.5) & (U < 129.0) & (V > 170) & (V < 175.4), U)
show("S wall wing", (V > 169.3) & (V < 171.2) & (U > 121.8) & (U < 128), V)
