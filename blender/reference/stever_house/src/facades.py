# Stever House (1030 Morewood Ave, OSM way/27591700) facades + roofs for CMU Sim. Re-runnable:
#   blender -b blender/stever_house.blend --python blender/reference/stever_house/src/facades.py
# 1. re-execs massing.py (rebuilds STEVER_HOUSE_MASSING; no verify / save), 2. rebuilds every other child collection of
# STEVER_HOUSE (facades, roofs, detail), 3. box UVs, 4. lidar check, save. STEVER_HOUSE_MASSING is never edited here:
# every facade is a skin 0.15 m proud of its massing wall with recessed openings (glass 0.04 m proud of the massing
# face, 0.11 m reveals), so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Imagery (reference only, nothing saved; NOTES.md "Facades"):
#   Google 3D (Dec 2026) obliques at headings 0 / 45 / 90 / 135 / 180 / 225 / 270 / 315 (the survey the massing pass
#     could not do): 5 storeys everywhere = a light ground storey + 4 brick storeys of single punched windows; the white
#     base wraps the N half (W and E faces) and the SE wing, the S half's W face is brick to grade; both N end faces
#     (NW block, NE block) and the north 5.8 m of the E face are white panel with a column of narrow windows; the
#     recessed N entry is a full-height dark curtain wall; dark curtain wall on the bar's S face between the SW tower
#     and the wing; the raised block and penthouse are dark grey metal boxes; condensers on the wing roof; a dark duct
#     on the N-half roof; white copings on every parapet.
#   Street View Nov 2020 (Morewood Ave / Morewood Pl corner, heading 265): SE wing = brick over a white base, a steep
#     pointed brick gable end with stone coping + finial, 3-lite windows in the gable bay, a tall narrow window in the
#     gable, a light stone band at the wing roof line; dark green window frames; the court between wing and E bay is a
#     full-height dark curtain wall (dark mullions) over the main entrance canopy; the E stair bay = a tall glazed
#     slot with silver vertical fins between brick piers; the penthouse reads grey metal.
#   Street View Sep 2023 (Morewood Ave north of the building, heading 215): the white NE corner block with narrow
#     windows, brick E face with single windows, white base.
# Frames: M = main grid (+2.2 deg), S = SE wing grid (-12.2 deg) (massing.py).
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "stever_house", "STEVER_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
M, S = MS["M"], MS["S"]
Z_ROOF, Z_PARA = MS["Z_ROOF"], MS["Z_PARA"]
Z_WING, Z_WPAR = MS["Z_WING"], MS["Z_WPAR"]

# ---- levels (grade 12.75 on Morewood; 5 floors: light ground storey + 4 brick storeys; roof 29.15) ----
L1 = 12.90                         # ground floor
LV = [16.60, 19.75, 22.90, 26.05]  # floors 2-5
Z_BASE = 16.60                     # top of the white base storey (cast-stone cap 16.60-16.78)
WIN = (0.90, 2.40)                 # punched window sill / head above a floor line (floors 2-5)
GWIN = (13.70, 15.90)              # ground-floor windows in the white base
OFF, G_W = 0.15, 0.04              # skin face / glass plane (w, metres outward of the massing wall)

BRICK, WHITEP, CAST, GLASS = "MAT_Brick", "MAT_WhitePanel", "MAT_CastStone", "MAT_Glass"
GDARK, FRAME, MULL, SILVER = "MAT_GlassDark", "MAT_WindowFrameGreen", "MAT_MullionDark", "MAT_MullionSilver"
MPD, METAL, SLATE, CONC = "MAT_MetalPanelDark", "MAT_MetalPanel", "MAT_Slate", "MAT_Concrete"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


# ------------------------------------------------------------------ clean the previous facade pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ materials (shared names / colours)
def mat(name, rgb, rough, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = cull
    return m


mat(WHITEP, (0.86, 0.85, 0.81), 0.8)                     # white ground-floor base + N end panels (Street View 2020/23)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)    # punched windows
mat(GDARK, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark curtain walls (court, N entry, S face, E stair bay)
mat(FRAME, (0.10, 0.22, 0.17), 0.5)                      # dark green window frames (Street View Nov 2020)
mat(MULL, (0.15, 0.16, 0.17), 0.5, 0.4)                  # curtain-wall grids
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)               # E stair bay fins
mat(MPD, (0.30, 0.31, 0.32), 0.5, 0.3)                   # raised block + penthouse cladding (Google 3D: dark grey)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                       # plinth, condenser pads
assert all(n in bpy.data.materials for n in (BRICK, CAST, METAL, SLATE))   # from massing.py


# ------------------------------------------------------------------ mesh builder (wall-local coords)
def V(s, w, z):
    return Vector((s, -w, z))


class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face_xyz(s, P, N, m):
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

    def face(s, pts, nrm, m):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m)

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_s(s, u, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and w1 - w0 > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), m)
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
    """A facade plane between grid points a=(u,v) and b=(u,v) of frame F; outward = right of a->b seen from above."""

    def __init__(s, name, F, a, b):
        s.name = name
        s.p0 = Vector((*F(*a), 0.0))
        s.p1 = Vector((*F(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def g(s, u, w=1.0):
        return gz(*s.xy(u, w))

    def ground(s, u0=0.0, u1=None, w=1.5, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int((u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))


COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


DETAIL = "TRIM_DETAIL"


def emit(wall, side):
    for mb, cname, suf in ((wall.mb, side if side == "ROOFS" else f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ skin with holes
def skin(mb, s0, s1, z0, z1, holes, m, w_out, w_in):
    """Flat skin face at w_out with rectangular holes (s0,s1,za,zb); each hole gets reveals back to w_in."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            H.append((a, b, za, zb))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb) in H:
        mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, za, 1, m)


def frame(W, s0, s1, za, zb, cols=1, rows=(), fw=0.07, mw=0.05, d=0.07, wg=G_W, m=FRAME):
    """frame + mullions (cols lites) + transoms at the z values in rows, on the glass plane wg"""
    w0, w1 = wg, wg + d
    W.db.box(s0, s1, w0, w1, zb - fw, zb, m, "FD")
    W.db.box(s0, s1, w0, w1, za, za + fw, m, "FT")
    W.db.box(s0, s0 + fw, w0, w1, za + fw, zb - fw, m, "FR")
    W.db.box(s1 - fw, s1, w0, w1, za + fw, zb - fw, m, "FL")
    for k in range(1, cols):
        x = s0 + (s1 - s0) * k / cols
        W.db.box(x - mw / 2, x + mw / 2, w0, w1, za + fw, zb - fw, m, "FLR")
    for z in rows:
        W.db.box(s0 + fw, s1 - fw, w0, w1, z - mw / 2, z + mw / 2, m, "FTD")


def punched(W, sc, width, za, zb, lites=1, sill=True):
    """punched window centred at sc: recessed glass, green frame (+ transom over 1.2 m), cast-stone sill"""
    s0, s1 = sc - width / 2, sc + width / 2
    W.holes.append((s0, s1, za, zb))
    W.mb.rect_w(s0, s1, za, zb, G_W, 1, GLASS)
    frame(W, s0, s1, za, zb, lites, (za + 0.68 * (zb - za),) if zb - za > 1.2 else ())
    if sill:
        W.db.box(s0 - 0.06, s1 + 0.06, G_W, OFF + 0.05, za - 0.08, za + 0.01, CAST, "FTDLR")   # review fix 6


def column(W, sc, width=1.15, lites=1, ground=True, levels=None):
    """one window column: a ground-floor window in the base and one per upper floor"""
    if ground:
        punched(W, sc, width, GWIN[0], GWIN[1], lites, sill=False)
    for L in (LV if levels is None else levels):
        punched(W, sc, width, L + WIN[0], L + WIN[1], lites)


def slot(W, sc, width=0.6, levels=None):
    """narrow vertical windows in the white end panels / stair towers (one per floor)"""
    for L in ([L1] + LV if levels is None else levels):
        punched(W, sc, width, L + 0.7, L + 2.5, 1, sill=False)


def curtain(W, s0, s1, za, zb, colw=1.25, rows=None, glass=GDARK, m=MULL, surround=True):
    """full-height dark curtain wall: dark glass, mullions every ~colw, transoms at the floor lines"""
    W.holes.append((s0, s1, za, zb))
    W.mb.rect_w(s0, s1, za, zb, G_W, 1, glass)
    cols = max(1, round((s1 - s0) / colw))
    rows = [z for z in ([L + 0.0 for L in LV] if rows is None else rows) if za + 0.3 < z < zb - 0.3]
    frame(W, s0, s1, za, zb, cols, rows, fw=0.08, mw=0.07, d=0.10, m=m)
    if surround:
        W.db.box(s0 - 0.08, s1 + 0.08, OFF - 0.01, OFF + 0.06, zb, zb + 0.12, MULL, "FTDLR")


def door(W, s0, s1, zb=None, za=None):
    """glazed entrance doors + transom in a dark storefront frame"""
    za = W.ground(s0, s1, w=1.0, fn=max) + 0.02 if za is None else za
    zb = za + 2.9 if zb is None else zb
    W.holes.append((s0, s1, za, zb))
    W.mb.rect_w(s0, s1, za, zb, G_W, 1, GDARK)
    n = max(2, round((s1 - s0) / 0.95))
    frame(W, s0, s1, za, zb, n, (za + 2.25,), fw=0.09, mw=0.07, d=0.08, m=MULL)
    for k in range(n):                                               # pull handles
        x = s0 + (s1 - s0) * (k + 0.5) / n
        W.db.box(x - 0.02, x + 0.02, G_W + 0.08, G_W + 0.12, za + 0.9, za + 1.25, SILVER, "FTDLR")


def band(W, z0, z1, proj, ext, m=CAST, s0=None, s1=None):
    """horizontal band at (OFF-0.01 .. OFF+proj), interrupted where a hole crosses it"""
    s0 = -ext if s0 is None else s0
    s1 = W.L + ext if s1 is None else s1
    cuts = sorted((h[0], h[1]) for h in W.holes if h[2] < z1 - 1e-3 and h[3] > z0 + 1e-3)
    u = s0
    for a, b in cuts + [(s1, s1)]:
        if a - u > 0.05:
            W.db.box(u, min(a, s1), OFF - 0.01, OFF + proj, z0, z1, m, "FTDLR")
        u = max(u, b)


def finish(W, side, ztop, z0=None, base=True, mat_up=BRICK, coping=True, cop_in=0.45, ext=OFF, prof=None,
           castband=None, ext0=None, ext1=None, plinth=12.6):
    """skin (white base under Z_BASE when base, mat_up above) + base cap + coping, then emit.
    prof: [(s, z)] gable roof line (skin rect up to min z, then a polygon to the profile, with a stone rake coping)."""
    if z0 is None:
        z0 = W.ground(w=1.0) - 0.5
    e0 = ext if ext0 is None else ext0          # skin overhang past s = 0 / s = L (review fix 3: 0 where two
    e1 = ext if ext1 is None else ext1          # coplanar skins of different material meet)
    zr = ztop if prof is None else min(z for _, z in prof)
    if base and z0 < Z_BASE < zr:
        skin(W.mb, -e0, W.L + e1, z0, Z_BASE, W.holes, WHITEP, OFF, G_W)
        skin(W.mb, -e0, W.L + e1, Z_BASE, zr, W.holes, mat_up, OFF, G_W)
        band(W, Z_BASE, Z_BASE + 0.18, 0.05, None, s0=-e0 - 0.05 * (e0 > 0), s1=W.L + e1 + 0.05 * (e1 > 0))
    else:
        skin(W.mb, -e0, W.L + e1, z0, zr, W.holes, mat_up, OFF, G_W)
        if mat_up == BRICK and z0 < plinth:
            W.mb.rect_w(-e0, W.L + e1, z0, min(plinth, zr), OFF + 0.02, 1, CONC)   # concrete plinth
    if castband:
        for za, zb in castband:
            band(W, za, zb, 0.06, ext + 0.06)
    if prof:
        P = [(-ext if i == 0 else (W.L + ext if i == len(prof) - 1 else s), z) for i, (s, z) in enumerate(prof)]
        poly = [(P[0][0], OFF, zr)] + [(s, OFF, z) for s, z in P] + [(P[-1][0], OFF, zr)]
        out = []
        for p in poly:
            if not out or abs(p[0] - out[-1][0]) > 1e-3 or abs(p[2] - out[-1][2]) > 1e-3:
                out.append(p)
        W.mb.face(out, (0, 1, 0), mat_up)
        for (sa, za), (sb, zb) in zip(P, P[1:]):                      # stone rake coping
            if abs(za - zb) < 1e-3:
                W.db.box(sa, sb, -cop_in, OFF + 0.06, za, za + 0.12, CAST, "FBTDLR")
                continue
            for w_, nrm in ((OFF + 0.06, (0, 1, 0)), (-cop_in, (0, -1, 0))):
                W.db.face([(sa, w_, za), (sb, w_, zb), (sb, w_, zb + 0.16), (sa, w_, za + 0.16)], nrm, CAST)
            W.db.face([(sa, -cop_in, za + 0.16), (sb, -cop_in, zb + 0.16), (sb, OFF + 0.06, zb + 0.16),
                       (sa, OFF + 0.06, za + 0.16)], (0, 0, 1), CAST)
    elif coping:
        W.db.box(-e0 - 0.05 * (e0 > 0), W.L + e1 + 0.05 * (e1 > 0), -cop_in, OFF + 0.06, ztop - 0.10, ztop + 0.05,
                 CAST, "FBTDLR")
    emit(W, side)


def evenly(L, n, margin=None):
    """n window axes spread over L (equal bays)"""
    b = L / n
    return [b * (k + 0.5) for k in range(n)]


# ================================================================== WEST elevation (toward the west drive)
# S half (u 234.3, v 138.8 -> 107.1): brick to grade (Google 3D h90), 10 window columns, 5 rows
w = Wall("W_S", M, (234.3, 138.8), (234.3, 107.1))
for sc in evenly(w.L, 10):
    column(w, sc)
finish(w, "W", Z_PARA, base=False)
# step face at v 138.8 (the S half is 1.9 m wider): plain brick
w = Wall("W_Step", M, (236.2, 138.8), (234.3, 138.8))
finish(w, "W", Z_PARA, base=False)
# N half (u 236.2, v 162.65 -> 138.8): white base storey, 7 columns (Google 3D h90 / h135)
w = Wall("W_N", M, (236.2, 162.65), (236.2, 138.8))
for sc in evenly(w.L, 7):
    column(w, sc)
finish(w, "W", Z_PARA)

# ================================================================== SW brick stair tower (deck 32.2, parapet 32.88)
# review fix 2: Street View Sep 2023 (service road, headings 30 / 75) and Apr 2023 (Morewood Ave, heading 268) show the
# column of narrow stair half-landing windows near the E end of the S (road) face, brick down to the walk; the W face
# slots the massing pass placed could not be confirmed, so they moved to the S face (not duplicated)
w = Wall("SWT_W", M, (234.1, 107.1), (234.1, 103.15))
finish(w, "W", 32.88, base=False, cop_in=0.5)
w = Wall("SWT_S", M, (234.1, 103.15), (242.45, 103.15))
door(w, 6.6, 7.6)                                                     # steel service door (massing Street View)
for zs in (14.6, 17.8, 20.9, 24.1, 27.2):                             # half-landing slots over the door, u ~241.0
    punched(w, 7.1, 0.6, zs, zs + 1.6, 1, sill=False)
finish(w, "S", 32.88, base=False, cop_in=0.5, plinth=w.ground(w=1.0) + 0.3)
w = Wall("SWT_E", M, (242.45, 103.15), (242.45, 107.0))
finish(w, "S", 32.88, base=False, cop_in=0.5)
w = Wall("SWT_N", M, (242.45, 107.1), (234.1, 107.1))                 # above the bar roof only
finish(w, "ROOFS", 32.88, z0=Z_ROOF - 0.05, base=False, cop_in=0.5)

# bar S face between the tower and the wing (u 242.45 -> 245.4, v 107): dark curtain wall (Google 3D h0)
w = Wall("S_Glass", M, (242.45, 107.0), (245.4, 107.0))
curtain(w, 0.15, w.L - 0.15, L1 + 0.6, 28.8)
finish(w, "S", Z_ROOF + 0.05, base=False, coping=False)

# ================================================================== SE WING (frame S; brick over the white base)
WB = [(Z_WING - 0.35, Z_WING - 0.10)]                                 # light stone band at the wing roof line (SV)
w = Wall("Wing_S", S, (211.4, 163.15), (217.95, 163.15))
for sc in (1.65, 4.9):
    column(w, sc)
finish(w, "S", Z_WPAR, castband=WB, cop_in=1.1)
w = Wall("Wing_E", S, (217.95, 163.15), (217.95, 173.3))
for sc in (1.7, 5.0, 8.3):                                            # 3 columns S of the gable (Street View)
    column(w, sc)
finish(w, "E", Z_WPAR, castband=WB, cop_in=1.0)
# gable bay sides and the pointed gable end facing Morewood Ave
w = Wall("Gable_S", S, (217.95, 173.3), (220.6, 173.3))
finish(w, "E", 31.8, castband=WB, coping=False)
w = Wall("Gable_N", S, (220.6, 178.3), (219.8, 178.3))
finish(w, "E", 31.8, castband=WB, coping=False)
w = Wall("Gable_E", S, (220.6, 173.3), (220.6, 178.3))
column(w, 2.5, width=1.95, lites=3)                                   # 3-lite windows (Street View)
punched(w, 2.5, 0.75, 32.55, 34.35, 1)                                # tall narrow window in the gable
finish(w, "E", 35.6, castband=WB, prof=[(0.0, 32.4), (2.5, 35.6), (5.0, 32.4)], cop_in=0.8)
# finial at the gable peak (Street View: a short stone pinnacle)
g = Wall("Gable_Finial", S, (220.6, 175.55), (220.6, 176.05))
g.db.box(0.0, 0.5, -0.45, OFF + 0.05, 35.6, 36.15, CAST, "FBTDLR")
emit(g, "E")
w = Wall("PavN_E", S, (219.8, 178.3), (219.8, 181.4))
column(w, 1.55)
finish(w, "E", Z_WPAR, castband=WB, cop_in=0.8)
# wing N face toward the entrance court: only its exposed part, E of the bar face u 252.5 (s 0 .. 5.69)
w = Wall("Wing_N", S, (219.8, 181.4), (214.1, 181.4))
column(w, 2.6, ground=False)
finish(w, "E", Z_WPAR, castband=WB, cop_in=0.8)

# ================================================================== EAST elevation (Morewood Ave)
# entrance court face (u 252.5, v 122.45 -> 128.5): full-height dark curtain wall over the main entrance. Below 15.9
# it is inside the porch block and the vestibule (massing.py), so the skin starts at the porch roof
w = Wall("Court_E", M, (252.5, 122.45), (252.5, 128.5))
curtain(w, 0.25, w.L - 0.25, 16.9, 29.2)
finish(w, "E", Z_PARA, z0=15.85, base=True)
# entrance fix (Dec 2026, Street View Sep 2023 + raw lidar; massing.py "main entrance"):
# white one-storey porch block S of the main doors: dark double doors under a tan band on its E face
WN = MS["WING_N"]
U_PORCH, U_STORE, V_SPLIT = MS["U_PORCH"], MS["U_STORE"], MS["V_SPLIT"]
w = Wall("Porch_E", M, (U_PORCH, WN(U_PORCH)), (U_PORCH, V_SPLIT))
door(w, 0.3, w.L - 0.35, zb=15.25)
finish(w, "E", 15.9, base=False, mat_up=WHITEP, cop_in=0.3, castband=[(15.3, 15.9)])
# the vestibule's short S return (white), between the porch block and the storefront
w = Wall("Vest_S", M, (U_PORCH, V_SPLIT), (U_STORE, V_SPLIT))
finish(w, "E", 16.25, base=False, mat_up=WHITEP, coping=False)
# glass storefront with the main doors (the middle two of four lites) under the canopy; head 15.75, then white to the
# soffit at 16.25
w = Wall("Vest_E", M, (U_STORE, V_SPLIT), (U_STORE, 128.55))
_za = w.ground(0.12, w.L - 0.12, w=1.0, fn=max) + 0.02
_zh = 15.75
w.holes.append((0.12, w.L - 0.12, _za, _zh))
w.mb.rect_w(0.12, w.L - 0.12, _za, _zh, G_W, 1, GDARK)
frame(w, 0.12, w.L - 0.12, _za, _zh, 4, (_za + 2.3,), fw=0.09, mw=0.07, d=0.08, m=MULL)
for _x in (w.L / 2 - 0.14, w.L / 2 + 0.14):                         # pull handles on the two door leaves
    w.db.box(_x - 0.02, _x + 0.02, G_W + 0.08, G_W + 0.12, _za + 0.9, _za + 1.25, SILVER, "FTDLR")
finish(w, "E", 16.25, base=False, mat_up=WHITEP, coping=False, ext0=0.0, ext1=0.0)
# court N side (bar N-half S face + E bay S side, v 128.5, u 252.5 -> 256.6): brick, 1 window column
w = Wall("Court_N", M, (252.5, 128.5), (256.6, 128.5))
column(w, 1.2, ground=False)
finish(w, "E", 30.8, cop_in=0.6)
# E stair bay (u 256.6, v 128.6 -> 133.8): glazed slot with silver fins between brick piers (Street View 2020)
w = Wall("EBay_E", M, (256.6, 128.6), (256.6, 133.8))
gs0, gs1 = 1.15, w.L - 1.15
# review fix 4: glass with a fine light grid (3 transoms per floor), fins only 0.12 m proud of the glass
curtain(w, gs0, gs1, L1 + 0.5, 30.0, colw=0.75, rows=[L + k * 1.05 for L in [L1] + LV for k in range(3)], m=SILVER,
        surround=False)
for k in range(5):                                                    # shallow vertical fins
    x = gs0 + (gs1 - gs0) * k / 4
    w.db.box(x - 0.04, x + 0.04, G_W, G_W + 0.12, L1 + 0.5, 30.0, SILVER, "FLRTD")
finish(w, "E", 30.8, cop_in=0.6)
# review fix 9: small dark plaque beside the main entrance on the white base of the stair bay's S pier (Sep 2023
# pano; wording not legible), 1.2-1.65 m above the walk
SIGNS = []


def sign(wall, s0, s1, z0, z1, text, m=MPD, side="E", w0=OFF, t=0.03):
    mb = MB()
    mb.box(s0, s1, w0, w0 + t, z0, z1, m, "FTDLR")
    nm = f"SIGN_{len(SIGNS) + 1}"
    ob = bpy.data.objects.new(nm, mb.mesh(nm))
    ob["text"] = text
    ob["cm_collide"] = 0
    coll(f"FACADE_{side}").objects.link(ob)
    ob.matrix_world = wall.M
    SIGNS.append(nm)


_gp = w.g(0.6)
sign(w, 0.3, 0.9, _gp + 1.2, _gp + 1.65, "(Stever House entrance plaque, wording not legible)")
w = Wall("EBay_N", M, (256.6, 133.8), (254.85, 133.8))
finish(w, "E", 30.8, cop_in=0.6)
# bar N half E face, brick part (v 133.8 -> 158.4): white base, 8 columns
w = Wall("E_N", M, (254.85, 133.8), (254.85, 158.4))
for sc in evenly(w.L, 8):
    column(w, sc)
finish(w, "E", Z_PARA, ext1=0.0)                                      # review fix 3: ends at v 158.4
# NE corner block (v 158.4 -> 164.25): white panel full height with a column of narrow windows (SV Sep 2023)
w = Wall("E_NE", M, (254.85, 158.4), (254.85, 164.25))
slot(w, 3.4, width=0.7)
finish(w, "E", 30.8, base=False, mat_up=WHITEP, cop_in=0.6, ext0=0.0)

# ================================================================== NORTH elevation (toward Mudge House)
w = Wall("N_NE", M, (254.85, 164.25), (246.8, 164.25))
slot(w, w.L - 1.0, width=0.7)
slot(w, 1.3, width=0.7)
finish(w, "N", 30.8, base=False, mat_up=WHITEP, cop_in=0.6)
# recessed N entry: dark curtain walls on the NE block's W return and the recessed face, doors at grade
w = Wall("N_RecW", M, (246.8, 164.25), (246.8, 159.6))
curtain(w, 0.2, w.L - 0.2, L1 + 0.3, 28.9)
finish(w, "N", Z_ROOF + 0.05, base=False, coping=False)
w = Wall("N_Rec", M, (246.8, 159.6), (242.6, 160.9))
door(w, 1.0, 3.2)
curtain(w, 0.2, w.L - 0.2, 16.2, 28.9)
finish(w, "N", Z_ROOF + 0.05, base=True, mat_up=WHITEP, coping=False)
w = Wall("N_RecE", M, (242.6, 160.9), (242.3, 162.65))
finish(w, "N", Z_PARA, base=False, mat_up=WHITEP, coping=False)
w = Wall("N_NW", M, (242.3, 162.65), (236.2, 162.65))
slot(w, 1.2, width=0.7)
slot(w, 4.4, width=0.7)
finish(w, "N", Z_PARA, base=False, mat_up=WHITEP)

# ================================================================== ROOFS
# parapet copings on the interior faces are part of the facade copings (cop_in); here: the raised block and the
# penthouse in dark grey metal (Google 3D), condensers on the wing roof, the dark duct on the N-half roof
RS = 0.043


def clad(name, F, u0, u1, v0, v1, z_at, z0, m=MPD, seams=2.0):
    """metal cladding 0.05 m proud of a mono-pitch box (z_at(u)), with standing seams every `seams` m"""
    for a, b in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))):
        W = Wall(f"{name}_{len(W_ROOF)}", F, a, b)
        W_ROOF.append(W)
        ua, ub = a[0], b[0]
        za, zb = z_at(ua), z_at(ub)
        W.mb.face([(-0.05, 0.05, z0), (W.L + 0.05, 0.05, z0), (W.L + 0.05, 0.05, zb), (-0.05, 0.05, za)], (0, 1, 0), m)
        n = int(W.L / seams)
        for k in range(1, n + 1):
            x = W.L * k / (n + 1)
            zt = za + (zb - za) * x / W.L
            W.db.box(x - 0.03, x + 0.03, 0.05, 0.11, z0, zt - 0.02, m, "FLR")
        W.db.face([(-0.08, -0.2, za), (W.L + 0.08, -0.2, zb), (W.L + 0.08, 0.14, zb), (-0.08, 0.14, za)], (0, 0, 1), CAST)
        emit(W, "ROOFS")


W_ROOF = []
clad("Raised", M, 241.35, 248.4, 110.75, 127.8, lambda u: 33.09 + RS * (u - 241.5), Z_ROOF - 0.05)
clad("Penthouse", M, 241.4, 248.35, 127.8, 134.2, lambda u: 37.27 + RS * (u - 241.5), Z_ROOF - 0.05)

rf = MB()


def fxyz(P, N, m, mb=None):
    (mb or rf).face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox(F, u0, u1, v0, v1, z0, z1, m, mb=None):
    c = [Vector((*F(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i in range(4):
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        fxyz([(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m, mb)
    fxyz([(p.x, p.y, z1) for p in c], (0, 0, 1), m, mb)


# wing-roof condensers (Google 3D h270 / h315: a bank of fan units W of the gable)
for v0 in (166.0, 169.6):
    gbox(S, 212.9, 215.5, v0, v0 + 3.0, Z_WING - 0.05, Z_WING + 0.15, CONC)
    gbox(S, 213.0, 215.4, v0 + 0.1, v0 + 2.9, Z_WING + 0.15, Z_WING + 1.35, METAL)
    for fu in (213.6, 214.8):
        for fv in (v0 + 0.8, v0 + 2.2):
            gbox(S, fu - 0.4, fu + 0.4, fv - 0.4, fv + 0.4, Z_WING + 1.35, Z_WING + 1.45, MULL)
# N-half roof: dark duct running N from the penthouse (Google 3D h90 / h270)
gbox(M, 244.4, 245.2, 134.2, 145.0, Z_ROOF - 0.05, Z_ROOF + 0.75, MPD)
# main roof: small vents / hatches seen as white dots (Google 3D). Review fix 8: the two at (238.5, 115 / 128) had no
# lidar support (flat 29.15) and are gone
for u, v in ((250.0, 145.0), (240.5, 150.0), (250.5, 118.0)):
    gbox(M, u - 0.35, u + 0.35, v - 0.35, v + 0.35, Z_ROOF - 0.05, Z_ROOF + 0.55, METAL)
# review fix 8: rooftop unit on the raised block (lidar 34.2-34.3 at u 244.5-245.5, v 123.0-123.5; zgrid 243 248 120 125)
gbox(M, 244.4, 245.6, 122.5, 123.7, 33.15, 34.25, METAL)
# review fix 7: cast-stone coping on the new NW-block E-edge parapet (M_Para_NWE_E, u 241.55-242.05, v 159.5-162.65;
# stops at v 162.2 where the N_NW coping takes over)
gbox(M, 241.5, 242.11, 159.5, 162.2, Z_PARA - 0.10, Z_PARA + 0.05, CAST)
# tan fascia round the entrance canopy (M_Canopy, 16.25-16.85; entrance fix Dec 2026)


def fascia(F, ring, z_at, depth=0.3, off=0.04, lip=0.02, m=CAST):
    """band `off` outside the ring (u, v) from z_at(u) - depth to z_at(u) + lip, with a top face over the whole ring"""
    n = len(ring)
    P = []
    for i in range(n):                                   # offset each vertex along the bisector (convex CCW ring)
        a, b, c = ring[i - 1], ring[i], ring[(i + 1) % n]
        n1 = Vector((b[1] - a[1], -(b[0] - a[0]))).normalized()
        n2 = Vector((c[1] - b[1], -(c[0] - b[0]))).normalized()
        d = (n1 + n2).normalized() * (off / max(0.3, (n1 + n2).normalized().dot(n1)))
        P.append((b[0] + d.x, b[1] + d.y))
    for i in range(n):
        (ua, va), (ub, vb) = P[i], P[(i + 1) % n]
        A, B = Vector((*F(ua, va), 0)), Vector((*F(ub, vb), 0))
        nn = Vector(((B - A).y, -(B - A).x, 0))
        za, zb = z_at(ua), z_at(ub)
        fxyz([(A.x, A.y, za - depth), (B.x, B.y, zb - depth), (B.x, B.y, zb + lip), (A.x, A.y, za + lip)], tuple(nn), m)
    fxyz([(*F(u, v), z_at(u) + lip) for u, v in P], (0, 0, 1), m)


fascia(M, [(255.5, V_SPLIT), (258.1, V_SPLIT), (258.1, 128.75), (255.5, 128.75)], lambda u: 16.85, depth=0.62)
# downlights in the canopy soffit (Street View: one row over the doors), 2 mm under it
for _v in (125.4, 126.45, 127.5):
    fxyz([(*M(256.75, _v - 0.15), 16.24), (*M(257.05, _v - 0.15), 16.24), (*M(257.05, _v + 0.15), 16.24),
          (*M(256.75, _v + 0.15), 16.24)], (0, 0, -1), WHITEP)
# roof hatch on the SW tower deck
gbox(M, 236.0, 237.0, 104.5, 105.5, 32.15, 32.6, METAL)

ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)
ob["cm_collide"] = 0


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += _all_objs(ch)
    return out


def box_uvs():
    done = set()
    for o in _all_objs(top):
        if o.type != "MESH" or o.data.name in done:
            continue
        me = o.data
        done.add(me.name)
        uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        uv = uvl.data
        R3m = o.matrix_world.to_3x3()
        for p in me.polygons:
            n = R3m @ p.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    uv[li].uv = (c.x, c.y if n.z > 0 else -c.y)
                elif ax == 0:
                    uv[li].uv = (c.y if n.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if n.y > 0 else c.x, c.z)
    return len(done)


print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
