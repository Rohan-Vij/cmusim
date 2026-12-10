# 317-319 S. Craig St. (OSM way/173058901): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_317_319.blend \
#       --python blender/reference/craig_317_319/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_317_319_MASSING, no verify / save);
# 2. rebuilds every other child collection of CRAIG_317_319 (FACADE_W / N / E / S, ROOFS, TERRACE, TRIM_DETAIL,
#    SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
# Every wall gets a skin OFF proud of its massing face with recessed openings, so the massing stays the shadow source
# and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   - Street View Sep 2026 from the S Craig St front (pano 40.44511,-79.94874 = G (-7.9, 7.2)): heading 80 fov 90,
#     heading 96 fov 45 (317 frontal), heading 58 fov 45 (319), and from 40.44521,-79.94878 heading 110.
#   - Street View Nov 2024 on Filmore St (pano 40.44529,-79.94852 = G (12.5, 25.5)): heading 185 / 200 (N wall), and
#     from 40.44533,-79.94835 heading 215 (the N wing and the rear from the NE).
#   Positions were measured by back-projecting pixels through a pinhole camera (vertical fov = the URL fov, pitch,
#   heading) fitted to the lidar anchors (corners, cornice h 8.35, gable apexes h 14.40, the dormer at u 10.95, the
#   chimney breast at u 8.1): fit residuals 0.1-0.5 m (helper kept outside the repo; numbers in NOTES.md).
# Frames: G = building grid (massing.py): u east (away from S Craig St), v north, TH 5.0 deg; h = Z - 5.80.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_317_319", "CRAIG_317_319"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
W_, E_, S_, N_, E_N = MS["W_"], MS["E_"], MS["S_"], MS["N_"], MS["E_N"]
VS_N, VN_S = MS["VS_N"], MS["VN_S"]
RAKE_W, RAKE_E, RAKE_E_N = MS["RAKE_W"], MS["RAKE_E"], MS["RAKE_E_N"]
E_WING = MS["E_WING"]
hb = MS["hb"]
Z_BASE = MS["Z_BASE"]
dem_at = MS["dem_at"]
EAVE_TOP = MS["EAVE_TOP"]                            # 8.10: wall boxes run to here

OFF, GW = 0.10, 0.02                   # skin / glass plane (w, metres outward of the massing wall)
H_FLOOR = 1.35                         # ground floor / terrace level (pano: door sills, ~6 risers above the sidewalk)
H_TERR = 1.30                          # terrace paving

BR, SL, SD, RM, WM = "MAT_BrickRed", "MAT_Slate", "MAT_SlateDark", "MAT_RoofMembrane", "MAT_WhiteMetal"
GLASS, DARK, TRIM, STONE = "MAT_GlassDark", "MAT_MullionDark", "MAT_CastStone", "MAT_BrownStone"
AWN, TAN = "MAT_AwningBrown", "MAT_TanTile"

top = bpy.data.collections[TOP]

# ------------------------------------------------------------------ clean the previous facade pass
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # shared: the sash windows read dark
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                # shared: window frames, link mullions, iron gate, vent
mat(TRIM, (0.80, 0.77, 0.69), 0.85)                     # shared: cream cornice, brackets, bargeboards, window hoods
mat(STONE, (0.36, 0.29, 0.24), 0.9)                     # brown rough-faced sandstone base, sills, lintels, caps
mat(AWN, (0.33, 0.19, 0.15), 0.9)                       # Kohli's brown fabric awning, the brown wood door
mat(TAN, (0.70, 0.62, 0.49), 0.85)                      # tan square-tile cladding of 319's kitchen addition
for n in (BR, SL, SD, RM, WM):
    assert n in bpy.data.materials, n                   # from massing.py


# ------------------------------------------------------------------ mesh builder (world coordinates)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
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


def emit(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


DETAIL = "TRIM_DETAIL"


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above.
    Local coordinates (s, w, z): s along a->b, w outward, z world Z."""

    def __init__(s, name, a, b, side):
        s.name, s.side = name, side
        s.a, s.b = a, b
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def quad(s, mb, pts, nrm, m):
        mb.face([s.P(*p) for p in pts], s.N(*nrm), m)

    def rect_w(s, mb, a, b, z0, z1, w, m, sign=1):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, sign, 0), m)

    def rect_s(s, mb, sc, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(sc, w0, z0), (sc, w1, z0), (sc, w1, z1), (sc, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, mb, a, b, w0, w1, z, sign, m):
        if b - a > 1e-4 and w1 - w0 > 1e-4:
            s.quad(mb, [(a, w0, z), (b, w0, z), (b, w1, z), (a, w1, z)], (0, 0, sign), m)

    def box(s, mb, a, b, w0, w1, z0, z1, m, sides="FBTDLR"):
        if b - a < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(mb, a, b, z0, z1, w1, m, 1)
        if "B" in sides: s.rect_w(mb, a, b, z0, z1, w0, m, -1)
        if "T" in sides: s.rect_z(mb, a, b, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(mb, a, b, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(mb, a, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(mb, b, w0, w1, z0, z1, 1, m)


def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF):
    """Flat skin at w_out from s0..s1 (default 0..L), z0..z1, cut by W.holes (a, b, za, zt, nobot);
    reveals run back to the massing face (w 0)."""
    s0 = 0.0 if s0 is None else s0
    s1 = W.L if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt, h[4] or h[2] < z0))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, nobot in H:
        W.rect_z(W.mb, a, b, 0.0, w_out, zt, -1, m)
        W.rect_s(W.mb, a, 0.0, w_out, za, zt, 1, m)
        W.rect_s(W.mb, b, 0.0, w_out, za, zt, -1, m)
        if not nobot:
            W.rect_z(W.mb, a, b, 0.0, w_out, za, 1, m)


def cap(W, sc, z0, z1, sign, m=BR, w_out=OFF):
    """close the open end of a skin at s = sc (sign: +1 faces +s)"""
    W.rect_s(W.mb, sc, 0.0, w_out, z0, z1, sign, m)


def hole(W, a, b, za, zt, nobot=False):
    W.holes.append((a, b, za, zt, nobot))


def frame(W, a, b, za, zt, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=(), m=DARK):
    """window frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    W.box(W.db, a, b, w, w + d, za, za + fw, m, "FT")
    W.box(W.db, a, a + fw, w, w + d, za, zt, m, "FR")
    W.box(W.db, b - fw, b, w, w + d, za, zt, m, "FL")
    W.box(W.db, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        W.box(W.db, a + fw, b - fw, w, w + d * 0.8, z - 0.03, z + 0.03, m, "FTD")
    for x in bars_s:
        W.box(W.db, x - 0.03, x + 0.03, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def window(W, a, b, za, zt, bars_s=(), bars_z=(), sill=STONE, lintel=STONE, lint_h=0.22):
    """punched sash window a..b: hole through the skin, dark glass at GW, frame; stone sill and flat stone lintel"""
    hole(W, a, b, za, zt)
    W.rect_w(W.mb, a, b, za, zt, GW, GLASS)
    frame(W, a, b, za, zt, bars_s=bars_s, bars_z=bars_z)
    # sill / lintel boxes start at the skin plane (w OFF): their top / bottom faces then only meet the reveal faces
    #   edge-on (review fix 5: they used to overlap the reveals coplanar -> flicker)
    if sill:
        W.box(W.db, a - 0.08, b + 0.08, OFF, OFF + 0.06, za - 0.10, za, sill, "FTDLR")
    if lintel:
        W.box(W.mb, a - 0.10, b + 0.10, OFF, OFF + 0.025, zt, zt + lint_h, lintel, "FTDLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def sign(W, name, a, b, z0, z1, text, m=DARK, w0=OFF, d=0.03):
    sg = MB()
    W.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


# cornice: cream crown + frieze board, cream block brackets every ~0.5 m (Street View Sep 2026, both houses)
CZ_BR, CZ_FR, CZ_CR, CZ_TOP = 7.80, 7.98, 8.12, 8.34     # bracket foot, frieze, crown, top (h)
C_PROJ = 0.38


def cornice(W, a, b, brackets=True, ends=""):
    W.box(W.mb, a, b, 0.0, C_PROJ, Z(CZ_CR), Z(CZ_TOP), TRIM, "FTD" + ends)
    W.box(W.mb, a, b, 0.0, OFF + 0.06, Z(CZ_FR), Z(CZ_CR), TRIM, "FD" + ends)
    if brackets:
        n = max(int((b - a) / 0.50), 1)
        for k in range(n):
            x = a + (b - a) * (k + 0.5) / n
            W.box(W.db, x - 0.06, x + 0.06, OFF + 0.06, OFF + 0.24, Z(CZ_BR), Z(CZ_CR), TRIM, "FDLR")


# ================================================================== WEST: the S Craig St front
# s = (V0 - v) on a far-anchored plane so one frame serves both houses: P(sv(v), w, Z(h)).
VA = 30.0
sv = lambda v: VA - v
Wf = Wall("W", (W_, VA), (W_, -10.0), "W")       # outward = west
L_S0, L_S1 = sv(VS_N), sv(S_)                    # 317 front s range
L_N0, L_N1 = sv(N_), sv(VN_S)                    # 319 front s range
Z2 = (5.50, 7.40)                                # 2nd-floor sash windows: sill / head (h), both houses
for v0, v1 in ((7.20, 8.25), (5.25, 6.30), (3.15, 4.20), (0.95, 2.00),            # 317 (pano heading 96)
               (17.45, 18.40), (15.55, 16.50), (13.50, 14.45), (11.30, 12.25)):   # 319 (pano heading 58)
    window(Wf, sv(v1), sv(v0), Z(Z2[0]), Z(Z2[1]), bars_z=[Z((Z2[0] + Z2[1]) / 2)])
# --- 317 ground floor: Kohli's (wood door N, glazed shop door + sidelight, display window S)
a, b = sv(8.22), sv(7.12)                                       # brown wood door
hole(Wf, a, b, Z(H_FLOOR), Z(3.40))
Wf.rect_w(Wf.mb, a, b, Z(H_FLOOR), Z(3.40), 0.03, AWN)
frame(Wf, a, b, Z(H_FLOOR), Z(3.40), fw=0.07, w=0.03, m=TRIM)
Wf.box(Wf.db, b - 0.25, b - 0.20, 0.03, 0.08, Z(2.25), Z(2.40), DARK, "FTDLR")   # handle
a, b = sv(6.54), sv(5.08)                                       # shop door (5.10-6.15) + sidelight, transom
hole(Wf, a, b, Z(H_FLOOR), Z(4.00))
Wf.rect_w(Wf.mb, a, b, Z(H_FLOOR), Z(4.00), GW, GLASS)
frame(Wf, a, b, Z(H_FLOOR), Z(4.00), fw=0.07, bars_z=[Z(3.42)], bars_s=[sv(6.15)])
a, b = sv(3.54), sv(1.71)                                       # display window
hole(Wf, a, b, Z(1.88), Z(3.95))
Wf.rect_w(Wf.mb, a, b, Z(1.88), Z(3.95), GW, GLASS)
frame(Wf, a, b, Z(1.88), Z(3.95), fw=0.07, bars_s=[(a + b) / 2])
Wf.box(Wf.db, a - 0.06, b + 0.06, OFF, OFF + 0.06, Z(1.78), Z(1.88), STONE, "FTDLR")
# brown fabric awning (v 0.85..8.65): wall line h 5.00 -> front edge h 4.35 at 0.95 m out (lidar 4.1-4.4 at
#   u 3.7-4.4), 0.43 m valance; closed triangular ends
AW0, AW1, AWP = sv(8.65), sv(0.85), 0.95
za_w, za_f, za_v = Z(5.00), Z(4.35), Z(3.92)
AWM = MB()
Wf.quad(AWM, [(AW0, OFF, za_w), (AW1, OFF, za_w), (AW1, AWP, za_f), (AW0, AWP, za_f)], (0, 0.6, 1), AWN)
Wf.quad(AWM, [(AW0, OFF, za_w), (AW1, OFF, za_w), (AW1, AWP, za_f), (AW0, AWP, za_f)], (0, -0.6, -1), AWN)
Wf.rect_w(AWM, AW0, AW1, za_v, za_f, AWP, AWN, 1)
Wf.rect_w(AWM, AW0, AW1, za_v, za_f, AWP - 0.01, AWN, -1)
for sc, sg in ((AW0, -1), (AW1, 1)):
    Wf.quad(AWM, [(sc, OFF, za_w), (sc, AWP, za_f), (sc, AWP, za_v), (sc, OFF, za_f - 0.15)], (sg, 0, 0), AWN)
    Wf.quad(AWM, [(sc, OFF, za_w), (sc, AWP, za_f), (sc, AWP, za_v), (sc, OFF, za_f - 0.15)], (-sg, 0, 0), AWN)
emit(AWM, "F_W_awning", "FACADE_W")
sign(Wf, "SIGN_1", sv(8.0), sv(1.5), za_v + 0.04, za_f - 0.03, "KOHLI'S INDIAN IMPORTS & FOOD MART",
     m=AWN, w0=AWP + 0.002, d=0.01)
# --- 319 ground floor: glazed double door with transom (v 15.58-16.88), tall window (v 12.08-13.12), stone lintels
a, b = sv(16.88), sv(15.58)
hole(Wf, a, b, Z(H_FLOOR), Z(4.20))
Wf.rect_w(Wf.mb, a, b, Z(H_FLOOR), Z(4.20), GW, GLASS)
frame(Wf, a, b, Z(H_FLOOR), Z(4.20), fw=0.08, bars_z=[Z(3.90)], bars_s=[(a + b) / 2])
Wf.box(Wf.mb, a - 0.12, b + 0.12, OFF, OFF + 0.03, Z(4.20), Z(4.47), STONE, "FTDLR")
a, b = sv(13.12), sv(12.08)
hole(Wf, a, b, Z(1.75), Z(4.10))
Wf.rect_w(Wf.mb, a, b, Z(1.75), Z(4.10), GW, GLASS)
frame(Wf, a, b, Z(1.75), Z(4.10), fw=0.07, bars_z=[Z(3.55)])
Wf.box(Wf.mb, a - 0.12, b + 0.12, OFF, OFF + 0.03, Z(4.10), Z(4.45), STONE, "FTDLR")
Wf.box(Wf.db, a - 0.06, b + 0.06, OFF, OFF + 0.06, Z(1.65), Z(1.75), STONE, "FTDLR")
# skins (brick from the base to the wall top; the terrace hides the base below h 1.3), ends closed at the recess
skin(Wf, Z_BASE, Z(EAVE_TOP), BR, s0=L_S0, s1=L_S1)
cap(Wf, L_S0, Z_BASE, Z(EAVE_TOP), -1)
skin(Wf, Z_BASE, Z(EAVE_TOP), BR, s0=L_N0 - OFF, s1=L_N1)
cap(Wf, L_N1, Z_BASE, Z(EAVE_TOP), 1)
cornice(Wf, L_S0 - C_PROJ, L_S1, ends="L")
cornice(Wf, L_N0 - C_PROJ, L_N1 + C_PROJ, ends="LR")
emit_wall(Wf)

# --- recess returns (u 4.6..6.0 on 317's N face and 319's S face): cornice returns only (massing brick)
Rs = Wall("Rs", (6.00, VS_N), (W_, VS_N), "W")       # outward +v (north), s = 6.0 - u
cornice(Rs, 0.0, 6.00 - W_, brackets=True, ends="L")
emit_wall(Rs)
Rn = Wall("Rn", (W_, VN_S), (6.00, VN_S), "W")       # outward -v (south), s = u - 4.6
cornice(Rn, 0.0, 6.00 - W_, brackets=True, ends="R")
emit_wall(Rn)

# --- the glazed link front (u 6.0, v 9.05..10.55): curtain wall h 1.35..7.43, transoms 3.70 / 5.56, glass doors,
#   brick fascia to the roof (7.85)
Lk = Wall("Lk", (6.00, VN_S), (6.00, VS_N), "W")     # outward west, s = 10.55 - v
LL = Lk.L
Lk.rect_w(Lk.mb, 0.0, LL, Z(H_FLOOR), Z(7.43), GW, GLASS)
frame(Lk, 0.0, LL, Z(H_FLOOR), Z(7.43), fw=0.08, bars_z=[Z(3.70), Z(5.56)], bars_s=[LL / 2])
Lk.box(Lk.db, 0.25, LL - 0.25, GW, GW + 0.06, Z(H_FLOOR), Z(3.62), DARK, "F")   # pair of glass doors (frames)
Lk.box(Lk.mb, -0.02, LL + 0.02, 0.0, OFF, Z(7.43), Z(7.85), BR, "FD")            # fascia
emit_wall(Lk)

# --- 319's S cross-gable face over the link (brick cap at v 10.35): the narrow attic window (pano heading 58)
Sx = Wall("Sx", (W_, 10.35), (E_N, 10.35), "S")      # outward -v, s = u - 4.6
a, b = 7.40 - W_, 7.90 - W_
Sx.rect_w(Sx.db, a, b, Z(8.75), Z(10.10), 0.012, GLASS)
frame(Sx, a, b, Z(8.75), Z(10.10), fw=0.06, d=0.04, w=0.012, bars_z=[Z(9.42)], m=TRIM)
Sx.box(Sx.db, a - 0.06, b + 0.06, 0.0, 0.08, Z(8.67), Z(8.76), STONE, "FTDLR")
emit_wall(Sx)

# ================================================================== front + rear gables (black slate faces)
# bargeboards (cream, weathered) following the broken (gambrel) rake of M_Gable_* with a cream kneeler return at each
#   knee (front pano Sep 2026), a cream hooded double window in every gable (front: pano; rear: Google 3D from the E,
#   review fix 4), a vent slit and the bellcast slate flare over the cornice on the fronts.
def gable_sides(prof):
    """M_Gable_* profile [(v, h)...] (bottom 2 points, N eave, N knee, ridge, S knee, S eave) ->
    S side [(v, h) eave, knee, ridge], N side likewise"""
    return [prof[6], prof[5], prof[4]], [prof[2], prof[3], prof[4]]


GS_S, GS_N = gable_sides(MS["GABLE_S"]), gable_sides(MS["GABLE_N"])
GABLES = [  # (name, u_face, sides, front)
    ("S_w", RAKE_W, GS_S, True), ("N_w", RAKE_W, GS_N, True),
    ("S_e", RAKE_E, GS_S, False), ("N_e", RAKE_E_N, GS_N, False)]
H_RIDGE = 14.40
GWIN = (9.20, 10.55, 10.95)            # gable window sill / head, hood top (front pano: ~9.2-10.7)
GB = MB()
GD = MB()
GWALLS = []
for nm, uf, sides, front in GABLES:
    if front:
        Wg = Wall("g" + nm, (uf, VA), (uf, -10.0), "W")        # outward west, s = 30 - v
    else:
        Wg = Wall("g" + nm, (uf, -10.0), (uf, VA), "E")        # outward east, s = v + 10
    GWALLS.append(Wg)
    s_of = (lambda v: VA - v) if front else (lambda v: v + 10.0)
    vr = sides[0][2][0]
    D = 0.30                                                     # board depth (vertical)
    for k, side in enumerate(sides):
        w0 = 0.03 + 0.006 * k
        pts = [(side[0][0], side[0][1]), (side[1][0], side[1][1] + 0.02), (vr, H_RIDGE + 0.04)]
        for (va, ha), (vb, hb2) in zip(pts, pts[1:]):
            P1, P2 = (s_of(va), w0, Z(ha)), (s_of(vb), w0, Z(hb2))
            P3, P4 = (s_of(vb), w0, Z(hb2 - D)), (s_of(va), w0, Z(ha - D))
            Wg.quad(GB, [P1, P2, P3, P4], (0, 1, 0), TRIM)
            Wg.quad(GB, [(P4[0], 0.0, P4[2]), (P3[0], 0.0, P3[2]), P3, P4], (0, 0, -1), TRIM)   # underside
            Wg.quad(GB, [(P1[0], 0.0, P1[2]), (P2[0], 0.0, P2[2]), P2, P1], (0, 0, 1), TRIM)    # top edge
        if front:
            # cream kneeler: a short level return off the bargeboard at the knee, pointing away from the ridge
            vk, hk = side[1]
            tr = 1 if vr > vk else -1                              # +1: the ridge lies toward +v
            ka, kb = sorted((s_of(vk + 0.05 * tr), s_of(vk - 0.30 * tr)))
            Wg.box(GD, ka, kb, 0.0, 0.12, Z(hk) - 0.16, Z(hk) + 0.02, TRIM, "FTDLR")
    if front:
        # bellcast flare: slate skirt from the face (h 8.95) out over the cornice crown (h 8.34, 0.25 out)
        hf0, hf1, wf = 8.95, CZ_TOP, C_PROJ - 0.15
        (ve0, he0), (vk0, hk0) = sides[0][0], sides[0][1]
        (ve1, he1), (vk1, hk1) = sides[1][0], sides[1][1]
        v_lo = ve0 + (hf0 - he0) / (hk0 - he0) * (vk0 - ve0)
        v_hi = ve1 + (hf0 - he1) / (hk1 - he1) * (vk1 - ve1)
        a0, a1 = s_of(v_hi), s_of(v_lo)
        b0, b1 = s_of(ve1 + 0.05), s_of(ve0 - 0.05)
        Wg.quad(GD, [(a0, 0.0, Z(hf0)), (a1, 0.0, Z(hf0)), (b1, wf, Z(hf1)), (b0, wf, Z(hf1))], (0, 0.6, 1), SD)
        Wg.quad(GD, [(a0, 0.0, Z(hf0)), (b0, wf, Z(hf1)), (b0, 0.0, Z(hf1))], (-1, 0, 0), SD)
        Wg.quad(GD, [(a1, 0.0, Z(hf0)), (b1, wf, Z(hf1)), (b1, 0.0, Z(hf1))], (1, 0, 0), SD)
        Wg.rect_w(GD, *sorted((s_of(vr + 0.08), s_of(vr - 0.08))), Z(12.20), Z(13.20), 0.012, DARK)  # vent slit
    # double window (2 sashes, each 1-over-1) on the slate face, cream casing, sill and hood
    wa, wb = sorted((s_of(vr + 0.95), s_of(vr - 0.95)))   # ~1.9 m (pano heading 96: 1.83 m; heading 110 ~2 m)
    za_, zt_ = Z(GWIN[0]), Z(GWIN[1])
    Wg.rect_w(GD, wa, wb, za_, zt_, 0.015, GLASS)
    frame(Wg, wa, wb, za_, zt_, fw=0.07, d=0.05, w=0.015, bars_s=[(wa + wb) / 2], bars_z=[(za_ + zt_) / 2], m=DARK)
    Wg.box(GD, wa - 0.10, wa, 0.0, 0.07, za_, zt_, TRIM, "FL")                      # casing
    Wg.box(GD, wb, wb + 0.10, 0.0, 0.07, za_, zt_, TRIM, "FR")
    Wg.box(GD, wa - 0.12, wb + 0.12, 0.0, 0.10, za_ - 0.10, za_, TRIM, "FTDLR")     # sill
    Wg.box(GB, wa - 0.22, wb + 0.22, 0.0, 0.16, zt_, Z(GWIN[2]), TRIM, "FTDLR")    # hood (entablature)
emit(GB, "F_Gables", "ROOFS")
for Wg in GWALLS:
    if Wg.db.f:
        emit(Wg.db, f"F_{Wg.name}_frames", DETAIL, collide=False)
emit(GD, "F_Gables_detail", DETAIL, collide=False)

# ================================================================== NORTH: Filmore St wall of 319 (v 19.35)
# s = E_N - u (outward north). Openings back-projected from the Filmore St panos (NOTES.md): staggered stair-hall
#   column under the dormer, a wide east window, a narrow west window under the corbelled chimney breast.
Nw = Wall("N", (E_N, N_), (W_, N_), "N")
su = lambda u: E_N - u
H_NBASE = 1.10                                   # rough stone base (pano: top h 1.0-1.2)
for u0, u1, z0, z1 in ((7.60, 8.60, 2.35, 3.95),           # ground, W (under the chimney breast)
                       (11.00, 11.80, 1.95, 3.20),         # ground, middle
                       (13.95, 15.95, 1.95, 3.25),         # ground, E (wide)
                       (11.00, 11.80, 4.35, 6.10),         # stair landing
                       (14.40, 15.60, 5.40, 7.35)):        # 2nd floor, E
    window(Nw, su(u1), su(u0), Z(z0), Z(z1), bars_z=[Z((z0 + z1) / 2)] if u1 - u0 < 1.5 else [],
           bars_s=[su((u0 + u1) / 2)] if u1 - u0 >= 1.5 else [], lint_h=0.25)
# glass-block basement window in the stone base
Nw.rect_w(Nw.db, su(14.90), su(13.80), Z(0.30), Z(0.85), OFF + 0.056, WM)
skin(Nw, Z(H_NBASE), Z(EAVE_TOP), BR, s0=0.0, s1=Nw.L + OFF)
Nw.box(Nw.mb, -0.0, Nw.L + OFF + 0.05, 0.0, OFF + 0.05, Z_BASE, Z(H_NBASE), STONE, "FTR")    # stone base
Nw.box(Nw.mb, -OFF, 0.0, 0.0, OFF, Z(5.80), Z(8.00), BR, "FL")   # to M_Gable_N's foot                       # NE corner above the wing
# corbelled chimney breast (u 7.0-9.2): rises through the cornice into M_Chimney_N_west; stepped corbels
#   down to a pendant at h 4.7 (pano)
for u0, u1, z0, z1 in ((7.00, 9.20, 6.10, 8.35), (7.30, 8.90, 5.60, 6.10), (7.60, 8.60, 5.10, 5.60),
                       (7.95, 8.25, 4.70, 5.10)):
    Nw.box(Nw.mb, su(u1), su(u0), OFF - 0.01, OFF + 0.12, Z(z0), Z(z1), BR, "FTDLR")
for u in (7.65, 8.10, 8.55):                                                              # recessed slots
    Nw.rect_w(Nw.db, su(u + 0.06), su(u - 0.06), Z(6.40), Z(7.80), OFF + 0.135, SD)   # matte (DARK reflects the sky)
# cornice, broken by the chimney breast and the wall dormer
cornice(Nw, su(18.35), su(11.95), ends="LR")
cornice(Nw, su(9.95), su(9.20), ends="LR")
cornice(Nw, su(7.00), su(W_), ends="L")
# review nit: the cream crown runs on across the chimney breast in the Filmore pano (0.12 further out, on the breast)
Nw.box(Nw.mb, su(9.20), su(7.00), OFF + 0.12, C_PROJ + 0.12, Z(CZ_CR), Z(CZ_TOP), TRIM, "FTDLR")
# wall dormer (u 9.95..11.95): a brick face 0.42 proud of the wall (v 19.77, in front of the main roof's eave at
#   v 19.70, which would otherwise cross the window) from h 7.10 to the gable (eaves 10.05, apex 11.15, as M_Dormer_N),
#   a round-arched window (u 10.53..11.37, sill 7.30, spring 9.00, apex 9.42), stone coping and kneelers
DW = 0.42
d0, d1 = su(11.95), su(9.95)
wa, wb = su(11.37), su(10.53)
r_ = (wb - wa) / 2
sc_ = (wa + wb) / 2
zs_, zsp = Z(7.30), Z(9.00)
zd0, ze, zr = Z(7.10), Z(10.05), Z(11.15)
arc = [(sc_ - r_ * math.cos(math.pi * k / 8), zsp + r_ * math.sin(math.pi * k / 8)) for k in range(9)]
Q = Nw.mb
Nw.rect_w(Q, d0, wa, zd0, ze, DW, BR)
Nw.rect_w(Q, wb, d1, zd0, ze, DW, BR)
Nw.rect_w(Q, wa, wb, zd0, zs_, DW, BR)
Nw.quad(Q, [(wa, DW, zsp)] + [(x, DW, z) for x, z in arc[:5]] + [(sc_, DW, ze), (wa, DW, ze)], (0, 1, 0), BR)
Nw.quad(Q, [(x, DW, z) for x, z in arc[4:]] + [(wb, DW, ze), (sc_, DW, ze)], (0, 1, 0), BR)
Nw.quad(Q, [(d0, DW, ze), (d1, DW, ze), ((d0 + d1) / 2, DW, zr)], (0, 1, 0), BR)
Nw.rect_s(Q, d0, 0.0, DW, zd0, ze, -1, BR)
Nw.rect_s(Q, d1, 0.0, DW, zd0, ze, 1, BR)
Nw.rect_z(Q, d0, d1, OFF, DW, zd0, -1, BR)
GWd = DW - 0.06                                                    # window glass plane (shallow recess, still in
#                                                                    front of the eave at v 19.70)
Nw.quad(Q, [(wa, GWd, zs_), (wb, GWd, zs_), (wb, GWd, zsp)] + [(x, GWd, z) for x, z in arc[::-1]][1:-1] +
        [(wa, GWd, zsp)], (0, 1, 0), GLASS)
Nw.rect_s(Q, wa, GWd, DW, zs_, zsp, 1, BR)
Nw.rect_s(Q, wb, GWd, DW, zs_, zsp, -1, BR)
Nw.rect_z(Q, wa, wb, GWd, DW, zs_, 1, STONE)
for (x0, z0), (x1, z1) in zip(arc, arc[1:]):                         # arch soffit
    Nw.quad(Q, [(x0, GWd, z0), (x1, GWd, z1), (x1, DW, z1), (x0, DW, z0)], (sc_ - (x0 + x1) / 2, 0, zsp - (z0 + z1) / 2), BR)
frame(Nw, wa, wb, zs_, zsp, fw=0.06, d=0.04, w=GWd, bars_z=[zsp - 0.03], m=TRIM)
Nw.box(Nw.db, wa - 0.08, wb + 0.08, DW - 0.02, DW + 0.06, zs_ - 0.10, zs_ + 0.005, STONE, "FTDLR")
# coping on the rakes and kneelers
CP = 0.22
for (xa, za), (xb, zb) in (((d0 - 0.08, ze), ((d0 + d1) / 2, zr + 0.06)), ((d1 + 0.08, ze), ((d0 + d1) / 2, zr + 0.06))):
    Nw.quad(Nw.mb, [(xa, DW + 0.04, za), (xb, DW + 0.04, zb), (xb, DW + 0.04, zb + CP), (xa, DW + 0.04, za + CP)],
            (0, 1, 0), STONE)
    Nw.quad(Nw.mb, [(xa, -0.4, za + CP), (xb, -0.4, zb + CP), (xb, DW + 0.04, zb + CP), (xa, DW + 0.04, za + CP)],
            (0, 0, 1), STONE)
for x0, x1 in ((d0 - 0.12, d0 + 0.22), (d1 - 0.22, d1 + 0.12)):
    Nw.box(Nw.mb, x0, x1, 0.0, DW + 0.10, ze - 0.30, ze, STONE, "FTDLR")
emit_wall(Nw)

# ================================================================== EAST: rear walls (estimates; NOTES.md)
# 319's rear wall above its kitchen addition (u 18.35, v 15.0..19.35, h 5.80..8.10): door out to the wing roof (pano
#   heading 215 shows a door and a rail on the roof deck at the NE)
En = Wall("En", (E_N, 15.0), (E_N, N_), "E")          # outward east, s = v - 15
hole(En, 2.00, 2.90, Z(5.82), Z(7.85))
En.rect_w(En.mb, 2.00, 2.90, Z(5.82), Z(7.85), 0.03, DARK)
frame(En, 2.00, 2.90, Z(5.82), Z(7.85), w=0.03, m=TRIM)
# review fix 5: the skin stops at M_Gable_N's foot (h 8.00) and, south of v 16.05, under M_Cross_N's eave (h 7.85)
skin(En, Z(5.80), Z(7.85), BR, s0=0.0, s1=En.L + OFF)
skin(En, Z(7.85), Z(8.00), BR, s0=16.05 - 15.0, s1=En.L + OFF)
cap(En, 16.05 - 15.0, Z(7.85), Z(8.00), -1)
emit_wall(En)

# 319's kitchen addition: tan square-tile cladding on a low brick base (pano heading 215)
H_WB = 0.70
Wn = Wall("WingN", (E_WING, N_), (E_N, N_), "N")        # N face on Filmore St, s = 23.2 - u
window(Wn, 23.20 - 22.70, 23.20 - 21.90, Z(2.20), Z(5.30), sill=TAN, lintel=None)       # tall window, E end
Wn.rect_w(Wn.mb, 23.20 - 20.00, 23.20 - 19.30, Z(0.90), Z(2.30), OFF + 0.02, DARK)      # boarded opening
skin(Wn, Z(H_WB), Z(MS["WING_N_TOP"]), TAN, s0=-OFF, s1=Wn.L)
Wn.box(Wn.mb, -OFF - 0.02, Wn.L, 0.0, OFF + 0.03, Z_BASE, Z(H_WB), BR, "FTL")
Wn.box(Wn.mb, -OFF - 0.02, Wn.L, 0.0, OFF + 0.05, Z(MS["WING_N_TOP"]) - 0.02, Z(MS["WING_N_TOP"]) + 0.06, WM, "FTDL")
emit_wall(Wn)
We = Wall("WingE", (E_WING, 10.50), (E_WING, N_), "E")  # rear (E) face, s = v - 10.5
hole(We, 2.40, 3.40, Z(0.30), Z(2.45))                                                   # back door (estimate)
We.rect_w(We.mb, 2.40, 3.40, Z(0.30), Z(2.45), 0.04, DARK)
We.box(We.mb, 2.20, 3.60, OFF, OFF + 0.70, Z(2.65), Z(2.72), WM, "FTDLR")               # door hood
skin(We, Z(H_WB), Z(MS["WING_N_TOP"]), TAN, s0=0.0, s1=We.L + OFF)
We.box(We.mb, 0.0, 2.40, 0.0, OFF + 0.03, Z_BASE, Z(H_WB), BR, "FTR")
We.box(We.mb, 3.40, We.L + OFF + 0.02, 0.0, OFF + 0.03, Z_BASE, Z(H_WB), BR, "FTLR")
emit_wall(We)

# 317's rear wing (brick, two storeys, flat roof 7.8): rear windows and a service door (estimates)
Ws = Wall("WingS", (E_WING, S_), (E_WING, 8.85), "E")   # outward east, s = v
for v0, v1 in ((1.40, 2.40), (4.20, 5.20)):
    window(Ws, v0, v1, Z(4.80), Z(6.60), bars_z=[Z(5.70)])
    window(Ws, v0, v1, Z(1.90), Z(3.60), bars_z=[Z(2.75)])
window(Ws, 6.80, 7.80, Z(4.80), Z(6.60), bars_z=[Z(5.70)])
hole(Ws, 6.80, 7.80, Z(0.45), Z(2.60))
Ws.rect_w(Ws.mb, 6.80, 7.80, Z(0.45), Z(2.60), 0.03, DARK)
skin(Ws, Z_BASE, Z(7.90), BR, s0=0.0, s1=Ws.L)
cap(Ws, Ws.L, Z_BASE, Z(7.90), 1)
Ws.box(Ws.mb, 0.0, Ws.L + 0.03, -0.25, OFF + 0.04, Z(7.88), Z(7.98), WM, "FTDR")        # coping
emit_wall(Ws)
# one-storey rear link (u 18.55..21.60, v 8.83..10.52): service door on its E face (estimate)
Wl = Wall("LinkR", (21.60, 8.83), (21.60, 10.52), "E")
hole(Wl, 0.35, 1.30, Z(0.45), Z(2.55))
Wl.rect_w(Wl.mb, 0.35, 1.30, Z(0.45), Z(2.55), 0.03, DARK)
skin(Wl, Z_BASE, Z(4.45), BR, s0=0.0, s1=Wl.L)
Wl.box(Wl.mb, 0.0, Wl.L, -0.25, OFF + 0.04, Z(4.43), Z(4.53), WM, "FTD")                 # coping
emit_wall(Wl)

# ================================================================== ROOFS: ridge caps, chimney caps, roof-deck rail
RF = MB()
RD = MB()


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="TDNESW"):
    P = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
    b = [Vector((x, y, z0)) for x, y in P]
    t = [Vector((x, y, z1)) for x, y in P]
    if "T" in sides:
        mb.face(t, (0, 0, 1), m)
    if "D" in sides:
        mb.face(b[::-1], (0, 0, -1), m)
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        j = (i + 1) % 4
        c = (b[i] + b[j]) / 2 - (b[0] + b[2]) / 2
        mb.face([b[i], b[j], t[j], t[i]], c, m)


# ridge caps (dark metal rolls) on the E-W ridges and the cross-gable ridges; nearly flush (+1.5 cm) so they read as
#   a dark ridge line without lifting the lidar-fitted ridge (a +6 cm cap moved the roof median 0.126 -> 0.170)
# (ends 6 cm proud of the gable faces, past the bargeboards, so they are not coplanar with them)
for u0, u1, v in ((RAKE_W - 0.06, RAKE_E + 0.06, 5.45), (RAKE_W - 0.06, RAKE_E_N + 0.06, 16.05)):
    gbox(RD, u0, u1, v - 0.07, v + 0.07, Z(H_RIDGE) - 0.10, Z(H_RIDGE) + 0.015, DARK, "TNSEW")
for v0, v1 in ((-0.34, 5.45), (10.31, 16.05)):
    gbox(RD, 11.63, 11.77, v0, v1, Z(13.78) - 0.06, Z(13.78) + 0.015, DARK, "TEWS")   # N end buried in the main roof
# chimney caps: one corbelled course round each stack
for nm, u0, u1, v0, v1, t in MS["CHIMNEYS"]:
    gbox(RF, u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, Z(t) - 0.22, Z(t) - 0.08, BR, "TDNESW")
    if not any(f[0].replace("Flue", "Chimney") == nm for f in MS["FLUES"]):
        gbox(RD, u0 + 0.12, u1 - 0.12, v0 + 0.12, v1 - 0.12, Z(t), Z(t) + 0.01, DARK, "T")   # flue opening
# metal flue on the rear-apex base (review fix 6): a rain-cap band and a dark top
for nm, u0, u1, v0, v1, b_, t in MS["FLUES"]:
    gbox(RF, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, Z(t) - 0.10, Z(t) + 0.02, WM, "TDNESW")
    gbox(RD, u0 + 0.03, u1 - 0.03, v0 + 0.03, v1 - 0.03, Z(t) + 0.02, Z(t) + 0.03, DARK, "T")
emit(RF, "F_Roofs", "ROOFS")
# rail on 319's kitchen-wing roof deck (pano heading 215): along the N parapet and round the deck by the door
RH = 1.07
zr0 = Z(MS["WING_N_TOP"])
rail_pts = [(18.40, 16.80), (19.50, 16.80), (19.50, 19.25), (18.40, 19.25)]
for (ua, va), (ub, vb) in zip(rail_pts, rail_pts[1:]):
    L = math.hypot(ub - ua, vb - va)
    n = max(int(L / 1.2), 1)
    for k in range(n + 1):
        u, v = ua + (ub - ua) * k / n, va + (vb - va) * k / n
        gbox(RD, u - 0.025, u + 0.025, v - 0.025, v + 0.025, zr0, zr0 + RH, DARK, "NESW")
    gbox(RD, min(ua, ub) - 0.025, max(ua, ub) + 0.025, min(va, vb) - 0.025, max(va, vb) + 0.025,
         zr0 + RH - 0.05, zr0 + RH, DARK, "TDNESW")
    gbox(RD, min(ua, ub) - 0.015, max(ua, ub) + 0.015, min(va, vb) - 0.015, max(va, vb) + 0.015,
         zr0 + 0.50, zr0 + 0.54, DARK, "TDNESW")
# unit louvres on the kitchen HVAC (W faces)
for nm, u0, u1, v0, v1, t, m in MS["BOXES"]:
    if nm.startswith("M_Unit"):
        zb = Z(MS["WING_N_TOP"] if v0 > 10 else 7.8) + 0.15
        P0, P1 = Vector((*G(u0 - 0.012, v0 + 0.2), 0)), Vector((*G(u0 - 0.012, v1 - 0.2), 0))
        RD.face([P0 + Vector((0, 0, zb)), P1 + Vector((0, 0, zb)), P1 + Vector((0, 0, Z(t) - 0.15)),
                 P0 + Vector((0, 0, Z(t) - 0.15))], Vector((*G(-1, 0), 0)) - Vector((*G(0, 0), 0)), DARK)
emit(RD, "F_Roof_detail", DETAIL, collide=False)

# ================================================================== TERRACE (raised ~1.3 m above S Craig St)
# A raised terrace in front of both houses (Street View Sep 2026, panos heading 80 and 50; review fix 3): stone paving
#   at h 1.30 and a stair of 6 risers between the houses (v 8.60..10.60) up to the link entry with an iron gate.
#   319 (N of the stair): the old patio wall, solid brick with a stone cap, ~1 m above the terrace (top h 2.35), along
#     S Craig and the Filmore end (it stands in the 2024 lidar's tent cells).
#   317 (S of the stair): a low brick planter on the sidewalk line (u 0.30..0.70, top h 0.30, shrubs bed behind it) and
#     the terrace edge set back to u 1.20 with a black iron rail (detail, no collision). Everything here stays < 2 m
#     above the DEM (no model-only lidar cells; the rail posts are too thin for the raycast).
TR = MB()
U_T, U_P = 0.30, 0.65
U_E3 = 1.20                                       # 317 terrace edge
H_PAR_N = 2.35                                    # 319 patio wall top
H_PLT = 0.30                                      # 317 planter wall top
V_ST0, V_ST1, U_ST1 = 8.60, 10.60, 1.90
z_t = Z(H_TERR)
zb_ = Z_BASE
# paving blocks (top = stone, sides = brick): S part, N part, the strip behind the stair and the link recess
for u0, u1, v0, v1 in ((U_E3, W_, S_, V_ST0), (U_T, W_, V_ST1, N_), (U_ST1, W_, V_ST0, V_ST1),
                       (W_ - 0.02, 6.00, VS_N, VN_S)):
    P = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
    b = [Vector((x, y, zb_)) for x, y in P]
    t = [Vector((x, y, z_t)) for x, y in P]
    TR.face(t, (0, 0, 1), STONE)
    for i in range(4):
        j = (i + 1) % 4
        c = (b[i] + b[j]) / 2 - (b[0] + b[2]) / 2
        TR.face([b[i], b[j], t[j], t[i]], c, BR)
# 319 patio wall + cap along the sidewalk and the Filmore St end
for u0, u1, v0, v1 in ((U_T, U_P, V_ST1, N_), (U_P, W_, N_ - 0.35, N_)):
    gbox(TR, u0, u1, v0, v1, z_t, Z(H_PAR_N) - 0.08, BR, "NESW")
    gbox(TR, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, Z(H_PAR_N) - 0.08, Z(H_PAR_N), STONE)
# 317 planter: brick wall with a stone cap on the sidewalk line, a planting bed behind it up to the terrace edge
gbox(TR, U_T, U_T + 0.40, S_, V_ST0, zb_, Z(H_PLT) - 0.05, BR, "NESW")
gbox(TR, U_T - 0.03, U_T + 0.43, S_, V_ST0, Z(H_PLT) - 0.05, Z(H_PLT), STONE, "TDNESW")
gbox(TR, U_T + 0.40, U_E3, S_, V_ST0, zb_, Z(H_PLT) - 0.12, STONE, "TS")       # bed (mulch)
# the stair: 6 risers from the sidewalk to the terrace; its S side is now open above the planter
z_sw = max(dem_at(*G(U_T - 0.5, 9.6)), Z_BASE + 0.05)
nr = 6
rise = (z_t - z_sw) / nr
tread = (U_ST1 - U_T) / (nr - 1)
for k in range(nr - 1):
    u0 = U_T + k * tread
    gbox(TR, u0, U_ST1, V_ST0, V_ST1, zb_, z_sw + rise * (k + 1), STONE, "TW")
    ua, ub = u0, (u0 + tread if k < nr - 2 else U_ST1)
    if ua < U_E3:                                   # S side of each step (stops at the S paving block)
        ub = min(ub, U_E3)
        P = [Vector((*G(ua, V_ST0), zb_)), Vector((*G(ub, V_ST0), zb_)),
             Vector((*G(ub, V_ST0), z_sw + rise * (k + 1))), Vector((*G(ua, V_ST0), z_sw + rise * (k + 1)))]
        TR.face(P, Vector((*G(0, -1), 0)) - Vector((*G(0, 0), 0)), STONE)
# the riser face of the S paving block above the stair is closed by its own N side
emit(TR, "F_Terrace", "TERRACE")
# iron stair rails, the 317 terrace-edge rail and the gate at the link entry (detail)
IR = MB()
for v in (V_ST0 + 0.10, V_ST1 - 0.10):
    for k in range(nr):
        u = U_T + 0.15 + k * (U_ST1 - U_T - 0.3) / (nr - 1)
        zt_ = z_sw + rise * min(k + 1, nr)
        gbox(IR, u - 0.02, u + 0.02, v - 0.02, v + 0.02, zt_, zt_ + 0.95, DARK, "NESW")
    pa, pb = Vector((*G(U_T + 0.15, v), z_sw + rise + 0.95)), Vector((*G(U_ST1 - 0.15, v), z_t + 0.95))
    dz = Vector((0, 0, 0.05))
    IR.face([pa, pb, pb + dz, pa + dz], Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0)), DARK)
    IR.face([pa, pb, pb + dz, pa + dz], Vector((*G(0, -1), 0)) - Vector((*G(0, 0), 0)), DARK)
U_RL, RL_H = U_E3 + 0.06, 0.95                     # 317 edge rail: posts ~1.2 m, top + mid rails
n_p = 8
for k in range(n_p):
    v = 0.15 + (V_ST0 - 0.30) * k / (n_p - 1)
    gbox(IR, U_RL - 0.02, U_RL + 0.02, v - 0.02, v + 0.02, z_t, z_t + RL_H, DARK, "NESW")
for zz, hh in ((z_t + RL_H - 0.04, 0.04), (z_t + 0.12, 0.03)):
    gbox(IR, U_RL - 0.025, U_RL + 0.025, 0.12, V_ST0 - 0.12, zz, zz + hh, DARK, "TDNESW")
GT = Wall("Gate", (W_, VN_S), (W_, VS_N), "W")
for k in range(13):
    x = 0.05 + (GT.L - 0.10) * k / 12
    GT.box(IR, x - 0.012, x + 0.012, -0.012, 0.012, z_t, z_t + 2.05 + 0.25 * math.sin(math.pi * k / 12), DARK, "FBLR")
for zz in (z_t + 0.12, z_t + 1.95):
    GT.box(IR, 0.0, GT.L, -0.02, 0.02, zz, zz + 0.04, DARK, "FBTD")
emit(IR, "F_Terrace_iron", DETAIL, collide=False)

# ================================================================== SOUTH: the cross-gable wall of 317 above 407
# The brick gable end of M_Cross_S at v -0.30 (it overhangs 407's parapet by 0.3 m). Review fix 2: Google 3D from the
#   S shows two dark windows, roughly symmetric about the ridge: u 8.0-8.8 and 13.5-14.3, sill h 8.6, head h 9.9
#   (+-0.5 m), with stone sills and lintels as on the front. A brick skin OFF proud carries them; it only starts at
#   h 8.05, above 407's coping (Z 13.82), so nothing pokes into 407. Stone coping on the gambrel rakes (Google 3D
#   shows a light edge).
Sw = Wall("S", (W_ - 0.15, -0.30), (E_ + 0.10, -0.30), "S")   # outward -v, s = u - 4.45
S0U = W_ - 0.15
SB = 8.05
CR = MS["CROSS"]


def clip_chain(ch, h0):
    """chain [(u, h) ...] rising from an eave -> same chain starting on it at height h0"""
    (ua, ha), (ub, hb2) = ch[0], ch[1]
    f = (h0 - ha) / (hb2 - ha)
    return [(ua + (ub - ua) * f, h0)] + ch[1:]


CH_L = [(u - S0U, Z(h)) for u, h in clip_chain([CR[6], CR[5], CR[4]], SB)]   # west rake, (s, z) rising
CH_R = [(u - S0U, Z(h)) for u, h in clip_chain([CR[2], CR[3], CR[4]], SB)]   # east rake


def chain_s(ch, z):
    for (s0, z0), (s1, z1) in zip(ch, ch[1:]):
        if z0 - 1e-6 <= z <= z1 + 1e-6:
            return s0 + (s1 - s0) * (z - z0) / (z1 - z0)
    return ch[-1][0]


for u0, u1 in ((8.00, 8.80), (13.50, 14.30)):
    window(Sw, u0 - S0U, u1 - S0U, Z(8.60), Z(9.90), bars_z=[Z(9.25)])
zs = sorted({CH_L[0][1], CH_L[-1][1]} | {p[1] for p in CH_L + CH_R} | {h[2] for h in Sw.holes} | {h[3] for h in Sw.holes})
for za, zc in zip(zs, zs[1:]):
    zm = (za + zc) / 2
    cut = sorted((h[0], h[1]) for h in Sw.holes if h[2] <= zm <= h[3])
    ea = [chain_s(CH_L, za)] + [x for ab in cut for x in ab] + [chain_s(CH_R, za)]
    ec = [chain_s(CH_L, zc)] + [x for ab in cut for x in ab] + [chain_s(CH_R, zc)]
    for k in range(0, len(ea), 2):
        Sw.quad(Sw.mb, [(ea[k], OFF, za), (ea[k + 1], OFF, za), (ec[k + 1], OFF, zc), (ec[k], OFF, zc)], (0, 1, 0), BR)
for a, b, za, zt, nobot in Sw.holes:                       # reveals back to the massing face
    Sw.rect_z(Sw.mb, a, b, 0.0, OFF, zt, -1, BR)
    Sw.rect_s(Sw.mb, a, 0.0, OFF, za, zt, 1, BR)
    Sw.rect_s(Sw.mb, b, 0.0, OFF, za, zt, -1, BR)
    Sw.rect_z(Sw.mb, a, b, 0.0, OFF, za, 1, BR)
s_mid = (CH_L[0][0] + CH_R[0][0]) / 2
for ch in (CH_L, CH_R):                                    # skin edges along the rakes, and the bottom edge
    for (s0, z0), (s1, z1) in zip(ch, ch[1:]):
        nrm = Vector((-(z1 - z0), 0.0, s1 - s0))
        if nrm.dot(Vector(((s0 + s1) / 2 - s_mid, 0.0, (z0 + z1) / 2 - CH_L[0][1]))) < 0:
            nrm = -nrm
        Sw.quad(Sw.mb, [(s0, 0.0, z0), (s1, 0.0, z1), (s1, OFF, z1), (s0, OFF, z0)], tuple(nrm), BR)
Sw.rect_z(Sw.mb, CH_L[0][0], CH_R[0][0], 0.0, OFF, CH_L[0][1], -1, BR)
emit_wall(Sw)
SC = MB()
WC = OFF + 0.03
for ch in (CH_L, CH_R):
    for (sa, za), (sb, zb2) in zip(ch, ch[1:]):
        Sw.quad(SC, [(sa, WC, za), (sb, WC, zb2), (sb, WC, zb2 + 0.18), (sa, WC, za + 0.18)], (0, 1, 0), STONE)
        Sw.quad(SC, [(sa, -0.10, za + 0.18), (sb, -0.10, zb2 + 0.18), (sb, WC, zb2 + 0.18), (sa, WC, za + 0.18)],
                (0, 0, 1), STONE)
        Sw.quad(SC, [(sa, OFF, za), (sb, OFF, zb2), (sb, WC, zb2), (sa, WC, za)], (0, 0, -1), STONE)
    s0, z0 = ch[0]                                         # end of the coping at the eave
    Sw.quad(SC, [(s0, -0.10, z0 + 0.18), (s0, WC, z0 + 0.18), (s0, WC, z0), (s0, OFF, z0)],
            (-1 if ch is CH_L else 1, 0, 0), STONE)
emit(SC, "F_S_coping", DETAIL, collide=False)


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
