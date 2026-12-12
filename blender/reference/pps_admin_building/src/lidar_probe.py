# Lidar probe for PPS Administration Building: dumps points to _pts.npy and prints DSM/raw height maps.
import json, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/pps_admin_building/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
np.save(ROOT + "/blender/reference/pps_admin_building/src/_pts.npy", P)
print(P.shape, P.min(0), P.max(0))
d = ref["dsm"]; nx, ny = d["nx"], d["ny"]
Z = np.array(d["z"]).reshape(ny, nx)
E = np.array(ref["dem"]["z"]).reshape(ny, nx)
step = int(sys.argv[1]) if len(sys.argv) > 1 else 2
print("x0", d["x0"], "y0", d["y0"], "nx", nx, "ny", ny)
for j in range(ny - 1, -1, -step):
    row = "".join(("%3d" % round(Z[j, i])) if Z[j, i] - E[j, i] > 2 else "  ." for i in range(0, nx, step))
    print("%5d" % (d["y0"] + j), row)
print("     " + "".join("%3d" % ((d["x0"] + i) % 1000 // 1 % 100) for i in range(0, nx, step)))
