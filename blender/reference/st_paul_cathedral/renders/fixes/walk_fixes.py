"""Read-only: the real collider (kit/proxies.build_all, in memory, never saved) and walk profiles to the doors after
the review fixes, including the new west chapel-row door. Prints WALKMAX per line (largest step on the floor)."""
import bpy, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies as PX
TH = math.radians(5.4); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
built, rep = PX.build_all(bpy.data.collections["ST_PAUL_CATHEDRAL"], "st_paul_cathedral")
col = next(o for o in built if o.name.startswith("COLLIDER_"))
me = col.data; me.calc_loop_triangles()
cb = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles])
tm = bpy.data.objects["REF_terrain"].data; tm.calc_loop_triangles(); TM = bpy.data.objects["REF_terrain"].matrix_world
tb = BVHTree.FromPolygons([TM @ v.co for v in tm.vertices], [tuple(t.vertices) for t in tm.loop_triangles])
def top(b, x, y, zc):
    h = b.ray_cast(Vector((x, y, zc)), Vector((0, 0, -1)))
    return None if h[0] is None else h[0].z
def walk(name, u0, v0, u1, v1, n=80, zcap=13.5):
    last, mx, worst, stop = None, 0.0, None, None
    for k in range(n + 1):
        t = k / n; u = u0 + (u1 - u0) * t; v = v0 + (v1 - v0) * t; x, y = W(u, v)
        z = max([q for q in (top(cb, x, y, zcap), top(tb, x, y, zcap)) if q is not None], default=None)
        if z is None: continue
        hu = cb.ray_cast(Vector((x, y, z + 0.05)), Vector((0, 0, 1)), 1.8)
        if hu[0] is not None and stop is None: stop = (round(u, 2), round(v, 2), round(z, 3))
        if stop is None and last is not None and abs(z - last) > mx: mx, worst = abs(z - last), (round(u, 2), round(v, 2), round(z - last, 3))
        last = z
    print("WALKMAX", name, round(mx, 3), worst, "first wall/door at", stop)
AX = -338.9
walk("main_centre", AX, 248.0, AX, 265.5)
walk("side_portal_W", -344.15, 248.0, -344.15, 265.5)
walk("side_portal_E", -333.65, 248.0, -333.65, 265.5)
walk("tower_door_W_terrace", -353.35, 261.0, -353.35, 264.0)
walk("east_transept", -303.0, 308.2, -318.5, 308.2)
walk("west_transept", -375.0, 308.2, -359.0, 308.2)
walk("west_aisle_door_from_fifth", -359.2, 250.0, -359.2, 277.0, 120)
walk("west_aisle_door_from_drive", -366.0, 268.0, -359.0, 277.0, 80)
print("COLLIDER", rep["COLLIDER_ST_PAUL_CATHEDRAL"]["tris"])
PX.remove(built)
