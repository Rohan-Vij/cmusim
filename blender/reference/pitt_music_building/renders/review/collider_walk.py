"""Review: build the collider in memory (never saves) and profile walk lines to the doors.

    blender -b blender/pitt_music_building.blend --python blender/reference/pitt_music_building/renders/review/collider_walk.py
"""
import bpy, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
TH = math.radians(43.8); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/pitt_music_building/ref.json"))["dem"]
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = int(math.floor(fx)); j0 = int(math.floor(fy)); tx = fx - i0; ty = fy - j0
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
coll = bpy.data.collections["PITT_MUSIC_BUILDING"]
built, rep = proxies.build_all(coll, "pitt_music_building")
col = next(o for o in built if o.name.startswith("COLLIDER"))
deps = bpy.context.evaluated_depsgraph_get()
me = col.evaluated_get(deps).to_mesh(); M = col.matrix_world
vs = [M @ v.co for v in me.vertices]; me.calc_loop_triangles()
bvh = BVHTree.FromPolygons(vs, [tuple(t.vertices) for t in me.loop_triangles])
print("COLLIDER tris", len(me.loop_triangles))
def top(x, y, zmax):
    h = bvh.ray_cast(Vector((x, y, zmax)), Vector((0, 0, -1)), 40)
    return None if h[0] is None else h[0].z
def line(name, u0, v0, u1, v1, n=60, zstart=None):
    print("LINE", name)
    prev = zstart
    for k in range(n + 1):
        t = k / n; u = u0 + (u1 - u0) * t; v = v0 + (v1 - v0) * t
        x, y = W(u, v); g = gz(x, y)
        # what the player would step on: highest collider surface below g + 1.0 (riser reach), else ground
        zc = top(x, y, (prev if prev is not None else g) + 0.6)
        floor = max(g, zc) if zc is not None else g
        # wall check: any collider at knee/chest above the floor?
        wall = []
        for dz in (0.4, 1.0, 1.7):
            h = bvh.ray_cast(Vector((x, y, floor + dz)), Vector((0, 0, 1)), 0.001)
        rise = None if prev is None else floor - prev
        print(f"  u {u:8.2f} v {v:7.2f} grade {g:6.2f} coll {('%.2f' % zc) if zc is not None else '  -  '} floor {floor:6.2f} rise {('%+.2f' % rise) if rise is not None else ''}")
        prev = floor
    # obstacle along the line at knee height
    x0, y0 = W(u0, v0); x1, y1 = W(u1, v1)
    for hz in (0.2, 0.5, 1.0):
        zs = gz(x0, y0) + hz
        dv = Vector((x1 - x0, y1 - y0, 0)); L = dv.length
        h = bvh.ray_cast(Vector((x0, y0, zs)), dv.normalized(), L)
        print("  RAY h", hz, "hit", None if h[0] is None else tuple(round(c, 2) for c in h[0]), "dist", None if h[0] is None else round(h[3], 2))
# main entrance: Bellefield sidewalk -> stair (rises toward -u along v 515.5) -> top landing -> left arch -> door (u -281.07, v 521.4)
line("stair_up", -272.0, 515.5, -279.2, 515.5, 72)
line("landing_to_left_arch", -279.2, 515.5, -281.07, 517.2, 20, zstart=11.30)
line("left_arch_to_door", -281.07, 517.2, -281.07, 521.8, 46, zstart=11.30)
line("right_arch_to_door", -277.9, 516.8, -280.6, 521.0, 40, zstart=11.30)
line("stair_offaxis_v514.9", -272.0, 514.9, -279.2, 514.9, 72)
line("stair_offaxis_v516.2", -272.0, 516.2, -279.2, 516.2, 72)
line("terrace_door", -283.0, 517.0, -285.45, 518.6, 30, zstart=11.30)
# back vestibule (NW face of M_BackPorch, u -289.7) from the lot
line("back_vestibule", -289.7, 551.0, -289.7, 546.5, 45)
# the real rear door (Street View): addition rear wall u ~ -302.4, v 545.45
line("real_rear_door", -302.4, 550.0, -302.4, 545.2, 48)
line("rear_door_via_ne_steps", -300.45, 546.6, -302.4, 546.6, 24)
line("rear_door_from_steps_in", -302.4, 546.6, -302.4, 545.2, 20, zstart=10.88)
print("REPORT", json.dumps(rep))
proxies.remove(built)
# knee/chest rays on the terrace level (FL 11.30) into the loggia; the first hit should be the door wall at v 521.4
def ray_uv(name, u0, v0, u1, v1, z):
    x0, y0 = W(u0, v0); x1, y1 = W(u1, v1)
    d = Vector((x1 - x0, y1 - y0, 0)); L = d.length
    h = bvh.ray_cast(Vector((x0, y0, z)), d.normalized(), L)
    if h[0] is None: print("KRAY", name, z, "clear", round(L, 2)); return
    from math import atan2
    print("KRAY", name, z, "hit at u,v", tuple(round(c, 2) for c in (h[0].x * C + h[0].y * S, -h[0].x * S + h[0].y * C)), "dist", round(h[3], 2))
for z in (11.5, 11.8, 12.3, 13.0):
    ray_uv("left_arch", -281.07, 516.6, -281.07, 523.0, z)
    ray_uv("right_arch", -277.9, 516.6, -277.9, 523.0, z)
    ray_uv("landing_to_door", -279.5, 515.3, -281.07, 523.0, z)
    ray_uv("terrace_door", -285.45, 516.0, -285.45, 520.0, z)
    ray_uv("stair_top_west_along_v515.5", -278.4, 515.5, -287.0, 515.5, z)
