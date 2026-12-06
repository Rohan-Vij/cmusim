# 5126 Beeler St (OSM way/544174164) facades + roofs for CMU Sim. Private house, not CMU (cmu:false); no names of
# residents or owners are recorded anywhere. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/beeler_5126.blend \
#       --python blender/reference/beeler_5126/src/facades.py
# 1. re-execs massing.py (rebuilds BEELER_5126_MASSING; no verify / save), 2. rebuilds every other child collection of
# BEELER_5126 (facades, porch, roofs, detail, sign), 3. box UVs, 4. lidar check, save.
# Every brick wall gets a skin OFF proud of its massing face with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, pano on the far side of Beeler St, heading 146, pitch 88-100, fov 30: the front square on.
#     Measured on the wall plane (75.8 px/m: the 7.28 m wall spans 552 px) and the porch-front plane (84 px/m):
#     - upper floor: two double-hung windows, white casings, stone sills, upper sash with muntins (3 x 2), lower sash
#       plain; centres u 1.86 / -1.45, casing 1.2 x 1.42 m, sills 0.2 m over the porch roof at the wall;
#     - a deep white frieze under a level boxed soffit, gutter on the fascia, white downspouts at both front corners;
#     - ground floor (behind the porch): a twin window centred u 1.25 (1.9 m over its casing), upper sashes with
#       ornamental lites; the front door u -1.61 (0.86 x 2.0 m), dark leaf, white casing; door sill = porch floor;
#     - porch: square brick piers (0.6 m) at u 3.5..4.1, -1.08..-0.48, -3.55..-2.95, a white boxed beam under the
#       porch-roof fascia, a brick knee wall (hidden by the big shrub) left of the middle pier, concrete steps (4 risers)
#       between the middle and the right pier with a black pipe handrail on the right, "5126" in light numerals on
#       the right (SW) pier's front face 0.83 m above the porch floor;
#     - dormer: light siding face with two small windows side by side, white rake.
#   Street View Nov 2024 from the NE (5132 Beeler, heading 200) and from the SW (5120 Beeler, heading 115): both side
#     gables with white rake boards and boxed cornice returns at the eaves, a second-floor window near the front of
#     each side wall, an attic window in the SW gable, the chimney rising off the front slope at the NE gable, a light
#     concrete foundation band under the brick.
#   Not seen: the rear (under a tree; the lidar shows a stoop with a door hood at u -1.7..-0.6), the ground floor of
#   both side walls (neighbours 1.1-1.6 m away). Those windows are typical for the type (NOTES.md).
# Frames: G = building grid (massing.py): u along Beeler St (+NE), v toward the street (+NW), TH = 35.2 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "beeler_5126", "BEELER_5126"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, roof_h = MS["G"], MS["Z"], MS["roof_h"]
U0, U1, V0, V1 = MS["WALL"]                          # -3.43 / 3.85 / -6.03 / 2.45
RIDGE_V, RIDGE_H, PITCH_F, PITCH_R = MS["RIDGE_V"], MS["RIDGE_H"], MS["PITCH_F"], MS["PITCH_R"]
EAVE_F, EAVE_R, RAKE_SW, RAKE_NE, ROOF_T = MS["EAVE_F"], MS["EAVE_R"], MS["RAKE_SW"], MS["RAKE_NE"], MS["ROOF_T"]
PU0, PU1, PV0, PV1 = MS["PORCH"]
PORCH_EAVE_H, PORCH_T = MS["PORCH_EAVE_H"], MS["PORCH_T"]
SU0, SU1, SV0, SV1 = MS["SIDE"]
SIDE_H_IN, SIDE_H_OUT = MS["SIDE_H_IN"], MS["SIDE_H_OUT"]
CU0, CU1, CV0, CV1, CH = MS["CHIMNEY"]
DW0, DW1 = MS["DORMER_WALL"]
D_RU, D_RH, D_P, D_T, D_FRONT = (MS["DORMER_RIDGE_U"], MS["DORMER_RIDGE_H"], MS["DORMER_PITCH"], MS["DORMER_T"],
                                 MS["DORMER_FRONT"])
Z_BASE = MS["Z_BASE"]

# ---- levels (world Z) ----
FF = Z(MS["PORCH_FLOOR_H"])            # 20.45 first floor = porch floor = front door sill
Z_FOUND = 20.20                        # top of the concrete foundation band on the sides and the rear
Z_SOFFIT = 25.40                       # level boxed soffit under the main eaves (fascia bottom Z(6.07-0.25) = 25.42)
Z_FRIEZE = 25.15                       # white frieze board 25.15..Z_SOFFIT (Street View: a deep white band)
GR = (FF + 0.75, FF + 2.10)            # ground-floor windows (sill, head): 21.20 / 22.55, under the 22.68 porch soffit
UP = (23.75, 25.05)                    # upper-floor windows: sills 0.27 m over the porch roof at the wall (23.48)
AT = (26.55, 27.45)                    # attic windows in the gables
BS = (19.75, 20.10)                    # basement windows in the foundation band
Z_PORCH_SOFFIT = Z(PORCH_EAVE_H - PORCH_T)   # 22.68
Z_BEAM = Z_PORCH_SOFFIT - 0.30         # porch beam bottom = pier tops
Z_KNEE = FF + 0.85                     # knee-wall top (below the 0.06 cap)
Z_WALK = 19.75                         # DEM at the foot of the front steps (u -2, v 6.5-7)

OFF, GW = 0.10, 0.015                  # brick skin / glass plane (w, metres outward of the massing wall)

BRICK, SHINGLE, WHITE, RED = "MAT_BrickRed", "MAT_RoofShingle", "MAT_TrimWhite", "MAT_PaintRed"
CONC, GLASS, DARK = "MAT_Concrete", "MAT_GlassDark", "MAT_MullionDark"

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                  # front door leaf, pipe handrail (shared)
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, WHITE, RED, CONC))   # from massing.py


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
        Q = []
        for p in P:                                  # drop repeated corners (apex of a gable band)
            if not Q or (p - Q[-1]).length > 1e-5:
                Q.append(p)
        if len(Q) > 2 and (Q[0] - Q[-1]).length < 1e-5:
            Q.pop()
        if len(Q) < 3:
            return
        c = Vector((0, 0, 0))
        for i in range(1, len(Q) - 1):
            c += (Q[i] - Q[0]).cross(Q[i + 1] - Q[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            Q = Q[::-1]
        i = len(s.v)
        s.v += Q
        s.f.append(tuple(range(i, i + len(Q))))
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
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above."""

    def __init__(s, name, a, b):
        s.name = name
        s.a, s.b = a, b
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def s_of(s, u=None, v=None):
        (ua, va), (ub, vb) = s.a, s.b
        if u is not None:
            return (u - ua) / (ub - ua) * s.L
        return (v - va) / (vb - va) * s.L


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
    for mb, cname, suf in ((wall.mb, f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ skin with holes (and sloped gable edges)
def skin(mb, bounds, z0, z1, holes, m, w_out, w_in, zbreaks=()):
    """Flat skin at w_out between z0 and z1 whose s-extent at height z is bounds(z) = (sL, sR) (linear between the
    zbreaks), with rectangular holes (s0, s1, za, zb); each hole gets reveals back to w_in."""
    H = []
    for h in holes:
        za, zb = max(h[2], z0), min(h[3], z1)
        if zb - za > 1e-3:
            H.append((h[0], h[1], za, zb, len(h) > 4 and h[4] and za == h[2]))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H} | {z for z in zbreaks if z0 < z < z1})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [None] + [x for ab in cut for x in ab] + [None]      # None = the sloped / straight outer edge
        for k in range(0, len(ends), 2):
            a, b = ends[k], ends[k + 1]
            la, lb = (bounds(za)[0], bounds(zb)[0]) if a is None else (a, a)
            ra, rb = (bounds(za)[1], bounds(zb)[1]) if b is None else (b, b)
            if max(ra - la, rb - lb) > 1e-4:
                mb.face([(la, w_out, za), (ra, w_out, za), (rb, w_out, zb), (lb, w_out, zb)], (0, 1, 0), m)
    for (a, b, za, zb, nobot) in H:
        mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)
        if not nobot:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)


def rect(s0, s1):
    return lambda z: (s0, s1)


# ------------------------------------------------------------------ openings
def sash_bars(W, a, b, za, zh, w, cols, rows):
    """muntins on a sash rectangle (white, 25 mm)"""
    for k in range(1, cols):
        x = a + (b - a) * k / cols
        W.db.box(x - 0.0125, x + 0.0125, w, w + 0.025, za, zh, WHITE, "FLR")
    for k in range(1, rows):
        z = za + (zh - za) * k / rows
        W.db.box(a, b, w, w + 0.025, z - 0.0125, z + 0.0125, WHITE, "FTD")


def window(W, sc, width, za, zh, w0=OFF, twin=False, upper=(3, 2), casing=0.10, sill=True, skin_m=None):
    """double-hung window centred at s = sc (Street View: white casings, white sashes, upper sash with muntins,
    plain lower sash, stone/concrete sill). The opening is cut in the skin; glass at w = GW."""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    fw, d = 0.055, 0.05
    lights = [(a, b)] if not twin else [(a, sc - 0.06), (sc + 0.06, b)]
    if twin:
        W.db.box(sc - 0.06, sc + 0.06, GW, w0 + 0.01, za, zh, WHITE, "FLR")            # centre mullion
    for (x0, x1) in lights:
        zr = za + (zh - za) * 0.5
        W.db.box(x0, x1, GW, GW + d, zh - fw, zh, WHITE, "FD")
        W.db.box(x0, x1, GW, GW + d, za, za + fw, WHITE, "FT")
        W.db.box(x0, x0 + fw, GW, GW + d, za, zh, WHITE, "FR")
        W.db.box(x1 - fw, x1, GW, GW + d, za, zh, WHITE, "FL")
        W.db.box(x0, x1, GW, GW + d + 0.03, zr - 0.03, zr + 0.03, WHITE, "FTD")       # meeting rail
        if upper:
            sash_bars(W, x0 + fw, x1 - fw, zr + 0.03, zh - fw, GW + 0.01, *upper)
    # exterior casing boards on the skin face
    c, cd = casing, 0.025
    W.db.box(a - c, b + c, w0, w0 + cd, zh, zh + c, WHITE, "FTLR")
    W.db.box(a - c, a, w0, w0 + cd, za, zh, WHITE, "FLR")
    W.db.box(b, b + c, w0, w0 + cd, za, zh, WHITE, "FLR")
    if sill:
        W.db.box(a - c - 0.05, b + c + 0.05, w0 - 0.02, w0 + 0.07, za - 0.08, za + 0.01, CONC, "FTDLR")   # top 1 cm over the reveal (review 2)


def door(W, sc, width, zs, height, w0=OFF, leaf=DARK, panels=True):
    """entrance door: dark leaf recessed to GW + 0.02, white casing, concrete threshold"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt, True))          # True: no bottom reveal (the threshold below closes it)
    W.mb.rect_w(a, b, zs, zt, GW + 0.02, 1, leaf)
    if panels:                      # three raised panels on the leaf
        for z0, z1 in ((zs + 0.15, zs + 0.85), (zs + 0.95, zs + 1.45), (zs + 1.55, zt - 0.15)):
            W.db.box(a + 0.12, b - 0.12, GW + 0.02, GW + 0.04, z0, z1, leaf, "FTDLR")
    W.db.box(b - 0.16, b - 0.10, GW + 0.04, GW + 0.09, zs + 0.95, zs + 1.02, "MAT_TrimWhite", "FTDLR")   # knob
    c = 0.11
    W.db.box(a - c, b + c, w0, w0 + 0.03, zt, zt + c, WHITE, "FTLR")
    W.db.box(a - c, a, w0, w0 + 0.03, zs, zt, WHITE, "FLR")
    W.db.box(b, b + c, w0, w0 + 0.03, zs, zt, WHITE, "FLR")
    # concrete threshold 1 cm over the floor: hides the brick reveal bottom at zs that sat on the porch floor top
    # (export pass, review defect 1)
    W.mb.box(a - 0.02, b + 0.02, GW, w0 + 0.04, zs - 0.04, zs + 0.01, CONC, "FTLR")


def downspout(W, s, z0, z1, w0=OFF):
    W.db.box(s - 0.045, s + 0.045, w0 + 0.01, w0 + 0.10, z0, z1, WHITE, "FLRT")


# ================================================================== FRONT (NW, outward +v), s from the NE corner
w = Wall("Front", (U1, V1), (U0, V1))
su = lambda u: w.s_of(u=u)
window(w, su(1.86), 1.00, *UP)                                     # upper floor (Street View: u 1.86 / -1.45)
window(w, su(-1.45), 1.00, *UP)
window(w, su(1.25), 1.70, *GR, twin=True, upper=(2, 2))            # ground-floor twin window behind the porch
door(w, su(-1.61), 0.86, FF, 2.03)                                 # front door
z_skin0 = FF - 0.05
skin(w.mb, rect(-OFF, w.L + OFF), z_skin0, Z_FRIEZE, w.holes, BRICK, OFF, GW)
w.db.box(-OFF - 0.03, w.L + OFF + 0.03, 0.0, OFF + 0.03, Z_FRIEZE, Z_SOFFIT + 0.01, WHITE, "FTDLR")   # frieze
for s_ in (0.06, w.L - 0.06):                                      # downspouts at both front corners onto the porch roof
    downspout(w, s_, Z(MS["PORCH_TOP_H"]) - 0.05, Z_SOFFIT)
emit(w, "NW")

# ================================================================== REAR (SE, outward -v), s from the SW corner
# under a tree in all imagery: the lidar stoop / hood at u -1.7..-0.6 marks the back door; kitchen + bath windows
w = Wall("Rear", (U0, V0), (U1, V0))
su = lambda u: w.s_of(u=u)
door(w, su(-1.15), 0.86, FF, 2.03)
window(w, su(0.75), 0.90, FF + 1.00, GR[1])                         # kitchen window (higher sill)
window(w, su(2.55), 0.90, *GR)
window(w, su(-1.45), 1.00, *UP)
window(w, su(0.30), 0.60, UP[0] + 0.45, UP[1], upper=(1, 1))      # small bath window
window(w, su(2.25), 1.00, *UP)
for u in (1.6, -2.6):
    window(w, su(u), 0.75, *BS, upper=None, casing=0.0, sill=False)    # basement windows
skin(w.mb, rect(-OFF, w.L + OFF), Z_FOUND, Z_FRIEZE, w.holes, BRICK, OFF, GW)
skin(w.mb, rect(-OFF, w.L + OFF), Z_BASE + 0.25, Z_FOUND, w.holes, CONC, OFF, GW)
w.db.box(-OFF - 0.03, w.L + OFF + 0.03, 0.0, OFF + 0.03, Z_FRIEZE, Z_SOFFIT + 0.01, WHITE, "FTDLR")
for s_ in (0.06, w.L - 0.06):
    downspout(w, s_, Z_BASE + 0.3, Z_SOFFIT)
emit(w, "SE")


# ================================================================== GABLE ENDS (NE outward +u, SW outward -u)
Z_UNDER_RIDGE = Z(RIDGE_H - ROOF_T)


def gable_bounds(v_of_s, s_of_v):
    """s-extent of a gable-end skin at height z: full width up to the roof's underside at the corners, then the two
    rakes (roof underside = roof_h(v) - ROOF_T) closing at the ridge"""
    s_a, s_b = -OFF, None

    def f(z, L):
        vf = RIDGE_V + max(Z_UNDER_RIDGE - z, 0.0) / PITCH_F           # front rake at height z
        vr = RIDGE_V - max(Z_UNDER_RIDGE - z, 0.0) / PITCH_R           # rear rake
        sa, sb = sorted((s_of_v(vf), s_of_v(vr)))
        return max(sa, -OFF), min(sb, L + OFF)
    return f


def gable(name, side, a, b, out_u, wins):
    w = Wall(name, a, b)
    sv = lambda v: w.s_of(v=v)
    for (v, width, zz, kw) in wins:
        window(w, sv(v), width, *zz, **kw)
    f = gable_bounds(None, sv)
    bounds = lambda z: f(z, w.L)
    zb = sorted({Z(roof_h(V1 + OFF) - ROOF_T), Z(roof_h(V0 - OFF) - ROOF_T)})
    skin(w.mb, bounds, Z_FOUND, Z_UNDER_RIDGE, w.holes, BRICK, OFF, GW, zbreaks=zb)
    skin(w.mb, rect(-OFF, w.L + OFF), Z_BASE + 0.25, Z_FOUND, w.holes, CONC, OFF, GW)
    return w


# NE gable (faces 5130, 1.1 m away): the one-storey red projection covers the ground floor at v -5.75..-1.75
w = gable("Gable_NE", "NE", (U1, V0), (U1, V1), +1, [
    (0.95, 0.90, GR, {}), (0.95, 1.00, UP, {}), (-3.95, 1.00, UP, {}),
    (RIDGE_V, 0.75, AT, {"upper": (2, 1)}),
    (-0.6, 0.75, BS, {"upper": None, "casing": 0.0, "sill": False}),
])
emit(w, "NE")
# SW gable (faces 5124, 1.6 m away): Street View from the SW shows the front second-floor window and the attic window
w = gable("Gable_SW", "SW", (U0, V1), (U0, V0), -1, [
    (0.95, 0.90, GR, {}), (-3.40, 0.90, GR, {}), (0.95, 1.00, UP, {}), (-3.95, 1.00, UP, {}),
    (RIDGE_V, 0.75, AT, {"upper": (2, 1)}),
    (-1.2, 0.75, BS, {"upper": None, "casing": 0.0, "sill": False}),
    (-4.6, 0.75, BS, {"upper": None, "casing": 0.0, "sill": False}),
])
emit(w, "SW")

# ================================================================== NE one-storey projection (red-painted boards)
OP = 0.04
z_eave_out = Z(SIDE_H_OUT)
w = Wall("Side_NE_face", (SU1, SV0), (SU1, SV1))                   # NE face, outward +u
window(w, w.L / 2, 0.80, GR[0], min(GR[1], z_eave_out - 0.35), w0=OP, upper=(2, 1))
skin(w.mb, rect(-OP, w.L + OP), Z_BASE + 0.25, z_eave_out - 0.15, w.holes, RED, OP, GW)
w.db.box(-OP - 0.02, w.L + OP + 0.02, 0.0, OP + 0.03, z_eave_out - 0.17, z_eave_out - 0.01, WHITE, "FTDLR")  # fascia
for s_ in (0.0, w.L):                                               # white corner boards
    w.db.box(s_ - OP - 0.03, s_ + OP + 0.03, 0.0, OP + 0.02, Z_BASE + 0.25, z_eave_out - 0.17, WHITE, "FLR")
emit(w, "NE")

# ================================================================== FRONT DORMER face (white siding, two windows)
w = Wall("Dormer", (DW1, D_FRONT), (DW0, D_FRONT))
su = lambda u: w.s_of(u=u)
OD = 0.04
z_d0 = Z(roof_h(D_FRONT)) - 0.02                                    # where the face meets the main roof
z_dw = Z(D_RH - D_P * (D_RU - DW0) - D_T + 0.03)                    # top of the cheeks (27.40)
z_dap = Z(D_RH - D_T + 0.03)                                        # apex under the dormer roof
for u in (D_RU + 0.41, D_RU - 0.41):
    window(w, su(u), 0.66, z_d0 + 0.28, z_d0 + 1.00, w0=OD, upper=None, casing=0.08)
s_ap = su(D_RU)


def dormer_bounds(z):
    if z <= z_dw:
        return (-OD, w.L + OD)
    t = (z - z_dw) / (z_dap - z_dw)
    return (-OD + (s_ap + OD) * t, w.L + OD - (w.L + OD - s_ap) * t)


skin(w.mb, dormer_bounds, z_d0, z_dap, w.holes, WHITE, OD, GW, zbreaks=(z_dw,))
for z in [z_d0 + 0.14 * k for k in range(1, 9)]:                    # lap-siding shadow lines (detail)
    if z < z_dw - 0.05 and not (z_d0 + 0.18 < z < z_d0 + 1.10):
        w.db.box(-OD, w.L + OD, OD, OD + 0.012, z - 0.012, z, WHITE, "FTD")
emit(w, "NW")


# ================================================================== world-space builder (roofs, porch)
def gface(mb, P, N, m):
    mb.face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (= v0 rear / v1 front / u1 NE / u0 SW), T top, D bottom"""
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        gface(mb, [(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m)
    if "T" in sides:
        gface(mb, [(p.x, p.y, z1) for p in c], (0, 0, 1), m)
    if "D" in sides:
        gface(mb, [(p.x, p.y, z0) for p in c], (0, 0, -1), m)


def gprism_u(mb, u0, u1, prof, m):
    """closed prism of polygon prof [(v, Z), ...] along u"""
    A = [Vector((*G(u0, v), z)) for v, z in prof]
    B = [Vector((*G(u1, v), z)) for v, z in prof]
    cu = Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0))
    mb.face_xyz(A, -cu, m)
    mb.face_xyz(B, cu, m)
    cen = sum(A, Vector()) / len(A)
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        mid = (A[i] + A[j]) / 2
        nrm = mid - cen
        nrm -= cu * nrm.dot(cu)
        mb.face_xyz([A[i], A[j], B[j], B[i]], nrm, m)


def gprism_v(mb, v0, v1, prof, m):
    """closed prism of polygon prof [(u, Z), ...] along v"""
    A = [Vector((*G(u, v0), z)) for u, z in prof]
    B = [Vector((*G(u, v1), z)) for u, z in prof]
    cv = Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0))
    mb.face_xyz(A, -cv, m)
    mb.face_xyz(B, cv, m)
    cen = sum(A, Vector()) / len(A)
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        mid = (A[i] + A[j]) / 2
        nrm = mid - cen
        nrm -= cv * nrm.dot(cv)
        mb.face_xyz([A[i], A[j], B[j], B[i]], nrm, m)


def emit_world(mb, name, cname, collide=True):
    if not mb.f:
        return
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


slab_under = lambda v: Z(roof_h(v) - ROOF_T)

# ---- ROOFS: level boxed soffits under both eaves, running out under the rakes as the cornice returns (Street View
# from the NE and the SW: white boxed returns at the gable corners); gutters; ridge cap; chimney cap
rf, rd = MB(), MB()
for (vw, ve) in ((V1 + OFF, EAVE_F), (V0 - OFF, EAVE_R)):
    prof = [(vw, Z_SOFFIT), (ve, Z_SOFFIT), (ve, slab_under(ve) - 0.005), (vw, slab_under(vw) - 0.005)]
    if ve < vw:
        prof = prof[::-1]
    gprism_u(rf, RAKE_SW + 0.02, RAKE_NE - 0.02, prof, WHITE)
# gutters on the front and rear fascias (white K-style, box)
gbox(rd, RAKE_SW, RAKE_NE, EAVE_F, EAVE_F + 0.13, Z(roof_h(EAVE_F)) - 0.22, Z(roof_h(EAVE_F)) - 0.06, WHITE)
gbox(rd, RAKE_SW, RAKE_NE, EAVE_R - 0.13, EAVE_R, Z(roof_h(EAVE_R)) - 0.22, Z(roof_h(EAVE_R)) - 0.06, WHITE)
# downspout heads: gutter outlet back to the wall at the four corners
for u in (U0 + 0.06, U1 - 0.06):
    gbox(rd, u - 0.045, u + 0.045, V1 + OFF, EAVE_F + 0.05, Z_SOFFIT - 0.10, Z_SOFFIT, WHITE)
    gbox(rd, u - 0.045, u + 0.045, EAVE_R - 0.05, V0 - OFF, Z_SOFFIT - 0.10, Z_SOFFIT, WHITE)
# ridge cap
gprism_u(rd, RAKE_SW + 0.01, RAKE_NE - 0.01, [(RIDGE_V - 0.16, Z(RIDGE_H) - 0.10), (RIDGE_V + 0.16, Z(RIDGE_H) - 0.10),
                                (RIDGE_V, Z(RIDGE_H) + 0.04)], SHINGLE)
# chimney cap (concrete, 5 cm proud) and two flue tiles
gbox(rf, CU0 - 0.05, CU1 + 0.05, CV0 - 0.05, CV1 + 0.05, Z(CH) - 0.10, Z(CH) + 0.02, CONC)
for cu in (CU0 + 0.20, CU1 - 0.20):
    gbox(rd, cu - 0.10, cu + 0.10, (CV0 + CV1) / 2 - 0.10, (CV0 + CV1) / 2 + 0.10, Z(CH) + 0.02, Z(CH) + 0.10, CONC,
         "SNEW")
emit_world(rf, "F_Roof_trim", "ROOFS")
emit_world(rd, "F_Roof_detail", DETAIL, collide=False)

# ---- PORCH: brick piers, white boxed beam, brick knee walls with concrete caps, concrete steps, pipe handrail
pc, pd = MB(), MB()
PV_F = PV1 - 0.20                                   # porch floor front edge (massing M_Porch_Floor) = pier fronts
PIERS = [(3.51, 4.11), (-1.08, -0.48), (-3.55, -2.95)]   # NE pier 1 cm past the porch base end (review 5)
PV_P = (PV_F - 0.60, PV_F + 0.01)                   # pier depth (fronts 1 cm proud of the porch base, review 5)
for u0, u1 in PIERS:
    gbox(pc, u0, u1, *PV_P, Z_BASE + 0.25, Z_BEAM - 0.08, BRICK)
    gbox(pc, u0 - 0.04, u1 + 0.04, PV_P[0] - 0.04, PV_P[1] + 0.04, Z_BEAM - 0.08, Z_BEAM, CONC)   # pier cap
# boxed beam along the front and back to the wall on both sides (white), under the porch-roof soffit
gbox(pc, PIERS[2][0], PIERS[0][1], *PV_P, Z_BEAM, Z_PORCH_SOFFIT - 0.005, WHITE, "SNEWD")
for u0, u1 in (PIERS[0], PIERS[2]):
    gbox(pc, u0 + 0.10, u1 - 0.10, V1 + OFF, PV_P[0], Z_BEAM + 0.05, Z_PORCH_SOFFIT - 0.005, WHITE, "EWD")
# knee walls: front between the NE and the middle pier; both sides from the front pier back to the wall
KW = 0.30
knee = [(PIERS[1][1], PIERS[0][0], PV_F - 0.05 - KW, PV_F - 0.05),
        (PIERS[0][1] - KW - 0.05, PIERS[0][1] - 0.05, V1 + OFF, PV_P[0]),
        (PIERS[2][0] + 0.05, PIERS[2][0] + 0.05 + KW, V1 + OFF, PV_P[0])]
for i, (u0, u1, v0, v1) in enumerate(knee):
    gbox(pc, u0, u1, v0, v1, FF - 0.05, Z_KNEE, BRICK, "SN" if i == 0 else "EW")   # ends are buried in piers / wall
    gbox(pc, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, Z_KNEE, Z_KNEE + 0.06, CONC)
# front steps: 4 risers of 0.175 from the walk (19.75) to the porch floor, between the middle and the right pier
SU = (PIERS[2][1] + 0.02, PIERS[1][0] - 0.02)
RISE, TREAD, NST = (FF - Z_WALK) / 4, 0.30, 3
for k in range(NST):
    gbox(pc, *SU, PV_F, PV_F + TREAD * (NST - k), Z_WALK - 0.25, Z_WALK + RISE * (k + 1), CONC, "NEWT")
# black pipe handrail on the SW side of the steps (Street View): two posts and a sloped rail
hu = SU[0] + 0.08
p_lo, p_hi = (PV_F + TREAD * NST - 0.10, Z_WALK + RISE), (PV_F + 0.10, Z_WALK + RISE * NST)
for v, z in (p_lo, p_hi):
    gbox(pd, hu - 0.025, hu + 0.025, v - 0.025, v + 0.025, z, z + 0.90, DARK, "SNEWT")
A0, A1 = G(hu, p_lo[0]), G(hu, p_hi[0])
if True:
    za, zb = p_lo[1] + 0.90, p_hi[1] + 0.90
    nu = Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0))
    e = nu * 0.025
    P0, P1 = Vector((*A0, za)), Vector((*A1, zb))
    gface(pd, [P0 - e, P1 - e, P1 + e, P0 + e], (0, 0, 1), DARK)
    gface(pd, [P0 - e + Vector((0, 0, -0.05)), P0 + e + Vector((0, 0, -0.05)), P1 + e + Vector((0, 0, -0.05)),
               P1 - e + Vector((0, 0, -0.05))], (0, 0, -1), DARK)
    for sgn in (-1, 1):
        gface(pd, [P0 + e * sgn, P1 + e * sgn, P1 + e * sgn + Vector((0, 0, -0.05)), P0 + e * sgn + Vector((0, 0, -0.05))],
              tuple(nu * sgn), DARK)
# porch ceiling light by the door (small white box)
gbox(pd, -2.30, -2.18, V1 + OFF, V1 + OFF + 0.10, FF + 1.75, FF + 1.95, WHITE)

# ---- rear stoop (lidar: returns 0.9-1.5 m behind the rear wall at u -1.7..-0.6) and door hood
RS = (-1.75, -0.55)
gbox(pc, *RS, V0 - 1.00, V0 - OFF, Z_BASE + 0.25, FF - 0.18, CONC, "SEWT")
gbox(pc, *RS, V0 - 1.28, V0 - 1.00, Z_BASE + 0.25, FF - 0.40, CONC, "SEWT")
gbox(pc, *RS, V0 - 1.56, V0 - 1.28, Z_BASE + 0.25, FF - 0.62, CONC, "SEWT")
# review defect 3: lidar returns put the hood edge at ~1.45 m from the wall (Z 22.95-23.01 at v -7.4..-7.5) and
# 23.45 at the wall; returns 1.5-2.4 m over the stoop = two posts at the outer corners
hz_in, hz_out, HV = 23.45, 22.95, V0 - 1.45                     # shed hood falling away from the wall
gprism_u(pc, RS[0] - 0.10, RS[1] + 0.10, [(V0 - OFF, hz_in - 0.12), (HV, hz_out - 0.12), (HV, hz_out),
                                          (V0 - OFF, hz_in)], SHINGLE)
for u in (RS[0] - 0.02, RS[1] - 0.08):                          # white posts at the outer corners, on the bottom step
    gbox(pc, u, u + 0.10, HV + 0.05, HV + 0.15, FF - 0.62, hz_out - 0.06, WHITE, "SNEW")
emit_world(pc, "F_Porch", "PORCH")
emit_world(pd, "F_Porch_detail", DETAIL, collide=False)

# ---- NE projection: white fascia on its front and rear ends under the shed roof
sd = MB()
for v0, v1 in ((SV1, SV1 + 0.03), (SV0 - 0.03, SV0)):
    gprism_v(sd, v0, v1, [(SU0 + OFF, Z(SIDE_H_IN) - 0.17), (SU1 + 0.04, z_eave_out - 0.17),
                          (SU1 + 0.04, z_eave_out - 0.01), (SU0 + OFF, Z(SIDE_H_IN) - 0.01)], WHITE)
emit_world(sd, "F_SideNE_detail", DETAIL, collide=False)

# ================================================================== SIGN: house number on the SW pier's front face
sg = MB()
pu = sum(PIERS[2]) / 2
z_n = FF + 0.83
gbox(sg, pu - 0.19, pu + 0.19, PV_P[1], PV_P[1] + 0.012, z_n - 0.10, z_n + 0.10, BRICK, "NEWTD")
ob = emit_world(sg, "SIGN_1", "SIGN_DETAIL", collide=False)
ob["text"] = "5126"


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
mats_used = set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        mats_used |= {m.name for m in o.data.materials if m}
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats_used), sorted(mats_used))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
