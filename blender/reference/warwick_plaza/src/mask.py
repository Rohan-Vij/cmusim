# Flat-roof cell mask: cell = '#' if >=2 points and p10..p90 within [zlo,zhi]; 't' if any point above zhi+1 (tree/over);
# usage: mask.py TH u0 u1 v0 v1 cell zlo zhi
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/warwick_plaza/src/_pts.npy")
TH, u0, u1, v0, v1, cell, zlo, zhi = [float(a) for a in sys.argv[1:9]]
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
nu, nv = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
I = ((u[m] - u0) / cell).astype(int); J = ((v[m] - v0) / cell).astype(int); Z = z[m]
from collections import defaultdict
D = defaultdict(list)
for i, j, h in zip(I, J, Z): D[(i, j)].append(h)
for j in range(nv - 1, -1, -1):
    row = ""
    for i in range(nu):
        L = D.get((i, j))
        if not L: row += " "; continue
        a = np.array(L)
        inb = ((a >= zlo) & (a <= zhi)).mean()
        if inb >= 0.6: row += "#"
        elif inb > 0: row += "+"
        elif a.max() > zhi: row += "t"
        else: row += "."
    print(f"{v0 + j * cell:7.1f} {row}")
print("u from", u0, "cell", cell)
