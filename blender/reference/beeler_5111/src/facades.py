# 5111 Beeler St (OSM way/544174442) facades + roofs for CMU Sim. CMU-owned house (1951, brick). Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/beeler_5111.blend \
#       --python blender/reference/beeler_5111/src/facades.py
# 1. re-execs massing.py (rebuilds BEELER_5111_MASSING; no verify / save), 2. rebuilds every other child collection of
# BEELER_5111 (facades, roofs, entrance, detail, sign), 3. box UVs, 4. lidar check, save.
# Every brick wall gets a skin OFF proud of its massing face with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (Street View Nov 2024, reference only, nothing saved or traced; NOTES.md "Facades"):
#   A. pano at u 3.9, v -20.4 (16.6 m in front of the bay face), heading 325, pitch +9, 40 deg vfov. A pinhole model
#      (f 955 px, eye Z 21.65) puts the soffit at y 183 (seen 182) and the drive at y 570-578, so heights were read
#      through it: garage door 20.33-22.18 (2.45 m wide), white 4-section door in a tan concrete-block base that runs
#      across the bay up to the door head; a dark steel lintel; a black lantern over the door (Z 22.7); bay main window
#      a white twin slider 1.80 x 1.29 m (23.26-24.55), stone sill; bay upper window 0.80 x 1.25 m (25.87-27.12)
#      right under the gable; salmon lap siding in the gable with red-painted rakes; white downspout on the bay's NE
#      corner; a floodlight on the NE corner under the eave. All bay openings centred u ~2.05-2.10.
#      Front wall SW of the bay: an upper window u -1.23..-0.37; the main-floor window's NE edge at u -0.37, head 24.52.
#   B. pano at u -6.3, v -23.2, heading 341-347: the front door u -4.05 (0.9 m leaf, white storm door over a red door,
#      red-painted casing, cream cast-stone quoins on both sides), a black iron railing round a stoop at the door
#      (scrolled panel), dark "5111" numerals on the brick left of the door (Z ~23.9); upper windows u -4.57 (small,
#      0.6 m) and u -2.90 (0.8 m). Door 2.0 m tall to the casing head (101 px/m): sill 22.45 = main floor.
#   C. pano at u -14, v -21, heading 5: the front-half SW wall with one main-floor window near its rear end and a white
#      downspout on the front corner; the front's picture window u -2.45..-0.37 (centre light + two sidelights);
#      the tall straight chimney; hip roof all round the SW part.
#   Not seen: the NE side above the drive (trees) and the rear; their windows follow the massing lane's 3D obliques
#   (two per floor on the NE wall, two upper windows + lower windows / back door at the rear).
# Frames: G = building grid (massing.py): u along Beeler St (+NE), v away from the street (+NW), TH = 30.5 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "beeler_5111", "BEELER_5111"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MU0, MU1, MV0, MV1 = MS["MAIN"]                      # -3.70 / 4.01 / -3.47 / 4.17
WU0, WU1, WV0, WV1 = MS["WING"]                      # -5.78 / -3.50 / -3.47 / 0.48
BU0, BU1, BV0, BV1 = MS["BAY"]                       # 0.30 / 4.01 / -3.84 / -3.30
Z_BASE, Z_EAVE, FASCIA = MS["Z_BASE"], MS["Z_EAVE"], MS["FASCIA"]
Z_SOF, Z_SOF_B = MS["Z_SOF"], MS["Z_SOF_B"]
RIDGE_V, RIDGE_Z, EAVE_F, EAVE_R = MS["RIDGE_V"], MS["RIDGE_Z"], MS["EAVE_F"], MS["EAVE_R"]
HIP_SW, RIDGE_U0, RAKE_NE = MS["HIP_SW"], MS["RIDGE_U0"], MS["RAKE_NE"]
W_HIP, W_EAVE_R, W_RIDGE_V, W_RIDGE_Z, W_RIDGE_U0 = (MS["W_HIP"], MS["W_EAVE_R"], MS["W_RIDGE_V"], MS["W_RIDGE_Z"],
                                                     MS["W_RIDGE_U0"])
B_RIDGE_U, B_RIDGE_Z, B_EAVE_U0, B_EAVE_U1, B_RAKE = (MS["B_RIDGE_U"], MS["B_RIDGE_Z"], MS["B_EAVE_U0"],
                                                      MS["B_EAVE_U1"], MS["B_RAKE"])
W_SLOPE = MS["W_SLOPE"]
CU0, CU1, CV0, CV1, CH = MS["CHIMNEY"]

# ---- levels (world Z) ----
FF = 22.45                             # main floor = front door sill (view B; NOTES estimate was 22.7 +- 0.3)
Z_DRIVE = 20.33                        # garage door bottom (view A; DEM 20.3-20.4 at the bay front)
GAR = (Z_DRIVE, 22.18)                 # garage door (view A)
MAINW = (23.26, 24.55)                 # main-floor windows (view A: bay twin window; front picture window head 24.52)
UPW = (25.87, 27.12)                   # upper windows (view A bay, view B front: heads right under the soffit)
Z_BLOCK = GAR[1]                       # top of the concrete-block base on the bay front
Z_FOUND = 21.85                        # top of the concrete foundation band elsewhere (yard 21.6-21.7 in front)
Z_FOUND_R = 22.25                      # rear yard 22.1
Z_YARD = 21.65                         # DEM in front of the SW part (u -5..-2, v -4.5..-6)

OFF, GW = 0.10, 0.015                  # brick skin / glass plane (w, metres outward of the massing wall)

BRICK, SHINGLE, WHITE, SALMON = "MAT_BrickRed", "MAT_RoofShingle", "MAT_TrimWhite", "MAT_SidingSalmon"
CONC, GLASS, CAST, STEEL = "MAT_Concrete", "MAT_GlassDark", "MAT_CastStone", "MAT_RailSteel"
# 8 materials in all (pack budget: one primitive per material, <= 8). Red-painted door casing and bay rakes use the
# salmon-red siding colour (no 9th material).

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # sills, foundation, garage block base, stoop (shared)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # cream quoins + head round the front door (shared)
mat(STEEL, (0.16, 0.17, 0.18), 0.5, 0.6)                  # black iron stoop rail, lanterns, lintel (shared)
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, WHITE, SALMON))   # from massing.py
# the bay's rake boards are painted red (view A), not white like the main roof's: swap the trim slot on M_Rake_Bay
_rk = bpy.data.objects["M_Rake_Bay"].data
for i, m in enumerate(_rk.materials):
    if m and m.name == WHITE:
        _rk.materials[i] = bpy.data.materials[SALMON]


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
    zbreaks), with rectangular holes (s0, s1, za, zb[, no_bottom]); each hole gets reveals back to w_in."""
    H = []
    for h in holes:
        za, zb = max(h[2], z0), min(h[3], z1)
        if zb - za > 1e-3:
            H.append((h[0], h[1], za, zb, len(h) > 4 and h[4] and za == h[2]))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H} | {z for z in zbreaks if z0 < z < z1})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [None] + [x for ab in cut for x in ab] + [None]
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


def brick_wall(W, s0, s1, z_found, z_top, found_m=CONC, bounds=None, zbreaks=()):
    """brick skin z_found..z_top over a concrete band Z_BASE..z_found"""
    skin(W.mb, bounds or rect(s0, s1), z_found, z_top, W.holes, BRICK, OFF, GW, zbreaks=zbreaks)
    skin(W.mb, rect(s0, s1), Z_BASE, z_found, W.holes, found_m, OFF, GW)


# ------------------------------------------------------------------ openings
def window(W, sc, width, za, zh, lights=(1.0,), hung=True, sill=True, fw=0.06):
    """white vinyl window in a brick opening (Street View: white frames, no muntins, a light stone sill).
    lights = relative widths of the lights side by side (twin slider (1, 1), picture + sidelights (1, 2, 1));
    hung = a meeting rail at mid height (double-hung)."""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    d = 0.05
    tot = sum(lights)
    xs = [a]
    for l in lights:
        xs.append(xs[-1] + width * l / tot)
    W.db.box(a, b, GW, GW + d, zh - fw, zh, WHITE, "FD")                 # head
    W.db.box(a, b, GW, GW + d, za, za + fw, WHITE, "FT")                 # bottom rail
    W.db.box(a, a + fw, GW, GW + d, za + fw, zh - fw, WHITE, "FR")        # jambs
    W.db.box(b - fw, b, GW, GW + d, za + fw, zh - fw, WHITE, "FL")
    for x in xs[1:-1]:                                                    # mullions between the lights
        W.db.box(x - fw / 2, x + fw / 2, GW, GW + d, za + fw, zh - fw, WHITE, "FLR")
    if hung:
        zr = (za + zh) / 2
        for x0, x1 in zip(xs, xs[1:]):
            W.db.box(x0, x1, GW, GW + d + 0.02, zr - 0.03, zr + 0.03, WHITE, "FTD")
    if sill:
        W.db.box(a - 0.06, b + 0.06, OFF - 0.02, OFF + 0.06, za - 0.07, za + 0.01, CONC, "FTDLR")


def downspout(W, s, z0, z1):
    W.db.box(s - 0.04, s + 0.04, OFF + 0.01, OFF + 0.09, z0, z1, WHITE, "FLRT")


# ================================================================== FRONT, SW part (outward -v), s = u + 5.78
w = Wall("Front", (WU0, WV0), (BU0, WV0))
su = lambda u: w.s_of(u=u)
window(w, su(-4.57), 0.60, UPW[0] + 0.60, UPW[1])                      # small upper window (view B)
window(w, su(-2.90), 0.80, *UPW)                                       # upper windows (views A, B)
window(w, su(-0.80), 0.85, *UPW)
window(w, su(-1.41), 2.08, *MAINW, lights=(1, 2, 1), hung=False)       # picture window + sidelights (views A, C)
# front door (view B): opening 1.0 x 2.03, white storm door (frame + glass) over the red door, red-painted casing
D_U, D_W, D_H = -4.05, 1.00, 2.03
da, db_ = su(D_U) - D_W / 2, su(D_U) + D_W / 2
w.holes.append((da, db_, FF, FF + D_H, True))
w.mb.rect_w(da, db_, FF, FF + D_H, GW + 0.02, 1, SALMON)                        # red door, seen through the glass
w.db.box(da + 0.05, db_ - 0.05, GW + 0.06, GW + 0.10, FF + 0.02, FF + D_H - 0.03, WHITE, "F")   # storm-door leaf
w.db.box(da + 0.14, db_ - 0.14, GW + 0.10, GW + 0.105, FF + 0.80, FF + D_H - 0.15, GLASS, "F")   # its glass
w.db.box(da + 0.14, db_ - 0.14, GW + 0.10, GW + 0.12, FF + 0.74, FF + 0.80, WHITE, "FTD")       # mid rail
w.db.box(db_ - 0.16, db_ - 0.10, GW + 0.10, GW + 0.16, FF + 0.95, FF + 1.03, STEEL, "FTDLR")   # handle
c = 0.09                                                                          # red casing
w.db.box(da - c, db_ + c, OFF, OFF + 0.03, FF + D_H, FF + D_H + c, SALMON, "FTLR")
w.db.box(da - c, da, OFF, OFF + 0.03, FF, FF + D_H, SALMON, "FLR")
w.db.box(db_, db_ + c, OFF, OFF + 0.03, FF, FF + D_H, SALMON, "FLR")
w.mb.box(da - 0.02, db_ + 0.02, GW, OFF + 0.05, FF - 0.05, FF + 0.01, CONC, "FTLR")    # threshold
# cream cast-stone quoins on both sides of the casing, alternating 0.36 / 0.22, and a head over them (view B)
q0, q1 = da - c, db_ + c
zc = FF
k = 0
while zc < FF + D_H + c - 0.05:
    z2 = min(zc + 0.30, FF + D_H + c)
    ln = 0.36 if k % 2 == 0 else 0.22
    w.db.box(q0 - ln, q0, OFF, OFF + 0.02, zc + 0.01, z2 - 0.01, CAST, "FTDL")
    w.db.box(q1, q1 + ln, OFF, OFF + 0.02, zc + 0.01, z2 - 0.01, CAST, "FTDR")
    zc, k = z2, k + 1
w.db.box(q0 - 0.36, q1 + 0.36, OFF, OFF + 0.03, FF + D_H + c, FF + D_H + c + 0.22, CAST, "FTDLR")
# black lantern left of the door
w.db.box(q0 - 0.62, q0 - 0.48, OFF, OFF + 0.16, FF + 1.70, FF + 1.98, STEEL, "FTDLR")
brick_wall(w, -OFF, w.L - OFF, Z_FOUND, Z_SOF)                        # NE end: inside corner with the bay side
downspout(w, 0.06, Z_BASE, Z_SOF)                                     # SW front corner (view C)
emit(w, "SE")
SIGN_UV = (D_U - 1.04, WV0)                                           # "5111" left of the door (view B)

# ================================================================== BAY front (outward -v), s = u - 0.30
w = Wall("BayFront", (BU0, BV0), (BU1, BV0))
su = lambda u: w.s_of(u=u)
window(w, su(2.05), 1.80, *MAINW, lights=(1, 1), hung=False)          # twin slider (view A)
window(w, su(2.10), 0.80, *UPW)
# garage door (view A): white sectional, 4 sections, in the block base; recessed to GW; no bottom reveal
ga, gb = su(2.10) - 1.225, su(2.10) + 1.225
w.holes.append((ga, gb, GAR[0], GAR[1], True))
w.mb.rect_w(ga, gb, GAR[0], GAR[1], GW + 0.02, 1, WHITE)
for k in range(1, 4):
    z = GAR[0] + (GAR[1] - GAR[0]) * k / 4
    w.db.box(ga, gb, GW + 0.02, GW + 0.035, z - 0.012, z + 0.012, CONC, "FTD")       # section joints
w.db.box(su(2.10) - 0.20, su(2.10) - 0.02, GW + 0.02, GW + 0.05, GAR[0] + 1.05, GAR[0] + 1.12, STEEL, "FTDLR")  # handle
w.db.box(ga - 0.05, gb + 0.05, OFF, OFF + 0.02, GAR[1] - 0.005, GAR[1] + 0.08, STEEL, "FTDLR")   # dark steel lintel (5 mm below the head: no z-fight)
w.db.box(su(2.03) - 0.08, su(2.03) + 0.08, OFF, OFF + 0.14, 22.60, 22.82, STEEL, "FTDLR")  # lantern (view A)
w.db.box(w.L - 0.40, w.L - 0.10, OFF, OFF + 0.18, 25.30, 25.42, STEEL, "FTDLR")           # floodlight, NE corner
brick_wall(w, -OFF, w.L + OFF, Z_BLOCK, Z_SOF_B)
# white band at the foot of the salmon gable (view A), tucked under the bay rake ends
w.db.box(-OFF, w.L + OFF, 0.0, OFF + 0.04, Z_SOF_B - 0.03, Z_SOF_B + 0.10, WHITE, "FTDLR")
downspout(w, w.L - 0.06, Z_DRIVE, Z_SOF_B)                           # NE corner (view A)
emit(w, "SE")

# lap-siding lines on the salmon bay gable (plane v = BV0, outward -v): thin boards following the rakes
gb_w = Wall("BayGable", (B_EAVE_U0, BV0), (B_EAVE_U1, BV0))
su = lambda u: gb_w.s_of(u=u)
s_r = su(B_RIDGE_U)
for k in range(1, 8):
    z = Z_SOF_B + 0.10 + 0.20 * k
    h = (z - Z_EAVE)
    if z > B_RIDGE_Z - 0.25:
        break
    sl = su(B_EAVE_U0) + max(h, 0) / (B_RIDGE_Z - Z_EAVE) * (s_r - su(B_EAVE_U0)) + 0.10
    sr = su(B_EAVE_U1) - max(h, 0) / (B_RIDGE_Z - Z_EAVE) * (su(B_EAVE_U1) - s_r) - 0.10
    sl, sr = max(sl, su(BU0) + 0.02), min(sr, su(BU1) - 0.02)
    if sr - sl > 0.1:
        gb_w.db.box(sl, sr, 0.0, 0.015, z - 0.015, z, SALMON, "FTD")
emit(gb_w, "SE")

# ================================================================== BAY SW side (outward -u), s = -3.47 - v
w = Wall("BaySide", (BU0, WV0), (BU0, BV0))
brick_wall(w, OFF, w.L + OFF, Z_BLOCK, Z_SOF_B)                      # starts at the front skin (inside corner)
emit(w, "SE")

# ================================================================== NE wall (outward +u), s = v + 3.84
# faces 5117's drive; brick up to the gable (massing); windows from the obliques (two per floor), not in Street View
w = Wall("NE", (MU1, BV0), (MU1, MV1))
sv = lambda v: w.s_of(v=v)
for v in (-1.2, 2.3):
    window(w, sv(v), 0.80, *MAINW)
    window(w, sv(v), 0.80, *UPW)
Z_RK = lambda v: (MS["main_z"](v) - FASCIA - 0.01)                   # underside of the NE rake board


def ne_bounds(z):
    if z <= Z_SOF:
        return (-OFF, w.L + OFF)
    t = (z - Z_SOF) / (RIDGE_Z - FASCIA - 0.01 - Z_SOF)
    v_f = EAVE_F + (RIDGE_V - EAVE_F) * t
    v_r = EAVE_R - (EAVE_R - RIDGE_V) * t
    return (max(sv(v_f), -OFF), min(sv(v_r), w.L + OFF))


z_ap = RIDGE_Z - FASCIA - 0.01
# breaks where the rake lines cross the wall ends
t_f = ((BV0 - OFF) - EAVE_F) / (RIDGE_V - EAVE_F)
t_r = (EAVE_R - (MV1 + OFF)) / (EAVE_R - RIDGE_V)
zbr = [Z_SOF + (z_ap - Z_SOF) * max(t_f, 0), Z_SOF + (z_ap - Z_SOF) * max(t_r, 0)]
brick_wall(w, -OFF, w.L + OFF, Z_FOUND, z_ap, bounds=ne_bounds, zbreaks=[Z_SOF] + zbr)
downspout(w, w.L - 0.06, Z_BASE, Z_SOF)                              # rear corner
emit(w, "NE")

# ================================================================== REAR (outward +v), s = 4.01 - u
# not in Street View (fenced rear yard): obliques show two upper windows and lower windows / a back door
w = Wall("Rear", (MU1, MV1), (MU0, MV1))
su = lambda u: w.s_of(u=u)
window(w, su(2.0), 0.80, *UPW)
window(w, su(-2.0), 0.80, *UPW)
window(w, su(2.2), 0.90, 23.60, MAINW[1])                            # kitchen window (higher sill)
window(w, su(-2.0), 0.80, *MAINW)
ra, rb = su(0.30) - 0.43, su(0.30) + 0.43                            # back door
w.holes.append((ra, rb, FF, FF + 2.03, True))
w.mb.rect_w(ra, rb, FF, FF + 2.03, GW + 0.02, 1, WHITE)
w.db.box(ra + 0.12, rb - 0.12, GW + 0.02, GW + 0.03, FF + 1.05, FF + 1.85, GLASS, "F")
w.db.box(ra - 0.08, rb + 0.08, OFF, OFF + 0.03, FF + 2.03, FF + 2.11, WHITE, "FTLR")
w.mb.box(ra - 0.02, rb + 0.02, GW, OFF + 0.05, FF - 0.05, FF + 0.01, CONC, "FTLR")
brick_wall(w, -OFF, w.L + OFF, Z_FOUND_R, Z_SOF)
for s_ in (0.06, w.L - 0.06):
    downspout(w, s_, Z_BASE, Z_SOF)
emit(w, "NW")
REAR_DOOR_U = 0.30

# ================================================================== SW wall of the rear half (outward -u), s = 4.17 - v
# exterior chimney on it at v 0.35..1.50; one window per floor beyond the chimney (typical, not seen: fence + tree)
w = Wall("SW_rear", (MU0, MV1), (MU0, WV1))
sv = lambda v: w.s_of(v=v)
window(w, sv(2.9), 0.80, *MAINW)
window(w, sv(2.9), 0.80, *UPW)
brick_wall(w, -OFF, w.L - OFF, Z_FOUND, Z_SOF)                       # ends at the front half's rear skin (inside)
emit(w, "SW")

# ================================================================== rear wall of the front half (outward +v), s = -3.70 - u
w = Wall("Wing_rear", (MU0, WV1), (WU0, WV1))
brick_wall(w, OFF, w.L + OFF, Z_FOUND, Z_SOF)                        # inside corner at the rear-half SW wall
downspout(w, w.L - 0.06, Z_BASE, Z_SOF)                              # wing rear eave -> W corner
emit(w, "NW")

# ================================================================== SW wall of the front half (outward -u), s = 0.48 - v
w = Wall("Wing_SW", (WU0, WV1), (WU0, WV0))
sv = lambda v: w.s_of(v=v)
window(w, sv(-0.6), 0.75, *MAINW)                                     # the one window seen from Beeler (view C)
w.db.box(sv(-2.6) - 0.15, sv(-2.6) + 0.15, OFF, OFF + 0.12, 22.30, 22.70, STEEL, "FTDLR")   # meter (view C)
brick_wall(w, -OFF, w.L + OFF, Z_FOUND, Z_SOF)
emit(w, "SW")


# ================================================================== world-space builder (roofs, entrance)
def gface(mb, P, N, m):
    mb.face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (= v0 front / v1 rear / u1 NE / u0 SW), T top, D bottom"""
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


def gcap(mb, p0, p1, m, wd=0.13, h=0.05):
    """ridge / hip cap: a low triangular prism over the 3D grid segment p0 -> p1 ((u, v, z) each)"""
    A, B = Vector((*G(p0[0], p0[1]), p0[2])), Vector((*G(p1[0], p1[1]), p1[2]))
    d = (B - A).normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-6:
        return
    side.normalize()
    up = side.cross(d).normalized()
    if up.z < 0:
        up = -up
    P = [lambda X: X - side * wd - up * 0.02, lambda X: X + up * h, lambda X: X + side * wd - up * 0.02]
    a = [f(A) for f in P]
    b = [f(B) for f in P]
    mb.face_xyz(a, -d, m)
    mb.face_xyz(b, d, m)
    cen = (A + B) / 2 + up * 0.01
    for i in range(3):
        j = (i + 1) % 3
        q = [a[i], a[j], b[j], b[i]]
        mid = sum(q, Vector()) / 4
        mb.face_xyz(q, mid - cen - d * (mid - cen).dot(d), m)


def emit_world(mb, name, cname, collide=True):
    if not mb.f:
        return
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


# ---- ROOFS: gutters on every eave, ridge / hip caps, chimney cap and flue
rf, rd = MB(), MB()
GZ = (Z_SOF + 0.02, Z_EAVE - 0.06)                                    # gutter on the fascia
GD = 0.13
gbox(rd, W_HIP, B_EAVE_U0, EAVE_F - GD, EAVE_F, *GZ, WHITE)          # front eave (SW part, up to the bay)
gbox(rd, HIP_SW, RAKE_NE, EAVE_R, EAVE_R + GD, *GZ, WHITE)           # rear eave
gbox(rd, W_HIP, MU0, W_EAVE_R, W_EAVE_R + GD, *GZ, WHITE)            # front half's rear eave
gbox(rd, W_HIP - GD, W_HIP, EAVE_F - GD, W_EAVE_R + GD, *GZ, WHITE)  # front half's SW hip eave
gbox(rd, HIP_SW - GD, HIP_SW, W_EAVE_R + GD, EAVE_R + GD, *GZ, WHITE)   # rear half's SW hip eave
# gutter outlets back to the downspouts
for (u, v0, v1) in ((WU0 + 0.06, EAVE_F, WV0 - OFF), (MU1 - 0.06, MV1 + OFF, EAVE_R), (MU0 + 0.06, MV1 + OFF, EAVE_R),
                    (WU0 + 0.06, WV1 + OFF, W_EAVE_R)):
    gbox(rd, u - 0.04, u + 0.04, v0, v1, Z_SOF - 0.10, Z_SOF, WHITE)
# caps: main ridge, the rear SW hip, the front half's two SW hips, the bay ridge (into the main front slope)
gcap(rd, (RIDGE_U0, RIDGE_V, RIDGE_Z), (RAKE_NE, RIDGE_V, RIDGE_Z), SHINGLE)
gcap(rd, (HIP_SW, EAVE_R, Z_EAVE), (RIDGE_U0, RIDGE_V, RIDGE_Z), SHINGLE)
gcap(rd, (W_HIP, EAVE_F, Z_EAVE), (W_RIDGE_U0, W_RIDGE_V, W_RIDGE_Z), SHINGLE)
gcap(rd, (W_HIP, W_EAVE_R, Z_EAVE), (W_RIDGE_U0, W_RIDGE_V, W_RIDGE_Z), SHINGLE)
v_bay_end = RIDGE_V - (RIDGE_Z - B_RIDGE_Z) / W_SLOPE
gcap(rd, (B_RIDGE_U, B_RAKE, B_RIDGE_Z), (B_RIDGE_U, v_bay_end, B_RIDGE_Z), SHINGLE)
# chimney: concrete cap 5 cm proud and a clay flue
gbox(rf, CU0 - 0.05, CU1 + 0.05, CV0 - 0.05, CV1 + 0.05, CH - 0.10, CH + 0.02, CONC)
cu_, cv_ = (CU0 + CU1) / 2, (CV0 + CV1) / 2
gbox(rd, cu_ - 0.12, cu_ + 0.12, cv_ - 0.12, cv_ + 0.12, CH + 0.02, CH + 0.20, SALMON, "SNEWT")
emit_world(rf, "F_Roof_trim", "ROOFS")
emit_world(rd, "F_Roof_detail", DETAIL, collide=False)

# ---- ENTRANCE: concrete stoop at the front door with steps down to the NE (toward the walk from the drive) and a
# black iron railing (view B: the rail stands in front of the door and runs on to the NE, view C)
pc, pd = MB(), MB()
SV_F = WV0 - OFF                                    # skin face
L_U0, L_U1, L_V0 = D_U - 0.75, D_U + 0.75, WV0 - 1.10
Z_LAND = FF - 0.05
gbox(pc, L_U0, L_U1, L_V0, SV_F, Z_YARD - 0.35, Z_LAND, CONC, "SEWT")
NST = 4
RISE = (Z_LAND - Z_YARD) / NST
TREAD = 0.30
for k in range(1, NST):                             # treads stepping down to the NE: tread k (top Z_LAND - k RISE)
    gbox(pc, L_U1 + TREAD * (k - 1), L_U1 + TREAD * k, L_V0, SV_F, Z_YARD - 0.35, Z_LAND - RISE * k, CONC,
         "SET")                                     # its W riser is the higher neighbour's E face
emit_world(pc, "F_Stoop", "ENTRANCE")
RH = 0.90
RV = L_V0 + 0.05


def post(u, v, z0, z1):
    gbox(pd, u - 0.02, u + 0.02, v - 0.02, v + 0.02, z0, z1, STEEL, "SNEWT")


def rail(p0, p1):
    """flat bar between two grid points (u, v, z)"""
    A, B = Vector((*G(p0[0], p0[1]), p0[2])), Vector((*G(p1[0], p1[1]), p1[2]))
    d = (B - A).normalized()
    sd = d.cross(Vector((0, 0, 1))).normalized() * 0.02
    dz = Vector((0, 0, 0.04))
    gface(pd, [A - sd, B - sd, B + sd, A + sd], (0, 0, 1), STEEL)
    gface(pd, [A - sd - dz, A + sd - dz, B + sd - dz, B - sd - dz], (0, 0, -1), STEEL)
    for sg in (-1, 1):
        gface(pd, [A + sd * sg, B + sd * sg, B + sd * sg - dz, A + sd * sg - dz], tuple(sd * sg), STEEL)


# landing front + SW side, then down the steps
u_end = L_U1 + TREAD * (NST - 1)
for (u, v) in ((L_U0 + 0.05, SV_F - 0.05), (L_U0 + 0.05, RV), (L_U1, RV)):
    post(u, v, Z_LAND, Z_LAND + RH)
post(u_end - 0.05, RV, Z_YARD, Z_YARD + RH)
rail((L_U0 + 0.05, SV_F - 0.05, Z_LAND + RH), (L_U0 + 0.05, RV, Z_LAND + RH))
rail((L_U0 + 0.05, RV, Z_LAND + RH), (L_U1, RV, Z_LAND + RH))
rail((L_U1, RV, Z_LAND + RH), (u_end - 0.05, RV, Z_YARD + RH))
rail((L_U0 + 0.05, RV, Z_LAND + 0.10), (L_U1, RV, Z_LAND + 0.10))     # bottom bar of the landing panel
nb = 10
for k in range(1, nb):                                                # pickets of the landing front
    u = L_U0 + 0.05 + (L_U1 - L_U0 - 0.05) * k / nb
    post(u, RV, Z_LAND + 0.06, Z_LAND + RH - 0.04)
emit_world(pd, "F_Stoop_rail", "RAIL_DETAIL", collide=False)

# rear: one concrete step under the back door (rear yard 22.1)
rc = MB()
gbox(rc, REAR_DOOR_U - 0.60, REAR_DOOR_U + 0.60, MV1 + OFF, MV1 + OFF + 0.90, Z_FOUND_R - 0.40, FF - 0.20, CONC, "NEWT")
emit_world(rc, "F_Rear_step", "ENTRANCE")

# ================================================================== SIGN: house number left of the front door
sg = MB()
su0, sv0 = SIGN_UV
gbox(sg, su0 - 0.22, su0 + 0.22, sv0 - OFF - 0.012, sv0 - OFF, 23.86, 24.00, BRICK, "SEWTD")
ob = emit_world(sg, "SIGN_1", "SIGN_DETAIL", collide=False)
ob["text"] = "5111"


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
