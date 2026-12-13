# Render a view with craig_417 linked in for context (in memory only; never saves either .blend):
#   blender -b blender/craig_428_starbucks.blend --python blender/reference/craig_428_starbucks/src/render_ctx.py -- \
#       <render_view.py args> [--ctx]
# Eye / target may be given in grid G as "g:u,v,dz" (dz above REF_terrain for the eye, absolute Z for the target).
import math
import sys

import bpy
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
argv = sys.argv[sys.argv.index("--") + 1:]
OX, OY, TH = -266.0, -8.75, 5.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
G = lambda u, v: (OX + u * _c - v * _s, OY + u * _s + v * _c)
ter = bpy.data.objects["REF_terrain"]
from mathutils.bvhtree import BVHTree
TB = BVHTree.FromPolygons([ter.matrix_world @ v.co for v in ter.data.vertices], [tuple(p.vertices) for p in ter.data.polygons])
for k in ("--eye", "--target"):
    i = argv.index(k) + 1
    if argv[i].startswith("g:"):
        u, v, z = (float(t) for t in argv[i][2:].split(","))
        x, y = G(u, v)
        if k == "--eye":
            z += TB.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))[0].z
        argv[i] = f"{x:.3f},{y:.3f},{z:.3f}"
if "--ctx" in argv:
    with bpy.data.libraries.load(ROOT + "/blender/craig_417.blend", link=False) as (src, dst):
        dst.collections = [n for n in src.collections if n == "CRAIG_417"]
    for c in dst.collections:
        bpy.context.scene.collection.children.link(c)
    argv.remove("--ctx")
sys.argv = [sys.argv[0], "--"] + argv
exec(open(ROOT + "/blender/scripts/render_view.py").read(), {"__name__": "__main__"})
