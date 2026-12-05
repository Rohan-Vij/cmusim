# Lidar-only / model-only cells by the verify_against_lidar.py rule, with model coverage from the massing rings,
# grouped by what the lidar sees there (neighbour outline, inside OSM, tree-like texture). From pipeline/:
#   uv run python ../blender/reference/sei/src/iou_cells.py
import json, math, sys
import numpy as np
from shapely.geometry import Polygon, Point
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
src = open(ROOT + "/blender/reference/sei/src/massing.py").read()
head = src.split("# =====")[0].replace("import bpy", "").replace("import bmesh", "")
g = {}
exec(head, g)
G, R = g["G"], (lambda u0, u1, v0, v1: [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
rings = [g["MAIN_RING"], R(*g["WING"][:4]), R(*g["WING_N"][:4]), R(*g["BRIDGE"][:4]),
         R(g["GAR_W"], g["GAR_E"], g["GAR_S"], g["V_BRIDGE_S"])]
model = [Polygon([G(u, v) for u, v in r]) for r in rings]
ref = json.load(open(ROOT + "/blender/reference/sei/ref.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny = dsm["nx"], dsm["ny"]
fp = Polygon(ref["footprint"][0])
nbs = [(n["id"], n.get("name") or "", Polygon(n["outer"])) for n in ref["neighbors"]]
P = np.load(ROOT + "/blender/reference/sei/src/_pts.npy")
cov_m, cov_l, info = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        pt = Point(x, y)
        if not fp.contains(pt) and fp.exterior.distance(pt) >= 6.0:
            continue
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        if any(m.contains(pt) for m in model):
            cov_m.add((i, j))
        if zd - zg > 2.5:
            cov_l.add((i, j)); info[(i, j)] = (x, y, zd, zg)
dil = lambda S: {(a + da, b + db) for a, b in S for da in (-1, 0, 1) for db in (-1, 0, 1)}
only_l = sorted(cov_l - dil(cov_m)); only_m = sorted(cov_m - dil(cov_l))
print("tolerant IoU (rings)", round(1 - (len(only_l) + len(only_m)) / len(cov_m | cov_l), 4), "lidar-only", len(only_l), "model-only", len(only_m))
groups = {}
for c in only_l:
    x, y, zd, zg = info[c]
    nb = next((f"{i} {n}"[:40] for i, n, p in nbs if p.buffer(1.0).contains(Point(x, y))), None)
    k = (P[:, 0] > x - 0.5) & (P[:, 0] < x + 0.5) & (P[:, 1] > y - 0.5) & (P[:, 1] < y + 0.5)
    sd = float(np.std(P[k, 2])) if k.sum() > 2 else -1
    tag = nb or ("inOSM" if fp.contains(Point(x, y)) else "out") + (" rough" if sd > 0.8 else " flat")
    groups.setdefault(tag, []).append((x, y, round(zd, 1), round(zd - zg, 1), round(sd, 1)))
for k, L in sorted(groups.items(), key=lambda a: -len(a[1])):
    print(f"{k:42s} {len(L):4d}  e.g. {L[:6]}")
for c in only_m[:20]:
    print("model-only", dsm["x0"] + c[0], dsm["y0"] + c[1])
if "map" in sys.argv[1:]:
    ol, om = set(only_l), set(only_m)
    print("map: # model+lidar, m model only(within 1), M model-only, L lidar-only, l lidar within 1 of model; x from", dsm["x0"])
    for j in range(ny - 1, -1, -1):
        row = ""
        for i in range(nx):
            c = (i, j)
            row += ("L" if c in ol else "M" if c in om else "#" if (c in cov_m and c in cov_l) else "m" if c in cov_m else "l" if c in cov_l else " ")
        if row.strip():
            print(f"{dsm['y0'] + j:5.0f} {row}")
if "list" in sys.argv[1:]:
    x0, x1, y0, y1 = [float(a) for a in sys.argv[sys.argv.index("list") + 1:sys.argv.index("list") + 5]]
    for c in only_l:
        x, y, zd, zg = info[c]
        if x0 <= x <= x1 and y0 <= y <= y1:
            u, v = x * g["_c"] + y * g["_s"], -x * g["_s"] + y * g["_c"]
            print(f"  ({x:.0f},{y:.0f}) G({u:.1f},{v:.1f}) dsm {zd:.1f} dem {zg:.1f} h {zd - zg:.1f}")
if "regions" in sys.argv[1:]:
    from collections import Counter
    def region(x, y):
        u, v = x * g["_c"] + y * g["_s"], -x * g["_s"] + y * g["_c"]
        lineN = 218.79 + (u + 394.01) * 0.1356
        if v < g["GAR_S"]: return "S of garage (v < 132.55)"
        if v > lineN - 0.5 and u < -352: return "N of Fifth Ave face"
        if u > -360 and v > 176 : return "NE plaza / exedra / flagpole / RAND gap"
        if u > g["GAR_E"] - 0.5 and v < 176: return "E of garage (neighbour way/543159676, Utica Way)"
        if u < g["U_W"] + 0.5: return "W of W faces (Dithridge St)"
        if -372.6 < u < -344 and 174 < v < 186.4: return "service court (notch)"
        return f"other u {u:.0f} v {v:.0f}"
    cnt = Counter(); hs = {}
    for cc in only_l:
        x, y, zd, zg = info[cc]; k = region(x, y); cnt[k] += 1; hs.setdefault(k, []).append(zd - zg)
    for k, n in cnt.most_common():
        print(f"  {n:4d}  {k:50s} h p50 {np.median(hs[k]):.1f} max {max(hs[k]):.1f}")
