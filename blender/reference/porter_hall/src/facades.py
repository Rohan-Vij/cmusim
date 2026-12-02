"""Porter Hall PASS 2: facades + roofs. Re-runnable; run headless after massing.py:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/porter_hall.blend \
        --python blender/reference/porter_hall/src/facades.py

Rebuilds the child collections PORTER_HALL_FACADE_<SIDE>, PORTER_HALL_ROOFS and the *_DETAIL collections, and
saves the .blend. It first re-runs massing.py in-process (without saving) so the massing is always fresh, then
pushes the skinned wall faces of the massing in by the skin depth D, so openings get real reveals while the outer
wall plane stays on the lidar line (w = 0 is the massing line).

Frame: X east, Y north, Z = NAVD88 - 272. Plan numbers are in the campus grid G of massing.py (u along
TH = -15.0 deg, ESE along Frew St; v 90 deg further, NNE). Each wall is a local frame (u along the wall, w outward,
z up). Levels, bay counts and the imagery they come from: NOTES.md "Facades".

The mesh/skin/window helpers (MB, skin, Wall, win_module, window_row, cornice, ...) are the ones the
hamerschlag_hall lane wrote (same Hornbostel vocabulary); the Porter build is below "build".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/porter_hall/src"
TH = -15.0
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
D = 0.35                     # masonry reveal depth (skin thickness)
PARENT = "PORTER_HALL"
PFX = PARENT + "_"

# ---- rebuild the massing first (in-process, no save) so this script is idempotent
_g = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}
exec((SRC / "massing.py").read_text(encoding="utf-8"), _g)


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ DEM
_ref = json.load(open(ROOT / "blender/reference/porter_hall/ref.json"))
_dem = _ref["dem"]


def gz(x, y):
    i = int(round((x - _dem["x0"]) / _dem["cell"]))
    j = int(round((y - _dem["y0"]) / _dem["cell"]))
    i = min(max(i, 0), _dem["nx"] - 1)
    j = min(max(j, 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


def gzu(u, v):
    return gz(*W(u, v))


# ------------------------------------------------------------------ materials (names/colours shared with other heroes)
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


mat("MAT_CreamBrick", (0.80, 0.76, 0.66), 0.8)        # Porter's pale cream brick (Street View Nov 2024), as Hamerschlag
mat("MAT_Brick", (0.80, 0.70, 0.52), 0.85)            # buff brick of the Frew St stair base (darker than the walls)
mat("MAT_TerraCotta", (0.80, 0.75, 0.64), 0.8)        # cream terra-cotta / cast-stone trim, as Hamerschlag
mat("MAT_MetalRoof", (0.60, 0.61, 0.58), 0.6, 0.2)    # light grey standing-seam roofs (Google 3D), as Hamerschlag
mat("MAT_CopperPatina", (0.36, 0.52, 0.45), 0.5, 0.4) # green copper eave fascia / gutters / leaders
mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)
mat("MAT_SkylightGlass", (0.78, 0.82, 0.85), 0.1, 0.2, cull=False)   # terrace skylight pyramids
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)  # dark green sash and doors (Street View)
mat("MAT_DarkBronze", (0.12, 0.10, 0.08), 0.5, 0.4)   # rails, lanterns, grilles, 1960s window grid
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.85)         # steps, landing, terrace paving
mat("MAT_AHU", (0.70, 0.71, 0.70), 0.45, 0.4)         # rooftop equipment
mat("MAT_SignDark", (0.20, 0.21, 0.22), 0.5)          # CMU wayfinding sign panel
BRICK, TC, CREAM, COPPER = "MAT_CreamBrick", "MAT_TerraCotta", "MAT_CreamBrick", "MAT_CopperPatina"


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
FI = 0.02   # window frames stand this far clear of the reveal jambs (no near-coplanar jamb faces)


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
        strip_v(mb, FI, Wd - FI, H - fw, H, wf, wb, F_)
    # frames stand FI clear of the reveal jambs (review defect 8: frame sides were 4-28 mm off the jambs)
    strip_v(mb, FI, fw, 0, H, wf, wb, F_)
    strip_v(mb, Wd - fw, Wd - FI, 0, H, wf, wb, F_)
    strip_v(mb, FI, Wd - FI, 0, fw, wf, wb, F_)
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


def sloped_slab(mb, ua, ub, za, zb, th, w0, w1, m):
    """Prism between w0..w1 whose top runs from (ua, za) to (ub, zb), th thick (cheek walls, raking cornices)."""
    s = 1 if ub > ua else -1
    mb.face([(ua, w1, za - th), (ub, w1, zb - th), (ub, w1, zb), (ua, w1, za)], (0, 1, 0), m)
    mb.face([(ua, w0, za - th), (ub, w0, zb - th), (ub, w0, zb), (ua, w0, za)], (0, -1, 0), m)
    nz = abs(ub - ua)
    mb.face([(ua, w0, za), (ub, w0, zb), (ub, w1, zb), (ua, w1, za)], (-(zb - za) * s, 0, nz), m)
    mb.face([(ua, w0, za - th), (ub, w0, zb - th), (ub, w1, zb - th), (ua, w1, za - th)], ((zb - za) * s, 0, -nz), m)
    mb.face([(ua, w0, za - th), (ua, w1, za - th), (ua, w1, za), (ua, w0, za)], (-s, 0, 0), m)
    mb.face([(ub, w0, zb - th), (ub, w1, zb - th), (ub, w1, zb), (ub, w0, zb)], (s, 0, 0), m)


def eave(w, ua, ub, ze, ret=(False, True), depth=0.7, key=False, fz=0.37):
    """Hornbostel bracketed eave (Street View): frieze band, modillion brackets, corona/soffit and the green copper
    fascia-gutter at the roof edge. ret extends the corona at that end (corners: each face extends at its end).
    key=True deepens the frieze band to fz and puts the Greek-key relief on it (Street View, Frew St faces)."""
    t = w.trim
    e0 = -depth if ret[0] else 0.0
    e1 = depth if ret[1] else 0.0
    t.box(ua, ub, 0, 0.06, ze - 0.78 - fz, ze - 0.78, TC, "FTDLR")                         # frieze band
    if key:
        key_frieze(w, ua + 0.05, ub - 0.05, ze - 0.78 - fz + 0.04, ze - 0.82, 0.06, f"F_{w.name}_Key")
    t.box(ua + e0, ub + e1, 0, depth - 0.1, ze - 0.34, ze - 0.12, TC, "FTDLR")             # corona / soffit
    t.box(ua + e0, ub + e1, depth - 0.1, depth + 0.04, ze - 0.36, ze + 0.1, COPPER, "FTDLR")  # copper fascia
    br = MB()
    n = max(1, int(round((ub - ua - 0.4) / 1.15)))
    for k in range(n + 1):
        u = ua + 0.2 + (ub - ua - 0.4) * k / n
        br.box(u - 0.09, u + 0.09, 0, depth - 0.2, ze - 0.72, ze - 0.34, TC, "FDLR")
    emit(f"F_{w.name}_Brackets", br, w.M, "EAVE_DETAIL", collide=False)


def courses(w, ua, ub, sill=True, belt=True):
    if sill:
        w.trim.box(ua, ub, 0, 0.08, 14.2, 14.45, TC, "FTDLR")      # sill course under the main storey
    if belt:
        w.trim.box(ua, ub, 0, 0.10, 17.75, 18.1, TC, "FTDLR")      # sill course of the arched storey


# storey rows (level floors through the building; Street View Nov 2024, scaled from the 24.45 eave and the grade)
ARCH = (18.3, 3.3)                 # arched top storey of the wings: sill, rectangle height (crown = + width/2)
ROWS = [(14.6, 2.9, 2.4, 3, 3),    # main storey (Frew St level): sill, height, width, cols, rows
        (11.2, 2.0, 2.0, 2, 2),    # basement, where the grade falls toward the hollow
        (8.9, 1.6, 2.0, 2, 2)]     # sub-basement on the hollow side


SILL_CLEAR = 0.72      # glass sill >= grade + 0.72 (the terra-cotta nose, 0.12 lower, stays >= grade + 0.6)


def sill_groups(w, us, s, h, wd, min_h=1.4):
    """Windows of one row that the old rule kept (grade + 0.45 < sill), grouped by sill: a window whose sill would
    sit closer than SILL_CLEAR to the grade under it is raised (and shortened), or dropped when less than min_h of
    it would be left (review defect 9). Returns [(sill, height, [us])]."""
    out = {}
    for u in us:
        if w.grade_at(u) + 0.45 >= s:
            continue
        g = max(w.grade_at(u - wd / 2), w.grade_at(u), w.grade_at(u + wd / 2))
        need = g + SILL_CLEAR
        if need <= s:
            out.setdefault(s, []).append(u)
        elif s + h - need >= min_h:
            out.setdefault(math.ceil(need * 10) / 10, []).append(u)
    return [(ns, s + h - ns, sorted(v)) for ns, v in sorted(out.items())]


def fit_row(w, key, tag, us, wd, s, h, c, r, holes, **kw):
    for j, (ns, nh, ur) in enumerate(sill_groups(w, us, s, h, wd)):
        window_row(w, key, tag if ns == s else f"{tag}h{j}", ur, wd, ns, nh, c, r, holes=holes, **kw)


def wing_rows(w, key, tag, us, holes, arch_w=2.4, floor=None, rows=ROWS, arch=True):
    """Arched top-storey windows plus every rectangular row whose sill clears the local grade (or `floor`)."""
    if arch:
        window_row(w, key, tag + "A", us, arch_w, ARCH[0], ARCH[1], 3, 3, arch=True, holes=holes)
    for k, (s, h, wd, c, r) in enumerate(rows):
        if floor is not None:
            ur = [u for u in us if floor + 0.45 < s]
            if ur:
                window_row(w, key, f"{tag}R{k}", ur, wd, s, h, c, r, holes=holes)
        else:
            fit_row(w, key, f"{tag}R{k}", us, wd, s, h, c, r, holes)


def key_frieze(w, ua, ub, z0, z1, w0, name, t=None):
    """Greek-key (running key) relief standing proud of a frieze band face at w0, between z0 and z1 (review
    defects 1 and 7). 5 x 5 cell tile: continuous base and top lines, a hook spiralling in from the left."""
    mb = MB()
    hk = z1 - z0
    cz = hk / 5
    n = max(1, int(round((ub - ua) / hk)))
    p = (ub - ua) / n
    cu = p / 5
    d1 = w0 + 0.04
    # The strokes overlap instead of sharing vertices, so each stays its own thin stick: the collider kit drops
    # sticks hugging the band as relief, where a welded tile would count as a panel and collide.
    mb.box(ua, ub, w0, d1, z0, z0 + cz, TC, "FTDLR")                         # base line
    for i in range(n):
        u = ua + i * p
        mb.box(u, u + cu, w0, d1, z0 + 0.5 * cz, z1, TC, "FTLR")               # left upright to the top
        mb.box(u + 0.5 * cu, u + 4 * cu, w0, d1, z1 - cz, z1, TC, "FTDR")      # top arm
        mb.box(u + 3 * cu, u + 4 * cu, w0, d1, z0 + 2 * cz, z1 - 0.5 * cz, TC, "FDLR")  # hook down
        mb.box(u + 2 * cu, u + 3.5 * cu, w0, d1, z0 + 2 * cz, z0 + 3 * cz, TC, "FTDL")  # hook in
    emit(name, mb, w.M, "FRIEZE_DETAIL", collide=False)


def leaders(w, us, ze, name):
    """Green copper downspouts (r 0.08) from the eave fascia down to the grade, 0.14 off the wall face."""
    mb = MB()
    for u in us:
        mb.cyl(u, 0.14, 0.08, w.grade_at(u) - 0.15, ze - 0.36, COPPER, seg=8)
    emit(name, mb, w.M, "EAVE_DETAIL", collide=False)


def remap_massing():
    """Imagery: the walls are pale cream brick and the pitched roofs light grey standing-seam metal (not tile)."""
    rep = {"MAT_Brick": "MAT_CreamBrick", "MAT_RoofTile": "MAT_MetalRoof"}
    for o in bpy.data.collections[PFX + "MASSING"].objects:
        for i, m in enumerate(o.data.materials):
            if m is not None and m.name in rep:
                o.data.materials[i] = bpy.data.materials[rep[m.name]]
    m = bpy.data.materials.get("MAT_RoofTile")
    if m is not None and m.users == 0:
        bpy.data.materials.remove(m)


# ------------------------------------------------------------------ plan (from massing.py)
WW = (-18.45, 23.1, -397.4, -380.1)       # M_WingW
WE = (46.0, 67.1, -397.5, -380.5)         # M_WingE
WN = (26.6, 43.3, -356.0, -334.6)         # M_WingN
SP = (25.2, 43.5, -396.7, -356.0)         # M_Spine
PV = (4.2, 22.0, -373.15, -355.3)         # M_Pavilion
EF = (43.0, 65.5, -375.6, -354.5)         # M_EastFlat
LK = (-17.4, 14.0, -379.9, -372.6)        # M_LinkN
TN = (5.7, 20.8, -356.0, -334.6)          # M_TerraceN
GWS = (23.0, 25.4, -396.7, -380.1)        # M_GutterWS
GWS_F = (23.0, 25.2, -396.7, -380.1)      # its Frew St face, up to the spine's front (same plane)
GSE = (43.3, 46.1, -397.0, -380.4)        # M_GutterSE
Z_EW, Z_EE, Z_SP, Z_PV = 24.45, 24.4, 27.56, 29.9


def grow(r, side, d=D):
    u0, u1, v0, v1 = r
    return {"N": (u0, u1, v0, v1 + d), "S": (u0, u1, v0 - d, v1), "E": (u0, u1 + d, v0, v1),
            "W": (u0 - d, u1, v0, v1)}[side]


# ================================================================== build
clear_colls()
remap_massing()
inset("M_WingW", WW, "SW")
inset("M_WingE", WE, "SE")
inset("M_WingN", WN, "NEW")
inset("M_Spine", SP, "S")
inset("M_Pavilion", PV, "N")
inset("M_EastFlat", EF, "N")
inset("M_LinkN", LK, "W")
inset("M_GutterWS", GWS, "S")
inset("M_GutterSE", GSE, "S")
SIGNS = []

# ---------------- west wing, Frew St face: 11 bays, round-arched top storey over the main storey (Street View)
w = Wall("WingWS", WW, "S")
holes = []
us = bays(0.9, w.L - 0.9, 11)
wing_rows(w, "FACADE_SOUTH", "S", us, holes, rows=ROWS[:1])     # Street View: no basement row on Frew St
skin(w.mb, 0, w.L, w.zbot, Z_EW, holes)
courses(w, 0, w.L)
eave(w, 0, w.L, Z_EW, ret=(False, True), key=True, fz=0.57)
leaders(w, [0.9 + 3.6 * 4, 0.9 + 3.6 * 7, w.L - 0.3], Z_EW, "F_WingWS_Leaders")   # between bay groups + corner
finish(w, "FACADE_SOUTH")

# hollow (west) end: 4 bays, the full stack of storeys down to the hollow grade (behind Scaife Hall, 2 m away)
w = Wall("WingWW", WW, "W")
holes = []
us = bays(0.6, w.L - 0.6, 4)
wing_rows(w, "FACADE_WEST", "W", us, holes)
skin(w.mb, 0, w.L - D, w.zbot, Z_EW, holes, end_caps=(True, False))
courses(w, 0, w.L - D)
eave(w, 0, w.L, Z_EW, ret=(True, True))
finish(w, "FACADE_WEST")

# north link strip, hollow face (1 m behind the wing), flat roof 25.5
w = Wall("LinkW", LK, "W")
holes = []
us = bays(0.6, w.L - 0.6, 2)
LROWS = [(21.9, 2.2, 2.0, 2, 2), (18.3, 3.0, 2.0, 3, 3)] + ROWS
wing_rows(w, "FACADE_WEST", "L", us, holes, rows=LROWS, arch=False)
skin(w.mb, 0, w.L, w.zbot, 25.5, holes)
courses(w, 0, w.L)
w.trim.box(-0.05, w.L + 0.05, 0, 0.18, 25.2, 25.6, TC, "FTDLR")              # coping / cornice
finish(w, "FACADE_WEST")

# ---------------- east wing, Frew St face: 4 big arched windows centred (Street View), main storey where the
# grade allows; the grade rises toward Baker, so its lower wall is mostly blank
w = Wall("WingES", WE, "S")
holes = []
c = w.L / 2
us = [c + (k - 1.5) * 4.3 for k in range(4)]
wing_rows(w, "FACADE_SOUTH", "S", us, holes, arch_w=2.8)
skin(w.mb, 0, w.L, w.zbot, Z_EE, holes)
courses(w, 0, w.L)
eave(w, 0, w.L, Z_EE, ret=(True, True), key=True, fz=0.57)
leaders(w, [0.6, w.L - 0.6], Z_EE, "F_WingES_Leaders")
finish(w, "FACADE_SOUTH")

w = Wall("WingEE", WE, "E")
holes = []
us = bays(0.8, w.L - 0.8, 4)
wing_rows(w, "FACADE_EAST", "E", us, holes)
skin(w.mb, D, w.L, w.zbot, Z_EE, holes, end_caps=(False, True))
courses(w, D, w.L)
eave(w, 0, w.L, Z_EE, ret=(False, True))
finish(w, "FACADE_EAST")

# ---------------- recessed links between the wings and the spine (one bay each, own copper eave)
for nm, R, ze in (("GutWS", GWS_F, 23.0), ("GutSE", GSE, 23.85)):
    w = Wall(nm, R, "S")
    holes = []
    us = [w.L / 2]
    wing_rows(w, "FACADE_SOUTH", "S", us, holes, rows=[(14.6, 2.9, 1.4, 2, 3)], arch=False)
    window_row(w, "FACADE_SOUTH", "U", us, 1.4, 18.3, 3.0, 2, 3, holes=holes)
    skin(w.mb, 0, w.L, w.zbot, ze, holes, end_caps=(False, False))
    courses(w, 0, w.L)
    eave(w, 0, w.L, ze, ret=(False, False), depth=0.5, key=True, fz=0.57)
    finish(w, "FACADE_SOUTH")

# ---------------- the spine's Frew St front: 3 bays, main door on a landing reached by two flights that rise toward
# the centre along the wall, the lower (ground) door in an arch under the landing (Street View, Nov 2024)
w = Wall("SpineS", SP, "S")
L = w.L
c = L / 2
gc = round(w.grade_at(c), 2)
LAND = round(gc + 3.2, 2)                      # lidar: parapet tops 17.4-17.5 at v -398.5
holes = [(c - 1.0, c + 1.0, LAND, LAND + 3.4, {})]                               # main door
SIDE = (c - 4.6, c + 4.6)
# review defect 1 (Street View on axis): two rows above the landing, then the Greek-key frieze under the cornice.
# Middle row = L1 (3-light with transom); top row 21.8-24.3 (3-light, no transom); frieze band 25.0-26.4.
window_row(w, "FACADE_SOUTH", "L1", SIDE, 2.7, LAND + 0.5, 3.0, 3, 3, holes=holes)
window_row(w, "FACADE_SOUTH", "L2", SIDE, 2.7, 21.8, 2.5, 3, 2, holes=holes)
window_row(w, "FACADE_SOUTH", "C2", [c], 1.6, 21.8, 2.5, 2, 2, holes=holes)
skin(w.mb, 0, L, w.zbot, Z_SP, holes)
t = w.trim
t.box(0, L, 0, 0.08, w.zbot, gc + 0.9, TC, "FTLR")                              # base
t.box(0, L, 0, 0.10, LAND + 3.85, LAND + 4.15, TC, "FTDLR")                       # belt under the top row
t.box(c - 1.5, c - 1.0, 0, 0.2, LAND, LAND + 3.6, TC, "FTLR")                    # carved door surround
t.box(c + 1.0, c + 1.5, 0, 0.2, LAND, LAND + 3.6, TC, "FTLR")
t.box(c - 1.7, c + 1.7, 0, 0.32, LAND + 3.6, LAND + 4.15, TC, "FTDLR")           # door hood
eave(w, 0, L, Z_SP, ret=(True, True))
finish(w, "FACADE_SOUTH")
fr = MB()                                                                        # frieze band + cartouche (no collision)
fr.box(0, L, 0, 0.05, 25.0, 26.4, TC, "FTDLR")
cz0 = LAND + 4.15                                                                 # cartouche on the hood, under C2
fr.box(c - 0.5, c + 0.5, 0, 0.2, cz0, cz0 + 0.8, TC, "FTLR")
fr.box(c - 0.34, c + 0.34, 0.2, 0.26, cz0 + 0.14, cz0 + 0.66, TC, "FTDLR")
emit("F_SpineS_Frieze", fr, w.M, "ENTRANCE_DETAIL", collide=False)
key_frieze(w, 0.15, L - 0.15, 25.15, 26.25, 0.05, "F_SpineS_Key")
leaders(w, [L - 0.35], Z_SP, "F_SpineS_Leaders")
place("F_SpineS_Door", win_module(2.0, 2.3, 2, 3, frame="MAT_WindowFrameGreen", sill=False), w.M,
      c - 1.0, 0, LAND, "FACADE_SOUTH")
place("F_SpineS_Grille", win_module(2.0, 1.0, 8, 2, frame="MAT_DarkBronze", sill=False), w.M,
      c - 1.0, 0, LAND + 2.35, "FACADE_SOUTH")                                   # wrought-iron transom grille
lan = MB()
for uu in (c - 2.05, c + 2.05):                                                  # bracket lanterns by the door
    lan.box(uu - 0.04, uu + 0.04, 0, 0.35, LAND + 2.7, LAND + 2.78, "MAT_DarkBronze", "FTDLR")
    lan.box(uu - 0.14, uu + 0.14, 0.2, 0.48, LAND + 2.2, LAND + 2.75, "MAT_DarkBronze", "FTDLR")
emit("F_SpineS_Lanterns", lan, w.M, "ENTRANCE_DETAIL", collide=False)

# landing + flights + cheek walls (buff brick, cream coping), lower door in an arch under the landing
PD, FW, RUN = 2.2, 1.7, 5.7                    # lidar: the stair stands ~2 m proud (ground at v -399.5)
por = MB(mapf=lambda u, ww, z: V(u, ww + PD, z))          # front face of the landing is this frame's w = 0
LD = (c - 1.1, c + 1.1, gc + 0.02, gc + 2.95, {"arch": True, "jamb": "MAT_Brick", "sill": "MAT_Concrete"})
skin(por, c - 2.6, c + 2.6, w.zbot, LAND + 0.9, [LD], m="MAT_Brick", top_cap=TC)
stair = MB()
stair.box(c - 2.6, c + 2.6, 0, PD - D, w.zbot, LAND, "MAT_Concrete", "TLR")      # landing deck + sides
for s in (-1, 1):
    uo = c + s * (2.6 + RUN)
    go = round(w.grade_at(uo), 2)
    n = max(2, int(round((LAND - go) / 0.17)))
    r = (LAND - go) / n
    tr = RUN / n
    for k in range(n):
        a, b = sorted((c + s * 2.6, c + s * (2.6 + RUN - k * tr)))
        stair.box(a, b, 0, FW, w.zbot if k == 0 else go + k * r, go + (k + 1) * r, "MAT_Concrete", "FTLR")
    ua, ub = (uo, c + s * 2.6)
    sloped_slab(stair, ua, ub, go + 0.9, LAND + 0.9, (LAND + 0.9) - w.zbot, FW, FW + 0.35, "MAT_Brick")
    sloped_slab(stair, ua, ub, go + 1.05, LAND + 1.05, 0.15, FW - 0.05, FW + 0.42, TC)
    a, b = sorted((c + s * 2.6, c + s * 2.25))
    stair.box(a, b, FW + 0.35, PD - D, LAND, LAND + 0.9, "MAT_Brick", "TLR")     # landing parapet returns
    # review defect 4: broad low cheek block at the flight foot (buff brick, cream coping), 1 m past the foot,
    # beside the bottom treads on the street side. Collidable (people walk into it). Under 1.2 m, so it stays
    # out of verify's 2 m model-coverage test.
    a, b = sorted((uo + s * 1.0, uo - s * 1.5))
    gb = max(w.grade_at(a), w.grade_at(b), go)
    stair.box(a, b, FW + 0.05, FW + 1.45, w.zbot, gb + 1.0, "MAT_Brick", "FBLR")
    stair.box(a - 0.05, b + 0.05, FW + 0.05, FW + 1.5, gb + 1.0, gb + 1.12, TC, "FTDLR")
lamp = MB()                                         # review defect 4: lamp standards on the cheek-wall ends
for s in (-1, 1):
    uu, ww, zb = c + s * 2.43, FW + 0.2, LAND + 0.9
    lamp.box(uu - 0.14, uu + 0.14, ww - 0.14, ww + 0.14, zb, zb + 0.3, "MAT_DarkBronze", "FTLR")
    lamp.box(uu - 0.06, uu + 0.06, ww - 0.06, ww + 0.06, zb + 0.3, zb + 1.35, "MAT_DarkBronze", "FBLR")
    lamp.box(uu - 0.16, uu + 0.16, ww - 0.16, ww + 0.16, zb + 1.35, zb + 1.75, "MAT_DarkBronze", "FBDLR")
    lamp.box(uu - 0.21, uu + 0.21, ww - 0.21, ww + 0.21, zb + 1.75, zb + 1.83, "MAT_DarkBronze", "FBTDLR")
emit("F_SpineS_Lamps", lamp, w.M, "ENTRANCE_DETAIL", collide=False)
emit("F_SpineS_Porch", por, w.M, "FACADE_SOUTH")
emit("F_SpineS_Stair", stair, w.M, "FACADE_SOUTH")
place("F_SpineS_LowerDoor", win_module(2.2, 1.83, 2, 2, arch=True, frame="MAT_WindowFrameGreen", sill=False),
      w.M, c - 1.1, PD - D, gc + 0.02, "FACADE_SOUTH")
sg = MB(mapf=lambda u, ww, z: V(u, ww + PD, z))
sg.box(c + 1.4, c + 2.4, 0, 0.04, gc + 1.15, gc + 1.7, "MAT_SignDark", "FTDLR")
ob = emit("SIGN_1", sg, w.M, "FACADE_SOUTH", collide=False)
ob["text"] = "Porter Hall\n^4815 Frew St."
SIGNS.append((ob.name, ob["text"]))

# spine side bands above the gutters / wing roofs (frames grown out by D: the skin sits on the massing line's
# outside), one clerestory row looking over the wing roofs
w = Wall("SpineW", grow(SP, "W"), "W")
holes = []
a0, a1 = w.urange(-372.4, -396.7)
us = bays(a0 + 1.2, a1 - 1.2, 6)
window_row(w, "FACADE_WEST", "C", us, 1.6, 24.75, 1.75, 2, 2, holes=holes)
skin(w.mb, a0, a1, 23.0, Z_SP, holes)
eave(w, a0, a1, Z_SP, ret=(False, False))
finish(w, "FACADE_WEST")

w = Wall("SpineE", grow(SP, "E"), "E")
holes = []
a0, a1 = w.urange(-396.7, -372.5)
b1 = w.u(-381.0)
us = bays(a0 + 1.2, b1, 4)
window_row(w, "FACADE_EAST", "C", us, 1.6, 24.75, 1.75, 2, 2, holes=holes)
skin(w.mb, a0, a1, 23.85, Z_SP, holes)
eave(w, a0, a1, Z_SP, ret=(False, False))
finish(w, "FACADE_EAST")

# spine north gable over the north wing roof: pediment base, raking cornices, lunette in the tympanum (Google 3D)
w = Wall("SpineN", grow(SP, "N"), "N")
L = w.L
c = w.u(34.35)
skin(w.mb, 0, L, 24.45, Z_SP, [])
t = w.trim
t.box(-0.4, L + 0.4, 0, 0.45, Z_SP - 0.4, Z_SP, TC, "FTDLR")
for ua, ub in ((-0.4, c), (L + 0.4, c)):
    za = Z_SP - 0.17
    zb = 31.45 + 0.35
    sloped_slab(t, ua, ub, za + 0.25, zb, 0.5, -D, 0.45, TC)
finish(w, "FACADE_NORTH")
place("F_SpineN_Lunette", win_module(3.2, 0.3, 4, 1, arch=True, sill=False), w.M, c - 1.6, 0.25, 27.65,
      "FACADE_NORTH")

# ---------------- north wing (toward Hamerschlag): north end with 3 arches and the Mall-court door, side faces
w = Wall("WingNN", WN, "N")
holes = []
c = w.L / 2
gN = round(w.grade_at(c), 2)
window_row(w, "FACADE_NORTH", "A", [c - 4.6, c, c + 4.6], 2.6, ARCH[0], ARCH[1], 3, 3, arch=True, holes=holes)
window_row(w, "FACADE_NORTH", "R", [c - 4.6, c + 4.6], 2.2, max(gN + 0.6, 15.3), 2.2, 3, 2, holes=holes)
holes.append((c - 1.0, c + 1.0, gN + 0.05, gN + 3.0, {}))
skin(w.mb, 0, w.L, w.zbot, Z_EW, holes)
courses(w, 0, w.L, sill=False)
w.trim.box(0, w.L, 0, 0.07, w.zbot, gN + 0.45, TC, "FTLR")
w.trim.box(c - 1.35, c + 1.35, 0, 0.25, gN + 3.0, gN + 3.4, TC, "FTDLR")          # door head
eave(w, 0, w.L, Z_EW, ret=(False, True))
finish(w, "FACADE_NORTH")
place("F_WingNN_Door", win_module(2.0, 2.2, 2, 2, frame="MAT_WindowFrameGreen", sill=False), w.M,
      c - 1.0, 0, gN + 0.05, "FACADE_NORTH")
place("F_WingNN_Transom", win_module(2.0, 0.6, 3, 1, frame="MAT_WindowFrameGreen", sill=False), w.M,
      c - 1.0, 0, gN + 2.35, "FACADE_NORTH")

w = Wall("WingNE", WN, "E")
holes = []
us = bays(0.8, w.L - 0.8, 5)
wing_rows(w, "FACADE_EAST", "E", us, holes)
skin(w.mb, 0, w.L - D, w.zbot, Z_EW, holes, end_caps=(False, True))
courses(w, 0, w.L - D)
eave(w, 0, w.L, Z_EW, ret=(False, True))
finish(w, "FACADE_EAST")

w = Wall("WingNW", WN, "W")
holes = []
us = bays(D + 0.8, w.L - 0.8, 5)
wing_rows(w, "FACADE_NORTH", "W", us, holes, floor=14.7, rows=[(15.3, 2.2, 2.2, 3, 2)])
skin(w.mb, D, w.L, 14.7, Z_EW, holes, end_caps=(True, False))
courses(w, D, w.L, sill=False)
eave(w, 0, w.L, Z_EW, ret=(False, False))
finish(w, "FACADE_NORTH")

# ---------------- pavilion (pyramid roof): north face over the roof terrace with three two-storey windows
w = Wall("PavN", PV, "N")
holes = []
c = w.L / 2
us = [c - 5.2, c, c + 5.2]
tall_bays(w, "FACADE_NORTH", "T", us, 2.4, 19.2, 23.0, 23.7, 27.8, holes)
window_row(w, "FACADE_NORTH", "R", us, 2.0, 15.8, 2.4, 3, 2, holes=holes)
skin(w.mb, 0, w.L, 14.7, Z_PV, holes)
w.trim.box(0, w.L, 0, 0.10, 18.55, 18.9, TC, "FTDLR")
for uu in (c - 2.6, c + 2.6):                                                    # pilasters between the bays
    w.trim.box(uu - 0.45, uu + 0.45, 0, 0.12, 18.9, 28.4, TC, "FTLR")
eave(w, 0, w.L, Z_PV, ret=(False, True))
finish(w, "FACADE_NORTH")

w = Wall("PavS", grow(PV, "S"), "S")
holes = []
b0 = w.u(14.0)
window_row(w, "FACADE_SOUTH", "R1", [b0 + 2.0, b0 + 6.0], 2.0, 22.3, 2.4, 3, 2, holes=holes)
window_row(w, "FACADE_SOUTH", "R2", [b0 + 2.0, b0 + 6.0], 2.0, 25.7, 2.6, 3, 2, holes=holes)
skin(w.mb, b0, w.L, 21.45, Z_PV, holes, end_caps=(False, True))
skin(w.mb, 0, b0, 27.2, Z_PV, [], end_caps=(True, False))
eave(w, 0, w.L, Z_PV, ret=(False, True))
finish(w, "FACADE_SOUTH")

w = Wall("PavW", grow(PV, "W"), "W")
skin(w.mb, 0, w.L, 26.6, Z_PV, [])                    # ANSYS Hall (2017, not modelled) is built against the lower part
eave(w, 0, w.L, Z_PV, ret=(False, True))
finish(w, "FACADE_WEST")
w = Wall("PavE", grow(PV, "E"), "E")
eave(w, 0, w.L, Z_PV, ret=(False, True))
finish(w, "FACADE_EAST")

# ---------------- flat range to Baker: north face over the service yard, a regular grid of dark-framed windows
w = Wall("EastFlatN", EF, "N")
holes = []
us = bays(1.0, w.L - 1.0, 8)
for k, s in enumerate((14.4, 18.3, 22.1)):
    fit_row(w, "FACADE_NORTH", f"G{k}", us, 2.0, s, 3.0, 2, 2, holes, frame="MAT_DarkBronze")
skin(w.mb, 0, w.L - 0.3, w.zbot, 26.25, holes)
w.trim.box(-0.05, w.L - 0.3, 0, 0.15, 25.95, 26.35, TC, "FTDLR")
finish(w, "FACADE_NORTH")

# ---------------- east light court (review defect 3, Google S/SE obliques): the flat range's court face is a
# dark-bronze gridded window wall like its north face; the east wing's court face has plain windows. The court is
# not walkable, so none of this collides (collider headroom). Frames grown out by D: the massing stays on the lidar.
w = Wall("EastFlatS", grow(EF, "S"), "S")
holes = []
a0, a1 = w.urange(46.0, 65.5)
us = bays(a0 + 0.6, a1 - 0.6, 8)
window_row(w, "FACADE_COURT", "G1", us, 2.0, 18.6, 3.0, 2, 2, holes=holes, frame="MAT_DarkBronze")
window_row(w, "FACADE_COURT", "G2", us, 2.0, 22.0, 3.1, 2, 2, holes=holes, frame="MAT_DarkBronze")
skin(w.mb, a0, a1, 18.2, 26.25, holes)
w.mb.rect_z(w.u(55.5), a1, -D, 0, 18.2, -1, CREAM)            # soffit where no court roof sits under the skin
w.trim.box(a0 - 0.05, a1, 0, 0.15, 25.95, 26.35, TC, "FTDLR")   # coping strip
emit(f"F_{w.name}_Skin", w.mb, w.M, "FACADE_COURT", collide=False)
emit(f"F_{w.name}_Trim", w.trim, w.M, "FACADE_COURT", collide=False)

w = Wall("WingEN", grow(WE, "N"), "N")
holes = []
a0, a1 = w.urange(57.3, 46.0)                                 # east of 57.3 the sloped court roof M_CourtE2
window_row(w, "FACADE_COURT", "R", bays(a0 + 0.5, a1 - 0.5, 4), 2.0, 18.3, 2.6, 2, 3, holes=holes)
skin(w.mb, a0, a1, 17.75, Z_EE, holes)
w.mb.rect_z(a0, a1, -D, 0, 17.75, -1, CREAM)
w.trim.box(a0, a1, 0, 0.10, 17.75, 18.1, TC, "FTDLR")          # belt, as on the other wing faces
eave(w, a0, a1, Z_EE, ret=(False, False), depth=0.5)
emit(f"F_{w.name}_Skin", w.mb, w.M, "FACADE_COURT", collide=False)
emit(f"F_{w.name}_Trim", w.trim, w.M, "FACADE_COURT", collide=False)

# ---------------- roof terrace north of the pavilion: areaway wall with two rows, parapet, six skylight pyramids
w = Wall("TerraceN", grow(TN, "N"), "N")
holes = []
a0, a1 = w.urange(16.0, 7.6)
us = bays(a0 + 0.4, a1 - 0.4, 3)
fit_row(w, "FACADE_NORTH", "R1", us, 1.8, 9.3, 2.2, 2, 2, holes)
fit_row(w, "FACADE_NORTH", "R2", us, 1.8, 12.0, 2.2, 2, 2, holes)
skin(w.mb, a0, a1, w.zbot, 15.2, holes)
w.trim.box(a0, a1, -0.45, 0, 15.2, 16.05, CREAM, "FBTLR")
w.trim.box(a0 - 0.05, a1 + 0.05, -0.5, 0.06, 16.05, 16.2, TC, "FTDLR")
finish(w, "FACADE_NORTH")
sky = MB(mapf=lambda x, y, z: Vector((x, y, z)))
for su in (9.0, 13.25, 17.5):
    for sv in (-350.0, -342.0):
        P = [W(su + du, sv + dv) for du, dv in ((-0.9, -0.9), (0.9, -0.9), (0.9, 0.9), (-0.9, 0.9))]
        cx_, cy_ = W(su, sv)
        for i in range(4):
            a, b = P[i], P[(i + 1) % 4]
            mx, my = (a[0] + b[0]) / 2 - cx_, (a[1] + b[1]) / 2 - cy_
            sky.face([(a[0], a[1], 15.2), (b[0], b[1], 15.2), (b[0], b[1], 15.6), (a[0], a[1], 15.6)], (mx, my, 0), TC)
            sky.face([(a[0], a[1], 15.6), (b[0], b[1], 15.6), (cx_, cy_, 16.45)], (mx, my, 0.9), "MAT_SkylightGlass")
emit("F_Terrace_Skylights", sky, Matrix.Identity(4), "ROOFS")

# ---------------- roofs: cap on the raised stack at the spine's north gable
prism_ring("F_Roof_ChimneyCap", [(31.65, -358.35), (37.75, -358.35), (37.75, -356.85), (31.65, -356.85)],
           31.85, 32.05, TC, "ROOFS")

# ------------------------------------------------------------------ report + save
for o in bpy.data.collections[PFX + "MASSING"].objects:      # massing verts were inset above: re-project UVs
    box_uv(o.data)
for c_ in bpy.data.collections:
    if c_.name.startswith(PFX) and c_.name.endswith("_DETAIL"):
        c_["cm_collide"] = 0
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
print("LANDING", LAND)
bpy.ops.wm.save_mainfile()
