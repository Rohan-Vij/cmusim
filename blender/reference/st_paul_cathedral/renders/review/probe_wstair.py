"""Read-only: fine profile of the west transept stair (visual FACADE_W = exact collider in the walk zone). Never saves."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH = math.radians(5.4); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
o = bpy.data.objects["ST_PAUL_CATHEDRAL_FACADE_W"]; M = o.matrix_world; me = o.data; me.calc_loop_triangles()
bvh = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles])
for vv in (306.5, 308.2, 309.9):
    last = None; out = []
    for k in range(0, 80):
        u = -368.0 + k * 0.1; x, y = W(u, vv)
        h = bvh.ray_cast(Vector((x, y, 12.5)), Vector((0, 0, -1)))
        z = None if h[0] is None else round(h[0].z, 3)
        if z != last: out.append((round(u, 2), z)); last = z
    print("WSTAIR", vv, out)
