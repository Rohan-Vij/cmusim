"""Review probe 3 (read-only): build the proxies in memory, ray-test the collider at walk heights."""
import bpy, sys, math, json
sys.path.insert(0, "C:/Users/Rohan/Documents/code/2026/cmusim/blender/scripts")
from kit import proxies
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bmesh
coll = bpy.data.collections["SCHENLEY_PLAZA_PAVILION"]
built, rep = proxies.build_all(coll, "schenley_plaza_pavilion")
print(json.dumps({k: {kk: v[kk] for kk in ("tris", "ok")} for k, v in rep.items()}))
col = [o for o in built if o.name.startswith("COLLIDER")][0]
sh = [o for o in built if o.name.startswith("SHADOW")][0]
bm = bmesh.new(); bm.from_mesh(col.data); bm.transform(col.matrix_world)
T = BVHTree.FromBMesh(bm)
# parts of the collider
parts = proxies._loose_parts(bm)
print("collider loose parts", len(parts))
for p in parts:
    zs = [v.co.z for f in p for v in f.verts]; xs = [v.co.x for f in p for v in f.verts]; ys = [v.co.y for f in p for v in f.verts]
    if min(zs) < 2.5:
        print(f"  part faces {len(p):4d} x {min(xs):.2f}..{max(xs):.2f} y {min(ys):.2f}..{max(ys):.2f} z {min(zs):.2f}..{max(zs):.2f}")
A = (-591.6, -279.7)
for zz in (0.25, 0.6, 1.0, 1.5):
    s = ""
    for b in range(0, 360, 1):
        d = Vector((math.sin(math.radians(b)), math.cos(math.radians(b)), 0))
        o0 = Vector((A[0], A[1], 0.14 + zz)) + d * 0.5
        h = T.ray_cast(o0, d, 20)
        s += "#" if h[0] is not None else "."
    print(f"{zz:4.2f} {s}")
# also from outside in, at 1.0 m, 1 deg, count hits
proxies.remove(built)
