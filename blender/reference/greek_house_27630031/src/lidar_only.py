# Classify the lidar-only cells of the IoU check (dsm - dem > 2.5 m, more than one cell from the model, within 6 m of
# the OSM outline): raw points per cell, z spread and top. Tree crowns show a wide z spread and no flat top.
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/greek_house_27630031/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(-24.3)), math.sin(math.radians(-24.3))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny = dsm["nx"], dsm["ny"]
fp = ref["footprint"][0]
RECTS = [(268.30, 299.40, 125.95, 138.45), (276.85, 290.65, 138.35, 143.95), (276.25, 291.35, 143.90, 147.80),
         (290.60, 292.50, 143.00, 147.60), (282.85, 284.95, 125.10, 127.0),
         (262.70, 268.35, 125.80, 130.95), (299.35, 301.95, 125.90, 132.05)]
def inrect(x, y):
    u = x * c + y * s; v = -x * s + y * c
    return any(a <= u <= b and e <= v <= f for a, b, e, f in RECTS)
def seg_d(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def pip(x, y):
    ins = False
    for i in range(len(fp)):
        (x1, y1), (x2, y2) = fp[i], fp[(i + 1) % len(fp)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
def near(x, y, d):
    return pip(x, y) or min(seg_d(x, y, *fp[i], *fp[(i + 1) % len(fp)]) for i in range(len(fp))) <= d
cm, cl = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        if not near(x, y, 6.0): continue
        if inrect(x, y): cm.add((i, j))
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5: cl.add((i, j))
dil = {(i + a, j + b) for i, j in cm for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cl - dil)
print("model cells", len(cm), "lidar cells", len(cl), "lidar-only beyond 1 m", len(only))
cls = {"tree": 0, "other": 0}
rows = []
for i, j in only:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    m = (P[:, 0] >= x - 0.5) & (P[:, 0] < x + 0.5) & (P[:, 1] >= y - 0.5) & (P[:, 1] < y + 0.5)
    zz = P[m, 2]; g = dem["z"][j * nx + i]
    u = x * c + y * s; v = -x * s + y * c
    spread = float(np.ptp(zz)) if len(zz) > 1 else 0.0
    k = "tree" if (len(zz) and spread > 1.0) or (len(zz) and zz.max() - g > 9.5) else "other"
    cls[k] += 1
    rows.append((k, round(x), round(y), round(u, 1), round(v, 1), len(zz), round(float(zz.max()), 2) if len(zz) else None, round(spread, 2), round(g, 2)))
print(cls)
for r in rows:
    if r[0] == "other": print("OTHER", r)
tr = [r for r in rows if r[0] == "tree"]
print("tree cells u range", min(r[3] for r in tr), max(r[3] for r in tr), "v range", min(r[4] for r in tr), max(r[4] for r in tr))
print("tree cells median spread", np.median([r[7] for r in tr]), "median top", np.median([r[6] for r in tr]))
