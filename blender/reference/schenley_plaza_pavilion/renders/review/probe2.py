"""Review probe 2 (read-only): pad vs DEM, seam orientation/offset, pole tops vs underside, curtain bays."""
import bpy, json, math, mathutils, bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
D = json.load(open(ROOT + "/blender/reference/schenley_plaza_pavilion/ref.json"))["dem"]
def dem(x, y):
    nx, ny, c = D["nx"], D["ny"], D["cell"]
    fx, fy = (x - D["x0"]) / c, (y - D["y0"]) / c
    i, j = int(math.floor(fx)), int(math.floor(fy)); tx, ty = fx - i, fy - j
    z = lambda a, b: float(D["z"][min(max(b, 0), ny - 1) * nx + min(max(a, 0), nx - 1)])
    return (z(i, j) * (1 - tx) + z(i + 1, j) * tx) * (1 - ty) + (z(i, j + 1) * (1 - tx) + z(i + 1, j + 1) * tx) * ty
dg = bpy.context.evaluated_depsgraph_get()
def bvh(name):
    o = bpy.data.objects[name]; bm = bmesh.new(); bm.from_object(o, dg); bm.transform(o.matrix_world)
    return BVHTree.FromBMesh(bm), bm
pad, padbm = bvh("F_FloorPavers")
mem, membm = bvh("M_Membrane")
seam, seambm = bvh("D_Seams")
cur, curbm = bvh("F_Curtains")
# pad vs DEM on a 0.5 m grid inside the pad
diffs = []
for ix in range(-44, 45):
    for iy in range(-46, 46):
        x, y = -591.6 + ix * 0.5, -279.7 + iy * 0.5
        hit = pad.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))
        if hit[0] is None or hit[1].z < 0.5: pass
        if hit[0] is None: continue
        diffs.append((hit[0].z - dem(x, y), x, y))
diffs.sort()
print("pad-dem n", len(diffs), "min", diffs[0], "max", diffs[-1], "median", diffs[len(diffs)//2][0])
# seams: normal direction and gap to membrane underside
nz = [f.normal.z for f in seambm.faces]
print("seam faces", len(nz), "normal z <0:", sum(1 for v in nz if v < 0), ">0:", sum(1 for v in nz if v > 0))
gaps = []
for f in list(seambm.faces)[::7]:
    c = f.calc_center_median()
    h = mem.ray_cast(c + Vector((0, 0, 0.001)), Vector((0, 0, 1)))
    if h[0] is not None: gaps.append(h[3] + 0.001)
gaps.sort(); print("seam->underside gap n", len(gaps), "min %.4f med %.4f max %.4f" % (gaps[0], gaps[len(gaps)//2], gaps[-1]))
# membrane underside visible from below: cast up from 1.6 m at several points; report the face normal of first hit
A = (-591.6, -279.7)
ups = []
for r in (1, 3, 5, 7, 9):
    for b in range(0, 360, 30):
        x, y = A[0] + r * math.sin(math.radians(b)), A[1] + r * math.cos(math.radians(b))
        h = mem.ray_cast(Vector((x, y, 1.6)), Vector((0, 0, 1)))
        if h[0] is not None: ups.append(h[1].z)
print("membrane first hit from below: n", len(ups), "facing down", sum(1 for v in ups if v < 0))
# from above, first hit normal up
dn = []
for r in (1, 3, 5, 7, 9):
    for b in range(0, 360, 30):
        x, y = A[0] + r * math.sin(math.radians(b)), A[1] + r * math.cos(math.radians(b))
        h = mem.ray_cast(Vector((x, y, 30)), Vector((0, 0, -1)))
        if h[0] is not None: dn.append(h[1].z)
print("membrane from above: n", len(dn), "facing up", sum(1 for v in dn if v > 0))
# hem height around + eave clear height at pole line
# horizontal ray at 1.0 m from A out every 2 deg: what is hit (curtains) vs none (open bay)
hits = []
for b in range(0, 360, 2):
    d = Vector((math.sin(math.radians(b)), math.cos(math.radians(b)), 0))
    h = cur.ray_cast(Vector((A[0], A[1], dem(*A) + 1.0)), d, 20)
    hits.append(1 if h[0] is not None else 0)
print("curtain hit fraction at 1.0 m", sum(hits) / len(hits))
s = ''.join('#' if h else '.' for h in hits); print(s)
for zz in (0.3, 2.5):
    hh = []
    for b in range(0, 360, 2):
        d = Vector((math.sin(math.radians(b)), math.cos(math.radians(b)), 0))
        h = cur.ray_cast(Vector((A[0], A[1], dem(*A) + zz)), d, 20)
        hh.append('#' if h[0] is not None else '.')
    print(zz, ''.join(hh))
# poles: top into underside?
for i in range(15):
    o = bpy.data.objects[f"M_Pole_{i:02d}"]
    xs = [o.matrix_world @ v.co for v in o.data.vertices]
    cx = sum(v.x for v in xs)/len(xs); cy = sum(v.y for v in xs)/len(xs)
    h = mem.ray_cast(Vector((cx, cy, 1.6)), Vector((0, 0, 1)))
    hz = h[0].z if h[0] else None
    print(f"pole {i:02d} ({cx:.2f},{cy:.2f}) dem {dem(cx,cy):.2f} top 3.53 underside-hit {hz}")
# mast top vs crown / membrane
h = mem.ray_cast(Vector((A[0]+0.3, A[1], 5)), Vector((0, 0, 1)))
print("membrane underside near mast at r0.3:", h[0])
