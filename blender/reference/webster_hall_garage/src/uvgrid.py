# Height map in the garage frame G (analysis only): origin O = OSM vertex (-524.766, 257.883) at Webster Hall's NW
# corner, u along 22.25 deg (Webster rear line / garage S edge), v along 112.25 deg.
#   python src/uvgrid.py u0 u1 v0 v1 step [stat: p50|max|n|p10]
import math, sys
import numpy as np
R = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/webster_hall_garage/"
OX, OY, A = -524.766, 257.883, math.radians(22.25)
C, S = math.cos(A), math.sin(A)
P = np.load(R + "src/_pts.npy")
dx, dy = P[:, 0] - OX, P[:, 1] - OY
U, V, Z = dx * C + dy * S, -dx * S + dy * C, P[:, 2]
if __name__ == "__main__":
    u0, u1, v0, v1, st = [float(a) for a in sys.argv[1:6]]
    stat = sys.argv[6] if len(sys.argv) > 6 else "p50"
    us = np.arange(u0, u1, st)
    print("     " + "".join(f"{int(round(u))%1000:>4}" for u in us))
    for v in np.arange(v1, v0, -st):
        row = []
        for u in us:
            m = (U >= u) & (U < u + st) & (V >= v - st) & (V < v)
            if not m.sum():
                row.append("   ."); continue
            z = Z[m]
            val = {"p50": np.median(z), "max": z.max(), "p10": np.percentile(z, 10), "n": m.sum()}[stat]
            row.append(f"{val:4.0f}" if stat == "n" else f"{val:4.1f}"[-4:])
        print(f"{v:5.0f}" + "".join(row))
