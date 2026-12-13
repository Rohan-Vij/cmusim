# Point-based roof check (the DSM is tree canopy over most of the house, so verify's DSM residual sees only canopy).
# For every 0.5 m cell with lidar returns over the modelled roof: r = (lowest return in the cell) - (model top).
# Cells whose lowest return is > 1.5 m above the model are "canopy only" (no roof return got through) and are counted
# separately. Also replays verify's residual cells and prints their DSM / point values.
#   blender -b blender/craig_west_annex.blend --python blender/reference/craig_west_annex/src/roofcheck.py
import json, math
import bpy, mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_west_annex", "CRAIG_WEST_ANNEX"
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
dg = bpy.context.evaluated_depsgraph_get()
verts, polys = [], []
def walk(c):
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render:
            me = o.evaluated_get(dg).to_mesh()
            off = len(verts)
            verts.extend([o.matrix_world @ v.co for v in me.vertices])
            polys.extend([[off + i for i in p.vertices] for p in me.polygons])
    for ch in c.children:
        walk(ch)
walk(bpy.data.collections[TOP])
bvh = BVHTree.FromPolygons(verts, polys)
down = mathutils.Vector((0, 0, -1))
x0, x1, y0, y1 = -313, -293, 93, 108
st = 0.5
res, canopy, n = [], 0, 0
byp = {}
for x in np.arange(x0, x1, st):
    for y in np.arange(y0, y1, st):
        k = (P[:, 0] >= x) & (P[:, 0] < x + st) & (P[:, 1] >= y) & (P[:, 1] < y + st)
        if not k.any():
            continue
        hit = bvh.ray_cast(mathutils.Vector((x + st / 2, y + st / 2, 500)), down)
        if hit[0] is None or hit[0].z < 9.5:
            continue
        zm = hit[0].z
        zl = P[k, 2].min()
        n += 1
        if zl - zm > 1.5:
            canopy += 1
            continue
        res.append(zl - zm)
        cu = (x + st / 2 + 302) * math.cos(math.radians(5.3)) + (y + st / 2 - 101) * math.sin(math.radians(5.3))
        cv = -(x + st / 2 + 302) * math.sin(math.radians(5.3)) + (y + st / 2 - 101) * math.cos(math.radians(5.3))
        part = ("rear" if cu < -4.4 else "front_gable" if cu > 3 and -1.6 < cv < 4.4 and cv > -0.4 else
                "south_gable" if abs(cu) < 2.7 and cv < -3 else "deck" if -1 < cu < 2.8 and -2.6 < cv < 1.3 else "hips")
        byp.setdefault(part, []).append(zl - zm)
a = np.abs(np.array(res))
print("ROOFCHECK cells %d  roof-return cells %d  canopy-only %d  median|r| %.3f  p95|r| %.3f  bias %.3f"
      % (n, len(res), canopy, np.median(a), np.percentile(a, 95), np.median(res)))
# per-point residuals (no in-cell slope bias): every return over the roof within 1.5 m of the model surface
pr, pb = [], {}
for (x, y, z) in P:
    if not (x0 <= x < x1 and y0 <= y < y1):
        continue
    hit = bvh.ray_cast(mathutils.Vector((x, y, 500)), down)
    if hit[0] is None or hit[0].z < 9.5 or abs(z - hit[0].z) > 1.5:
        continue
    r = z - hit[0].z
    pr.append(r)
    cu = (x + 302) * math.cos(math.radians(5.3)) + (y - 101) * math.sin(math.radians(5.3))
    cv = -(x + 302) * math.sin(math.radians(5.3)) + (y - 101) * math.cos(math.radians(5.3))
    part = ("rear" if cu < -4.4 else "front_gable" if cu > 3 and -0.4 < cv < 4.4 else
            "south_gable" if abs(cu) < 2.7 and cv < -3 else "deck" if -1 < cu < 2.8 and -2.6 < cv < 1.3 else "hips")
    pb.setdefault(part, []).append(r)
pr = np.array(pr)
print("POINTCHECK n %d  median|r| %.3f  p95|r| %.3f  bias %.3f" % (len(pr), np.median(np.abs(pr)), np.percentile(np.abs(pr), 95), np.median(pr)))
for kk, vv in pb.items():
    vv = np.array(vv); print('  ppart %-12s n %4d  median %.3f  median|r| %.3f  p90|r| %.3f' % (kk, len(vv), np.median(vv), np.median(np.abs(vv)), np.percentile(np.abs(vv), 90)))
for kk, vv in byp.items():
    vv = np.array(vv); print('  part %-12s n %3d  median %.3f  median|r| %.3f  p90|r| %.3f' % (kk, len(vv), np.median(vv), np.median(np.abs(vv)), np.percentile(np.abs(vv), 90)))
# verify's residual cells
d, dm = ref["dsm"], ref["dem"]
for j in range(d["ny"]):
    for i in range(d["nx"]):
        x, y = d["x0"] + i, d["y0"] + j
        k = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
        if not k.any():
            continue
        # only report cells in the OSM ring interior with a near-flat 3x3 DSM (as verify does)
        nb = [d["z"][jj * d["nx"] + ii] for jj in range(max(j - 1, 0), min(j + 2, d["ny"])) for ii in range(max(i - 1, 0), min(i + 2, d["nx"]))]
        ring = ref["footprint"][0]
        ins = False
        for q in range(len(ring)):
            (xa, ya), (xb, yb) = ring[q], ring[(q + 1) % len(ring)]
            if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya + 1e-12) + xa:
                ins = not ins
        if ins and max(nb) - min(nb) < 1.0:
            hit = bvh.ray_cast(mathutils.Vector((x, y, 500)), down)
            print("  dsm-flat cell (%.0f, %.0f): dsm %.2f  model %s  points min/med/max %.2f/%.2f/%.2f"
                  % (x, y, d["z"][j * d["nx"] + i], None if hit[0] is None else round(hit[0].z, 2),
                     P[k, 2].min(), np.median(P[k, 2]), P[k, 2].max()))
