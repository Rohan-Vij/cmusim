# Read-only walk check for ANSYS Hall (export pass, review defects 1 and 2). Never saves.
#   blender -b blender/ansys_hall.blend --python blender/reference/ansys_hall/src/walk_check.py
# Builds a BVH of the colliding geometry (everything under ANSYS_HALL except *_DETAIL collections and cm_collide = 0
# objects, i.e. what kit/proxies.py feeds the collider) and walks the centre line from the Maker Court (u -23) up the
# stair, along the walkway and onto the east landing (u 6), at v -335.1. Every 0.1 m it drops a ray for the floor
# height, then casts sideways rays at knee / chest / head height for the clear width and a forward ray for walls.
# Fails when a floor step exceeds the player's 0.36 m STEP, the clear width drops under 1.0 m, or a wall blocks.
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TOP = "ANSYS_HALL"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
STEP, MIN_W = 0.36, 1.0


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def objs(c, det=False):
    out = []
    d = det or c.name.endswith("_DETAIL")
    for o in c.objects:
        out.append((o, d))
    for ch in c.children:
        out += objs(ch, d)
    return out


dg = bpy.context.evaluated_depsgraph_get()
V, F = [], []
for o, det in objs(bpy.data.collections[TOP]):
    if det or o.type != "MESH" or o.hide_render or o.get("cm_collide", 1) == 0:
        continue
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    base = len(V)
    V += [o.matrix_world @ v.co for v in me.vertices]
    F += [[base + i for i in p.vertices] for p in me.polygons]
    e.to_mesh_clear()
bvh = BVHTree.FromPolygons(V, F)

eu, ev = Vector((*W(1, 0), 0)), Vector((*W(0, 1), 0))
v_line = -335.1
z = 9.5
prev = None
worst_step, min_w, fails = 0.0, 99.0, []
u = -23.0
while u <= 6.0 + 1e-6:
    x, y = W(u, v_line)
    loc, n, i, d = bvh.ray_cast(Vector((x, y, z + 0.6)), Vector((0, 0, -1)), 4.0)
    if loc is None and u < -20.75:              # Maker Court: terrain, not the model (DEM 7.93-8.03)
        fz = 8.0
    elif loc is None:
        fails.append((round(u, 1), "no floor"))
        u += 0.1
        continue
    else:
        fz = loc.z
    if prev is not None:
        dz = fz - prev
        worst_step = max(worst_step, abs(dz))
        if dz > STEP + 1e-3:
            fails.append((round(u, 1), f"step {dz:.2f}"))
    prev = fz
    z = fz
    p = Vector((x, y, 0))
    for hz in (0.4, 1.2, 1.8):
        q = p + Vector((0, 0, fz + hz))
        l1, *_ = bvh.ray_cast(q, ev, 10.0)
        l2, *_ = bvh.ray_cast(q, -ev, 10.0)
        wd = (l1 - q).length if l1 else 10.0
        wd += (l2 - q).length if l2 else 10.0
        min_w = min(min_w, wd)
        if wd < MIN_W:
            fails.append((round(u, 1), f"width {wd:.2f} at +{hz}"))
        lf, *_ = bvh.ray_cast(q, eu, 0.15)
        if lf is not None and hz > STEP:
            fails.append((round(u, 1), f"wall ahead at +{hz}"))
    if abs(u - round(u)) < 0.05:
        print(f"  u {u:6.1f}  floor {fz:6.2f}")
    u += 0.1
print(f"WALK_CHECK worst_step={worst_step:.3f} min_clear_width={min_w:.2f} fails={len(fails)}")
for f in fails[:20]:
    print("  FAIL", f)
