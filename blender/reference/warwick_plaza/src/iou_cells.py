# Lidar-only cells analysis (mirrors verify_against_lidar's tolerant IoU): prints a map of the verify window with
#   '#' model+lidar, 'M' model only, 'L' lidar only (beyond 1 cell of the model), 'l' lidar only within 1 cell,
#   and for L cells the raw-point spread to tell trees (wide z spread / high) from structures (flat).
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/warwick_plaza/ref.json"))
ring = json.loads(sys.argv[1]) if len(sys.argv) > 1 else None
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
DS = np.array(dsm["z"]).reshape(ny, nx); DE = np.array(dem["z"]).reshape(ny, nx)
fp = ref["footprint"][0]
def pip(x, y, r):
    ins = False
    for i in range(len(r)):
        x1, y1 = r[i]; x2, y2 = r[(i + 1) % len(r)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
def dseg(x, y, r):
    best = 1e9
    for i in range(len(r)):
        ax, ay = r[i]; bx, by = r[(i + 1) % len(r)]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(ax + t * dx - x, ay + t * dy - y))
    return best
model = ring
P = np.load(ROOT + "/blender/reference/warwick_plaza/src/_pts.npy")
cm, cl = set(), set()
win = set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        if not pip(x, y, fp) and dseg(x, y, fp) >= 6: continue
        win.add((i, j))
        if pip(x, y, model): cm.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5: cl.add((i, j))
dil = lambda S: {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}
OL = cl - dil(cm); OM = cm - dil(cl)
print("union", len(cm | cl), "lidar_only", len(OL), "model_only", len(OM), "iou_tol", round(1 - (len(OL) + len(OM)) / len(cm | cl), 4))
I = sorted({i for i, j in win}); J = sorted({j for i, j in win})
for j in reversed(J):
    row = ""
    for i in I:
        if (i, j) not in win: row += " "; continue
        k = (i, j)
        if k in cm and k in cl: row += "#"
        elif k in OM: row += "M"
        elif k in cm: row += "m"
        elif k in OL:
            h = DS[j, i] - DE[j, i]
            row += "T" if h > 12 else ("t" if h > 6 else "L")
        elif k in cl: row += "l"
        else: row += "."
    print(f"{dsm['y0'] + j * c:6.0f} {row}")
print("x from", dsm["x0"] + I[0] * c)
