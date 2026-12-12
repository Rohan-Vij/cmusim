"""Read-only: fine top-surface profiles (collider, in memory) just in front of each door. Never saves."""
import bpy, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies as PX
TH = math.radians(24.0); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
top = bpy.data.collections["ST_PAUL_CATHEDRAL_RECTORY"]
built, rep = PX.build_all(top, "st_paul_cathedral_rectory")
col = next(o for o in built if o.name.startswith("COLLIDER_"))
me = col.data; me.calc_loop_triangles(); M = col.matrix_world
cb = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles])
def tops(x, y, z0=13.4):
    """all surfaces hit going down from z0 (z, facing up?)"""
    out = []; z = z0
    while True:
        h = cb.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)), 6)
        if h[0] is None: break
        out.append((round(h[0].z, 3), "up" if h[1].z > 0 else "dn")); z = h[0].z - 0.002
        if len(out) > 6: break
    return out
def line(name, pts):
    print("SILL", name)
    for u, v in pts:
        x, y = W(u, v); print("  ", round(u, 2), round(v, 2), tops(x, y))
line("main", [(-299.6 + k * 0.04, 403.6) for k in range(20)] + [(-296.9 + k * 0.04, 403.6) for k in range(10)])
line("side", [(-294.7 + k * 0.04, 378.3) for k in range(14)])
line("north", [(-288.4, 415.9 - k * 0.04) for k in range(14)])
PX.remove(built)
