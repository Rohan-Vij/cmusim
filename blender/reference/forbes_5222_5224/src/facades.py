# 5222-5224 Forbes Avenue (CMU-owned brick twin house, 1928; OSM way/544174046): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_5222_5224.blend \
#       --python blender/reference/forbes_5222_5224/src/facades.py
# 1. re-execs massing.py (rebuilds FORBES_5222_5224_MASSING; no verify / save) and recolours the NW porch pier (tan
#    stone column), 2. rebuilds every other child collection of FORBES_5222_5224 (FACADE_E / W / S / N, DORMER,
#    PORCH, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Each wall gets a brick skin 0.06 m proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, pano QoQoPqR4WdwwGQJJHDn2sA (Forbes Ave in front, G u 30.0 / v 7.7), headings 225-252, the
#     front head-on. Pixel readings mapped to the front planes by src/svcal.py (camera fitted on the porch-roof
#     corners and the downspouts, ~0.2 m across); heights from the porch-roof fascia (lidar h 4.08 / 3.78), +-0.3 m.
#     The plaque by the SE door reads "5224": the SE half (v 0..5) is 5224, the NW half (v 5..10) is 5222.
#   Street View Nov 2024, panos dQ2kcGL1LMLBBEkcj2fh7w (5231 Forbes) and xipf1E32ESanrgB-YpQuIA (5230 Forbes), from
#     the SE: the SE gable with its chimney, the 5224 half of the porch ENCLOSED in brick under the porch roof (side
#     window, white door with limestone quoins, wide 3-part window), the 5222 half an open porch with tan square
#     columns and a black iron rail, CMU-block stair walls, a white basement door under the enclosure.
#   Google Maps 3D: the rear and the NW gable are hidden by trees (rear openings ASSUMED, marked below).
# Frames (massing.py): G = house grid, +u ENE toward Forbes Ave (the front), +v NNW; h = Z - 20.61.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_5222_5224", "FORBES_5222_5224"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, dem_at = MS["G"], MS["Z"], MS["dem_at"]
roof_r, roof_f, dorm, porch = MS["roof_r"], MS["roof_f"], MS["dorm"], MS["porch"]
RIDGE_U, RIDGE_H, T_ROOF = MS["RIDGE_U"], MS["RIDGE_H"], MS["T_ROOF"]
EAVE_R, EAVE_F, RAKE_SE, RAKE_NW = MS["EAVE_R"], MS["EAVE_F"], MS["RAKE_SE"], MS["RAKE_NW"]
WSE, WNW, WR, WF = MS["WALL_SE"], MS["WALL_NW"], MS["WALL_R"], MS["WALL_F"]          # -0.03 / 9.99 / 1.25 / 12.90
DV0, DV1, D_EAVE, D_FACE = MS["DORM_V0"], MS["DORM_V1"], MS["DORM_EAVE"], MS["DORM_FACE"]
PU1, PV0, PV1, PT = MS["PORCH_U1"], MS["PORCH_V0"], MS["PORCH_V1"], MS["PORCH_T"]
P_KU, P_KH, P_WH = MS["PORCH_KINK_U"], MS["PORCH_KINK_H"], MS["PORCH_WALL_H"]
P_FLOOR, P_DECK_U1, PIER_U0 = MS["PORCH_FLOOR"], MS["PORCH_DECK_U1"], MS["PIER_U0"]  # 0.70 / 16.00 / 15.55
CHIMNEYS = MS["CHIMNEYS"]
Z_BASE = Z(MS["hb"])

BRICK, SHINGLE, WHITE, SIDING, CONC = "MAT_BrickRed", "MAT_RoofShingle", "MAT_TrimWhite", "MAT_SidingWhite", "MAT_Concrete"
GLASS, METAL, STONE = "MAT_GlassDark", "MAT_MetalDark", "MAT_CastStone"

OFF, GW = 0.06, 0.01           # brick skin / glass plane (w, m outward of the massing wall)

# ------------------------------------------------------------------ levels (h; svcal.py readings, +-0.3 m)
FL1 = 1.01                     # first floor = door sills (head-on: sill ~0.4 above the porch-floor band)
W1 = (1.85, 3.40)              # first-floor windows (5224 triple window, 5222 porch windows)
W2 = (5.30, 6.75)              # second-floor windows: sills just over the porch roof (h 5.20 at the wall), heads
#                                0.45 under the eave soffit (7.20)
WA = (7.95, 8.75)              # attic windows in the gables (ASSUMED except the SE one, seen from 5231 Forbes)
WD = (7.60, 8.75)              # rear dormer windows (ASSUMED)
BAND = (0.50, 0.70)            # limestone band at the porch floor edge / under the enclosure walls
LAND1, LAND2 = 0.35, 0.86      # 5224 stair landing, door landing (head-on: below / one step under the door sill)
WALK = -0.40                   # level concrete front walk (review defect 1: Street View QoQoPqR4WdwwGQJJHDn2sA hdg 243
#                                + 5231 Forbes show ~5-6 risers onto a level walk; lidar low returns h -0.23..-0.35 at
#                                u 16.5-17.5). The 1 m DEM smooths the terrace + lawn bank into one slope.
WALK_U, WALK_V = (16.06, 19.00), (-0.60, 6.60)
AREA = -1.35                   # basement-door areaway floor (ASSUMED: door under the 0.50 band, steps up to the walk)
AREA_U, AREA_V = (16.06, 17.58), (0.10, 0.85)
U_ENC = 15.98                  # 5224 porch enclosure front (solid); its skin at 16.04
V_ENC = 5.18                   # enclosure NW side (solid); skin at 5.24. The massing mid pier (4.76..5.20) is its corner


def gz(u, v):
    return dem_at(*G(u, v)) - MS["H0"]


def under(u):
    """porch-roof underside h at u (massing profile: wall 5.20 -> kink 13.40 4.80 -> porch plane)"""
    if u <= P_KU:
        t = (u - (WF - 0.02)) / (P_KU - (WF - 0.02))
        return (P_WH - PT) + ((P_KH - PT) - (P_WH - PT)) * max(0.0, t)
    return porch(u) - PT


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


# ------------------------------------------------------------------ materials (8 in all = pack budget; 5 from massing)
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
mat(METAL, (0.07, 0.07, 0.08), 0.55, 0.6)               # shared: black iron rails, handrails
mat(STONE, (0.80, 0.77, 0.69), 0.85)                    # shared: limestone quoins, sills, band, tan porch columns, caps
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, WHITE, SIDING, CONC))       # massing.py

# NW porch pier: a tan square column (head-on, heading 252), not brick
pm = bpy.data.objects["M_PorchPier_NW"].data
pm.materials[0] = bpy.data.materials[STONE]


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

    def __init__(s, name, a, b, off=OFF):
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
        top_fn = lambda s: zt                                               # noqa: E731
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
def frame(W, a, b, za, zh, fw=0.06, d0=GW, dep=0.05, rail=None, splits=(), m=WHITE):
    """white sash frame (Street View: white frames everywhere), optional meeting rail and vertical mullions (fractions)"""
    d1 = d0 + dep
    W.db.box(a, b, d0, d1, zh - fw, zh, m, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, m, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, m, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, m, "FL")
    if rail:
        W.db.box(a + fw, b - fw, d0, d1 + 0.02, rail - 0.03, rail + 0.03, m, "FTD")
    for f in splits:
        x = a + (b - a) * f
        W.db.box(x - 0.045, x + 0.045, d0, d1 + 0.01, za + fw, zh - fw, m, "FLR")


def window(W, sc, width, za, zh, rail=True, splits=(), lintel=True, sill=True):
    """1-over-1 sash in a brick reveal: glass at GW, white frame, limestone sill, brick soldier-course lintel"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh, "stepped") if sill else (a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    frame(W, a, b, za, zh, rail=(za + zh) / 2 + 0.04 if rail else None, splits=splits)
    if sill:
        W.mb.box(a - 0.05, b + 0.05, GW, W.off + 0.05, za - 0.07, za, STONE, "FTDLR")
    if lintel:
        W.mb.box(a - 0.06, b + 0.06, W.off, W.off + 0.015, zh, zh + 0.22, BRICK, "FTDLR")


def door(W, sc, za, zh, width=0.92, m=WHITE):
    """white door behind a white storm door with a big glass panel (both front doors, head-on); threshold"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh, "stepped"))
    W.mb.rect_w(a, b, za, zh, 0.02, 1, m)                                          # door leaf
    W.db.rect_w(a + 0.13, b - 0.13, za + 0.95, zh - 0.20, 0.07, 1, GLASS)          # storm-door glass
    frame(W, a, b, za, zh, fw=0.10, d0=0.02, dep=0.07)                              # storm-door frame
    W.db.box(a + 0.10, b - 0.10, 0.02, 0.09, za + 0.85, za + 0.95, WHITE, "FTD")   # storm-door push bar / rail
    W.db.box(b - 0.20, b - 0.15, 0.09, 0.13, za + 0.98, za + 1.10, METAL, "FTDLR")   # handle
    W.mb.box(a - 0.04, b + 0.04, 0.0, W.off + 0.05, za - 0.05, za, STONE, "FTLR")    # stone threshold


def downspout(W, sc, z0, z1, m=WHITE, w=None):
    w = W.off if w is None else w
    W.db.box(sc - 0.045, sc + 0.045, w + 0.02, w + 0.11, z0, z1, m, "FTLR")


SIGNS = []


def sign(W, s0, s1, z0, z1, text, m=STONE, w=None):
    """flat plaque panel SIGN_<n> (≤ 48 tris) on wall W with custom property text"""
    w = W.off if w is None else w
    SIGNS.append((W, s0, s1, z0, z1, w, text, m))


# ================================================================== FRONT (Forbes Ave, outward +u, u 12.90)
# s = v - WSE. Second floor: four windows, paired at the party wall and mirror-symmetric about it (svcal.py: centres
# 0.70 / 4.00 / 5.61 / 8.77 raw, symmetrised about v 4.98 to 0.94 / 4.18 / 5.78 / 9.02, widths 0.87-1.09 -> 0.90).
# First floor of 5222 (the open NW porch): its door at the top of stair B (raw v 4.87-6.04; moved NW of the enclosure
# corner) and two windows (raw 7.19-8.15, 8.43-9.38). The 5224 first floor is inside the porch enclosure (not modelled).
V2 = (0.94, 4.18, 5.78, 9.02)


def facade_front():
    w = Wall("Front", (WF, WSE), (WF, WNW))
    S = lambda v: v - WSE                                                  # noqa: E731
    for vc in V2:
        window(w, S(vc), 0.90, Z(W2[0]), Z(W2[1]))
    for vc in (7.67, 8.90):
        window(w, S(vc), 0.95, Z(W1[0]), Z(W1[1]))
    door(w, S(5.75), Z(FL1), Z(3.10))
    # 5222's stone step from the porch floor up to the door sill
    w.mb.box(S(5.22), S(6.28), 0.0, 0.40, Z(P_FLOOR), Z(FL1) - 0.05, STONE, "FTLR")
    # skin from the porch floor to the eave soffit (the SE part below the porch roof is inside the enclosure)
    zt = Z(roof_f(WF + OFF) - T_ROOF) - 0.005
    skin(w, -OFF, w.L + OFF, Z(P_FLOOR), zt, BRICK)
    # downspouts from the eave gutter down to the porch roof at both corners (head-on)
    for v in (-0.20, 10.16):
        z0 = Z(porch(WF + OFF + 0.07) if WF + OFF + 0.07 > P_KU else P_WH - (P_WH - P_KH) * (OFF + 0.07 + 0.02) / 0.52)
        w.db.box(S(v) - 0.045, S(v) + 0.045, OFF + 0.02, OFF + 0.11, z0 - 0.02, Z(roof_f(EAVE_F)) - 0.10, WHITE, "FTLR")
    emit(w, "E")


# ================================================================== SE gable (outward -v, v -0.03; faces 5228 Forbes)
def gable_top(u):
    return min(roof_r(u), roof_f(u)) - T_ROOF - 0.01


def facade_gable(tag, a, b, S, U, side, windows):
    w = Wall(tag, a, b)
    top_fn = lambda s: Z(gable_top(U(s)))                                  # noqa: E731
    for (u, wd, zz) in windows:
        window(w, S(u), wd, Z(zz[0]), Z(zz[1]))
    skin(w, -OFF, w.L + OFF, Z_BASE, top_fn, BRICK, breaks=(S(RIDGE_U),))
    emit(w, side)
    return w


# SE (5224): from 5231 Forbes the gable shows a small attic window under the ridge and second-floor windows; the first
# floor is hidden by 5228's porch (ASSUMED: two windows a floor, at the rear and front rooms)
facade_gable("SE", (WR, WSE), (WF, WSE), lambda u: u - WR, lambda s: s + WR, "S",
             [(3.30, 0.85, W1), (9.20, 0.85, W1), (3.30, 0.85, (5.20, 6.55)), (9.20, 0.85, (5.20, 6.55)),
              (RIDGE_U, 0.70, WA)])
# NW (5222): faces 5220 across a 2.5 m gap, never seen clearly (ASSUMED: the mirror of the SE gable)
facade_gable("NW", (WF, WNW), (WR, WNW), lambda u: WF - u, lambda s: WF - s, "N",
             [(3.30, 0.85, W1), (9.20, 0.85, W1), (3.30, 0.85, (5.20, 6.55)), (9.20, 0.85, (5.20, 6.55)),
              (RIDGE_U, 0.70, WA)])


# ================================================================== REAR (outward -u, u 1.25; hidden by the rear-yard
# trees in Google 3D: ASSUMED a door + a window per unit on the first floor and two windows per unit upstairs, mirror-
# symmetric about the party wall; first floor at the rear grade, ~1.1)
def facade_rear():
    w = Wall("Rear", (WR, WNW), (WR, WSE))
    S = lambda v: WNW - v                                                  # noqa: E731
    for vc in (1.40, 8.56):
        window(w, S(vc), 0.90, Z(W1[0]), Z(3.35))
    for vc in (3.55, 6.41):
        zs = max(FL1, gz(WR - 0.5, vc) + 0.12)
        door(w, S(vc), Z(zs), Z(zs + 2.05), width=0.90)
        w.mb.box(S(vc) - 0.65, S(vc) + 0.65, OFF, 1.05, Z(gz(WR - 0.8, vc)) - 0.25, Z(zs) - 0.05, CONC, "FTLR")  # stoop
    for vc in (1.40, 3.60, 6.36, 8.56):
        window(w, S(vc), 0.85, Z(5.20), Z(6.55))
    zt = Z(roof_r(WR - OFF) - T_ROOF) - 0.005
    skin(w, -OFF, w.L + OFF, Z_BASE, zt, BRICK)
    for sd in (0.15, w.L - 0.15):                    # corner downspouts (elbow to the gutter in the ROOFS section)
        downspout(w, sd, Z(gz(WR - 0.2, WNW - sd)) - 0.1, zt - 0.02)
    emit(w, "W")


facade_front()
facade_rear()


# ================================================================== rear shed DORMER face (outward -u, u 1.30; ASSUMED
# two sash windows per unit; light siding as in Google 3D)
def facade_dormer():
    w = Wall("Dormer", (D_FACE, DV1), (D_FACE, DV0), off=0.03)
    S = lambda v: DV1 - v                                                  # noqa: E731
    for vc in (3.20, 4.20, 5.70, 6.60):
        window(w, S(vc), 0.72, Z(WD[0]), Z(WD[1]), lintel=False, sill=False)
        w.db.box(S(vc) - 0.46, S(vc) + 0.46, 0.03, 0.06, Z(WD[0]) - 0.10, Z(WD[0]), WHITE, "FTDLR")     # flat trim sill
    z0 = Z(roof_r(D_FACE + 0.03)) - 0.02
    skin(w, 0.0, w.L, z0, Z(dorm(D_EAVE) - 0.18) - 0.005, SIDING)
    for s in (0.0, w.L):                                                   # white corner boards
        w.db.box(s - 0.06, s + 0.06, 0.03, 0.06, z0, Z(dorm(D_EAVE) - 0.18), WHITE, "FTLR")
    emit(w, "DORMER")


facade_dormer()


# ================================================================== world-space builders (grid G)
def W3(p):
    x, y = G(p[0], p[1])
    return Vector((x, y, p[2]))


def NRM(d):
    return tuple(W3(d) - W3((0, 0, 0)))


def fxyz(mb, P, N, m):
    mb.face_xyz([W3(p) for p in P], NRM(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom (z in world Z)"""
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    if "S" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], (0, -1, 0), m)
    if "N" in sides: fxyz(mb, [(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], (0, 1, 0), m)
    if "E" in sides: fxyz(mb, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], (1, 0, 0), m)
    if "W" in sides: fxyz(mb, [(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)], (-1, 0, 0), m)
    if "T" in sides: fxyz(mb, [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], (0, 0, 1), m)
    if "D" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)], (0, 0, -1), m)


def vprism(mb, v0, v1, uz, m, caps=True, skip=()):
    """closed prism along v from v0 to v1 with the (u, z) section uz (convex, any winding); `skip` = edge indices"""
    cu = sum(p[0] for p in uz) / len(uz)
    cz = sum(p[1] for p in uz) / len(uz)
    if caps:
        fxyz(mb, [(u, v0, z) for u, z in uz], (0, -1, 0), m)
        fxyz(mb, [(u, v1, z) for u, z in uz], (0, 1, 0), m)
    for i, ((u0, z0), (u1, z1)) in enumerate(zip(uz, uz[1:] + uz[:1])):
        if i in skip:
            continue
        n = (z1 - z0, 0, -(u1 - u0))
        if n[0] * ((u0 + u1) / 2 - cu) + n[2] * ((z0 + z1) / 2 - cz) < 0:
            n = (-n[0], 0, -n[2])
        fxyz(mb, [(u0, v0, z0), (u1, v0, z1), (u1, v1, z1), (u0, v1, z0)], n, m)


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


por, por_d, rf, rd = MB(), MB(), MB(), MB()         # porch, porch detail, roofs, roof detail

# ================================================================== 5224 PORCH ENCLOSURE (brick, under the porch roof;
# head-on + the SE views): solid u 12.90..15.98, v -0.03..5.18, from the porch floor up to the porch-roof underside;
# brick skins on its front (u 16.04), SE side (v -0.09, flush with the gable skin) and NW side (v 5.24)
UZ_ENC = [(WF, Z(P_FLOOR)), (U_ENC, Z(P_FLOOR)), (U_ENC, Z(under(U_ENC)) + 0.01), (P_KU, Z(under(P_KU)) + 0.01),
          (WF, Z(under(WF)) + 0.01)]
vprism(por, WSE, V_ENC, UZ_ENC, BRICK, skip=(0,))


def enc_front():
    """front (outward +u): the wide 3-part window (raw v 0.56-2.85: narrow sash | picture | narrow sash), the 5224 door
    (raw 3.41-4.46) in a limestone quoined surround (raw 3.17-4.70) with a stone head, the '5224' plaque under the
    window's NW end"""
    w = Wall("Encl_Front", (U_ENC, WSE), (U_ENC, V_ENC))
    S = lambda v: v - WSE                                                  # noqa: E731
    a, b = S(0.56), S(2.85)
    za, zh = Z(W1[0]), Z(W1[1])
    w.holes.append((a, b, za, zh, "stepped"))
    w.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    frame(w, a, b, za, zh, splits=(0.27, 0.74))
    for f0, f1 in ((0.0, 0.27), (0.74, 1.0)):                              # meeting rails in the side sashes
        x0, x1 = a + (b - a) * f0 + 0.05, a + (b - a) * f1 - 0.05
        w.db.box(x0, x1, GW, GW + 0.07, (za + zh) / 2 + 0.02, (za + zh) / 2 + 0.08, WHITE, "FTD")
    w.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.05, za - 0.08, za, STONE, "FTDLR")            # limestone sill
    w.mb.box(a - 0.06, b + 0.06, OFF, OFF + 0.015, zh, zh + 0.22, BRICK, "FTDLR")         # soldier course
    # door + quoins (alternating long / short limestone blocks both sides) + stone head
    dc = 3.93
    door(w, S(dc), Z(FL1), Z(3.10), width=0.95)
    zq = Z(FL1)
    k = 0
    while zq < Z(3.10) - 0.05:
        z1 = min(zq + 0.26, Z(3.10))
        lw = 0.26 if k % 2 == 0 else 0.16
        for x0, x1 in ((S(dc) - 0.475 - lw, S(dc) - 0.475), (S(dc) + 0.475, S(dc) + 0.475 + lw)):
            w.mb.box(x0, x1, OFF, OFF + 0.03, zq + 0.005, z1 - 0.005, STONE, "FTDLR")
        zq = z1
        k += 1
    w.mb.box(S(dc) - 0.76, S(dc) + 0.76, OFF, OFF + 0.04, Z(3.10) - 0.01, Z(3.40), STONE, "FTDLR")    # soffit 10 mm under
    #                                                                  the brick opening top (review defect 2: z-fight)
    sign(w, S(2.28), S(2.72), Z(1.58), Z(1.76), "5224")
    skin(w, -OFF, w.L + OFF, Z(P_FLOOR), Z(under(U_ENC + OFF)) - 0.005, BRICK)
    # white downspout from the porch gutter down the SE corner to the lawn (5230 Forbes view)
    w.db.box(-OFF - 0.12, -OFF - 0.03, OFF, OFF + 0.09, Z(gz(16.1, -0.2)) - 0.1, Z(porch(PU1)) - 0.16, WHITE, "FTLR")
    emit(w, "E")


def enc_se():
    """SE side (outward -v): one window toward the front (5230 Forbes view)"""
    w = Wall("Encl_SE", (WF, WSE), (U_ENC, WSE))
    S = lambda u: u - WF                                                   # noqa: E731
    window(w, S(14.45), 0.80, Z(W1[0]), Z(3.30))
    skin(w, OFF, w.L + OFF, Z(P_FLOOR), lambda s: Z(under(s + WF)) - 0.005, BRICK, breaks=(S(P_KU),))
    emit(w, "S")


def enc_nw():
    """NW side (outward +v, onto 5222's porch): plain brick (not seen)"""
    w = Wall("Encl_NW", (U_ENC, V_ENC), (WF, V_ENC))
    S = lambda u: U_ENC - u                                                # noqa: E731
    skin(w, -OFF, w.L - OFF, Z(P_FLOOR), lambda s: Z(under(U_ENC - s)) - 0.005, BRICK, breaks=(S(P_KU),))
    emit(w, "N")


enc_front()
enc_se()
enc_nw()


# ================================================================== PORCH BASE (the massing deck block, u 12.88..16.00):
# limestone band at the floor edge, brick below it, the massing's concrete (CMU block in Street View) below that; the
# white basement door under the 5224 enclosure (head-on: left of stair A)
def base_front():
    w = Wall("Base_Front", (P_DECK_U1, WSE), (P_DECK_U1, WNW), off=0.04)
    S = lambda v: v - WSE                                                  # noqa: E731
    zd0, zdh = Z(AREA), Z(AREA) + 1.83                                    # areaway floor .. under the 0.50 band
    w.holes.append((S(0.20), S(0.82), zd0, zdh, "stepped"))
    w.mb.rect_w(S(0.20), S(0.82), zd0, zdh, 0.01, 1, WHITE)
    frame(w, S(0.20), S(0.82), zd0, zdh, fw=0.07, d0=0.01, dep=0.03)
    w.db.box(S(0.72), S(0.76), 0.04, 0.08, zd0 + 0.95, zd0 + 1.07, METAL, "FTDLR")
    skin(w, -0.08, w.L + 0.08, Z(-0.05), Z(BAND[0]), BRICK)
    zb = Z(min(gz(16.05, v) for v in [WSE + 0.5 * i for i in range(21)])) - 0.10   # down to the lowest DEM in front
    skin(w, -0.08, w.L + 0.08, min(zd0 - 0.30, zb), Z(-0.05), CONC, w_out=0.02)
    w.mb.box(-0.10, w.L + 0.10, 0.04, 0.07, Z(BAND[0]), Z(BAND[1]), STONE, "FTDLR")
    emit(w, "E")


def base_side(tag, a, b, S, side, s0, s1):
    w = Wall(tag, a, b, off=0.06)
    skin(w, s0, s1, Z(-0.05), Z(BAND[0]), BRICK)
    w.mb.box(s0, s1 + 0.01, 0.06, 0.09, Z(BAND[0]), Z(BAND[1]), STONE, "FTDLR")
    emit(w, side)


base_front()
base_side("Base_SE", (WF, WSE), (P_DECK_U1, WSE), None, "S", OFF, P_DECK_U1 - WF + 0.07)
base_side("Base_NW", (P_DECK_U1, WNW), (WF, WNW), None, "N", -0.07, P_DECK_U1 - WF - OFF)

# ================================================================== 5222 OPEN PORCH: tan square columns (the massing
# NW pier, recoloured, and a middle column at raw v 6.84-7.24), black iron rail along the front and the NW side
VC_MID = (6.84, 7.24)
zc_top = Z(under(PIER_U0)) + 0.02
gbox(por, PIER_U0, P_DECK_U1, VC_MID[0], VC_MID[1], Z(P_FLOOR) - 0.02, zc_top, STONE, "SNEWT")
for (v0, v1) in (VC_MID, (9.54, 9.99)):                                   # column caps under the porch beam
    zt = Z(under(P_DECK_U1 + 0.04)) - 0.005
    gbox(por_d, PIER_U0 - 0.04, P_DECK_U1 + 0.04, v0 - 0.04, v1 + 0.04, zt - 0.14, zt, STONE, "SNEWD")
    gbox(por_d, PIER_U0 - 0.03, P_DECK_U1 + 0.03, v0 - 0.03, v1 + 0.03, Z(P_FLOOR), Z(P_FLOOR) + 0.20, STONE, "SNEWT")


def iron_rail(mb, p0, p1, z0, h=0.90, sp=0.12):
    """black iron rail: top + bottom rail and square balusters"""
    (ua, va), (ub, vb) = p0, p1
    L = math.hypot(ub - ua, vb - va)
    n = max(int(L / sp), 1)
    bar(mb, (ua, va, z0 + 0.08), (ub, vb, z0 + 0.08), 0.02, METAL)
    bar(mb, (ua, va, z0 + h), (ub, vb, z0 + h), 0.025, METAL)
    for k in range(n + 1):
        f = k / n
        u, v = ua + (ub - ua) * f, va + (vb - va) * f
        bar(mb, (u, v, z0 + 0.08), (u, v, z0 + h), 0.011 if 0 < k < n else 0.02, METAL)


zf = Z(P_FLOOR)
UR = 15.78                                                                 # rail line, behind the column faces
iron_rail(por_d, (UR, 6.38), (UR, VC_MID[0]), zf)
iron_rail(por_d, (UR, VC_MID[1]), (UR, 9.54), zf)
iron_rail(por_d, (WF + OFF + 0.05, 9.80), (PIER_U0, 9.80), zf)


# ================================================================== STAIRS (head-on): concrete treads between CMU-block
# walls. Stair A (v 1.00-2.60) climbs toward the house to a landing at 0.35 in front of the 3-part window, two steps rise
# NW along the enclosure to the 5224 door landing (0.86, iron guard on its front). Stair B (v 5.25-6.35) climbs straight
# to 5222's porch floor (0.70). Iron handrails on both sides. Foot of each stair: where the treads meet the DEM lawn.
def stair_run(u_top, v0, v1, z_top, n, label, rails=(True, True)):
    """n equal risers from z_top (h) down toward +u from u_top onto the front walk (WALK); returns the foot u"""
    rise, run = (z_top - WALK) / n, 0.28
    u, tops = u_top, []
    for k in range(1, n):
        zt = z_top - rise * k
        gbox(por, u, u + run, v0, v1, Z(WALK) - 0.05, Z(zt), CONC, "SNEWT")
        tops.append((u, zt))
        u += run
    print(label, "risers", n, "rise", round(rise, 3), "foot u", round(u, 2), "walk", WALK)
    if tops:
        for i, vv in enumerate((v0 + 0.06, v1 - 0.06)):
            if not rails[i]:
                continue
            (ua, za), (ub, zb) = (u_top - 0.05, z_top), (tops[-1][0] + run * 0.5, tops[-1][1])
            bar(por_d, (ua, vv, Z(za) + 0.90), (ub, vv, Z(zb) + 0.90), 0.022, METAL)
            for (uu, zz) in ((ua, za), ((ua + ub) / 2, (za + zb) / 2 - 0.09), (ub, zb)):
                bar(por_d, (uu, vv, Z(zz)), (uu, vv, Z(zz) + 0.90), 0.018, METAL)
    return u


def cheek(v0, v1, u_top, u_foot, z_top, z_foot):
    """CMU-block stair wall with a sloped top from the landing down to the foot"""
    g = Z(WALK) - 0.05
    fxyz_p = [(u_top, Z(z_top) + 0.12), (u_foot, Z(z_foot) + 0.25), (u_foot, g), (u_top, g)]
    # prism along v (closed)
    vprism(por, v0, v1, fxyz_p, CONC)


UA1, UL2 = 17.10, 17.25
# stair A + landing 1 + the side steps + the door landing; CMU mass below them
VA = (1.00, 2.60)
gbox(por, P_DECK_U1 + 0.04, UA1, VA[0], VA[1], Z(WALK) - 0.05, Z(LAND1), CONC, "SNEWT")
for i, (v0, v1) in enumerate(((2.60, 2.90), (2.90, 3.20))):
    gbox(por, P_DECK_U1 + 0.04, UA1, v0, v1, Z(WALK) - 0.05, Z(LAND1 + (LAND2 - LAND1) * (i + 1) / 3), CONC, "SNEWT")
gbox(por, P_DECK_U1 + 0.04, UL2, 3.20, 5.05, Z(WALK) - 0.05, Z(LAND2), CONC, "SNEWT")
footA = stair_run(UA1, VA[0], VA[1], LAND1, 4, "STAIR_A")
cheek(0.85, VA[0], P_DECK_U1 + 0.04, footA, LAND1, WALK)
iron_rail(por_d, (UL2 - 0.06, 3.22), (UL2 - 0.06, 5.00), Z(LAND2))       # door-landing guard (head-on)
# stair B with CMU cheeks
VB = (5.25, 6.35)
footB = stair_run(P_DECK_U1 + 0.04, VB[0], VB[1], P_FLOOR, 6, "STAIR_B")
cheek(5.05, VB[0], P_DECK_U1 + 0.04, footB, LAND2 - 0.10, WALK)
cheek(VB[1], VB[1] + 0.20, P_DECK_U1 + 0.04, footB, P_FLOOR, WALK)

# front walk (review defect 1): a level concrete terrace slab at WALK under the stair feet, its outer faces down to
# 0.1 m under the lowest DEM (the lawn bank in front of it is a landscape job). The basement-door areaway is a notch in
# it (AREA_U x AREA_V) with 5 steps up toward the walk (the top riser is the next slab's W face).
zw, zwb = Z(WALK), Z(min(gz(u, v) for u in (16.0, 17.0, 18.0, 19.0) for v in (-0.6, 1.0, 3.0, 5.0, 6.6))) - 0.10
(wu0, wu1), (wv0, wv1), (au0, au1), (av0, av1) = WALK_U, WALK_V, AREA_U, AREA_V
gbox(por, wu0, wu1, wv0, av0, zwb, zw, CONC, "SEWT")                       # SE strip (beside the areaway)
gbox(por, au1, wu1, av0, av1, zwb, zw, CONC, "EWT")                        # in front of the areaway steps
gbox(por, wu0, wu1, av1, wv1, zwb, zw, CONC, "NEWT")                       # under stair A / landings / stair B
gbox(por, wu0, au1, av0, av0 + 1e-3, Z(AREA), zw, CONC, "N")               # areaway SE wall (faces +v)
gbox(por, wu0, au1, av1 - 1e-3, av1, Z(AREA), zw, CONC, "S")               # areaway NW wall (faces -v)
gbox(por, au0, au0 + 0.64, av0, av1, Z(AREA) - 0.25, Z(AREA), CONC, "T")  # areaway floor in front of the door
n_ar, run_ar = 5, (au1 - (au0 + 0.64)) / 4
for i in range(1, n_ar):                                                   # steps climbing away from the house
    u0 = au0 + 0.64 + run_ar * (i - 1)
    gbox(por, u0, u0 + run_ar, av0, av1, Z(AREA) - 0.25, Z(AREA + (WALK - AREA) * i / n_ar), CONC, "WT")

# ================================================================== ROOFS: gutters, downspouts, chimney caps, vents
GT = 0.12
zE = Z(roof_f(EAVE_F))
gbox(rd, EAVE_F, EAVE_F + GT, RAKE_SE, RAKE_NW, zE - 0.19, zE - 0.04, WHITE, "SNEWD")       # front K-gutter
zR = Z(roof_r(EAVE_R))
gbox(rd, EAVE_R - GT, EAVE_R, RAKE_SE, RAKE_NW, zR - 0.19, zR - 0.04, WHITE, "SNEWD")       # rear K-gutter
zP = Z(porch(PU1))
gbox(rd, PU1, PU1 + GT, PV0, PV1, zP - 0.32, zP - 0.15, WHITE, "SNEWD")                   # porch-roof gutter
# porch-roof downspout at the NW corner down the column to the porch floor, then to the lawn (head-on: white pipe)
gbox(rd, PU1 + 0.02, PU1 + 0.10, 10.20, 10.28, Z(gz(16.2, 10.2)) - 0.1, zP - 0.30, WHITE, "SNEWT")
# rear downspout elbows: from the rear gutter back under the soffit to the wall-mounted downspouts
for vd in (WNW - 0.15, WSE + 0.15):
    ze = Z(roof_r(EAVE_R)) - 0.17
    bar(rd, (EAVE_R - 0.06, vd, ze), (WR - OFF - 0.065, vd, ze - 0.25), 0.04, WHITE)
# chimneys: corbelled top course and a limestone cap with a clay flue
for nm, u0, u1, v0, v1, top_h in CHIMNEYS:
    zt = Z(top_h)
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, zt - 0.32, zt - 0.20, BRICK)
    gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, zt, zt + 0.06, STONE, "SNEWT")
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    gbox(rd, uc - 0.11, uc + 0.11, vc - 0.11, vc + 0.11, zt + 0.06, zt + 0.26, BRICK, "SNEWT")
# plumbing vents on the rear slope beside the dormer (ASSUMED, one per unit)
for v in (1.6, 8.4):
    u = 4.0
    gbox(rd, u - 0.05, u + 0.05, v - 0.05, v + 0.05, Z(roof_r(u)) - 0.05, Z(roof_r(u)) + 0.40, METAL, "SNEWT")

for mb, name, cn, cm in ((por, "F_Porch", "PORCH", 1), (por_d, "F_Porch_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
    if mb.f:
        ob = bpy.data.objects.new(name, mb.mesh(name))
        coll(cn).objects.link(ob)
        if not cm:
            ob["cm_collide"] = 0

# ================================================================== signs
for i, (W, s0, s1, z0, z1, w, text, m) in enumerate(SIGNS, 1):
    sg = MB()
    sg.box(s0, s1, w, w + 0.015, z0, z1, m, "FBTDLR")
    name = f"SIGN_{i}"
    ob = bpy.data.objects.new(name, sg.mesh(name))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = W.M
    ob["text"] = text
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
r.pop("model_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
