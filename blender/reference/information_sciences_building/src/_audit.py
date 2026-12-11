"""Export-pass audit (read-only, never saves): glass with an opaque face < 0.2 m behind it, and BFS walks over the
collidable meshes + REF terrain from the Bellefield sidewalk to the main doors (via the stair, and via the ramp with
the stair blocked), to the EXIT and garage doors.  Writes renders/review/audit_after_fix.json.

    blender -b blender/information_sciences_building.blend --python blender/reference/information_sciences_building/src/_audit.py
"""
import heapq
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
TOP = "INFORMATION_SCIENCES_BUILDING"
TH = math.radians(19.2)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (-610 + u * C - v * S, 264 + u * S + v * C)


def G(x, y):
    x, y = x + 610, y - 264
    return (x * C + y * S, -x * S + y * C)


def objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += objs(ch)
    return out


def path_of(o, root):
    res = []

    def walk(c, trail):
        if o.name in c.objects:
            res.extend(trail + [c.name])
        for ch in c.children:
            walk(ch, trail + [c.name])
    walk(root, [])
    return res


top = bpy.data.collections[TOP]
model = [o for o in objs(top) if o.type == "MESH" and not o.hide_render]
dg = bpy.context.evaluated_depsgraph_get()


def tris_of(o, keep=lambda mname: True):
    me = o.evaluated_get(dg).to_mesh()
    mw = o.matrix_world
    V = [mw @ v.co for v in me.vertices]
    P = []
    for p in me.polygons:
        mn = o.material_slots[p.material_index].material.name if o.material_slots else ""
        if keep(mn):
            P.append(([V[i] for i in p.vertices], mn, p.normal.copy(), p.area))
    o.evaluated_get(dg).to_mesh_clear()
    return P


def bvh(polys):
    verts, faces = [], []
    for pts, *_ in polys:
        i = len(verts)
        verts += [tuple(p) for p in pts]
        faces.append(tuple(range(i, i + len(pts))))
    return BVHTree.FromPolygons(verts, faces, epsilon=0.0)


# ---- glass with opaque faces behind it
opaque, glass = [], []
for o in model:
    for pts, mn, n, a in tris_of(o):
        (glass if "Glass" in mn else opaque).append((pts, mn, n, a, o.name))
TO = bvh(opaque)
bad, bad_area, hist = {}, 0.0, {}
for pts, mn, n, a, on in glass:
    c = sum(pts, Vector()) / len(pts)
    # world normal: recompute from the points
    nw = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
    hits = []
    for t in (0.0, 0.6):
        for p in pts:
            q = c + (p - c) * t
            h = TO.ray_cast(q - nw * 0.001, -nw, 0.2)
            if h[0] is not None:
                hits.append(h[3] + 0.001)
    if hits:
        d = round(min(hits), 2)
        hist[d] = hist.get(d, 0) + 1
        bad.setdefault(on, [0, 0])[0] += 1
        bad_area += a
    bad.setdefault(on, [0, 0])[1] += 1
glass_behind = {"faces_hit": sum(v[0] for v in bad.values()), "faces": len(glass), "area_hit_m2": round(bad_area, 2),
                "hist_m": {str(k): v for k, v in sorted(hist.items())},
                "per_obj_hit_of_total": {k: v for k, v in bad.items() if v[0]}}
print("GLASS_BEHIND", json.dumps(glass_behind))

# ---- walks over the collidable meshes + REF terrain
col = []
for o in model:
    pth = path_of(o, top)
    if o.get("cm_collide", 1) in (0, False, "0") or any(c.upper().endswith("_DETAIL") for c in pth):
        continue
    col += tris_of(o)
for o in bpy.data.collections["REF"].all_objects if "REF" in bpy.data.collections else []:
    if o.type == "MESH" and "terrain" in o.name.lower():
        col += tris_of(o)
TC = bvh(col)
STEP, CELL, R = 0.36, 0.15, 0.25


def ground(x, y, zmax, dist=3.0):
    h = TC.ray_cast(Vector((x, y, zmax)), Vector((0, 0, -1)), dist)
    return None if h[0] is None else h[0].z


def clear(p, q, z):
    d = Vector((q[0] - p[0], q[1] - p[1], 0))
    L = d.length
    d.normalize()
    for hz in (0.45, 1.0, 1.6):
        o = Vector((p[0], p[1], z + hz))
        if TC.ray_cast(o, d, L + R)[0] is not None:
            return False
    return True


def walk(start_uv, goal_fn, blocked=lambda u, v: False, box=(14.0, 32.0, -9.0, 14.0)):
    x0, y0 = W(*start_uv)
    z0 = ground(x0, y0, 16.0, 10.0)
    start = (round(start_uv[0] / CELL), round(start_uv[1] / CELL), z0)
    best = {start[:2]: (0.0, z0, None)}
    pq = [(0.0, start[0], start[1], z0)]
    while pq:
        d, i, j, z = heapq.heappop(pq)
        u, v = i * CELL, j * CELL
        if goal_fn(u, v, z):
            path, key, maxstep = [], (i, j), 0.0
            while key is not None:
                dd, zz, prev = best[key]
                path.append((round(key[0] * CELL, 2), round(key[1] * CELL, 2), round(zz, 3)))
                if prev is not None:
                    maxstep = max(maxstep, zz - best[prev][1])
                key = prev
            path.reverse()
            return {"reached": True, "len_m": round(d, 1), "z_start": round(z0, 2), "z_end": round(z, 3),
                    "max_up_step": round(maxstep, 3), "waypoints": path[::8] + [path[-1]]}
        if d > best[(i, j)][0] + 1e-9:
            continue
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            ni, nj = i + di, j + dj
            nu, nv = ni * CELL, nj * CELL
            if not (box[0] <= nu <= box[1] and box[2] <= nv <= box[3]) or blocked(nu, nv):
                continue
            p, q = W(u, v), W(nu, nv)
            nz = ground(*q, z + STEP)
            if nz is None or nz < z - 0.6:
                continue
            if TC.ray_cast(Vector((q[0], q[1], nz + 0.05)), Vector((0, 0, 1)), 1.7)[0] is not None:
                continue
            if not clear(p, q, z):
                continue
            nd = d + CELL * math.hypot(di, dj)
            if (ni, nj) not in best or nd < best[(ni, nj)][0] - 1e-9:
                best[(ni, nj)] = (nd, nz, (i, j))
                heapq.heappush(pq, (nd, ni, nj, nz))
    return {"reached": False, "explored": len(best)}


door = lambda u, v, z: u <= 16.75 and -1.1 <= v <= 1.7 and abs(z - 14.05) < 0.1
stair_zone = lambda u, v: 21.05 <= u <= 24.45 and -1.3 <= v <= 1.85
walks = {
    "sidewalk_to_main_door": walk((28.0, 0.3), door),
    "sidewalk_to_main_door_via_ramp": walk((28.0, 2.5), door, blocked=stair_zone),
    "sidewalk_to_exit_door": walk((28.0, -4.4), lambda u, v, z: u <= 22.6 and -5.9 <= v <= -2.9),
    "sidewalk_to_garage": walk((28.0, 11.6), lambda u, v, z: u <= 19.85 and 10.4 <= v <= 12.9),
}
for k, w in walks.items():
    print("WALK", k, json.dumps({a: b for a, b in w.items() if a != "waypoints"}))
out = ROOT / "blender/reference/information_sciences_building/renders/review/audit_after_fix.json"
out.write_text(json.dumps({"glass_behind": glass_behind, "walks": walks}, indent=1))
print("wrote", out)
