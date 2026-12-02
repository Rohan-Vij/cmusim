"""Wean Hall facade kit: mesh builder in wall-local coordinates, skins with reveals, shared window modules.

Imported by facades.py (same method as Newell-Simon / Hamburg Hall facades.py). Wall-local frame: u along the face
(left to right seen from outside), w outward (w = 0 is the lidar-true massing line), z = world Z.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
TH = -16.0
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
PARENT = "WEAN_HALL"
PFX = "WEAN_HALL_"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


def gmap(u, v, z):
    x, y = W(u, v)
    return Vector((x, y, z))


_ref = json.load(open(ROOT / "blender/reference/wean_hall/ref.json"))
_dem = _ref["dem"]


def gz(x, y):
    i = int(round((x - _dem["x0"]) / _dem["cell"]))
    j = int(round((y - _dem["y0"]) / _dem["cell"]))
    i = min(max(i, 0), _dem["nx"] - 1)
    j = min(max(j, 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


def V(u, w, z):
    return Vector((u, -w, z))


class MB:
    def __init__(s, mapf=V):
        s.v, s.f, s.m, s.mats = [], [], [], []
        s.mapf = mapf

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [s.mapf(*p) for p in pts]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        N = s.mapf(c[0] + 0.01 * nrm[0], c[1] + 0.01 * nrm[1], c[2] + 0.01 * nrm[2]) - s.mapf(*c)
        cr = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            cr += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if cr.length < 1e-10:
            return
        if cr.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and abs(w1 - w0) > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def cyl(s, u, w, r, z0, z1, m, seg=8, caps=False, bottom=False):
        pts = [(u + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            a, b = pts[i], pts[(i + 1) % seg]
            mid = ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - w)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        if caps:
            s.face([(p[0], p[1], z1) for p in pts], (0, 0, 1), m)
        if bottom:
            s.face([(p[0], p[1], z0) for p in pts], (0, 0, -1), m)

    def mesh(s, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in s.v], [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        box_uv(bm)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


def box_uv(bm):
    """Box-projected UVs in object space, 1 unit = 1 m."""
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def world_box_uv(ob):
    """Re-project an object's UVs in world space (for objects whose mesh is not shared)."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    M = ob.matrix_world
    R = M.to_3x3()
    for f in bm.faces:
        n = R @ f.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for lp in f.loops:
            co = M @ lp.vert.co
            lp[uv].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)
    bm.to_mesh(me)
    bm.free()


def skin(mb, ua, ub, z0, z1, holes, d, m, top_cap=None, end_caps=(True, True), sill_m=None, jamb_m=None):
    """Wall skin between ua..ub, z0..z1, outer face w=0, d thick (reveal depth), rectangular holes (u0,u1,za,zb).
    Only holes fully inside the range are cut."""
    H = [h for h in holes if h[0] >= ua - 1e-4 and h[1] <= ub + 1e-4 and h[2] >= z0 - 1e-4 and h[3] <= z1 + 1e-4]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
    for (a, b, za, zb) in H:
        jm = jamb_m or m
        mb.face([(a, 0, za), (a, -d, za), (a, -d, zb), (a, 0, zb)], (1, 0, 0), jm)
        mb.face([(b, 0, za), (b, -d, za), (b, -d, zb), (b, 0, zb)], (-1, 0, 0), jm)
        mb.rect_z(a, b, 0, -d, za, 1, sill_m or m)
        mb.rect_z(a, b, 0, -d, zb, -1, jm)
    if top_cap:
        mb.rect_z(ua, ub, 0, -d, z1, 1, top_cap)
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -d, z0), (ua, -d, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -d, z0), (ub, -d, z1), (ub, 0, z1)], (1, 0, 0), m)


class Wall:
    """A G-frame rectangle face. rect = (u0, u1, v0, v1); side N/S/E/W. Wall-local u runs left->right seen from
    outside; w = 0 on the rect edge, outward positive."""

    def __init__(s, name, rect, side):
        u0, u1, v0, v1 = rect
        s.name, s.side, s.rect = name, side, rect
        p0, p1 = {"N": ((u1, v1), (u0, v1)), "S": ((u0, v0), (u1, v0)),
                  "E": ((u1, v0), (u1, v1)), "W": ((u0, v1), (u0, v0))}[side]
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb = MB()
        s.trim = MB()

    def grade_at(s, u, w=2.0):
        p = s.M @ V(u, w, 0)
        return gz(p.x, p.y)

    def u(s, g):
        u0, u1, v0, v1 = s.rect
        return {"N": u1 - g, "S": g - u0, "E": g - v0, "W": v1 - g}[s.side]

    def urange(s, g0, g1):
        a, b = s.u(g0), s.u(g1)
        return (min(a, b), max(a, b))

    def zbot(s, ua, ub):
        """lowest grade along ua..ub and 1 m beyond, minus 1 m"""
        n = max(2, int((ub - ua + 2) / 0.5))
        return min(s.grade_at(ua - 1 + (ub - ua + 2) * k / n, ww) for k in range(n + 1) for ww in (0.5, 2.0)) - 1.0


COLLS = {}


def coll(key):
    name = PFX + ("FACADE_" + key if key in ("NORTH", "SOUTH", "EAST", "WEST") else key)
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        COLLS[name] = c
    return COLLS[name]


OWN = ("FACADE_", "ROOFS", "_DETAIL", "SIGNS")


def clear_colls():
    for c in list(bpy.data.collections):
        if c.name.startswith(PFX) and c.name != PFX + "MASSING" and any(k in c.name[len(PFX):] for k in OWN):
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, M, key, nocollide=False):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    if nocollide:
        ob["cm_collide"] = 0
    return ob


MODS = {}


def place(name, me, wall_M, u, w, z, key, count=1, pitch=0.0, nocollide=True, count2=1, pitch2=0.0):
    """Instance a shared mesh; Array along wall u (count, pitch) and optionally along z (count2, pitch2)."""
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = wall_M @ Matrix.Translation(V(u, w, z))
    if count > 1:
        md = ob.modifiers.new("ArrayU", "ARRAY")
        md.use_relative_offset = False
        md.use_constant_offset = True
        md.constant_offset_displace = (pitch, 0, 0)
        md.count = count
    if count2 > 1:
        md = ob.modifiers.new("ArrayZ", "ARRAY")
        md.use_relative_offset = False
        md.use_constant_offset = True
        md.constant_offset_displace = (0, 0, pitch2)
        md.count = count2
    if nocollide:
        ob["cm_collide"] = 0
    return ob


def inset_prism(name, rect, sides, d, zmax=None):
    """Push the massing faces on `sides` of `rect` in by d (once per massing build, guarded by fac_done).
    zmax: only move vertices at or below this height (keeps crown profiles intact)."""
    o = bpy.data.objects.get(name)
    if o is None or o.get("fac_done"):
        return
    u0, u1, v0, v1 = rect
    for v in o.data.vertices:
        if zmax is not None and v.co.z > zmax + 1e-3:
            continue
        gu, gv = G(v.co.x, v.co.y)
        if "N" in sides and abs(gv - v1) < 0.05: gv -= d
        if "S" in sides and abs(gv - v0) < 0.05: gv += d
        if "E" in sides and abs(gu - u1) < 0.05: gu -= d
        if "W" in sides and abs(gu - u0) < 0.05: gu += d
        v.co.x, v.co.y = W(gu, gv)
    o.data.update()
    o["fac_done"] = 1
