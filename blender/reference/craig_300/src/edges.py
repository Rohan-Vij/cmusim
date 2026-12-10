# Wall-edge profiles: for bands of v (or u), the extreme u (or v) of returns with h above a threshold.
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
A = np.load(ROOT + "/blender/reference/craig_300/src/_pts.npy")
u, v, h = A.T
def ext(axis, lo, hi, step, hmin, box):
    a, b = (v, u) if axis == "v" else (u, v)
    print(f"--- bands of {axis} {lo}..{hi} step {step}, h>{hmin}, other axis in {box}")
    for x in np.arange(lo, hi, step):
        m = (a >= x) & (a < x + step) & (h > hmin) & (b > box[0]) & (b < box[1])
        if m.sum() < 3: print(f"{x:7.1f}  n={m.sum()}"); continue
        bb = np.sort(b[m])
        print(f"{x:7.1f}  n={m.sum():4d}  min {bb[0]:7.2f} p2 {bb[int(len(bb)*.02)]:7.2f}  p98 {bb[int(len(bb)*.98)]:7.2f} max {bb[-1]:7.2f}")
import sys
ext(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), (float(sys.argv[6]), float(sys.argv[7])))
