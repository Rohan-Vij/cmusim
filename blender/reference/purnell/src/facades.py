"""Purnell Center for the Arts: PASS 2, facades + roofs. Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/purnell.blend \
        --python blender/reference/purnell/src/facades.py

Idempotent: it first re-runs massing.py (rebuilds PURNELL_MASSING from the lidar numbers), then edits the massing
(wall insets, arcade / loggia cuts, materials) and rebuilds the child collections PURNELL_FACADE_{EAST,SOUTH,WEST,
NORTH}, PURNELL_ROOFS and PURNELL_WINDOW_DETAIL from scratch. Saves the .blend.

Frame: X east, Y north, Z = NAVD88 - 272. Plan numbers are in grid G (u along TH = -15.6 deg, v 90 deg further),
see massing.py / NOTES.md. Each facade wall is a Wall(p0, p1) in world xy: local u along p0->p1, w outward,
z world. The lidar roof edge is the cornice / eave edge; the brick face sits CP (cornice projection) inside it and
the massing behind the D-thick brick skin is inset by CP + D, so windows get a real reveal.

Imagery (Street View 2013 / 2017 + a 2015 photosphere, reference only, not saved): buff brick on a light cast-stone
base, dark-green steel window frames, a two-storey brick-pier arcade along the whole Cut front, a one-storey loggia
on the Forbes end, a three-tier rotunda (ground openings / two-storey windows / attic lights) under a thin dark
eave, glazed green oriels on the east and west pavilion gable ends, light grey standing-seam gable roofs.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(bpy.data.filepath).resolve().parents[1]     # the checkout that holds blender/purnell.blend
SRC = ROOT / "blender/reference/purnell/src"
exec(open(SRC / "massing.py").read(), {"__name__": "__purnell_massing__"})     # fresh massing every run

TH = -15.6
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


REF = json.load(open(ROOT / "blender/reference/purnell/ref.json"))
DEM = REF["dem"]


def ground(x, y):
    fx, fy = (x - DEM["x0"]) / DEM["cell"] - 0.5, (y - DEM["y0"]) / DEM["cell"] - 0.5
    i, j = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - i, fy - j
    nx, ny, z = DEM["nx"], DEM["ny"], DEM["z"]

    def g(a, b):
        a, b = min(max(a, 0), nx - 1), min(max(b, 0), ny - 1)
        return z[b * nx + a]
    return (g(i, j) * (1 - tx) * (1 - ty) + g(i + 1, j) * tx * (1 - ty) + g(i, j + 1) * (1 - tx) * ty
            + g(i + 1, j + 1) * tx * ty)


def groundG(u, v):
    return ground(*W(u, v))


# ------------------------------------------------------------------ constants (lidar + imagery)
CP = 0.35          # cornice projection beyond the brick face (flat-roof ranges, rotunda)
CPG = 0.60         # eave / rake overhang of the pavilion gables
D = 0.30           # brick skin depth = window reveal
L1 = 17.6          # main floor: Cut lawn grade, Pausch Bridge deck, rotunda lobby
FL = dict(LL2=8.6, LL1=13.1, L1=L1, L2=22.3, L3=26.9)
ARC_TOP = 26.0     # Cut arcade soffit (two storeys; imagery: piers about 60 % of the 14 m front)
ARC_D = 4.8        # arcade depth behind the brick face (1.3 m piers + 3.5 m walk; Street View pano inside it)
UE, V_N = 227.8, -62.2

# ------------------------------------------------------------------ materials
def mat(name, rgb, rough, metal=0.0, cull=True, alpha=None):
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


mat("MAT_BuffBrick", (0.74, 0.65, 0.50), 0.85)                 # buff / cream brick (all elevations)
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.7)                  # base course, pier bases, bands, cornices, sills
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)           # dark green steel window + oriel frames
mat("MAT_Soffit", (0.20, 0.25, 0.22), 0.7)                     # eave fascia / undersides, oriel caps (dark green-grey)
mat("MAT_SoffitLight", (0.86, 0.84, 0.78), 0.8)                # arcade + loggia ceilings (light plaster)
mat("MAT_Glass", (0.10, 0.14, 0.18), 0.06, 0.25, cull=False)   # dark vision glass (shared values)
mat("MAT_GlassLight", (0.38, 0.50, 0.52), 0.05, 0.2, cull=False)  # oriel glazing (reads light green in imagery)
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.9)
mat("MAT_MetalPanel", (0.62, 0.64, 0.66), 0.45, 0.5)
mat("MAT_Louvre", (0.42, 0.44, 0.45), 0.5, 0.4)
mat("MAT_SignBanner", (0.78, 0.16, 0.17), 0.8)                 # red "Carnegie Mellon University Drama" banner
mat("MAT_DoorGreen", (0.12, 0.24, 0.19), 0.5)                  # painted steel service doors
# [review 9] the Chosky stage house reads pale grey-white and smooth in every Google oblique, clearly lighter than
# the buff brick below it (~#CFCBC2); the parapet band and courses are a slightly darker tone
mat("MAT_StageHouseRender", (0.81, 0.80, 0.76), 0.8)
mat("MAT_StageHouseTrim", (0.70, 0.69, 0.66), 0.75)
for n in ("MAT_RoofMembrane", "MAT_MetalRoof", "MAT_SkylightGlass"):
    assert n in bpy.data.materials, n

# ------------------------------------------------------------------ collections
PARENT = bpy.data.collections["PURNELL"]
MASS = bpy.data.collections["PURNELL_MASSING"]


def fresh(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        PARENT.children.link(c)
    for o in list(c.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    return c


CE, CS, CW, CN = (fresh(f"PURNELL_FACADE_{s}") for s in ("EAST", "SOUTH", "WEST", "NORTH"))
CR = fresh("PURNELL_ROOFS")
CD = fresh("PURNELL_WINDOW_DETAIL")       # glass, frames, mullions, sills: never collide
for me in [m for m in bpy.data.meshes if m.name.startswith(("PM_", "PF_")) and m.users == 0]:
    bpy.data.meshes.remove(me)
for me in [m for m in bpy.data.meshes if m.name.startswith("PM_")]:
    me.name = me.name + "_old"            # module meshes are rebuilt (users are gone after fresh())


# ------------------------------------------------------------------ mesh builder (wall-local coords)
def V(u, w, z):
    return Vector((u, -w, z))


class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [V(*p) for p in pts]
        N = V(*nrm)
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR", mt=None, md=None):
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), mt or m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), md or m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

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


class Wall:
    def __init__(s, name, p0, p1):
        s.name = name
        s.p0 = Vector((p0[0], p0[1], 0.0))
        s.p1 = Vector((p1[0], p1[1], 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb = MB()

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def grade(s, u, w=1.5):
        return ground(*s.xy(u, w))

    def grade_min(s, u0, u1, w=1.5, step=1.0):
        n = max(1, int((u1 - u0) / step))
        return min(s.grade(u0 + (u1 - u0) * i / n, w) for i in range(n + 1))


def GWall(name, a, b, out):
    """Wall from G point a to b; flipped so that its outward normal matches the G direction `out`."""
    w = Wall(name, W(*a), W(*b))
    o = Vector((*W(*out), 0.0))
    if w.n.dot(o) < 0:
        w = Wall(name, W(*b), W(*a))
    return w


OBJS = []


def emit(wall, mb, suffix, coll, collide=True):
    if not mb.f:
        return None
    name = f"PF_{wall.name}_{suffix}"
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll.objects.link(ob)
    ob.matrix_world = wall.M
    if not collide:
        ob["cm_collide"] = 0
    OBJS.append(ob)
    return ob


# ------------------------------------------------------------------ elements
def skin(mb, ua, ub, z0, z1, holes, m="MAT_BuffBrick", top_cap=True, jamb=None):
    """Brick skin, outer face at w=0, D thick, rectangular holes (u0, u1, za, zb). Jambs, heads and sills in the
    reveal use `jamb` (default: the skin material)."""
    jm = jamb or m
    H = [(max(h[0], ua), min(h[1], ub), max(h[2], z0), min(h[3], z1)) for h in holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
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
        if a > ua + 1e-4:
            mb.face([(a, 0, za), (a, -D, za), (a, -D, zb), (a, 0, zb)], (1, 0, 0), jm)
        if b < ub - 1e-4:
            mb.face([(b, 0, za), (b, -D, za), (b, -D, zb), (b, 0, zb)], (-1, 0, 0), jm)
        if zb < z1 - 1e-4:
            mb.face([(a, 0, zb), (b, 0, zb), (b, -D, zb), (a, -D, zb)], (0, 0, -1), jm)
        if za > z0 + 1e-4:
            mb.face([(a, 0, za), (b, 0, za), (b, -D, za), (a, -D, za)], (0, 0, 1), jm)
    if top_cap:
        mb.face([(ua, 0, z1), (ub, 0, z1), (ub, -D, z1), (ua, -D, z1)], (0, 0, 1), m)


def two_tone(mb, ua, ub, z0, zb, z1, holes, base="MAT_CastStone", body="MAT_BuffBrick"):
    """Cast-stone base course up to zb, brick above."""
    if zb > z0:
        skin(mb, ua, ub, z0, zb, holes, base, top_cap=False)
    skin(mb, ua, ub, max(z0, zb), z1, holes, body, top_cap=True)


def band(mb, u0, u1, z0, z1, proud=0.08, m="MAT_CastStone"):
    mb.box(u0, u1, -0.02, proud, z0, z1, m, "FTD")


def cornice(mb, u0, u1, ztop, h=0.55, back=-D - 0.45, proj=CP, m="MAT_CastStone", under="MAT_Soffit"):
    """Projecting cornice: outer edge at w=proj (= the lidar roof edge), top flush with the roof."""
    mb.box(u0, u1, back, proj, ztop - h, ztop, m, "FTDLR", mt="MAT_CastStone", md=under)
    mb.box(u0, u1, -0.02, 0.12, ztop - h - 0.25, ztop - h, m, "FD")          # bed moulding


# ------------------------------------------------------------------ window / door modules (shared mesh data)
def win_mod(Wd, H, cols=2, rows=2, g=-0.16, glass="MAT_Glass", sill=True, surface=False):
    """Steel window: glass plane at w=g, dark green frame + mullion grid, cast-stone sill.
    surface=True: for walls without a reveal (glass just proud of the wall plane)."""
    key = f"PM_Win_{Wd:.2f}x{H:.2f}_{cols}x{rows}{'_s' if surface else ''}{'_L' if glass != 'MAT_Glass' else ''}"
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    if surface:
        g = 0.03
    mb = MB()
    fm = "MAT_WindowFrameGreen"
    fw, fd = 0.08, 0.07
    mb.rect_w(0, Wd, 0, H, g, 1, glass)
    mb.box(0, fw, g, g + fd, 0, H, fm, "FR")
    mb.box(Wd - fw, Wd, g, g + fd, 0, H, fm, "FL")
    mb.box(0, Wd, g, g + fd, H - fw, H, fm, "FD")
    mb.box(0, Wd, g, g + fd, 0, fw, fm, "FT")
    for i in range(1, cols):
        x = Wd * i / cols
        mb.box(x - 0.03, x + 0.03, g, g + fd * 0.8, fw, H - fw, fm, "FLR")
    for j in range(1, rows):
        zz = H * j / rows
        mb.box(fw, Wd - fw, g, g + fd * 0.8, zz - 0.03, zz + 0.03, fm, "FTD")
    if sill:
        w0 = -0.02 if surface else -D + 0.02
        # [review 12] sill top 12 mm above the reveal floor (was coplanar with the skin's reveal face)
        mb.box(-0.05, Wd + 0.05, w0, 0.06, -0.08, 0.012, "MAT_CastStone", "FTLR")
    return mb.mesh(key)


def door_mod(Wd, H, leaves=2, transom=0.6, g=-0.22, solid=False, surface=False):
    key = f"PM_Door_{Wd:.2f}x{H:.2f}_{leaves}{'_solid' if solid else ''}{'_s' if surface else ''}"
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    if surface:
        g = 0.03
    mb = MB()
    fm = "MAT_WindowFrameGreen"
    mb.rect_w(0, Wd, 0, H - transom, g, 1, "MAT_DoorGreen" if solid else "MAT_Glass")
    if transom > 0:
        mb.rect_w(0, Wd, H - transom, H, g, 1, "MAT_Glass")
        mb.box(0, Wd, g, g + 0.08, H - transom - 0.05, H - transom + 0.05, fm, "FTD")
    mb.box(0, 0.09, g, g + 0.08, 0, H, fm, "FR")
    mb.box(Wd - 0.09, Wd, g, g + 0.08, 0, H, fm, "FL")
    mb.box(0, Wd, g, g + 0.08, H - 0.09, H, fm, "FD")
    for i in range(1, leaves):
        x = Wd * i / leaves
        mb.box(x - 0.04, x + 0.04, g, g + 0.08, 0, H - transom, fm, "FLR")
    if not solid:
        mb.box(0.09, Wd - 0.09, g, g + 0.06, 0.0, 0.25, fm, "FT")             # kick rail
    return mb.mesh(key)


def place(wall, me, u0, z, coll, n=1, step=None, w=0.0, tag="win"):
    ob = bpy.data.objects.new(f"PF_{wall.name}_{tag}_{u0:.1f}_{z:.1f}", me)
    coll.objects.link(ob)
    ob.matrix_world = wall.M @ Matrix.Translation(V(u0, w, z))
    ob["cm_collide"] = 0
    if n > 1:
        a = ob.modifiers.new("Array", "ARRAY")
        a.count = n
        a.use_relative_offset = False
        a.use_constant_offset = True
        a.constant_offset_displace = (step, 0, 0)
    OBJS.append(ob)
    return ob


def punched(wall, holes, u0, z, Wd, H, n=1, step=None, cols=2, rows=2, glass="MAT_Glass"):
    """Window(s) in a skin: hole + module (array of n at `step`)."""
    me = win_mod(Wd, H, cols, rows, glass=glass)
    place(wall, me, u0, z, CD, n, step)
    for k in range(n):
        a = u0 + k * (step or 0)
        holes.append((a, a + Wd, z, z + H))


# ------------------------------------------------------------------ massing edits
MO = bpy.data.objects
for o in MASS.objects:                      # buff brick everywhere the massing still shows
    for s in o.material_slots:
        if s.material and s.material.name == "MAT_Stone":
            s.material = bpy.data.materials["MAT_BuffBrick"]


def set_mats(ob, mapping):
    for sl in ob.material_slots:
        if sl.material and sl.material.name in mapping:
            sl.material = bpy.data.materials[mapping[sl.material.name]]


set_mats(MO["M_FlyTower"], {"MAT_BuffBrick": "MAT_StageHouseRender"})
set_mats(MO["M_FlyTower_Parapet"], {"MAT_BuffBrick": "MAT_StageHouseTrim"})
# [review 10d] the south-bar ridge strip is a dark glazed skylight (0 / 315 deg obliques): glass on its top and long
# faces, metal on the two short ends
_rg = MO["M_SouthBar_Ridge"].data
if "MAT_SkylightGlass" not in [m.name for m in _rg.materials]:
    _rg.materials.append(bpy.data.materials["MAT_SkylightGlass"])
_gi = [m.name for m in _rg.materials].index("MAT_SkylightGlass")
for _p in _rg.polygons:
    _nu = abs(_p.normal.x * C_ + _p.normal.y * S_)        # component along G-u (the short ends)
    if _p.normal.z > 0.5 or (abs(_p.normal.z) < 0.5 and _nu < 0.5):
        _p.material_index = _gi


def top_ring(ob):
    me = ob.data
    top = max(me.polygons, key=lambda p: (p.normal.z, p.center.z))
    return list(top.vertices)


def inset_edges(ob, edges, tol=0.08):
    """Move vertical faces of a prism inward. edges: [((u,v) a, (u,v) b, d)] in G (either order)."""
    me = ob.data
    ring = top_ring(ob)
    xy = [me.vertices[i].co.xy.copy() for i in ring]
    n = len(ring)
    off = [0.0] * n
    for a, b, d in edges:
        A, B = Vector(W(*a)), Vector(W(*b))
        hit = False
        for k in range(n):
            p, q = xy[k], xy[(k + 1) % n]
            if ((p - A).length < tol and (q - B).length < tol) or ((p - B).length < tol and (q - A).length < tol):
                off[k] = d
                hit = True
        assert hit, (ob.name, a, b)

    def line(i):
        p, q = xy[i], xy[(i + 1) % n]
        t = (q - p).normalized()
        nn = Vector((t.y, -t.x))
        return nn, nn.dot(p) - off[i]

    new = []
    for k in range(n):
        a = (k - 1) % n
        n1, c1 = line(a)
        n2, c2 = line(k)
        det = n1.x * n2.y - n1.y * n2.x
        if abs(det) < 1e-6:
            new.append(xy[k] - n2 * max(off[a], off[k]))
        else:
            new.append(Vector(((c1 * n2.y - c2 * n1.y) / det, (n1.x * c2 - n2.x * c1) / det)))
    for v in me.vertices:
        k = min(range(n), key=lambda i: (xy[i] - v.co.xy).length)
        if (xy[k] - v.co.xy).length < 1e-4:
            v.co.x, v.co.y = new[k]
    me.update()


def inset_gable(ob, uu, vv, d, ridge_v, eave, ridge):
    """Gable prism: move the wall planes at u=uu[i] / v=vv[i] inward by d (G coords), and lift eave vertices on a
    moved v-plane onto the original roof plane (so the roof shell above stays the lidar roof)."""
    me = ob.data
    for v in me.vertices:
        u_, v_ = G(v.co.x, v.co.y)
        for U0, sgn in uu:
            if abs(u_ - U0) < 0.05:
                u_ += sgn * d
        for V0, sgn in vv:
            if abs(v_ - V0) < 0.05:
                v_ += sgn * d
                if abs(v.co.z - eave) < 0.05:
                    v.co.z = eave + d * (ridge - eave) / abs(ridge_v - V0)
        v.co.x, v.co.y = W(u_, v_)
    me.update()


def scale_xy(ob, c, k):
    cx, cy = W(*c)
    for v in ob.data.vertices:
        v.co.x = cx + (v.co.x - cx) * k
        v.co.y = cy + (v.co.y - cy) * k
    ob.data.update()


def bool_cut(target, wall, u0, u1, w0, w1, z0, z1, mats):
    """Difference with a box given in wall frame; mats: face of the cavity -> material (T = ceiling, B = back...)."""
    mb = MB()
    for side in "FBTDLR":                      # cutter face -> cavity face (T = ceiling, B = back wall)
        mb.box(u0, u1, w0, w1, z0, z1, mats.get(side, "MAT_BuffBrick"), side)
    me = mb.mesh("PF_tmp_cutter")
    cut = bpy.data.objects.new("PF_tmp_cutter", me)
    bpy.context.scene.collection.objects.link(cut)
    cut.matrix_world = wall.M
    mod = target.modifiers.new("pf_cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cut
    mod.material_mode = "TRANSFER"
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(deps)
    new = bpy.data.meshes.new_from_object(ev, depsgraph=deps)
    old = target.data
    target.modifiers.remove(mod)
    nm = old.name
    target.data = new
    bpy.data.meshes.remove(old)
    new.name = nm
    bpy.data.objects.remove(cut)
    bpy.data.meshes.remove(me)


DI = CP + D            # flat-range inset
DG = CPG + D           # gable-pavilion inset
inset_edges(MO["M_EastRange"], [((208.9, V_N), (UE, V_N), DI), ((UE, V_N), (UE, -140.3), DI)])
inset_edges(MO["M_MainBlock"], [((177.5, -85.25), (177.5, -136.75), DI)])
inset_gable(MO["M_SWPavilion"], [(177.5, +1)], [(-148.8, +1)], DG, -142.75, 35.40, 36.95)
inset_gable(MO["M_SEPavilion"], [(232.3, -1)], [(-148.75, +1)], DG, -144.5, 31.47, 32.95)
ROT_C = (206.65, -146.7)
R_LO, R_UP = 14.95, 8.8
scale_xy(MO["M_RotundaLower"], ROT_C, (R_LO - DI) / R_LO)
scale_xy(MO["M_RotundaUpper"], ROT_C, (R_UP - DI) / R_UP)

# east oriel (SE pavilion gable end): imagery shows a two-storey green glass box on two stone piers, above the
# ground storey. Lidar top 27.97 (cap). Massing box -> glass box 22.0..27.6 from the wall face; cap separately.
eb = MO["M_SEPav_EastBay"]
for v in eb.data.vertices:
    u_, v_ = G(v.co.x, v.co.y)
    if abs(u_ - 232.2) < 0.05:
        u_ = 232.3 - DG - 0.05
    v.co.x, v.co.y = W(u_, v_)
    v.co.z = 22.0 if v.co.z < 26 else 27.55
eb.data.materials.clear()
eb.data.materials.append(bpy.data.materials["MAT_GlassLight"])
for p in eb.data.polygons:
    p.material_index = 0

# ================================================================== EAST: the Cut front (arcade)
CUT_N = V_N - CP                     # north brick face line (v)
wE = GWall("E_Cut", (UE - CP, -140.3), (UE - CP, CUT_N), (1, 0))
LE = wE.L
NB = 16                              # arcade bays (17 piers; Street View 2017 + 2015 photosphere)
PW = 1.30                            # pier width = depth
pier_c = [PW / 2 + i * (LE - PW) / NB for i in range(NB + 1)]
G_CUT = 17.45
bool_cut(MO["M_EastRange"], wE, -0.05, LE + 0.8, -ARC_D, 0.6, G_CUT - 0.6, ARC_TOP,
         {"T": "MAT_SoffitLight", "B": "MAT_BuffBrick", "D": "MAT_Concrete", "L": "MAT_BuffBrick", "R": "MAT_BuffBrick"})
mb = wE.mb
holes = [(-0.01, LE + 0.01, G_CUT - 1.0, ARC_TOP)]
bay = (LE - PW) / NB
for i in range(NB):                                     # attic storey: two windows per bay over the arcade
    c = (pier_c[i] + pier_c[i + 1]) / 2
    for du in (-1.45, 0.25):
        punched(wE, holes, c + du, 27.55, 1.2, 2.0, cols=1, rows=2)
skin(mb, 0, LE, G_CUT - 1.0, 31.47 - 0.55, holes)
cornice(mb, -0.3, LE + CP, 31.47)
band(mb, 0, LE, ARC_TOP - 0.45, ARC_TOP, 0.10)              # cast-stone architrave over the piers
band(mb, 0, LE, 27.25, 27.40, 0.06)                          # attic sill course
for c in pier_c:                                            # brick piers on a cast-stone base, stone capital
    a, b = c - PW / 2, c + PW / 2
    g0 = wE.grade(c, 1.0)
    mb.box(a, b, -PW, 0.0, g0 - 0.5, g0 + 1.1, "MAT_CastStone", "FBLR")
    mb.box(a, b, -PW, 0.0, g0 + 1.1, ARC_TOP - 0.75, "MAT_BuffBrick", "FBLR")
    mb.box(a - 0.06, b + 0.06, -PW - 0.06, 0.06, ARC_TOP - 0.75, ARC_TOP - 0.45, "MAT_CastStone", "FBLRD")
    mb.box(a - 0.03, b + 0.03, -PW - 0.03, 0.03, g0 + 1.1, g0 + 1.25, "MAT_CastStone", "FBLRT")
emit(wE, mb, "Skin", CE)
# arcade back wall (w = -ARC_D): door / window pairs per bay, surface-mounted (the back wall is the massing face)
wB = Wall("E_CutBack", wE.xy(0, -ARC_D), wE.xy(LE, -ARC_D))
mbB = MB()
for i in range(NB):
    c = (pier_c[i] + pier_c[i + 1]) / 2
    if i in (2, 6, 10, 13):                              # entrances (Cut doors; banner bays have doors too)
        place(wB, door_mod(2.0, 3.2, 2, 0.7, surface=True), c - 1.0, L1 - 0.15, CD, tag="door")
    elif i % 2:
        place(wB, door_mod(1.0, 2.3, 1, 0, solid=True, surface=True), c - 0.5, L1 - 0.15, CD, tag="sdoor")
    else:
        place(wB, win_mod(2.0, 2.6, 2, 2, surface=True), c - 1.0, 18.4, CD, tag="win")
    place(wB, win_mod(1.6, 2.2, 2, 2, surface=True), c - 0.8, 22.8, CD, tag="win2")
    mbB.box(c - 1.3, c + 1.3, -0.02, 0.04, 21.6, 22.1, "MAT_CastStone", "FTD")   # recessed panel band
emit(wB, mbB, "Bands", CE, collide=False)

# ---- SE pavilion east gable end (Cut, 105.6 deg): oriel on two piers, red Drama banner, raking eave
wSE = GWall("E_SEPavEnd", (232.3 - CPG, -148.75 + CPG), (232.3 - CPG, -140.3), (1, 0))
mb = wSE.mb
# wall-local u from v=-148.15 (south) to -140.3 (north) -> v = -148.15 + u
vU = lambda v: v - (-148.75 + CPG)
g0 = wSE.grade_min(0, wSE.L)
ze_s = 31.47 + CPG * (32.95 - 31.47) / 4.25          # eave lifted onto the roof plane at the inset line
holes = []
ou0, ou1 = vU(-146.5), vU(-142.5)
holes.append((ou0 + 0.9, ou1 - 0.9, L1 - 0.1, 21.2))          # entrance between the oriel piers
place(wSE, door_mod(ou1 - ou0 - 1.8, 3.3, 2, 0.8), ou0 + 0.9, L1 - 0.1, CD, tag="door")
punched(wSE, holes, vU(-141.95), 22.8, 1.1, 2.4, cols=1, rows=2)
punched(wSE, holes, vU(-141.95), 18.4, 1.1, 2.4, cols=1, rows=2)
two_tone(mb, 0, wSE.L, g0 - 0.6, g0 + 1.1, 31.47, holes)
# gable triangle above the eave line (to the roof plane)
zr = 32.95
mb.face([(0, 0, 31.47), (wSE.L, 0, 31.47), (vU(-144.5), 0, zr - 0.02), (0, 0, ze_s)], (0, 1, 0), "MAT_BuffBrick")
band(mb, 0, wSE.L, 21.25, 21.55, 0.08)
# oriel piers + cap + mullion grid
for a in (ou0, ou1 - 0.9):                       # two square stone piers under the oriel's front corners
    mb.box(a, a + 0.9, 1.9, 2.8, g0 - 0.5, 21.75, "MAT_CastStone", "FBLR")
emit(wSE, mb, "Skin", CE)
mbo = MB()
ow0, ow1 = 0.0, 232.2 + 2.3 - (232.3 - CPG)     # oriel outer face (lidar 234.5)
for k in range(5):                                # front face: 4 lights wide, 4 high
    x = ou0 + (ou1 - ou0) * k / 4
    mbo.box(x - 0.05, x + 0.05, ow1, ow1 + 0.08, 22.0, 27.55, "MAT_WindowFrameGreen", "FLR")
for zz in (22.0, 23.4, 24.8, 26.2, 27.5):
    mbo.box(ou0, ou1, ow1, ow1 + 0.07, zz - 0.04, zz + 0.04, "MAT_WindowFrameGreen", "FTD")
    for uu in (ou0, ou1):
        mbo.box(uu - 0.04, uu + 0.04, ow0, ow1, zz - 0.04, zz + 0.04, "MAT_WindowFrameGreen", "LRT")
for uu in (ou0, ou1):
    for ww in (0.8, 1.6):
        mbo.box(uu - 0.04, uu + 0.04, ww - 0.04, ww + 0.04, 22.0, 27.55, "MAT_WindowFrameGreen", "LRF")
emit(wSE, mbo, "OrielFrame", CD, collide=False)
mbc = MB()
mbc.box(ou0 - 0.25, ou1 + 0.25, -0.1, ow1 + 0.25, 27.55, 27.97, "MAT_Soffit", "FTDLR")      # oriel cap (lidar 27.97)
mbc.box(ou0 - 0.1, ou1 + 0.1, -0.1, ow1 + 0.1, 21.75, 22.0, "MAT_Soffit", "FDLR")           # oriel base plate
emit(wSE, mbc, "OrielCap", CE)
# SIGN_1: red vertical banner south of the oriel (Street View 2017, 3D imagery 2026)
sw = Wall("SIGN", wSE.xy(vU(-148.0), 0.12), wSE.xy(vU(-146.75), 0.12))
mbs = MB()
mbs.box(0, sw.L, -0.04, 0.0, 19.0, 28.4, "MAT_SignBanner", "FBTDLR")
sg = bpy.data.objects.new("SIGN_1", mbs.mesh("SIGN_1"))
CE.objects.link(sg)
sg.matrix_world = sw.M
sg["text"] = "Carnegie Mellon University Drama"
sg["cm_collide"] = 0
# SE pavilion short north face (u 227.8 -> 232.3 at v -140.3), seen at the south end of the arcade
wSN = GWall("E_SEPavN", (UE - CP, -140.3), (232.3 - CPG, -140.3), (0, 1))
mb = wSN.mb
band(mb, 0, wSN.L, 21.25, 21.55, 0.06)
emit(wSN, mb, "Bands", CE)

# ================================================================== SOUTH: SE pavilion, rotunda, SW pavilion
# ---- SE pavilion south face (exposed u 221.5 -> 232.3)
wSS = GWall("S_SEPav", (215.1, -148.75 + CPG), (232.3 - CPG, -148.75 + CPG), (0, -1))
mb = wSS.mb
ua_vis = 221.3 - 215.1
g0 = wSS.grade_min(ua_vis, wSS.L)
holes = []
# [undercroft] The Cut arcade runs on through the SE pavilion's ground storey to the plaza in front of the rotunda
# (OSM footway 506453531, covered = colonnade, at G u 223.5; Street View 2013 / 2017: a one-storey opening the width of
# the arcade walk with one round column in it). It replaces the glazed entrance bay drawn here before. The cavity and
# its floor are added in fixes.py. Tall two-storey windows above, ground window east.
PAV_U0, PAV_U1 = UE - CP - ARC_D, UE - CP       # arcade back-wall line .. pier face (G u 222.65 .. 227.45)
PAV_FL, PAV_TOP = 17.64, 21.2                   # passage floor (DEM under it up to 17.60) and soffit
ent0, ent1 = PAV_U0 - 215.1, PAV_U1 - 215.1
holes.append((ent0, ent1, PAV_FL, PAV_TOP))
_cu = (ent0 + ent1) / 2                         # round column in the mouth (concrete, ~0.6 m)
for k in range(12):
    a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
    p0 = (_cu + 0.3 * math.cos(a0), -0.2 + 0.3 * math.sin(a0))
    p1 = (_cu + 0.3 * math.cos(a1), -0.2 + 0.3 * math.sin(a1))
    am_ = (a0 + a1) / 2
    mb.face([(p0[0], p0[1], PAV_FL), (p1[0], p1[1], PAV_FL), (p1[0], p1[1], PAV_TOP - 0.2), (p0[0], p0[1], PAV_TOP - 0.2)],
            (math.cos(am_), math.sin(am_), 0), "MAT_CastStone")
mb.box(_cu - 0.4, _cu + 0.4, -0.6, 0.2, PAV_TOP - 0.2, PAV_TOP - 0.01, "MAT_CastStone", "FBLRD")    # capital
mb.box(_cu - 0.38, _cu + 0.38, -0.58, 0.18, PAV_FL - 0.1, PAV_FL + 0.25, "MAT_CastStone", "FBLRT")  # plinth
for uc in (223.9, 229.0):
    punched(wSS, holes, uc - 215.1 - 0.8, 22.6, 1.6, 6.0, cols=2, rows=4)
punched(wSS, holes, 228.2 - 215.1, 18.3, 1.6, 2.6, cols=2, rows=2)
two_tone(mb, ua_vis, wSS.L, g0 - 0.6, g0 + 1.1, 31.47 + CPG * (32.95 - 31.47) / 4.25, holes)
band(mb, ua_vis, wSS.L, 21.4, 21.7, 0.08)
mb.box(ent0 - 0.3, ent1 + 0.3, -D, 0.5, PAV_TOP - 0.02, 21.75, "MAT_CastStone", "FTDLR")   # passage lintel
emit(wSS, mb, "Skin", CS)


# ---- pavilion roof shells (lidar planes, overhang = CPG) with fascia + soffit
def gable_shell(name, u0, u1, v0, v1, ze, zr, rv, coll, grow=None):
    """Roof shell on the lidar planes (+3 cm): metal top, dark soffit underside and fascia boards round the edge.
    grow: {"u0"|"u1"|"v0"|"v1": d} pushes that edge outward by d. [review 8] used on the edges whose wall below is
    not inset, so the fascia no longer sits in the wall plane (z-fight)."""
    g = grow or {}
    u0, u1, v0, v1 = u0 - g.get("u0", 0), u1 + g.get("u1", 0), v0 - g.get("v0", 0), v1 + g.get("v1", 0)
    T = 0.18
    P = lambda u, v, z: Vector((*W(u, v), z))
    verts, faces, mi = [], [], []
    cen = Vector((*W((u0 + u1) / 2, (v0 + v1) / 2), (ze + zr) / 2))

    def poly(pts, m, want):
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if (want == "up" and n.z < 0) or (want == "down" and n.z > 0) or                 (want == "out" and n.dot(sum(pts, Vector()) / len(pts) - cen) < 0):
            pts = pts[::-1]
        i = len(verts)
        verts.extend(pts)
        faces.append(tuple(range(i, i + len(pts))))
        mi.append(m)
    slopes = (((v0, ze), (rv, zr)), ((rv, zr), (v1, ze)))
    for (va, za), (vb, zb) in slopes:
        poly([P(u0, va, za + 0.03), P(u1, va, za + 0.03), P(u1, vb, zb + 0.03), P(u0, vb, zb + 0.03)], 0, "up")
        poly([P(u0, va, za - T), P(u1, va, za - T), P(u1, vb, zb - T), P(u0, vb, zb - T)], 1, "down")
    for va, za in ((v0, ze), (v1, ze)):
        poly([P(u0, va, za + 0.03), P(u1, va, za + 0.03), P(u1, va, za - T - 0.1), P(u0, va, za - T - 0.1)], 1, "out")
    for uu in (u0, u1):
        for (va, za), (vb, zb) in slopes:
            poly([P(uu, va, za + 0.03), P(uu, vb, zb + 0.03), P(uu, vb, zb - T - 0.1), P(uu, va, za - T - 0.1)], 1, "out")
    me = bpy.data.meshes.new(f"PF_{name}")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(bpy.data.materials["MAT_MetalRoof"])
    me.materials.append(bpy.data.materials["MAT_Soffit"])
    for p, m in zip(me.polygons, mi):
        p.material_index = m
    me.update()
    ob = bpy.data.objects.new(f"PF_{name}", me)
    coll.objects.link(ob)
    OBJS.append(ob)
    return ob


gable_shell("Roof_SWPav", 177.5, 195.1, -148.8, -136.75, 35.40, 36.95, -142.75, CR, grow={"v1": 0.03, "u1": 0.03})
gable_shell("Roof_SEPav", 215.1, 232.3, -148.75, -140.3, 31.47, 32.95, -144.5, CR, grow={"v1": 0.03, "u0": 0.03})


def seams(name, u0, u1, v0, v1, ze, zr, rv, step=1.2):
    """Standing-seam ribs (one rib mesh, Array along G-u), on both slopes."""
    mb = MB()
    for (va, za), (vb, zb) in (((v0, ze), (rv, zr)), ((rv, zr), (v1, ze))):
        # rib as a thin vertical fin following the slope, in a local frame with u along G-u
        for vv0, zz0, vv1, zz1 in ((va, za, vb, zb),):
            mb.face([(0, -vv0, zz0 + 0.03), (0, -vv1, zz1 + 0.03), (0, -vv1, zz1 + 0.09), (0, -vv0, zz0 + 0.09)],
                    (-1, 0, 0), "MAT_MetalRoof")
            mb.face([(0.04, -vv0, zz0 + 0.03), (0.04, -vv1, zz1 + 0.03), (0.04, -vv1, zz1 + 0.09), (0.04, -vv0, zz0 + 0.09)],
                    (1, 0, 0), "MAT_MetalRoof")
            mb.face([(0, -vv0, zz0 + 0.09), (0.04, -vv0, zz0 + 0.09), (0.04, -vv1, zz1 + 0.09), (0, -vv1, zz1 + 0.09)],
                    (0, 0, 1), "MAT_MetalRoof")
    me = mb.mesh(f"PF_{name}")
    ob = bpy.data.objects.new(f"PF_{name}", me)
    CD.objects.link(ob)
    # local x = G-u, local y = G-v (V() maps w -> -y, so w = -v), z up; origin at G (u0, 0)
    ob.matrix_world = Matrix(((C_, -S_, 0, W(u0, 0)[0]), (S_, C_, 0, W(u0, 0)[1]), (0, 0, 1, 0), (0, 0, 0, 1)))
    n = int((u1 - u0 - 0.6) / step)
    ob.location = Vector((*W(u0 + 0.3 + ((u1 - u0 - 0.6) - n * step) / 2, 0), 0))
    a = ob.modifiers.new("Array", "ARRAY")
    a.count = n + 1
    a.use_relative_offset = False
    a.use_constant_offset = True
    a.constant_offset_displace = (step, 0, 0)
    ob["cm_collide"] = 0
    OBJS.append(ob)


seams("Seams_SWPav", 177.5, 195.1, -148.8, -136.75, 35.40, 36.95, -142.75)
seams("Seams_SEPav", 215.1, 232.3, -148.75, -140.3, 31.47, 32.95, -144.5)


# ---- rotunda: lower drum (R 14.95: ground openings / two-storey windows / attic lights) and lantern (R 8.8)
OTHER = [(215.1, 232.3, -148.75, -140.3), (177.5, 195.1, -148.8, -136.75), (195.1, 215.1, -145.5, -138.75),
         (195.1, 199.5, -149.0, -145.5), (195.1, 227.8, -140.3, -121.75)]


def covered(u, v):
    return any(a <= u <= b and c <= v <= d for a, b, c, d in OTHER)


def drum(prefix, R, N, top, coll, rows_fn, cornice_h, exposed_fn):
    r_out = R - CP
    pts = [(ROT_C[0] + r_out * math.cos(2 * math.pi * i / N), ROT_C[1] + r_out * math.sin(2 * math.pi * i / N))
           for i in range(N)]
    for i in range(N):
        a, b = pts[i], pts[(i + 1) % N]
        am = 2 * math.pi * (i + 0.5) / N
        mu, mv = ROT_C[0] + (R + 1.0) * math.cos(am), ROT_C[1] + (R + 1.0) * math.sin(am)
        z_bot = exposed_fn(mu, mv)
        if z_bot is None:
            continue
        w = Wall(f"{prefix}{i:02d}", W(*a), W(*b))
        holes = []
        rows_fn(w, i, am, holes, z_bot)
        zb = max(z_bot, ground(*w.xy(w.L / 2, 1.0)) + 1.0)
        two_tone(w.mb, 0, w.L, z_bot, min(zb, top - cornice_h), top - cornice_h, holes)
        cornice(w.mb, -0.02, w.L + 0.02, top, h=cornice_h, proj=CP)
        emit(w, w.mb, "Skin", coll)


def lower_exposed(mu, mv):
    if covered(mu, mv):
        return None
    return ground(*W(mu, mv)) - 0.6


# [review 4/5] The Pausch Bridge deck axis meets the drum at world (146.0, -203.3) (PASS 4 lidar re-probe: deck
# centreline y = -202.55 - 0.17 (x - 140), z 16.9 at x 130 -> 17.58 at the landing). The bridge door goes on that
# segment; the notch from the SW pavilion round to past the landing (drum angles 187.5 -> 240 deg, segments 25-31,
# G u 193-200, v -149...-159) is a multi-storey dark curtain wall from L1 (17.6) to the cornice (Google 3D 45 deg /
# heading 30), masonry below where the hillside exposes it.
_bg = G(146.0, -203.3)
BRIDGE_ANG = math.atan2(_bg[1] - ROT_C[1], _bg[0] - ROT_C[0]) % (2 * math.pi)
BRIDGE_I = int(BRIDGE_ANG / (2 * math.pi / 48))      # drum segment the Pausch Bridge deck lands against (29)
# [undercroft] A 2022 photosphere on the bridge deck shows the deck running into an OPEN one-bay opening in the brick
# of the drum, under a two-storey window, with a brick pier between it and the curtain wall: the glazing stops at
# segment 27 (it was 25-31), segment 28 is a pier and 29 is the open bridge mouth.
GLASS_I = set(range(25, 28))
CW_TRANSOMS = (22.1, 26.6)
# [undercroft] The drum's ground storey on the south / Cut side is a covered walk (OSM footway 166667464 runs from the
# bridge end under the drum at R 11.5-12 and out to the Cut walkway; Street View 2013 / 2017 from the Cut walkway;
# 2022 bridge photosphere). Behind the outer ring of square brick piers a curved walk at L1 runs from the bridge mouth
# (segment 29) round to the Cut side; the outer ring is open on segment 29 (bridge), 39 (railing, the hillside drops
# outside), 41 and 43 (at the Cut walkway grade); 31-37 stay walls with their windows (trees hide that stretch in every
# view: inferred). Each opening is its window bay widened UC_JAMB into both neighbouring segments, so the piers are
# 1.3 m wide and 0.9 m deep. The cavity (massing boolean), back wall glazing and railing are added in fixes.py.
UC_FL = 17.61          # walk floor (DEM under the ring <= 17.58; bridge landing 17.55, Cut walkway 17.51)
UC_TOP = 21.0          # soffit = underside of the precast lintels (the 21.45 band sits on them)
UC_OPEN = (29, 39, 41, 43)
UC_JAMB = 0.3
UC_R_OUT = 13.7        # inner face of the pier ring
UC_R_BACK = 10.6       # curved back wall (glass entrances opposite 29 and 41-43)
UC_ARC = (214.0, 332.5)  # degrees (G frame, CCW from +u): the walk's west / east ends, inside piers 28 and 44


def cw_mod(Wd, z0, z1):
    """Curtain-wall panel for one drum segment (wall-local, origin at the hole's bottom-left, z relative): dark glass
    at w = -0.12, green mullions at both joints + the middle (~0.95 m), transoms at each floor."""
    key = f"PM_CW_{Wd:.2f}x{z1 - z0:.2f}_{z0:.2f}"
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    mb = MB()
    fm, g, H = "MAT_WindowFrameGreen", -0.12, z1 - z0
    mb.rect_w(0, Wd, 0, H, g, 1, "MAT_Glass")
    for x0, x1 in ((0.0, 0.06), (Wd / 2 - 0.04, Wd / 2 + 0.04), (Wd - 0.06, Wd)):
        mb.box(x0, x1, g, g + 0.14, 0, H, fm, "FLR")
    for zz in [0.0, H] + [t - z0 for t in CW_TRANSOMS if z0 < t < z1]:
        mb.box(0.0, Wd, g, g + 0.12, max(zz - 0.06, 0), min(zz + 0.06, H), fm, "FTD")
    return mb.mesh(key)


def lower_rows(w, i, am, holes, zb):
    gr = ground(*w.xy(w.L / 2, 1.2))
    if i in GLASS_I:                        # curtain-wall bay north of the bridge landing
        z_top = 31.50 - 0.55
        holes.append((0.0, w.L, L1, z_top))
        place(w, cw_mod(w.L, L1, z_top), 0.0, L1, CD, tag="cw")
        return
    # [undercroft] open bays of the covered walk: the whole odd segment plus UC_JAMB of each neighbour, under a
    # precast lintel (UC_TOP -> 21.45) carrying the 21.45 band
    for j, a0, a1 in ((i, 0.0, w.L), (i - 1, 0.0, UC_JAMB), (i + 1, w.L - UC_JAMB, w.L)):
        if j in UC_OPEN and (j == i or i % 2 == 0):
            holes.append((a0, a1, UC_FL, UC_TOP))
            w.mb.box(a0, a1, -D, 0.06, UC_TOP - 0.02, 21.45, "MAT_CastStone",
                     "FD" + ("L" if a0 > 0 else "") + ("R" if a1 < w.L else ""))
    if i % 2 == 0:
        band(w.mb, 0, w.L, 21.45, 21.8, 0.08)
        band(w.mb, 0, w.L, 28.85, 29.1, 0.06)
        return
    band(w.mb, 0, w.L, 21.45, 21.8, 0.08)
    band(w.mb, 0, w.L, 28.85, 29.1, 0.06)
    a, Wd = 0.2, w.L - 0.4
    if i in UC_OPEN or gr > 16.8:           # open walk bays; the last Cut-level bay (45, by the SE pavilion) is
        pass                                # plain brick at the ground storey (Street View 2017)
    elif gr < L1 - 0.5:
        punched(w, holes, a, 18.4, Wd, 2.6, cols=2, rows=2)
    punched(w, holes, a, 22.5, Wd, 6.0, cols=2, rows=5)                # two-storey windows
    punched(w, holes, a, 29.35, Wd, 1.25, cols=3, rows=1)               # attic lights
    if gr < FL["LL1"] - 0.3:
        punched(w, holes, a + 0.2, 13.8, Wd - 0.4, 2.2, cols=2, rows=2)
    if gr < FL["LL2"] - 0.3:
        punched(w, holes, a + 0.2, 9.3, Wd - 0.4, 2.2, cols=2, rows=2)


drum("S_RotLo", R_LO, 48, 31.50, CS, lower_rows, 0.55, lower_exposed)


def upper_exposed(mu, mv):
    return 31.0


def upper_rows(w, i, am, holes, zb):
    if i % 2:
        punched(w, holes, 0.12, 32.4, w.L - 0.24, 2.4, cols=1, rows=2)
    band(w.mb, 0, w.L, 31.5, 31.8, 0.06)


drum("S_RotUp", R_UP, 40, 36.08, CS, upper_rows, 0.45, upper_exposed)
# lantern roof coping ring + lower drum roof: membrane stays (massing top)

# ---- SW pavilion south face (v -148.8, exposed u 177.5 -> 191.9; grade 5-9, five storeys + attic)
wSW = GWall("S_SWPav", (177.5 + CPG, -148.8 + CPG), (195.1, -148.8 + CPG), (0, -1))
mb = wSW.mb
uW = (lambda u: u - (177.5 + CPG)) if wSW.p0.x < wSW.p1.x else (lambda u: 195.1 - u)
lo, hi = sorted((uW(177.5 + CPG), uW(191.6)))
g0 = wSW.grade_min(lo, hi)
holes = []
# [review 3] Google 3D (45 deg + a close heading-30 view over the bridge): plain buff masonry, at most one small high
# window near the west corner. The old 3 x 5 grid + attic lights is gone.
a = min(uW(179.3 - 0.5), uW(179.3 + 0.5))
punched(wSW, holes, a, 32.2, 1.0, 1.6, cols=1, rows=2)
two_tone(mb, lo, hi, g0 - 0.6, g0 + 1.2, 35.40 + CPG * (36.95 - 35.40) / 6.05, holes)
for z in (17.35, 31.4):
    band(mb, lo, hi, z, z + 0.3, 0.08)
emit(wSW, mb, "Skin", CS)

# ================================================================== WEST
# ---- main block west wall (u 177.5, v -85.25 -> -136.75): service side over the shops; grade 16 -> 12.6
wW = GWall("W_Main", (177.5 + CP, -136.75), (177.5 + CP, -85.25), (-1, 0))
mb = wW.mb
vW = (lambda v: v + 136.75) if G(*wW.xy(0))[1] < -110 else (lambda v: -85.25 - v)
g0 = wW.grade_min(0, wW.L)
holes = []
# [review 1] Google 3D 90 / 135 deg: a mostly blank buff wall with ONE row of ~7 squat windows (~3 x 2 m, ~8 m
# centres) just under the 30.4 string course, plus a few vents. The old 5 x 3 office grid, lunette and the south
# lower rows are gone.
for k in range(7):
    vc = -88.0 + k * (-134.0 + 88.0) / 6
    a = min(vW(vc - 1.5), vW(vc + 1.5))
    punched(wW, holes, a, 27.0, 3.0, 1.9, cols=3, rows=1)
for vc in (-106.6, -124.0, -131.0):            # small louvred vents (surface-mounted grilles)
    a = min(vW(vc - 0.6), vW(vc + 0.6))
    mb.box(a, a + 1.2, -0.02, 0.05, 22.6, 23.5, "MAT_Louvre", "FTDLR")
# [review 2] loading dock at the north end (lidar PASS 4: flat hood at 21.4 projecting ~1.5 m over G v -90.5...-103.5,
# box trucks parked against the wall at v -87...-94 (19.6 = truck roofs, drive grade 16.2), a raised platform at 17.5
# over v -95...-103). Two overhead dock doors at the dock / L1 level 17.5; the hood and platform are in fixes.py.
DOCK_Z = 17.55                                 # sill just above the 17.3-17.55 string course
for vc in (-92.0, -99.0):
    a = min(vW(vc - 1.5), vW(vc + 1.5))
    holes.append((a, a + 3.0, DOCK_Z, DOCK_Z + 3.3))
    place(wW, door_mod(3.0, 3.3, 1, 0.0, g=-0.22, solid=True), a, DOCK_Z, CD, tag="dock")
# scene-shop loading: 25 ft scenery doors behind the Chosky stage (drama.cmu.edu), at west grade.
# Inferred from the program: trees + the NSH roof hide this stretch in every view (review 2).
vd = -114.0
a = min(vW(vd - 2.6), vW(vd + 2.6))
gd = wW.grade(a + 2.6)
holes.append((a, a + 5.2, gd, gd + 7.6))
place(wW, door_mod(5.2, 7.6, 4, 0.0, g=-0.25, solid=True), a, gd, CD, tag="scenery")
two_tone(mb, 0, wW.L, g0 - 0.6, max(g0 + 1.0, 13.2), 33.2 - 0.55, holes)
cornice(mb, 0, wW.L, 33.2, proj=CP)
band(mb, 0, wW.L, 30.4, 30.7, 0.08)
band(mb, 0, wW.L, 17.3, 17.55, 0.06)
emit(wW, mb, "Skin", CW)

# ---- SW pavilion west gable end (u 177.5) with the tall green oriel (lidar 1 m projection, top 34.4)
wWG = GWall("W_SWPavEnd", (177.5 + CPG, -148.8 + CPG), (177.5 + CPG, -136.75), (-1, 0))
mb = wWG.mb
vG = (lambda v: v - (-148.8 + CPG)) if G(*wWG.xy(0))[1] < -142 else (lambda v: -136.75 - v)
g0 = wWG.grade_min(0, wWG.L)
holes = []
for vc in (-146.3, -138.6):
    a = min(vG(vc - 0.75), vG(vc + 0.75))
    for z in (9.3, 13.8, 18.3):
        if z > wWG.grade(a + 0.75) + 0.6:
            punched(wWG, holes, a, z, 1.5, 2.4, cols=2, rows=2)
ze_sw = 35.40 + CPG * (36.95 - 35.40) / 6.05
two_tone(mb, 0, wWG.L, g0 - 0.6, g0 + 1.2, 35.40, holes)
o0, o1 = sorted((vG(-143.2), vG(-140.8)))
mb.face([(0, 0, 35.40), (wWG.L, 0, 35.40), (wWG.L, 0, ze_sw), (vG(-142.75), 0, 36.93)], (0, 1, 0), "MAT_BuffBrick")
for z in (17.35, 31.4):
    band(mb, 0, wWG.L, z, z + 0.3, 0.08)
emit(wWG, mb, "Skin", CW)
# oriel: glass box 25.0..34.0 projecting 1.6 m from the brick face (1.0 m past the lidar line), cap to 34.4
mbo = MB()
OP = 1.0 + CPG
mbo.box(o0, o1, -0.1, OP, 25.0, 34.0, "MAT_GlassLight", "FLR")
mbo.box(o0 - 0.2, o1 + 0.2, -0.1, OP + 0.2, 34.0, 34.4, "MAT_Soffit", "FTDLR")
mbo.box(o0 - 0.1, o1 + 0.1, -0.1, OP + 0.1, 24.7, 25.0, "MAT_Soffit", "FDLR")
emit(wWG, mbo, "Oriel", CW)
mbf = MB()
for k in range(4):
    x = o0 + (o1 - o0) * k / 3
    mbf.box(x - 0.05, x + 0.05, OP, OP + 0.07, 25.0, 34.0, "MAT_WindowFrameGreen", "FLR")
for zz in [25.0 + 1.5 * j for j in range(7)]:
    mbf.box(o0, o1, OP, OP + 0.06, zz - 0.04, zz + 0.04, "MAT_WindowFrameGreen", "FTD")
    for uu in (o0, o1):
        mbf.box(uu - 0.04, uu + 0.04, 0.0, OP, zz - 0.04, zz + 0.04, "MAT_WindowFrameGreen", "LRT")
emit(wWG, mbf, "OrielFrame", CD, collide=False)

# ================================================================== NORTH (Forbes end + parking notch)
# ---- north block north face (v -62.2): loggia of 4 bays + the tall end of the Cut arcade
wN = GWall("N_Block", (UE - CP, CUT_N), (208.9, CUT_N), (0, 1))
mb = wN.mb
uN = lambda u: (UE - CP) - u          # wall u from the Cut corner westward
g0 = wN.grade_min(0, wN.L)
LOG_TOP = 21.0
lg0 = ARC_D + 0.8
lop, lpw = 2.2, 0.8
lg1 = lg0 + 4 * lop + 3 * lpw
bool_cut(MO["M_EastRange"], wN, lg0, lg1, -3.0, 0.6, g0 - 0.6, LOG_TOP,
         {"T": "MAT_SoffitLight", "B": "MAT_BuffBrick", "D": "MAT_Concrete", "L": "MAT_BuffBrick", "R": "MAT_BuffBrick"})
holes = [(-0.01, ARC_D, g0 - 1.0, ARC_TOP), (lg0, lg1, g0 - 1.0, LOG_TOP)]
two_tone(mb, 0, wN.L, g0 - 0.6, g0 + 1.1, 31.47 - 0.55, holes)
cornice(mb, -CP, wN.L, 31.47)
band(mb, 0, wN.L, LOG_TOP, LOG_TOP + 0.45, 0.10)
band(mb, 0, wN.L, 29.6, 29.85, 0.06)
for k in range(3):
    a = lg0 + lop + k * (lop + lpw)
    mb.box(a, a + lpw, -lpw, 0.0, g0 - 0.5, g0 + 1.0, "MAT_CastStone", "FBLR")
    mb.box(a, a + lpw, -lpw, 0.0, g0 + 1.0, LOG_TOP, "MAT_BuffBrick", "FBLR")
emit(wN, mb, "Skin", CN)
wNB = Wall("N_LoggiaBack", wN.xy(lg0, -3.0), wN.xy(lg1, -3.0))
LG_FL = 17.15          # [review 7] loggia floor = Forbes-side grade at the loggia (DEM 16.96-17.18); slab in fixes.py
for k in range(4):
    a = k * (lop + lpw)
    if k in (1, 2):
        place(wNB, door_mod(2.0, 3.0, 2, 0.6, surface=True), a + 0.22, LG_FL, CD, tag="door")
    else:
        place(wNB, win_mod(2.0, 2.6, 2, 2, surface=True), a + 0.22, LG_FL + 0.8, CD, tag="win")

# ---- surface facades without a reveal: north-box faces, main-block north edge (parking notch), penthouse
def surf_wall(name, a, b, out, coll, z0, z1, wins=(), doors=(), bands=(), top=None):
    w = GWall(name, a, b, out)
    mb = w.mb
    for z in bands:
        band(mb, 0, w.L, z, z + 0.3, 0.07)
    if top is not None:
        mb.box(-0.05, w.L + 0.05, -0.3, 0.08, top - 0.12, top + 0.04, "MAT_CastStone", "FTDLR")
    emit(w, mb, "Bands", coll)
    for (u0, z, Wd, H, n, step) in wins:
        place(w, win_mod(Wd, H, 2, 2, surface=True), u0, z, CD, n, step)
    for (u0, z, Wd, H, solid) in doors:
        place(w, door_mod(Wd, H, 2 if Wd > 2.5 else 1, 0.0 if solid else 0.6, solid=solid, surface=True), u0, z, CD,
              tag="door")
    return w


gN = groundG(195, -84)
surf_wall("N_MainNorth", (177.5 + DI, -85.25), (208.9, -85.25), (0, 1), CN, gN, 33.2,
          wins=[(3.0 + 4.6 * k, z, 1.6, 2.4, 1, None) for k in range(6) for z in (22.8, 27.4)],
          doors=[(13.0, gN, 4.3, 4.6, True), (19.5, gN, 1.0, 2.3, True)],
          bands=(17.3, 21.3, 30.4), top=33.2)
gB = groundG(202, -74)
surf_wall("N_BoxWest", (203.25, -80.75), (203.25, -67.7), (-1, 0), CN, gB, 33.17,
          wins=[(1.6 + 3.6 * k, z, 1.6, 2.4, 1, None) for k in range(3) for z in (22.8, 27.4)],
          doors=[(5.6, gB, 1.8, 2.6, False)], bands=(17.3, 21.3, 30.4), top=33.17)
surf_wall("N_BoxNorth", (203.25, -67.7), (208.9, -67.7), (0, 1), CN, gB, 33.17, bands=(17.3, 21.3, 30.4), top=33.17)
surf_wall("N_BoxSouth", (203.25, -80.75), (208.9, -80.75), (0, -1), CN, gB, 33.17, bands=(17.3, 21.3, 30.4), top=33.17)

# ================================================================== ROOFS
def gbox(name, u0, u1, v0, v1, z0, z1, m, coll, collide=True, sides="FBTDLR"):
    w = Wall(name, W(u0, v0), W(u1, v0))       # local u = G-u, local w = -(G v - v0) ... box in (u, w) with w = v0 - v
    mb = MB()
    mb.box(0, u1 - u0, -(v1 - v0), 0.0, z0, z1, m, sides)
    # Wall's outward n is to the right of +u, i.e. -v; local w = -(v - v0)
    ob = emit(w, mb, "", coll, collide)
    ob.name = f"PF_{name}"
    return ob


# [review 10b/c] rooftop units / vents re-fitted to the lidar bumps on the 33.2 roof (PASS 4 probe, 1 m DSM p90):
# a 1 m wide duct/unit at G u 190, v -87...-94 (34.15), units at u 190-191 v -118...-119 (34.6) and u 207-209
# v -105...-106 (34.5), small exhaust fans at 33.5-33.6. The roof is otherwise clean in the lidar, so the extra
# clutter seen in Google is too low to model.
gbox("RTU_A", 189.55, 190.6, -94.5, -86.8, 33.2, 34.15, "MAT_MetalPanel", CR)
gbox("RTU_B", 189.55, 191.45, -119.45, -117.55, 33.2, 34.6, "MAT_MetalPanel", CR)
gbox("RTU_C", 206.55, 209.45, -106.45, -104.55, 33.2, 34.5, "MAT_MetalPanel", CR)
for k, (uc, vc) in enumerate(((208.0, -88.2), (208.0, -92.0), (212.0, -88.8), (212.0, -92.5), (218.0, -88.2),
                              (218.0, -92.5))):
    gbox(f"Vent_{k}", uc - 0.3, uc + 0.3, vc - 0.3, vc + 0.3, 33.2, 33.6, "MAT_MetalPanel", CR, collide=False)
# fly tower: a row of 4 smoke hatches on the deck (lidar 43.0-43.08 with gaps at u 203 / 207 / 211), one small unit
# by the south parapet, metal coping on the parapet band, two cast-stone courses
for k, (a, b) in enumerate(((199.6, 202.8), (203.3, 206.7), (207.3, 210.7), (211.3, 214.4))):
    gbox(f"FlyHatch_{k}", a, b, -114.8, -112.6, 42.65, 43.05, "MAT_MetalPanel", CR)
gbox("FlyUnit", 211.6, 213.4, -119.3, -118.5, 42.65, 43.1, "MAT_MetalPanel", CR)
FT = dict(u0=192.3, u1=221.25, v0=-121.75, v1=-106.3)
for nm, a, b, out in (("FlyS", (FT["u0"], FT["v0"]), (FT["u1"], FT["v0"]), (0, -1)),
                      ("FlyN", (FT["u0"], FT["v1"]), (FT["u1"], FT["v1"]), (0, 1)),
                      ("FlyE", (FT["u1"], FT["v0"]), (FT["u1"], FT["v1"]), (1, 0)),
                      ("FlyW", (FT["u0"], FT["v0"]), (FT["u0"], FT["v1"]), (-1, 0))):
    w = GWall(nm, a, b, out)
    mb = MB()
    mb.box(-0.02, w.L + 0.02, -0.25, 0.03, 43.40, 43.47, "MAT_MetalPanel", "FBTDLR")
    for z in (38.2, 41.6):
        mb.box(0, w.L, -0.02, 0.05, z, z + 0.35, "MAT_StageHouseTrim", "FTD")
    emit(w, mb, "Trim", CR)
# north-light monitor: mullions on the vertical north glazing and the sloped light
wm = GWall("Monitor", (194.1, -96.75), (219.75, -96.75), (0, 1))
mb = MB()
n = int(wm.L / 1.5)
for k in range(n + 1):
    x = wm.L * k / n
    mb.box(x - 0.04, x + 0.04, 0.0, 0.07, 33.0, 35.44, "MAT_MetalPanel", "FLR")
    # sloped rafters: from (w=0, 35.44) down to (w=-4.75, 33.3)
    mb.face([(x - 0.04, 0.02, 35.48), (x + 0.04, 0.02, 35.48), (x + 0.04, -4.75, 33.34), (x - 0.04, -4.75, 33.34)],
            (0, 0.4, 1), "MAT_MetalPanel")
mb.box(0, wm.L, 0.0, 0.08, 35.30, 35.50, "MAT_MetalPanel", "FTD")
emit(wm, mb, "Mullions", CD, collide=False)
# copings on the remaining flat-roof edges (north block penthouse, south bar)
for nm, a, b, out, z in (("PentN", (214.75, -67.7), (220.75, -67.7), (0, 1), 36.73),
                         ("PentE", (220.75, -80.75), (220.75, -67.7), (1, 0), 36.73),
                         ("SBarS", (199.5, -145.5), (215.1, -145.5), (0, -1), 35.92)):
    w = GWall(nm, a, b, out)
    mb = MB()
    mb.box(-0.03, w.L + 0.03, -0.3, 0.04, z - 0.15, z + 0.03, "MAT_MetalPanel", "FTDLR")
    if nm.startswith("Pent"):                     # louvre band on the mechanical penthouse
        mb.box(0.4, w.L - 0.4, -0.02, 0.04, 32.6, 35.6, "MAT_Louvre", "FTDLR")
    emit(w, mb, "Coping", CR)

# ------------------------------------------------------------------ UVs (box projection, 1 unit = 1 m)
done = set()


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


for o in all_objs(PARENT):
    if o.type != "MESH" or o.data.name in done:
        continue
    me = o.data
    done.add(me.name)
    uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
    uv = uvl.data
    for p in me.polygons:
        nx, ny, nz = p.normal
        ax = max(range(3), key=lambda k: abs(p.normal[k]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            if ax == 2:
                uv[li].uv = (c.x, c.y if nz > 0 else -c.y)
            elif ax == 0:
                uv[li].uv = (c.y if nx > 0 else -c.y, c.z)
            else:
                uv[li].uv = (-c.x if ny > 0 else c.x, c.z)

for o in all_objs(PARENT):
    if o.name not in MASS.objects:
        o["cm_part"] = "facade"
deps = bpy.context.evaluated_depsgraph_get()
tris = 0
for o in all_objs(PARENT):
    if o.type == "MESH" and not o.hide_render:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        ev.to_mesh_clear()
print("PURNELL facades built:", len(all_objs(PARENT)), "objects,", tris, "tris")
bpy.ops.wm.save_mainfile()
