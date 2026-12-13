# 211 S. Craig St. (OSM way/173057617, cmu:false; Neuraville Inc offices, no storefront): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_211.blend \
#       --python blender/reference/craig_211/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_211_MASSING; no verify / save), 2. rebuilds every other child collection of
# CRAIG_211 (FACADE_W / E / N, ENTRY, PORCH, ROOFS, TRIM_DETAIL, RAIL_DETAIL, SIGN_DETAIL), 3. box UVs, 4. stats, lidar
# check, save.
# Every detailed wall gets a skin OFF proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Helpers (MB, Wall, skin, grid_frame, gbox,
# gprism, bar, tube, box_uvs) are craig_207/src/facades.py's, copied unchanged.
#
# Evidence: NOTES.md "Facades" (Street View, reference only, nothing saved or traced).
# Frames: G = building grid (massing.py): u east (away from the street), v north, TH = +5.07 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_211", "CRAIG_211"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
DEM = MS["dem"]
Z_BASE = MS["Z_BASE"]
V_S, V_N = MS["V_S"], MS["V_N"]                      # 127.95 / 133.80
U_WALL, U_CORNICE = MS["U_WALL"], MS["U_CORNICE"]    # -265.98 / -266.32
Z_EAVE, Z_CORN_BOT = MS["Z_EAVE"], MS["Z_CORNICE_BOT"]   # 13.76 / 13.20
U_MANS_FOOT, U_MANS_TOP = MS["U_MANS_FOOT"], MS["U_MANS_TOP"]
U_MAIN_REAR = MS["U_MAIN_REAR"]                      # -255.80
z_main, z_ell, z_porch = MS["z_main"], MS["z_ell"], MS["z_porch"]
DV0, DV1 = MS["DORMER_V"]
DU0, DU1 = MS["DORMER_U"]
D_EAVE, D_RIDGE = MS["DORMER_EAVE"], MS["DORMER_RIDGE"]
V_ELL_N, U_ELL_REAR = MS["V_ELL_N"], MS["U_ELL_REAR"]          # 131.45 / -249.90
U_PORCH_TOP, U_PORCH_EAVE, V_PORCH_S = MS["U_PORCH_TOP"], MS["U_PORCH_EAVE"], MS["V_PORCH_S"]
PORCH_T = MS["PORCH_T"]
CHIMNEYS, CHIMNEY_REAR = MS["CHIMNEYS"], MS["CHIMNEY_REAR"]
U_CORNER = -265.60                                    # the Winthrop corner house's procedural street wall (OSM)
OFF, GW = 0.12, 0.03                                  # skin / glass plane (w, m outward of the massing wall)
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


BRICK, SLATE, MEMB, WHITE = "MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneDark", "MAT_TrimWhite"
NAVY, WOOD = "MAT_PaintNavy", "MAT_WoodDeck"
GLASS, SILVER, DARK, CONC, RED = "MAT_Glass", "MAT_MullionSilver", "MAT_TrimDark", "MAT_Concrete", "MAT_AwningRed"
mat(GLASS, (0.10, 0.14, 0.18), 0.06, 0.25, cull=False)   # shared glazing value (craig_207 / 209)
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)                # shared: flashings, gutter, lantern glass frames
mat(DARK, (0.12, 0.10, 0.09), 0.8)                        # shared: black iron stoop rails, lanterns
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # shared: stoop, steps, water table, chimney caps
mat(RED, (0.50, 0.09, 0.09), 0.8)                         # shared: red-painted door, sashes, brackets, downspout
assert all(n in bpy.data.materials for n in (BRICK, SLATE, MEMB, WHITE, NAVY, WOOD))     # massing.py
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



# ------------------------------------------------------------------ 211-specific parameters (NOTES.md "Facades")
# (OFF, GW: see the head of the file)
SIGNB = "MAT_SignNavy"          # shared with craig_207 (same value): the blue oval plaque
mat(SIGNB, (0.23, 0.33, 0.40), 0.5)
L_W = V_N - V_S                 # 5.85: 211's street face; s = V_N - v
FF = 6.62                       # landing / door sill: 4 risers up from the sidewalk at the foot of 211's steps
UPW, UPC, UPWD = (10.90, 12.60), (0.98, 2.98, 4.90), 0.98     # 2nd floor: sill, head, centres, width
GWW, GWC, GWD = (7.30, 9.35), (0.95, 3.05), 1.00               # ground floor: sill, head, centres, width
WT = 6.30                       # cream-painted stone water table top
# shared portico (211 left / N half, the corner house's right / S half): pilasters, doors (s0, s1)
PIL = ((4.52, 4.82), (5.62, 6.08), (6.88, 7.18))
DOOR_211, DOOR_213 = (4.82, 5.62), (6.08, 6.88)
D_HEAD, D_TRANS = 9.02, 8.72    # door opening head (top of the transom) and the transom bar
P_CAP = 9.05                    # pilaster capital top = architrave bottom
PE0, PE1 = 4.40, 7.30           # entablature extent (s)
D_CORNER = U_CORNER - U_WALL    # 0.38: the corner house's procedural wall sits this far behind 211's brick face


def sash(W, sc, width, za, zh, blind=0.0):
    """1-over-1 double-hung sash: navy outer frame, red-painted sash, cream stone sill and lintel. blind = share of
    the opening (from the head down) covered by white blinds behind the glass (drawn on the glass plane)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    zb = zh - blind * (zh - za)
    W.mb.rect_w(a, b, za, zb, GW, 1, GLASS)
    if blind > 0:
        W.mb.rect_w(a, b, zb, zh, GW, 1, WHITE)
    grid_frame(W, a, b, za, zh, 1, 1, NAVY, fw=0.07, d=0.04)                               # outer frame
    grid_frame(W, a + 0.07, b - 0.07, za + 0.07, zh - 0.07, 1, 1, RED, fw=0.05, d=0.055,
               row_z=[(za + zh) / 2])                                                      # sash + meeting rail
    # sill / lintel start at the skin plane (only the projecting part), so their top / underside never lies in the
    # reveal floor / ceiling plane (review L1: coplanar flicker)
    W.mb.box(a - 0.07, b + 0.07, OFF, OFF + 0.06, za - 0.10, za, WHITE, "FTDLR")             # stone sill
    W.mb.box(a - 0.09, b + 0.09, OFF, OFF + 0.03, zh, zh + 0.20, WHITE, "FTDLR")            # stone lintel


def door(W, d0, d1, z0, zh, zt, leaf=RED, frame=NAVY):
    """red-painted door with a glazed upper half under a transom light, navy frame (head-on)"""
    W.holes.append((d0, d1, z0, zh, True, GW, frame))
    W.mb.rect_w(d0, d1, z0, zh, GW, 1, GLASS)
    for x0, x1, za, zb in ((d0, d0 + 0.07, z0, zh), (d1 - 0.07, d1, z0, zh), (d0, d1, zt - 0.05, zt + 0.05),
                           (d0, d1, zh - 0.06, zh)):
        W.db.box(x0, x1, GW, GW + 0.06, za, zb, frame, "FTDLR")
    a, b = d0 + 0.07, d1 - 0.07
    W.mb.box(a, b, GW, GW + 0.04, z0, z0 + 0.95, leaf, "FTLR")                     # lower panel
    for x0, x1, za, zb in ((a, a + 0.11, z0 + 0.95, zt - 0.05), (b - 0.11, b, z0 + 0.95, zt - 0.05),
                           (a, b, zt - 0.17, zt - 0.05)):
        W.db.box(x0, x1, GW, GW + 0.045, za, zb, leaf, "FTDLR")                       # stiles + top rail
    W.db.box(a + 0.06, a + 0.09, GW + 0.045, GW + 0.09, z0 + 0.95, z0 + 1.10, SILVER, "FTDLR")   # knob / latch
    W.mb.box(d0 - 0.03, d1 + 0.03, 0.0, OFF + 0.03, z0 - 0.05, z0 + 0.02, CONC, "FTLR")           # threshold


def lantern(W, sc, w0, z):
    """black wall lantern on a bracket (glass box in a dark frame)"""
    W.db.box(sc - 0.03, sc + 0.03, w0, w0 + 0.14, z + 0.20, z + 0.24, DARK, "FTDLR")
    W.db.box(sc - 0.08, sc + 0.08, w0 + 0.08, w0 + 0.24, z, z + 0.04, DARK, "FTDLR")
    W.db.box(sc - 0.065, sc + 0.065, w0 + 0.095, w0 + 0.225, z + 0.04, z + 0.24, GLASS, "FTDLR")
    W.db.frustum(sc, w0 + 0.16, z + 0.34, z + 0.24, 0.02, 0.10, DARK)


# ================================================================== STREET (W) face, S. Craig St
def facade_w():
    # s = V_N - v; the frame runs on past 211's S party line (s 5.85) over the corner house's half of the portico
    w = Wall("W_Street", (U_WALL, V_N), (U_WALL, V_S - 1.6))
    L = L_W
    # ---- openings
    for k, sc in enumerate(UPC):
        sash(w, sc, UPWD, *UPW, blind=(0.5 if k == 1 else 0.0))
    for sc in GWC:
        sash(w, sc, GWD, *GWW, blind=0.85)
    door(w, *DOOR_211, FF, D_HEAD, D_TRANS)
    door(w, *DOOR_213, FF, D_HEAD, D_TRANS)
    # ---- brick skin: 211's face above the water table; the corner house's strip behind its half of the portico
    #      (built 0.12 proud of 211's brick line so the portico reads as one piece; its S end and top close the step
    #      back to the corner house's procedural wall)
    skin(w, 0.0, L, WT, Z_CORN_BOT, BRICK)
    w.mb.rect_s(0.0, 0.0, OFF, WT, Z_CORN_BOT, -1, BRICK)
    zc_top = 9.695                  # 5 mm under the navy cap band top (review L1)
    skin(w, L, PE1, FF - 0.10, zc_top, BRICK)
    w.mb.rect_s(PE1, -D_CORNER, OFF, FF - 0.10, zc_top, 1, BRICK)
    w.mb.rect_z(L, PE1, -D_CORNER, OFF, zc_top, 1, BRICK)
    # ---- cream-painted stone water table with two recessed basement panels (under the ground-floor windows),
    #      cut at the stoop (the landing covers it from s 4.40)
    pan = []
    for sc in GWC:
        g0 = max(w.ground(sc - 0.45), w.ground(sc + 0.45)) + 0.10
        pan.append((sc - 0.45, sc + 0.45, g0, WT - 0.10, False, OFF - 0.02, WHITE))
    skin(w, 0.0, L, Z_BASE, WT, WHITE, w_out=OFF + 0.03, holes=pan)
    for a, b, za, zb, *_ in pan:
        w.mb.rect_w(a, b, za, zb, OFF - 0.02, 1, CONC)
    w.mb.rect_z(0.0, L, 0.0, OFF + 0.03, WT, 1, WHITE)
    w.mb.rect_s(0.0, 0.0, OFF + 0.03, Z_BASE, WT, -1, WHITE)
    # gas meter + riser by the downspout
    gm = w.ground(0.40)
    w.db.box(0.32, 0.52, OFF + 0.03, OFF + 0.22, gm + 0.35, gm + 0.62, SILVER, "FTDLR")
    w.db.box(0.40, 0.44, OFF + 0.03, OFF + 0.12, gm, gm + 0.35, SILVER, "FLR")
    # ---- the shared portico: three cream pilasters, architrave, frieze with red block pairs over each pilaster,
    #      cornice and a navy cap band
    # every portico box starts at the skin plane w = OFF (review M1: from w 0 the pilaster sides ran into the door
    # reveals and z-fought on all four jambs); bases are clamped to the door edges (no 3 cm into the doorways)
    door_edges = [x for d in (DOOR_211, DOOR_213) for x in d]
    for p0, p1 in PIL:
        b0 = p0 if any(abs(p0 - x) < 1e-6 for x in door_edges) else p0 - 0.03
        b1 = p1 if any(abs(p1 - x) < 1e-6 for x in door_edges) else p1 + 0.03
        w.mb.box(p0, p1, OFF, OFF + 0.20, FF, P_CAP, WHITE, "FLR")                       # shaft
        w.mb.box(b0, b1, OFF, OFF + 0.23, FF, FF + 0.22, WHITE, "FTLR")                 # base
        w.mb.box(p0 - 0.03, p1 + 0.03, OFF, OFF + 0.23, P_CAP - 0.14, P_CAP, WHITE, "FTDLR")   # capital
    w.mb.box(PE0, PE1, OFF, OFF + 0.22, P_CAP, 9.17, WHITE, "FTDLR")                     # architrave
    w.mb.box(PE0, PE1, OFF, OFF + 0.18, 9.17, 9.47, WHITE, "FDLR")                       # frieze
    w.mb.box(PE0 - 0.06, PE1 + 0.06, OFF, OFF + 0.32, 9.47, 9.60, WHITE, "FTDLR")        # cornice
    w.mb.box(PE0 - 0.07, PE1 + 0.07, OFF, OFF + 0.34, 9.60, 9.70, NAVY, "FTDLR")         # navy cap band
    for p0, p1 in PIL:                                                                   # red block pairs
        c, hw = (p0 + p1) / 2, (p1 - p0) / 2
        for x in (c - hw * 0.55, c + hw * 0.55):
            w.db.box(x - 0.045, x + 0.045, OFF + 0.18, OFF + 0.23, 9.19, 9.45, RED, "FTDLR")
    # black wall lanterns on the outer pilasters, the blue oval plaque N of the portico (wording not legible)
    lantern(w, PIL[0][0] - 0.10, 0.0, 8.30)
    lantern(w, PIL[2][1] + 0.10, 0.0, 8.30)
    pl = MB()
    sc, zc, rx, rz = 3.95, 8.28, 0.22, 0.13
    ring = [(sc + rx * math.cos(2 * math.pi * k / 12), zc + rz * math.sin(2 * math.pi * k / 12)) for k in range(12)]
    pl.face([(s, OFF + 0.025, z) for s, z in ring], (0, 1, 0), SIGNB)
    for k in range(12):
        (s0, z0), (s1, z1) = ring[k], ring[(k + 1) % 12]
        pl.face([(s0, OFF, z0), (s1, OFF, z1), (s1, OFF + 0.025, z1), (s0, OFF + 0.025, z0)],
                (s0 + s1 - 2 * sc, 0, (z0 + z1 - 2 * zc) * 2), SIGNB)
    ob = bpy.data.objects.new("SIGN_1", pl.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = w.M
    ob["text"] = "211"              # the house number (Street View KVnCd h95; review M3)
    ob["cm_collide"] = 0
    # black iron scroll bracket arm at the top of the portico's N end (Street View Sep 2026: arm empty, no sign)
    BX = PE0 - 0.12
    w.db.box(BX - 0.02, BX + 0.02, OFF, OFF + 0.80, 9.46, 9.50, DARK, "FTDLR")           # arm
    for k in range(6):                                                                   # diagonal brace
        t0, t1 = k / 6, (k + 1) / 6
        w.db.box(BX - 0.015, BX + 0.015, OFF + 0.55 * t0, OFF + 0.55 * t1 + 0.02,
                 9.00 + 0.46 * t0, 9.00 + 0.46 * t1 + 0.02, DARK, "FTDLR")
    w.db.box(BX - 0.04, BX + 0.04, OFF, OFF + 0.02, 8.95, 9.55, DARK, "FDLR")             # wall plate
    # ---- cornice: corbelled brick band, white soffit under the navy box, red gutter lip on top, red scroll brackets
    #      at both party lines (211's halves: the N one meets craig_209's bracket, the S one the corner house)
    w.mb.box(0.25, L - 0.25, OFF, OFF + 0.04, 12.86, 13.02, BRICK, "FTDLR")
    w.mb.box(0.25, L - 0.25, OFF, OFF + 0.08, 13.02, Z_CORN_BOT, BRICK, "FTDLR")
    dep = U_WALL - U_CORNICE                                                             # 0.34
    w.db.box(0.0, L, OFF + 0.08, dep - 0.005, Z_CORN_BOT - 0.012, Z_CORN_BOT, WHITE, "FDLR")
    w.db.box(0.0, L, -0.10, dep + 0.03, Z_EAVE, Z_EAVE + 0.05, RED, "FTLR")
    for b0, b1, sides in ((0.0, 0.24, "FDR"), (L - 0.24, L, "FDL")):
        w.mb.box(b0, b1, OFF, dep - 0.04, 12.90, Z_CORN_BOT, RED, sides)                 # scroll head
        w.mb.box(b0 + 0.03, b1 - 0.03, OFF, OFF + 0.17, 12.50, 12.90, RED, "FDLR")       # tail
    # ---- red downspout at the N edge, from the gutter to the sidewalk
    g = w.ground(0.10)
    w.db.box(0.05, 0.15, OFF + 0.03, OFF + 0.13, g - 0.05, Z_EAVE, RED, "FLR")
    w.db.box(0.05, 0.15, OFF + 0.03, OFF + 0.30, g, g + 0.08, RED, "FTLR")
    emit(w, "W")
    return w


# ================================================================== DORMER face (in the mansard)
def lerp(p, q, x):
    return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])


def facade_dormer():
    wo = 0.04
    w = Wall("W_Dormer", (DU0, DV1), (DU0, DV0))             # s = DV1 - v, outward -u
    L = w.L                                                   # 1.12
    pa, pr, pb = (0.0, D_EAVE), (L / 2, D_RIDGE), (L, D_EAVE)

    def roof(s):
        return lerp(pa, pr, s) if s <= L / 2 else lerp(pr, pb, s)

    a, b, za, zh = 0.22, L - 0.22, 14.05, 15.10               # one white 1-over-1 sash in cream casing
    w.holes.append((a, b, za, zh, False, 0.01, WHITE))
    w.mb.rect_w(a, b, za, zh, 0.01, 1, GLASS)
    grid_frame(w, a, b, za, zh, 1, 2, WHITE, fw=0.06, d0=0.01, d=0.04)
    w.db.box(a - 0.08, a, wo, wo + 0.025, za, zh + 0.08, WHITE, "FTLR")
    w.db.box(b, b + 0.08, wo, wo + 0.025, za, zh + 0.08, WHITE, "FTLR")
    w.db.box(a - 0.08, b + 0.08, wo, wo + 0.03, zh, zh + 0.09, WHITE, "FTDLR")
    w.db.box(a - 0.07, b + 0.07, 0.01, wo + 0.06, za - 0.06, za, WHITE, "FTDLR")
    skin(w, 0.0, L, Z_EAVE + 0.10, lambda s: roof(s) - 0.12, WHITE, breaks=[L / 2], w_out=wo, w_in=0.01)
    for (s0, z0), (s1, z1) in ((pa, pr), (pr, pb)):           # rake boards under the slate
        w.db.face([(s0, wo + 0.02, z0 - 0.14), (s1, wo + 0.02, z1 - 0.14), (s1, wo + 0.02, z1), (s0, wo + 0.02, z0)],
                  (0, 1, 0), WHITE)
    emit(w, "W")


# ================================================================== REAR (all on the shared back yard / Winthrop St side)
LOW_DECK, UP_DECK = 6.62, 10.15     # porch deck tops: the ground floor and the second floor


def plain_window(W, sc, width, za, zh, frame=WHITE):
    """white-framed 1-over-1 rear window, concrete sill and lintel"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    grid_frame(W, a, b, za, zh, 1, 1, frame, fw=0.06, d=0.05, row_z=[(za + zh) / 2])
    W.mb.box(a - 0.06, b + 0.06, OFF, OFF + 0.05, za - 0.08, za, CONC, "FTDLR")
    W.mb.box(a - 0.08, b + 0.08, OFF, OFF + 0.02, zh, zh + 0.18, CONC, "FTDLR")


def back_door(W, d0, d1, z0):
    """solid painted back door with a small light, white casing (ASSUMED)"""
    zh = z0 + 2.08
    W.holes.append((d0, d1, z0, zh, True, 0.01, WHITE))
    W.mb.rect_w(d0, d1, z0, zh, 0.01, 1, WHITE)
    W.db.box(d0 + 0.22, d1 - 0.22, 0.01, 0.025, z0 + 1.30, zh - 0.25, GLASS, "FTDLR")
    W.db.box(d0 + 0.10, d0 + 0.13, 0.01, 0.06, z0 + 0.95, z0 + 1.05, SILVER, "FTDLR")
    for x0, x1 in ((d0 - 0.07, d0), (d1, d1 + 0.07)):
        W.db.box(x0, x1, OFF, OFF + 0.025, z0, zh + 0.07, WHITE, "FTLR")
    W.db.box(d0 - 0.07, d1 + 0.07, OFF, OFF + 0.025, zh, zh + 0.07, WHITE, "FTDLR")


def facade_ell_e():
    """the ell's back wall: the N half of the gable end shared with the corner house (ridge on the party line);
    a ground-floor window, blank brick above, the chimney stack at the top (Winthrop St pano, Nov 2024)"""
    w = Wall("E_Ell", (U_ELL_REAR, V_S), (U_ELL_REAR, V_ELL_N))     # s = v - V_S, outward +u
    L = w.L                                                        # 3.50
    top = lambda s: z_ell(V_S + s, U_ELL_REAR) - 0.04
    plain_window(w, 1.80, 0.80, 7.05, 8.75)
    gmin = min(w.ground(x, 0.6) for x in (0.2, L / 2, L - 0.2))
    skin(w, 0.0, L, 6.40, top, BRICK)
    skin(w, 0.0, L, Z_BASE, 6.40, CONC, w_out=OFF + 0.02)
    w.mb.rect_z(0.0, L, 0.0, OFF + 0.02, 6.40, 1, CONC)
    w.mb.rect_s(L, 0.0, OFF + 0.02, Z_BASE, 6.40, 1, CONC)
    w.mb.rect_s(L, 0.0, OFF, 6.40, top(L), 1, BRICK)
    print("ELL E ground", round(gmin, 2))
    emit(w, "E")


def facade_ell_n():
    """the ell's N wall into the rear porches (ASSUMED openings: one window per floor, a door from the ground-floor
    porch); s runs W from the ell's rear corner"""
    w = Wall("N_Ell", (U_ELL_REAR, V_ELL_N), (U_MAIN_REAR, V_ELL_N))   # s = U_ELL_REAR - u, outward +v
    L = w.L                                                           # 5.90
    zt = z_ell(V_ELL_N) - 0.04
    plain_window(w, 1.60, 0.80, LOW_DECK + 0.80, LOW_DECK + 2.50)
    plain_window(w, 1.60, 0.80, UP_DECK + 0.80, UP_DECK + 2.50)
    back_door(w, 3.70, 4.55, LOW_DECK)
    plain_window(w, 4.12, 0.80, UP_DECK + 0.80, UP_DECK + 2.50)
    skin(w, 0.0, L, 6.40, zt, BRICK)
    skin(w, 0.0, L, Z_BASE, 6.40, CONC, w_out=OFF + 0.02)
    w.mb.rect_z(0.0, L, 0.0, OFF + 0.02, 6.40, 1, CONC)
    w.mb.rect_s(0.0, 0.0, OFF + 0.02, Z_BASE, 6.40, -1, CONC)
    w.mb.rect_s(0.0, 0.0, OFF, 6.40, zt, -1, BRICK)
    # gutter along the ell's N eave
    w.db.box(-0.05, L, OFF, OFF + 0.14, zt - 0.10, zt + 0.02, SILVER, "FTDLR")
    emit(w, "N")


def facade_main_e():
    """the main block's back wall inside the porches (ASSUMED: a back door onto each porch level)"""
    w = Wall("E_Main", (U_MAIN_REAR, V_ELL_N), (U_MAIN_REAR, V_N))     # s = v - V_ELL_N, outward +u
    L = w.L                                                           # 2.35
    for z0 in (LOW_DECK, UP_DECK):
        back_door(w, 0.95, 1.80, z0)
    plain_window(w, 0.45, 0.50, 13.10, 14.40)                         # small attic light under the porch roof
    skin(w, OFF, L, 6.40, 15.80, BRICK)
    skin(w, OFF, L, Z_BASE, 6.40, CONC, w_out=OFF + 0.02)
    w.mb.rect_z(OFF, L, 0.0, OFF + 0.02, 6.40, 1, CONC)
    emit(w, "E")


facade_w()
facade_dormer()
facade_ell_e()
facade_ell_n()
facade_main_e()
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



ent, ent_d, por, por_d, rf, rd = MB(), MB(), MB(), MB(), MB(), MB()

# ================================================================== ENTRY: the shared stoop
# One raised landing in front of both portico doors: brick body, stone coping, black iron railing on the street edge.
# 211's 4 stone steps run down to the N along the facade, the corner house's 5 down to the S (the sidewalk falls S).
# Built whole here (the corner house is procedural); its half reaches back to the corner house's wall line.
UF = U_WALL - OFF                                          # street skin plane, u -266.10
U_OUT = UF - 1.30                                          # street edge of the landing and steps
vs = lambda s: V_N - s
L_N, L_S = 4.40, 7.35                                      # landing ends (s)
TREAD = 0.28
g_n = gz(U_OUT + 0.4, vs(L_N + 0.0) + 4 * TREAD)           # sidewalk at the foot of 211's steps
g_s = gz(U_OUT + 0.4, vs(L_S) - 5 * TREAD)                 # sidewalk at the foot of the corner steps
rn, rs = (FF - g_n) / 4, (FF - g_s) / 5
gl = min(g_n, g_s) - 0.25
CAP = 0.18                                                 # stone coping = one riser deep (no brick shows above the top tread)
# landing: brick body + stone coping slab (overhanging 0.04 on the street side)
gbox(ent, U_OUT + 0.04, UF, vs(L_S), vs(L_N), gl, FF - CAP, BRICK, "SNWD")
gbox(ent, U_OUT, UF, vs(L_S), vs(L_N), FF - CAP, FF, CONC, "SNWT")
# the corner house's half reaches back to its procedural wall (u -265.60) behind the portico strip
gbox(ent, UF, U_CORNER, vs(L_S), V_S, gl, FF, CONC, "ST")
steps_n, steps_s = [], []
for k in range(1, 4):                                      # 211: treads at FF - k*rn, running N
    sa, sb = L_N - k * TREAD, L_N - (k - 1) * TREAD
    z = FF - k * rn
    gbox(ent, U_OUT, UF, vs(sb), vs(sa), gl, z, CONC, "NWT")
    steps_n.append((vs(sa), z))
for k in range(1, 5):                                      # corner house: treads at FF - k*rs, running S
    sa, sb = L_S + (k - 1) * TREAD, L_S + k * TREAD
    z = FF - k * rs
    gbox(ent, U_OUT, U_CORNER, vs(sb), vs(sa), gl, z, CONC, "SWT")
    steps_s.append((vs(sb), z))
print("STOOP landing", FF, "211 risers", round(rn, 3), "foot", round(g_n, 2), "corner risers", round(rs, 3),
      "foot", round(g_s, 2))


def on_line(pts, v):
    for (v0, z0), (v1, z1) in zip(pts, pts[1:]):
        if min(v0, v1) - 1e-6 <= v <= max(v0, v1) + 1e-6:
            return z0 + (z1 - z0) * (v - v0) / (v1 - v0)
    return pts[-1][1]


def iron_rail(mb, u, top, bot, posts, step=0.12):
    """black iron railing in a vertical plane u = const: top / bottom rails along polylines [(v, z)], pickets every
    `step`, square posts at the given v"""
    for pts, r in ((top, 0.018), (bot, 0.012)):
        for (v0, z0), (v1, z1) in zip(pts, pts[1:]):
            bar(mb, (u, v0, z0), (u, v1, z1), r, DARK)
    v0, v1 = min(top[0][0], top[-1][0]), max(top[0][0], top[-1][0])
    v = v0 + step / 2
    while v < v1 - 0.03:
        bar(mb, (u, v, on_line(bot, v)), (u, v, on_line(top, v)), 0.008, DARK, caps=False)
        v += step
    for pv in posts:
        z0 = on_line(bot, pv) - 0.10
        bar(mb, (u, pv, z0), (u, pv, on_line(top, pv) + 0.04), 0.02, DARK)


ur = U_OUT + 0.06
HR = 0.92
# the landing's street edge, then down 211's steps (N) and the corner steps (S)
top_n = [(vs(L_N), FF + HR), (steps_n[-1][0], steps_n[-1][1] + HR), (steps_n[-1][0] + 0.25, g_n + HR - 0.05)]
bot_n = [(vs(L_N), FF + 0.08), (steps_n[-1][0], steps_n[-1][1] + 0.08), (steps_n[-1][0] + 0.25, g_n + 0.08)]
top_s = [(vs(L_S), FF + HR), (steps_s[-1][0], steps_s[-1][1] + HR), (steps_s[-1][0] - 0.25, g_s + HR - 0.05)]
bot_s = [(vs(L_S), FF + 0.08), (steps_s[-1][0], steps_s[-1][1] + 0.08), (steps_s[-1][0] - 0.25, g_s + 0.08)]
iron_rail(ent_d, ur, [(vs(L_S), FF + HR), (vs(L_N), FF + HR)], [(vs(L_S), FF + 0.08), (vs(L_N), FF + 0.08)],
          [vs(L_N), vs((L_N + L_S) / 2), vs(L_S)])
iron_rail(ent_d, ur, top_n, bot_n, [top_n[-1][0]])
iron_rail(ent_d, ur, top_s, bot_s, [top_s[-1][0]])
# wall handrail on 211's brick along its steps (iron, on two brackets)
uw = UF - 0.07
hr = [(vs(L_N - 0.05), FF + 0.88), (vs(L_N - 3 * TREAD), FF - 3 * rn + 0.88)]
bar(ent_d, (uw, hr[0][0], hr[0][1]), (uw, hr[1][0], hr[1][1]), 0.018, DARK)
for vv, zz in hr:
    bar(ent_d, (uw, vv, zz), (UF, vv, zz), 0.012, DARK)

# ================================================================== PORCH: two open wooden porch levels at the back
# Under the shed roof N of the ell (u -255.80..-248.90, v 131.45..133.80; it runs on into 209 S. Craig). Winthrop St
# pano (Nov 2024): wooden posts, decks at two levels with wood railings, a stair. Deck levels, post spacing and the
# yard stair position are ASSUMED (the porches are seen only from a distance, half-hidden by a tree).
PU0, PU1 = U_MAIN_REAR + OFF, U_PORCH_EAVE - 0.10          # deck extent along u (the inner skin to the post line)
PV0, PV1 = V_ELL_N + OFF, V_N                              # (the ell's N skin to the 209 party line)
POST_U = U_PORCH_EAVE - 0.17
POST_V = (PV0 + 0.10, (PV0 + PV1) / 2, PV1 - 0.08)
z_eave_soffit = z_porch(POST_U) - PORCH_T
for zt in (LOW_DECK, UP_DECK):
    gbox(por, PU0, PU1, PV0, PV1, zt - 0.22, zt, WOOD, "SNEWTD")
for pv in POST_V:                                         # posts from the yard to the roof beam
    gbox(por, POST_U - 0.07, POST_U + 0.07, pv - 0.07, pv + 0.07, gz(POST_U, pv) - 0.10, z_eave_soffit - 0.20,
         WOOD, "SNEWT")
gbox(por, POST_U - 0.08, POST_U + 0.08, PV0 - 0.05, PV1, z_eave_soffit - 0.22, z_eave_soffit, WOOD, "SEWD")   # beam
# lower-deck support posts along the main wall and the ell wall
for pu in (PU0 + 0.10, (PU0 + PU1) / 2):
    for pv in (PV0 + 0.10, PV1 - 0.10):
        gbox(por, pu - 0.07, pu + 0.07, pv - 0.07, pv + 0.07, gz(pu, pv) - 0.10, LOW_DECK - 0.22, WOOD, "SNEWT")


def wood_rail(mb, p0, p1, z0, step=0.13):
    """wood porch railing between grid points p0, p1 (u, v) on a deck at z0: top + bottom rails, balusters"""
    top, bot = z0 + 0.95, z0 + 0.10
    bar(mb, (*p0, top), (*p1, top), 0.04, WOOD)
    bar(mb, (*p0, bot), (*p1, bot), 0.03, WOOD)
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = int(L / step)
    for k in range(1, n):
        t = k / n
        u, v = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        bar(mb, (u, v, bot + 0.03), (u, v, top - 0.04), 0.018, WOOD, caps=False)


# yard stair from the lower deck down to the yard, along the N edge running E (ASSUMED position)
SV0, SV1 = PV1 - 0.95, PV1 - 0.12
g_y = gz(PU1 + 1.0, (SV0 + SV1) / 2)
n_r = max(2, round((LOW_DECK - g_y) / 0.18))
r_y = (LOW_DECK - g_y) / n_r
for k in range(1, n_r):
    ua, ub = PU1 + (k - 1) * 0.27, PU1 + k * 0.27
    z = LOW_DECK - k * r_y
    gbox(por, ua, ub, SV0, SV1, z - 0.05, z, WOOD, "SNEWTD")
for vv in (SV0 - 0.03, SV1 + 0.03):                        # stringers
    bar(por_d, (PU1, vv, LOW_DECK - 0.12), (PU1 + (n_r - 1) * 0.27 + 0.10, vv, g_y), 0.035, WOOD)
print("YARD STAIR", n_r, "risers of", round(r_y, 3), "yard", round(g_y, 2))
# railings: E edge of both decks (the lower one stops at the stair), the S edge where the deck passes the ell
for zt in (LOW_DECK, UP_DECK):
    vend = SV0 - 0.05 if zt == LOW_DECK else PV1 - 0.05
    wood_rail(por_d, (PU1 - 0.06, PV0 + 0.05), (PU1 - 0.06, vend), zt)
    wood_rail(por_d, (U_ELL_REAR + 0.02, PV0 + 0.05), (PU1 - 0.06, PV0 + 0.05), zt)
top_y = [(PU1, LOW_DECK + 0.90), (PU1 + (n_r - 1) * 0.27, g_y + r_y + 0.90)]
for vv in (SV0 - 0.04,):
    bar(por_d, (top_y[0][0], vv, top_y[0][1]), (top_y[1][0], vv, top_y[1][1]), 0.035, WOOD)
    bar(por_d, (top_y[1][0], vv, g_y), (top_y[1][0], vv, top_y[1][1] + 0.05), 0.04, WOOD)

# ================================================================== ROOFS: chimney caps, flashings, gutter
for nm, cu0, cu1, cv0, cv1, cz in CHIMNEYS:               # stone caps on 211's halves (craig_209 caps its halves)
    gbox(rf, cu0 - 0.05, cu1 + 0.05, cv0 - 0.05, V_N, cz - 0.06, cz + 0.02, CONC, "SEWTD")
nm, cu0, cu1, cv0, cv1, cz = CHIMNEY_REAR
gbox(rf, cu0 - 0.05, cu1 + 0.05, cv0 - 0.05, cv1 + 0.05, cz - 0.06, cz + 0.02, CONC, "SNEWTD")
for su, sv in ((cu0 + 0.22, cv0 + 0.30), (cu0 + 0.22, cv1 - 0.30)):          # two clay flue pots
    tube(rd, (su, sv, cz + 0.02), (su, sv, cz + 0.30), 0.10, RED, n=8)
# party-wall ridge cap where the two ell roofs meet (v 127.95)
gbox(rf, U_MAIN_REAR, U_ELL_REAR + 0.03, V_S, V_S + 0.14, z_ell(V_S) - 0.05, z_ell(V_S) + 0.04, SILVER, "NEWT")
# metal flashing along the main roof's back edge over the ell, and the porch roof's top edge against the upstand
gbox(rf, U_MAIN_REAR - 0.12, U_MAIN_REAR + 0.02, V_S, V_ELL_N, z_main(U_MAIN_REAR) - 0.02,
     z_main(U_MAIN_REAR) + 0.05, SILVER, "SNEWT")
# half-round gutter on the porch roof eave + a downspout at its S end to the yard
ge = z_porch(U_PORCH_EAVE)
gbox(rd, U_PORCH_EAVE, U_PORCH_EAVE + 0.13, V_PORCH_S, V_N, ge - 0.13, ge - 0.02, SILVER, "SNEWTD")
dv = V_PORCH_S + 0.12
tube(rd, (U_PORCH_EAVE + 0.07, dv, ge - 0.13), (U_PORCH_EAVE + 0.07, dv, gz(U_PORCH_EAVE, dv) + 0.10), 0.04, SILVER,
     n=6)

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_rail", "RAIL_DETAIL", 0),
                         (por, "F_Porch", "PORCH", 1), (por_d, "F_Porch_rail", "RAIL_DETAIL", 0),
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
