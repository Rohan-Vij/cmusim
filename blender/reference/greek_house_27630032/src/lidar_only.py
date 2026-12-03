# (greek_house_27630032) adapted from greek_house_27630035/src/lidar_only.py with this grid and model plan.
# Which DSM cells count as "lidar only" (DSM - DEM > 2.5 m, within 6 m of the OSM outline, > 1 cell from the model plan)?
# Prints a summary per class: point spread in the cell (std of raw z) separates trees (> 0.6 m) from flat structures.
import json, math, re
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "greek_house_27630032"
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, x0, y0 = dsm["nx"], dsm["ny"], dsm["x0"], dsm["y0"]
TH = -24.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ring = ref["footprint"][0]
P = np.load(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy")
src = open(ROOT + f"/blender/reference/{SLUG}/src/massing.py").read()
ns = {"Z_E": 27.25, "Z_W": 24.6}
for name in ("W_PLAN", "E_PLAN", "BAYS", "ANNEX"):
    mo = re.search(rf"^{name} = \[.*?\]$", src, re.S | re.M)
    exec(mo.group(0), ns)
rings = [ns["W_PLAN"], ns["E_PLAN"]]
boxes = [b[1:5] for b in ns["BAYS"]] + [b[1:5] for b in ns["ANNEX"]] + [(250.5, 252.7, 217.0, 219.75)]
def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def near(x, y, d):
    return min(seg_d(x, y, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))) <= d
def pip(x, y, rg):
    ins = False
    for i in range(len(rg)):
        (x1, y1), (x2, y2) = rg[i], rg[(i + 1) % len(rg)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins
def in_model(u, v):
    return any(pip(u, v, r) for r in rings) or any(a <= u <= b and cc <= v <= dd for a, b, cc, dd in boxes)
cells = []
for j in range(ny):
    for i in range(nx):
        x, y = x0 + i, y0 + j
        if not (pip(x, y, ring) or near(x, y, 6.0)):
            continue
        h = dsm["z"][j * nx + i] - dem["z"][j * nx + i]
        if h <= 2.5:
            continue
        u, v = x * c + y * s, -x * s + y * c
        if any(in_model(u + du, v + dv) for du in (-1.0, 0, 1.0) for dv in (-1.0, 0, 1.0)):
            continue
        m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        zz = P[m, 2]
        cells.append((round(u, 1), round(v, 1), round(h, 2), len(zz), round(zz.max(), 2) if len(zz) else None,
                      round(float(np.std(zz)), 2) if len(zz) else None, round(dem['z'][j * nx + i], 2)))
print(len(cells), "lidar-only cells (u, v, dsm-dem, npts, zmax, zstd, dem)")
tree = [q for q in cells if q[5] is not None and q[5] > 0.6]
flat = [q for q in cells if q[5] is not None and q[5] <= 0.6]
empty = [q for q in cells if q[5] is None]
print("tree-like (std > 0.6):", len(tree), " flat (std <= 0.6):", len(flat), " no raw points:", len(empty))
for q in sorted(flat, key=lambda t: (t[1], t[0])):
    print("  flat", q)
for q in sorted(empty, key=lambda t: (t[1], t[0])):
    print("  empty", q)
