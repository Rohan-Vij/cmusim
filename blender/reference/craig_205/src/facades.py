# 205 S. Craig St. (CMU, map code 2SC; OSM way/172944549): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_205.blend \
#       --python blender/reference/craig_205/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_205_MASSING incl. the entrance recess; no verify / save), 2. rebuilds every
# other child collection of CRAIG_205 (FACADE_W / N / E, ENTRY, ROOFS, TRIM_DETAIL, RAIL_DETAIL, SIGN_DETAIL),
# 3. box UVs, 4. stats, lidar check, save.
# Every detailed wall gets a skin OFF proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Helpers (MB, Wall, skin, gbox, gprism,
# bar, box_uvs) follow devonshire_1011/src/facades.py.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026, pano B6uiMNLp1wo66XhBBuBy5g (in front of 200 S Craig, camera at grid v ~148.9), heading 85:
#     the storefront addition head-on. Scale 69 px/m at the storefront, 62-68 px/m higher up (the face is 7.60 m wide).
#     N to S: a buff-brick N pier (0.55 m) from the sidewalk to the cladding; a 4 x 4 storefront window (light grey
#     frames, v 152.60..148.60, sill ~6.95 over a buff-brick base, head 10.0); the recessed entrance (v 148.60..146.40:
#     a narrow glazed sidelight, a red panel with "205", a glass door in a dark red frame, red reveals) under a dark
#     canopy with "Carnegie Mellon University" in white letters on its fascia (~10.1); the buff-brick S pier
#     (v 146.40..145.55) rising to the cornice. Upper storey (10.05-13.75): red vertical-board cladding with a ribbon
#     window (v 152.33..147.47, z 11.90-13.15; 4 lights wide, a transom bar at ~12.40, black frames). A dark cornice
#     band (13.75-14.32), then a light metal picket railing on the roof edge with a row of coloured diamond panels
#     (N to S: blue, red, red, orange, peach, green, green, blue, blue). A ramp with a light metal handrail runs along the
#     storefront from the N end to the entrance.
#   Street View Sep 2026, pano 5UmyRvj9aM2WVCXVyCvElA (in front of 201 S Craig), heading 130: the addition's N side:
#     plain buff brick, the cornice band and the railing (with diamonds) continue along it, the red cladding wraps only
#     ~0.3 m round the NW corner, one dark-framed upper window ~0.9-1.8 m from the street corner, two small glass-block
#     lights just above the ground in the middle. The main house's red brick N wall shows behind, over the gap to 203.
#   Street View Sep 2026, pano KVnCdWYCXabL7d6R5pYEtA (209 S Craig), heading 40: 207 (Crepes Parisiennes) hides the
#     addition's S side and the house's S wall completely.
#   Google 3D (massing pass): grey front-gable face with a white-trimmed attic window over the addition roof; slate
#     roofs, white trim. The house's own walls are hidden from the street except the N wall in the gap: their windows
#     (and the rear door) are ASSUMED (1-over-1 sashes with stone sills / lintels, floors at ~7.4 and ~10.9, like the
#     twin 203) and marked below.
# Frames: G = building grid (massing.py): u east (away from the street), v north, TH = +4.957 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_205", "CRAIG_205"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
DEM = MS["dem"]
Z_BASE = MS["Z_BASE"]
AU0, AU1, AV0, AV1 = MS["ADD"]                      # -266.15 / -260.12 / 145.55 / 153.15
MU0, MU1, MV0, MV1 = MS["MAIN_WALL"]                # -260.13 / -245.95 / 145.95 / 152.35
ZW, ZE = MS["ADD_ROOF_Z"]                           # 14.17 / 14.07
Z_COP = MS["ADD_COPING_Z"]                          # 14.32
EV0, EV1 = MS["ENTRY_V"]                            # 146.40 / 148.60
ENTRY_D, ENTRY_HEAD = MS["ENTRY_D"], MS["ENTRY_HEAD"]
AR0 = AU0 + ENTRY_D                                 # door plane, u -265.50
Z_SOFFIT = MS["Z_SOFFIT"]
zS, zN = MS["zS"], MS["zN"]
ZES, ZEN = zS(MS["EAVE_S_V"]), zN(MS["EAVE_N_V"])   # 14.88 / 14.96
EAVE_N_V = MS["EAVE_N_V"]
FG_EAVE_S_V, FG_RIDGE_V, FG_RIDGE_Z = MS["FG_EAVE_S_V"], MS["FG_RIDGE_V"], MS["FG_RIDGE_Z"]
FG_RAKE_U = MS["FG_RAKE_U"]
CROSS = MS["CROSS"]

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
Z_CLAD, Z_CORN = 10.05, 13.75   # red cladding from the storefront head to the cornice band (head-on view)
SF = (0.55, 4.55, 6.95, 10.00)  # storefront window (s from the N corner; sill, head)
RIB = (0.82, 6.07, 11.90, 13.15, 12.40)   # ribbon window s0, s1, sill, head, transom bar (review: S end at s 6.07)
FF = 6.62                       # entrance floor / ramp landing (sidewalk 6.23 at the S end, 6.42 at the N end)
FFR = 7.40                      # house first floor (twin 203: steps up to a raised first floor), rear door sill
GR = (8.00, 10.15)              # house 1st-floor sashes (ASSUMED, as 203)
UP = (11.35, 13.50)             # house 2nd-floor sashes (ASSUMED)

BRICK, BUFF, SLATE, WHITE = "MAT_BrickRed", "MAT_BuffBrick", "MAT_Slate", "MAT_TrimWhite"
MEMB, DARK = "MAT_RoofMembrane", "MAT_TrimDark"
SIDING = "MAT_SidingWhite"            # massing.py (shared value): gable faces
GLASS, SILVER, CLAD, CONC = "MAT_Glass", "MAT_MullionSilver", "MAT_CladdingRed", "MAT_Concrete"
DIAMONDS = {"B": "MAT_DiamondBlue", "R": "MAT_DiamondRed", "O": "MAT_DiamondOrange", "G": "MAT_DiamondGreen"}


def dem_at(x, y):
    nx, ny, x0, y0, c, z = DEM["nx"], DEM["ny"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
    fx, fy = (x - x0) / c, (y - y0) / c
    i, j = max(0, min(nx - 2, int(fx))), max(0, min(ny - 2, int(fy)))
    tx, ty = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    a, b = z[j * nx + i], z[j * nx + i + 1]
    cc, d = z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty


def gz(u, v):
    return dem_at(*G(u, v))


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


# ------------------------------------------------------------------ materials (shared names / values)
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # shared glazing value
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)                # shared: storefront frames, railings, handrails
mat(CLAD, (0.50, 0.10, 0.12), 0.6)                        # red vertical-board cladding, entrance reveals (head-on)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # shared: ramp, stoop, sills, lintels
for k, rgb in (("B", (0.10, 0.25, 0.70)), ("R", (0.75, 0.10, 0.10)), ("O", (0.90, 0.45, 0.15)),
               ("G", (0.10, 0.55, 0.25))):
    mat(DIAMONDS[k], rgb, 0.3, cull=False)                # coloured diamond panels in the roof railing
assert all(n in bpy.data.materials for n in (BRICK, BUFF, SLATE, WHITE, MEMB, DARK, SIDING))     # massing.py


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

    def uv(s, sc, w=0.0):
        a, b = s.a, s.b
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        tu, tv = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        return a[0] + tu * sc + tv * w, a[1] + tv * sc - tu * w

    def ground(s, sc, w=0.8):
        return gz(*s.uv(sc, w))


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


def sign(wall, name, text, s0, s1, w0, w1, z0, z1, m):
    """flat SIGN_<n> panel on a wall (front, top, bottom and ends; no back face): the runtime draws `text` on it"""
    sg = MB()
    sg.box(s0, s1, w0, w1, z0, z1, m, "FTDLR")
    ob = bpy.data.objects.new(name, sg.mesh(name))
    coll("SIGN_DETAIL").objects.link(ob)
    if wall is not None:
        ob.matrix_world = wall.M
    ob["text"] = text
    ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ skin with holes under an arbitrary top line
def skin(W, s0, s1, z0, top_fn, m, breaks=(), w_out=OFF, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, stepped[, w_in[, reveal material]]]) cut out and revealed back to the
    hole's w_in (default w_in). A stepped hole (a door) gets no bottom reveal. Holes outside z0..top are ignored."""
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    H = []
    for h in (W.holes if holes is None else holes):
        a, b, za, zb = h[:4]
        stepped = len(h) > 4 and bool(h[4])
        hw = h[5] if len(h) > 5 and h[5] is not None else w_in
        hm = h[6] if len(h) > 6 and h[6] is not None else m
        if b <= s0 + 1e-4 or a >= s1 - 1e-4:
            continue
        ztop = min(top_fn(max(a, s0)), top_fn(min(b, s1)))
        if zb <= z0 + 1e-4 or za >= ztop - 1e-4:
            continue
        H.append((max(a, s0), min(b, s1), max(za, z0), min(zb, ztop),
                  [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or stepped, zb > ztop + 1e-6], hw, hm))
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
            P = [(sa, w_out, z), (sb, w_out, z), (sb, w_out, max(tb, z)), (sa, w_out, max(ta, z))]
            mb.face(P, (0, 1, 0), m)
    for (a, b, za, zb, clip, hw, hm) in H:
        if not clip[0]:
            mb.rect_s(a, hw, w_out, za, zb, 1, hm)
        if not clip[1]:
            mb.rect_s(b, hw, w_out, za, zb, -1, hm)
        if not clip[2]:
            mb.rect_z(a, b, hw, w_out, za, 1, hm)
        if not clip[3]:
            mb.rect_z(a, b, hw, w_out, zb, -1, hm)


# ------------------------------------------------------------------ openings
def grid_frame(W, a, b, za, zh, cols, rows, m, fw=0.06, d0=GW, d=0.06, row_z=None):
    """window frame on the glass plane: outer frame fw wide, cols-1 mullions, rows-1 transoms (or bars at row_z)"""
    d1 = d0 + d
    W.db.box(a, b, d0, d1, zh - fw, zh, m, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, m, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, m, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, m, "FL")
    for k in range(1, cols):
        x = a + (b - a) * k / cols
        W.db.box(x - fw / 2, x + fw / 2, d0, d1, za + fw, zh - fw, m, "FLR")
    zs = row_z if row_z is not None else [za + (zh - za) * k / rows for k in range(1, rows)]
    for z in zs:
        W.db.box(a + fw, b - fw, d0, d1 - 0.005, z - fw / 2, z + fw / 2, m, "FTD")


def sash11(W, a, b, za, zh, m=WHITE, d0=GW):
    """white 1-over-1 double-hung: frame and meeting rail"""
    grid_frame(W, a, b, za, zh, 1, 2, m, fw=0.07, d0=d0, d=0.05)


def house_window(W, sc, width, za, zh, stone=True):
    """1-over-1 sash in a punched opening; stone sill and lintel (ASSUMED, as the twin 203)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash11(W, a, b, za, zh)
    if stone:
        W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.06, za - 0.09, za, CONC, "FTDLR")
        W.mb.box(a - 0.10, b + 0.10, 0.0, OFF + 0.03, zh, zh + 0.22, CONC, "FTDLR")


def gable_window(W, sc, width, za, zh, w_glass=GW, w_out=OFF, lights=1):
    """white-trimmed attic window in a gable: glass, sash(es), casing, sill; lights=2 is a pair with a centre mullion"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, w_glass, 1, GLASS)
    if lights == 2:
        sash11(W, a, sc - 0.05, za, zh, d0=w_glass)
        sash11(W, sc + 0.05, b, za, zh, d0=w_glass)
        W.db.box(sc - 0.05, sc + 0.05, w_glass, w_out + 0.025, za, zh, WHITE, "FLR")
    else:
        sash11(W, a, b, za, zh, d0=w_glass)
    W.db.box(a - 0.09, a, w_out, w_out + 0.025, za, zh + 0.09, WHITE, "FTLR")
    W.db.box(b, b + 0.09, w_out, w_out + 0.025, za, zh + 0.09, WHITE, "FTLR")
    W.db.box(a - 0.09, b + 0.09, w_out, w_out + 0.03, zh, zh + 0.11, WHITE, "FTDLR")
    W.db.box(a - 0.08, b + 0.08, w_glass, w_out + 0.06, za - 0.07, za, WHITE, "FTDLR")


def rake(W, s0, z0, s1, z1, w, m=WHITE, depth=0.20):
    """white rake board under a gable's roof line, from (s0, z0) to (s1, z1) at w"""
    W.db.face([(s0, w, z0 - depth), (s1, w, z1 - depth), (s1, w, z1), (s0, w, z0)], (0, 1, 0), m)
    W.db.face([(s0, w - 0.03, z0 - depth), (s1, w - 0.03, z1 - depth), (s1, w, z1 - depth), (s0, w, z0 - depth)],
              (0, 0, -1), m)


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, OFF + 0.02, OFF + 0.10, z0, z1, m, "FTLR")


# ================================================================== ADDITION street (W) face
def facade_add_w():
    w = Wall("W_Add", (AU0, AV1), (AU0, AV0))                 # s = AV1 - v, outward -u (S. Craig St)
    L = w.L                                                    # 7.60
    S = lambda v: AV1 - v
    e0, e1 = S(EV1), S(EV0)                                    # entrance recess s 4.55..6.75
    s0, s1, za, zh = SF
    # storefront (head-on): 3 columns x 4 rows (~1.33 m lights; review: SV B6uiM h85, 5UmyR h125), light grey frames,
    # silver sill over the buff-brick base
    w.holes.append((s0, s1, za, zh, False, GW, SILVER))
    w.mb.rect_w(s0, s1, za, zh, GW, 1, GLASS)
    grid_frame(w, s0, s1, za, zh, 3, 4, SILVER, fw=0.07)
    w.mb.box(s0 - 0.03, s1 + 0.03, GW, OFF + 0.06, za - 0.06, za, SILVER, "FTDLR")
    # entrance recess: a void in the massing back to the door plane (ENTRY_D), red-painted reveals
    # (1 cm inside the massing notch so the red reveals never z-fight the notch faces)
    w.holes.append((e0 + 0.01, e1 - 0.01, Z_BASE - 0.05, ENTRY_HEAD - 0.01, True, -ENTRY_D + 0.005, CLAD))
    # ribbon window in the cladding: 4 lights, transom bar, black frames
    r0, r1, rza, rzh, rzt = RIB
    w.holes.append((r0, r1, rza, rzh, False, GW, CLAD))
    w.mb.rect_w(r0, r1, rza, rzh, GW, 1, GLASS)
    grid_frame(w, r0, r1, rza, rzh, 4, 2, DARK, fw=0.07, row_z=[rzt])
    w.mb.box(r0 - 0.04, r1 + 0.04, GW, OFF + 0.05, rza - 0.05, rza, DARK, "FTDLR")             # metal sill
    # skins: buff brick ground storey and S pier, red cladding above the storefront
    skin(w, -OFF, L + OFF, Z_BASE, Z_CLAD, BUFF)
    skin(w, -OFF, e1, Z_CLAD, Z_CORN, CLAD)
    skin(w, e1, L + OFF, Z_CLAD, Z_CORN, BUFF)
    # vertical-board battens on the cladding (head-on: narrow boards, ~0.25 m)
    x = 0.12
    while x < e1 - 0.08:
        if r0 - 0.05 < x < r1 + 0.05:
            w.db.box(x - 0.015, x + 0.015, OFF, OFF + 0.018, Z_CLAD, rza - 0.05, CLAD, "FLR")
            w.db.box(x - 0.015, x + 0.015, OFF, OFF + 0.018, rzh, Z_CORN, CLAD, "FLR")
        else:
            w.db.box(x - 0.015, x + 0.015, OFF, OFF + 0.018, Z_CLAD, Z_CORN, CLAD, "FLR")
        x += 0.25
    # storefront head trim between the glass and the cladding
    w.mb.box(-OFF, e1, OFF, OFF + 0.04, Z_CLAD - 0.05, Z_CLAD + 0.03, SILVER, "FTDLR")
    # dark cornice band (13.75-14.32) full width, round both corners
    w.mb.box(-OFF - 0.08, L + OFF + 0.08, 0.0, OFF + 0.08, Z_CORN, Z_COP, DARK, "FTDLR")
    emit(w, "W")

    # door plane at the back of the recess: sidelight | red panel ("205") | glass door in a dark red frame
    d = Wall("W_Door", (AR0, EV1), (AR0, EV0))                # s = EV1 - v
    Sd = lambda v: EV1 - v
    wo, wg = 0.04, 0.01
    sl0, sl1 = Sd(148.55), Sd(147.90)                          # sidelight
    dr0, dr1 = Sd(147.35), Sd(146.45)                          # door leaf
    d.holes.append((sl0, sl1, FF + 0.10, ENTRY_HEAD - 0.08, False, wg, SILVER))
    d.mb.rect_w(sl0, sl1, FF + 0.10, ENTRY_HEAD - 0.08, wg, 1, GLASS)
    grid_frame(d, sl0, sl1, FF + 0.10, ENTRY_HEAD - 0.08, 1, 3, SILVER, fw=0.06, d0=wg, d=0.05)
    d.holes.append((dr0, dr1, FF, ENTRY_HEAD - 0.08, True, wg, CLAD))
    d.mb.rect_w(dr0, dr1, FF, ENTRY_HEAD - 0.08, wg, 1, GLASS)
    zt = FF + 2.20                                             # door head; transom light above
    for x0, x1, z0, z1 in ((dr0, dr0 + 0.12, FF, zt), (dr1 - 0.12, dr1, FF, zt), (dr0, dr1, FF, FF + 0.25),
                           (dr0, dr1, zt - 0.10, zt + 0.06)):
        d.db.box(x0, x1, wg, wg + 0.05, z0, z1, CLAD, "FTDLR")
    grid_frame(d, dr0, dr1, zt + 0.06, ENTRY_HEAD - 0.08, 1, 1, CLAD, fw=0.06, d0=wg, d=0.04)
    d.db.box(dr0 + 0.16, dr0 + 0.19, wg + 0.05, wg + 0.10, FF + 0.80, FF + 1.30, SILVER, "FTDLR")   # pull handle
    skin(d, 0.0, d.L, FF - 0.02, ENTRY_HEAD, CLAD, w_out=wo, w_in=wg)
    sign(d, "SIGN_2", "205", Sd(147.80) + 0.0, Sd(147.45), wo, wo + 0.012, 9.10, 9.32, CLAD)   # review: top of the red panel
    emit(d, "W")


# ================================================================== ADDITION N side (faces the gap / 203's front yard)
def facade_add_n():
    w = Wall("N_Add", (AU1, AV1), (AU0, AV1))                 # s = AU1 - u, outward +v
    L = w.L                                                    # 6.03
    S = lambda u: AU1 - u
    a, b = S(-264.35), S(-265.25)                              # upper window 0.9-1.8 m from the street corner
    w.holes.append((a, b, 11.90, 13.40, False, GW, BUFF))
    w.mb.rect_w(a, b, 11.90, 13.40, GW, 1, GLASS)
    grid_frame(w, a, b, 11.90, 13.40, 1, 2, DARK, fw=0.07)
    w.mb.box(a - 0.05, b + 0.05, GW, OFF + 0.06, 11.82, 11.90, CONC, "FTDLR")
    for g0, g1 in ((2.13, 2.73), (3.83, 4.43)):                # glass-block lights at the base
        zg = w.ground((g0 + g1) / 2)
        z0, z1 = zg + 0.38, zg + 0.98
        w.holes.append((g0, g1, z0, z1, False, GW, BUFF))
        w.mb.rect_w(g0, g1, z0, z1, GW, 1, GLASS)
        grid_frame(w, g0, g1, z0, z1, 4, 4, SILVER, fw=0.03, d=0.03)
    cw = L - 0.30                                              # the cladding wraps ~0.3 m round the NW corner
    skin(w, 0.0, cw, Z_BASE, Z_CORN, BUFF)
    skin(w, cw, L + OFF, Z_BASE, Z_CLAD, BUFF)
    skin(w, cw, L + OFF, Z_CLAD, Z_CORN, CLAD)
    w.mb.box(cw - 0.01, L + OFF, OFF, OFF + 0.04, Z_CLAD - 0.05, Z_CLAD + 0.03, SILVER, "FTDLR")
    w.mb.box(0.0, L, 0.0, OFF + 0.08, Z_CORN, Z_COP, DARK, "FTDL")     # cornice band (meets the W band)
    emit(w, "N")


# ================================================================== MAIN HOUSE walls
def facade_main_n():
    w = Wall("N_Main", (MU1, MV1), (MU0, MV1))                 # s = MU1 - u, outward +v (gap to 203)
    L = w.L
    S = lambda u: MU1 - u
    for u in (-257.90, -252.75, -248.40):                       # ASSUMED bays (the middle one under the N cross gable)
        house_window(w, S(u), 0.90, *GR)
        house_window(w, S(u), 0.90, *UP)
    skin(w, -OFF, L + OFF - 0.02, Z_BASE, Z_SOFFIT, BRICK)
    downspout(w, 0.12, w.ground(0.12) - 0.05, Z_SOFFIT, m=WHITE)
    emit(w, "N")


def facade_main_e():
    w = Wall("E_Main", (MU1, MV0), (MU1, MV1))                 # s = v - MV0, outward +u (rear, behind the big tree)
    L = w.L
    S = lambda v: v - MV0
    for v in (147.30, 151.00):                                  # ASSUMED
        house_window(w, S(v), 0.90, *GR)
        house_window(w, S(v), 0.90, *UP)
    sd = S(149.15)                                              # back door (ASSUMED) on a concrete stoop
    a, b = sd - 0.45, sd + 0.45
    w.holes.append((a, b, FFR, FFR + 2.10, True))
    w.mb.rect_w(a, b, FFR, FFR + 2.10, GW, 1, WHITE)
    w.db.box(a + 0.15, b - 0.15, GW, GW + 0.01, FFR + 1.20, FFR + 1.95, GLASS, "F")
    w.mb.box(a - 0.10, b + 0.10, 0.0, OFF + 0.03, FFR + 2.10, FFR + 2.30, CONC, "FTDLR")
    skin(w, -OFF, L + OFF, Z_BASE, Z_SOFFIT, BRICK)
    for sc in (0.12, L - 0.12):
        downspout(w, sc, w.ground(sc) - 0.05, Z_SOFFIT, m=WHITE)
    emit(w, "E")


# ================================================================== GABLE faces (white siding, white rakes; N seam plain slate)
def lerp(p, q, x):
    return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])


def facade_front_gable():
    # the cap of M_FrontGable_Roof at u FG_RAKE_U, over the addition roof (white siding, white-trimmed paired window)
    wo = 0.04
    w = Wall("W_Gable", (FG_RAKE_U, EAVE_N_V), (FG_RAKE_U, FG_EAVE_S_V))   # s = EAVE_N_V - v, outward -u
    L = w.L
    pr = EAVE_N_V - FG_RIDGE_V
    pN, pR, pS = (0.0, ZEN), (pr, FG_RIDGE_Z), (L, ZES)

    def roof(s):
        return lerp(pN, pR, s) if s <= pr else lerp(pR, pS, s)

    # review: a paired 2-light attic window ~1.46 m wide (Google 3D W oblique), centred on the ridge. Head 16.12 (not
    # 16.35) so the casing stays under the rake boards at the pair's outer edges.
    gable_window(w, pr, 1.46, 15.10, 16.12, w_glass=0.01, w_out=wo, lights=2)
    # review: the gable face is white painted siding (SV 5UmyR h118 p28, Google 3D W oblique), from the soffit up
    skin(w, 0.0, L, Z_SOFFIT, lambda s: max(Z_SOFFIT, roof(s) - 0.20), SIDING, breaks=[pr],
         w_out=wo, w_in=0.01)
    rake(w, 0.0, ZEN, pr, FG_RIDGE_Z, wo + 0.02)
    rake(w, pr, FG_RIDGE_Z, L, ZES, wo + 0.02)
    w.db.box(-0.02, L + 0.02, 0.0, wo + 0.03, Z_SOFFIT + 0.22, Z_SOFFIT + 0.30, WHITE, "FTDLR")  # frieze board
    emit(w, "W")


def facade_cross_gables():
    for name, xu, xz, xsl, xv0, xv1 in CROSS:
        half = (xz - ZES) / xsl
        wo = 0.04
        if name.endswith("_S"):                                 # gable end on the S eave line, outward -v
            w = Wall("S_XGable", (xu - half, xv0), (xu + half, xv0))
            side = "S"
        else:                                                   # N gable end over the gap to 203, outward +v
            w = Wall("N_XGable", (xu + half, xv1), (xu - half, xv1))
            side = "N"
        L = w.L
        pa, pr, pb = (0.0, ZES), (L / 2, xz), (L, ZES)

        def roof(s, pa=pa, pr=pr, pb=pb):
            return lerp(pa, pr, s) if s <= pr[0] else lerp(pr, pb, s)

        if side == "S":
            # review: painted siding like the front gable; no attic window (it would sit wholly below 207's parapet
            # 16.4-16.6, 0.45 m away, and can never be seen)
            skin(w, 0.0, L, ZES, lambda s: max(ZES, roof(s) - 0.20), SIDING, breaks=[L / 2], w_out=wo, w_in=0.01)
            rake(w, 0.0, ZES, L / 2, xz, wo + 0.02)
            rake(w, L / 2, xz, L, ZES, wo + 0.02)
        else:
            # review: no real gable face here. The lidar ridge (17.4-17.8) runs on unbroken from v 152.5 to 155 into
            # 203's roof, so this is only the seam where 203's half begins (craig_203 starts at v 152.85 with no gable
            # face of its own). Plain slate, no window, no rakes.
            skin(w, 0.0, L, ZES, lambda s: max(ZES, roof(s) - 0.02), SLATE, breaks=[L / 2], w_out=0.01,
                 w_in=0.005)
        emit(w, side)


facade_add_w()
facade_add_n()
facade_main_n()
facade_main_e()
facade_front_gable()
facade_cross_gables()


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


def gprism(mb, top_pts, t, a0, a1, axis, m_top, m_bot, m_cap0, m_cap1):
    """slab of vertical thickness t under the polyline top_pts [(s, z), ...] (s = v for axis 'u', u for axis 'v'),
    extruded along `axis` from a0 to a1. Top faces m_top, underside m_bot, end caps m_cap0 (at a0) / m_cap1 (at a1)."""
    P = (lambda a, s, z: (a, s, z)) if axis == "u" else (lambda a, s, z: (s, a, z))
    ax = (1, 0, 0) if axis == "u" else (0, 1, 0)
    up = lambda s0, z0, s1, z1: (-(z1 - z0), s1 - s0)
    poly = list(top_pts) + [(s, z - t) for s, z in reversed(top_pts)]
    for k in range(len(top_pts) - 1):
        (s0, z0), (s1, z1) = top_pts[k], top_pts[k + 1]
        ns, nzz = up(s0, z0, s1, z1)
        if nzz < 0:
            ns, nzz = -ns, -nzz
        n3 = (0, ns, nzz) if axis == "u" else (ns, 0, nzz)
        fxyz(mb, [P(a0, s0, z0), P(a0, s1, z1), P(a1, s1, z1), P(a1, s0, z0)], n3, m_top)
        n3b = (0, -ns, -nzz) if axis == "u" else (-ns, 0, -nzz)
        fxyz(mb, [P(a0, s0, z0 - t), P(a0, s1, z1 - t), P(a1, s1, z1 - t), P(a1, s0, z0 - t)], n3b, m_bot)
    for s, z, sg in ((top_pts[0][0], top_pts[0][1], -1), (top_pts[-1][0], top_pts[-1][1], 1)):
        n3 = (0, sg, 0) if axis == "u" else (sg, 0, 0)
        fxyz(mb, [P(a0, s, z - t), P(a1, s, z - t), P(a1, s, z), P(a0, s, z)], n3, m_bot)
    fxyz(mb, [P(a0, s, z) for s, z in poly], tuple(-c for c in ax), m_cap0)
    fxyz(mb, [P(a1, s, z) for s, z in poly], ax, m_cap1)


def bar(mb, p0, p1, r, m):
    """square bar of half-width r between two grid points (u, v, z): four long faces + end caps"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized() * r
    e2 = d.cross(e1).normalized() * r
    C = [e1 + e2, e1 - e2, -e1 - e2, -e1 + e2]
    for k in range(4):
        c0, c1 = C[k], C[(k + 1) % 4]
        fxyz(mb, [tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple((c0 + c1)), m)
    fxyz(mb, [tuple(b + c) for c in C], tuple(d), m)
    fxyz(mb, [tuple(a + c) for c in C], tuple(-d), m)


ent, ent_d, rf, rd, rl = MB(), MB(), MB(), MB(), MB()   # entry, entry detail, roofs, roof detail, railing detail

# ================================================================== ENTRY: canopy + sign, landing, ramp, handrail
UF = AU0 - OFF                                             # street skin plane, u -266.25
CAN_U = UF - 0.30                                          # canopy front (lidar ledge returns reach u -266.25)
gbox(ent, CAN_U, UF, 145.62, 148.75, 9.82, 9.98, DARK)                                 # canopy over the street
gbox(ent, UF, AR0, EV0, EV1, 9.82, ENTRY_HEAD, DARK, "SNTD")                           # ... and over the recess
gbox(ent, CAN_U, CAN_U + 0.06, 145.62, 148.75, 9.78, 10.16, DARK, "SNEWT")             # sign fascia
sg = MB()
gbox(sg, CAN_U - 0.02, CAN_U, 145.72, 148.65, 9.84, 10.14, DARK, "SNWTD")
ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
coll("SIGN_DETAIL").objects.link(ob)
ob["text"] = "Carnegie Mellon University"
ob["cm_collide"] = 0
gbox(ent_d, UF - 0.12, UF - 0.04, 145.95, 146.05, 9.70, 9.82, DARK, "SNEWD")          # downlight under the canopy
# landing in front of / inside the recess and the ramp along the storefront (head-on + NW oblique)
U_OUT = UF - 1.30
g_n = gz(U_OUT + 0.6, AV1)
gprism(ent, [(145.62, FF), (EV1 + 0.10, FF), (AV1 - 0.05, g_n + 0.02)], FF - 5.95, U_OUT, UF, "u", CONC, CONC, CONC,
       CONC)
gbox(ent, UF, AR0, EV0, EV1, FF - 0.40, FF, CONC, "T")                                  # recess floor
print("RAMP grade N", round(g_n, 2), "S", round(gz(U_OUT + 0.6, 145.8), 2), "FF", FF)


def ramp_z(v):
    return FF if v <= EV1 + 0.10 else FF + (g_n + 0.02 - FF) * (v - EV1 - 0.10) / (AV1 - 0.05 - EV1 - 0.10)


ur = U_OUT + 0.06
posts = [145.70, 147.20, 148.70, 150.20, 151.65, 153.05]
for v in posts:
    gbox(ent_d, ur - 0.025, ur + 0.025, v - 0.025, v + 0.025, ramp_z(v) - 0.05, ramp_z(v) + 0.95, SILVER, "SNEWT")
for v0, v1 in zip(posts, posts[1:]):
    for h in (0.92, 0.50):
        bar(ent_d, (ur, v0, ramp_z(v0) + h), (ur, v1, ramp_z(v1) + h), 0.02, SILVER)
gbox(ent_d, ur - 0.02, UF, 145.68, 145.72, FF + 0.90, FF + 0.94, SILVER, "SNEWTD")      # S end return to the pier

# rear stoop (ASSUMED) under the back door
g_r = gz(MU1 + 1.2, 149.15)
for k, (u0, u1) in enumerate(((MU1 + OFF, MU1 + 1.20), (MU1 + 1.20, MU1 + 1.50), (MU1 + 1.50, MU1 + 1.80))):
    ztop = FFR - 0.03 - k * (FFR - 0.03 - g_r) / 3
    gbox(ent, u0, u1, 148.45, 149.85, g_r - 0.25, ztop, CONC, "SNEWT")
print("REAR stoop grade", round(g_r, 2))

# ================================================================== ROOF RAILING on the addition (coloured diamonds)
RB, RT = Z_COP, 14.88                                      # lidar: W railing 14.69-14.90, S 14.84-14.94, N 14.9-15.3
rails = [  # (name, a, b, diamond colours from a to b)
    ("W", (AU0 + 0.10, AV1 - 0.10), (AU0 + 0.10, AV0 + 0.10), "BRROOGGBB"),
    ("N", (AU1 - 0.05, AV1 - 0.10), (AU0 + 0.10, AV1 - 0.10), "GBROGBR"),
    ("S", (AU0 + 0.10, AV0 + 0.10), (AU1 - 0.05, AV0 + 0.10), "BGORBGO"),
]
for side, a, b, cols in rails:
    w = Wall("Rail_" + side, a, b)
    L = w.L
    db = w.db
    n = max(2, math.ceil(L / 1.6))
    for k in range(n + 1):                                  # posts
        x = L * k / n
        db.box(x - 0.025, x + 0.025, -0.025, 0.025, RB, RT, SILVER, "FBTLR")
    db.box(0.0, L, -0.03, 0.03, RT - 0.04, RT, SILVER, "FBTD")                       # top rail
    db.box(0.0, L, -0.015, 0.015, RB + 0.08, RB + 0.11, SILVER, "FBTD")              # bottom rail
    x = 0.11
    while x < L - 0.05:                                     # pickets
        db.box(x - 0.008, x + 0.008, -0.008, 0.008, RB + 0.11, RT - 0.04, SILVER, "FBLR")
        x += 0.11
    zc, hd = (RB + 0.11 + RT - 0.04) / 2, 0.15              # diamonds (head-on: ~0.3 m across, mid-height)
    for k, cc in enumerate(cols):
        sc = L * (k + 0.5) / len(cols)
        pts = [(sc, 0.012, zc - hd), (sc + hd, 0.012, zc), (sc, 0.012, zc + hd), (sc - hd, 0.012, zc)]
        db.face(pts, (0, 1, 0), DIAMONDS[cc])
        db.face([(p[0], -0.012, p[2]) for p in pts], (0, -1, 0), DIAMONDS[cc])
    nm = f"F_Rail_{side}_detail"
    o = bpy.data.objects.new(nm, db.mesh(nm))
    coll("RAIL_DETAIL").objects.link(o)
    o.matrix_world = w.M
    o["cm_collide"] = 0

# ================================================================== ROOFS
# vent pipe / mast (lidar: one return at u -255.5, v 151, z 18.33, 1.2-1.5 m over the N slope)
gbox(rd, -255.54, -255.46, 150.96, 151.04, zN(151.0) - 0.10, 18.33, DARK, "SNEWT")
gbox(rd, -255.58, -255.42, 150.92, 151.08, zN(151.0) - 0.10, zN(151.0) + 0.12, DARK, "SNEWT")   # boot
# stainless flue with a 90-degree elbow cap (review: SV 5UmyR h118 p28, ~1 m over the N slope near the W end, just
# behind the addition's N railing; ~0.2 m diameter)


def tube(mb, p0, p1, r, m, n=8):
    """n-sided tube of radius r between grid points p0, p1 (u, v, z), with end caps"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized()
    e2 = d.cross(e1).normalized()
    C = [(e1 * math.cos(2 * math.pi * k / n) + e2 * math.sin(2 * math.pi * k / n)) * r for k in range(n)]
    for k in range(n):
        c0, c1 = C[k], C[(k + 1) % n]
        fxyz(mb, [tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple(c0 + c1), m)
    fxyz(mb, [tuple(b + c) for c in C], tuple(d), m)
    fxyz(mb, [tuple(a + c) for c in C], tuple(-d), m)


FLU_U, FLU_V, FLU_R = -259.50, 152.00, 0.10
zf = zN(FLU_V)
tube(rd, (FLU_U, FLU_V, zf - 0.10), (FLU_U, FLU_V, zf + 1.00), FLU_R, SILVER)
tube(rd, (FLU_U + FLU_R, FLU_V, zf + 1.00 - FLU_R), (FLU_U - 0.28, FLU_V, zf + 1.00 - FLU_R), FLU_R, SILVER)
print("FLUE roof", round(zf, 2), "top", round(zf + 1.0, 2))
# ridge caps: a thin slate-grey roll along the gable ridges
RW, RE = MS["RIDGE_W_U"], MS["RIDGE_E_U"]
RV, RZ = MS["RIDGE_V"], MS["RIDGE_Z"]
# (no cap on the main ridge: the massing ridge 18.60 already sits on the highest raw returns 18.45-18.58)
EW = MS["EAVE_W_U"]
fg_end = EW + (FG_RIDGE_Z - ZES) / (RZ - ZES) * (RW - EW)          # where the front-gable ridge meets the W hip
gbox(rf, FG_RAKE_U, fg_end, FG_RIDGE_V - 0.07, FG_RIDGE_V + 0.07, FG_RIDGE_Z - 0.10, FG_RIDGE_Z + 0.01, SLATE, "SNEWT")
for name, xu, xz, xsl, xv0, xv1 in CROSS:                          # each cross ridge dies into the main slope
    if name.endswith("_S"):
        va, vb = xv0, RV - (RZ - xz) / MS["SLOPE_S"]
    else:
        va, vb = RV + (RZ - xz) / MS["SLOPE_N"], xv1
    gbox(rf, xu - 0.07, xu + 0.07, va, vb, xz - 0.10, xz + 0.01, SLATE, "SNEWT")
# addition roof: no hatch or plant (the lidar roof is flat to 0.01 m: 235 returns, med |res| 0.010)

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
