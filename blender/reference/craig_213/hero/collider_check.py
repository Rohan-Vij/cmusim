# read-only: imports the packed glb and ray-casts the collider at the new rear-yard edges (export pass, M1)
import bpy, math, mathutils
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=ROOT + "/public/models/craig_213.glb")
col = [o for o in bpy.data.objects if o.name.startswith("COLLIDER_")][0]
dg = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(col, dg)
M = col.matrix_world
TH = math.radians(5.07); C, S = math.cos(TH), math.sin(TH)
W = lambda u, v, z: mathutils.Vector((u * C - v * S, u * S + v * C, z))
D = lambda du, dv: mathutils.Vector((du * C - dv * S, du * S + dv * C, 0))
inv = M.inverted()
for name, p, d in (("E top rail z7.22", (-248.5, 124.5, 7.22), (1, 0)), ("E rail z6.80 (mid post line)", (-248.5, 125.58, 6.8), (1, 0)),
                   ("N fence z6.8", (-248.5, 125.5, 6.8), (0, 1)), ("S fence z6.8", (-248.0, 125.5, 6.8), (0, -1)),
                   ("slab down", (-248.5, 125.5, 7.5), None)):
    o = W(*p); dd = D(*d) if d else mathutils.Vector((0, 0, -1))
    hit = bvh.ray_cast(inv @ o, (inv.to_3x3() @ dd).normalized(), 5)
    if hit[0] is None:
        print("CHECK", name, "NO HIT"); continue
    h = M @ hit[0]
    u = h.x * C + h.y * S; v = -h.x * S + h.y * C
    print("CHECK", name, "hit u %.2f v %.2f z %.2f" % (u, v, h.z))
