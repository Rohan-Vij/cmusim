# (greek_house_27630262) copied from alumni_house/src/lidar_only.py with this grid and model plan; last column = DEM z.
# Which DSM cells count as "lidar only" (DSM - DEM > 2.5 m, within 6 m of the OSM outline, > 1 cell from the model plan)?
# Prints them in grid G with DSM height above DEM and the max raw-point z / point spread in the cell, to tell trees from roof.
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/greek_house_27630262/ref.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, x0, y0 = dsm["nx"], dsm["ny"], dsm["x0"], dsm["y0"]
TH = -23.7
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ring = ref["footprint"][0]
P = np.load(ROOT + "/blender/reference/greek_house_27630262/src/_pts.npy")
def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def near(x, y, d):
    return min(seg_d(x, y, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))) <= d
def pip(x, y):
    ins = False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins
# model plan in G (roof edges)
boxes = [(311.2, 342.25, 98.95, 111.5), (319.3, 334.2, 89.6, 98.95), (325.6, 327.95, 110.6, 112.35), (311.15, 315.1, 111.5, 114.25), (342.25, 345.0, 105.0, 108.3)]
def in_model(u, v):
    return any(a <= u <= b and cc <= v <= dd for a, b, cc, dd in boxes)
cells = []
for j in range(ny):
    for i in range(nx):
        x, y = x0 + i, y0 + j
        if not (pip(x, y) or near(x, y, 6.0)):
            continue
        h = dsm["z"][j * nx + i] - dem["z"][j * nx + i]
        if h <= 2.5:
            continue
        u, v = x * c + y * s, -x * s + y * c
        # within one cell (8-neighbourhood ~ 1.42 m) of the model?
        if any(in_model(u + du, v + dv) for du in (-1.0, 0, 1.0) for dv in (-1.0, 0, 1.0)):
            continue
        m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        zz = P[m, 2]
        cells.append((round(u, 1), round(v, 1), x, y, round(h, 2), len(zz), round(zz.max(), 2) if len(zz) else None,
                      round(np.std(zz), 2) if len(zz) else None, round(dem['z'][j * nx + i], 2)))
print(len(cells), "lidar-only cells (u, v, x, y, dsm-dem, npts, zmax, zstd)")
for cc in sorted(cells, key=lambda t: (t[1], t[0])):
    print(" ", cc)

# (greek_house_27630262) category summary
cat = {}
for (u, v, x, y, h, n, zmax, zstd, dz) in cells:
    if n == 0:
        k = "dsm-only (no raw points: edge smear / under crowns)"
    elif zmax - dz > 6.0 or (zstd is not None and zstd > 0.7):
        k = "tree crown (z > 6 m above grade or spread > 0.7 m)"
    elif 333.5 <= u <= 341.5 and 87.0 <= v <= 99.0:
        k = "E terrace / deck by the wing (flat 21.7-22.4) and its shrubs"
    elif 315.0 <= u <= 319.3 and 84.0 <= v <= 93.5:
        k = "W ramp / deck railings and shrubs SW of the wing"
    else:
        k = "other low (shrubs, small trees, railings)"
    cat.setdefault(k, []).append((u, v, zmax, zstd))
for k, l in cat.items():
    print(f"{len(l):4d}  {k}  e.g. {l[:3]}")
