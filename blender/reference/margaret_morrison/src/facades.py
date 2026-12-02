"""Margaret Morrison Carnegie Hall PASS 2: facades + roofs. Re-runnable; run headless after massing.py:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/margaret_morrison.blend \
        --python blender/reference/margaret_morrison/src/facades.py

Rebuilds the child collections MARGARET_MORRISON_FACADE_<SIDE>, _ROOFS and the *_DETAIL collections and saves the
.blend. It first re-runs massing.py in-process (without saving) so the massing is always fresh, then edits the
massing (insets skinned walls by the skin depth D so openings get real reveals; replaces the placeholder colonnade
shafts with the real arcade; opens the west drum into its column loggia) and builds the facades.

Frame: X east, Y north, Z = NAVD88 - 272. Plan numbers are in the grid G of massing.py (u along TH = -15.5 deg,
ESE; v 90 deg further, NNE). Each wall is a local frame (u along the wall, w outward, z up), w = 0 on the lidar
line. Levels, bay counts and the imagery they come from: NOTES.md "Facades".

The mesh/skin/window helpers (MB, skin, Wall, win_module, window_row, eave, ...) are the Hornbostel kit the
hamerschlag_hall and porter_hall lanes wrote (copied, with a banding option added to skin()).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/margaret_morrison/src"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
D = 0.35                     # masonry reveal depth (skin thickness)
PARENT = "MARGARET_MORRISON"
PFX = PARENT + "_"

# ---- rebuild the massing first (in-process, no save) so this script is idempotent
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
MCOLL = NS["coll"]


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ DEM
_ref = json.load(open(ROOT / "blender/reference/margaret_morrison/ref.json"))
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


mat("MAT_BuffBrick", (0.80, 0.72, 0.56), 0.85)        # buff Hornbostel brick (as Baker); court bands
mat("MAT_TerraCotta", (0.80, 0.75, 0.64), 0.8)        # cream terra-cotta / cast stone (as Porter, Hamerschlag)
mat("MAT_MetalRoof", (0.60, 0.61, 0.58), 0.6, 0.2)    # light grey standing-seam hip roofs (as Porter)
mat("MAT_RoofMembrane", (0.72, 0.72, 0.70), 0.85)
mat("MAT_CopperPatina", (0.36, 0.52, 0.45), 0.5, 0.4) # green copper eave fascia (Street View)
mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)
mat("MAT_SkylightGlass", (0.78, 0.82, 0.85), 0.1, 0.2, cull=False)   # Intelligent Workplace glazing
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)  # dark green sash and doors (Street View)
mat("MAT_DarkBronze", (0.12, 0.10, 0.08), 0.5, 0.4)   # rails
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.85)         # steps, terrace paving
mat("MAT_MullionSilver", (0.75, 0.76, 0.77), 0.4, 0.6)  # Intelligent Workplace steel frame / mullions
BRICK, TC, COPPER = "MAT_BuffBrick", "MAT_TerraCotta", "MAT_CopperPatina"


# ------------------------------------------------------------------ Hornbostel kit (from porter_hall)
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


def skin(mb, ua, ub, z0, z1, holes, d=D, m=BRICK, top_cap=None, end_caps=(True, True), banded=False, base=None):
    """Masonry skin, outer face w=0, d thick, holes (u0,u1,za,zb,opts). opts: arch=True (zb = arch crown),
    jamb/head/sill materials. base=(z, mat): the face below z is that material (concrete base storey)."""
    H = []
    for h in holes:
        o = h[4] if len(h) > 4 else {}
        if h[0] >= ua - 1e-4 and h[1] <= ub + 1e-4 and h[3] > z0 and h[2] < z1:
            H.append((h[0], h[1], max(h[2], z0), min(h[3], z1), o))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H} | (set(band_cuts(z0, z1)) if banded else set())
                | ({base[0]} if base and z0 < base[0] < z1 else set()))
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = ua
        mz = band_mat(zm) if banded else (base[1] if base and zm < base[0] else m)
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, mz)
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
        jm = o.get("jamb", base[1] if base and zb <= base[0] + 1e-4 else m)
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
    cz = [(z0, z1, m)] if not (base and z0 < base[0] < z1) else [(z0, base[0], base[1]), (base[0], z1, m)]
    for za, zb, mm in cz:                    # end caps (split at the base line so the corners match)
        if end_caps[0]:
            mb.face([(ua, 0, za), (ua, -d, za), (ua, -d, zb), (ua, 0, zb)], (-1, 0, 0), mm)
        if end_caps[1]:
            mb.face([(ub, 0, za), (ub, -d, za), (ub, -d, zb), (ub, 0, zb)], (1, 0, 0), mm)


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
               glass="MAT_Glass", fan=True, solid_below=0.0):
    """Window unit in hole-local coords: u 0..Wd, z 0..H (H = rectangle part; arch adds a semicircle on top).
    Glass at w=gw (inside the reveal), frames proud of it by 0.08, terra-cotta sill nose outside the wall face.
    solid_below: the lower part (z < solid_below) is an opaque panel in the frame colour (wood door leaves)."""
    key = (f"WIN_{Wd:.2f}x{H:.2f}_{cols}x{rows}{'_a' if arch else ''}{'' if sill else '_ns'}_{frame[4:8]}_{glass[4:8]}"
           f"_{fan}_{solid_below:.2f}")
    if key in MODS:
        return MODS[key]
    mb = MB()
    wf, wb = gw + 0.08, gw
    F_ = frame
    if solid_below > 0:
        mb.rect_w(0, Wd, 0, solid_below, gw, 1, frame)
        mb.rect_w(0, Wd, solid_below, H, gw, 1, glass)
    else:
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
    z_lo = min(vx.co.z for vx in o.data.vertices)
    for vx in o.data.vertices:
        if vx.co.z < zmin:
            continue
        gu, gv = G(vx.co.x, vx.co.y)
        if "N" in sides and abs(gv - v1) < 0.05: gv -= d
        if "S" in sides and abs(gv - v0) < 0.05: gv += d
        if "E" in sides and abs(gu - u1) < 0.05: gu -= d
        if "W" in sides and abs(gu - u0) < 0.05: gu += d
        moved = (gu, gv) != G(vx.co.x, vx.co.y)
        vx.co.x, vx.co.y = W(gu, gv)
        if moved and vx.co.z > z_lo + 2.0:          # roof edge: back onto its lidar roof plane (MMCH lane)
            vx.co.z = roof_h(name, gu, gv)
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



# ================================================================== MMCH helpers
BAND0, BAND_C, BAND_B = 16.3, 0.55, 0.25          # court banding: cream terra-cotta 0.55 / buff brick 0.25 (Street View)


def band_cuts(z0, z1):
    out, z, k = [], BAND0 - 40 * (BAND_C + BAND_B), 0
    while z < z1:
        for dz in (BAND_C, BAND_B):
            z += dz
            if z0 < z < z1:
                out.append(z)
    return out


def band_mat(zm):
    t = (zm - BAND0) % (BAND_C + BAND_B)
    return TC if t < BAND_C else BRICK


# window rows: (sill, height) per floor. Floors (FFL) 9.0 / 13.1 / 17.4 (court entrance) / 21.7 / 26.0, attic in
# the frieze. Scaled from Street View (Tech St Nov 2024, Margaret Morrison St Nov 2020, tennis-court side Nov 2017)
# with the eave 32.2-32.4 and the grade as rulers.
ROWS = {"L0": (9.9, 2.0), "L1": (14.0, 2.2), "L2": (18.3, 2.7), "L3": (22.6, 2.4), "L4": (26.8, 2.1)}
ATTIC = (30.05, 0.8)


def stack(w, key, tag, us, holes, wd=1.5, levels=("L0", "L1", "L2", "L3", "L4"), attic=True, wda=1.2,
          cols=2, rows=2):
    for lv in levels:
        s, h = ROWS[lv]
        fit_row(w, key, f"{tag}{lv}", us, wd, s, h, cols, rows, holes)
    if attic:
        fit_row(w, key, f"{tag}A", us, wda, ATTIC[0], ATTIC[1], 2, 1, holes, sill=False)
        us = sorted(us)
        for a, b in zip(us, us[1:]):              # ornamental terra-cotta panels between the attic windows
            gap = b - a - wda
            if gap > 1.0:
                pw = min(gap - 0.5, 1.4)
                c = (a + b) / 2
                w.trim.box(c - pw / 2, c + pw / 2, 0, 0.05, ATTIC[0] + 0.05, ATTIC[0] + ATTIC[1] - 0.05, TC, "FTDLR")


def courses(w, ua, ub, main=True, top=True):
    if main:
        w.trim.box(ua, ub, 0, 0.10, 17.1, 17.45, TC, "FTDLR")      # water table at the main (court) floor
    if top:
        w.trim.box(ua, ub, 0, 0.08, 26.45, 26.7, TC, "FTDLR")      # string course under the top storey


def block(name):
    for b in NS["BLOCKS"]:
        if b[0] == name:
            return b
    raise KeyError(name)


def roof_h(name, u, v):
    _, rect, planes, _, _ = block(name)
    hs = []
    for (a, b, c) in planes:
        a += NS["ROOF_LIFT"] if (abs(b) > 0.1 or abs(c) > 0.1) else NS["FLAT_LIFT"]
        hs.append(a + b * u + c * v)
    return min(hs)


def wall_ze(w, name):
    """Eave height of massing block `name` at the middle of wall w (on the lidar line)."""
    p = w.M @ V(w.L / 2, 0, 0)
    u, v = G(p.x, p.y)
    return roof_h(name, u, v)


def delete_obj(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


def world_mb():
    return MB(mapf=lambda x, y, z: Vector((x, y, z)))


def emit_massing(name, mb):
    """A massing object (lidar / structural volume: shadow proxy source, collider)."""
    delete_obj(name)
    ob = bpy.data.objects.new(name, mb.mesh(name))
    MCOLL.objects.link(ob)
    return ob


def polar(c, r, a):
    return (c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)))


def ring_face(mb, c, r, a0, a1, z0, z1, m, outward=True, n=None, banded=False):
    """Cylindrical face piece (G centre c, radius r, angles a0..a1 deg) from z0 to z1."""
    n = n or max(1, int(math.ceil(abs(a1 - a0) / 6.0)))
    zs = [z0] + (band_cuts(z0, z1) if banded else []) + [z1]
    for i in range(n):
        p = W(*polar(c, r, a0 + (a1 - a0) * i / n))
        q = W(*polar(c, r, a0 + (a1 - a0) * (i + 1) / n))
        am = math.radians(a0 + (a1 - a0) * (i + 0.5) / n)
        du, dv = math.cos(am), math.sin(am)
        nx, ny = W(du, dv)
        sg = 1 if outward else -1
        for za, zb in zip(zs, zs[1:]):
            mm = band_mat((za + zb) / 2) if banded else m
            mb.face([(p[0], p[1], za), (q[0], q[1], za), (q[0], q[1], zb), (p[0], p[1], zb)], (sg * nx, sg * ny, 0), mm)


def sector(mb, c, r0, r1, a0, a1, z0, z1, m, banded=False, sides=True, top=True, bottom=False):
    ring_face(mb, c, r1, a0, a1, z0, z1, m, True, banded=banded)
    ring_face(mb, c, r0, a0, a1, z0, z1, m, False, banded=banded)
    n = max(1, int(math.ceil(abs(a1 - a0) / 6.0)))
    if sides:
        for a, sg in ((a0, -1), (a1, 1)):
            p, q = W(*polar(c, r0, a)), W(*polar(c, r1, a))
            t = math.radians(a + 90 * sg)
            nx, ny = W(math.cos(t), math.sin(t))
            zs = [z0] + (band_cuts(z0, z1) if banded else []) + [z1]
            for za, zb in zip(zs, zs[1:]):
                mm = band_mat((za + zb) / 2) if banded else m
                mb.face([(p[0], p[1], za), (q[0], q[1], za), (q[0], q[1], zb), (p[0], p[1], zb)], (nx, ny, 0), mm)
    for z, sg, on in ((z1, 1, top), (z0, -1, bottom)):
        if not on:
            continue
        for i in range(n):
            aa, ab = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            P = [W(*polar(c, r0, aa)), W(*polar(c, r1, aa)), W(*polar(c, r1, ab)), W(*polar(c, r0, ab))]
            mb.face([(p[0], p[1], z) for p in P], (0, 0, sg), m)



def cylinder(mb, c, r, z0, z1, m, n=24, top=True, bottom=True, m_top=None):
    ring_face(mb, c, r, 0, 360, z0, z1, m, True, n=n)
    P = [W(*polar(c, r, 360 * i / n)) for i in range(n)]
    if top:
        mb.face([(p[0], p[1], z1) for p in P], (0, 0, 1), m_top or m)
    if bottom:
        mb.face([(p[0], p[1], z0) for p in P], (0, 0, -1), m)


def local_frame(cu, cv, ang_deg):
    """Matrix for a wall-local frame (u along the tangent, w outward along ang) centred at G (cu, cv)."""
    a = math.radians(ang_deg)
    nx, ny = W(math.cos(a), math.sin(a))
    tx, ty = -ny, nx                        # tangent so that n = (t.y, -t.x) as in Wall (right-handed)
    x, y = W(cu, cv)
    return Matrix(((tx, -nx, 0, x), (ty, -ny, 0, y), (0, 0, 1, 0), (0, 0, 0, 1)))


def column(mb, r_sh, z0, z1, plinth=0.95, cap=0.95, zp=0.8, zc=0.6, zb=None):
    """Classical column in a local MB (u, w, z) at the origin: square plinth, tapered 12-sided shaft, block capital.
    zb: plinth bottom (below z0, so it reaches into the grade; review defect 7)."""
    mb.box(-plinth / 2, plinth / 2, -plinth / 2, plinth / 2, z0 if zb is None else zb, z0 + zp, TC, "FBTLR")
    mb.box(-plinth * 0.45, plinth * 0.45, -plinth * 0.45, plinth * 0.45, z0 + zp, z0 + zp + 0.2, TC, "FBTLR")
    mb.cyl(0, 0, r_sh, z0 + zp + 0.2, z1 - zc, TC, seg=12, r1=r_sh * 0.88)
    mb.box(-cap / 2 * 0.8, cap / 2 * 0.8, -cap / 2 * 0.8, cap / 2 * 0.8, z1 - zc, z1 - zc + 0.25, TC, "FBDLR")
    mb.box(-cap / 2, cap / 2, -cap / 2, cap / 2, z1 - zc + 0.25, z1, TC, "FBTDLR")


def iw_glass(name, p0, p1, z0, z1, wo, key, cap_back=0.0, cap_mat="MAT_MullionSilver", cap_h=0.14):
    """Intelligent Workplace curtain wall on a G-frame line p0 -> p1 (outward to the right), w offset wo.
    The glass stands wo clear of the massing face (review defect 5: 0.03 m z-fought from ~230 m), and a cap from
    w = cap_back to the glass closes the gap at the top."""
    a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
    d = b - a
    L = d.length
    t = d / L
    n = Vector((t.y, -t.x, 0))
    M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
    g, f = MB(), MB()
    g.rect_w(0, L, z0, z1, wo, 1, "MAT_SkylightGlass")
    k = max(1, int(round(L / 1.6)))
    for i in range(k + 1):
        u = L * i / k
        f.box(max(0, u - 0.05), min(L, u + 0.05), wo, wo + 0.12, z0, z1, "MAT_MullionSilver", "FLR")
    for z in (z0, z0 + 1.1, z1 - 0.12):
        f.box(0, L, wo, wo + 0.1, z, z + 0.12, "MAT_MullionSilver", "FTD")
    if wo - cap_back > 0.05:
        f.box(0, L, cap_back, wo + 0.12, z1, z1 + cap_h, cap_mat, "FTD")
    emit(name + "_Glass", g, M, key, collide=False)
    emit(name + "_Frame", f, M, "IW_DETAIL", collide=False)


# ================================================================== build
clear_colls()
for o in list(MCOLL.objects):                       # the massing's placeholder colonnade shafts
    if o.name.startswith("M_Colonnade_Col"):
        delete_obj(o.name)
SIGNS = []
RC, R_IN, R_OUT = NS["RC"], NS["R_IN"], NS["R_OUT"]
ZC = 16.3                                           # court floor (DSM 16.4 inside the ring)

WWr = (NS["U_WW_W"], NS["U_WW_E"], NS["V_SB_S_W"], NS["V_SB_N_W"])
EWr = (NS["U_EW_W"], NS["U_EW_E"], NS["V_SB_S_E"], NS["V_SB_N_E"])
CBr = (405.8, 433.6, NS["V_CB_S"], NS["V_CB_N"])
RFr = (409.5, 430.0, -235.3, NS["V_CB_S"] + 0.1)
TWr, TEr = (407.5, 413.1, -234.95, -229.35), (426.6, 432.0, -234.95, -229.35)
SSr = (NS["U_NW_W"], NS["U_NW_E_S"], NS["V_NW_S"], NS["V_NW_JOG"])
SNr = (NS["U_NW_W"], NS["U_NW_E_N"], NS["V_NW_JOG"] - 0.2, NS["V_NW_N"])
WSr = (NS["U_NW_STRIP"], NS["U_NW_W"] + 0.2, NS["V_NW_S"], -172.5)
NWCr = (NS["U_NWC_W"], NS["U_NW_W"] + 0.2, -172.7, NS["V_NW_N"] + 0.2)
NSr = (NS["U_NWC_W"], NS["U_NW_E_N"], NS["V_NW_N"] - 0.2, NS["V_N_STRIP"])
NPr = (404.6, 409.4, NS["V_N_STRIP"] - 0.1, -162.3)

# ---- massing edits: skinned faces move in by D (their skins put the outer face back on the lidar line)
inset("M_WestWing", WWr, "SWE")
inset("M_EastWing", EWr, "SEWN")
inset("M_CentralBar", CBr, "NS")
inset("M_RotundaFront", RFr, "S")
inset("M_TowerW", TWr, "S")
inset("M_TowerE", TEr, "S")
inset("M_Studio_WestStrip", WSr, "W")
inset("M_Studio_NWCorner", NWCr, "W")
inset("M_Studio_NorthStrip", NSr, "NE")
inset("M_Studio_NorthPorch", NPr, "N")
inset("M_Studio_S", SSr, "E")
inset("M_Studio_N", SNr, "ES")

# ---- glazed steep faces of the Intelligent Workplace roof rows (lidar sawtooth; NOTES "Facades")
for o in MCOLL.objects:
    if o.name.startswith("M_Saw") and not o.name.startswith(("M_SawFin", "M_SawBand", "M_SawFill")):
        me = o.data
        if "MAT_SkylightGlass" not in me.materials:
            me.materials.append(bpy.data.materials["MAT_SkylightGlass"])
        gi = list(me.materials).index(bpy.data.materials["MAT_SkylightGlass"])
        sv = Vector((*W(0, -1), 0))
        for p in me.polygons:
            nrm = p.normal
            if 0.15 < nrm.z < 0.75 and Vector((nrm.x, nrm.y, 0)).normalized().dot(sv) > 0.6:
                p.material_index = gi
# massing trim material -> shared terra-cotta
for o in MCOLL.objects:
    for i, m in enumerate(o.data.materials):
        if m is not None and m.name == "MAT_Limestone":
            o.data.materials[i] = bpy.data.materials[TC]

# ================================================================== the rotunda arcade (south front)
# Street View (court photosphere Nov 2017, Tech St Nov 2024): not free columns but an arcade of three round arches
# between banded piers, each pier fronted by a pair of columns; banded abutments where the ring meets the wings;
# entablature + cornice + balustrade on top (the lidar ring 27.45, cornice lip 26.3).
ZTOP = 24.2                                         # underside of the entablature ring
ZSP, R_P, R_COL = 21.7, 12.75, 13.08
BAYS = [("abut", -152.0, -137.5), ("arch", -137.5, -115.5), ("pier", -115.5, -101.0), ("arch", -101.0, -79.0),
        ("pier", -79.0, -64.5), ("arch", -64.5, -42.5), ("abut", -42.5, -28.0)]
NS["prism"]("M_Colonnade_Ring", NS["arc"](RC, R_OUT, -176, -4, 28) + NS["arc"](RC, R_IN, -4, -176, 28), 27.45,
            ZTOP, TC, "MAT_RoofMembrane")
delete_obj("M_Colonnade")
bpy.data.objects["M_Colonnade_Ring"].name = "M_Colonnade"
piers = world_mb()
for kind, a0, a1 in BAYS:
    if kind in ("abut", "pier"):
        sector(piers, RC, R_IN, R_P, a0, a1, ZC - 0.3, ZTOP + 0.02, TC, banded=True)
    else:                                            # spandrel over the arch, intrados splayed with the ring
        n = 12
        for r, outward in ((R_P, True), (R_IN, False)):
            hw = r * math.sin(math.radians((a1 - a0) / 2))
            for i in range(n):
                f0, f1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
                pa, pb = W(*polar(RC, r, (a0 + a1) / 2 + f0 * (a1 - a0) / 2)), W(*polar(RC, r, (a0 + a1) / 2 + f1 * (a1 - a0) / 2))
                za, zb = ZSP + hw * math.sqrt(max(0, 1 - f0 * f0)), ZSP + hw * math.sqrt(max(0, 1 - f1 * f1))
                am = math.radians((a0 + a1) / 2 + (f0 + f1) / 2 * (a1 - a0) / 2)
                nx, ny = W(math.cos(am), math.sin(am))
                sg = 1 if outward else -1
                piers.face([(pa[0], pa[1], za), (pb[0], pb[1], zb), (pb[0], pb[1], ZTOP), (pa[0], pa[1], ZTOP)],
                           (sg * nx, sg * ny, 0), TC)
        for i in range(n):                           # soffit (banded voussoirs alternate)
            f0, f1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            P = []
            for r in (R_IN, R_P):
                hw = r * math.sin(math.radians((a1 - a0) / 2))
                for f in (f0, f1):
                    xy = W(*polar(RC, r, (a0 + a1) / 2 + f * (a1 - a0) / 2))
                    P.append((xy[0], xy[1], ZSP + hw * math.sqrt(max(0, 1 - f * f))))
            cx, cy = W(*polar(RC, (R_IN + R_P) / 2, (a0 + a1) / 2))
            mx, my, mz = [sum(p[k] for p in P) / 4 for k in range(3)]
            piers.face([P[0], P[1], P[3], P[2]], (cx - mx, cy - my, ZSP - mz), TC if i % 2 == 0 else BRICK)
emit_massing("M_Arcade", piers)

cols = MB()
column(cols, 0.42, ZC, ZTOP, zb=15.8)
col_me = cols.mesh("COLUMN_ARCADE")
for kind, a0, a1 in BAYS:
    if kind == "arch":
        continue
    am = (a0 + a1) / 2
    da = math.degrees(0.85 / R_COL)
    for a in (am - da, am + da):
        cu, cv = polar(RC, R_COL, a)
        ob = bpy.data.objects.new(f"F_ArcadeCol_{len(coll('FACADE_SOUTH').objects):02d}", col_me)
        coll("FACADE_SOUTH").objects.link(ob)
        ob.matrix_world = local_frame(cu, cv, a)

# cornice rings (outer and court side) at 25.9-26.4 and a cap on the balustrade, plus the architrave lip
trim = world_mb()
for r, dr, outward in ((R_OUT, 0.35, True), (R_IN, -0.3, False)):
    sector(trim, RC, min(r, r + dr), max(r, r + dr), -176, -4, 25.9, 26.4, TC, sides=False, bottom=True)
    sector(trim, RC, min(r, r + dr * 0.4), max(r, r + dr * 0.4), -176, -4, 27.35, 27.5, TC, sides=False, bottom=True)
emit("F_Arcade_Cornice", trim, Matrix.Identity(4), "FACADE_SOUTH", collide=False)

# balustrade on the outer face (review defect 6, Street View Nov 2024): dies over the piers / abutments, turned
# balusters over the arches. Relief on the massing ring, which stays for the shadow and the collider.
_cur = [Matrix.Identity(4)]
bal = MB(mapf=lambda u, w_, z: _cur[0] @ V(u, w_, z))
for kind, a0, a1 in BAYS:
    if kind != "arch":
        continue
    n = 14
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        _cur[0] = local_frame(*polar(RC, R_OUT, a), a)
        bal.box(-0.07, 0.07, 0, 0.12, 26.4, 26.6, TC, "FLR")               # foot
        bal.box(-0.05, 0.05, 0, 0.1, 26.6, 27.1, TC, "FLR")                # shaft
        bal.box(-0.07, 0.07, 0, 0.12, 27.1, 27.3, TC, "FLR")               # head
emit("F_Arcade_Balusters", bal, Matrix.Identity(4), "RAIL_DETAIL", collide=False)
dies = world_mb()
for kind, a0, a1 in BAYS:
    if kind != "arch":
        sector(dies, RC, R_OUT, R_OUT + 0.12, a0, a1, 26.4, 27.34, TC, top=False)
emit("F_Arcade_Dies", dies, Matrix.Identity(4), "RAIL_DETAIL", collide=False)

# inscription on the court-side frieze (wording: Street View fragment "...WOMAN'S HIGH PREROGATIVES" + the
# published text). One carved line runs round the frieze; it reads left to right from inside the court, i.e. west ->
# east on the north wall and east -> west on the ring, so the sentence starts on the north wall's east half ("TO MAKE
# AND INSPIRE THE HOME") and runs on round the ring. Placement (review defect 4): the court photosphere (Aug 2013)
# shows "...IN ITS UPWARD STRUGGLE" at about -45 deg, so the ring phrases start at the east abutment; the exact
# order is not confirmed by a frontal photo. Review defect 3: each line is its own straight panel with a 2.0 m
# chord, tangent at R 10.20 (back) / 10.17 (front), so the front corners stay 2 cm clear of the frieze (R >= 10.235).
INSCR = [(-11.0, "TO LESSEN SUFFERING"), (-22.5, "AND INCREASE HAPPINESS"), (-34.0, "TO AID MANKIND"),
         (-45.5, "IN ITS UPWARD STRUGGLE"), (-84.25, "TO ENNOBLE AND ADORN"), (-95.75, "LIFE'S WORK HOWEVER HUMBLE")]
R_SG, HW_SG = R_IN - 0.05, 1.0
for k, (a, text) in enumerate(INSCR):
    cu, cv = polar(RC, R_SG, a)
    M = local_frame(cu, cv, a + 180)                  # facing the court centre
    sg = MB()
    sg.box(-HW_SG, HW_SG, 0, 0.03, 24.7, 25.3, TC, "FTDLR")
    ob = emit(f"SIGN_{k + 1}", sg, M, "FACADE_SOUTH", collide=False)
    ob["text"] = text
    SIGNS.append((ob.name, text))

# ================================================================== court north wall (main entrance front)
w = Wall("RotundaFront", RFr, "S")
holes = []
um = 419.78 - RFr[0]                                # entrance on the court axis
holes.append((um - 1.4, um + 1.4, 17.4, 17.4 + 3.9 + 1.4, {"arch": True}))
# (review defect 10) dark wood double doors in the lower 2.6 m under a glazed fanlight, the name on the transom rail
place("F_Entrance_Door", win_module(2.8, 3.9, 2, 3, arch=True, sill=False, solid_below=2.6), w.M, um - 1.4, 0, 17.4,
      "FACADE_SOUTH")
sg = MB()
sg.box(um - 1.2, um + 1.2, -0.14, -0.1, 17.4 + 2.62, 17.4 + 2.97, TC, "FTDLR")
ob = emit("SIGN_9", sg, w.M, "FACADE_SOUTH", collide=False)
ob["text"] = "MARGARET MORRISON"
SIGNS.append((ob.name, ob["text"]))
for s in (-1, 1):
    c = um + s * 5.2
    fit_row(w, "FACADE_SOUTH", f"CourtL2{'W' if s < 0 else 'E'}", [c - 1.55, c + 1.55], 0.9, 18.3, 2.7, 1, 3, holes)
    window_row(w, "FACADE_SOUTH", f"CourtL2c{'W' if s < 0 else 'E'}", [c], 1.8, 18.3, 2.7, 2, 3, holes=holes)
    w.trim.box(c - 1.6, c + 1.6, 0, 0.35, 21.2, 21.5, TC, "FTDLR")          # pediment cornice over the window
    w.trim.box(c - 1.2, c + 1.2, 0, 0.25, 21.5, 21.8, TC, "FTDLR")
    window_row(w, "FACADE_SOUTH", f"CourtLun{'W' if s < 0 else 'E'}", [c], 3.4, 22.2, 0.2, 3, 1, arch=True, holes=holes,
               sill=False)
    for du in (-0.45, 0.45):                         # paired pilasters between the bays
        p = um + s * 2.35 + du
        w.trim.box(p - 0.3, p + 0.3, 0, 0.18, 17.45, 24.2, TC, "FTLR")
skin(w.mb, 0.95, w.L - 1.05, ZC - 0.3, 26.44, holes, banded=True)
archivolt(w.trim, um, 17.4 + 3.9, 1.4, 1.85, 0.12, TC)
w.trim.box(0.95, w.L - 1.05, 0, 0.12, 24.2, 25.9, TC, "FDLR")       # entablature (inscription frieze)
w.trim.box(0.85, w.L - 0.95, 0, 0.4, 25.9, 26.44, TC, "FTDLR")      # cornice
for k, (u0, u1, text) in enumerate(((1.5, 9.4, "THESE ARE WOMAN'S HIGH PREROGATIVES"),
                                    (11.1, 19.0, "TO MAKE AND INSPIRE THE HOME"))):
    sg = MB()
    sg.box(u0, u1, 0.12, 0.16, 24.65, 25.45, TC, "FTDLR")
    ob = emit(f"SIGN_{len(INSCR) + 1 + k}", sg, w.M, "FACADE_SOUTH", collide=False)
    ob["text"] = text
    SIGNS.append((ob.name, text))
finish(w, "FACADE_SOUTH")

# terrace + steps in front of the entrance (Street View: brick retaining wall, granite top, iron railings)
ter = MB()
tz, tw = 17.4, 2.6
ter.box(1.7, w.L - 1.7, 0, tw, ZC - 0.3, tz, BRICK, "FLR")
ter.box(1.7, w.L - 1.7, 0, tw + 0.05, tz - 0.08, tz, "MAT_Concrete", "FTDLR")
steps = MB()
nst = 6
for i in range(nst):
    z1 = tz - (tz - ZC) * i / nst
    steps.box(um - 1.9, um + 1.9, tw, tw + 0.32 * (nst - i), ZC - 0.3, z1, "MAT_Concrete", "FTLR")
emit("F_Court_Terrace", ter, w.M, "FACADE_SOUTH")
emit("F_Court_Steps", steps, w.M, "FACADE_SOUTH")
rail = MB()
for (a, b) in ((1.7, um - 1.9), (um + 1.9, w.L - 1.7)):
    rail.box(a, b, tw - 0.05, tw, tz + 0.95, tz + 1.0, "MAT_DarkBronze", "FTDB")
    rail.box(a, b, tw - 0.05, tw, tz + 0.1, tz + 0.14, "MAT_DarkBronze", "FTDB")
    k = int((b - a) / 1.2)
    for i in range(k + 1):
        u = a + (b - a) * i / max(k, 1)
        rail.box(u - 0.03, u + 0.03, tw - 0.06, tw, tz, tz + 1.0, "MAT_DarkBronze", "FBLR")
for s in (-1, 1):
    u = um + s * 1.75
    rail.box(u - 0.03, u + 0.03, tw, tw + 0.32 * nst, ZC + 0.9, tz + 0.95, "MAT_DarkBronze", "FBTD")
emit("F_Court_Rails", rail, w.M, "RAIL_DETAIL", collide=False)

# court side walls (the wings' inner faces between the arcade and the north wall): banded, a door and a window
for nm, rect, side in (("CourtW", (WWr[0], WWr[1], -240.4, -235.3), "E"), ("CourtE", (EWr[0], EWr[1], -240.9, -235.3), "W")):
    w = Wall(nm, rect, side)
    holes = []
    c = w.L / 2
    holes.append((c - 0.6, c + 0.6, ZC + 0.15, ZC + 2.6, {}))
    place(f"F_{nm}_Door", win_module(1.2, 2.45, 2, 2, sill=False, glass="MAT_Glass"), w.M, c - 0.6, 0, ZC + 0.15, "FACADE_SOUTH")
    window_row(w, "FACADE_SOUTH", "Win", [c], 0.9, 21.0, 1.3, 1, 2, holes=holes)
    skin(w.mb, 0, w.L, ZC - 0.3, ZTOP, holes, banded=True)
    w.trim.box(c - 0.9, c + 0.9, 0, 0.2, ZC + 2.6, ZC + 2.9, TC, "FTDLR")
    finish(w, "FACADE_SOUTH")

# ================================================================== south block outer walls
ROW_ALL = ("L0", "L1", "L2", "L3", "L4")
for nm, blk, rect, side, us_g, key, ret in (
        ("WestWingS", "M_WestWing", WWr, "S", [397.66, 401.76, 404.16, 407.8], "FACADE_SOUTH", (True, False)),
        ("EastWingS", "M_EastWing", EWr, "S", [431.4, 435.4, 437.8, 441.9], "FACADE_SOUTH", (False, True)),
        ("EastWingN", "M_EastWing", EWr, "N", [431.4, 435.4, 437.8, 441.9], "FACADE_NORTH", (True, True)),
        ("WestWingW", "M_WestWing", WWr, "W", [-241.4, -237.95, -236.05, -221.45, -219.55, -216.1], "FACADE_WEST", (True, True)),
        ("EastWingE", "M_EastWing", EWr, "E", [-241.6, -239.6, -219.9, -217.9, -215.6], "FACADE_EAST", (True, True)),
        ("BarN", "M_CentralBar", (WWr[1], EWr[0], CBr[2], CBr[3]), "N", None, "FACADE_NORTH", (False, False))):
    w = Wall(nm, rect, side)
    holes = []
    us = [w.u(g) for g in us_g] if us_g else bays(0.9, w.L - 0.9, 6)
    stack(w, key, nm, us, holes)
    ze = wall_ze(w, blk)
    # (review defect 13) the east wing's base storey is raw concrete in the service lane (Street View Jun 2019)
    skin(w.mb, 0, w.L, w.zbot, ze, holes, base=(12.9, "MAT_Concrete") if nm in ("EastWingN", "EastWingE") else None)
    courses(w, 0, w.L)
    eave(w, 0, w.L, ze, ret=ret)
    finish(w, key)

# short north ends of the wings' inner faces (between the bar's north face and the wing corners)
for nm, rect, side, blk in (("WestWingEn", (WWr[0], WWr[1], CBr[3], WWr[3]), "E", "M_WestWing"),
                            ("EastWingWn", (EWr[0], EWr[1], CBr[3], EWr[3]), "W", "M_EastWing")):
    w = Wall(nm, rect, side)
    holes = []
    stack(w, "FACADE_NORTH", nm, [w.L / 2], holes, attic=False)
    ze = wall_ze(w, blk)
    skin(w.mb, 0, w.L, w.zbot, ze, holes, base=(12.9, "MAT_Concrete") if nm == "EastWingWn" else None)
    courses(w, 0, w.L)
    eave(w, 0, w.L, ze, ret=(True, True))
    finish(w, "FACADE_NORTH")

# central bar's south face above the entrance front, between the pavilions: top storey + attic
w = Wall("BarS", (TWr[1], TEr[0], CBr[2], CBr[3]), "S")
holes = []
# (review defect 2) the eave here is low (~29.8: the steep lower band CB_S_STEEP of the bar's south slope) and the
# attic storey is in three dormers over the windows (lidar bumps 32.3-32.9 at u 414-415.5 / 418.5-420.5 / 423.5-425)
DORM = (414.7, 419.75, 424.45)
us = [w.u(g) for g in DORM]
stack(w, "FACADE_SOUTH", "BarS", us, holes, levels=("L4",), attic=False)
ze = wall_ze(w, "M_CentralBar")
skin(w.mb, 0, w.L, 26.4, ze, holes)
eave(w, 0, w.L, ze, ret=(False, False), fz=0.12)
finish(w, "FACADE_SOUTH")
dmb, dwin = MB(), MB()
dw, dfront, dback, de, dr = 1.1, -0.3, -3.6, 32.5, 32.9     # half width, front / back w, eave, ridge
for g in DORM:
    c = w.u(g)
    a, b = c - dw, c + dw
    hole = [(c - 0.5, c + 0.5, 31.0, 32.2, {"arch": True})]
    sk = MB()
    skin(sk, a, b, 29.2, de, hole, d=0.15, m=TC)
    for p in sk.v:                                        # move the dormer front from w 0 to dfront
        p.y -= dfront                                     # V(u, w, z) = (u, -w, z): w += dfront
    n0 = len(dmb.v)
    dmb.v += sk.v
    dmb.f += [tuple(i + n0 for i in f) for f in sk.f]
    dmb.m += [dmb._mi(sk.mats[mi]) for mi in sk.m]
    for s_, uu in ((-1, a), (1, b)):                      # cheeks back into the roof
        dmb.face([(uu, dfront - 0.15, 29.2), (uu, dback, 29.2), (uu, dback, de), (uu, dfront - 0.15, de)],
                 (s_, 0, 0), "MAT_MetalRoof")
    for s_, uu in ((-1, a - 0.15), (1, b + 0.15)):        # gable roof (ridge along w) with a 0.15 m overhang
        dmb.face([(uu, dfront + 0.15, de - 0.05), (uu, dback, de - 0.05), (c, dback, dr), (c, dfront + 0.15, dr)],
                 (s_ * (dr - de), 0, abs(uu - c)), "MAT_MetalRoof")
    dmb.face([(a, dfront, de), (b, dfront, de), (c, dfront, dr)], (0, 1, 0), TC)     # pediment
    dmb.box(a - 0.15, b + 0.15, dfront, dfront + 0.15, de - 0.12, de, COPPER, "FTDLR")   # copper eave lip
    dwin_me = win_module(1.0, 0.7, 2, 1, arch=True, sill=False, gw=-0.1)
    place(f"F_BarS_Dormer_{g:.0f}", dwin_me, w.M, c - 0.5, dfront, 31.0, "ROOFS")
emit("F_BarS_Dormers", dmb, w.M, "ROOFS", collide=False)

# pavilions flanking the court: small windows, a belvedere band of ornamental terra-cotta under a deep green eave
for nm, rect in (("TowerW", TWr), ("TowerE", TEr)):
    w = Wall(nm + "S", rect, "S")
    holes = []
    window_row(w, "FACADE_SOUTH", "Win", [w.L / 2], 1.1, 27.6, 1.8, 2, 2, holes=holes)
    window_row(w, "FACADE_SOUTH", "Bel", bays(0.8, w.L - 0.8, 3), 0.7, 33.0, 0.9, 1, 1, holes=holes, sill=False)
    skin(w.mb, 0, w.L, 26.4, 35.8, holes)
    w.trim.box(0, w.L, 0, 0.08, 32.6, 32.85, TC, "FTDLR")
    eave(w, 0, w.L, 35.8, ret=(True, True), depth=0.9)
    finish(w, "FACADE_SOUTH")
    for side in ("E", "W", "N"):
        w = Wall(nm + side, rect, side)
        eave(w, 0, w.L, 35.8, ret=(True, True), depth=0.9)
        w.trim.box(0, w.L, 0, 0.08, 32.6, 32.85, TC, "FTDLR")
        finish(w, "ROOFS")

# ================================================================== west drum: base + column loggia (Street View Nov 2017)
DC, DR = (392.9, -229.3), 5.6
delete_obj("M_WestDrum")
z_db = NS["ground_min"](DC[0] - DR, DC[0] + DR, DC[1] - DR, DC[1] + DR) - 1.0
dm = world_mb()
cylinder(dm, DC, DR, z_db, 17.4, TC)
emit_massing("M_WestDrum", dm)
dm = world_mb()
cylinder(dm, DC, 3.9, 17.3, 25.45, BRICK, bottom=False)
emit_massing("M_WestDrum_Core", dm)
dm = world_mb()
cylinder(dm, DC, DR, 25.4, 26.69, TC, m_top="MAT_RoofMembrane")
emit_massing("M_WestDrum_Top", dm)
cm = MB()
column(cm, 0.36, 17.4, 25.4, plinth=0.8, cap=0.8, zp=0.5, zc=0.5)
dcol = cm.mesh("COLUMN_DRUM")
for i in range(8):
    a = 75 + i * 30
    cu, cv = polar(DC, 5.0, a)
    ob = bpy.data.objects.new(f"F_DrumCol_{i}", dcol)
    coll("FACADE_WEST").objects.link(ob)
    ob.matrix_world = local_frame(cu, cv, a)
dt = world_mb()
sector(dt, DC, DR, DR + 0.3, 75, 285, 25.95, 26.4, TC, sides=True, bottom=True)
sector(dt, DC, DR, DR + 0.12, 75, 285, 17.1, 17.45, TC, sides=True, bottom=True)
emit("F_Drum_Trim", dt, Matrix.Identity(4), "FACADE_WEST", collide=False)
# arched door in the base (west) and windows in the loggia's back wall
cu, cv = polar(DC, DR, 180)
place("F_Drum_Door", win_module(1.6, 2.2, 2, 2, arch=True, gw=0.08, sill=False), local_frame(cu, cv, 180),
      -0.8, 0, gzu(cu - 1, cv) + 0.1, "FACADE_WEST")
for a in (130, 180, 230):
    cu, cv = polar(DC, 3.9, a)
    place(f"F_Drum_Win{a}", win_module(1.2, 2.6, 2, 3, gw=0.08), local_frame(cu, cv, a), -0.6, 0, 18.3, "FACADE_WEST")
    place(f"F_Drum_WinU{a}", win_module(1.2, 2.1, 2, 2, gw=0.08), local_frame(cu, cv, a), -0.6, 0, 22.6, "FACADE_WEST")

# ================================================================== east bow: three storeys of tripartite windows
BC, BR = (438.35, -229.15), 9.55
for a in (-30, 0, 30):
    cu, cv = polar(BC, BR, a)
    M = local_frame(cu, cv, a)
    g = gzu(*polar(BC, BR + 1.5, a))
    for lv in ("L0", "L1", "L2", "L3"):
        s, h = ROWS[lv]
        if g + 0.7 > s:
            continue
        place(f"F_Bow_{lv}_{a}", win_module(2.8, h, 3, 2, gw=0.12), M, -1.4, 0, s, "FACADE_EAST")
bt = world_mb()
sector(bt, BC, BR, BR + 0.3, -52, 52, 26.1, 26.45, TC, sides=True, bottom=True)
sector(bt, BC, BR, BR + 0.1, -52, 52, 17.1, 17.45, TC, sides=True, bottom=True)
sector(bt, BC, BR, BR + 0.08, -52, 52, 21.35, 21.6, TC, sides=True, bottom=True)
emit("F_Bow_Trim", bt, Matrix.Identity(4), "FACADE_EAST", collide=False)

# ================================================================== studio (north) wing
# west face (tennis-court side): 8 structural bays (4.8 m, the roof-row pitch), paired windows, arched lowest row
w = Wall("StudioW", WSr, "W")
holes = []
us = bays(0, w.L, 8)
pairs = [u + d for u in us for d in (-0.85, 0.85)]
fit_row(w, "FACADE_WEST", "StudioWL1", pairs, 1.3, 14.0, 1.6, 2, 2, holes, arch=True)
stack(w, "FACADE_WEST", "StudioW", pairs, holes, wd=1.3, levels=("L2", "L3", "L4"), attic=False)
fit_row(w, "FACADE_WEST", "StudioWA", pairs, 1.0, 29.6, 0.7, 2, 1, holes, sill=False)
skin(w.mb, 0, w.L, w.zbot, 31.44, holes)
courses(w, 0, w.L, top=False)
eave(w, 0, w.L, 31.44, ret=(True, True), depth=0.5)
finish(w, "FACADE_WEST")


def giant_order(w, name, centres, ua, ub):
    """Review defect 1 (Street View, tennis-court walk Nov 2017): paired giant-order pilasters through L2 + L3 from the
    water table to an entablature under the L4 row; the entablature's cornice replaces the 26.45 string course.
    Detail only (cm_collide 0): the collider has ~570 tris of headroom."""
    mb = MB()
    for c in centres:
        mb.box(c - 0.35, c + 0.35, 0, 0.32, 17.45, 17.95, TC, "FTLR")       # base
        mb.box(c - 0.275, c + 0.275, 0, 0.22, 17.95, 25.1, TC, "FLR")       # shaft
        for f in (-0.14, 0.0, 0.14):                                         # three flutes (shadow lines)
            mb.box(c + f - 0.025, c + f + 0.025, 0.22, 0.235, 18.15, 24.9, BRICK, "F")
        mb.box(c - 0.35, c + 0.35, 0, 0.32, 25.1, 25.6, TC, "FDLR")         # capital
    mb.box(ua, ub, 0, 0.25, 25.6, 26.42, TC, "FDLR")                         # architrave + frieze
    mb.box(ua - 0.3, ub + 0.3, 0, 0.45, 26.42, 26.68, TC, "FTDLR")           # cornice
    emit(f"F_{name}_GiantOrder", mb, w.M, "PILASTER_DETAIL", collide=False)


bnd = [k * w.L / 8 for k in range(9)]
cen = [0.42] + [b + s for b in bnd[1:] for s in (-0.42, 0.42)]
giant_order(w, "StudioW", cen, 0.0, w.L + 0.84)
w = Wall("WestWingWn", WWr, "W")                    # the west wing's north bay (between the drum and the link)
giant_order(w, "WestWingWn", [w.u(v) + s for v in (-217.83, -223.12) for s in (-0.42, 0.42)], 0.0, w.u(-224.0))
w = Wall("StudioNWC", NWCr, "W")
holes = []
stack(w, "FACADE_WEST", "StudioNWC", [w.L / 2 - 0.85, w.L / 2 + 0.85], holes, wd=1.3, levels=("L2", "L3", "L4"), attic=False)
skin(w.mb, 0, w.L, w.zbot, 32.24, holes)
courses(w, 0, w.L)
eave(w, 0, w.L, 32.24, ret=(True, True), depth=0.5)
finish(w, "FACADE_WEST")

# north end: tall two-storey windows under a top row, central porch with the door at grade
w = Wall("StudioN", NSr, "N")
holes = []
us = [w.u(g) for g in (395.8, 399.2, 402.6, 411.5, 415.0)]
tall_bays(w, "FACADE_NORTH", "T", us, 1.5, 18.0, 21.3, 22.3, 25.4, holes)
fit_row(w, "FACADE_NORTH", "StudioNL4", us, 1.5, 26.8, 2.1, 2, 2, holes)
skin(w.mb, 0, w.L, w.zbot, 31.94, holes)
courses(w, 0, w.L, main=False)
eave(w, 0, w.L, 31.94, ret=(True, True), depth=0.5)
finish(w, "FACADE_NORTH")
w = Wall("StudioPorch", NPr, "N")
holes = []
gp = w.grade
holes.append((w.L / 2 - 0.9, w.L / 2 + 0.9, gp + 0.1, gp + 2.9, {}))
place("F_Porch_Door", win_module(1.8, 2.8, 2, 3, sill=False), w.M, w.L / 2 - 0.9, 0, gp + 0.1, "FACADE_NORTH")
fit_row(w, "FACADE_NORTH", "PorchU", [w.L / 2], 1.6, 22.6, 2.4, 2, 2, holes)
fit_row(w, "FACADE_NORTH", "PorchT", [w.L / 2], 1.6, 26.8, 2.1, 2, 2, holes)
skin(w.mb, 0, w.L, w.zbot, 32.24, holes)
w.trim.box(w.L / 2 - 1.3, w.L / 2 + 1.3, 0, 0.5, gp + 2.95, gp + 3.25, TC, "FTDLR")   # door hood
eave(w, 0, w.L, 32.24, ret=(True, True), depth=0.5)
finish(w, "FACADE_NORTH")

# east faces (low side, grade 5.7-14.8): paired windows per bay, every row that clears the grade
for nm, rect, side, nb in (("StudioES", SSr, "E", 5), ("StudioEN", (SNr[0], SNr[1], SNr[2], NS["V_N_STRIP"]), "E", 5),
                           ("StudioJog", SNr, "S", 1)):
    w = Wall(nm, rect, side)
    holes = []
    if nm == "StudioJog":
        pairs = [w.u(413.8) - 0.85, w.u(413.8) + 0.85]
        lv = ("L1", "L2", "L3", "L4")
    else:
        pairs = [u + d for u in bays(0, w.L, nb) for d in (-0.85, 0.85)]
        lv = ROW_ALL
    stack(w, "FACADE_EAST", nm, pairs, holes, wd=1.3, levels=lv, attic=False)
    fit_row(w, "FACADE_EAST", nm + "A", pairs, 1.0, 29.6, 0.7, 2, 1, holes, sill=False)
    zb = 12.3 if nm == "StudioJog" else w.zbot
    skin(w.mb, 0, w.L, zb, 31.9, holes)
    courses(w, 0, w.L)
    eave(w, 0, w.L, 31.9, ret=(True, True), depth=0.5)
    finish(w, "FACADE_EAST")

# ================================================================== Intelligent Workplace (rooftop pavilion, ROOFS)
# Steel-and-glass studio on the studio wing's roof (the lidar's "low hip + sawtooth rows"), seen from the north-east
# (Street View Nov 2017): glazed walls set back behind the masonry cornice, light steel frame.
UW, UES, UEN, VS, VJ, VN = NS["U_NW_W"], NS["U_NW_E_S"], NS["U_NW_E_N"], NS["V_NW_S"], NS["V_NW_JOG"], NS["V_NW_N"]
IWO = 0.28                                          # glass clear of the massing brick (review defect 5)
iw_glass("F_IW_W", (UW, VN), (UW, VS), 31.44, 34.1, IWO, "ROOFS")
iw_glass("F_IW_N", (UEN, VN), (UW, VN), 31.94, 34.1, IWO, "ROOFS")
iw_glass("F_IW_S", (UW, VS), (UES, VS), 32.04, 34.1, IWO, "ROOFS")
iw_glass("F_IW_ES", (UES - D, VS), (UES - D, VJ), 31.9, 34.1, IWO, "ROOFS")
iw_glass("F_IW_EN", (UEN - D, VJ - 0.2 + D), (UEN - D, VN), 31.9, 34.1, IWO, "ROOFS")
iw_glass("F_IW_Jog", (UES - D, VJ - 0.2 + D), (UEN - D, VJ - 0.2 + D), 31.9, 34.1, IWO, "ROOFS")

# north gable over the studio wing's north end (review defect 11: was a bare massing box): the IW's glass and steel
# on its three free faces (massing set back 0.3 m behind the glass), a copper eave band and a metal roof
GB = (404.2, 409.6, VN - 0.2, NS["V_N_STRIP"])
inset("M_Studio_NorthGable", GB, "NEW", d=0.3)
_gb = bpy.data.objects["M_Studio_NorthGable"].data
for i, m in enumerate(_gb.materials):
    if m is not None and m.name == "MAT_RoofMembrane":
        _gb.materials[i] = bpy.data.materials["MAT_MetalRoof"]
for nm, p0, p1 in (("N", (GB[1], GB[3]), (GB[0], GB[3])), ("E", (GB[1], GB[2]), (GB[1], GB[3])),
                   ("W", (GB[0], GB[3]), (GB[0], GB[2]))):
    iw_glass("F_IW_Gable" + nm, p0, p1, 31.94, 35.3, 0.0, "ROOFS", cap_back=-0.3, cap_mat=COPPER, cap_h=0.4)

# ---- signs
print("signs:", SIGNS)
tris = 0
for c in bpy.data.collections[PARENT].children_recursive:
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render:
            n = sum(len(p.vertices) - 2 for p in o.data.polygons)
            for md in o.modifiers:
                if md.type == "ARRAY":
                    n *= md.count
            tris += n
print("facades built, approx visual tris", tris)
bpy.ops.wm.save_mainfile()
