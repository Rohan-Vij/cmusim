# 5218-5220 Forbes Ave. (CMU-owned brick duplex, 1931; OSM way/544173747, slug forbes_5218): facades + roofs for CMU
# Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_5218.blend \
#       --python blender/reference/forbes_5218/src/facades.py
# 1. re-execs massing.py (rebuilds FORBES_5218_MASSING; no verify / save), 2. rebuilds every other child collection of
# FORBES_5218 (FACADE_NE / SE / NW / SW, DORMER, PORCH, REARPORCH, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs,
# 4. lidar check, save.
# Each wall gets a brick skin 0.06 m proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, pano 8mIFbtbK5kZGCuzsFVlYpA (Forbes Ave in front of the house, G u 3.0 / v 30.7), headings
#     236-252, the street front head-on: it is a DUPLEX, doors "5220" (SE, iron security gate) and "5218" (NW) side by
#     side under the porch, the house numbers painted vertically on the porch posts. src/svfront.py fits a pinhole
#     camera on the two front corners (f 1670 px, heading 233.95, 3 px residual) and maps pixel readings onto the front
#     plane (+-0.15 m across); heights from pitch + the main fascia (lidar h 6.53), +-0.25 m.
#   Street View Nov 2024, pano QoQoPqR4WdwwGQJJHDn2sA (5221 Forbes, across the street SE), heading 266: the SE side
#     wall with 5 windows on each floor and one attic window in the gable, the stone base, the meter, the front porch
#     from the SE (wood stair with pale rails, slatted rails, the 3 porch posts). src/svmap.py: v of each window.
#   Street View Nov 2024, pano Kvb2eamxpuOesZNKtoicgg (5219 Forbes, NW), heading 215: the NW wall (upper windows, two
#     attic windows; the ground floor hidden by a conifer).
#   The rear (porch, deck, stair) is hidden by trees in every view: shapes from the lidar, openings ASSUMED.
# Frames (massing.py): G = house grid, +u SE (NW wall 0.20 -> SE wall 7.45), +v NE toward Forbes Ave (rear 1.35 -> front
# 14.30); h = Z - 20.45.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_5218", "FORBES_5218"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, dem_at, H0 = MS["G"], MS["Z"], MS["dem_at"], MS["H0"]
rear_h, front_h, porch_h, dr_h, df_h = MS["rear_h"], MS["front_h"], MS["porch_h"], MS["dr_h"], MS["df_h"]
UW, UE, VR, VF = MS["WALL_NW"], MS["WALL_SE"], MS["WALL_R"], MS["WALL_F"]          # 0.20 / 7.45 / 1.35 / 14.30
RIDGE_V, ROOF_T = MS["RIDGE_V"], MS["ROOF_T"]
EAVE_R, EAVE_F, RAKE_NW, RAKE_SE = MS["EAVE_R"], MS["EAVE_F"], MS["RAKE_NW"], MS["RAKE_SE"]
DR_U0, DR_U1, DR_FACE, DR_EDGE = MS["DR_U0"], MS["DR_U1"], MS["DR_FACE"], MS["DR_EDGE"]
DF_U0, DF_U1, DF_FACE, DF_EDGE = MS["DF_U0"], MS["DF_U1"], MS["DF_FACE"], MS["DF_EDGE"]
DORMER_T, CHIMNEYS = MS["DORMER_T"], MS["CHIMNEYS"]
PU0, PU1, PV1, P_UP = MS["PORCH_U0"], MS["PORCH_U1"], MS["PORCH_F"], MS["PORCH_FLOOR"]   # 0.20 / 5.55 / 16.70 / 3.78
RU0, RU1, RV0, R_DECK, R_UP = MS["RP_U0"], MS["RP_U1"], MS["RP_V0"], MS["RP_DECK"], MS["RP_FLOOR"]
Z_BASE = Z(MS["hb"])

BRICK, SHINGLE, WHITE, SIDING, MEMB = ("MAT_BrickRed", "MAT_RoofShingleBrown", "MAT_TrimWhite", "MAT_SidingWhite",
                                       "MAT_RoofMembraneDark")
GLASS, CONC, DARK = "MAT_GlassDark", "MAT_Concrete", "MAT_TrimDark"

OFF, GW = 0.06, 0.01           # brick skin / glass plane (w, m outward of the massing wall)

# ------------------------------------------------------------------ levels (h; svfront.py readings, +-0.25 m)
FL1 = 1.00                     # ground floor = front porch floor = door sills (head-on: 0.86 raw, +0.15 for the
#                                fascia-fit bias seen on the upper-porch slab); rear grade ~1.0 at the rear wall
W1 = (1.90, 3.30)              # ground-floor windows (SE strip head-on 1.78 / 3.29 raw)
W2 = (4.85, 6.20)              # second-floor windows (SE strip head-on 4.72 / 6.13 raw; upper porch floor 3.78)
W2P = (4.85, 5.95)             # second-floor windows under the porch roof (its underside is 6.15 at the wall)
WA = (7.50, 8.45)              # attic windows in the gables
D_HEAD = 3.05                  # ground-floor door heads (head-on 2.87-2.93 raw)
BASE_TOP = 0.30                # rusticated stone foundation course (SE view) under the brick
P_PAR = 1.00                   # upper-porch parapet height above its floor (head-on 0.95-1.0)
P_RAIL = 0.95                  # lower porch rail


def gz(u, v):
    return dem_at(*G(u, v)) - H0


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
mat(CONC, (0.62, 0.61, 0.58), 0.85)                     # shared: stone base, sills, stair treads, chimney caps
mat(DARK, (0.22, 0.16, 0.11), 0.75)                     # shared: dark-stained porch wood, doors, iron gate, rails
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, WHITE, SIDING, MEMB))       # massing.py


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




# ------------------------------------------------------------------ openings
def frame(W, a, b, za, zh, fw=0.06, d0=GW, dep=0.05, rail=None, splits=(), m=WHITE):
    """white sash frame (Street View: white frames on every window), optional meeting rail and vertical mullions"""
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
    """1-over-1 sash in a brick reveal: glass at GW, white frame, stone sill, brick soldier-course lintel"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh, "stepped") if sill else (a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    frame(W, a, b, za, zh, rail=(za + zh) / 2 + 0.04 if rail else None, splits=splits)
    if sill:
        W.mb.box(a - 0.05, b + 0.05, GW, W.off + 0.05, za - 0.07, za, CONC, "FTDLR")
    if lintel:
        W.mb.box(a - 0.06, b + 0.06, W.off, W.off + 0.015, zh, zh + 0.22, BRICK, "FTDLR")


def door(W, sc, za, zh, width=0.90, m=DARK, glass=True, gate=False, thr=0.0):
    """door leaf in a reveal with a glass upper panel; `gate` = black iron security door over it (the 5220 door);
    `thr` lifts the threshold top above the sill (0.01 where the door stands on a slab, so the two do not z-fight)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh, "stepped"))
    W.mb.rect_w(a, b, za, zh, 0.02, 1, m)
    if glass:
        W.db.rect_w(a + 0.18, b - 0.18, za + 1.15, zh - 0.25, 0.025, 1, GLASS)
    frame(W, a, b, za, zh, fw=0.08, d0=0.02, dep=0.05, m=WHITE if m != WHITE else DARK)
    if gate:                                     # iron security door: frame + bars + a scroll panel band
        for k in range(7):
            x = a + 0.12 + (b - a - 0.24) * k / 6
            W.db.box(x - 0.012, x + 0.012, 0.08, 0.10, za + 0.08, zh - 0.10, DARK, "FLR")
        for z in (za + 0.08, za + 0.95, za + 1.25, zh - 0.12):
            W.db.box(a + 0.08, b - 0.08, 0.08, 0.10, z, z + 0.04, DARK, "FTD")
    W.db.box(b - 0.20, b - 0.15, 0.10, 0.14, za + 0.98, za + 1.10, CONC, "FTDLR")     # handle
    W.mb.box(a - 0.04, b + 0.04, 0.0, W.off + 0.05, za - 0.05 + thr, za + thr, CONC, "FTLR")      # threshold


def downspout(W, sc, z0, z1, m=WHITE, w=None):
    w = W.off if w is None else w
    W.db.box(sc - 0.045, sc + 0.045, w + 0.02, w + 0.11, z0, z1, m, "FTLR")


def base(W, s0, s1):
    """rusticated stone foundation course (SE view) from the base to BASE_TOP, 2 cm proud of the brick, with a wash"""
    skin(W, s0, s1, Z_BASE, Z(BASE_TOP), CONC, w_out=OFF + 0.02)
    W.mb.rect_z(s0, s1, OFF, OFF + 0.02, Z(BASE_TOP), 1, CONC)


# ================================================================== NE FRONT (Forbes Ave, outward +v, v 14.30)
# s = UE - u. svfront.py (u, +-0.15): SE brick strip window 5.71-6.57 on both floors; under the porch: ground-floor
# window 4.20-4.90, door 5220 2.38-3.25 (iron gate), door 5218 0.86-1.71; upper floor windows 4.18-4.92 and
# 2.52-3.25; the NW end of the upper porch shows a dark opening at ~u 0.9-1.7 (ASSUMED: a door to the upper porch,
# over the 5218 door).
def facade_front():
    w = Wall("Front", (UE, VF), (UW, VF))
    S = lambda u: UE - u                                                   # noqa: E731
    window(w, S(6.14), 0.86, Z(W1[0]), Z(W1[1]))
    window(w, S(6.14), 0.86, Z(W2[0]), Z(W2[1]))
    window(w, S(4.55), 0.72, Z(2.50), Z(W1[1]))
    window(w, S(4.55), 0.74, Z(W2P[0]), Z(W2P[1]))
    window(w, S(2.89), 0.74, Z(W2P[0]), Z(W2P[1]))
    door(w, S(2.82), Z(FL1), Z(D_HEAD), width=0.87, gate=True, thr=0.01)
    door(w, S(1.28), Z(FL1), Z(D_HEAD), width=0.85, thr=0.01)
    door(w, S(1.28), Z(P_UP), Z(W2P[1]), width=0.82, thr=0.01)           # upper-porch door (ASSUMED)
    # porch lamp between the doors + mailbox (head-on)
    w.db.box(S(2.10) - 0.07, S(2.10) + 0.07, OFF, OFF + 0.14, Z(2.55), Z(2.80), DARK, "FTDLR")
    w.db.box(S(2.10) - 0.13, S(2.10) + 0.13, OFF, OFF + 0.08, Z(1.95), Z(2.25), DARK, "FTDLR")
    zt = Z(front_h(VF + OFF) - ROOF_T) - 0.005
    base(w, -OFF, w.L + OFF)
    skin(w, -OFF, w.L + OFF, Z(BASE_TOP), zt, BRICK)
    downspout(w, S(5.61), Z(gz(5.6, VF + 0.3)) - 0.1, zt - 0.02)        # between the SE strip windows and the porch end
    #                                                                  (head-on review: u ~5.6; clears the sill at 5.66)
    emit(w, "NE")


# ================================================================== side gable walls
def gable_top(v):
    return min(rear_h(v), front_h(v)) - ROOF_T - 0.01


def facade_side(tag, a, b, V_of, side, rows, extra=None):
    w = Wall(tag, a, b)
    top_fn = lambda s: Z(gable_top(V_of(s)))                               # noqa: E731
    S = lambda v: abs(v - V_of(0.0))                                       # noqa: E731
    for (v, wd, zz) in rows:
        window(w, S(v), wd, Z(zz[0]), Z(zz[1]))
    if extra:
        extra(w, S)
    sr = S(RIDGE_V)
    base(w, 0.0, w.L)
    skin(w, 0.0, w.L, Z(BASE_TOP), top_fn, BRICK, breaks=(sr,))
    emit(w, side)
    return w


# SE (u 7.45, outward +u; s = v - VR): 5 windows per floor (svmap.py on the 5221 pano: centres v 4.77 / 6.68 / 8.28 /
# 10.22 / 11.78, the visible glass 0.5-0.7 wide at that angle -> 0.80), one attic window under the ridge, the meter
# near the front, the front-corner downspout.
SE_V = (4.77, 6.68, 8.28, 10.22, 11.78)


def se_extra(w, S):
    w.db.box(S(13.73) - 0.17, S(13.73) + 0.17, OFF, OFF + 0.16, Z(0.45), Z(0.95), CONC, "FTDLR")   # meter
    w.db.box(S(13.73) - 0.025, S(13.73) + 0.025, OFF, OFF + 0.05, Z(gz(7.6, 13.7)) - 0.05, Z(0.45), DARK, "FLR")
    downspout(w, S(14.12), Z(gz(7.6, 14.1)) - 0.1, Z(gable_top(14.12)) - 0.02)
    downspout(w, S(1.50), Z(gz(7.6, 1.5)) - 0.1, Z(gable_top(1.50)) - 0.02)                        # ASSUMED


facade_side("SE", (UE, VR), (UE, VF), lambda s: s + VR, "SE",
            [(v, 0.80, W1) for v in SE_V] + [(v, 0.80, W2) for v in SE_V] + [(RIDGE_V, 0.66, WA)], se_extra)


# NW (u 0.20, outward -u; s = VF - v): from 5219 Forbes the upper floor shows 3 windows and the gable two small attic
# windows; the ground floor is behind a conifer (ASSUMED the same bays) plus the white side door near the front at
# grade (Google 3D).
NW_V = (4.60, 8.30, 11.60)


def nw_extra(w, S):
    zs = gz(-0.3, 12.85) + 0.12
    door(w, S(12.85), Z(zs), Z(zs + 2.05), width=0.86, m=WHITE)
    w.mb.box(S(12.85) - 0.55, S(12.85) + 0.55, OFF, 0.75, Z(gz(-0.5, 12.85)) - 0.25, Z(zs) - 0.05, CONC, "FTLR")
    downspout(w, S(14.15), Z(gz(-0.2, 14.1)) - 0.1, Z(gable_top(14.15)) - 0.02)
    downspout(w, S(1.50), Z(gz(-0.2, 1.5)) - 0.1, Z(gable_top(1.50)) - 0.02)                       # ASSUMED


facade_side("NW", (UW, VF), (UW, VR), lambda s: VF - s, "NW",
            [(v, 0.80, W1) for v in NW_V] + [(v, 0.80, W2) for v in NW_V] + [(4.00, 0.60, WA), (10.60, 0.60, WA)],
            nw_extra)


# ================================================================== SW REAR (outward -v, v 1.35; ASSUMED openings: the rear
# is hidden by the yard trees; a door per floor onto the two-storey porch, a window beside it, a window per floor
# either side of the porch)
def facade_rear():
    w = Wall("Rear", (UW, VR), (UE, VR))
    S = lambda u: u - UW                                                   # noqa: E731
    zf = max(FL1, gz(3.0, 0.8) + 0.10)
    door(w, S(2.60), Z(zf), Z(zf + 2.05), width=0.86, m=WHITE)
    g_st = min(gz(u, v) for u in (2.05, 3.15) for v in (VR - 0.9, VR - 0.1))
    zs = max(zf - 0.16, g_st + 0.05)                 # one-riser concrete stoop (ASSUMED; the sill is 0.23-0.33 m up)
    w.mb.box(S(2.05), S(3.15), OFF, OFF + 0.80, Z(g_st) - 0.30, Z(zs), CONC, "FTLR")
    print("REAR STOOP top h", round(zs, 2), "ground", round(g_st, 2), "sill", round(zf, 2))
    door(w, S(2.60), Z(R_UP), Z(W2P[1]), width=0.82, m=WHITE, thr=0.01)
    for u in (4.80,):
        window(w, S(u), 0.80, Z(W1[0]), Z(W1[1]))
        window(w, S(u), 0.80, Z(W2[0]), Z(W2[1]))
    for u, wd in ((1.05, 0.80), (6.83, 0.66)):
        window(w, S(u), wd, Z(W1[0]), Z(W1[1]))
        window(w, S(u), wd, Z(W2[0]), Z(W2[1]))
    zt = Z(rear_h(VR - OFF) - ROOF_T) - 0.005
    base(w, -OFF, w.L + OFF)
    skin(w, -OFF, w.L + OFF, Z(BASE_TOP), zt, BRICK)
    emit(w, "SW")


facade_front()
facade_rear()


# ================================================================== shed DORMER faces (white siding)
def facade_dormer(tag, a, b, S, face, mh, dh, wins, doors=()):
    w = Wall(tag, a, b, off=0.03)
    z0 = Z(mh(face + (0.03 if face > 7 else -0.03))) - 0.02
    zt = Z(dh(face) - DORMER_T) - 0.005
    for (u, wd, za, zb) in wins:
        window(w, S(u), wd, Z(za), Z(zb), lintel=False, sill=False)
        w.db.box(S(u) - wd / 2 - 0.06, S(u) + wd / 2 + 0.06, 0.03, 0.07, Z(za) - 0.10, Z(za), WHITE, "FTDLR")
    for (u, wd, za, zb) in doors:
        door(w, S(u), Z(za), Z(zb), width=wd, m=WHITE)
    skin(w, 0.0, w.L, z0, zt, SIDING)
    for s in (0.0, w.L):                                                   # white corner boards
        w.db.box(s - 0.06, s + 0.06, 0.03, 0.06, z0, zt, WHITE, "FTLR")
    emit(w, "DORMER")


# front (v 13.05): a pair of sash windows in the middle (head-on pitched view: u 2.95-4.41 with a centre mullion)
facade_dormer("DormerF", (DF_U1, DF_FACE), (DF_U0, DF_FACE), lambda u: DF_U1 - u, DF_FACE, front_h, df_h,
              [(3.32, 0.72, 8.10, 9.00), (4.05, 0.72, 8.10, 9.00)])
# rear (v 1.65): the door out to the roof deck + two windows (ASSUMED; the deck railing and door seen as lidar only)
facade_dormer("DormerR", (DR_U0, DR_FACE), (DR_U1, DR_FACE), lambda u: u - DR_U0, DR_FACE, rear_h, dr_h,
              [(4.45, 0.72, 7.95, 8.95), (5.45, 0.72, 7.95, 8.95)], doors=[(2.95, 0.80, 7.45, 9.10)])

por, por_d, rp, rp_d, rf, rd = MB(), MB(), MB(), MB(), MB(), MB()


def slats(mb, p0, p1, z0, z1, wd, gap, dep, m):
    """vertical boards between two grid points (u, v): width wd, gap, depth dep (grid aligned runs only)"""
    (ua, va), (ub, vb) = p0, p1
    L = math.hypot(ub - ua, vb - va)
    n = max(int((L + gap) / (wd + gap)), 1)
    tu, tv = (ub - ua) / L, (vb - va) / L
    st = (L - n * wd) / max(n - 1, 1) + wd if n > 1 else 0
    for k in range(n):
        c = wd / 2 + k * st if n > 1 else L / 2
        u, v = ua + tu * c, va + tv * c
        if abs(tu) > 0.5:
            gbox(mb, u - wd / 2, u + wd / 2, v - dep / 2, v + dep / 2, z0, z1, m, "SNEW")
        else:
            gbox(mb, u - dep / 2, u + dep / 2, v - wd / 2, v + wd / 2, z0, z1, m, "SNEW")


def rail_box(mb, p0, p1, z0, z1, t, m):
    """a grid-aligned rail / beam of thickness t between two grid points"""
    (ua, va), (ub, vb) = p0, p1
    if abs(ub - ua) > abs(vb - va):
        gbox(mb, min(ua, ub), max(ua, ub), va - t / 2, va + t / 2, z0, z1, m)
    else:
        gbox(mb, ua - t / 2, ua + t / 2, min(va, vb), max(va, vb), z0, z1, m)


# ================================================================== FRONT PORCH (head-on + the SE view): brick base with a
# concrete cap under the porch floor (h 1.00), three dark square posts on each level (u 5.40 / 3.60 / 0.35, front
# v 16.55), a slatted rail on the lower porch, a tall slatted board parapet on the upper porch (the lidar upper floor
# 3.78), dark beams under the upper floor and the shed roof, exposed rafter tails, and the wooden stair in the middle
# (u 1.15-2.85) down to a concrete landing at h -1.0 (the concrete steps on through the front yard are landscaping).
PV_POST, POSTS, PT = 16.55, (5.40, 3.60, 0.35), 0.10
VS = VF + OFF                                                              # front skin plane
zf = Z(FL1)
gbox(por, PU0, PU1, VS, PV1, Z_BASE, zf - 0.10, BRICK, "NEW")                                # brick base
gbox(por, PU0 - 0.03, PU1 + 0.03, VS, PV1 + 0.03, zf - 0.10, zf, CONC, "NEWTD")            # porch floor / cap
SA, SB = 1.15, 2.85
for uc in POSTS:
    gbox(por, uc - PT, uc + PT, PV_POST - PT, PV_POST + PT, zf, Z(P_UP - 0.30), DARK, "SNEW")
    gbox(por, uc - PT, uc + PT, PV_POST - PT, PV_POST + PT, Z(P_UP), Z(porch_h(uc, PV_POST) - 0.25), DARK, "SNEW")
# beams: dark band over the upper floor slab edge (front + sides) and the porch-roof header
for (p0, p1) in (((PU0, PV1 + 0.02), (PU1, PV1 + 0.02)),):
    rail_box(por, p0, p1, Z(P_UP - 0.36), Z(P_UP + 0.04), 0.06, DARK)
for u in (PU0 - 0.02, PU1 + 0.02):
    rail_box(por, (u, VS), (u, PV1 + 0.05), Z(P_UP - 0.36), Z(P_UP + 0.04), 0.05, DARK)
zh0 = lambda u: Z(porch_h(u, PV1 - 0.15) - 0.25)                          # noqa: E731
gbox(por, PU0, PU1, PV_POST - 0.09, PV_POST + 0.09, zh0(PU1) - 0.22, zh0(PU1) - 0.005, DARK, "SNEWD")
for k in range(12):                                                        # rafter tails under the shed roof
    u = PU0 + 0.15 + (PU1 - PU0 - 0.30) * k / 11
    gbox(por_d, u - 0.03, u + 0.03, VS, PV1 - 0.02, Z(porch_h(u, PV1) - 0.25) - 0.12,
         Z(porch_h(u, PV1) - 0.25) - 0.005, DARK, "SEWD")
# upper parapet on the front: top + bottom rails and vertical boards (the ends are the board walls below)
zp0, zp1 = Z(P_UP), Z(P_UP + P_PAR)
VP = PV1 - 0.06
for p0, p1 in (((PU0 + 0.045, VP), (PU1 - 0.045, VP)),):
    rail_box(por, p0, p1, zp1 - 0.07, zp1, 0.12, DARK)
    rail_box(por, p0, p1, zp0, zp0 + 0.12, 0.06, DARK)
    slats(por_d, p0, p1, zp0 + 0.12, zp1 - 0.07, 0.14, 0.04, 0.03, DARK)
# lower rail: front SE of the stair and NW of the stair
zr1 = zf + P_RAIL
for p0, p1 in (((SB, PV_POST), (POSTS[0] - PT, PV_POST)), ((POSTS[2] + PT, PV_POST), (SA, PV_POST))):
    rail_box(por, p0, p1, zr1 - 0.06, zr1, 0.10, DARK)
    rail_box(por, p0, p1, zf + 0.06, zf + 0.12, 0.05, DARK)
    slats(por_d, p0, p1, zf + 0.12, zr1 - 0.06, 0.06, 0.07, 0.03, DARK)

# porch END WALLS (review, Street View from 5221 and 5219: both ends are closed full height with dark vertical boards on
# both levels, from the brick base / porch floor up to the porch-roof underside): a 0.03 m panel (collides) at
# PU0 + 0.03 / PU1 - 0.03 with 0.14 m boards and 0.04 m grooves on its outer face (detail)
PE_V0, PE_V1, PE_T, BD = VS + 0.02, PV1 - 0.06, 0.03, 0.02
for uc, out in ((PU0 + 0.03, -1), (PU1 - 0.03, 1)):
    pe_top = lambda v, uc=uc: Z(porch_h(uc, v) - 0.25) - 0.005               # noqa: E731  sloped roof underside
    u0, u1 = uc - PE_T / 2, uc + PE_T / 2
    for uu, sg in ((u0, -1), (u1, 1)):
        fxyz(por, [(uu, PE_V0, zf), (uu, PE_V1, zf), (uu, PE_V1, pe_top(PE_V1)), (uu, PE_V0, pe_top(PE_V0))], (sg, 0, 0), DARK)
    fxyz(por, [(u0, PE_V1, zf), (u1, PE_V1, zf), (u1, PE_V1, pe_top(PE_V1)), (u0, PE_V1, pe_top(PE_V1))], (0, 1, 0), DARK)
    fxyz(por, [(u0, PE_V0, pe_top(PE_V0)), (u1, PE_V0, pe_top(PE_V0)), (u1, PE_V1, pe_top(PE_V1)), (u0, PE_V1, pe_top(PE_V1))],
         (0, 0, 1), DARK)
    ub0, ub1 = (u1, u1 + BD) if out > 0 else (u0 - BD, u0)
    L = PE_V1 - PE_V0
    n = int((L + 0.04) / 0.18)
    st = (L - 0.14) / (n - 1)
    for k in range(n):
        va = PE_V0 + k * st
        gbox(por_d, ub0, ub1, va, va + 0.14, zf + 0.01, pe_top(va + 0.14) - 0.01, DARK, "SNE" if out > 0 else "SNW")
    # the slab-edge band crosses the boards at the upper floor (the existing side beams stay outside)

# wooden stair (head-on: ~11 risers, grey-painted treads between pale skirt boards with a rail and balusters)
LAND = -1.00
n_st = 11
rise, run = (FL1 - LAND) / n_st, 0.26
for k in range(1, n_st):
    v0 = PV1 + run * (k - 1)
    gbox(por, SA, SB, v0, v0 + run, Z(min(gz(SA, v0), gz(SB, v0))) - 0.30, Z(FL1 - rise * k), CONC, "NEWT")
V_FOOT = PV1 + run * (n_st - 1)
gbox(por, SA - 0.30, SB + 0.30, V_FOOT, V_FOOT + 1.10, Z(gz(2.0, V_FOOT + 0.5)) - 0.40, Z(LAND), CONC, "SNEWT")
WOOD = CONC        # weathered tan-grey stair wood (Street View); 8 / 8 material slots, so the closest grey


def flat_rail(mb, uu, va, za, vb, zb, wd, th, m):
    """sloped flat cap rail along v at u = uu: width wd across u, thickness th"""
    a0, a1 = uu - wd / 2, uu + wd / 2
    fxyz(mb, [(a0, va, za), (a1, va, za), (a1, vb, zb), (a0, vb, zb)], (0, -(zb - za), vb - va), m)       # top
    fxyz(mb, [(a0, va, za - th), (a1, va, za - th), (a1, vb, zb - th), (a0, vb, zb - th)], (0, zb - za, -(vb - va)), m)
    for uu2, sg in ((a0, -1), (a1, 1)):
        fxyz(mb, [(uu2, va, za), (uu2, vb, zb), (uu2, vb, zb - th), (uu2, va, za - th)], (sg, 0, 0), m)
    fxyz(mb, [(a0, va, za), (a1, va, za), (a1, va, za - th), (a0, va, za - th)], (0, -1, 0), m)
    fxyz(mb, [(a0, vb, zb), (a1, vb, zb), (a1, vb, zb - th), (a0, vb, zb - th)], (0, 1, 0), m)


for uu in (SA - 0.03, SB + 0.03):                                      # skirt boards (sloped) + rail + balusters
    zt0, zt1 = Z(FL1) + 0.05, Z(LAND) + 0.05
    fxyz(por, [(uu, PV1, zt0), (uu, V_FOOT, zt1), (uu, V_FOOT, zt1 - 0.30), (uu, PV1, zt0 - 0.30)], (1 if uu > 2 else -1, 0, 0), WOOD)
    fxyz(por, [(uu, PV1, zt0), (uu, V_FOOT, zt1), (uu, V_FOOT, zt1 - 0.30), (uu, PV1, zt0 - 0.30)], (-1 if uu > 2 else 1, 0, 0), WOOD)
    sk = (zt0 - zt1) / (V_FOOT - PV1)                                  # skirt slope
    flat_rail(por, uu, PV1 - 0.10, zt0 + 0.89 + sk * 0.10, V_FOOT + 0.06, zt1 + 0.89 - sk * 0.06, 0.12, 0.04, WOOD)
    for k in range(0, n_st - 1):
        v = PV1 + 0.13 + run * k
        zb = Z(FL1 - rise * (k + 0.5)) + 0.03
        bar(por_d, (uu, v, zb), (uu, v, zb + 0.82), 0.018, WOOD)
    bar(por, (uu, V_FOOT + 0.10, zt1), (uu, V_FOOT + 0.10, zt1 + 0.95), 0.045, WOOD)       # newel post
print("FRONT STAIR rise", round(rise, 3), "foot v", round(V_FOOT, 2), "ground", round(gz(2.0, V_FOOT), 2))

# FRONT-YARD STEPS (review: the landing's front edge stood 0.29-0.43 m over the ground, more than the player's 0.36 m
# step, and nothing modelled the real concrete steps with a pipe handrail through the front yard). steps_probe.py: the
# DEM falls from h -1.04..-1.29 at v 20.4 to -3.64 at v 25.0 and levels at the sidewalk -3.65..-3.75 from v 25.5.
# 14 equal risers from the landing (h -1.00, v 20.40) to the sidewalk at v 25.30; each tread block reaches 0.3 m into
# the ground; a dark pipe handrail on the NW side.
FY_V0, FY_V1, FY_H1 = V_FOOT + 1.10, 25.30, -3.64
FY_N = 14
fy_rise, fy_run = (LAND - FY_H1) / FY_N, (FY_V1 - FY_V0) / FY_N
for k in range(1, FY_N):
    v0 = FY_V0 + fy_run * (k - 1)
    g = min(gz(u, v) for u in (SA, SB) for v in (v0, v0 + fy_run))
    gbox(por, SA, SB, v0, v0 + fy_run, Z(min(g, LAND - fy_rise * k)) - 0.30, Z(LAND - fy_rise * k), CONC, "NEWT")
UH = SA - 0.10                                                             # NW pipe handrail: posts + rail at 0.9 m
for f in (0.04, 0.5, 0.96):
    v = FY_V0 + (FY_V1 - FY_V0) * f
    k = min(max(int((v - FY_V0) / fy_run) + 1, 1), FY_N - 1)
    zb = Z(LAND - fy_rise * k)
    bar(por_d, (UH, v, Z(min(gz(UH, v), LAND - fy_rise * k)) - 0.2), (UH, v, zb + 0.92), 0.025, DARK)
bar(por_d, (UH, FY_V0 + (FY_V1 - FY_V0) * 0.04, Z(LAND - fy_rise * 1) + 0.92),
    (UH, FY_V0 + (FY_V1 - FY_V0) * 0.96, Z(LAND - fy_rise * (FY_N - 1)) + 0.92), 0.022, DARK)
print("YARD STEPS rise", round(fy_rise, 3), "run", round(fy_run, 3))

# ================================================================== REAR PORCH (lidar: roof deck 6.71 with a railing to 7.56,
# upper floor 3.86, stair landing 3.3 at u 1.8-2.9, v -2.45..-1.1; ASSUMED: dark wood posts like the front, railings
# with balusters, the stair turning NW from the landing down to the yard)
RPT, GT = 0.09, 0.12
for uc in (RU0 + RPT, (RU0 + RU1) / 2, RU1 - RPT):
    vc = RV0 + RPT
    g = Z(gz(uc, vc)) - 0.15
    gbox(rp, uc - RPT, uc + RPT, vc - RPT, vc + RPT, g, Z(R_UP - 0.30), DARK, "SNEW")
    gbox(rp, uc - RPT, uc + RPT, vc - RPT, vc + RPT, Z(R_UP), Z(R_DECK - 0.30), DARK, "SNEW")
for (z0, z1, gapu) in ((Z(R_UP), Z(R_UP + 0.95), (RU0, RU0 + 1.00)), (Z(R_DECK), Z(R_DECK + 0.88), None)):
    runs = []
    if gapu:
        runs.append(((gapu[1], RV0 + 0.04), (RU1 - 0.04, RV0 + 0.04)))
    else:
        runs.append(((RU0 + 0.04, RV0 + 0.04), (RU1 - 0.04, RV0 + 0.04)))
    v_end = VR - OFF if gapu else EAVE_R - GT - 0.03       # the deck rails stop short of the main-roof eave
    runs += [((RU0 + 0.04, RV0 + 0.04), (RU0 + 0.04, v_end)), ((RU1 - 0.04, RV0 + 0.04), (RU1 - 0.04, v_end))]
    for p0, p1 in runs:
        rail_box(rp, p0, p1, z1 - 0.06, z1, 0.10, DARK)
        rail_box(rp_d, p0, p1, z0 + 0.06, z0 + 0.11, 0.05, DARK)
        slats(rp_d, p0, p1, z0 + 0.11, z1 - 0.06, 0.04, 0.09, 0.04, DARK)
# deck edge fascia (dark band over the massing slabs' rear edge)
for zt in (R_UP, R_DECK):
    rail_box(rp, (RU0, RV0 - 0.02), (RU1, RV0 - 0.02), Z(zt - 0.34), Z(zt + 0.03), 0.05, DARK)
# stair: two steps down off the upper porch to the landing (3.32), then the run NW (-u) to the yard
L_H = 3.32
for k, (v0, v1) in enumerate(((RV0 - 0.27, RV0), (RV0 - 0.54, RV0 - 0.27))):
    zt = Z(R_UP - (R_UP - L_H) * (k + 1) / 3)
    gbox(rp, RU0, RU0 + 1.00, v0, v1, zt - 0.05, zt, CONC, "SNEWT")
LV0, LV1 = -2.45, RV0 - 0.54
gbox(rp, RU0, RU0 + 1.00, LV0, LV1, Z(L_H) - 0.25, Z(L_H), CONC)
for (uc, vc) in ((RU0 + 0.95, LV0 + 0.05), (RU0 + 0.05, LV0 + 0.05)):
    bar(rp, (uc, vc, Z(gz(uc, vc)) - 0.1), (uc, vc, Z(L_H) - 0.25), 0.05, DARK)
g_foot = max(gz(RU0 - 2.2, (LV0 + LV1) / 2), gz(RU0 - 2.2, LV0))
n_r = max(int(round((L_H - g_foot) / 0.18)), 2)
r_rise = (L_H - g_foot) / n_r
for k in range(1, n_r):
    u1 = RU0 - 0.26 * (k - 1)
    zt = Z(L_H - r_rise * k)
    gbox(rp, u1 - 0.26, u1, LV0 + 0.05, LV1 - 0.05, zt - 0.05, zt, CONC, "SNEWTD")
U_FOOT = RU0 - 0.26 * (n_r - 1)
for vv in (LV0 + 0.03, LV1 - 0.03):
    bar(rp, (RU0, vv, Z(L_H) - 0.10), (U_FOOT, vv, Z(g_foot) - 0.05), 0.04, DARK)                  # stringers
    bar(rp_d, (RU0, vv, Z(L_H) + 0.88), (U_FOOT + 0.1, vv, Z(g_foot) + 0.90), 0.025, DARK)          # handrails
    bar(rp_d, (U_FOOT + 0.1, vv, Z(g_foot)), (U_FOOT + 0.1, vv, Z(g_foot) + 0.92), 0.03, DARK)
for p0, p1 in (((RU0 + 0.04, LV0 + 0.03), (RU0 + 0.97, LV0 + 0.03)), ((RU0 + 0.97, LV0 + 0.03), (RU0 + 0.97, LV1))):
    rail_box(rp_d, p0, p1, Z(L_H) + 0.86, Z(L_H) + 0.92, 0.05, DARK)
    slats(rp_d, p0, p1, Z(L_H), Z(L_H) + 0.86, 0.04, 0.09, 0.04, DARK)
print("REAR STAIR risers", n_r, "foot u", round(U_FOOT, 2), "ground", round(g_foot, 2))

# ================================================================== ROOFS: gutters, chimney caps, a plumbing vent
zE = Z(front_h(EAVE_F))
gbox(rd, RAKE_NW, RAKE_SE, EAVE_F, EAVE_F + GT, zE - 0.19, zE - 0.04, WHITE, "SNEWD")      # front K-gutter
zR = Z(rear_h(EAVE_R))
for u0, u1 in ((RAKE_NW, RU0), (RU1, RAKE_SE)):            # rear K-gutter (none where the roof deck meets the eave)
    gbox(rd, u0, u1, EAVE_R - GT, EAVE_R, zR - 0.19, zR - 0.04, WHITE, "SNEWD")
zP = Z(porch_h(2.9, PV1))
gbox(rd, PU0, PU1, PV1, PV1 + GT, zP - 0.20, zP - 0.03, WHITE, "SNEWD")                  # porch-roof gutter
for nm, u0, u1, v0, v1, top_h, _sl in CHIMNEYS:                          # corbelled top course + cap + flue
    zt = Z(top_h)
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, zt - 0.32, zt - 0.20, BRICK)
    gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, zt, zt + 0.06, CONC, "SNEWT")
    # (no flue tiles: Street View shows the SE top plain, and the lidar max over the footprint is 31.62)
gbox(rd, 6.55, 6.65, 4.0, 4.1, Z(rear_h(4.0)) - 0.05, Z(rear_h(4.1)) + 0.40, DARK, "SNEWT")   # plumbing vent (ASSUMED)

for mb, name, cn, cm in ((por, "F_Porch", "PORCH", 1), (por_d, "F_Porch_detail", DETAIL, 0),
                         (rp, "F_RearPorch", "REARPORCH", 1), (rp_d, "F_RearPorch_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
    if mb.f:
        ob = bpy.data.objects.new(name, mb.mesh(name))
        coll(cn).objects.link(ob)
        if not cm:
            ob["cm_collide"] = 0

# ================================================================== signs: the house numbers painted vertically on the
# lower porch posts (head-on: "5220" on the middle post beside the 5220 door, "5218" on the NW corner post)
for i, (uc, text) in enumerate(((POSTS[1], "5\n2\n2\n0"), (POSTS[2], "5\n2\n1\n8")), 1):
    sg = MB()
    gbox(sg, uc - 0.07, uc + 0.07, PV_POST + PT, PV_POST + PT + 0.012, Z(FL1 + 0.85), Z(FL1 + 1.75), DARK)
    name = f"SIGN_{i}"
    ob = bpy.data.objects.new(name, sg.mesh(name))
    coll("SIGN_DETAIL").objects.link(ob)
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
