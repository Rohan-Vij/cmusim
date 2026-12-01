"""Hamburg Hall PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/facades.py

Rebuilds collections HAMBURG_HALL > HAMBURG_HALL_FAC_{NORTH,EAST,SOUTH,WEST,ROTUNDA,ROOF} and saves the .blend.
Massing edits (guarded by custom property "fac_done" on each object, so they run once per massing build):
  - every skinned wall face of the massing prisms is pushed in by the skin depth D (0.30 m; 1.60 m on the
    north frontispiece, which becomes the deep arched portal), so openings get real reveals while the outer
    wall plane stays on the lidar-true line;
  - M_NorthEntrance -> MAT_Stone; roof solids' undersides -> MAT_Soffit;
  - M_WestCanopy is deleted: Street View (Sep 2023, from the sidewalk at that very spot) shows NO canopy on
    the west wall -- the lidar "slab" (3.5 m above the loading/parking lane, 4.3 x 9 m) is a parked box truck.
Frame: X east, Y north, Z = NAVD88 - 272. Plan numbers are in the building grid G (2.07 deg CCW of east),
same as massing.py. Each wall is a frame (u along the wall, w outward, z up); w = 0 is the massing line.
Levels/bay counts: see NOTES.md "Facades".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
TH = 2.07
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
D = 0.30
PARENT = "HAMBURG_HALL"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ DEM
_ref = json.load(open(ROOT / "blender/reference/hamburg_hall/ref.json"))
_dem = _ref["dem"]


def gz(x, y):
    i = int(round((x - _dem["x0"]) / _dem["cell"]))
    j = int(round((y - _dem["y0"]) / _dem["cell"]))
    i = min(max(i, 0), _dem["nx"] - 1)
    j = min(max(j, 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


# ------------------------------------------------------------------ materials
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


mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)      # old sash glass, dark interiors
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)               # dark green painted steel/wood sash
mat("MAT_Soffit", (0.20, 0.25, 0.22), 0.7)                         # eave soffit + rafter brackets (dark green-grey)
mat("MAT_StoneCarved", (0.70, 0.68, 0.62), 0.85)                   # carved terra-cotta / limestone panels
mat("MAT_BaseConcrete", (0.68, 0.66, 0.61), 0.9)                   # water-table / base course
mat("MAT_SignBronze", (0.36, 0.27, 0.15), 0.4, 0.8)
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)
mat("MAT_SignMaroon", (0.45, 0.10, 0.12), 0.5)
for n in ("MAT_BuffBrick", "MAT_Stone", "MAT_CopperRoof", "MAT_MetalPanel", "MAT_RoofMembrane"):
    assert n in bpy.data.materials, n


# ------------------------------------------------------------------ mesh builder (wall-local (u, w, z))
def V(u, w, z):
    return Vector((u, -w, z))


class MB:
    def __init__(s, mapf=V, useg=None):
        s.v, s.f, s.m, s.mats = [], [], [], []
        s.mapf, s.useg = mapf, useg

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

    def usplit(s, u0, u1):
        if not s.useg:
            return [(u0, u1)]
        cuts = [u0]
        k = math.floor(u0 / s.useg) + 1
        while k * s.useg < u1 - 1e-4:
            if k * s.useg > u0 + 1e-4:
                cuts.append(k * s.useg)
            k += 1
        cuts.append(u1)
        return list(zip(cuts, cuts[1:]))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            for a, b in s.usplit(u0, u1):
                s.face([(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, sign, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and abs(w1 - w0) > 1e-4:
            for a, b in s.usplit(u0, u1):
                s.face([(a, w0, z), (b, w0, z), (b, w1, z), (a, w1, z)], (0, 0, sign), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def cyl(s, u, w, r, z0, z1, m, seg=8, caps=False):
        pts = [(u + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            a, b = pts[i], pts[(i + 1) % seg]
            mid = ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - w)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        if caps:
            s.face([(p[0], p[1], z1) for p in pts], (0, 0, 1), m)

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
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


def arc_pts(um, zs, r, a0, a1, n):
    return [(um + r * math.cos(a0 + (a1 - a0) * i / n), zs + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


ARCN = 12   # segments per semicircular arch (skin hole and window module share it)


def skin(mb, ua, ub, z0, z1, holes, d=D, m="MAT_BuffBrick", top_cap=None, end_caps=(True, True)):
    """Masonry skin, outer face w=0, d thick, holes (u0,u1,za,zb,opts). opts: arch=True (zb = arch crown),
    jamb/head/sill materials."""
    H = []
    for h in holes:
        o = h[4] if len(h) > 4 else {}
        if h[0] >= ua - 1e-4 and h[1] <= ub + 1e-4:
            H.append((h[0], h[1], h[2], h[3], o))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
    for (a, b, za, zb, o) in H:
        jm = o.get("jamb", m)
        arch = o.get("arch", False)
        r = (b - a) / 2
        zsp = zb - r if arch else zb
        mb.face([(a, 0, za), (a, -d, za), (a, -d, zsp), (a, 0, zsp)], (1, 0, 0), jm)
        mb.face([(b, 0, za), (b, -d, za), (b, -d, zsp), (b, 0, zsp)], (-1, 0, 0), jm)
        mb.rect_z(a, b, 0, -d, za, 1, o.get("sill", "MAT_Stone"))
        if not arch:
            mb.rect_z(a, b, 0, -d, zb, -1, o.get("head", m))
        else:
            um = (a + b) / 2
            P = arc_pts(um, zsp, r, math.pi, 0, ARCN)
            half = ARCN // 2
            for i in range(half):          # left spandrel fan from the (a, zb) corner
                mb.face([(a, 0, zb), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
            for i in range(half, ARCN):    # right spandrel fan from (b, zb)
                mb.face([(b, 0, zb), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
            for i in range(ARCN):          # intrados
                p, q = P[i], P[i + 1]
                mu, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                mb.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], -d, q[1]), (p[0], -d, p[1])],
                        (um - mu, 0, zsp - mz), jm)
    if top_cap:
        mb.rect_z(ua, ub, 0, -d, z1, 1, top_cap)
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -d, z0), (ua, -d, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -d, z0), (ub, -d, z1), (ub, 0, z1)], (1, 0, 0), m)


# ------------------------------------------------------------------ walls (G-frame rect faces)
class Wall:
    def __init__(s, name, rect, side):
        u0, u1, v0, v1 = rect
        s.name, s.side, s.rect = name, side, rect
        p0, p1 = {"N": ((u1, v1), (u0, v1)), "S": ((u0, v0), (u1, v0)),
                  "E": ((u1, v0), (u1, v1)), "W": ((u0, v1), (u0, v0))}[side]
        s.g0, s.g1 = p0, p1
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb = MB()
        s.trim = MB()
        # grade along the face, 1.5 m outside
        zz = []
        for k in range(int(s.L) + 1):
            p = s.M @ V(min(k + 0.5, s.L), 1.5, 0)
            zz.append(gz(p.x, p.y))
        s.zmin = min(zz)
        s.grade = sorted(zz)[len(zz) // 2]
        s.zbot = s.zmin - 1.0

    def u(s, g):
        """wall u of a G-frame coordinate along the face (uG for N/S faces, vG for E/W)."""
        u0, u1, v0, v1 = s.rect
        return {"N": u1 - g, "S": g - u0, "E": g - v0, "W": v1 - g}[s.side]

    def urange(s, g0, g1):
        a, b = s.u(g0), s.u(g1)
        return (min(a, b), max(a, b))


COLLS = {}


def coll(key):
    name = "HAMBURG_HALL_FAC_" + key
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        COLLS[name] = c
    return COLLS[name]


def clear_colls():
    for c in list(bpy.data.collections):
        if c.name.startswith("HAMBURG_HALL_FAC_"):
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, M, key):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    return ob


# ------------------------------------------------------------------ shared modules (linked mesh data)
MODS = {}


def strip_v(mb, u0, u1, z0, z1, wf, wb, m):
    """frame bar: front face + 2 side faces (u sides) + (top/bottom) small; wf front, wb back plane."""
    mb.box(u0, u1, wb, wf, z0, z1, m, "FTDLR")


def win_module(Wd, H, cols=3, rows=4, arch=False, gw=-0.20, fw=0.09):
    """Window unit in hole-local coords: u 0..Wd, z 0..H (H = rectangle part; arch adds a semicircle on top).
    Glass at w=gw, frames/mullions proud of it by 0.08, stone sill nose outside the wall face."""
    key = f"FAC_Win_{Wd:.2f}x{H:.2f}_{cols}x{rows}{'_arch' if arch else ''}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    wf, wb = gw + 0.08, gw
    G_, F_ = "MAT_Glass", "MAT_WindowFrameGreen"
    mb.rect_w(0, Wd, 0, H, gw, 1, G_)
    r = Wd / 2
    if arch:
        P = arc_pts(r, H, r, math.pi, 0, ARCN)
        mb.face([(r, gw, H)] + [(p[0], gw, p[1]) for p in P], (0, 1, 0), G_)
        R2 = r - fw
        P2 = arc_pts(r, H, R2, math.pi, 0, ARCN)
        for i in range(ARCN):   # arched frame band (front + inner edge)
            a, b, a2, b2 = P[i], P[i + 1], P2[i], P2[i + 1]
            mb.face([(a[0], wf, a[1]), (b[0], wf, b[1]), (b2[0], wf, b2[1]), (a2[0], wf, a2[1])], (0, 1, 0), F_)
            mb.face([(a2[0], wf, a2[1]), (b2[0], wf, b2[1]), (b2[0], wb, b2[1]), (a2[0], wb, a2[1])],
                    (r - (a2[0] + b2[0]) / 2, 0, H - (a2[1] + b2[1]) / 2), F_)
        for k in (1, 2, 3):     # fanlight radials
            ang = math.pi * k / 4
            c, sn = math.cos(ang), math.sin(ang)
            t = 0.03
            pts = [(r + c * 0.0 - sn * t, H + sn * 0.0 + c * t), (r + c * R2 - sn * t, H + sn * R2 + c * t),
                   (r + c * R2 + sn * t, H + sn * R2 - c * t), (r + sn * t, H - c * t)]
            mb.face([(p[0], wf - 0.03, p[1]) for p in pts], (0, 1, 0), F_)
        strip_v(mb, fw, Wd - fw, H - 0.05, H + 0.05, wf, wb, F_)          # transom at the spring
    else:
        strip_v(mb, 0, Wd, H - fw, H, wf, wb, F_)                          # head
    strip_v(mb, 0, fw, 0, H, wf, wb, F_)
    strip_v(mb, Wd - fw, Wd, 0, H, wf, wb, F_)
    strip_v(mb, 0, Wd, 0, fw, wf, wb, F_)
    for i in range(1, cols):
        u = Wd * i / cols
        strip_v(mb, u - 0.03, u + 0.03, fw, H - (0.05 if arch else fw), wf - 0.03, wb, F_)
    for j in range(1, rows):
        z = H * j / rows
        strip_v(mb, fw, Wd - fw, z - 0.03, z + 0.03, wf - 0.03, wb, F_)
    mb.box(-0.08, Wd + 0.08, 0.0, 0.07, -0.12, 0.03, "MAT_Stone", "FTDLR")   # sill nose
    me = mb.mesh(key)
    MODS[key] = me
    return me


def bracket_module(depth):
    key = f"FAC_Bracket_{depth:.2f}"
    if key not in MODS:
        mb = MB()
        mb.box(0, 0.14, 0, depth, -0.32, 0, "MAT_Soffit", "FDLR")
        mb.box(0, 0.14, depth - 0.25, depth, -0.45, -0.32, "MAT_Soffit", "FDLR")
        MODS[key] = mb.mesh(key)
    return MODS[key]


def place(name, me, wall_M, u, w, z, key, count=1, pitch=0.0):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = wall_M @ Matrix.Translation(V(u, w, z))
    if count > 1:
        md = ob.modifiers.new("Array", "ARRAY")
        md.use_relative_offset = False
        md.use_constant_offset = True
        md.constant_offset_displace = (pitch, 0, 0)
        md.count = count
    return ob


def window_row(wall, key, tag, centres_g, Wd, z0, H, cols=3, rows=4, arch=False, holes=None, d=D):
    """centres_g: G-frame centre coordinates along the face. Adds holes and arrayed window objects."""
    us = sorted(wall.u(g) for g in centres_g)
    zb = z0 + H + (Wd / 2 if arch else 0)
    for u in us:
        holes.append((u - Wd / 2, u + Wd / 2, z0, zb, {"arch": arch}))
    me = win_module(Wd, H, cols, rows, arch)
    # group equally spaced runs into arrays
    runs, cur = [], [us[0]]
    for u in us[1:]:
        if len(cur) == 1 or abs((u - cur[-1]) - (cur[1] - cur[0])) < 1e-3:
            cur.append(u)
        else:
            runs.append(cur)
            cur = [u]
    runs.append(cur)
    for k, run in enumerate(runs):
        pitch = run[1] - run[0] if len(run) > 1 else 0
        place(f"FAC_{wall.name}_{tag}_{k}", me, wall.M, run[0] - Wd / 2, D - d, z0, key, len(run), pitch)


def brackets(wall, key, g_ranges, soffit_z, ovh, spacing=0.9):
    me = bracket_module(ovh - 0.15)
    for k, (g0, g1) in enumerate(g_ranges):
        a, b = wall.urange(g0, g1)
        a, b = a + 0.5, b - 0.5
        n = int((b - a - 0.14) / spacing) + 1
        if n < 1:
            continue
        span = (n - 1) * spacing + 0.14
        place(f"FAC_{wall.name}_Brackets_{k}", me, wall.M, a + (b - a - span) / 2, 0, soffit_z, key, n, spacing)


def base_course(wall, ua, ub, top, proud=0.06):
    wall.trim.box(ua, ub, 0, proud, wall.zbot, top, "MAT_BaseConcrete", "FTLR")


def downspouts(wall, us, top):
    for u in us:
        wall.trim.cyl(u, 0.12, 0.075, wall.zbot + 0.5, top, "MAT_CopperRoof", seg=8)


def finish(wall, key, a=None, b=None):
    emit(f"FAC_{wall.name}_Skin", wall.mb, wall.M, key)
    emit(f"FAC_{wall.name}_Trim", wall.trim, wall.M, key)


# ------------------------------------------------------------------ massing edits (once per massing build)
def inset_prism(name, rect, sides, d=D):
    o = bpy.data.objects.get(name)
    if o is None or o.get("fac_done"):
        return
    u0, u1, v0, v1 = rect
    for v in o.data.vertices:
        gu, gv = G(v.co.x, v.co.y)
        if "N" in sides and abs(gv - v1) < 0.05: gv -= d
        if "S" in sides and abs(gv - v0) < 0.05: gv += d
        if "E" in sides and abs(gu - u1) < 0.05: gu -= d
        if "W" in sides and abs(gu - u0) < 0.05: gu += d
        v.co.x, v.co.y = W(gu, gv)
    o.data.update()
    o["fac_done"] = 1


def massing_edits():
    inset_prism("M_WestWing", WW, "NSEW")
    inset_prism("M_EastWing", EW, "NSEW")
    inset_prism("M_CentralBar", BAR, "NS")
    inset_prism("M_LinkWest", LW, "NS")
    inset_prism("M_LinkEast", LE, "NS")
    inset_prism("M_NorthEntrance", FRONT, "N", d=DF)
    ne = bpy.data.objects.get("M_NorthEntrance")
    if ne is not None:
        ne.data.materials[0] = bpy.data.materials["MAT_Stone"]
    ro = bpy.data.objects.get("M_Rotunda")
    if ro is not None and not ro.get("fac_done"):
        for v in ro.data.vertices:
            gu, gv = G(v.co.x, v.co.y)
            du, dv = gu - ROT["cu"], gv - ROT["cv"]
            r = math.hypot(du, dv)
            if gv < ROT["cv"] + 0.01 and abs(r - ROT["r"]) < 0.05:
                k = (ROT["r"] - D) / r
                v.co.x, v.co.y = W(ROT["cu"] + du * k, ROT["cv"] + dv * k)
        ro.data.update()
        ro["fac_done"] = 1
    for o in bpy.data.collections["HAMBURG_HALL_MASSING"].objects:
        if o.name.endswith("_Roof") and o.name != "M_Rotunda_Roof" and not o.get("fac_done"):
            me = o.data
            if "MAT_Soffit" not in me.materials:
                me.materials.append(bpy.data.materials["MAT_Soffit"])
            si = list(me.materials).index(bpy.data.materials["MAT_Soffit"])
            for p in me.polygons:
                if p.normal.z < -0.9:
                    p.material_index = si
            o["fac_done"] = 1
    wc = bpy.data.objects.get("M_WestCanopy")
    if wc is not None:
        bpy.data.objects.remove(wc, do_unlink=True)


# ------------------------------------------------------------------ plan (from massing.py)
WW = (-58.7, -44.6, -124.1, -59.75)
EW = (28.5, 42.6, -123.5, -59.25)
BAR = (-39.5, 22.5, -87.1, -69.0)
LW = (-44.6, -39.5, -85.2, -70.5)
LE = (22.5, 28.5, -85.2, -70.5)
FRONT = (-14.5, -2.5, -69.3, -66.3)
DF = 1.6                       # portal depth
ROT = dict(cu=-8.0, cv=-87.5, r=11.0)
EAVE = dict(wing_w=16.25, wing_e=16.30, bar=20.12, link=16.20)
FASCIA = 0.35

# Levels (imagery-derived, see NOTES "Facades")
# Pass 4 (REVIEW defects 4, 10): Forbes-face windows measured ~2.6 x 3.8 m on the Nov 2024 pano -> 2.5 m wide, L1 head
# raised 10.90 -> 11.40; basement row raised 0.10 so its sill nose clears the forecourt (5.99 at x 20).
BAR_ROWS = dict(base=(6.15, 0.75), L1=(7.90, 3.50), L2=(12.50, 2.60), L3=(16.60, 2.00))   # (sill, height)
BAR_WIN = 2.5
BAR_PITCH = 4.5
BAR_N_COLS = [-35.4 + BAR_PITCH * i for i in range(5)] + [0.4 + BAR_PITCH * i for i in range(5)]
BAR_S_COLS = [-35.0 + BAR_PITCH * i for i in range(13)]       # -35 .. 19
WING_PITCH = 4.95
WING_ROWS = dict(lower=(7.0, 3.6), upper=(12.3, 2.8))


def wing_centres(rect):
    v0, v1 = rect[2], rect[3]
    m = (v1 - v0 - 12 * WING_PITCH) / 2
    return [v0 + m + WING_PITCH * i for i in range(13)]


# ================================================================== build
clear_colls()
massing_edits()
SIGNS = []

# ---------------- central bar, north (Forbes) face
w = Wall("BarN", BAR, "N")
holes = []
cols = BAR_N_COLS
window_row(w, "NORTH", "B", cols, 1.6, *BAR_ROWS["base"], 3, 1, holes=holes)
window_row(w, "NORTH", "L1", cols, BAR_WIN, *BAR_ROWS["L1"], 3, 4, holes=holes)
window_row(w, "NORTH", "L2", cols, BAR_WIN, *BAR_ROWS["L2"], 3, 4, holes=holes)
window_row(w, "NORTH", "L3", cols + [-12.4, -4.6], BAR_WIN, *BAR_ROWS["L3"], 3, 3, holes=holes)
top = EAVE["bar"] - FASCIA + 0.01
a, b = w.urange(-14.5, -2.5)
skin(w.mb, 0, a, w.zbot, top, holes, end_caps=(True, False))
skin(w.mb, a, b, 16.45, top, holes, end_caps=(False, False))
skin(w.mb, b, w.L, w.zbot, top, holes, end_caps=(False, True))
base_course(w, 0, a, 5.95)
base_course(w, b, w.L, 5.95)
downspouts(w, [w.u(g) for g in (-37.6, -15.6, -1.4, 20.6)], top - 0.3)
finish(w, "NORTH")
brackets(w, "NORTH", [(-39.5 - 1.7, 22.5 + 1.7)], EAVE["bar"] - FASCIA, 1.7)
BAR_N = w

# ---------------- north frontispiece (Forbes entrance)
w = Wall("FrontN", FRONT, "N")
g = w.grade
LAND = round(g + 1.0, 2)
SPRING, AW = 11.5, 4.8
au0, au1 = w.urange(-6.1, -10.9)
holes = [(au0, au1, LAND, SPRING + AW / 2, {"arch": True, "jamb": "MAT_BuffBrick", "sill": "MAT_Stone"})]
skin(w.mb, 0, w.L, w.zbot, 16.5, holes, d=DF, m="MAT_Stone", top_cap="MAT_Stone")
tr = w.trim
# archivolt ring
um = (au0 + au1) / 2
P1 = arc_pts(um, SPRING, AW / 2, math.pi, 0, ARCN)
P2 = arc_pts(um, SPRING, AW / 2 + 0.38, math.pi, 0, ARCN)
for i in range(ARCN):
    tr.face([(P1[i][0], 0.05, P1[i][1]), (P1[i + 1][0], 0.05, P1[i + 1][1]), (P2[i + 1][0], 0.05, P2[i + 1][1]),
             (P2[i][0], 0.05, P2[i][1])], (0, 1, 0), "MAT_Stone")
    tr.face([(P2[i][0], 0, P2[i][1]), (P2[i + 1][0], 0, P2[i + 1][1]), (P2[i + 1][0], 0.05, P2[i + 1][1]),
             (P2[i][0], 0.05, P2[i][1])], (P2[i][0] - um, 0, P2[i][1] - SPRING), "MAT_Stone")
# carved panels on the piers (tall lower panel, upper panel) -- both piers
for pc in (w.u(-12.7), w.u(-4.3)):
    tr.box(pc - 0.6, pc + 0.6, 0, 0.04, g + 3.0, g + 6.6, "MAT_StoneCarved", "FTDLR")
    tr.box(pc - 0.45, pc + 0.45, 0, 0.04, g + 7.3, g + 9.3, "MAT_StoneCarved", "FTDLR")
# cornice (wraps the three faces), attic ornament
tr.box(-0.4, w.L + 0.4, -2.65, 0.4, 14.95, 15.55, "MAT_Stone", "FTDLR")
tr.box(-0.25, w.L + 0.25, -2.65, 0.25, 15.55, 15.75, "MAT_Stone", "FTLR")
tr.box(um - 1.5, um + 1.5, -1.3, -0.3, 16.5, 17.1, "MAT_StoneCarved", "FTLR")
# steps: 6 risers from grade to the portal landing, projecting 1.8 m
rise = (LAND - g) / 6
for i in range(6):
    tr.box(au0 - 0.2, au1 + 0.2, 0, 1.8 - 0.3 * i, (g - 0.3) if i == 0 else g + i * rise, g + (i + 1) * rise,
           "MAT_Stone", "FTLR")
# handrails (two, on the steps)
for uu in (au0 + 0.9, au1 - 0.9):
    tr.box(uu - 0.03, uu + 0.03, 0.1, 1.7, g + 0.95, g + 1.0, "MAT_WindowFrameGreen", "FTDLR")
    for ww in (0.15, 1.6):
        tr.box(uu - 0.025, uu + 0.025, ww - 0.025, ww + 0.025, g, g + 0.97, "MAT_WindowFrameGreen", "FLRB")
# revolving door drum inside the portal
tr.cyl(um, -DF + 0.2, 1.0, LAND, LAND + 2.4, "MAT_Glass", seg=12)
tr.cyl(um, -DF + 0.2, 1.05, LAND + 2.4, LAND + 2.8, "MAT_WindowFrameGreen", seg=12, caps=True)
finish(w, "NORTH")
# glazed arched entrance screen at the back of the portal
# raised by the sill-nose depth (0.12) so the screen's threshold sits on the landing (REVIEW defect 10)
me = win_module(AW, SPRING - LAND - 0.12, 4, 3, arch=True)
place("FAC_FrontN_EntranceScreen", me, w.M, au0, D - DF + 0.05, LAND + 0.12, "NORTH")
# signs (wording from Street View, Nov 2024)
for i, (gc, zc, wd, ht, txt, m) in enumerate([
        (-12.7, g + 1.6, 1.10, 0.16, "HAMBURG HALL", "MAT_SignBronze"),
        (-4.3, g + 1.6, 1.10, 0.16, "HAMBURG HALL", "MAT_SignBronze"),
        (-4.3, g + 2.1, 0.80, 0.42, "Hamburg Hall", "MAT_SignPanel"),
        (-12.7, g + 2.15, 0.45, 0.38, "(plaque, wording illegible in imagery)", "MAT_SignMaroon")], start=1):
    mb = MB()
    uc = w.u(gc)
    mb.box(uc - wd / 2, uc + wd / 2, 0, 0.03, zc - ht / 2, zc + ht / 2, m, "FTDLR")
    ob = emit(f"SIGN_{i}", mb, w.M, "NORTH")
    ob["text"] = txt
    SIGNS.append((ob.name, txt))

# ---------------- central bar, south (courtyard) face
w = Wall("BarS", BAR, "S")
holes = []
side_cols = [c for c in BAR_S_COLS if c < -20 or c > 4]
window_row(w, "SOUTH", "B", side_cols, 1.6, 5.4, 1.0, 3, 1, holes=holes)
window_row(w, "SOUTH", "L1", side_cols, BAR_WIN, *BAR_ROWS["L1"], 3, 4, holes=holes)
window_row(w, "SOUTH", "L2", side_cols, BAR_WIN, *BAR_ROWS["L2"], 3, 4, holes=holes)
window_row(w, "SOUTH", "L3", BAR_S_COLS, BAR_WIN, *BAR_ROWS["L3"], 3, 3, holes=holes)
a, b = w.urange(-19.0, 3.0)
skin(w.mb, 0, a, w.zbot, top, holes, end_caps=(True, False))
skin(w.mb, a, b, 15.0, top, holes, end_caps=(False, False))
skin(w.mb, b, w.L, w.zbot, top, holes, end_caps=(False, True))
base_course(w, 0, a, 5.0)
base_course(w, b, w.L, 5.0)
downspouts(w, [w.u(g) for g in (-37.6, 20.6)], top - 0.3)
finish(w, "SOUTH")
brackets(w, "SOUTH", [(-39.5 - 1.7, 22.5 + 1.7)], EAVE["bar"] - FASCIA, 1.85)

# ---------------- wings
for wname, R, ze, key_e, key_w in (("WW", WW, EAVE["wing_w"], "WEST", "WEST"), ("EW", EW, EAVE["wing_e"], "EAST", "EAST")):
    topw = ze - FASCIA + 0.01
    soff = ze - FASCIA
    cen = wing_centres(R)
    link_v = (-85.2, -70.5)
    for side in ("W", "E"):
        w = Wall(f"{wname}{side}", R, side)
        holes = []
        inner = (wname == "WW" and side == "E") or (wname == "EW" and side == "W")
        cs = [c for c in cen if not (inner and c + 1.5 > link_v[0] and c - 1.5 < link_v[1] + 1.6)]
        key = {"WWW": "WEST", "WWE": "WEST", "EWE": "EAST", "EWW": "EAST"}[wname + side]
        if wname == "WW":
            # two-storey round-arched laboratory windows + one row of square-headed windows under the eave
            window_row(w, key, "Arch", cs, 3.0, 5.6, 4.9, 3, 4, arch=True, holes=holes)
            window_row(w, key, "Up", cs, 2.6, 12.9, 2.2, 3, 2, holes=holes)
            bt = 5.25
        else:
            window_row(w, key, "Lo", cs, 2.4, *WING_ROWS["lower"], 3, 4, holes=holes)
            window_row(w, key, "Up", cs, 2.4, *WING_ROWS["upper"], 3, 3, holes=holes)
            bt = 5.6
        skin(w.mb, D, w.L - D, w.zbot, topw, holes, end_caps=(False, False))
        base_course(w, D, w.L - D, bt)
        ds = [w.u(R[2] + 0.6), w.u(R[3] - 0.6)] + [w.u(cen[i] + WING_PITCH / 2) for i in (2, 5, 9)]
        if inner:
            lu0, lu1 = w.urange(*link_v)
            ds = [u for u in ds if not (lu0 - 0.5 < u < lu1 + 0.5)]
        downspouts(w, ds, topw - 0.3)
        finish(w, key)
        rng = [(R[2] - 1.7, R[3] + 1.7)]
        if inner:
            rng = [(R[2] - 1.7, link_v[0] - 1.6), (link_v[1] + 1.6, R[3] + 1.7)]
        brackets(w, key, rng, soff, 1.7)
    # ends
    for side in ("N", "S"):
        w = Wall(f"{wname}{side}", R, side)
        key = "NORTH" if side == "N" else "SOUTH"
        holes = []
        mid = (R[0] + R[1]) / 2
        if wname == "WW" and side == "S":
            window_row(w, key, "Arch", [mid], 4.0, 5.6, 5.4, 4, 4, arch=True, holes=holes)
            window_row(w, key, "Up", [mid - 3.6, mid, mid + 3.6], 1.3, 13.65, 1.45, 2, 2, holes=holes)
            bt = 5.25
        else:
            lo = (7.6, 3.4) if side == "N" else WING_ROWS["lower"]
            window_row(w, key, "Lo", [mid - 3.6, mid + 3.6], 2.4, *lo, 3, 4, holes=holes)
            window_row(w, key, "Up", [mid - 3.6, mid + 3.6], 2.4, 12.4, 2.6, 3, 3, holes=holes)
            bt = 7.0 if side == "N" else 5.4
        skin(w.mb, 0, w.L, w.zbot, topw, holes)
        base_course(w, -0.06, w.L + 0.06, bt)
        finish(w, key)
        brackets(w, key, [(R[0] - 1.7, R[1] + 1.7)] if side == "S" else [(R[0] - 1.7, R[1] + 1.7)], soff, 1.7)

# ---------------- links (one tall arched window per exposed face)
for lname, R in (("LW", LW), ("LE", LE)):
    for side in ("N", "S"):
        w = Wall(f"{lname}{side}", R, side)
        key = "NORTH" if side == "N" else "SOUTH"
        holes = []
        mid = (R[0] + R[1]) / 2
        window_row(w, key, "Arch", [mid], 2.6, 7.4 if side == "N" else 6.0, 5.6 if side == "N" else 7.0, 3, 5,
                   arch=True, holes=holes)
        skin(w.mb, 0, w.L, w.zbot, EAVE["link"] - FASCIA + 0.01, holes, end_caps=(False, False))
        base_course(w, 0, w.L, 6.0 if side == "N" else 5.0)
        finish(w, key)
        brackets(w, key, [(R[0], R[1])], EAVE["link"] - FASCIA, 1.5)

# ---------------- rotunda (curved skin, 9 bays)
R0 = ROT["r"]
SEG = R0 * math.pi / 32           # matches massing facets


def rmap(u, w_, z):
    th = math.pi + u / R0
    r = R0 + w_
    x, y = W(ROT["cu"] + r * math.cos(th), ROT["cv"] + r * math.sin(th))
    return Vector((x, y, z))


rz = [gz(*rmap(u, 1.5, 0)[:2]) for u in [k * 1.0 for k in range(35)]]
rbot = min(rz) - 1.0
mb = MB(rmap, SEG)
trim = MB(rmap, SEG)
holes = []
L_ = math.pi * R0
bay = L_ / 9
rot_wins = []
# Pass 4 (REVIEW defect 1): the rotunda has been the lobby + courtyard entrance since the 2015-16 renovation (CMU Piper
# 2014, GBBN). Bays 5 and 6 (facing SSE/SE onto the open courtyard east of the rotunda) become glazed door sets at
# grade: double doors + glazed transom up to the old window head (11.0), a stone threshold landing outside.
DOOR_BAYS = (5, 6)
DOOR_Z = {}
for k in DOOR_BAYS:
    uc = bay * (k + 0.5)
    DOOR_Z[k] = round(max(gz(*rmap(uc + du, 1.0, 0)[:2]) for du in (-1.0, 0.0, 1.0)) + 0.15, 2)
for k in range(9):
    uc = bay * (k + 0.5)
    holes.append((uc - 0.95, uc + 0.95, DOOR_Z.get(k, 5.8), 11.0, {}))
    holes.append((uc - 0.95, uc + 0.95, 12.0, 13.7, {}))
    rot_wins.append(uc)
skin(mb, 0, L_, rbot, 14.9, holes)
_cuts = sorted((bay * (k + 0.5) - 1.0, bay * (k + 0.5) + 1.0) for k in DOOR_BAYS)
_u = 0.0
for a_, b_ in _cuts + [(L_, L_)]:
    trim.box(_u, a_, 0, 0.06, rbot, 5.2, "MAT_BaseConcrete", "FTLR")
    _u = b_
for k in DOOR_BAYS:            # threshold landing: 2.6 wide, 1.6 out from the wall, top = door sill
    uc = bay * (k + 0.5)
    trim.box(uc - 1.3, uc + 1.3, 0, 1.6, DOOR_Z[k] - 0.6, DOOR_Z[k], "MAT_Stone", "FTLR")
trim.box(0, L_, 0, 0.05, 11.35, 11.65, "MAT_Stone", "FTD")          # belt between tiers
trim.box(0, L_, 0, 0.08, 14.2, 14.9, "MAT_Stone", "FD")             # frieze under the cornice
emit("FAC_Rotunda_Skin", mb, Matrix.Identity(4), "ROTUNDA")
emit("FAC_Rotunda_Trim", trim, Matrix.Identity(4), "ROTUNDA")
for k, uc in enumerate(rot_wins):
    a, b = rmap(uc - 0.95, 0, 0), rmap(uc + 0.95, 0, 0)
    t = (b - a).normalized()
    n = Vector((t.y, -t.x, 0))
    M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
    if k in DOOR_BAYS:
        zd = DOOR_Z[k]
        place(f"FAC_Rotunda_Door_{k}", win_module(1.9, 2.7, 2, 1), M, 0, 0, zd + 0.12, "ROTUNDA")
        place(f"FAC_Rotunda_Transom_{k}", win_module(1.9, 11.0 - zd - 2.95, 3, 3), M, 0, 0, zd + 2.95, "ROTUNDA")
        mb_ = MB()        # door push bars
        for uu in (0.80, 1.10):
            mb_.box(uu - 0.02, uu + 0.02, -0.10, -0.06, zd + 1.0, zd + 1.9, "MAT_MetalPanel", "FTDLR")
        ob_ = emit(f"FAC_Rotunda_DoorPulls_{k}", mb_, M, "ROTUNDA")
        place(f"FAC_Rotunda_Up_{k}", win_module(1.9, 1.7, 3, 2), M, 0, 0, 12.0, "ROTUNDA")
        continue
    for tag, z0, H, rows in (("Lo", 5.8, 5.2, 4), ("Up", 12.0, 1.7, 2)):
        place(f"FAC_Rotunda_{tag}_{k}", win_module(1.9, H, 3, rows), M, 0, 0, z0, "ROTUNDA")

# ---------------- roof: bar-north-slope roof hatch (top-down imagery) -- small box on the slope
mb = MB()
hx, hy = -10.0, -76.0                     # world XY (top-down imagery); bar ridge at v -78.1
zr = 23.57 - 0.319 * (78.1 + G(hx, hy)[1])
mb.box(hx - 0.6, hx + 0.6, -(hy + 0.6), -(hy - 0.6), zr - 0.4, zr + 0.35, "MAT_MetalPanel", "FBTLR")
emit("FAC_Roof_Hatch", mb, Matrix.Identity(4), "ROOF")

# ------------------------------------------------------------------ report + save
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for c in [bpy.data.collections["HAMBURG_HALL_MASSING"]] + list(COLLS.values()):
    n = 0
    for o in c.objects:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            n += sum(len(p.vertices) - 2 for p in e.data.polygons)
    per[c.name] = (len(c.objects), n)
    tot += n
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("SIGNS", SIGNS)
print("GRADES", {k: v for k, v in [("front_g", g)]}, "DOOR_Z", DOOR_Z)
bpy.ops.wm.save_mainfile()
