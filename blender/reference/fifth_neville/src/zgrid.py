# DSM - DEM per 1 m cell (world frame), rows north->south. char: ' ' <=2.5 (not structure), else round(h) in base36
import json, sys
r = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/fifth_neville/ref.json"))
d, e = r["dsm"], r["dem"]
nx, ny = d["nx"], d["ny"]
al = "0123456789abcdefghijklmnopqrstuvwxyz"
mode = sys.argv[1] if len(sys.argv) > 1 else "h"
for j in range(ny - 1, -1, -1):
    row = ""
    for i in range(nx):
        h = d["z"][j * nx + i] - e["z"][j * nx + i]
        if mode == "g":
            row += al[max(0, min(35, int(round((e["z"][j * nx + i] - 3) * 4))))]
        else:
            row += " " if h <= 2.5 else al[min(35, int(round(h)))]
    print(f"{d['y0'] + j:6.0f} {row}")
print("x from", d["x0"])
