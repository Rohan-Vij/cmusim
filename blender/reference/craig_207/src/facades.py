# 207 S. Craig St. / Crepes Parisiennes (OSM way/173057615, cmu:false): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_207.blend \
#       --python blender/reference/craig_207/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_207_MASSING; no verify / save), 2. rebuilds every other child collection of
# CRAIG_207 (FACADE_W / E / S, ENTRY, ROOFS, TRIM_DETAIL, RAIL_DETAIL, SIGN_DETAIL), 3. box UVs, 4. stats, lidar
# check, save.
# Every detailed wall gets a skin OFF proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Helpers (MB, Wall, skin, gbox, gprism,
# bar, tube, box_uvs) follow craig_205/src/facades.py.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026, pano bUm8Y_UYsBlHjLxVLgxNVQ (W kerb of S. Craig in front of 207), heading 85 and 100: the
#     street face head-on, ~60 px/m in the zoomed crop (face 5.74 m wide, the cornice bottom 13.20 as the datum).
#     N to S: a red downspout at the N corner; the storefront s 0.35..3.45 (six dark-green glazed leaves, each split by
#     a centre muntin, a transom row, a green kick rail, sill ~6.95 over a red-brick base and a stone water table), a
#     green fascia board over it (9.15-9.42); above it the sign "Crepes / PARISIENNES" (navy panel, light grey frame,
#     s 0.92..2.82, 9.50-10.42) under three blue gooseneck lamps; a black wall lantern and the navy menu board
#     ("Crepes / Panini / Espresso / French Tea / Pastries") on the pier; the door s 4.42..5.50 (glazed, multi-light,
#     transom) between green pilasters under a green entablature with a spread eagle in the frieze, a red awning strip on
#     top, "207" on the N pilaster. Second floor: three dark-green 2-over-2 sashes (sill 10.90, head 12.60) with cream
#     stone sills and lintels. Cream box cornice. Mansard: the white gabled dormer (green sash) between two small
#     white-framed skylights (s ~1.7 and ~3.8).
#   Street View Sep 2026, pano KVnCdWYCXabL7d6R5pYEtA (209 S. Craig), heading 40: the shared stoop. One landing in front
#     of the 207 and 209 doors; 207's steps run down to the N along the facade (black iron rail with a scroll on the
#     street edge), 209's down to the S (steel rail; 209 is not part of this model).
#   Rear (massing pass, Street View Zebina Way Nov 2020): the shed block's brick rear wall with a small high window and a
#     parapet stepping down to the N; the annex in tan siding with a door and a wall-mounted AC unit; a deck on its roof
#     with a weathered wood railing (lidar top ~12.0); two stainless kitchen exhaust stacks with mushroom caps.
# Frames: G = building grid (massing.py): u east (away from the street), v north, TH = +5.07 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_207", "CRAIG_207"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
DEM = MS["dem"]
Z_BASE = MS["Z_BASE"]
V_S, V_N = MS["V_S"], MS["V_N"]                      # 139.92 / 145.66
U_WALL, U_CORNICE = MS["U_WALL"], MS["U_CORNICE"]    # -265.98 / -266.32
Z_EAVE, Z_CORN_BOT = MS["Z_EAVE"], MS["Z_CORNICE_BOT"]   # 13.75 / 13.20
U_MANS_FOOT, U_MANS_TOP = MS["U_MANS_FOOT"], MS["U_MANS_TOP"]
z_main, z_shed = MS["z_main"], MS["z_shed"]
DV0, DV1 = MS["DORMER_V"]
DU0, DU1 = MS["DORMER_U"]
D_EAVE, D_RIDGE = MS["DORMER_EAVE"], MS["DORMER_RIDGE"]
U_SHED_REAR, V_SHED_N = MS["U_SHED_REAR"], MS["V_SHED_N"]
AU0, AU1, AV0, AV1, AZ = MS["ANNEX"]                 # -249.85 / -244.50 / 139.95 / 145.68 / 10.98
PU0, PU1, PV0, PV1, PZ = MS["PARAPET_N"]
CU0, CU1, CV0, CV1, CZ = MS["CHIMNEY"]
SPU0, SPU1, SPD = MS["SHED_PARAPET"]

OFF, GW = 0.12, 0.03            # skin / glass plane (w, m outward of the massing wall)
SF = (0.35, 3.45, 6.95, 9.15, 8.80)   # storefront s0, s1, sill, head, transom bar (head-on)
DOOR = (4.42, 5.50, 6.68, 9.05)       # front door opening s0, s1, sill (landing), head
FF = 6.68                             # landing / door sill: sidewalk 6.12-6.15 + 3 risers of ~0.18
UPW = (10.90, 12.60)                  # 2nd-floor sashes (sill, head)
UPC = (0.99, 2.93, 4.88)              # their centres (s = 145.66 - v; massing notes v 144.67, 142.73, 140.78)

BRICK, SLATE, MEMB, WHITE, TAN = "MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneDark", "MAT_TrimWhite", "MAT_SidingTan"
GLASS, GREEN, SILVER, DARK = "MAT_Glass", "MAT_WindowFrameGreen", "MAT_MullionSilver", "MAT_TrimDark"
CONC, NAVY, RED = "MAT_Concrete", "MAT_SignNavy", "MAT_AwningRed"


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


mat(GLASS, (0.10, 0.14, 0.18), 0.06, 0.25, cull=False)   # shared glazing value (dark punched / storefront glass)
mat(GREEN, (0.10, 0.22, 0.17), 0.5)                       # shared: dark-green storefront, sashes, door surround
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)                # shared: stainless exhaust stacks, AC unit, flashings
mat(DARK, (0.12, 0.10, 0.09), 0.8)                        # shared (= craig_205): black iron rail, lantern, eagle
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # shared: stoop, steps, water table, copings
mat(NAVY, (0.23, 0.33, 0.40), 0.5)                        # sign panels, menu board, the blue gooseneck lamps
#   (review L4: the SIGN_1 panel is a greyish slate blue ~#3a5464, not navy; the lamps read lighter too)
mat(RED, (0.50, 0.09, 0.09), 0.8)                         # shared: red awning strip over the door, downspout
assert all(n in bpy.data.materials for n in (BRICK, SLATE, MEMB, WHITE, TAN))     # massing.py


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

    def frustum(s, sc, wc, z_top, z_bot, r_top, r_bot, m):
        """4-sided lamp shade around (sc, wc): small square r_top at z_top, wide square r_bot at z_bot, closed"""
        T = [(sc - r_top, wc - r_top), (sc + r_top, wc - r_top), (sc + r_top, wc + r_top), (sc - r_top, wc + r_top)]
        B = [(sc - r_bot, wc - r_bot), (sc + r_bot, wc - r_bot), (sc + r_bot, wc + r_bot), (sc - r_bot, wc + r_bot)]
        for k in range(4):
            j = (k + 1) % 4
            mx, mw = (B[k][0] + B[j][0]) / 2 - sc, (B[k][1] + B[j][1]) / 2 - wc
            s.face([(*B[k], z_bot), (*B[j], z_bot), (*T[j], z_top), (*T[k], z_top)], (mx, mw, 0.3), m)
        s.face([(*p, z_top) for p in T], (0, 0, 1), m)
        s.face([(*p, z_bot) for p in B], (0, 0, -1), m)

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
    ob.matrix_world = wall.M
    ob["text"] = text
    ob["cm_collide"] = 0
    return ob


def frame_ring(db, s0, s1, z0, z1, w0, w1, bw, m):
    """a flat picture-frame border bw wide around the rectangle s0..s1 x z0..z1 (front + edges)"""
    db.box(s0 - bw, s1 + bw, w0, w1, z1, z1 + bw, m, "FTDLR")
    db.box(s0 - bw, s1 + bw, w0, w1, z0 - bw, z0, m, "FTDLR")
    db.box(s0 - bw, s0, w0, w1, z0, z1, m, "FLR")
    db.box(s1, s1 + bw, w0, w1, z0, z1, m, "FLR")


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
def grid_frame(W, a, b, za, zh, cols, rows, m, fw=0.06, d0=GW, d=0.06, row_z=None, mw=None):
    """window frame on the glass plane: outer frame fw wide, cols-1 mullions (mw wide), rows-1 transoms (or row_z)"""
    d1 = d0 + d
    mw = fw if mw is None else mw
    W.db.box(a, b, d0, d1, zh - fw, zh, m, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, m, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, m, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, m, "FL")
    for k in range(1, cols):
        x = a + (b - a) * k / cols
        W.db.box(x - mw / 2, x + mw / 2, d0, d1, za + fw, zh - fw, m, "FLR")
    zs = row_z if row_z is not None else [za + (zh - za) * k / rows for k in range(1, rows)]
    for z in zs:
        W.db.box(a + fw, b - fw, d0, d1 - 0.005, z - fw / 2, z + fw / 2, m, "FTD")


def sash22(W, sc, width, za, zh):
    """dark-green 2-over-2 double-hung sash in a punched opening, cream stone sill and lintel (head-on)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    zm = (za + zh) / 2
    grid_frame(W, a, b, za, zh, 1, 1, GREEN, fw=0.07, d=0.05, row_z=[zm])        # frame + meeting rail
    for z0, z1 in ((za + 0.07, zm - 0.035), (zm + 0.035, zh - 0.07)):             # one vertical bar per sash
        W.db.box(sc - 0.015, sc + 0.015, GW, GW + 0.04, z0, z1, GREEN, "FLR")
    W.mb.box(a - 0.07, b + 0.07, GW, OFF + 0.06, za - 0.10, za, WHITE, "FTDLR")   # stone sill
    W.mb.box(a - 0.10, b + 0.10, 0.0, OFF + 0.03, zh, zh + 0.24, WHITE, "FTDLR")  # stone lintel


# ================================================================== STREET (W) face, S. Craig St
def facade_w():
    w = Wall("W_Street", (U_WALL, V_N), (U_WALL, V_S))       # s = V_N - v, outward -u (S. Craig St)
    L = w.L                                                   # 5.74
    s0, s1, za, zh, zt = SF
    # storefront: six dark-green glazed leaves (each split by a centre muntin), a transom row, a green kick rail
    w.holes.append((s0, s1, za, zh, False, GW, GREEN))
    w.mb.rect_w(s0, s1, za, zh, GW, 1, GLASS)
    grid_frame(w, s0, s1, za, zh, 6, 1, GREEN, fw=0.08, mw=0.09, row_z=[zt])
    lw = (s1 - s0) / 6
    for k in range(6):
        x = s0 + lw * (k + 0.5)
        w.db.box(x - 0.017, x + 0.017, GW, GW + 0.045, za + 0.30, zt - 0.04, GREEN, "FLR")      # leaf muntin
        w.db.box(x - 0.017, x + 0.017, GW, GW + 0.045, zt + 0.04, zh - 0.08, GREEN, "FLR")      # transom muntin
    w.mb.box(s0, s1, GW, GW + 0.05, za, za + 0.30, GREEN, "FT")                                  # kick rail
    w.mb.box(s0 - 0.05, s1 + 0.05, GW, OFF + 0.05, za - 0.07, za, GREEN, "FTDLR")               # sill board
    # fascia board over the storefront (green, ~0.15 proud), a cap moulding
    w.mb.box(s0 - 0.10, s1 + 0.10, 0.0, OFF + 0.15, zh, 9.40, GREEN, "FTDLR")
    w.mb.box(s0 - 0.14, s1 + 0.14, 0.0, OFF + 0.20, 9.40, 9.46, GREEN, "FTDLR")
    # front door: glazed multi-light door + transom between green pilasters, entablature with the eagle, red awning
    d0, d1, dz0, dz1 = DOOR
    w.holes.append((d0, d1, dz0, dz1, True, GW, GREEN))
    w.mb.rect_w(d0, d1, dz0, dz1, GW, 1, GLASS)
    dt = 8.72                                               # door head / transom bar
    for x0, x1, z0, z1 in ((d0, d0 + 0.10, dz0, dz1), (d1 - 0.10, d1, dz0, dz1), (d0, d1, dz0, dz0 + 0.32),
                           (d0, d1, dt - 0.05, dt + 0.07), (d0, d1, dz1 - 0.06, dz1)):
        w.db.box(x0, x1, GW, GW + 0.06, z0, z1, GREEN, "FTDLR")
    dm = (d0 + d1) / 2                                      # 2 x 3 lights in the door glass
    w.db.box(dm - 0.02, dm + 0.02, GW, GW + 0.045, dz0 + 0.32, dt - 0.05, GREEN, "FLR")
    for k in (1, 2):
        z = dz0 + 0.32 + (dt - 0.05 - dz0 - 0.32) * k / 3
        w.db.box(d0 + 0.10, d1 - 0.10, GW, GW + 0.045, z - 0.02, z + 0.02, GREEN, "FTD")
    w.db.box(d0 + 0.14, d0 + 0.17, GW + 0.06, GW + 0.11, dz0 + 0.95, dz0 + 1.25, SILVER, "FTDLR")   # handle
    for p0, p1 in ((4.10, d0), (d1, L)):                    # pilasters: shaft, base, capital
        w.mb.box(p0, p1, 0.0, OFF + 0.10, dz0, dz1, GREEN, "FTLR")
        w.mb.box(p0 - 0.02, p1 + (0.02 if p1 < L else 0.0), 0.0, OFF + 0.13, dz0, dz0 + 0.24, GREEN, "FTLR")
        w.mb.box(p0 - 0.02, p1 + (0.02 if p1 < L else 0.0), 0.0, OFF + 0.13, dz1 - 0.16, dz1, GREEN, "FTDLR")
    e0 = 4.02
    w.mb.box(e0, L, 0.0, OFF + 0.13, dz1, 9.18, GREEN, "FTDL")             # architrave
    w.mb.box(e0, L, 0.0, OFF + 0.11, 9.18, 9.52, GREEN, "FDL")             # frieze
    w.mb.box(e0 - 0.06, L, 0.0, OFF + 0.26, 9.52, 9.68, GREEN, "FTDL")     # cornice
    em, ez = (d0 + d1) / 2, 9.35                                           # spread eagle in the frieze
    eagle = [(em - 0.26, ez + 0.02), (em - 0.10, ez + 0.10), (em - 0.03, ez + 0.06), (em, ez + 0.13),
             (em + 0.03, ez + 0.06), (em + 0.10, ez + 0.10), (em + 0.26, ez + 0.02), (em + 0.08, ez - 0.03),
             (em + 0.03, ez - 0.12), (em - 0.03, ez - 0.12), (em - 0.08, ez - 0.03)]
    w.db.face([(s, OFF + 0.13, z) for s, z in eagle], (0, 1, 0), DARK)
    # red awning strip on top of the entablature (sloping back to the wall)
    aw0, aw1, az0, az1 = OFF + 0.30, 0.0, 9.68, 9.98
    w.mb.face([(e0 - 0.06, aw0, az0), (L, aw0, az0), (L, aw1, az1), (e0 - 0.06, aw1, az1)], (0, 1, 1.4), RED)
    w.mb.face([(e0 - 0.06, aw0, az0 - 0.06), (L, aw0, az0 - 0.06), (L, aw0, az0), (e0 - 0.06, aw0, az0)], (0, 1, 0), RED)
    w.mb.face([(e0 - 0.06, aw1, az0 - 0.06), (e0 - 0.06, aw0, az0 - 0.06), (e0 - 0.06, aw0, az0),
               (e0 - 0.06, aw1, az1)], (-1, 0, 0), RED)
    # threshold under the door
    w.mb.box(d0, d1, 0.0, OFF + 0.03, FF - 0.06, FF + 0.02, CONC, "FTLR")
    # second floor: three 2-over-2 sashes
    for sc in UPC:
        sash22(w, sc, 1.00, *UPW)
    # brick skin, corner return at the N end (the gap to 205), stone water table
    skin(w, 0.0, L, Z_BASE, Z_CORN_BOT, BRICK)
    w.mb.rect_s(0.0, 0.0, OFF, Z_BASE, Z_CORN_BOT, -1, BRICK)
    w.mb.rect_s(L, 0.0, OFF, Z_BASE, Z_CORN_BOT, 1, BRICK)
    w.mb.box(0.0, L, 0.0, OFF + 0.03, Z_BASE, 6.42, CONC, "FTL")
    # cornice brackets under the box cornice at both ends, a bed moulding along it
    for b0, b1 in ((0.0, 0.22), (L - 0.22, L)):
        w.mb.box(b0, b1, OFF, U_WALL - U_CORNICE - 0.04, 12.88, Z_CORN_BOT, WHITE, "FDLR")
    w.mb.box(0.22, L - 0.22, OFF, OFF + 0.08, 13.08, Z_CORN_BOT, WHITE, "FDLR")
    for sc in (1.5, 3.2, 4.8):                               # review L2: three dark blocks in the soffit (s ~1.5/3.2/4.8)
        w.db.box(sc - 0.125, sc + 0.125, OFF + 0.08, U_WALL - U_CORNICE - 0.04, 13.06, Z_CORN_BOT - 0.005, DARK,
                 "FDLR")
    # N-corner downspout (red / copper) from the cornice gutter to the sidewalk
    w.db.box(0.04, 0.13, OFF + 0.02, OFF + 0.11, w.ground(0.08) - 0.05, Z_CORN_BOT, RED, "FLR")
    w.db.box(0.04, 0.13, OFF + 0.02, OFF + 0.30, w.ground(0.08), w.ground(0.08) + 0.08, RED, "FTLR")
    # SIGN_1: navy panel with a light grey frame over the storefront, three blue gooseneck lamps above it
    sign(w, "SIGN_1", "Cr\u00eapes\n^PARISIENNES", 0.92, 2.82, OFF, OFF + 0.08, 9.52, 10.40, NAVY)
    frame_ring(w.db, 0.92, 2.82, 9.52, 10.40, OFF, OFF + 0.10, 0.05, WHITE)
    for sc in (0.88, 1.87, 2.86):
        w.db.box(sc - 0.05, sc + 0.05, OFF, OFF + 0.03, 10.74, 10.92, NAVY, "FTDLR")        # wall plate
        w.db.box(sc - 0.015, sc + 0.015, OFF + 0.03, OFF + 0.36, 10.84, 10.87, NAVY, "FTDLR")   # arm
        w.db.box(sc - 0.015, sc + 0.015, OFF + 0.33, OFF + 0.36, 10.70, 10.84, NAVY, "FLR")   # neck
        w.db.frustum(sc, OFF + 0.345, 10.70, 10.54, 0.04, 0.13, NAVY)                       # shade
    # wall lantern (black) on the pier, SIGN_2 menu board, "207" on the N pilaster
    w.db.box(3.76, 3.84, OFF, OFF + 0.12, 8.58, 8.62, DARK, "FTDLR")
    w.db.box(3.73, 3.87, OFF + 0.10, OFF + 0.24, 8.36, 8.62, DARK, "FTDLR")
    sign(w, "SIGN_2", "Cr\u00eapes\nPanini\nEspresso\nFrench Tea\nPastries", 3.52, 4.04, OFF, OFF + 0.04,
         7.52, 8.28, NAVY)
    frame_ring(w.db, 3.52, 4.04, 7.52, 8.28, OFF, OFF + 0.06, 0.04, WHITE)
    sign(w, "SIGN_3", "207", 4.14, 4.40, OFF + 0.10, OFF + 0.115, 8.48, 8.66, GREEN)
    emit(w, "W")
    return w


# ================================================================== DORMER face (in the mansard)
def lerp(p, q, x):
    return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])


def facade_dormer():
    wo = 0.04
    w = Wall("W_Dormer", (DU0, DV1), (DU0, DV0))             # s = DV1 - v, outward -u
    L = w.L                                                   # 1.14
    pa, pr, pb = (0.0, D_EAVE), (L / 2, D_RIDGE), (L, D_EAVE)

    def roof(s):
        return lerp(pa, pr, s) if s <= L / 2 else lerp(pr, pb, s)

    a, b, za, zh = 0.20, L - 0.20, 14.02, 15.12               # one 1-over-1 green sash in white casing
    w.holes.append((a, b, za, zh, False, 0.01, WHITE))
    w.mb.rect_w(a, b, za, zh, 0.01, 1, GLASS)
    grid_frame(w, a, b, za, zh, 1, 2, GREEN, fw=0.06, d0=0.01, d=0.04)
    w.db.box(a - 0.08, a, wo, wo + 0.025, za, zh + 0.08, WHITE, "FTLR")
    w.db.box(b, b + 0.08, wo, wo + 0.025, za, zh + 0.08, WHITE, "FTLR")
    w.db.box(a - 0.08, b + 0.08, wo, wo + 0.03, zh, zh + 0.09, WHITE, "FTDLR")
    w.db.box(a - 0.07, b + 0.07, 0.01, wo + 0.06, za - 0.06, za, WHITE, "FTDLR")
    skin(w, 0.0, L, Z_EAVE + 0.10, lambda s: roof(s) - 0.12, WHITE, breaks=[L / 2], w_out=wo, w_in=0.01)
    for (s0, z0), (s1, z1) in ((pa, pr), (pr, pb)):           # rake boards under the slate
        w.db.face([(s0, wo + 0.02, z0 - 0.14), (s1, wo + 0.02, z1 - 0.14), (s1, wo + 0.02, z1), (s0, wo + 0.02, z0)],
                  (0, 1, 0), WHITE)
    emit(w, "W")


# ================================================================== REAR: shed block wall over the annex deck
def facade_shed_e():
    w = Wall("E_Shed", (U_SHED_REAR, V_S), (U_SHED_REAR, V_SHED_N))   # s = v - V_S, outward +u (Zebina Way)
    L = w.L
    ptop = lambda s: z_shed(V_S + s, -250.0) + SPD
    sc, ww, za, zh = 143.00 - V_S, 0.62, 12.90, 13.70          # small high window (SV Zebina Wy 2020), 1-over-1
    w.holes.append((sc - ww / 2, sc + ww / 2, za, zh))
    w.mb.rect_w(sc - ww / 2, sc + ww / 2, za, zh, GW, 1, GLASS)
    grid_frame(w, sc - ww / 2, sc + ww / 2, za, zh, 1, 2, WHITE, fw=0.06, d=0.05)
    w.mb.box(sc - ww / 2 - 0.06, sc + ww / 2 + 0.06, GW, OFF + 0.05, za - 0.08, za, CONC, "FTDLR")
    w.mb.box(sc - ww / 2 - 0.08, sc + ww / 2 + 0.08, 0.0, OFF + 0.02, zh, zh + 0.20, CONC, "FTDLR")
    skin(w, 0.0, L, AZ, ptop, BRICK, w_in=GW)
    w.mb.rect_s(L, 0.0, OFF, AZ, ptop(L), 1, BRICK)
    emit(w, "E")


# ================================================================== REAR ANNEX: tan siding (E face on Zebina Way, S face)
def laps(W, s0, s1, z0, z1, gaps=(), m=TAN, wo=0.03, step=0.20):
    """horizontal lap-siding shadow lines from z0 to z1, interrupted by (a, b, za, zb) openings"""
    z = z0 + step
    while z < z1 - 0.05:
        xs = [s0, s1]
        for a, b, za, zb in gaps:
            if za - 0.02 <= z <= zb + 0.02:
                xs = sorted(xs + [a - 0.06, b + 0.06])
        for xa, xb in zip(xs[::2], xs[1::2]):
            W.db.box(xa, xb, wo, wo + 0.022, z - 0.03, z, m, "FD")
        z += step


def facade_annex_e():
    w = Wall("E_Annex", (AU1, AV0), (AU1, AV1))               # s = v - AV0, outward +u
    L = w.L
    wo = 0.03
    # back door (ASSUMED position: SV Zebina Wy 2020 shows a door and an AC unit, details unresolved), on a step
    sd0, sd1 = 0.95, 1.90
    gd = w.ground((sd0 + sd1) / 2, 0.6)
    ds, dh = gd + 0.17, gd + 0.17 + 2.08
    w.holes.append((sd0, sd1, ds, dh, True, 0.008, WHITE))
    w.mb.rect_w(sd0 + 0.06, sd1 - 0.06, ds, dh - 0.06, 0.008, 1, WHITE)   # door slab, 8 mm off the massing face
    # review M1: the glass sits 15 mm proud of the slab (it shared the slab's plane before: z-fight)
    w.db.box(sd0 + 0.24, sd1 - 0.24, 0.008, 0.023, ds + 1.25, dh - 0.25, GLASS, "FTDLR")
    w.db.box(sd0 + 0.16, sd0 + 0.20, 0.008, 0.06, ds + 0.95, ds + 1.05, SILVER, "FTDLR")
    for x0, x1 in ((sd0 - 0.08, sd0), (sd1, sd1 + 0.08)):     # casing
        w.db.box(x0, x1, wo, wo + 0.025, ds, dh + 0.08, WHITE, "FTLR")
    w.db.box(sd0 - 0.08, sd1 + 0.08, wo, wo + 0.025, dh, dh + 0.08, WHITE, "FTDLR")
    w.mb.box(sd0 - 0.12, sd1 + 0.12, 0.0, 0.40, gd - 0.15, ds - 0.005, CONC, "FTLR")             # concrete step
    # wall-mounted AC unit
    w.mb.box(3.55, 4.35, wo, 0.55, 8.35, 8.95, SILVER, "FTDLR")
    w.db.box(3.60, 4.30, 0.55, 0.575, 8.42, 8.88, DARK, "FTDLR")     # grille, 25 mm proud (review M1 z-fight)
    gmin = min(w.ground(x, 0.6) for x in (0.2, L / 2, L - 0.2))
    skin(w, 0.0, L, Z_BASE, AZ, TAN, w_out=wo, w_in=0.005)
    w.mb.rect_s(0.0, 0.0, wo, Z_BASE, AZ, -1, TAN)
    w.mb.rect_s(L, 0.0, wo, Z_BASE, AZ, 1, TAN)
    laps(w, 0.0, L, gmin, AZ - 0.25, gaps=[(sd0, sd1, ds, dh + 0.08), (3.55, 4.35, 8.35, 8.95)])
    w.db.box(-0.02, L + 0.02, 0.0, wo + 0.04, AZ - 0.25, AZ, WHITE, "FTDLR")                   # fascia board
    emit(w, "E")


def facade_annex_s():
    s_from = -249.51                                          # 209's outline ends here; E of it the face is exposed
    w = Wall("S_Annex", (s_from, AV0), (AU1, AV0))            # s = u - s_from, outward -v (209's yard)
    L = w.L
    wo = 0.03
    gmin = min(w.ground(x, 0.6) for x in (0.2, L / 2, L - 0.2))
    skin(w, 0.0, L, Z_BASE, AZ, TAN, w_out=wo, w_in=0.005)
    laps(w, 0.0, L, gmin, AZ - 0.25)
    w.db.box(0.0, L + 0.02, 0.0, wo + 0.04, AZ - 0.25, AZ, WHITE, "FTDLR")
    emit(w, "S")


facade_w()
facade_dormer()
facade_shed_e()
facade_annex_e()
facade_annex_s()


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


def bar(mb, p0, p1, r, m, caps=True):
    """square bar of half-width r between two grid points (u, v, z): four long faces (+ end caps)"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized() * r
    e2 = d.cross(e1).normalized() * r
    C = [e1 + e2, e1 - e2, -e1 - e2, -e1 + e2]
    for k in range(4):
        c0, c1 = C[k], C[(k + 1) % 4]
        fxyz(mb, [tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple((c0 + c1)), m)
    if caps:
        fxyz(mb, [tuple(b + c) for c in C], tuple(d), m)
        fxyz(mb, [tuple(a + c) for c in C], tuple(-d), m)


def tube(mb, p0, p1, r, m, n=8, r1=None):
    """n-sided tube (or cone, radius r -> r1) between grid points p0, p1 (u, v, z), with end caps"""
    a, b = Vector(p0), Vector(p1)
    r1 = r if r1 is None else r1
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized()
    e2 = d.cross(e1).normalized()
    U = [(e1 * math.cos(2 * math.pi * k / n) + e2 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    A, B = [c * r for c in U], [c * r1 for c in U]
    for k in range(n):
        j = (k + 1) % n
        fxyz(mb, [tuple(a + A[k]), tuple(b + B[k]), tuple(b + B[j]), tuple(a + A[j])], tuple(U[k] + U[j]), m)
    if r1 > 1e-4:
        fxyz(mb, [tuple(b + c) for c in B], tuple(d), m)
    fxyz(mb, [tuple(a + c) for c in A], tuple(-d), m)


ent, ent_d, rf, rd, rl = MB(), MB(), MB(), MB(), MB()   # entry, entry detail, roofs, roof detail, railing detail

# ================================================================== ENTRY: the stoop (landing + steps running down to the N)
UF = U_WALL - OFF                                          # street skin plane, u -266.10
U_OUT = UF - 1.05                                          # street edge of the stoop
vs = lambda s: V_N - s
STEPS = [(3.95, FF), (3.62, FF - 0.18), (3.29, FF - 0.36)]  # (s where the tread starts, its top): 3 risers of 0.18
g_bot = gz(U_OUT + 0.5, vs(3.29))
gbox(ent, U_OUT, UF, V_S, vs(STEPS[0][0]), g_bot - 0.25, FF, CONC, "NEWT")           # landing (to the 209 line)
# review M3: the real stoop is one landing for 207 and 209. 209's half (to v 138.80, in front of its door) runs back to
# 209's procedural wall (OSM u -265.60) and steps down to the S with 3 risers of 0.18 (pano KVnCdWYCXabL7d6R5pYEtA h40)
U209 = -265.55
V209 = [(138.80, FF), (138.47, FF - 0.18), (138.14, FF - 0.36)]   # (v where the tread ends to the S, its top)
g209 = gz(U_OUT + 0.5, 138.0)
gbox(ent, U_OUT, U209, V209[0][0], V_S, g209 - 0.25, FF, CONC, "SWT")
for (va, za), (vb, _) in zip(V209[1:], V209[:-1]):
    gbox(ent, U_OUT, U209, va, vb, g209 - 0.25, za, CONC, "SWT")
print("STOOP 209 half to v", V209[0][0], "steps", [z for _, z in V209[1:]], "grade", round(g209, 2))
for (sa, za), (sb, _) in zip(STEPS[1:], STEPS[:-1]):
    gbox(ent, U_OUT, UF, vs(sb), vs(sa), g_bot - 0.25, za, CONC, "NEWT")
print("STOOP landing", FF, "steps", [z for _, z in STEPS[1:]], "grade at the bottom", round(g_bot, 2))
# black iron rail on the street edge: level over the landing, down the steps, a scroll at the foot (head-on)
ur = U_OUT + 0.05
rail_top = [(V_S + 0.02, FF + 0.90), (vs(3.95), FF + 0.90), (vs(3.29), FF - 0.36 + 0.90), (vs(3.08), g_bot + 0.78)]
rail_bot = [(V_S + 0.02, FF + 0.10), (vs(3.95), FF + 0.10), (vs(3.29), FF - 0.36 + 0.10), (vs(3.08), g_bot + 0.10)]
for pts in (rail_top, rail_bot):
    for (v0, z0), (v1, z1) in zip(pts, pts[1:]):
        bar(ent_d, (ur, v0, z0), (ur, v1, z1), 0.018 if pts is rail_top else 0.012, DARK)


def on_line(pts, v):
    for (v0, z0), (v1, z1) in zip(pts, pts[1:]):
        if min(v0, v1) - 1e-6 <= v <= max(v0, v1) + 1e-6:
            return z0 + (z1 - z0) * (v - v0) / (v1 - v0)
    return pts[-1][1]


v = V_S + 0.10
while v < vs(3.10):
    bar(ent_d, (ur, v, on_line(rail_bot, v)), (ur, v, on_line(rail_top, v)), 0.008, DARK, caps=False)
    v += 0.12
for vv, z0 in ((V_S + 0.02, FF), (vs(3.95), FF), (vs(3.08), g_bot)):                    # posts
    bar(ent_d, (ur, vv, z0), (ur, vv, on_line(rail_top, vv) + 0.04), 0.02, DARK)
r209 = [(V_S - 0.02, FF + 0.90), (V209[0][0], FF + 0.90), (V209[-1][0], FF - 0.36 + 0.90),
        (V209[-1][0] - 0.25, g209 + 0.85)]
for (v0, z0), (v1, z1) in zip(r209, r209[1:]):
    tube(ent_d, (ur, v0, z0), (ur, v1, z1), 0.021, SILVER, n=6)
for vv, z0 in ((V_S - 0.02, FF), (V209[0][0], FF), (V209[-1][0] - 0.25, g209)):          # its posts
    tube(ent_d, (ur, vv, z0), (ur, vv, on_line(r209, vv) + 0.02), 0.021, SILVER, n=6)
sc_v, sc_z, sc_r = vs(3.08) + 0.11, g_bot + 0.62, 0.10                                    # the scroll at the foot
pts = [(sc_v + sc_r * math.cos(a), sc_z + sc_r * math.sin(a)) for a in [math.radians(x) for x in range(-90, 271, 45)]]
for (v0, z0), (v1, z1) in zip(pts, pts[1:]):
    bar(ent_d, (ur, v0, z0), (ur, v1, z1), 0.012, DARK)

# ================================================================== MANSARD skylights (flush in the slate, white frames)
SL = math.atan(1.88)
NU, NZ = -math.sin(SL), math.cos(SL)                       # mansard outward normal in (u, z)


def on_mans(z, v, d):
    return (U_MANS_FOOT + (z - Z_EAVE) / 1.88 + NU * d, v, z + NZ * d)


def mans_box(mb, z0, z1, v0, v1, d0, d1, m, mt=None):
    P = lambda z, v, d: on_mans(z, v, d)
    lo = [P(z0, v0, d0), P(z0, v1, d0), P(z1, v1, d0), P(z1, v0, d0)]
    hi = [P(z0, v0, d1), P(z0, v1, d1), P(z1, v1, d1), P(z1, v0, d1)]
    fxyz(mb, hi, (NU, 0, NZ), mt or m)
    for k in range(4):
        j = (k + 1) % 4
        mid = Vector(lo[k]) + Vector(lo[j]) - 2 * (Vector(lo[0]) + Vector(lo[2])) / 2
        fxyz(mb, [lo[k], lo[j], hi[j], hi[k]], tuple(mid), m)


for vc in (V_N - 1.70, V_N - 3.80):
    mans_box(rf, 14.55, 15.25, vc - 0.27, vc + 0.27, -0.02, 0.06, WHITE)
    mans_box(rd, 14.62, 15.18, vc - 0.20, vc + 0.20, 0.06, 0.065, GLASS)

# ================================================================== ROOFS: copings, chimney cap, deck, railing, stacks
gbox(rf, PU0, PU1 + 0.02, PV0 - 0.04, V_N + 0.03, PZ, PZ + 0.05, CONC, "SNEWT")             # N parapet coping
gbox(rf, CU0 - 0.05, CU1 + 0.05, CV0 - 0.05, V_N + 0.03, CZ, CZ + 0.07, CONC, "SNEWTD")     # chimney cap
# review L1: the N end wall stands ~0.25 above the slate along the mansard and runs into the firewall (pano bUm8Y h85)
ew = [(U_MANS_FOOT - 0.05, Z_EAVE + 0.20), (U_MANS_TOP, PZ)]
gprism(rf, ew, 0.70, PV0, V_N, "v", BRICK, BRICK, BRICK, BRICK)
gprism(rf, [(u, z + 0.05) for u, z in ew], 0.05, PV0 - 0.04, V_N + 0.03, "v", CONC, CONC, CONC, CONC)
print("END WALL", ew)
sp = [(V_S, z_shed(V_S, -250.0) + SPD + 0.05), (V_SHED_N, z_shed(V_SHED_N, -250.0) + SPD + 0.05)]
gprism(rf, sp, 0.07, SPU0 - 0.03, U_SHED_REAR + 0.15, "u", CONC, CONC, CONC, CONC)          # shed rear coping
# deck boards on the annex roof (lidar 10.97-10.98 flat: the deck surface)
DECK = AZ + 0.05
gbox(rf, AU0 + 0.01, AU1 - 0.02, AV0 + 0.04, AV1 - 0.04, AZ - 0.01, DECK, TAN, "SNEWT")
# weathered wood railing on the deck edges (lidar returns to ~12.0), posts + top/bottom rails + balusters
RT = 12.00
rails = [((AU0 + 0.05, AV0 + 0.10), (AU1 - 0.10, AV0 + 0.10)),
         ((AU1 - 0.10, AV0 + 0.10), (AU1 - 0.10, AV1 - 0.10)),
         ((AU1 - 0.10, AV1 - 0.10), (AU0 + 0.05, AV1 - 0.10))]
for a, b in rails:
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(2, math.ceil(L / 1.8))
    P = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    for k in range(n + 1):
        u, v = P(k / n)
        gbox(rl, u - 0.045, u + 0.045, v - 0.045, v + 0.045, DECK, RT + 0.03, TAN, "SNEWT")
    bar(rl, (*a, RT - 0.02), (*b, RT - 0.02), 0.045, TAN)
    bar(rl, (*a, DECK + 0.12), (*b, DECK + 0.12), 0.03, TAN)
    m = int(L / 0.13)
    for k in range(1, m):
        u, v = P(k / m)
        bar(rl, (u, v, DECK + 0.15), (u, v, RT - 0.06), 0.02, TAN, caps=False)
# two stainless kitchen exhaust stacks with mushroom caps (lidar 17.04 at u -249.6, v 141.8; 16.64 at u -251.06,
# v 140.52), one rising from the deck in front of the rear parapet, one through the shed roof
for su, sv, z0, ztop in ((-249.55, 141.81, DECK, 17.02), (-251.06, 140.52, z_shed(140.52, -251.06) - 0.10, 16.64)):
    tube(rd, (su, sv, z0), (su, sv, ztop - 0.28), 0.18, SILVER, n=10)
    tube(rd, (su, sv, ztop - 0.28), (su, sv, ztop - 0.16), 0.18, SILVER, n=10, r1=0.34)         # cap skirt
    tube(rd, (su, sv, ztop - 0.16), (su, sv, ztop), 0.34, SILVER, n=10, r1=0.05)                # mushroom top
    print("STACK", su, sv, "base", round(z0, 2), "top", ztop)
for zb in (12.6, 14.6):                                                                        # stays to the wall
    bar(rd, (-249.85, 141.81, zb), (-249.73, 141.81, zb), 0.02, SILVER)
gbox(rf, -251.30, -250.82, 140.28, 140.76, z_shed(140.52, -251.06) - 0.15, z_shed(140.28, -251.06) + 0.08, SILVER,
     "SNEWT")                                                                                  # roof curb / flashing

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", "RAIL_DETAIL", 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0),
                         (rl, "F_Deck_rail", "RAIL_DETAIL", 0)):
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
