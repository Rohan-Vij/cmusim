# Lidar strip scans for craig_414 (grid G of prof.py). Reads src/_pts.npy (u, v, h above 6.02).
import numpy as np, sys
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_414/src/_pts.npy")
u, v, h = P.T
def q(m, name):
    if m.sum() == 0:
        print(name, "none"); return
    print(name, "n", m.sum(), "u %.2f..%.2f v %.2f..%.2f" % (np.percentile(u[m], 1), np.percentile(u[m], 99), np.percentile(v[m], 1), np.percentile(v[m], 99)),
          "h p10 %.2f p50 %.2f p90 %.2f max %.2f" % tuple(np.percentile(h[m], [10, 50, 90]).tolist() + [h[m].max()]))
# map at 0.5 m, chars: h bins of 0.25 starting at 2.0  (a=2.0-2.25 ...), '.' < 2, '#' > 8
cell = 0.5
u0, u1, v0, v1 = -4, 24, -4, 14
for j in np.arange(v1 - cell, v0 - 1e-6, -cell):
    row = ""
    for i in np.arange(u0, u1, cell):
        m = (u >= i) & (u < i + cell) & (v >= j) & (v < j + cell)
        if not m.any(): row += " "; continue
        z = np.median(h[m])
        row += "." if z < 2 else ("#" if z > 8 else "abcdefghijklmnopqrstuvwxyz"[min(25, int((z - 2) / 0.2))])
    print("%6.2f %s" % (j + cell / 2, row))
print("cols u from", u0, "step", cell, "; letters: a=2.0-2.2 h, each +0.2 ('f'=3.0, 'k'=4.0)")
