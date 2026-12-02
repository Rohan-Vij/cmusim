"""Hamerschlag Hall PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    blender -b blender/hamerschlag_hall.blend --python blender/reference/hamerschlag_hall/src/facades.py

Rebuilds the child collections HAMERSCHLAG_HALL_FACADE_<SIDE>, HAMERSCHLAG_HALL_ROOFS and the *_DETAIL
collections, and saves the .blend. It first re-runs massing.py in-process (without saving) so the massing is
always fresh, then pushes the skinned wall faces of the massing in by the skin depth D, so openings get real
reveals while the outer wall plane stays on the lidar-true line (w = 0 is the massing line).

Frame: X east, Y north, Z = NAVD88 - 272. Plan numbers are in the campus grid G of massing.py
(u along TH = -15.5 deg, ESE toward the Mall; v 90 deg further, NNE). Each wall is a local frame (u along the
wall, w outward, z up). Levels and bay counts: NOTES.md "Facades".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/hamerschlag_hall/src"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
D = 0.35                     # masonry reveal depth (skin thickness)
PARENT = "HAMERSCHLAG_HALL"
PFX = PARENT + "_"

# ---- rebuild the massing first (in-process, no save) so this script is idempotent
_g = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}
exec((SRC / "massing.py").read_text(encoding="utf-8"), _g)


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ DEM
_ref = json.load(open(ROOT / "blender/reference/hamerschlag_hall/ref.json"))
_dem = _ref["dem"]


def gz(x, y):
    i = int(round((x - _dem["x0"]) / _dem["cell"]))
    j = int(round((y - _dem["y0"]) / _dem["cell"]))
    i = min(max(i, 0), _dem["nx"] - 1)
    j = min(max(j, 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


def gzu(u, v):
    return gz(*W(u, v))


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


mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)      # old sash glass, dark interiors (as Hamburg/Smith)
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)               # dark green painted sash (Hornbostel campus)
mat("MAT_DarkBronze", (0.12, 0.10, 0.08), 0.5, 0.4)               # entrance doors, rails, louvres
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.85)                     # steps, terrace paving, base
mat("MAT_Void", (0.035, 0.035, 0.04), 0.9)                         # open flue
mat("MAT_SignBronze", (0.36, 0.27, 0.15), 0.4, 0.8)
mat("MAT_AHU", (0.70, 0.71, 0.70), 0.45, 0.4)                     # rooftop equipment
mat("MAT_BuffBrick", (0.78, 0.68, 0.52), 0.85)                    # Hornbostel buff brick (as Smith; Street View lower court)
mat("MAT_CreamBrick",(0.80, 0.76, 0.66), 0.8)                    # cream glazed brick: Mall pavilion, east wing, tower
mat("MAT_TileRed", (0.64, 0.37, 0.25), 0.8)                       # herringbone tile lining of the entrance exedra
mat("MAT_CopperPatina", (0.36, 0.52, 0.45), 0.5, 0.4)             # green copper gutters / pediment roll (Street View)
for n in ("MAT_BuffBrick", "MAT_TerraCotta", "MAT_MetalRoof", "MAT_RoofMembrane", "MAT_StackDark"):
    assert n in bpy.data.materials, n
BRICK, TC, CREAM, COPPER = "MAT_BuffBrick", "MAT_TerraCotta", "MAT_CreamBrick", "MAT_CopperPatina"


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

    def cyl(s, u, w, r, z0, z1, m, seg=8, caps=False, r1=None):
        r1 = r if r1 is None else r1
        P0 = [(u + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        P1 = [(u + r1 * math.cos(2 * math.pi * i / seg), w + r1 * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            ang = 2 * math.pi * (i + 0.5) / seg
            s.face([(P0[i][0], P0[i][1], z0), (P0[j][0], P0[j][1], z0), (P1[j][0], P1[j][1], z1),
                    (P1[i][0], P1[i][1], z1)], (math.cos(ang), math.sin(ang), 0), m)
        if caps:
            s.face([(p[0], p[1], z1) for p in P1], (0, 0, 1), m)
            s.face([(p[0], p[1], z0) for p in P0], (0, 0, -1), m)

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
        box_uv(me)
        return me


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (object space)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def arc_pts(um, zs, r, a0, a1, n):
    return [(um + r * math.cos(a0 + (a1 - a0) * i / n), zs + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


ARCN = 12   # segments per semicircular arch (skin hole and window module share it)


def skin(mb, ua, ub, z0, z1, holes, d=D, m=BRICK, top_cap=None, end_caps=(True, True)):
    """Masonry skin, outer face w=0, d thick, holes (u0,u1,za,zb,opts). opts: arch=True (zb = arch crown),
    jamb/head/sill materials."""
    H = []
    for h in holes:
        o = h[4] if len(h) > 4 else {}
        if h[0] >= ua - 1e-4 and h[1] <= ub + 1e-4 and h[3] > z0 and h[2] < z1:
            H.append((h[0], h[1], max(h[2], z0), min(h[3], z1), o))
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
        if o.get("open"):
            if o.get("arch"):        # spandrel fans only; the caller builds the reveal
                r = (b - a) / 2
                P = arc_pts((a + b) / 2, zb - r, r, math.pi, 0, ARCN)
                for i in range(ARCN // 2):
                    mb.face([(a, 0, zb), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
                for i in range(ARCN // 2, ARCN):
                    mb.face([(b, 0, zb), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
            continue
        jm = o.get("jamb", m)
        arch = o.get("arch", False)
        r = (b - a) / 2
        zsp = zb - r if arch else zb
        mb.face([(a, 0, za), (a, -d, za), (a, -d, zsp), (a, 0, zsp)], (1, 0, 0), jm)
        mb.face([(b, 0, za), (b, -d, za), (b, -d, zsp), (b, 0, zsp)], (-1, 0, 0), jm)
        mb.rect_z(a, b, 0, -d, za, 1, o.get("sill", TC))
        if not arch:
            mb.rect_z(a, b, 0, -d, zb, -1, o.get("head", m))
        else:
            um = (a + b) / 2
            P = arc_pts(um, zsp, r, math.pi, 0, ARCN)
            half = ARCN // 2
            for i in range(half):
                mb.face([(a, 0, zb), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
            for i in range(half, ARCN):
                mb.face([(b, 0, zb), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
            for i in range(ARCN):
                p, q = P[i], P[i + 1]
                mu, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                mb.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], -d, q[1]), (p[0], -d, p[1])],
                        (um - mu, 0, zsp - mz), jm)
    mb.rect_z(ua, ub, 0, -d, z1, 1, top_cap or m)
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
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb = MB()
        s.trim = MB()
        zz = []
        for k in range(int(s.L) + 1):
            p = s.M @ V(min(k + 0.5, s.L), 1.5, 0)
            zz.append(gz(p.x, p.y))
        s.zz = zz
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

    def grade_at(s, u):
        return s.zz[min(max(int(u), 0), len(s.zz) - 1)]


COLLS = {}


def coll(key):
    name = PFX + key
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        COLLS[name] = c
    return COLLS[name]


def clear_colls():
    keep = {PFX + "MASSING"}
    for c in list(bpy.data.collections):
        if c.name.startswith(PFX) and c.name not in keep:
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.data.objects):
        if o.name.startswith("SIGN_") and not o.users_collection:
            bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, M, key, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


MODS = {}


def strip_v(mb, u0, u1, z0, z1, wf, wb, m):
    mb.box(u0, u1, wb, wf, z0, z1, m, "FTDLR")


def win_module(Wd, H, cols=2, rows=3, arch=False, gw=-0.22, fw=0.09, frame="MAT_WindowFrameGreen", sill=True,
               glass="MAT_Glass", fan=True):
    """Window unit in hole-local coords: u 0..Wd, z 0..H (H = rectangle part; arch adds a semicircle on top).
    Glass at w=gw (inside the reveal), frames proud of it by 0.08, terra-cotta sill nose outside the wall face."""
    key = f"WIN_{Wd:.2f}x{H:.2f}_{cols}x{rows}{'_a' if arch else ''}{'' if sill else '_ns'}_{frame[4:8]}_{glass[4:8]}_{fan}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    wf, wb = gw + 0.08, gw
    F_ = frame
    mb.rect_w(0, Wd, 0, H, gw, 1, glass)
    r = Wd / 2
    if arch:
        P = arc_pts(r, H, r, math.pi, 0, ARCN)
        mb.face([(r, gw, H)] + [(p[0], gw, p[1]) for p in P], (0, 1, 0), glass)
        R2 = r - fw
        P2 = arc_pts(r, H, R2, math.pi, 0, ARCN)
        for i in range(ARCN):
            a, b, a2, b2 = P[i], P[i + 1], P2[i], P2[i + 1]
            mb.face([(a[0], wf, a[1]), (b[0], wf, b[1]), (b2[0], wf, b2[1]), (a2[0], wf, a2[1])], (0, 1, 0), F_)
        if fan:
            for k in (1, 2, 3):
                ang = math.pi * k / 4
                c, sn = math.cos(ang), math.sin(ang)
                t = 0.03
                pts = [(r - sn * t, H + c * t), (r + c * R2 - sn * t, H + sn * R2 + c * t),
                       (r + c * R2 + sn * t, H + sn * R2 - c * t), (r + sn * t, H - c * t)]
                mb.face([(p[0], wf - 0.03, p[1]) for p in pts], (0, 1, 0), F_)
        strip_v(mb, fw, Wd - fw, H - 0.05, H + 0.05, wf, wb, F_)
    else:
        strip_v(mb, 0, Wd, H - fw, H, wf, wb, F_)
    strip_v(mb, 0, fw, 0, H, wf, wb, F_)
    strip_v(mb, Wd - fw, Wd, 0, H, wf, wb, F_)
    strip_v(mb, 0, Wd, 0, fw, wf, wb, F_)
    for i in range(1, cols):
        u = Wd * i / cols
        strip_v(mb, u - 0.03, u + 0.03, fw, H - (0.05 if arch else fw), wf - 0.03, wb, F_)
    for j in range(1, rows):
        z = H * j / rows
        strip_v(mb, fw, Wd - fw, z - 0.03, z + 0.03, wf - 0.03, wb, F_)
    if sill:
        mb.box(-0.08, Wd + 0.08, 0.0, 0.07, -0.12, 0.03, TC, "FTDLR")
    me = mb.mesh(key)
    MODS[key] = me
    return me


def place(name, me, wall_M, u, w, z, key, count=1, pitch=0.0, collide=False):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = wall_M @ Matrix.Translation(V(u, w, z))
    if count > 1:
        md = ob.modifiers.new("Array", "ARRAY")
        md.use_relative_offset = False
        md.use_constant_offset = True
        md.constant_offset_displace = (pitch, 0, 0)
        md.count = count
    if not collide:
        ob["cm_collide"] = 0
    return ob


def runs_of(us):
    runs, cur = [], [us[0]]
    for u in us[1:]:
        if len(cur) == 1 or abs((u - cur[-1]) - (cur[1] - cur[0])) < 1e-3:
            cur.append(u)
        else:
            runs.append(cur)
            cur = [u]
    runs.append(cur)
    return runs


def window_row(wall, key, tag, us, Wd, z0, H, cols=2, rows=3, arch=False, holes=None, d=D, **kw):
    """us: wall-u centres. Adds holes and arrayed window objects."""
    us = sorted(us)
    zb = z0 + H + (Wd / 2 if arch else 0)
    for u in us:
        holes.append((u - Wd / 2, u + Wd / 2, z0, zb, {"arch": arch}))
    me = win_module(Wd, H, cols, rows, arch, **kw)
    for k, run in enumerate(runs_of(us)):
        pitch = run[1] - run[0] if len(run) > 1 else 0
        place(f"F_{wall.name}_{tag}_{k}", me, wall.M, run[0] - Wd / 2, D - d, z0, key, len(run), pitch)


def bays(a, b, n):
    """n bay centres evenly spread over wall-u a..b."""
    p = (b - a) / n
    return [a + p * (i + 0.5) for i in range(n)]


def finish(wall, key):
    emit(f"F_{wall.name}_Skin", wall.mb, wall.M, key)
    emit(f"F_{wall.name}_Trim", wall.trim, wall.M, key)


def band(wall, ua, ub, z0, z1, proud, m=TC, sides="FTDLR"):
    wall.trim.box(ua, ub, 0, proud, z0, z1, m, sides)


def cornice(wall, ua, ub, z_top, depth=0.55, h=0.9, m=TC, ret=(True, True)):
    """Stepped classical cornice: fascia + corona + cyma, projecting `depth` at the top. Returns the ends."""
    t = wall.trim
    e0 = -depth if ret[0] else 0
    e1 = depth if ret[1] else 0
    t.box(ua + e0 * 0.35, ub + e1 * 0.35, 0, depth * 0.35, z_top - h, z_top - h * 0.6, m, "FTDLR")
    t.box(ua + e0 * 0.7, ub + e1 * 0.7, 0, depth * 0.7, z_top - h * 0.6, z_top - h * 0.25, m, "FTDLR")
    t.box(ua + e0, ub + e1, 0, depth, z_top - h * 0.25, z_top, m, "FTDLR")


# ------------------------------------------------------------------ massing edits
def inset(name, rect, sides, d=D, zmin=-99.0):
    """Push the given G-plane faces of a massing object in by d (vertices on the planes; only z >= zmin)."""
    o = bpy.data.objects.get(name)
    if o is None:
        return
    u0, u1, v0, v1 = rect
    for vx in o.data.vertices:
        if vx.co.z < zmin:
            continue
        gu, gv = G(vx.co.x, vx.co.y)
        if "N" in sides and abs(gv - v1) < 0.05: gv -= d
        if "S" in sides and abs(gv - v0) < 0.05: gv += d
        if "E" in sides and abs(gu - u1) < 0.05: gu -= d
        if "W" in sides and abs(gu - u0) < 0.05: gu += d
        vx.co.x, vx.co.y = W(gu, gv)
    o.data.update()


def arch_reveal(mb, a, b, za, zb, d, m, sill=None):
    """Jambs + intrados of an arched opening (u a..b, floor za, crown zb) d deep (w 0 .. -d)."""
    r = (b - a) / 2
    zsp = zb - r
    um = (a + b) / 2
    mb.face([(a, 0, za), (a, -d, za), (a, -d, zsp), (a, 0, zsp)], (1, 0, 0), m)
    mb.face([(b, 0, za), (b, -d, za), (b, -d, zsp), (b, 0, zsp)], (-1, 0, 0), m)
    P = arc_pts(um, zsp, r, math.pi, 0, ARCN)
    for i in range(ARCN):
        p, q = P[i], P[i + 1]
        mb.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], -d, q[1]), (p[0], -d, p[1])],
                (um - (p[0] + q[0]) / 2, 0, zsp - (p[1] + q[1]) / 2), m)
    if sill:
        mb.rect_z(a, b, 0, -d, za, 1, sill)


def archivolt(mb, um, zsp, r0, r1, w, m, n=ARCN):
    """Flat arch ring (radii r0..r1) standing proud of the wall to w, with its outer edge face."""
    P1 = arc_pts(um, zsp, r0, math.pi, 0, n)
    P2 = arc_pts(um, zsp, r1, math.pi, 0, n)
    for i in range(n):
        mb.face([(P1[i][0], w, P1[i][1]), (P1[i + 1][0], w, P1[i + 1][1]), (P2[i + 1][0], w, P2[i + 1][1]),
                 (P2[i][0], w, P2[i][1])], (0, 1, 0), m)
        mb.face([(P2[i][0], 0, P2[i][1]), (P2[i + 1][0], 0, P2[i + 1][1]), (P2[i + 1][0], w, P2[i + 1][1]),
                 (P2[i][0], w, P2[i][1])], (P2[i][0] - um, 0, P2[i][1] - zsp), m)


def prism_ring(name, ring_uv, z0, z1, m, key, collide=True):
    """Closed vertical prism over a G-frame (u, v) polygon (bands, cornices, frieze rings)."""
    mb = MB(mapf=lambda x, y, z: Vector((x, y, z)))
    P = [W(u, v) for u, v in ring_uv]
    cx = sum(p[0] for p in P) / len(P)
    cy = sum(p[1] for p in P) / len(P)
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy
        mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mx, my, 0), m)
    mb.face([(p[0], p[1], z1) for p in P], (0, 0, 1), m)
    mb.face([(p[0], p[1], z0) for p in P], (0, 0, -1), m)
    return emit(name, mb, Matrix.Identity(4), key, collide)


def ring_band(name, outer_uv, inner_uv, z0, z1, m, key, collide=True):
    """Trim band as a ring: outer wall plus top and bottom annuli from the outer outline in to the wall line
    (inner_uv, same vertex count). No interior cap, so it never lies coplanar over the roof it rings."""
    mb = MB(mapf=lambda x, y, z: Vector((x, y, z)))
    O = [W(u, v) for u, v in outer_uv]
    I = [W(u, v) for u, v in inner_uv]
    cx = sum(p[0] for p in O) / len(O)
    cy = sum(p[1] for p in O) / len(O)
    n = len(O)
    for i in range(n):
        a, b = O[i], O[(i + 1) % n]
        ia, ib = I[i], I[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy
        mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mx, my, 0), m)
        mb.face([(a[0], a[1], z1), (b[0], b[1], z1), (ib[0], ib[1], z1), (ia[0], ia[1], z1)], (0, 0, 1), m)
        mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (ib[0], ib[1], z0), (ia[0], ia[1], z0)], (0, 0, -1), m)
    return emit(name, mb, Matrix.Identity(4), key, collide)


def chamfered(u0, u1, v0, v1, c):
    return [(u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c), (u1 - c, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c)]


def grow(u0, u1, v0, v1, c, e):
    """chamfered outline grown outward by e (chamfer keeps 45 degrees)."""
    return chamfered(u0 - e, u1 + e, v0 - e, v1 + e, c + e * (2 - math.sqrt(2)))


def circ(cu, cv, r, n):
    return [(cu + r * math.cos(2 * math.pi * k / n), cv + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ------------------------------------------------------------------ plan (from massing.py)
WN = (-49.0, -31.7, -299.95, -272.5)      # north wing
WS = (-49.0, -31.7, -348.4, -320.4)       # south wing
TB = (-50.6, -29.85, -320.4, -299.95)     # tower base
EW = (-29.85, 13.3, -320.9, -299.4)       # east wing
BAND = (-31.7, 13.3, -329.8, -320.9)      # arcade band
ENTRY = (-31.7, -30.1, -299.95, -290.8)   # Mall-side bay on the north wing
PLN = (-49.0, -31.7, -272.5, -271.2)      # north base ledge
PORCH = (-43.5, -37.5, -351.6, -348.4)
TCU, TCV = -40.2, -310.2
CHAMF = 2.8
Z_EAVE, Z_TROOF, Z_TIER = 22.6, 30.9, 34.4
EZ_EAVE, EZ_RIDGE = 27.05, 31.6
BZ = 15.72
NICHE = 4.0                 # depth the Mall gable massing is pushed back (entrance exedra)

# wing storeys (imagery: six storeys to the hollow; arched top storey under the eave cornice)
ARCH_ROW = (17.7, 2.3, 2.0)                      # (sill, rect height, width) -> crown 21.0
RECT_ROWS = [(14.0, 2.5), (10.4, 2.5), (6.8, 2.5), (3.2, 2.3)]
RECT_W = 2.2


def wing_rows(w, key, tag, us, holes, zmin, arch=True, skip=None):
    """Arched top-storey windows plus the rectangular rows above zmin; skip(u, sill) drops one window."""
    def keep(u, s):
        return not (skip and skip(u, s))
    if arch:
        ua = [u for u in us if keep(u, ARCH_ROW[0])]
        if ua:
            window_row(w, key, tag + "A", ua, ARCH_ROW[2], ARCH_ROW[0], ARCH_ROW[1], 2, 2, arch=True, holes=holes)
    for k, (s, h) in enumerate(RECT_ROWS):
        if s < zmin:
            continue
        ur = [u for u in us if keep(u, s)]
        if ur:
            window_row(w, key, f"{tag}R{k}", ur, RECT_W, s, h, 3, 3, holes=holes)


def gutter(w, key):
    """Green copper eave gutter over the wing cornice (W photo; as F_EastN/S_Trim), no collision."""
    g = MB()
    g.box(-0.5, w.L + 0.5, 0.40, 0.62, Z_EAVE, Z_EAVE + 0.25, COPPER, "FTDLR")
    emit(f"F_{w.name}_Gutter", g, w.M, key, collide=False)


def wing_trim(w, ua, ub, zb, belt=True, base_top=None):
    t = w.trim
    if belt:
        t.box(ua, ub, 0, 0.10, 17.2, 17.55, TC, "FTDLR")       # sill course under the arched storey
    t.box(ua, ub, 0, 0.08, 21.25, 21.55, TC, "FTDLR")          # architrave band over the arches
    if base_top:
        t.box(ua, ub, 0, 0.07, zb, base_top, TC, "FTLR")      # water table / stone base


# ================================================================== build
clear_colls()
inset("M_WingN", WN, "NWE")
inset("M_WingS", WS, "SWE")
inset("M_TowerBase", TB, "NSW")
inset("M_EastWing", EW, "NS")
inset("M_EastWing", EW, "E", d=NICHE)
inset("M_SouthBand", BAND, "S")
inset("M_EntryN", ENTRY, "E")
inset("M_PlinthN", PLN, "N")
SIGNS = []

# ---------------- wings, hollow (west) faces: 6 bays, arched top storey + rectangular storeys
for nm, R in (("WingN", WN), ("WingS", WS)):
    w = Wall(nm + "W", R, "W")
    holes = []
    us = bays(0.6, w.L - 0.6, 6)
    wing_rows(w, "FACADE_WEST", "W", us, holes, w.grade + 0.6)
    skin(w.mb, D, w.L - D, w.zbot, Z_EAVE, holes, end_caps=(False, False))
    wing_trim(w, 0, w.L, w.zbot, base_top=w.grade + 1.0)
    cornice(w, -0.5, w.L + 0.5, Z_EAVE + 0.05, 0.55, 0.8, ret=(False, False))
    gutter(w, "FACADE_WEST")
    finish(w, "FACADE_WEST")

# ---------------- north wing: north end (above the base ledge), Mall-side east face
w = Wall("WingNN", WN, "N")
holes = []
us = bays(0, w.L, 3)
wing_rows(w, "FACADE_NORTH", "N", us, holes, 9.2)
skin(w.mb, 0, w.L, 8.6, Z_EAVE, holes)
wing_trim(w, 0, w.L, 8.6)
cornice(w, -0.5, w.L + 0.5, Z_EAVE + 0.05, 0.55, 0.8)
gutter(w, "FACADE_NORTH")
finish(w, "FACADE_NORTH")
# base ledge (M_PlinthN): rusticated base storey with small basement windows and a terra-cotta coping
w = Wall("PlinthN", PLN, "N")
holes = []
window_row(w, "FACADE_NORTH", "P", bays(0.5, w.L - 0.5, 6), 1.6, w.grade + 2.2, 1.6, 2, 2, holes=holes)
window_row(w, "FACADE_NORTH", "Q", bays(0.5, w.L - 0.5, 6), 1.6, w.grade + 5.0, 1.8, 2, 2, holes=holes)
skin(w.mb, 0, w.L, w.zbot, 8.25, holes)
w.trim.box(-0.05, w.L + 0.05, -1.3, 0.12, 8.25, 8.6, TC, "FDLR")           # coping; top only outside M_PlinthN
w.trim.rect_z(-0.05, w.L + 0.05, -D, 0.12, 8.6, 1, TC)
for z in (w.grade + 1.2, w.grade + 4.4, w.grade + 7.1):
    w.trim.box(0, w.L, 0, 0.05, z, z + 0.12, BRICK, "FTD")
finish(w, "FACADE_NORTH")

w = Wall("WingNE", WN, "E")
holes = []
lo, hi = w.urange(-290.8, -272.5)
us = bays(lo + 0.6, hi - 0.6, 4)
wing_rows(w, "FACADE_EAST", "E", us, holes, w.grade + 0.6)
skin(w.mb, lo, hi - D, w.zbot, Z_EAVE, holes, end_caps=(False, False))
skin(w.mb, 0, lo, 20.2, Z_EAVE, [], end_caps=(False, False))
wing_trim(w, lo, hi, w.zbot, belt=False)
cornice(w, -0.5, w.L + 0.5, Z_EAVE + 0.05, 0.55, 0.8, ret=(False, False))
gutter(w, "FACADE_EAST")
finish(w, "FACADE_EAST")
# Mall-side bay next to the tower: one big arched window under its own cornice
w = Wall("EntryE", ENTRY, "E")
holes = []
window_row(w, "FACADE_EAST", "B", [w.L / 2], 3.2, 15.9, 2.0, 3, 2, arch=True, holes=holes)
skin(w.mb, 0, w.L, w.zbot, 19.55, holes)
cornice(w, -0.3, w.L + 0.3, 20.2, 0.35, 0.65)
w.trim.box(-0.05, w.L + 0.05, 0, 0.07, w.zbot, w.grade + 0.5, TC, "FTLR")
finish(w, "FACADE_EAST")

# ---------------- south wing: south end with the lower-level porch, east face over the lower court
w = Wall("WingSS", WS, "S")
holes = []
us = bays(0, w.L, 3)
pa, pb = w.urange(-43.5, -37.5)
wing_rows(w, "FACADE_SOUTH", "S", us, holes, w.grade + 0.6, skip=lambda u, s: pa < u < pb and s < 10.5)
door_z = round(w.grade_at((pa + pb) / 2) + 0.15, 2)
holes.append(((pa + pb) / 2 - 1.1, (pa + pb) / 2 + 1.1, door_z, door_z + 2.9, {}))
skin(w.mb, 0, w.L, w.zbot, Z_EAVE, holes)
wing_trim(w, 0, w.L, w.zbot, base_top=w.grade + 1.0)
cornice(w, -0.5, w.L + 0.5, Z_EAVE + 0.05, 0.55, 0.8)
gutter(w, "FACADE_SOUTH")
finish(w, "FACADE_SOUTH")
place("F_WingSS_Door", win_module(2.2, 2.75, 2, 1, frame="MAT_DarkBronze", sill=False), w.M,
      (pa + pb) / 2 - 1.1, D - D, door_z, "FACADE_SOUTH")

w = Wall("WingSE", WS, "E")
holes = []
us = bays(0.6, w.L - 0.6, 6)
bu = w.u(-329.8)
wing_rows(w, "FACADE_EAST", "E", us, holes, w.grade + 0.6, skip=lambda u, s: u > bu - 1.2 and s < BZ + 0.3)
skin(w.mb, D, bu, w.zbot, Z_EAVE, holes, end_caps=(False, False))
skin(w.mb, bu, w.L - D, BZ, Z_EAVE, holes, end_caps=(False, False))
wing_trim(w, 0, w.L, w.zbot, base_top=w.grade + 1.0)
cornice(w, -0.5, w.L + 0.5, Z_EAVE + 0.05, 0.55, 0.8, ret=(False, False))
gutter(w, "FACADE_EAST")
finish(w, "FACADE_EAST")

# porch on the south end: a sloped canopy on two piers (lidar 10.6 at the wall -> 8.8 at the edge)
w = Wall("Porch", (-43.5, -37.5, -348.4, -348.0), "S")
t = w.trim
for uu in (0.3, w.L - 0.3):
    t.box(uu - 0.3, uu + 0.3, 2.5, 3.1, w.zbot, 8.9, BRICK, "FBLR")
t.face([(0, -0.2, 10.5), (w.L, -0.2, 10.5), (w.L, 3.2, 9.0), (0, 3.2, 9.0)], (0, 0.4, 1), "MAT_MetalRoof")
t.face([(0, -0.2, 10.25), (w.L, -0.2, 10.25), (w.L, 3.2, 8.8), (0, 3.2, 8.8)], (0, 0, -1), TC)
t.box(0, w.L, 3.1, 3.2, 8.8, 9.0, TC, "FLR")
emit("F_Porch_Canopy", t, w.M, "FACADE_SOUTH")
o = bpy.data.objects.get("M_PorchS")
if o is not None:
    o.hide_render = True          # the porch massing becomes the canopy above


# ---------------- east wing: Mall-plaza (north) and terrace (south) faces, 8 bays of two-storey windows
def tall_bays(w, key, tag, us, Wd, z0, s0, s1, z1, holes):
    """Two-storey windows: lower sash z0..s0, dark green spandrel panel s0..s1, upper sash s1..z1."""
    for u in us:
        holes.append((u - Wd / 2, u + Wd / 2, z0, z1, {}))
    lo = win_module(Wd, s0 - z0, 3, 3)
    up = win_module(Wd, z1 - s1, 3, 3, sill=False)
    pmb = MB()
    pmb.box(0, Wd, -0.24, -0.12, s0, s1, "MAT_WindowFrameGreen", "FTD")
    pan = pmb.mesh(f"PANEL_{Wd:.2f}_{s1 - s0:.2f}")
    for k, run in enumerate(runs_of(sorted(us))):
        pitch = run[1] - run[0] if len(run) > 1 else 0
        place(f"F_{w.name}_{tag}L{k}", lo, w.M, run[0] - Wd / 2, 0, z0, key, len(run), pitch)
        place(f"F_{w.name}_{tag}U{k}", up, w.M, run[0] - Wd / 2, 0, s1, key, len(run), pitch)
        place(f"F_{w.name}_{tag}P{k}", pan, w.M, run[0] - Wd / 2, 0, 0, key, len(run), pitch)


def pilasters(w, us, pitch, z0, z1, width=0.9, proud=0.12, m=CREAM):
    for k in range(len(us) - 1):
        uc = (us[k] + us[k + 1]) / 2
        w.trim.box(uc - width / 2, uc + width / 2, 0, proud, z0, z1, m, "FTDLR")
        w.trim.box(uc - width / 2 - 0.08, uc + width / 2 + 0.08, 0, proud + 0.1, z1, z1 + 0.35, TC, "FTDLR")


EPITCH, EMARGIN = 4.6, 5.9
w = Wall("EastN", EW, "N")
holes = []
us = [EMARGIN + EPITCH * k for k in range(8)]
window_row(w, "FACADE_NORTH", "B", us, 2.4, 15.7, 2.0, 3, 2, holes=holes)
tall_bays(w, "FACADE_NORTH", "T", us, 2.6, 19.5, 22.0, 22.85, 25.5, holes)
skin(w.mb, 0, w.L, w.zbot, EZ_EAVE, holes, m=CREAM, end_caps=(False, False))
w.trim.box(-0.1, w.L, 0, 0.12, w.zbot, 15.45, TC, "FTLR")                # stone base
w.trim.box(-0.1, w.L, 0, 0.14, 18.9, 19.3, TC, "FTDLR")                  # sill course
pilasters(w, us, EPITCH, 19.3, 25.85)
cornice(w, -0.6, w.L, EZ_EAVE, 0.6, 0.9, ret=(True, False))
w.trim.box(-0.6, w.L, 0.45, 0.68, EZ_EAVE - 0.05, EZ_EAVE + 0.2, COPPER, "FTDLR")
finish(w, "FACADE_NORTH")

w = Wall("EastS", EW, "S")
holes = []
us = [w.L - EMARGIN - EPITCH * k for k in range(8)]
tall_bays(w, "FACADE_SOUTH", "T", us, 2.6, 17.3, 20.9, 21.7, 25.2, holes)
skin(w.mb, 0, w.L, BZ, EZ_EAVE, holes, m=CREAM, end_caps=(False, False))
w.trim.box(0, w.L + 0.1, 0, 0.14, 16.8, 17.2, TC, "FTDLR")
pilasters(w, sorted(us), EPITCH, 17.2, 25.55)
cornice(w, 0, w.L + 0.6, EZ_EAVE, 0.6, 0.9, ret=(False, True))
w.trim.box(0, w.L + 0.6, 0.45, 0.68, EZ_EAVE - 0.05, EZ_EAVE + 0.2, COPPER, "FTDLR")
finish(w, "FACADE_SOUTH")

# ---------------- the Mall front: pedimented pavilion with the great arched exedra (Street View, Nov 2017)
w = Wall("MallE", EW, "E")
L = w.L
UC = L / 2                     # entrance on the ridge axis
AR = 3.45                      # exedra radius (opening 6.9 m)
SPR = 22.75                    # spring line; inner crown 26.2
LAND = round(w.grade + 1.4, 2)
REV = 0.6                      # arch reveal depth
holes = [(UC - AR, UC + AR, LAND, SPR + AR, {"arch": True, "open": True})]
skin(w.mb, 0, L, w.zbot, EZ_EAVE, holes, d=NICHE, m=CREAM, top_cap=CREAM)
t = w.trim
arch_reveal(t, UC - AR, UC + AR, LAND, SPR + AR, REV, TC)
archivolt(t, UC, SPR, AR, AR + 0.65, 0.16, TC)
t.box(UC - 0.45, UC + 0.45, 0, 0.22, SPR + AR - 0.1, SPR + AR + 0.75, TC, "FTDLR")      # keystone
# exedra: semicircular tiled wall + half dome, behind the reveal
NE = 12
cen_w = -REV
for i in range(NE):
    a0, a1 = math.pi + math.pi * i / NE, math.pi + math.pi * (i + 1) / NE
    p0 = (UC + AR * math.cos(a0), cen_w + AR * math.sin(a0))
    p1 = (UC + AR * math.cos(a1), cen_w + AR * math.sin(a1))
    am = (a0 + a1) / 2
    nrm = (-math.cos(am), -math.sin(am), 0)
    t.face([(p0[0], p0[1], LAND), (p1[0], p1[1], LAND), (p1[0], p1[1], SPR), (p0[0], p0[1], SPR)], nrm, "MAT_TileRed")
    for j in range(4):
        f0, f1 = math.pi / 2 * j / 4, math.pi / 2 * (j + 1) / 4
        q = [(UC + AR * math.cos(f) * math.cos(a), cen_w + AR * math.cos(f) * math.sin(a), SPR + AR * math.sin(f))
             for f, a in ((f0, a0), (f0, a1), (f1, a1), (f1, a0))]
        fm = (f0 + f1) / 2
        t.face(q, (-math.cos(fm) * math.cos(am), -math.cos(fm) * math.sin(am), -math.sin(fm)), "MAT_TileRed")
floor = [(UC - AR, 0, LAND), (UC + AR, 0, LAND)] + [
    (UC + AR * math.cos(math.pi + math.pi * k / NE), cen_w + AR * math.sin(math.pi + math.pi * k / NE), LAND)
    for k in range(NE, -1, -1)]
t.face(floor, (0, 0, 1), "MAT_Concrete")
t.box(UC - AR, UC + AR, cen_w - 0.05, 0, SPR - 0.3, SPR, TC, "FD")          # impost band at the spring
# carved terra-cotta door surround + entablature at the back of the exedra
DW, DH = 2.0, 3.7
bw = cen_w - AR
t.box(UC - DW / 2 - 0.4, UC - DW / 2, bw, bw + 0.55, LAND, LAND + DH + 0.3, TC, "FTLR")
t.box(UC + DW / 2, UC + DW / 2 + 0.4, bw, bw + 0.55, LAND, LAND + DH + 0.3, TC, "FTLR")
t.box(UC - DW / 2 - 0.65, UC + DW / 2 + 0.65, bw, bw + 0.7, LAND + DH + 0.3, LAND + DH + 0.9, TC, "FTDLR")
t.box(UC - DW / 2, UC + DW / 2, bw, bw + 0.2, LAND, LAND + DH, "MAT_DarkBronze", "F")
# steps from the Mall walk up to the exedra floor, between granite cheek walls
PODZ = 15.4                    # podium / landing top (2023 photo; DEM 15.3-15.45 for 9 m in front of the gable)
PODW = 8.7                     # podium depth out from the gable (G u 13.3 -> 22)
g0 = PODZ
nst = max(1, int(round((LAND - g0) / 0.17)))
rise = (LAND - g0) / nst
for k in range(nst):
    t.box(UC - AR - 0.3, UC + AR + 0.3, 0, 0.35 * (nst - k), g0 - 0.3 if k == 0 else g0 + k * rise,
          g0 + (k + 1) * rise, "MAT_Concrete", "FTLR")
for uu in (UC - AR - 0.9, UC + AR + 0.3):
    t.box(uu, uu + 0.6, 0, 0.35 * nst, g0 - 0.3, LAND + 0.15, "MAT_Concrete", "FTLR")
# corner pilasters (two broad strips each side) with capitals and bases
for a, b in ((0.0, 1.6), (2.0, 3.5), (L - 1.6, L), (L - 3.5, L - 2.0)):
    t.box(a, b, 0, 0.15, w.zbot, 25.7, CREAM, "FTLR")
    t.box(a - 0.08, b + 0.08, 0, 0.26, 25.4, 26.0, TC, "FTDLR")
    t.box(a - 0.05, b + 0.05, 0, 0.22, w.zbot, g0 + 1.0, TC, "FTLR")
for a, b in ((0.0, 1.6), (L - 1.6, L)):                                    # recessed panel lines on the piers
    t.box(a + 0.3, b - 0.3, 0.15, 0.18, 17.5, 24.8, TC, "F")
# entablature returns either side of the arch (the archivolt breaks through it), raking cornices, tympanum
for a, b in ((-0.6, UC - AR - 0.75), (UC + AR + 0.75, L + 0.6)):
    t.box(a + 0.3, b - 0.3, 0, 0.3, 26.0, 26.5, TC, "FTDLR")
    t.box(a, b, 0, 0.6, 26.5, EZ_EAVE, TC, "FTDLR")
tz = EZ_RIDGE - EZ_EAVE
t.face([(0, 0, EZ_EAVE), (L, 0, EZ_EAVE), (UC, 0, EZ_RIDGE)], (0, 1, 0), CREAM)       # tympanum (front)
for s in (-1, 1):                                                             # roof slopes over the pushed-back gable
    ue = 0 if s < 0 else L
    t.face([(ue, 0, EZ_EAVE), (UC, 0, EZ_RIDGE), (UC, -NICHE - 0.05, EZ_RIDGE), (ue, -NICHE - 0.05, EZ_EAVE)],
           (s * tz, 0, UC), "MAT_MetalRoof")
    # raking cornice: a sloped slab 0.6 proud, 0.5 thick, copper roll on top
    ua_, ub_ = (-0.6, UC) if s < 0 else (UC, L + 0.6)
    za_, zb_ = (EZ_EAVE, EZ_RIDGE + 0.28) if s < 0 else (EZ_RIDGE + 0.28, EZ_EAVE)
    for (w0, w1, dz0, dz1, m) in ((0, 0.6, -0.45, 0.0, TC), (0.0, 0.68, 0.0, 0.14, COPPER)):
        pts = [(ua_, w1, za_ + dz0), (ub_, w1, zb_ + dz0), (ub_, w1, zb_ + dz1), (ua_, w1, za_ + dz1)]
        t.face(pts, (0, 1, 0), m)
        t.face([(ua_, w0, za_ + dz1), (ub_, w0, zb_ + dz1), (ub_, w1, zb_ + dz1), (ua_, w1, za_ + dz1)], (0, 0, 1), m)
        t.face([(ua_, w0, za_ + dz0), (ub_, w0, zb_ + dz0), (ub_, w1, zb_ + dz0), (ua_, w1, za_ + dz0)], (0, 0, -1), m)
for du in (-2.9, -1.6, 1.6, 2.9):                                             # tympanum panels
    uu = UC + du
    ztop = EZ_RIDGE - abs(du) * tz / UC - 0.55
    if ztop > 27.6:
        t.box(uu - 0.35, uu + 0.35, 0, 0.08, 27.3, ztop, TC, "FTDLR")
finish(w, "FACADE_MALL")
place("F_MallE_Door", win_module(DW, DH - 1.0, 2, 3, frame="MAT_DarkBronze", sill=False), w.M,
      UC - DW / 2, bw + 0.55, LAND, "FACADE_MALL")      # glass at bw+0.33, 0.13 m in front of the bronze
place("F_MallE_Transom", win_module(DW, 0.85, 4, 2, frame="MAT_DarkBronze", sill=False), w.M,
      UC - DW / 2, bw + 0.55, LAND + DH - 0.9, "FACADE_MALL")
place("F_MallE_Lunette", win_module(2.2, 1.3, 3, 1, arch=True, sill=False), w.M,
      UC - 1.1, bw + 0.55, SPR - 1.3, "FACADE_MALL")
mb = MB()
mb.box(L - 2.95, L - 2.45, 0.15, 0.18, g0 + 1.6, g0 + 2.0, "MAT_SignBronze", "FTDLR")
ob = emit("SIGN_1", mb, w.M, "FACADE_MALL", collide=False)
ob["text"] = "(plaque on the north pier, wording illegible in imagery)"
SIGNS.append((ob.name, ob["text"]))
# two tall narrow lights flanking the door in the tiled exedra wall (2023 photo), on facets 3 and 8
sl = MB()
for i in (3, 8):
    am = math.pi + math.pi * (i + 0.5) / NE
    Rf = AR * math.cos(math.pi / (2 * NE))
    cu_, cw_ = UC + Rf * math.cos(am), cen_w + Rf * math.sin(am)
    nu_, nw_ = -math.cos(am), -math.sin(am)
    tu_, tw_ = -math.sin(am), math.cos(am)

    def qp(s_, o_, z_):
        return (cu_ + tu_ * s_ + nu_ * o_, cw_ + tw_ * s_ + nw_ * o_, z_)

    def slab(s0, s1, z0, z1, o0, o1, m_):
        sl.face([qp(s0, o1, z0), qp(s1, o1, z0), qp(s1, o1, z1), qp(s0, o1, z1)], (nu_, nw_, 0), m_)
        sl.face([qp(s0, o0, z0), qp(s0, o1, z0), qp(s0, o1, z1), qp(s0, o0, z1)], (-tu_, -tw_, 0), m_)
        sl.face([qp(s1, o0, z0), qp(s1, o1, z0), qp(s1, o1, z1), qp(s1, o0, z1)], (tu_, tw_, 0), m_)
        sl.face([qp(s0, o0, z1), qp(s1, o0, z1), qp(s1, o1, z1), qp(s0, o1, z1)], (0, 0, 1), m_)
        sl.face([qp(s0, o0, z0), qp(s1, o0, z0), qp(s1, o1, z0), qp(s0, o1, z0)], (0, 0, -1), m_)
    z0_, z1_, hw_, fr_ = LAND + 0.9, LAND + 3.5, 0.25, 0.14
    sl.face([qp(-hw_, 0.06, z0_), qp(hw_, 0.06, z0_), qp(hw_, 0.06, z1_), qp(-hw_, 0.06, z1_)], (nu_, nw_, 0), "MAT_Glass")
    slab(-hw_ - fr_, -hw_, z0_ - fr_, z1_ + fr_, 0.0, 0.14, TC)
    slab(hw_, hw_ + fr_, z0_ - fr_, z1_ + fr_, 0.0, 0.14, TC)
    slab(-hw_, hw_, z1_, z1_ + fr_, 0.0, 0.14, TC)
    slab(-hw_, hw_, z0_ - fr_, z0_, 0.0, 0.18, TC)
emit("F_MallE_ExedraLights", sl, w.M, "FACADE_MALL", collide=False)
# podium / landing the full width of the pavilion and the lower flight down to the Mall walk (2023 photo; the DEM
# drops from 15.3-15.45 at G u 13-22 to ~14.3 at u 25). Collidable: it is walked on.
pod = MB()
zp0 = min(gzu(13.3 + ww, EW[2] + uu) for ww in (1.0, 4.0, PODW) for uu in (0.5, L / 2, L - 0.5)) - 0.5
pod.box(0, L, 0, PODW, min(zp0, PODZ - 0.6), PODZ, "MAT_Concrete", "FTLR")
FL = 3.0                                               # lower flight run (G u 22 -> 25)
FHW = 5.0                                              # half width of the lower flight
zf = min(gzu(13.3 + PODW + FL + 0.3, EW[2] + UC + d_) for d_ in (-FHW, 0, FHW))
zf = min(zf, PODZ - 0.3)
nl = max(2, int(round((PODZ - zf) / 0.16)))
rl = (PODZ - zf) / nl
tl = FL / nl
for j in range(nl):
    pod.box(UC - FHW, UC + FHW, PODW, PODW + (nl - j) * tl, zf - 0.4 if j == 0 else zf + j * rl, zf + (j + 1) * rl,
            "MAT_Concrete", "FTLR")
for uu in (UC - FHW - 1.0, UC + FHW):                  # pedestal blocks flanking the flight
    pod.box(uu, uu + 1.0, PODW - 0.3, PODW + FL, zf - 0.4, PODZ + 0.6, TC, "FBLR")
    pod.box(uu - 0.06, uu + 1.06, PODW - 0.36, PODW + FL + 0.06, PODZ + 0.6, PODZ + 0.75, TC, "FBTDLR")
emit("F_MallE_Podium", pod, w.M, "FACADE_MALL")
print("PODIUM", round(PODZ, 2), "foot", round(zf, 2), "steps", nl, "LAND", LAND, "base", round(zp0, 2))

# ---------------- arcade band: one storey of round-arched windows over the lower court, roof terrace
w = Wall("BandS", BAND, "S")
holes = []
us = bays(0, w.L, 10)
window_row(w, "FACADE_SOUTH", "A", us[1:], 3.0, 9.6, 2.4, 4, 2, arch=True, holes=holes)
window_row(w, "FACADE_SOUTH", "X", us[:1], 3.0, 9.6, 2.4, 1, 1, arch=True, holes=holes,
           glass="MAT_WindowFrameGreen", fan=False)                         # blind first bay (green panel)
skin(w.mb, 0, w.L, w.zbot, BZ - 0.75, holes, m=CREAM, end_caps=(False, True), top_cap=CREAM)
w.trim.box(0, w.L, 0, 0.1, w.zbot, w.grade + 0.9, TC, "FTLR")
w.trim.box(0, w.L, 0, 0.1, 9.3, 9.55, TC, "FTDLR")
for u in us:
    archivolt(w.trim, u, 12.0 + 0.0, 1.5, 1.85, 0.08, TC)
cornice(w, 0, w.L + 0.4, BZ, 0.4, 0.75, ret=(False, True))
finish(w, "FACADE_SOUTH")
rail = MB()
for k in range(int(w.L / 2.0) + 1):
    uu = min(k * 2.0, w.L - 0.1)
    rail.box(uu - 0.03, uu + 0.03, -0.28, -0.22, BZ, BZ + 1.05, "MAT_DarkBronze", "FBLR")
rail.box(0, w.L, -0.29, -0.21, BZ + 1.0, BZ + 1.07, "MAT_DarkBronze", "FBTD")
rail.box(0, w.L, -0.27, -0.23, BZ + 0.5, BZ + 0.53, "MAT_DarkBronze", "FBTD")
ob = emit("F_BandS_TerraceRail", rail, w.M, "TERRACE_DETAIL")

# ---------------- tower base: arched window on the hollow face, paired windows N/S, frieze, cornice, urns
tw = Wall("TowerW", TB, "W")
holes = []
c = tw.L / 2
window_row(tw, "TOWER", "Arch", [c], 3.6, 16.8, 6.0, 3, 5, arch=True, holes=holes)
for s, h in ((22.3, 2.2), (17.6, 2.8)):
    window_row(tw, "TOWER", f"Slit{int(s)}", [c - 4.15, c - 2.95, c + 2.95, c + 4.15], 0.8, s, h, 1, 2, holes=holes)
for k, (s, h) in enumerate(RECT_ROWS[:3]):
    if s > tw.grade + 0.6:
        window_row(tw, "TOWER", f"Lo{k}", [c - 3.3, c, c + 3.3], 1.6, s, h, 2, 3, holes=holes)
skin(tw.mb, CHAMF, tw.L - CHAMF, tw.zbot, Z_TROOF, holes, m=CREAM, end_caps=(True, True))
t = tw.trim
rz = 27.3
P = [(c + 0.95 * math.cos(2 * math.pi * k / 12), rz + 0.95 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
t.face([(p[0], 0.16, p[1]) for p in P], (0, 1, 0), TC)                         # roundel / cartouche
for k in range(12):
    p, q = P[k], P[(k + 1) % 12]
    t.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], 0.16, q[1]), (p[0], 0.16, p[1])], (p[0] - c, 0, p[1] - rz), TC)
archivolt(t, c, 22.8, 1.8, 2.3, 0.12, TC)
# the big arch head reads as twin round-headed lights over the pane grid (W photo): a terra-cotta tympanum between
# the arch (r 1.8) and two small heads (r 0.9) inside the reveal, and a central mullion
tl_ = MB()
NA = ARCN // 2


def side_ang(sgn, t_):
    """angle t_ swept up from the spring on the left (sgn -1, from pi) or right (sgn +1, from 0) side."""
    return math.pi - t_ if sgn < 0 else t_


for sgn in (-1, 1):
    big = [(c + 1.8 * math.cos(a), 22.8 + 1.8 * math.sin(a))
           for a in [side_ang(sgn, (math.pi / 2) * j / NA) for j in range(NA + 1)]]
    sc = c + sgn * 0.9
    sml = [(sc + 0.9 * math.cos(a), 22.8 + 0.9 * math.sin(a))
           for a in [side_ang(sgn, math.pi * j / NA) for j in range(NA + 1)]]
    for j in range(NA):
        tl_.face([(big[j][0], -0.1, big[j][1]), (big[j + 1][0], -0.1, big[j + 1][1]),
                  (sml[j + 1][0], -0.1, sml[j + 1][1]), (sml[j][0], -0.1, sml[j][1])], (0, 1, 0), TC)
tl_.box(c - 0.1, c + 0.1, -0.2, -0.1, 16.8, 22.8, TC, "FLR")
emit("F_TowerW_TwinHeads", tl_, tw.M, "TOWER_DETAIL", collide=False)
t.box(CHAMF, tw.L - CHAMF, 0, 0.1, 16.45, 16.8, TC, "FTDLR")
t.box(CHAMF, tw.L - CHAMF, 0, 0.07, tw.zbot, tw.grade + 1.0, TC, "FTLR")
finish(tw, "TOWER")
for side in ("N", "S"):
    w = Wall("Tower" + side, TB, side)
    holes = []
    cc = w.L / 2
    pairs = [cc + d_ + e for d_ in (-4.6, 0, 4.6) for e in (-0.55, 0.55)]
    window_row(w, "TOWER", "P1", pairs, 0.75, 24.75, 1.2, 1, 2, holes=holes)
    window_row(w, "TOWER", "P2", pairs, 0.75, 26.55, 1.3, 1, 2, holes=holes)
    skin(w.mb, CHAMF, w.L - CHAMF, Z_EAVE, Z_TROOF, holes, m=CREAM)
    w.trim.box(CHAMF, w.L - CHAMF, 0, 0.08, 26.15, 26.4, TC, "FTDLR")
    finish(w, "TOWER")
# frieze + two-step cornice all round (chamfered rings), pilasters on the chamfers, urns on the parapet
# rings from the outer lip in to the TB wall line (review: a solid cornice cap z-fought the tower roof at 30.9)
TBL = chamfered(*TB, CHAMF)
ring_band("F_Tower_Frieze", grow(*TB, CHAMF, 0.1), TBL, 28.2, 29.9, TC, "TOWER")
ring_band("F_Tower_Cornice1", grow(*TB, CHAMF, 0.3), TBL, 29.9, 30.35, TC, "TOWER")
ring_band("F_Tower_Cornice2", grow(*TB, CHAMF, 0.55), TBL, 30.35, 30.9, TC, "TOWER")
ring = chamfered(*TB, CHAMF)
for i in (1, 3, 5, 7):
    a, b = ring[i], ring[(i + 1) % 8]
    mu, mv = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    nu, nv = mu - TCU, mv - TCV
    nl = math.hypot(nu, nv)
    nu, nv = nu / nl, nv / nl
    tu, tv = -nv, nu
    hw = 1.1
    west = mu < TCU
    z0 = min(tw.zbot, 0.0) if west else Z_EAVE - 0.3
    pil = [(mu + tu * hw, mv + tv * hw), (mu - tu * hw, mv - tv * hw),
           (mu - tu * hw + nu * 0.18, mv - tv * hw + nv * 0.18), (mu + tu * hw + nu * 0.18, mv + tv * hw + nv * 0.18)]
    prism_ring(f"F_Tower_Pilaster{i}", pil, z0, 28.2, CREAM, "TOWER")
    pu, pv = mu - nu * 0.5, mv - nv * 0.5                                  # urn on the parapet over the chamfer
    prism_ring(f"F_Tower_UrnBase{i}", chamfered(pu - 0.45, pu + 0.45, pv - 0.45, pv + 0.45, 0.1), 31.85, 32.3, TC, "TOWER_DETAIL")
    prism_ring(f"F_Tower_Urn{i}", circ(pu, pv, 0.33, 8), 32.3, 32.95, TC, "TOWER_DETAIL")

# ---------------- octagonal attic: base moulding, cornice, scroll buttresses on the diagonals, panels on the flats
def octa(apo, rot=math.pi / 8):
    rr = apo / math.cos(math.pi / 8)
    return [(TCU + rr * math.cos(rot + k * math.pi / 4), TCV + rr * math.sin(rot + k * math.pi / 4)) for k in range(8)]


ring_band("F_Tier_Base", octa(7.95), octa(7.8), 30.9, 31.35, TC, "TOWER")
ring_band("F_Tier_Cornice", octa(8.1), octa(7.8), 33.95, 34.4, TC, "TOWER")      # ring: no cap over the attic roof
ATT = MB(mapf=lambda x, y, z: Vector((x, y, z)))     # attic windows / west door (HABS: small square lights)


def flat_quad(mb, cu, cv, nu, nv, tu, tv, s0, s1, z0, z1, off, m):
    """Quad on an attic flat: centre (cu, cv) on the wall, outward (nu, nv), tangent (tu, tv), s/z extents, off proud."""
    P = [W(cu + nu * off + tu * s, cv + nv * off + tv * s) for s in (s0, s1)]
    n = W(nu, nv)
    mb.face([(P[0][0], P[0][1], z0), (P[1][0], P[1][1], z0), (P[1][0], P[1][1], z1), (P[0][0], P[0][1], z1)],
            (n[0], n[1], 0), m)


def flat_box(mb, cu, cv, nu, nv, tu, tv, s0, s1, z0, z1, w0, w1, m):
    """Box standing proud of an attic flat (w0..w1 outward), front, sides, top and bottom."""
    def p(s, w, z):
        x, y = W(cu + nu * w + tu * s, cv + nv * w + tv * s)
        return (x, y, z)
    n = W(nu, nv)
    t = W(tu, tv)
    mb.face([p(s0, w1, z0), p(s1, w1, z0), p(s1, w1, z1), p(s0, w1, z1)], (n[0], n[1], 0), m)
    mb.face([p(s0, w0, z0), p(s0, w1, z0), p(s0, w1, z1), p(s0, w0, z1)], (-t[0], -t[1], 0), m)
    mb.face([p(s1, w0, z0), p(s1, w1, z0), p(s1, w1, z1), p(s1, w0, z1)], (t[0], t[1], 0), m)
    mb.face([p(s0, w0, z1), p(s1, w0, z1), p(s1, w1, z1), p(s0, w1, z1)], (0, 0, 1), m)
    mb.face([p(s0, w0, z0), p(s1, w0, z0), p(s1, w1, z0), p(s0, w1, z0)], (0, 0, -1), m)
for k in range(8):
    ang = k * math.pi / 4
    cu_, cv_ = math.cos(ang), math.sin(ang)
    tu_, tv_ = -cv_, cu_
    if k % 2:      # diagonal flats: scroll buttress (wedge dropping from the cornice to the parapet line)
        pts = []
        for r_, z_lo, z_hi in ((7.7, 31.3, 33.95), (9.3, 31.3, 31.95)):
            for s_ in (-0.55, 0.55):
                for z_ in (z_lo, z_hi):
                    pts.append((TCU + cu_ * r_ + tu_ * s_, TCV + cv_ * r_ + tv_ * s_, z_))
        bm = bmesh.new()
        for (u_, v_, z_) in pts:
            bm.verts.new((*W(u_, v_), z_))
        bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts[:], edges=bm.edges[:])
        me = bpy.data.meshes.new(f"F_Tier_Scroll{k}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(bpy.data.materials[TC])
        box_uv(me)
        ob = bpy.data.objects.new(f"F_Tier_Scroll{k}", me)
        coll("TOWER").objects.link(ob)
    else:          # axis flats: small square lights in terra-cotta surrounds (HABS); west flat: door + pediment
        pu, pv = TCU + cu_ * 7.8, TCV + cv_ * 7.8
        q = (pu, pv, cu_, cv_, tu_, tv_)
        west = k == 4
        for s in ((-2.0, 2.0) if west else (-1.8, 0.0, 1.8)):
            WZ0, WZ1, HW, FR = 31.6, 32.5, 0.45, 0.17
            flat_quad(ATT, *q, s - HW, s + HW, WZ0, WZ1, 0.06, "MAT_Glass")
            flat_box(ATT, *q, s - HW - FR, s - HW, WZ0 - FR, WZ1 + FR, 0.0, 0.14, TC)       # jambs
            flat_box(ATT, *q, s + HW, s + HW + FR, WZ0 - FR, WZ1 + FR, 0.0, 0.14, TC)
            flat_box(ATT, *q, s - HW, s + HW, WZ1, WZ1 + FR, 0.0, 0.14, TC)                 # head
            flat_box(ATT, *q, s - HW - 0.05, s + HW + 0.05, WZ0 - FR, WZ0, 0.0, 0.18, TC)   # sill
        if west:   # small door onto the tower roof under a shallow triangular pediment (HABS W elevation, W photo)
            DZ0, DZ1, DHW, FR = 31.35, 33.05, 0.5, 0.18
            flat_quad(ATT, *q, -DHW, DHW, DZ0, DZ1, 0.06, "MAT_DarkBronze")
            flat_box(ATT, *q, -DHW - FR, -DHW, DZ0, DZ1 + FR, 0.0, 0.14, TC)
            flat_box(ATT, *q, DHW, DHW + FR, DZ0, DZ1 + FR, 0.0, 0.14, TC)
            flat_box(ATT, *q, -DHW, DHW, DZ1, DZ1 + FR, 0.0, 0.14, TC)
            PB, PZ0, PZ1, PW = 0.9, DZ1 + FR + 0.02, DZ1 + FR + 0.55, 0.2
            def pp(s, w, z):
                x, y = W(pu + cu_ * w + tu_ * s, pv + cv_ * w + tv_ * s)
                return (x, y, z)
            nn = W(cu_, cv_)
            tt = W(tu_, tv_)
            ATT.face([pp(-PB, PW, PZ0), pp(PB, PW, PZ0), pp(0, PW, PZ1)], (nn[0], nn[1], 0), TC)
            ATT.face([pp(-PB, 0, PZ0), pp(-PB, PW, PZ0), pp(0, PW, PZ1), pp(0, 0, PZ1)],
                     (-tt[0] * 0.55 + 0, -tt[1] * 0.55, PB), TC)
            ATT.face([pp(PB, 0, PZ0), pp(PB, PW, PZ0), pp(0, PW, PZ1), pp(0, 0, PZ1)],
                     (tt[0] * 0.55, tt[1] * 0.55, PB), TC)
            ATT.face([pp(-PB, 0, PZ0), pp(PB, 0, PZ0), pp(PB, PW, PZ0), pp(-PB, PW, PZ0)], (0, 0, -1), TC)
emit("F_Tier_Lights", ATT, Matrix.Identity(4), "TOWER_DETAIL", collide=False)

# ---------------- drum: arcaded colonnade (12 arches on engaged columns) around a dark core, entablature, rail
R0 = 4.6
o = bpy.data.objects.get("M_Drum")
if o is not None:                      # the massing drum becomes the dark core behind the arcade
    cx, cy = W(TCU, TCV)
    for vx in o.data.vertices:
        dx, dy = vx.co.x - cx, vx.co.y - cy
        k_ = 3.7 / max(math.hypot(dx, dy), 1e-6)
        vx.co.x, vx.co.y = cx + dx * k_, cy + dy * k_
    o.data.update()
    o.data.materials[0] = bpy.data.materials["MAT_StackDark"]


def rmap(u, w_, z):
    th = u / R0
    r = R0 + w_
    x, y = W(TCU + r * math.cos(th), TCV + r * math.sin(th))
    return Vector((x, y, z))


LD = 2 * math.pi * R0
NB = 12
BAY = LD / NB
mb = MB(rmap, BAY / 4)
holes = []
for k in range(NB):
    uc = BAY * (k + 0.5)
    holes.append((uc - 0.78, uc + 0.78, 36.7, 43.9, {"arch": True, "jamb": TC, "sill": TC}))
skin(mb, 0, LD, 36.25, 45.0, holes, d=0.6, m=TC, end_caps=(False, False))
emit("F_Drum_Arcade", mb, Matrix.Identity(4), "TOWER")
cols = MB(rmap)
for k in range(NB):
    uc = BAY * k
    cols.box(uc - 0.42, uc + 0.42, 0.0, 0.32, 36.25, 36.7, TC, "FTLR")        # base
    cols.box(uc - 0.45, uc + 0.45, 0.0, 0.36, 43.3, 43.75, TC, "FTDLR")       # capital
emit("F_Drum_ColumnBlocks", cols, Matrix.Identity(4), "DRUM_DETAIL", collide=False)
shafts = MB(mapf=lambda x, y, z: Vector((x, y, z)))
for k in range(NB):
    th = BAY * k / R0
    x, y = W(TCU + (R0 + 0.02) * math.cos(th), TCV + (R0 + 0.02) * math.sin(th))
    shafts.cyl(x, y, 0.3, 36.7, 43.3, TC, seg=8, r1=0.26)
emit("F_Drum_Shafts", shafts, Matrix.Identity(4), "DRUM_DETAIL", collide=False)
prism_ring("F_Drum_Architrave", circ(TCU, TCV, 4.95, 24), 44.55, 45.05, TC, "TOWER")
Z_DECK = 46.0                                   # lidar deck 45.95-46.05 (review); M_DrumCornice top (massing.py)
ring_band("F_Drum_CorniceLip", circ(TCU, TCV, 5.4, 24), circ(TCU, TCV, 5.25, 24), Z_DECK - 0.35, Z_DECK, TC, "TOWER")
# ornament band between the arch heads and the architrave (HABS, 2023 photo): rosette panels over the piers,
# plain panels over the arch crowns
orn = MB(rmap)
for k in range(NB):
    up_ = BAY * k
    orn.box(up_ - 0.36, up_ + 0.36, 0.0, 0.05, 43.8, 44.5, TC, "FTDLR")
    orn.face([(up_, 0.11, 43.93), (up_ + 0.22, 0.11, 44.15), (up_, 0.11, 44.37), (up_ - 0.22, 0.11, 44.15)],
             (0, 1, 0), TC)                                                            # rosette boss (front)
    for (a_, b_) in (((up_, 43.93), (up_ + 0.22, 44.15)), ((up_ + 0.22, 44.15), (up_, 44.37)),
                     ((up_, 44.37), (up_ - 0.22, 44.15)), ((up_ - 0.22, 44.15), (up_, 43.93))):
        mu_, mz_ = (a_[0] + b_[0]) / 2 - up_, (a_[1] + b_[1]) / 2 - 44.15
        orn.face([(a_[0], 0.05, a_[1]), (b_[0], 0.05, b_[1]), (b_[0], 0.11, b_[1]), (a_[0], 0.11, a_[1])],
                 (mu_, 0, mz_), TC)
    uc_ = BAY * (k + 0.5)
    orn.box(uc_ - 0.5, uc_ + 0.5, 0.0, 0.04, 44.02, 44.5, TC, "FTDLR")
emit("F_Drum_Ornament", orn, Matrix.Identity(4), "DRUM_DETAIL", collide=False)
# low balustrade band across the foot of each arch (HABS)
bal = MB(rmap)
for k in range(NB):
    uc_ = BAY * (k + 0.5)
    bal.box(uc_ - 0.78, uc_ + 0.78, -0.22, -0.1, 36.7, 37.35, TC, "FTDLR")
emit("F_Drum_Balustrade", bal, Matrix.Identity(4), "DRUM_DETAIL", collide=False)
ring_band("F_Drum_PlinthCap", circ(TCU, TCV, 5.45, 24), circ(TCU, TCV, 5.3, 24), 35.95, 36.3, TC, "TOWER")
prism_ring("F_Drum_PlinthBase", circ(TCU, TCV, 5.5, 24), 34.4, 34.75, TC, "TOWER")
rail = MB(mapf=lambda x, y, z: Vector((x, y, z)))
NR = 28
for k in range(NR):
    th = 2 * math.pi * k / NR
    x, y = W(TCU + 5.05 * math.cos(th), TCV + 5.05 * math.sin(th))
    rail.cyl(x, y, 0.035, Z_DECK, Z_DECK + 1.3, "MAT_DarkBronze", seg=4)          # lidar rail tops 47.1-47.35
P1 = [W(TCU + 5.05 * math.cos(2 * math.pi * k / NR), TCV + 5.05 * math.sin(2 * math.pi * k / NR)) for k in range(NR)]
for k in range(NR):
    a, b = P1[k], P1[(k + 1) % NR]
    for z in (Z_DECK + 1.24, Z_DECK + 0.74):
        rail.face([(a[0], a[1], z), (b[0], b[1], z), (b[0], b[1], z + 0.06), (a[0], a[1], z + 0.06)],
                  ((a[0] + b[0]) / 2 - W(TCU, TCV)[0], (a[1] + b[1]) / 2 - W(TCU, TCV)[1], 0), "MAT_DarkBronze")
emit("F_Drum_Rail", rail, Matrix.Identity(4), "DRUM_DETAIL", collide=False)
# crown: cream terra-cotta cylinder encasing the old flue, solid top (2023 Mall photo, W photo, lidar 62 returns at
# 48.9 inside r 1.5). M_Stack (massing.py) is the body r 2.55; a cap band r 2.75 at 48.5-48.9 rings it (no cap over
# the crown top), and a low dark flue grate stands 0.15 m proud of the top.
ring_band("F_Stack_Cap", circ(TCU, TCV, 2.75, 16), circ(TCU, TCV, 2.55, 16), 48.5, 48.9, TC, "DRUM_DETAIL", collide=False)
flue = MB(mapf=lambda x, y, z: Vector((x, y, z)))
cx_, cy_ = W(TCU, TCV)
flue.cyl(cx_, cy_, 1.1, 48.85, 49.05, "MAT_StackDark", seg=12)
F = [W(*p) for p in circ(TCU, TCV, 1.1, 12)]
flue.face([(p[0], p[1], 49.05) for p in F], (0, 0, 1), "MAT_Void")
emit("F_Stack_Flue", flue, Matrix.Identity(4), "DRUM_DETAIL", collide=False)

# ---------------- roofs: wing chimneys (lidar vents 1.5-2 m above the hips), terrace equipment
def hip_z(u, v, ridge, wing):
    """roof height of a hipped wing at G (u, v)."""
    k = (26.4 - 22.6) / ((WN[1] - WN[0]) / 2)
    dz_u = abs(u - (-40.35)) * k
    if v > ridge[0]:
        dv = v - ridge[0]
    elif v < ridge[1]:
        dv = ridge[1] - v
    else:
        dv = 0.0
    return 26.4 - max(dz_u, dv * k)


# Chimney0/1 (north wing) are slender light vent pipes in the W photo; Chimney2 a brick stack; the south-wing
# feature at u -43..-40, v -338..-333 is a long low vent housing, lidar max 27.26 (review: was verify's worst cell)
for i, (u0, u1, v0, v1, ridge) in enumerate((
        (-45.0, -43.0, -282.0, -280.0, (-281.15, -291.3)), (-45.0, -43.0, -289.0, -287.0, (-281.15, -291.3)),
        (-45.0, -43.0, -331.0, -329.0, (-330.3, -339.75)))):
    zr = max(hip_z(u, v, ridge, 0) for u in (u0, u1) for v in (v0, v1))
    lo = min(hip_z(u, v, ridge, 0) for u in (u0, u1) for v in (v0, v1))
    if i < 2:
        pipes = MB(mapf=lambda x, y, z: Vector((x, y, z)))
        cu_, cv_ = (u0 + u1) / 2, (v0 + v1) / 2
        for du_ in (-0.45, 0.45):
            px, py = W(cu_ + du_, cv_)
            pipes.cyl(px, py, 0.3, lo - 0.3, 26.85, "MAT_AHU", seg=8, caps=True)
            pipes.cyl(px, py, 0.38, 26.85, 26.95, "MAT_AHU", seg=8, caps=True)
        emit(f"F_Roof_Vent{i}", pipes, Matrix.Identity(4), "ROOFS", collide=False)
        continue
    prism_ring(f"F_Roof_Chimney{i}", [(u0 + 0.3, v0 + 0.3), (u1 - 0.3, v0 + 0.3), (u1 - 0.3, v1 - 0.3), (u0 + 0.3, v1 - 0.3)],
               lo - 0.3, zr + 1.5, BRICK, "ROOFS")
    prism_ring(f"F_Roof_ChimneyCap{i}", [(u0 + 0.15, v0 + 0.15), (u1 - 0.15, v0 + 0.15), (u1 - 0.15, v1 - 0.15), (u0 + 0.15, v1 - 0.15)],
               zr + 1.5, zr + 1.75, TC, "ROOFS")
VH = (-43.0, -40.0, -338.0, -333.0)
vlo = min(hip_z(u, v, (-330.3, -339.75), 0) for u in VH[:2] for v in VH[2:])
prism_ring("F_Roof_VentHousing", [(VH[0], VH[2]), (VH[1], VH[2]), (VH[1], VH[3]), (VH[0], VH[3])], vlo - 0.3, 27.0,
           "MAT_MetalRoof", "ROOFS")
prism_ring("F_Roof_TerraceAHU", [(0.5, -327.6), (7.5, -327.6), (7.5, -325.2), (0.5, -325.2)], BZ, 17.9, "MAT_AHU", "ROOFS")
# terrace paving = the band's own roof face in concrete (a separate paving slab 3 cm above it depth-fought)
o = bpy.data.objects.get("M_SouthBand")
if o is not None:
    if "MAT_Concrete" not in [m_.name for m_ in o.data.materials]:
        o.data.materials.append(bpy.data.materials["MAT_Concrete"])
    ci = [m_.name for m_ in o.data.materials].index("MAT_Concrete")
    for p_ in o.data.polygons:
        if p_.normal.z > 0.9:
            p_.material_index = ci
    o.data.update()

# ------------------------------------------------------------------ report + save
for o in bpy.data.collections[PFX + "MASSING"].objects:      # massing verts were inset / scaled above: re-project
    box_uv(o.data)
for c in bpy.data.collections:
    if c.name.startswith(PFX) and c.name.endswith("_DETAIL"):
        c["cm_collide"] = 0
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for cn in [PFX + "MASSING"] + sorted(COLLS):
    cobj = bpy.data.collections[cn]
    n = 0
    for o in cobj.objects:
        if o.type == "MESH" and not o.hide_render:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            me.calc_loop_triangles()
            n += len(me.loop_triangles)
            e.to_mesh_clear()
    per[cn] = (len(cobj.objects), n)
    tot += n
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("SIGNS", SIGNS)
bpy.ops.wm.save_mainfile()
