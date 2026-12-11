# 4626 Henry St. (CMU-owned four-family house, 1915; OSM way/543159707): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/henry_4626.blend \
#       --python blender/reference/henry_4626/src/facades.py
# 1. re-execs massing.py (rebuilds HENRY_4626_MASSING; no verify / save) and recolours the dormer cheeks (grey
#    cladding), 2. rebuilds every other child collection of HENRY_4626 (FACADE_N / E / S, DORMER, PORCH, ROOFS,
#    TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Each visible wall gets a brick skin proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, pano DBfMFdrAXkvGN0kowlfNSg (Henry St in front of the W end, G u 0.23 / v 22.8), heading 160,
#     the front nearly head-on (the street tree hides the middle). Pixel readings mapped to the front planes by
#     src/svfit.py: pinhole camera fitted on the party-wall line, the cornice top (lidar h 7.70), the porch roof edge
#     (lidar h 3.88) and the porch columns; roughly +-0.15 m across and +-0.2 m up.
#   Street View Nov 2024, pano -NSu1lFE6f9-vtjBwWTVTQ (Henry St E of the drive, G u 10.3 / v 22.8), headings 205-225:
#     the NE corner, the whole porch, the three upper windows with their slate hoods, the bracketed cornice, the E wall
#     with the fire escape. src/sv_east.py: the E wall is seen almost edge-on, so its opening positions along v are
#     approximate (+-0.5 m) except the ground window near the front.
# Frames (massing.py): G = house grid, +u E (toward the drive / 4628), +v N (toward Henry St), h = Z - 4.92.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "henry_4626", "HENRY_4626"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z = MS["G"], MS["Z"]
front_h, flat_h, rise_h, se_h, shed_h, porch_h = (MS[k] for k in ("front_h", "flat_h", "rise_h", "se_h", "shed_h",
                                                                  "porch_h"))
ridge_v, kink_v = MS["ridge_v"], MS["kink_v"]
UW, UE, VS, VN = MS["MAIN_W"], MS["MAIN_E"], MS["MAIN_S"], MS["MAIN_N"]           # -0.05 / 6.85 / 2.20 / 12.25
SE_U, SE_V = MS["SE_U"], MS["SE_V"]
REAR_S, REAR_E, RMU, RMV, DECK_H = MS["REAR_S"], MS["REAR_E"], MS["REAR_MID_U"], MS["REAR_MID_V"], MS["REAR_DECK_H"]
CORNICE_N, CORNICE_TOP, CORNICE_BOT = MS["CORNICE_N"], MS["CORNICE_TOP"], MS["CORNICE_BOT"]
DORM, CHIMNEYS, PORCH_N = MS["DORMER"], MS["CHIMNEYS"], MS["PORCH_N"]
Z_BASE = Z(MS["hb"])

BRICK, SHINGLE, MEMB, WHITE = "MAT_BrickRed", "MAT_RoofShingle", "MAT_RoofMembraneDark", "MAT_TrimWhite"
GLASS, DARK, CONC, METAL = "MAT_GlassDark", "MAT_TrimDark", "MAT_Concrete", "MAT_MetalDark"
SLATE = SHINGLE     # the window hoods are dark slate-grey (Street View): same tone as the front slope, 8 materials max

OFF_F, OFF_E, OFF_R, GW = 0.10, 0.06, 0.05, 0.01     # skin w: front, E wall, rear parts; glass plane

# ------------------------------------------------------------------ heights (h above 4.92; svfit.py / sv_east.py)
H_PORCH = 0.70              # porch floor = door sill (head-on: sill 0.73; front grade -0.10..-0.30, sidewalk -0.3..-0.6)
GF = (1.45, 3.30)           # ground-floor windows (tall 1-over-1, sill ~0.75 above the floor; head-on 1.50 / 3.33)
UF = (4.85, 6.45)           # second-floor windows (head-on 4.84-4.86 / 6.39-6.52; NE view the same)
H_FRIEZE = 6.95             # cream frieze board under the cornice soffit (CORNICE_BOT 7.20)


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


# ------------------------------------------------------------------ materials (shared names; 8 in all = pack budget)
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # shared: dark residential sash windows
mat(DARK, (0.22, 0.16, 0.11), 0.75)         # dark-red / brown front doors, the door surround (dark teal-grey), copings
mat(CONC, (0.62, 0.61, 0.58), 0.85)         # sills, porch floor + steps, pier and chimney caps, meter box, coping
mat(METAL, (0.07, 0.07, 0.08), 0.55, 0.6)   # black fire escape, porch rail slats
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, MEMB, WHITE))       # massing.py

# dormer: grey cladding on the cheeks (NE view), white face / trim kept
_nu = Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0))
dm = bpy.data.objects["M_Dormer"].data
wi = [m.name for m in dm.materials].index(WHITE)
si = [m.name for m in dm.materials].index(SHINGLE)
for p in dm.polygons:
    if p.material_index == wi and abs(p.normal.dot(_nu)) > 0.9:
        p.material_index = si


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
        for p in P:
            p = Vector(p)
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
        if c.dot(Vector(N)) < 0:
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
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(u1, w0, w1, z0, z1, 1, m)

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
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above."""

    def __init__(s, name, a, b, off):
        s.name = name
        s.off = off
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []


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


def skin(W, s0, s1, z0, top_fn, m, breaks=(), w_out=None, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door, or
    a window whose sill covers the bottom reveal) gets no bottom reveal."""
    w_out = W.off if w_out is None else w_out
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    H = []
    for h in (W.holes if holes is None else holes):
        a, b, za, zb = h[:4]
        if b <= s0 + 1e-4 or a >= s1 - 1e-4:
            continue
        ztop = min(top_fn(max(a, s0)), top_fn(min(b, s1)))
        if zb <= z0 + 1e-4 or za >= ztop - 1e-4:
            continue
        H.append((max(a, s0), min(b, s1), max(za, z0), min(zb, ztop),
                  [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or (len(h) > 4 and h[4] == "stepped"),
                   zb > ztop - 1e-6]))
    xs = sorted({s0, s1} | {h[0] for h in H} | {h[1] for h in H} | {x for x in breaks if s0 < x < s1})
    mb = W.mb
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in H if h[0] <= sm <= h[1])
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                mb.rect_w(sa, sb, z, za, w_out, 1, m)
            z = max(z, zb)
        ta, tb = top_fn(sa), top_fn(sb)
        if max(ta, tb) - z > 1e-4:
            mb.face([(sa, w_out, z), (sb, w_out, z), (sb, w_out, max(tb, z)), (sa, w_out, max(ta, z))], (0, 1, 0), m)
    for (a, b, za, zb, clip) in H:
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)


# ------------------------------------------------------------------ openings
def frame(W, a, b, za, zh, fw=0.06, d0=GW, dep=0.05, rail=None, m=WHITE):
    """white-painted sash frame (Street View: white sashes in every window), optional meeting rail"""
    d1 = d0 + dep
    W.db.box(a, b, d0, d1, zh - fw, zh, m, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, m, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, m, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, m, "FL")
    if rail:
        W.db.box(a + fw, b - fw, d0, d1 + 0.02, rail - 0.03, rail + 0.03, m, "FTD")


def window(W, sc, width, za, zh, rail=True, sill=CONC, hood=None, lintel=None):
    """1-over-1 sash in a brick reveal: glass at GW, white frame, stone sill; `hood` = slate cornice hood (upper floor,
    NE view), `lintel` = flat slate lintel height (ground floor)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh, "stepped") if sill else (a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    frame(W, a, b, za, zh, rail=(za + zh) / 2 + 0.05 if rail else None)
    if sill:
        W.mb.box(a - 0.05, b + 0.05, GW, W.off + 0.06, za - 0.08, za, sill, "FTDLR")
    if hood:                                                # slate hood: a moulded block and a wider cap
        W.mb.box(a - 0.10, b + 0.10, W.off, W.off + 0.10, zh, zh + hood, SLATE, "FTDLR")
        W.mb.box(a - 0.15, b + 0.15, W.off, W.off + 0.16, zh + hood, zh + hood + 0.07, SLATE, "FTDLR")
    if lintel:
        W.mb.box(a - 0.06, b + 0.06, W.off, W.off + 0.03, zh, zh + lintel, SLATE, "FTDLR")


def downspout(W, sc, z0, z1, m=WHITE, w=None):
    w = W.off if w is None else w
    W.db.box(sc - 0.045, sc + 0.045, w + 0.02, w + 0.11, z0, z1, m, "FTLR")


# ================================================================== N FRONT (Henry St, outward +v)
def facade_front():
    w = Wall("Front", (UE, VN), (UW, VN), OFF_F)            # s = UE - u
    S = lambda u: UE - u
    zp = Z(H_PORCH)
    # ground floor (head-on + NE views): the entrance at the W end, two tall windows E of it; bays line up with the
    # three upper windows (u 1.48 / 3.52 / 5.61, 2.05 m apart)
    for uc in (3.45, 5.60):
        window(w, S(uc), 0.85, Z(GF[0]), Z(GF[1]), lintel=0.18)
    for uc in (1.48, 3.52, 5.61):
        window(w, S(uc), 0.82, Z(UF[0]), Z(UF[1]), hood=0.22)
    # entrance (head-on): dark-red panelled double door u 0.70..2.06 with tall glass panels, a stained transom, and a
    # dark painted surround u 0.45..2.31 up to h 3.42
    la, lb = S(2.06), S(0.70)
    zt0, zt1 = Z(2.98), Z(3.28)
    w.holes.append((la, lb, zp, zt1, "stepped"))
    mid = (la + lb) / 2
    panes = [(a, b, zp + 0.95, Z(2.70)) for a, b in ((la + 0.14, mid - 0.12), (mid + 0.12, lb - 0.14))]
    skin(w, la, lb, zp, Z(2.90), DARK, w_out=0.03, w_in=0.01, holes=panes)          # door leaves (rails + stiles)
    w.mb.rect_w(la, lb, Z(2.90), zt0, 0.03, 1, DARK)                                # transom bar
    w.mb.rect_w(la, lb, zt0, zt1, 0.02, 1, GLASS)                                   # transom light
    w.db.box(mid - 0.02, mid + 0.02, 0.03, 0.05, zp, Z(2.90), DARK, "FLR")          # meeting stile
    for a, b, za, zb in panes:                       # the leaves' tall glass panels, 20 mm behind the leaf face
        w.db.rect_w(a, b, za, zb, 0.01, 1, GLASS)
    for x in (mid - 0.10, mid + 0.06):                                              # handles
        w.db.box(x, x + 0.04, 0.03, 0.08, zp + 1.0, zp + 1.12, CONC, "FTDLR")
    for a, b in ((S(2.31), la), (lb, S(0.45))):                                     # surround pilasters
        w.mb.box(a, b, OFF_F, OFF_F + 0.06, zp, Z(3.28), DARK, "FDLR")
    w.mb.box(S(2.31), S(0.45), OFF_F, OFF_F + 0.06, Z(3.28), Z(3.42), DARK, "FTDLR")  # head
    w.mb.box(S(2.36), S(0.40), OFF_F, OFF_F + 0.10, Z(3.42), Z(3.48), DARK, "FTDLR")  # cap
    # house-number plaque on the brick just E of the surround (head-on: a small dark plaque, digits not legible)
    sg = MB()
    sg.box(S(2.56), S(2.40), OFF_F, OFF_F + 0.015, Z(2.02), Z(2.20), DARK, "FTDLR")
    ob_ = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = w.M
    ob_["text"] = "(house-number plaque E of the door; Street View Nov 2024 shows a small dark plaque, digits not legible)"
    ob_["cm_collide"] = 0
    # brick skin from the base to the cornice soffit; the E end wraps the corner to the E skin plane
    s0, s1 = -OFF_E, w.L
    skin(w, s0, s1, Z_BASE, Z(CORNICE_BOT), BRICK)
    # cream frieze board under the cornice + scroll brackets at the corners and between the windows (NE view) and
    # small modillions between them
    w.mb.box(s0, s1, OFF_F, OFF_F + 0.03, Z(H_FRIEZE), Z(CORNICE_BOT), WHITE, "FDL")
    for uc in (0.07, 2.50, 4.56, 6.76):
        sc = S(uc)
        w.mb.box(sc - 0.09, sc + 0.09, OFF_F, 0.58, Z(7.00), Z(CORNICE_BOT), WHITE, "FDLR")
        w.mb.box(sc - 0.08, sc + 0.08, OFF_F, 0.32, Z(6.70), Z(7.00), WHITE, "FDLR")
    for k in range(17):
        uc = 0.07 + (6.76 - 0.07) * (k + 0.5) / 17
        if min(abs(uc - x) for x in (0.07, 2.50, 4.56, 6.76)) < 0.25:
            continue
        sc = S(uc)
        w.db.box(sc - 0.035, sc + 0.035, OFF_F + 0.03, 0.56, Z(CORNICE_BOT) - 0.09, Z(CORNICE_BOT), WHITE, "FDLR")
    emit(w, "N")


# ================================================================== E wall (side drive, outward +u)
SE_STEP = 0.002        # the parapet steps up at SE_V over 2 mm (a vertical riser in the skin and coping)


def e_top(v):
    """roof surface h at the E wall"""
    if v <= SE_V:
        return se_h(v)
    if v <= kink_v(UE):
        return flat_h(UE, v)
    if v <= ridge_v(UE):
        return rise_h(UE, v)
    return front_h(UE, v)


PARAPET = 0.14


def facade_east():
    w = Wall("East", (UE, VS), (UE, VN), OFF_E)              # s = v - VS
    S = lambda v: v - VS
    top_fn = lambda s: Z(e_top(s + VS) + PARAPET)
    brk = [S(x) for x in (SE_V, SE_V + SE_STEP, kink_v(UE), ridge_v(UE))]
    # NE view: one ground-floor window toward the front, a second-floor window and an attic window at the fire escape,
    # a tall boarded opening (painted panel) at grade toward the rear, a meter box (sv_east.py; v +-0.5 m)
    window(w, S(9.50), 0.80, Z(GF[0]), Z(GF[1]), lintel=0.18)
    window(w, S(3.40), 0.80, Z(4.95), Z(UF[1]), lintel=0.18)
    window(w, S(5.05), 0.66, Z(7.55), Z(8.70), lintel=0.15)
    a, b = S(3.05), S(3.95)
    w.holes.append((a, b, Z(0.25), Z(2.40)))
    w.mb.rect_w(a, b, Z(0.25), Z(2.40), 0.04, 1, DARK)
    w.mb.box(a - 0.06, b + 0.06, OFF_E, OFF_E + 0.03, Z(2.40), Z(2.58), SLATE, "FTDLR")
    w.db.box(S(4.30), S(4.70), OFF_E, OFF_E + 0.15, Z(1.05), Z(1.48), CONC, "FTDLR")      # meter
    w.db.box(S(4.47), S(4.53), OFF_E, OFF_E + 0.05, Z(-0.15), Z(1.05), METAL, "FLR")      # its conduit
    w.db.box(S(4.95), S(5.30), OFF_E, OFF_E + 0.25, Z(-0.15), Z(0.55), CONC, "FTLR")      # gas meter at grade
    skin(w, 0.0, w.L + OFF_F, Z_BASE, top_fn, BRICK, breaks=brk)
    # stone coping on the parapet line
    pts = [0.0] + brk + [w.L + OFF_F]
    for sa, sb in zip(pts, pts[1:]):
        za, zb = top_fn(sa), top_fn(sb)
        w.db.face([(sa, OFF_E + 0.03, za), (sb, OFF_E + 0.03, zb), (sb, OFF_E + 0.03, zb + 0.06),
                   (sa, OFF_E + 0.03, za + 0.06)], (0, 1, 0), CONC)
        w.db.face([(sa, -0.25, za + 0.06), (sb, -0.25, zb + 0.06), (sb, OFF_E + 0.03, zb + 0.06),
                   (sa, OFF_E + 0.03, za + 0.06)], (0, 0, 1), CONC)
    downspout(w, w.L - 0.12, Z(-0.17), Z(CORNICE_TOP) - 0.05)                # white, at the NE corner
    downspout(w, 0.15, Z(-0.12), top_fn(0.15) - 0.1, m=METAL)                # rear corner
    for v in (2.55, 2.80):          # two white pipe stubs at grade (review defect 6, pano -NSu... heading 222)
        w.db.box(S(v) - 0.05, S(v) + 0.05, OFF_E, OFF_E + 0.10, Z(-0.20), Z(0.45), WHITE, "FTLR")
    emit(w, "E")


# ================================================================== rear parts (hidden by trees in every view: plain
# brick with plain sash windows on the ell, an assumption recorded in NOTES.md)
def facade_rear():
    # ell S face (v -1.85, outward -v): two bays on each floor
    w = Wall("Ell_S", (UW, REAR_S), (REAR_E, REAR_S), OFF_R)   # s = u - UW
    S = lambda u: u - UW
    for uc in (1.10, 3.90):
        window(w, S(uc), 0.80, Z(GF[0]), Z(3.20), lintel=0.15)
        window(w, S(uc), 0.80, Z(UF[0]), Z(6.35), lintel=0.15)
    skin(w, 0.0, w.L + OFF_R, Z_BASE, lambda s: Z(shed_h(s + UW)) - 0.02, BRICK)
    downspout(w, w.L - 0.10, Z(-0.10), Z(shed_h(REAR_E)) - 0.1, m=METAL)
    emit(w, "S")
    # ell E face (u 5.30, v -1.85..-0.20) and the rear-deck block's E face (v -0.20..2.20): one window per floor each
    w = Wall("Ell_E", (REAR_E, REAR_S), (REAR_E, VS), OFF_R)    # s = v - REAR_S
    S = lambda v: v - REAR_S
    for vc in (-1.02, 1.00):
        window(w, S(vc), 0.75, Z(GF[0]), Z(3.20), lintel=0.15)
        window(w, S(vc), 0.75, Z(UF[0]), Z(6.35) if vc < 0 else Z(6.20), lintel=0.15)
    zs = S(RMV)
    skin(w, -OFF_R, zs, Z_BASE, Z(shed_h(REAR_E)) - 0.02, BRICK)
    skin(w, zs, w.L, Z_BASE, Z(DECK_H) - 0.02, BRICK)
    emit(w, "S")


facade_front()
facade_east()
facade_rear()

# dormer front (v 11.80, outward +v): one sash window, white face, pediment trim (NE view)
w = Wall("Dormer", (DORM["u1"], DORM["v_front"]), (DORM["u0"], DORM["v_front"]), 0.04)   # s = u1 - u
S = lambda u: DORM["u1"] - u
window(w, S(DORM["uc"]), 0.66, Z(8.45), Z(9.30), sill=CONC)
z_foot = Z(front_h(DORM["uc"], DORM["v_front"] + 0.04)) - 0.02
sm = S(DORM["uc"])


def _gable(s):
    return Z(DORM["eave"]) + (Z(DORM["ridge"]) - Z(DORM["eave"])) * (1 - abs(s - sm) / sm) - 0.03


skin(w, 0.0, w.L, z_foot, _gable, WHITE, breaks=(sm,))
for s0_, s1_ in ((-0.06, sm), (sm, w.L + 0.06)):                                    # raking boards
    za = Z(DORM["eave"]) - 0.02 if s0_ < 0 else Z(DORM["ridge"]) + 0.02
    zb = Z(DORM["ridge"]) + 0.02 if s0_ < 0 else Z(DORM["eave"]) - 0.02
    w.db.face([(s0_, 0.10, za), (s1_, 0.10, zb), (s1_, 0.10, zb + 0.12), (s0_, 0.10, za + 0.12)], (0, 1, 0), WHITE)
    w.db.face([(s0_, 0.0, za + 0.12), (s1_, 0.0, zb + 0.12), (s1_, 0.10, zb + 0.12), (s0_, 0.10, za + 0.12)],
              (0, 0, 1), WHITE)
w.db.box(-0.06, w.L + 0.06, 0.04, 0.12, Z(DORM["eave"]) - 0.12, Z(DORM["eave"]), WHITE, "FTDLR")   # pediment base
emit(w, "DORMER")


# ================================================================== world-space builders (grid G)
def W3(p):
    x, y = G(p[0], p[1])
    return Vector((x, y, p[2]))


def NRM(d):
    return tuple(W3(d) - W3((0, 0, 0)))


def fxyz(mb, P, N, m):
    mb.face_xyz([W3(p) for p in P], NRM(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    if "S" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], (0, -1, 0), m)
    if "N" in sides: fxyz(mb, [(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], (0, 1, 0), m)
    if "E" in sides: fxyz(mb, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], (1, 0, 0), m)
    if "W" in sides: fxyz(mb, [(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)], (-1, 0, 0), m)
    if "T" in sides: fxyz(mb, [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], (0, 0, 1), m)
    if "D" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)], (0, 0, -1), m)


def gcyl(mb, uc, vc, z0, z1, r, m, n=8, cap=False):
    """n-sided vertical column (grid G)"""
    P = [(uc + r * math.cos(2 * math.pi * (k + 0.5) / n), vc + r * math.sin(2 * math.pi * (k + 0.5) / n))
         for k in range(n)]
    for k in range(n):
        (ua, va), (ub, vb) = P[k], P[(k + 1) % n]
        nm = ((ua + ub) / 2 - uc, (va + vb) / 2 - vc, 0)
        fxyz(mb, [(ua, va, z0), (ub, vb, z0), (ub, vb, z1), (ua, va, z1)], nm, m)
    if cap:
        fxyz(mb, [(u, v, z1) for u, v in P], (0, 0, 1), m)


def bar(mb, p0, p1, r, m):
    """square bar of half-width r between two grid points (u, v, z)"""
    a, b = W3(p0), W3(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized() * r
    e2 = d.cross(e1).normalized() * r
    C = [e1 + e2, e1 - e2, -e1 - e2, -e1 + e2]
    for k in range(4):
        c0, c1 = C[k], C[(k + 1) % 4]
        mb.face_xyz([a + c0, b + c0, b + c1, a + c1], (c0 + c1), m)
    mb.face_xyz([b + c for c in C], d, m)
    mb.face_xyz([a + c for c in C], -d, m)


por, por_d, rf, rd, fe = MB(), MB(), MB(), MB(), MB()     # porch, porch detail, roofs, roof detail, fire escape
VF = VN + OFF_F                                          # front skin plane
zp = Z(H_PORCH)

# ================================================================== PORCH (head-on + NE views): full width, four
# white columns on brick pedestals, dark slatted rail between them, steps up to the door, entablature with brackets
COLS = (6.47, 4.38, 2.28, 0.20)          # head-on fit u 6.42 / 4.38 / 2.28 / 0.22 (E pier flush with the E wall line)
VC = 14.30                               # column line (porch roof edge v 14.70; floor edge 14.55)
PV1 = 14.55
gbox(por, UW, UE, VF, PV1, zp - 0.15, zp, CONC)                                      # floor
for uc in COLS:                                                                      # brick pedestals + caps
    u0, u1 = max(uc - 0.23, UW), min(uc + 0.23, UE)
    gbox(por, u0, u1, VC - 0.23, VC + 0.23, Z_BASE, Z(1.38), BRICK, "SNEWT")
    gbox(por, u0 - 0.03, u1 + 0.03, VC - 0.26, VC + 0.26, Z(1.38), Z(1.45), CONC)
    ztop = Z(porch_h(uc, VC) - 0.30 - 0.16)          # under the entablature beam
    gbox(por, uc - 0.15, uc + 0.15, VC - 0.15, VC + 0.15, Z(1.45), Z(1.53), WHITE, "SNEWT")      # base
    gcyl(por, uc, VC, Z(1.53), ztop - 0.10, 0.125, WHITE)
    gbox(por, uc - 0.17, uc + 0.17, VC - 0.17, VC + 0.17, ztop - 0.10, ztop, WHITE, "SNEWD")     # capital
# wall pilasters behind the end columns (NE view: a half column against the wall at the E end)
for uc in (6.58, 0.10):
    gbox(por, uc - 0.13, uc + 0.13, VF, VF + 0.12, zp, Z(porch_h(uc, VF) - 0.30) - 0.16, WHITE, "NEW")
# entablature beam (front + both ends) under the massing roof slab, a bracket over every column
def pbox(mb, u0, u1, v0, v1, d0, d1, m, sides="SNEWD"):
    """box whose bottom / top follow the porch roof plane (porch_h - d0 / porch_h - d1): planar, since porch_h is
    linear in u and v"""
    zb = lambda u, v: Z(porch_h(u, v) - d0)
    zt = lambda u, v: Z(porch_h(u, v) - d1)
    if "S" in sides: fxyz(mb, [(u0, v0, zb(u0, v0)), (u1, v0, zb(u1, v0)), (u1, v0, zt(u1, v0)), (u0, v0, zt(u0, v0))], (0, -1, 0), m)
    if "N" in sides: fxyz(mb, [(u0, v1, zb(u0, v1)), (u1, v1, zb(u1, v1)), (u1, v1, zt(u1, v1)), (u0, v1, zt(u0, v1))], (0, 1, 0), m)
    if "E" in sides: fxyz(mb, [(u1, v0, zb(u1, v0)), (u1, v1, zb(u1, v1)), (u1, v1, zt(u1, v1)), (u1, v0, zt(u1, v0))], (1, 0, 0), m)
    if "W" in sides: fxyz(mb, [(u0, v0, zb(u0, v0)), (u0, v1, zb(u0, v1)), (u0, v1, zt(u0, v1)), (u0, v0, zt(u0, v0))], (-1, 0, 0), m)
    if "D" in sides: fxyz(mb, [(u0, v0, zb(u0, v0)), (u1, v0, zb(u1, v0)), (u1, v1, zb(u1, v1)), (u0, v1, zb(u0, v1))], (0, 0, -1), m)


for (u0, u1, v0, v1) in ((UW, UE, VC - 0.20, PORCH_N), (UE - 0.40, UE, VF, VC - 0.20), (UW, UW + 0.40, VF, VC - 0.20)):
    pbox(por, u0, u1, v0, v1, 0.30 + 0.16, 0.30, WHITE)
for uc in COLS:
    zb0 = Z(porch_h(uc, PORCH_N) - 0.30 - 0.16)
    gbox(por_d, uc - 0.07, uc + 0.07, PORCH_N, PORCH_N + 0.06, zb0, zb0 + 0.34, WHITE, "NEWD")
for k in range(28):                                                                  # dentils on the beam face
    uc = UW + 0.12 + (UE - UW - 0.24) * k / 27
    zb1 = Z(porch_h(uc, PORCH_N) - 0.30)
    gbox(por_d, uc - 0.03, uc + 0.03, PORCH_N, PORCH_N + 0.04, zb1 - 0.07, zb1 - 0.01, WHITE, "NEWD")
# skirt between the pedestals under the floor (brick, recessed behind the pedestals), front and E side
for (u0, u1) in ((COLS[1] + 0.23, COLS[0] - 0.23), (COLS[2] + 0.23, COLS[1] - 0.23), (COLS[3] + 0.23, COLS[2] - 0.23)):
    gbox(por, u0, u1, VC - 0.02, VC + 0.02, Z_BASE, zp - 0.15, BRICK, "NS")
gbox(por, UE - 0.06, UE - 0.02, VF, VC - 0.23, Z_BASE, zp - 0.15, BRICK, "EW")


# rails (dark slats between a top and a bottom rail) between the E pedestals and along the E side; the W bay
# (u 0.43..2.05) is the open stair to the door
def rail_run(p0, p1):
    (ua, va), (ub, vb) = p0, p1
    L = math.hypot(ub - ua, vb - va)
    n = max(int(L / 0.11), 1)
    bar(por, (ua, va, zp + 0.08), (ub, vb, zp + 0.08), 0.03, METAL)
    bar(por, (ua, va, Z(1.33)), (ub, vb, Z(1.33)), 0.035, METAL)
    for k in range(1, n):
        f = k / n
        u, v = ua + (ub - ua) * f, va + (vb - va) * f
        bar(por_d, (u, v, zp + 0.11), (u, v, Z(1.30)), 0.014, METAL)


rail_run((COLS[0] - 0.23, VC), (COLS[1] + 0.23, VC))
rail_run((COLS[1] - 0.23, VC), (COLS[2] + 0.23, VC))
rail_run((UE - 0.20, VF + 0.05), (UE - 0.20, VC - 0.23))
# steps from the brick walk up to the door (head-on: in the W bay in front of the door); 4 risers
SA, SB = COLS[3] + 0.25, COLS[2] - 0.25
g_walk = -0.13                                   # DEM at u 1.2, v 15.6
rise = (H_PORCH - g_walk) / 4
for k in range(1, 4):
    gbox(por, SA, SB, PV1 + 0.28 * (k - 1), PV1 + 0.28 * k, Z_BASE, zp - rise * k, CONC, "NEWT")
print("STEPS rise", round(rise, 3), "front v", round(PV1 + 0.84, 2))

# ================================================================== ROOFS
# cornice crown moulding along the massing cornice box front, and its return on the E side (NE view)
gbox(rd, UW, UE + 0.08, CORNICE_N, CORNICE_N + 0.06, Z(CORNICE_TOP) - 0.16, Z(CORNICE_TOP) + 0.02, WHITE, "NETD")
gbox(rf, UE, UE + 0.08, VN - 0.15, CORNICE_N, Z(CORNICE_BOT), Z(CORNICE_TOP), WHITE, "ESNTD")
# capped brick stub at the front-E corner (pitch-30 pano): the front end of the E parapet, to h 8.2
# (E face 4 cm proud of the E skin and its coping, bottom on the slope at the wall line: no coincident faces)
gbox(rf, UE - 0.25, UE + OFF_E + 0.04, VN - 0.60, VN, Z(front_h(UE - 0.25, VN)), Z(8.13), BRICK, "SNEWT")
gbox(rf, UE - 0.28, UE + OFF_E + 0.07, VN - 0.63, VN + 0.03, Z(8.13), Z(8.20), CONC)
# chimneys: corbelled top course and a concrete cap with a flue tile
for nm, u0, u1, v0, v1, top_h in CHIMNEYS:
    zt = Z(top_h)
    gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, zt - 0.38, zt - 0.24, BRICK)
    gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, zt, zt + 0.06, CONC, "SNEWT")
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    gbox(rd, uc - 0.12, uc + 0.12, vc - 0.12, vc + 0.12, zt + 0.06, zt + 0.24, CONC, "SNEWT")
# flat-roof copings (dark metal) on the exposed S edge of the main block and the ell's W..E S edge, gutter on the ell's
# low E edge
for u0, u1 in ((UW, SE_U),):
    gbox(rd, u0, u1, VS - OFF_R - 0.03, VS + 0.08, Z(flat_h(u1, VS)) - 0.10, Z(flat_h(u1, VS)) + 0.04, DARK, "SEWT")
gbox(rd, REAR_E - 0.08, REAR_E + OFF_R + 0.14, REAR_S - OFF_R, RMV, Z(shed_h(REAR_E)) - 0.18,
     Z(shed_h(REAR_E)) - 0.02, DARK, "SNEWT")
gbox(rd, REAR_E - 0.03, REAR_E + OFF_R + 0.03, RMV, VS, Z(DECK_H) - 0.08, Z(DECK_H) + 0.06, DARK, "SNEWT")
gbox(rd, SE_U, UE, VS - OFF_R - 0.03, VS + 0.06, Z(se_h(VS)) - 0.08, Z(se_h(VS)) + 0.06, DARK, "SNEWT")
# roof vents: plumbing stack + a small box on the flat rear roof (Google 3D top-down: small dark items)
gbox(rd, 2.00, 2.10, 4.00, 4.10, Z(flat_h(2.0, 4.0)) - 0.05, Z(flat_h(2.0, 4.0)) + 0.55, METAL, "SNEWT")
gbox(rd, 3.40, 4.00, 5.00, 5.50, Z(flat_h(3.4, 5.0)) - 0.03, Z(flat_h(3.4, 5.0)) + 0.35, CONC, "SNEWT")

# ================================================================== FIRE ESCAPE (black steel on the E wall toward the
# rear; NE views + lidar landing returns u 7.0-7.4, v 2.1-4.4, h 4.8-6.0): a lower landing at the second floor with a
# drop ladder, a stair up (northward) to a top landing at the attic window
UF0, UF1 = UE + OFF_E + 0.03, UE + 0.85
LOW = (2.05, 4.40, Z(4.62))
TOPL = (4.40, 5.65, Z(7.25))
for (v0, v1, zl) in (LOW, TOPL):
    gbox(fe, UF0, UF1, v0, v1, zl - 0.05, zl, METAL)                                   # grating deck
    for v in (v0 + 0.03, v1 - 0.03):                                                   # wall brackets
        bar(fe, (UF0, v, zl - 0.75), (UF1 - 0.03, v, zl - 0.05), 0.025, METAL)
    for (u, v) in ((UF1 - 0.03, v0 + 0.03), (UF1 - 0.03, v1 - 0.03), (UF1 - 0.03, (v0 + v1) / 2)):
        bar(fe, (u, v, zl), (u, v, zl + 0.95), 0.02, METAL)                            # rail posts
    bar(fe, (UF1 - 0.03, v0 + 0.03, zl + 0.95), (UF1 - 0.03, v1 - 0.03, zl + 0.95), 0.022, METAL)
    bar(fe, (UF1 - 0.03, v0 + 0.03, zl + 0.50), (UF1 - 0.03, v1 - 0.03, zl + 0.50), 0.016, METAL)
    for v in (v0 + 0.03, v1 - 0.03):                                                   # end rails
        bar(fe, (UF0 + 0.02, v, zl + 0.95), (UF1 - 0.03, v, zl + 0.95), 0.02, METAL)
        bar(fe, (UF0 + 0.02, v, zl), (UF0 + 0.02, v, zl + 0.95), 0.02, METAL)
# stair from the S end of the lower landing up to the top landing (rising northward over the lower landing)
ST_V0, ST_V1 = 2.45, LOW[1]
n_st = 12
for k in range(n_st):
    v = ST_V0 + (ST_V1 - ST_V0) * (k + 0.5) / n_st
    zt = LOW[2] + (TOPL[2] - LOW[2]) * (k + 1) / (n_st + 1)
    gbox(fe, UF0 + 0.12, UF1 - 0.10, v - 0.08, v + 0.08, zt - 0.03, zt, METAL, "SNTD")
for u in (UF0 + 0.10, UF1 - 0.08):
    bar(fe, (u, ST_V0, LOW[2]), (u, ST_V1, TOPL[2]), 0.03, METAL)                      # stringers
bar(fe, (UF1 - 0.08, ST_V0, LOW[2] + 0.9), (UF1 - 0.08, ST_V1, TOPL[2] + 0.9), 0.018, METAL)   # handrail
# drop ladder under the S end of the lower landing
for u in (UF1 - 0.45, UF1 - 0.10):
    bar(fe, (u, 2.20, Z(2.30)), (u, 2.20, LOW[2]), 0.018, METAL)
for k in range(7):
    z = Z(2.45) + (LOW[2] - Z(2.45)) * k / 7
    bar(fe, (UF1 - 0.45, 2.20, z), (UF1 - 0.10, 2.20, z), 0.012, METAL)

for mb, name, cn, cm in ((por, "F_Porch", "PORCH", 1), (por_d, "F_Porch_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0),
                         (fe, "F_FireEscape", "FIREESCAPE_DETAIL", 0)):
    if mb.f:
        ob = bpy.data.objects.new(name, mb.mesh(name))
        coll(cn).objects.link(ob)
        if not cm:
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
tris, total, mats = {}, 0, set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        mats |= {s.material.name for s in o.material_slots if s.material}
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), sorted(mats))
assert len(mats) <= 8, mats
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
