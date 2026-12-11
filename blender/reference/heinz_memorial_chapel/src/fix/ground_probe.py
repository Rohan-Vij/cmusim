"""Ground profile under the west stair and the north landing (export-pass fixes). Plain python + numpy."""
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/heinz_memorial_chapel/ref.json"))["dem"]
DZ = np.array(d["z"]).reshape(d["ny"], d["nx"])
TH = math.radians(43.26); C, S = math.cos(TH), math.sin(TH)
print("cell", d["cell"])
def W(u, v): return (u * C - v * S, u * S + v * C)
def g(u, v):
    x, y = W(u, v); fi, fj = (x - d["x0"]) / d["cell"], (y - d["y0"]) / d["cell"]
    i0, j0 = int(math.floor(fi)), int(math.floor(fj)); a, b = fi - i0, fj - j0
    return float(DZ[j0, i0]*(1-a)*(1-b) + DZ[j0, i0+1]*a*(1-b) + DZ[j0+1, i0]*(1-a)*b + DZ[j0+1, i0+1]*a*b)
print("west: w -> min/mean/max ground across v 386.4..395.5 (PF u -395.5, w = -395.5 - u)")
for k in range(0, 46):
    w = -1.4 + 0.1 * k * 1.3
    u = -395.5 - w
    gs = [g(u, 386.4 + 9.1 * j / 30) for j in range(31)]
    print(f"w {w:5.2f} u {u:8.2f}  min {min(gs):.3f} mean {np.mean(gs):.3f} max {max(gs):.3f}  axis {g(u,390.95):.3f}")
print("north landing: SAC_N s 2.4..5.2 (u = -362.4 - s), w 0..1.8 (v = 406.4 + w)")
for w in (0, 0.3, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1, 2.5):
    gs = [g(-362.4 - (2.4 + 2.8 * j / 20), 406.4 + w) for j in range(21)]
    print(f"w {w:4.2f} min {min(gs):.3f} max {max(gs):.3f}")
