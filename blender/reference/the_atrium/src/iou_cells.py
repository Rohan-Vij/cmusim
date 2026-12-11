# iou_cells.py: approximate verify's lidar-only cells (model mask = main ring + E wing, in grid G) and print
# them in grid coords with DSM height above ground and the raw point spread (p90-p10) in the cell.
import json, math
import numpy as np
R = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/the_atrium"
ref = json.load(open(R + "/ref.json"))
P = np.load(R + "/src/_pts.npy")
TH = 5.5
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def uv(x, y): return x * c + y * s, -x * s + y * c
def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
MAIN = [(-400.25, 64.28), (-343.62, 64.28), (-343.62, 110.17), (-400.25, 110.17), (-400.25, 98.65), (-396.6, 98.65), (-396.6, 75.8), (-400.25, 75.8)]
EW = [(-343.62, 64.23), (-340.46, 64.23), (-340.46, 100.9), (-336.6, 100.9), (-336.6, 110.6), (-343.62, 110.6)]
fp = ref["footprint"][0]
def near(x, y, d):
    for i in range(len(fp)):
        a = np.array(fp[i]); b = np.array(fp[(i + 1) % len(fp)]); p = np.array((x, y))
        t = max(0, min(1, (p - a).dot(b - a) / (b - a).dot(b - a)))
        if np.linalg.norm(a + (b - a) * t - p) < d: return True
    return False
d, e = ref["dsm"], ref["dem"]
nx, ny = d["nx"], d["ny"]
covm, covl, zz = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = d["x0"] + i, d["y0"] + j
        if not (pip(x, y, fp) or near(x, y, 6.0)): continue
        u, v = uv(x, y)
        if pip(u, v, MAIN) or pip(u, v, EW): covm.add((i, j))
        h = d["z"][j * nx + i] - e["z"][j * nx + i]
        if h > 2.5: covl.add((i, j)); zz[(i, j)] = (d["z"][j * nx + i], h)
dil = {(i + a, j + b) for i, j in covm for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(covl - dil)
print("lidar-only", len(only))
pu, pv = uv(P[:, 0], P[:, 1])
groups = {}
for i, j in only:
    x, y = d["x0"] + i, d["y0"] + j
    u, v = uv(x, y)
    side = "W" if u < -400.25 else "E" if u > -336 else "N" if v > 110 else "S" if v < 64.3 else "IN"
    m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    spread = np.percentile(P[m, 2], 90) - np.percentile(P[m, 2], 10) if m.sum() > 2 else -1
    groups.setdefault(side, []).append((round(u, 1), round(v, 1), round(zz[(i, j)][0], 1), round(zz[(i, j)][1], 1), round(spread, 1)))
for k, g in groups.items():
    print(k, len(g))
    for r in g[:: max(1, len(g) // 15)]: print("   u %.1f v %.1f dsm %.1f h %.1f spread %.1f" % r)

# tolerant IoU with the cells outside the building outline (street trees, parked vans) masked out of the lidar mask
LINTEL = [(-400.25, 75.8), (-399.35, 75.8), (-399.35, 98.65), (-400.25, 98.65)]
def in_bldg(i, j):
    u, v = uv(d["x0"] + i, d["y0"] + j)
    return pip(u, v, MAIN) or pip(u, v, EW) or pip(u, v, LINTEL) or (-400.25 <= u <= -396.6 and 75.8 <= v <= 98.65)
covm2 = covm | {(i, j) for (i, j) in covl if False}
for j in range(ny):
    for i in range(nx):
        u, v = uv(d["x0"] + i, d["y0"] + j)
        if pip(u, v, LINTEL) and (i, j) in covl | covm or (i, j) in covm:
            pass
only_in = [c for c in only if in_bldg(*c)]
only_out = [c for c in only if not in_bldg(*c)]
covl_m = covl - set(only_out)
only_model = covm - {(i + a, j + b) for i, j in covl for a in (-1, 0, 1) for b in (-1, 0, 1)}
print("lidar-only inside outline+recess", len(only_in), "outside", len(only_out), "model-only", len(only_model))
print("tolerant IoU, outside-outline lidar cells masked: %.4f" % (1 - (len(only_in) + len(only_model)) / len(covm | covl_m)))
