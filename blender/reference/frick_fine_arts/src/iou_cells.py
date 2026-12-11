"""Frick Fine Arts: re-run hero verify's coverage test (1 m DSM cells, dsm-dem > 2.5 vs model ray hit > 2 m) and list
the lidar-only and model-only cells beyond 1 m of the other mask in the plan frame, with height above ground, model top
and point roughness (z spread of the raw points in the cell: trees are rough and multi-layered, roofs are not).
Headless Blender, does not save.  Needs src/_pts.npy (raw points, x y z)."""
import json, math
from pathlib import Path
import bpy, mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
D = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/frick_fine_arts")
r = json.load(open(D / "ref.json"))
P = np.load(D / "src/_pts.npy")
TH = math.radians(59.4); C, S = math.cos(TH), math.sin(TH)
coll = bpy.data.collections["FRICK_FINE_ARTS"]
verts, polys = [], []
def walk(cl):
    for o in cl.objects:
        if o.type != "MESH" or o.hide_render: continue
        mw = o.matrix_world; b = len(verts)
        verts.extend(mw @ v.co for v in o.data.vertices); polys.extend([b + i for i in p.vertices] for p in o.data.polygons)
    for ch in cl.children: walk(ch)
walk(coll)
bvh = BVHTree.FromPolygons(verts, polys)
ds, de = r["dsm"], r["dem"]; nx, ny, c = ds["nx"], ds["ny"], ds["cell"]
fp = [tuple(p) for p in r["footprint"][0]]
def near_fp(x, y, d):
    for k in range(len(fp)):
        (ax, ay), (bx, by) = fp[k], fp[(k + 1) % len(fp)]
        dx, dy = bx - ax, by - ay
        t_ = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
        if math.hypot(ax + dx * t_ - x, ay + dy * t_ - y) < d: return True
    return False
def inside(x, y):
    ins = False
    for k in range(len(fp)):
        (x1, y1), (x2, y2) = fp[k], fp[(k + 1) % len(fp)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
cm, cl, info = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = ds["x0"] + i * c, ds["y0"] + j * c
        if not inside(x, y) and not near_fp(x, y, 6.0): continue
        zd, zg = ds["z"][j * nx + i], de["z"][j * nx + i]
        h = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), mathutils.Vector((0, 0, -1)))
        zm = h[0].z if h[0] is not None else None
        if zm is not None and zm - zg > 2.0: cm.add((i, j))
        if zd - zg > 2.5: cl.add((i, j))
        info[(i, j)] = (x, y, zd, zg, zm)
dil = lambda s: {(i + a, j + b) for (i, j) in s for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cl - dil(cm)); only_m = sorted(cm - dil(cl))
print("lidar-only", len(only_l), "model-only", len(only_m), "union", len(cm | cl),
      "tolerant iou", round(1 - (len(only_l) + len(only_m)) / len(cm | cl), 4))
for tag, cells in (("L", only_l), ("M", only_m)):
    rows = []
    for (i, j) in cells:
        x, y, zd, zg, zm = info[(i, j)]
        m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
        z = P[m, 2]
        u, v = x * C + y * S, -x * S + y * C
        rows.append((tag, round(u, 1), round(v, 1), round(zd - zg, 1), round(zd, 1), round(zm, 2) if zm is not None else -99, len(z),
                     round(float(np.ptp(z)) if len(z) else 0, 1)))
    rows.sort()
    for rr in rows: print("  %s u %7.1f v %6.1f hag %5.1f dsm %5.1f model %6.2f n %3d spread %5.1f" % rr)
