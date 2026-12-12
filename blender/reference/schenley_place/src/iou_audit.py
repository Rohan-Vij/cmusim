# Classify verify's lidar-only cells (dsm-dem > 2.5 within 6 m of the OSM outline, outside the model + 1 cell).
# Model = the grid rectangle below (it is all that's tall). Groups cells by side and lists their DSM heights.
import json, math
import numpy as np
R = json.load(open("blender/reference/schenley_place/ref.json"))
d, e = R["dsm"], R["dem"]
nx, ny, c = d["nx"], d["ny"], d["cell"]
Z = np.array(d["z"]).reshape(ny, nx); E = np.array(e["z"]).reshape(ny, nx)
TH = 43.8
cs, sn = math.cos(math.radians(TH)), math.sin(math.radians(TH))
fp = np.array(R["footprint"][0])
def segdist(p, a, b):
    t = np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1); return np.linalg.norm(a + (b - a) * t - p)
def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
U_W, U_E, V_S, V_N = -325.8, -284.2, 630.85, 678.6
groups = {}
for j in range(ny):
    for i in range(nx):
        x, y = d["x0"] + i * c, d["y0"] + j * c
        p = np.array([x, y])
        if not (pip(x, y, fp) or min(segdist(p, fp[k], fp[(k + 1) % len(fp)]) for k in range(len(fp))) < 6): continue
        if Z[j, i] - E[j, i] <= 2.5: continue
        u, v = x * cs + y * sn, -x * sn + y * cs
        if U_W - 1.5 <= u <= U_E + 1.5 and V_S - 1.5 <= v <= V_N + 1.5: continue
        side = "SW(Ruskin)" if u < U_W else "NE(church)" if u > U_E else "SE(ISB)" if v < V_S else "NW(Bayard)"
        groups.setdefault(side, []).append((round(u, 1), round(v, 1), round(Z[j, i], 1), round(Z[j, i] - E[j, i], 1)))
for k, g in groups.items():
    a = np.array(g)
    print(k, len(g), "u %.1f..%.1f v %.1f..%.1f dsm %.1f..%.1f (h above ground med %.1f)" % (a[:, 0].min(), a[:, 0].max(), a[:, 1].min(), a[:, 1].max(), a[:, 2].min(), a[:, 2].max(), np.median(a[:, 3])))

# Building-only tolerant IoU: lidar mask limited to cells within 2 m of the modelled plan (drops the street trees,
# the trees between the building and First Baptist and the Information Sciences Bldg wall), model mask = the plan.
def in_plan(u, v):
    if not (U_W <= u <= U_E and V_S <= v <= V_N): return False
    if v > 675.5 and (u < -324.0 or u > -286.3): return True   # one-storey corner pieces (21.6, > 2 m above grade)
    return True
cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = d["x0"] + i * c, d["y0"] + j * c
        u, v = x * cs + y * sn, -x * sn + y * cs
        if in_plan(u, v): cov_m.add((i, j))
        if Z[j, i] - E[j, i] > 2.5 and U_W - 2 <= u <= U_E + 2 and V_S - 2 <= v <= V_N + 2: cov_l.add((i, j))
dil = lambda S: {(a + p, b + q) for a, b in S for p in (-1, 0, 1) for q in (-1, 0, 1)}
ol, om = cov_l - dil(cov_m), cov_m - dil(cov_l)
print("building-only tolerant IoU %.4f (lidar-only %d, model-only %d, union %d)" % (1 - (len(ol) + len(om)) / len(cov_m | cov_l), len(ol), len(om), len(cov_m | cov_l)))
