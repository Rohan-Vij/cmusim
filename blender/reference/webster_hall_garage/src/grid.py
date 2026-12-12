# Coded height map of the DSM / points around the garage (analysis only).
#   python src/grid.py [x0 x1 y0 y1 step]
import json, sys
import numpy as np
R = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/webster_hall_garage/"
ref = json.load(open(R + "ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
np.save(R + "src/_pts.npy", P)
a = [float(v) for v in sys.argv[1:]] or [-570, -470, 250, 305, 2]
x0, x1, y0, y1, st = a
print("    " + "".join(f"{int(x)%100:>3}" for x in np.arange(x0, x1, st)))
for y in np.arange(y1, y0, -st):
    row = []
    for x in np.arange(x0, x1, st):
        m = (P[:, 0] >= x) & (P[:, 0] < x + st) & (P[:, 1] >= y - st) & (P[:, 1] < y)
        row.append(f"{np.median(P[m,2]):3.0f}" if m.sum() else "  .")
    print(f"{y:4.0f}" + "".join(row))
