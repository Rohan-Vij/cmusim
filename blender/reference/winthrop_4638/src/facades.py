# 4638 Winthrop St. (CMU-owned three-family house, 1915; OSM way/543159706): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/winthrop_4638.blend \
#       --python blender/reference/winthrop_4638/src/facades.py
# 1. re-execs massing.py (rebuilds WINTHROP_4638_MASSING; no verify / save), 2. rebuilds every other child collection of
# WINTHROP_4638 (FACADE_N / E / S / W, ENTRY, ROOFS, TRIM_DETAIL, ESCAPE_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check,
# save. Every wall gets a painted-brick skin OFF m proud of its massing face with the openings recessed back to the glass,
# so the massing stays the shadow / collider source and the lidar fit is unchanged. Sashes, sills, glass-block joints,
# gutters, rake boards, downspouts, the side canopy and the rear fire escape are cm_collide = 0 detail.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   SV Nov 2024, pano -q_HChadnj2jXe5L1HS8Gg (Winthrop St, G ~(12.5, 19)), heading 174: the front from the ENE.
#   SV Nov 2024, pano eQg4klWy_lVQ7pQDbZE5ag (Winthrop St, G ~(2, 19.5)), heading 165: the front from the WNW.
#     Both cameras fitted (vertical fov 90 -> f = 347.5 px) on the front corners u 11.1 / -0.5 and the main block corners;
#     the window u below are the mean of the two fits (they agree to ~0.15 m), heights from a scale on the wall between
#     the DEM grade and the cornice soffit (h 4.62).
#   SV Nov 2024, pano juFnjUGe-UvMgHKC3HtX0w (Winthrop St E, G ~(22, 20.5)), heading 215: the vestibule's E face (door
#     with a window pair over it), the E gable (blank under the E chimney; the chimney fit lands on v 5.75..6.75 = lidar)
#     and the main block's front third floor (window at u ~8.2).
#   SV Nov 2024, pano dobDNl0xhUhdmGmfeLL7KQ (Winthrop St W, G ~(-8, 21)), heading 140: the W faces (front bay window with
#     an AC sleeve and a meter panel; two second-floor windows on the main / rear W wall; the low white canopy).
#   SV Mar 2025, pano WiO3k0NBJ5hVk0b99D_W_Q (S Neville St), heading 265: the rear section's E wall (window pair on the
#     second floor, one on the third), a vent pipe on the E gable, and a black steel fire escape on the rear face.
#   Not seen (ASSUMED, marked below): the rear S face, the ground floors of the W / E walls, the notch's S face.
# Frames: G = house grid (massing.py): +u ENE, +v NNW (the front faces +v), h = Z - H0, H0 = -1.11.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "winthrop_4638", "WINTHROP_4638"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
MAIN, FRONT, VEST, REAR = MS["MAIN"], MS["FRONT"], MS["VEST"], MS["REAR"]
hMF, hMB, hR, hFS, hV = MS["hMF"], MS["hMB"], MS["hR"], MS["hFS"], MS["hV"]
EAVE_F, EAVE_B, RAKE_W, RAKE_E = MS["EAVE_F"], MS["EAVE_B"], MS["RAKE_W"], MS["RAKE_E"]
V_RIDGE, H_RIDGE = MS["V_RIDGE"], MS["H_RIDGE"]
H_CAP, V_CAPB, V_CAPF = MS["H_CAP"], MS["V_CAPB"], MS["V_CAPF"]
U_VX, PARW, DOOR = MS["U_VX"], MS["PARW"], MS["DOOR"]
ROOF_T, FLAT_T = MS["ROOF_T"], MS["FLAT_T"]
CHIM_W, CHIM_E = MS["CHIM_W"], MS["CHIM_E"]
HB = MS["hb"]
DEM = MS["dem"]
Z_BASE = Z(HB)

UW, UE, VB, VF = MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]          # main walls 0 / 10.25 / 3.90 / 8.40
FU0, FV0, FV1 = FRONT["u0"], FRONT["v0"], FRONT["v1"]                     # front section -0.50 / 8.10 / 12.05
FEU0, FEV1 = FRONT["eave_u0"], FRONT["eave_v1"]                          # front eaves -0.75 / 12.35
XV0, XU1 = VEST["v0"], VEST["u1"]                                         # vestibule back 8.05, E wall 11.10
XEU1 = VEST["eave_u1"]                                                    # 11.42
RU1, RV0 = REAR["u1"], REAR["v0"]                                         # rear E 7.60, S -0.55


def H(z):
    return z - H0


def dem_at(x, y):
    nx, ny, x0, y0, c, z = DEM["nx"], DEM["ny"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
    fx, fy = (x - x0) / c, (y - y0) / c
    i, j = max(0, min(nx - 2, int(fx))), max(0, min(ny - 2, int(fy)))
    tx, ty = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    a, b = z[j * nx + i], z[j * nx + i + 1]
    cc, d = z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty


def gz(u, v):
    """grade (h) at grid point u, v"""
    return H(dem_at(*G(u, v)))


OFF, GW = 0.06, 0.015           # skin / glass plane (w, m outward of the massing wall): 0.045 m reveal + sash depth
FRIEZE = 0.15                   # white frieze band under every cornice / eave (head-on: ~0.45 m of white with the slab)
# windows (sv fits): dark-bronze 1-over-1 double-hung, thin white sills
UP = (3.00, 4.50)               # second floor (front section, vestibule E face, main / rear W wall, rear E)
TH = (6.20, 7.60)               # third floor of the main block's front (sill just over the front roof) and the rear
GB_TOP = 1.75                   # glass-block windows of the front ground floor: top (bottom = grade + 0.15)

PAINT, SHINGLE, MEMB_L, MEMB_D, WHITE = ("MAT_PaintedMasonry", "MAT_RoofShingleBrown", "MAT_RoofMembraneLight",
                                         "MAT_RoofMembraneDark", "MAT_TrimWhite")
GLASS, GBLOCK, BRONZE, CONC, STEEL = "MAT_Glass", "MAT_GlassBlock", "MAT_DarkBronze", "MAT_Concrete", "MAT_RailSteel"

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(GBLOCK, (0.70, 0.75, 0.73), 0.25)                     # pale green-grey glass block (front + E ground floor)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                 # dark-bronze sashes, mailbox (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # entry steps + landing, chimney caps, meter pads (shared)
mat(STEEL, (0.16, 0.17, 0.18), 0.5, 0.6)                  # fire escape, rails, vent pipe, meters (shared value)
assert all(n in bpy.data.materials for n in (PAINT, SHINGLE, MEMB_L, MEMB_D, WHITE))       # massing.py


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
        s.a, s.b = a, b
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


def as_fn(t):
    if isinstance(t, (int, float)):
        zt = float(t)
        return lambda s: zt
    return t


# ------------------------------------------------------------------ skin with holes under an arbitrary top line
def skin(W, s0, s1, z0, top_fn, m=PAINT, breaks=(), w_out=None, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door)
    gets no bottom reveal."""
    w_out = W.off if w_out is None else w_out
    top_fn = as_fn(top_fn)
    Hs = []
    for h in (W.holes if holes is None else holes):
        a, b, za, zb = h[:4]
        if b <= s0 + 1e-4 or a >= s1 - 1e-4:
            continue
        ztop = min(top_fn(max(a, s0)), top_fn(min(b, s1)))
        if zb <= z0 + 1e-4 or za >= ztop - 1e-4:
            continue
        Hs.append((max(a, s0), min(b, s1), max(za, z0), min(zb, ztop),
                   [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or (len(h) > 4 and h[4] == "stepped"),
                    zb > ztop - 1e-6], h[5] if len(h) > 5 else w_in))
    xs = sorted({s0, s1} | {h[0] for h in Hs} | {h[1] for h in Hs} | {x for x in breaks if s0 < x < s1})
    mb = W.mb
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in Hs if h[0] <= sm <= h[1])
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                mb.rect_w(sa, sb, z, za, w_out, 1, m)
            z = max(z, zb)
        ta, tb = top_fn(sa + 1e-6), top_fn(sb - 1e-6)
        if max(ta, tb) - z > 1e-4:
            P = [(sa, w_out, z), (sb, w_out, z), (sb, w_out, max(tb, z)), (sa, w_out, max(ta, z))]
            mb.face(P, (0, 1, 0), m)
    for (a, b, za, zb, clip, wi) in Hs:
        if not clip[0]:
            mb.rect_s(a, wi, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, wi, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, wi, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, wi, w_out, zb, -1, m)


def window(W, sc, gw, za, zh, sill=True):
    """1-over-1 double-hung window: glass recessed to GW, dark-bronze frame + meeting rail, thin white sill"""
    a, b = sc - gw / 2, sc + gw / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    fw, d0, d1 = 0.05, GW, GW + 0.035
    W.db.box(a, b, d0, d1, zh - fw, zh, BRONZE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, BRONZE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, BRONZE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, BRONZE, "FL")
    zm = (za + zh) / 2
    W.db.box(a + fw, b - fw, d0, d1 + 0.012, zm - 0.03, zm + 0.03, BRONZE, "FTD")
    if sill:
        W.db.box(a - 0.05, b + 0.05, W.off, W.off + 0.05, za - 0.05, za + 0.01, WHITE, "FTDLR")


def glass_block(W, a, b, za, zh, cell=0.20):
    """glass-block panel: pale block face 0.02 behind the skin, white joints every ~0.2 m, a white sill"""
    W.holes.append((a, b, za, zh))
    wg = W.off - 0.025
    W.mb.rect_w(a, b, za, zh, wg, 1, GBLOCK)
    nc, nr = max(1, round((b - a) / cell)), max(1, round((zh - za) / cell))
    j = 0.012
    for k in range(1, nc):
        x = a + (b - a) * k / nc
        W.db.box(x - j, x + j, wg, wg + 0.008, za, zh, WHITE, "F")
    for k in range(1, nr):
        z = za + (zh - za) * k / nr
        W.db.box(a, b, wg, wg + 0.008, z - j, z + j, WHITE, "F")
    W.db.box(a - 0.04, b + 0.04, W.off, W.off + 0.05, za - 0.05, za + 0.01, WHITE, "FTDLR")


def frieze(W, s0, s1, top_fn, depth=FRIEZE, breaks=()):
    """white frieze band under a cornice / eave: face at OFF + 0.02 from top_fn(s) - depth to top_fn(s), bottom + ends"""
    top_fn = as_fn(top_fn)
    w0, w1 = W.off, W.off + 0.02
    xs = sorted({s0, s1} | {x for x in breaks if s0 < x < s1})
    for sa, sb in zip(xs, xs[1:]):
        ta, tb = top_fn(sa + 1e-6), top_fn(sb - 1e-6)
        W.db.face([(sa, w1, ta - depth), (sb, w1, tb - depth), (sb, w1, tb), (sa, w1, ta)], (0, 1, 0), WHITE)
        W.db.face([(sa, w0, ta - depth), (sb, w0, tb - depth), (sb, w1, tb - depth), (sa, w1, ta - depth)], (0, 0, -1),
                  WHITE)
    for s, sg in ((s0, -1), (s1, 1)):
        t = top_fn(s + 1e-6 if sg < 0 else s - 1e-6)
        W.db.face([(s, w0, t - depth), (s, w1, t - depth), (s, w1, t), (s, w0, t)], (sg, 0, 0), WHITE)


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, W.off + 0.02, W.off + 0.10, z0, z1, m, "FTLR")


def sign(W, name, text, a, b, z0, z1, m=WHITE):
    sg = MB()
    sg.box(a, b, W.off, W.off + 0.02, z0, z1, m, "FTDLR")
    ob_ = bpy.data.objects.new(name, sg.mesh(name))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = W.M
    ob_["text"] = text
    ob_["cm_collide"] = 0


# ------------------------------------------------------------------ cornice top lines (world Z of the slab soffits)
def front_soffit(u, v):
    """underside of the front section's flat roof slab (massing M_Front_Roof) at u, v"""
    return Z(hFS(u, v) - FLAT_T)


def vest_soffit(u):
    return Z(hV(u) - FLAT_T)


def main_soffit(v):
    """underside of the main gable slab (massing M_Main_Roof) at v"""
    return Z(min(hMF(v), hMB(v)) - ROOF_T)


PAR_U1 = PARW["u1"]             # W bay of the front: a raised false front (massing.py PARW, review) to u 3.6
PAR_H = 0.17                    # W edge return over the front roof: 0.17 m over the roof (lidar W strip +0.17)


# ================================================================== N FRONT (Winthrop St, outward +v): s = XU1 - u
def facade_n():
    w = Wall("N", (XU1, FV1), (FU0, FV1))
    S = lambda u: XU1 - u
    vw = FV1 + OFF

    def tp(s):
        u = XU1 - s
        return vest_soffit(u) if u > U_VX else front_soffit(u, vw)
    brk = (S(U_VX),)
    # second floor: E pair (u 9.33 / 8.23), the middle window (5.55), the W pair under the parapet bay (2.73 / 1.37)
    for u, gw_ in ((9.33, 0.72), (8.23, 0.72), (5.55, 0.78), (2.73, 0.88), (1.37, 0.88)):
        window(w, S(u), gw_, Z(UP[0]), Z(UP[1]))
    # ground floor: two tall glass-block windows from just over the grade (E u 8.85..9.75, middle u 3.45..4.45)
    for u0, u1 in ((8.85, 9.75), (3.45, 4.45)):
        zb = Z(max(gz(u0, FV1 + 0.3), gz(u1, FV1 + 0.3)) + 0.15)
        glass_block(w, S(u1), S(u0), zb, Z(GB_TOP))
    # "4638" house-number plaque near the E corner (u 10.3, h 0.50..0.76: SV head-on fits)
    sign(w, "SIGN_1", "4638", S(10.47), S(10.13), Z(0.50), Z(0.76))
    # gas meters on short pipes at the foot of the wall, W of the middle glass block (WNW view: u ~2.6..3.2)
    g_m = gz(2.9, FV1 + 0.3)
    for k in range(3):
        sc = S(2.65 + 0.24 * k)
        w.db.box(sc - 0.09, sc + 0.09, OFF + 0.06, OFF + 0.22, Z(g_m + 0.25), Z(g_m + 0.52), STEEL, "FTDLR")
        w.db.box(sc - 0.015, sc + 0.015, OFF, OFF + 0.12, Z(g_m + 0.52), Z(g_m + 0.85), STEEL, "FTLR")
    skin(w, -OFF, w.L + OFF, Z_BASE, tp, breaks=brk)
    frieze(w, -OFF, w.L + OFF, tp, breaks=brk)
    emit(w, "N")


# ================================================================== E (vestibule face, outward +u): s = v - XV0
def facade_e():
    w = Wall("XE", (XU1, XV0), (XU1, FV1))
    S = lambda v: v - XV0
    tp = vest_soffit(XU1 + OFF)
    # entry door (E view: centre v ~10.3, white casing, a glazed upper half) at the top of 4 risers from the front walk
    # (review) the leaf sits at the back of a 0.30 m niche in the massing (massing.py DOOR); the skin's reveal only spans
    # its own 0.06 m offset (w 0 .. OFF), the massing niche gives the rest of the painted reveal and the lintel soffit
    D0, D1 = DOOR["v0"], DOOR["v1"]
    zs = Z(FF)
    assert abs(FF - DOOR["h0"]) < 1e-6 and abs(FF + 2.05 - DOOR["h1"]) < 1e-6
    wl = -DOOR["depth"] + 0.01
    w.holes.append((S(D0), S(D1), zs, zs + 2.05, "stepped", 0.0))
    w.mb.rect_w(S(D0), S(D1), zs, zs + 2.05, wl, 1, WHITE)
    w.mb.rect_w(S(D0) + 0.12, S(D1) - 0.12, zs + 1.05, zs + 1.90, wl + 0.005, 1, GLASS)
    w.db.box(S(D1) - 0.14, S(D1) - 0.08, wl, wl + 0.07, zs + 0.95, zs + 1.02, BRONZE, "FTDLR")   # knob
    for a_, b_ in ((S(D0) - 0.09, S(D0)), (S(D1), S(D1) + 0.09)):
        w.db.box(a_, b_, OFF, OFF + 0.025, zs, zs + 2.05, WHITE, "FLR")
    w.db.box(S(D0) - 0.09, S(D1) + 0.09, OFF, OFF + 0.025, zs + 2.05, zs + 2.17, WHITE, "FTLR")
    # window pair over the door (E view: v 9.75 / 10.85)
    for v in (9.75, 10.85):
        window(w, S(v), 0.78, Z(UP[0]), Z(UP[1]))
    # wall mailbox N of the door, downspout at the front corner (NOTES)
    w.db.box(S(11.05), S(11.40), OFF, OFF + 0.12, zs + 1.05, zs + 1.40, BRONZE, "FTDLR")
    downspout(w, S(FV1 - 0.0), Z(gz(XU1 + 0.1, FV1)) - 0.05, tp)          # N of the steps' foot (v 11.79)
    skin(w, -OFF, w.L + OFF, Z_BASE, tp)
    frieze(w, -OFF, w.L + OFF, tp)
    emit(w, "E")
    # vestibule back face (outward -v), u 10.25..11.10, under its shed roof
    w = Wall("XS", (UE, XV0), (XU1, XV0))
    tf = lambda s: vest_soffit(UE + s)
    skin(w, OFF, w.L + OFF, Z_BASE, tf)
    frieze(w, OFF, w.L + OFF, tf)
    emit(w, "E")
    # main block E gable (outward +u): blank above (E view), a glass-block strip on the ground floor (NOTES, SV), the
    # vent / down pipe near the back corner (S Neville view)
    w = Wall("E", (UE, VB), (UE, VF))
    S = lambda v: v - VB
    tf = lambda s: main_soffit(VB + s)
    g_e = gz(UE + 0.3, 6.0)
    glass_block(w, S(5.60), S(6.20), Z(g_e + 0.30), Z(GB_TOP + 0.10))
    downspout(w, S(VB + 0.15), Z(gz(UE + 0.1, VB + 0.15)) - 0.05, Z(hMB(EAVE_B)) - 0.10)
    skin(w, -OFF, w.L + OFF, Z_BASE, tf, breaks=(S(V_RIDGE),))
    emit(w, "E")
    # rear section E wall (outward +u): window pair on the second floor, one on the third (S Neville view), one on the
    # ground floor (ASSUMED)
    w = Wall("RE", (RU1, RV0), (RU1, VB))
    S = lambda v: v - RV0
    tf = lambda s: Z(hR(RV0 + s))
    for v in (1.00, 2.30):
        window(w, S(v), 0.78, Z(UP[0]), Z(UP[1]))
    window(w, S(1.65), 0.78, Z(TH[0]), Z(TH[1]))
    window(w, S(1.65), 0.78, Z(0.80), Z(2.10))                                                   # ASSUMED
    skin(w, -OFF, w.L - OFF, Z_BASE, tf)
    emit(w, "E")


FF = -0.30                      # E door sill (4 risers of 0.18 down N to the front walk at -1.03)


# ================================================================== S (rear yard, outward -v)
def facade_s():
    # rear section S face (s = u): ASSUMED layout (hardly visible): a window per floor W, doors onto the fire escape
    # landings E (lidar landing returns u 5.4..6.2, h 5.6..6.0) and a ground-floor back door
    w = Wall("RS", (UW, RV0), (RU1, RV0))
    S = lambda u: u - UW
    tp = Z(hR(RV0 - OFF))
    for za, zh in ((Z(0.80), Z(2.10)), (Z(UP[0]), Z(UP[1])), (Z(TH[0]), Z(TH[1]))):
        window(w, S(2.00), 0.78, za, zh)
        window(w, S(3.90), 0.78, za, zh)
    for zs in (Z(gz(6.4, RV0 - 0.4) + 0.15), Z(ESC[0]), Z(ESC[1])):
        a, b = S(6.4) - 0.43, S(6.4) + 0.43
        w.holes.append((a, b, zs, zs + 2.05, "stepped"))
        w.mb.rect_w(a, b, zs, zs + 2.05, GW, 1, BRONZE)
        w.db.box(a - 0.08, b + 0.08, OFF, OFF + 0.025, zs + 2.05, zs + 2.15, WHITE, "FTLR")
    skin(w, -OFF, w.L + OFF, Z_BASE, tp)
    emit(w, "S")
    # main block S face in the SE notch (u 7.60..10.25, outward -v), under the back eave: ASSUMED one window per floor
    w = Wall("NS", (RU1, VB), (UE, VB))
    S = lambda u: u - RU1
    tp = main_soffit(VB - OFF)
    for za, zh in ((Z(0.80), Z(2.10)), (Z(UP[0]), Z(UP[1])), (Z(TH[0]), Z(TH[1]))):
        window(w, S(8.95), 0.78, za, zh)
    skin(w, OFF, w.L + OFF, Z_BASE, tp)
    frieze(w, OFF, w.L + OFF, tp)
    emit(w, "S")


ESC = (2.80, 5.65)              # fire-escape landings (h): second / third floor (lidar returns h 5.6..6.0 = landing rail)


# ================================================================== W (community garden, outward -u)
def facade_w():
    # main block gable + rear section, one plane u 0 (s = VF - v)
    w = Wall("W", (UW, VF), (UW, RV0))
    S = lambda v: VF - v

    def tf(s):
        v = VF - s
        return main_soffit(v) if v >= VB else Z(hR(v))
    # two second-floor windows (W view: v ~4.0, ~0.75); the W gable's third floor is blank
    for v in (4.00, 0.75):
        window(w, S(v), 0.80, Z(UP[0]), Z(UP[1]))
    # side door under the low canopy (lidar u -0.9..-0.2, v 1.2..5.5, h 2.3..2.9; W view: white shed canopy): ASSUMED
    zs = Z(gz(-0.3, 3.3) + 0.15)
    a, b = S(3.30) - 0.45, S(3.30) + 0.45
    w.holes.append((a, b, zs, zs + 2.05, "stepped"))
    w.mb.rect_w(a, b, zs, zs + 2.05, GW, 1, WHITE)
    w.db.box(a - 0.08, b + 0.08, OFF, OFF + 0.025, zs + 2.05, zs + 2.15, WHITE, "FTLR")
    skin(w, -OFF, w.L + OFF, Z_BASE, tf, breaks=(S(V_RIDGE), S(VB) - 1e-4, S(VB) + 1e-4))
    frieze(w, S(VB) + 1e-4, w.L + OFF, tf)                       # under the rear coping
    emit(w, "W")
    # front section W face (u -0.50, s = FV1 - v): one window on the second floor with an AC sleeve under it and a meter
    # panel lower down (W view)
    w = Wall("FW", (FU0, FV1), (FU0, FV0))
    S = lambda v: FV1 - v
    tf = lambda s: front_soffit(FU0 - OFF, FV1 - s)
    window(w, S(10.50), 0.80, Z(UP[0]), Z(UP[1]))
    w.db.box(S(10.50) - 0.33, S(10.50) + 0.33, OFF, OFF + 0.45, Z(UP[0] - 0.48), Z(UP[0] - 0.08), WHITE, "FTDLR")
    w.db.box(S(10.60) - 0.30, S(10.60) + 0.30, OFF, OFF + 0.14, Z(1.00), Z(1.50), STEEL, "FTDLR")
    skin(w, -OFF, w.L + OFF, Z_BASE, tf)
    frieze(w, -OFF, w.L + OFF, tf)
    emit(w, "W")
    # front section's back stub W of the main block (u -0.50..0, outward -v)
    w = Wall("FWS", (FU0, FV0), (UW, FV0))
    tf = lambda s: front_soffit(FU0 + s, FV0)
    skin(w, -OFF, w.L - OFF, Z_BASE, tf)
    emit(w, "W")


# ================================================================== main block front third floor (outward +v)
def facade_n3():
    w = Wall("N3", (UE, VF), (UW, VF))
    S = lambda u: UE - u
    vw = VF + OFF
    tf = lambda s: main_soffit(vw)
    sx = S(U_VX)                                                   # E of it the (lower) vestibule roof

    def bot(s):
        u = UE - s
        return (Z(hV(u)) if u > U_VX else Z(hFS(u, vw))) - 0.03
    for u in (8.15, 5.25):                                         # E view (u ~8.2) + WNW view (~8.1 / ~5.3)
        window(w, S(u), 0.78, Z(TH[0]), Z(TH[1]))
    zb_ = max(bot(sx + 1e-6), bot(w.L + OFF))
    skin(w, -OFF, w.L + OFF, zb_, tf)
    # the strip between the roofs below (front roof falling 0.06 W->E, vestibule roof E of U_VX) and the flat skin bottom
    for sa, sb in ((-OFF, sx), (sx, (sx + w.L) / 2), ((sx + w.L) / 2, w.L + OFF)):
        ba, bb = bot(sa + 1e-6), bot(sb - 1e-6)
        w.mb.face([(sa, OFF, ba), (sb, OFF, bb), (sb, OFF, zb_), (sa, OFF, zb_)], (0, 1, 0), PAINT)
    frieze(w, -OFF, w.L + OFF, tf)
    emit(w, "N")


facade_n()
facade_n3()
facade_e()
facade_s()
facade_w()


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


def sbox(mb, u0, u1, v0, v1, zf, m, sides="SNEWTD"):
    """box over a grid rectangle whose bottom / top follow zf(u, v) -> (z0, z1) (sloped parapets, copings)"""
    C = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    B = [(u, v, zf(u, v)[0]) for u, v in C]
    T = [(u, v, zf(u, v)[1]) for u, v in C]
    if "T" in sides: fxyz(mb, T, (0, 0, 1), m)
    if "D" in sides: fxyz(mb, B, (0, 0, -1), m)
    for e, (i, k, n) in {"S": (0, 1, (0, -1, 0)), "E": (1, 2, (1, 0, 0)), "N": (2, 3, (0, 1, 0)),
                         "W": (3, 0, (-1, 0, 0))}.items():
        if e in sides:
            fxyz(mb, [B[i], B[k], T[k], T[i]], n, m)


def bar(mb, p0, p1, r, m):
    """square bar of half-width r between two grid points (u, v, z)"""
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


def fascia(mb, p0, p1, nrm, drop=0.18, th=0.03, rise=0.01, m=WHITE):
    """board along a roof edge p0 -> p1 (grid points (u, v, h) on the slab's outer top edge), on the outside nrm"""
    n = Vector((nrm[0], nrm[1], 0)).normalized() * th
    A = [(p0[0], p0[1], Z(p0[2]) + rise), (p1[0], p1[1], Z(p1[2]) + rise),
         (p1[0], p1[1], Z(p1[2]) - drop), (p0[0], p0[1], Z(p0[2]) - drop)]
    B = [(x + n.x, y + n.y, z) for x, y, z in A]
    fxyz(mb, B, (nrm[0], nrm[1], 0), m)
    fxyz(mb, [A[0], A[1], B[1], B[0]], (0, 0, 1), m)
    fxyz(mb, [A[3], A[2], B[2], B[3]], (0, 0, -1), m)
    d = Vector(p1) - Vector(p0)
    fxyz(mb, [A[0], B[0], B[3], A[3]], (-d.x, -d.y, 0), m)
    fxyz(mb, [A[1], B[1], B[2], A[2]], (d.x, d.y, 0), m)


rf, rd = MB(), MB()              # roofs (collide), roof detail (no collide)
ent, esc = MB(), MB()            # entry steps (collide), fire escape (no collide)

# ================================================================== ENTRY: concrete landing + 4 steps N to the walk
# E view: the steps climb S along the vestibule's E face from the front walk to the door; landing v 9.60..10.95
L_U0, L_U1 = XU1 + OFF, XU1 + 1.05
L_V0, L_V1 = 9.60, 10.95
g_lo = min(gz(u, v) for u in (L_U0, L_U1) for v in (L_V0, L_V1, 12.2)) - 0.15
gbox(ent, L_U0, L_U1, L_V0, L_V1, Z(g_lo), Z(FF), CONC, "SNEWT")
gbox(ent, XU1 - DOOR["depth"], L_U0, DOOR["v0"], DOOR["v1"], Z(g_lo), Z(FF), CONC, "T")      # threshold in the niche
g_walk = gz(XU1 + 0.5, 12.2)
n_r = 4
r_h = (FF - g_walk) / n_r
for k in range(1, n_r):
    gbox(ent, L_U0, L_U1, L_V1 + 0.28 * (k - 1), L_V1 + 0.28 * k, Z(g_lo), Z(FF - r_h * k), CONC, "NEWT")
V_FOOT = L_V1 + 0.28 * (n_r - 1)
# pipe rail on the open (E) side of the steps and landing
ur = L_U1 - 0.04
bar(esc, (ur, L_V0 + 0.03, Z(FF + 0.90)), (ur, L_V1, Z(FF + 0.90)), 0.02, STEEL)
bar(esc, (ur, L_V1, Z(FF + 0.90)), (ur, V_FOOT, Z(g_walk + 0.90)), 0.02, STEEL)
for vv, hh in ((L_V0 + 0.03, FF), (L_V1, FF), (V_FOOT, g_walk)):
    bar(esc, (ur, vv, Z(hh)), (ur, vv, Z(hh + 0.92)), 0.02, STEEL)
print("ENTRY sill h", FF, "walk h", round(g_walk, 2), "riser", round(r_h, 3), "foot v", round(V_FOOT, 2))

# ================================================================== FIRE ESCAPE (rear S face, black steel; ASSUMED form)
# S Neville view: a black steel stair on the rear face near the SE corner; lidar: landing returns u 5.4..6.2,
# v -1.2..-1.8, h 5.6..6.0. Two grated landings (u 4.60 / 3.00 .. 7.60, v -1.75 .. rear wall) at the second / third floor
# doors, a flight between them in the outer half, and a drop flight from the lower landing's E end down to the yard.
EV0, EV1 = RV0 - 1.20, RV0 - OFF - 0.01
for (u0, u1), hl in (((4.60, 7.60), ESC[1]), ((3.00, 7.60), ESC[0])):
    gbox(esc, u0, u1, EV0, EV1, Z(hl - 0.05), Z(hl), STEEL, "SNEWTD")
    for k in (0.45, 0.95):                                              # rails 0.45 / 0.95 over the deck
        bar(esc, (u0, EV0, Z(hl + k)), (u1, EV0, Z(hl + k)), 0.015, STEEL)
        bar(esc, (u0, EV0, Z(hl + k)), (u0, EV1, Z(hl + k)), 0.015, STEEL)
        bar(esc, (u1, EV0, Z(hl + k)), (u1, EV1, Z(hl + k)), 0.015, STEEL)
    n_b = int((u1 - u0) / 0.6)
    for k in range(n_b + 1):
        uu = u0 + (u1 - u0) * k / n_b
        bar(esc, (uu, EV0, Z(hl)), (uu, EV0, Z(hl + 0.95)), 0.015, STEEL)
    for uu in (u0, u1):                                                 # wall brackets (diagonal struts)
        bar(esc, (uu, EV0 + 0.05, Z(hl - 0.05)), (uu, EV1, Z(hl - 0.85)), 0.02, STEEL)


def flight(u_top, h_top, u_bot, h_bot, v0, v1, n):
    """straight steel stair along u: two stringers, n treads, a handrail on the outer side"""
    for vv in (v0, v1):
        bar(esc, (u_top, vv, Z(h_top)), (u_bot, vv, Z(h_bot)), 0.03, STEEL)
    for k in range(1, n):
        f = k / n
        uu, hh = u_top + (u_bot - u_top) * f, h_top + (h_bot - h_top) * f
        gbox(esc, min(uu, uu + 0.22 * math.copysign(1, u_bot - u_top)), max(uu, uu + 0.22 * math.copysign(1, u_bot - u_top)),
             v0, v1, Z(hh - 0.03), Z(hh), STEEL, "TD")
    bar(esc, (u_top, v0, Z(h_top + 0.9)), (u_bot, v0, Z(h_bot + 0.9)), 0.015, STEEL)
    bar(esc, (u_bot, v0, Z(h_bot)), (u_bot, v0, Z(h_bot + 0.9)), 0.015, STEEL)


flight(4.60, ESC[1], 3.05, ESC[0], EV0 + 0.02, EV0 + 0.62, 15)
g_y = gz(9.4, EV0 + 0.3)
flight(7.60, ESC[0], 9.40, g_y, EV0 + 0.02, EV0 + 0.62, 15)
print("ESCAPE landings h", ESC, "yard h", round(g_y, 2))

# ================================================================== ROOFS
# W bay: the raised false front is massing (M_Front_Parapet + crown); here only its white edge return over the W eave
# (lidar W strip +0.17), from the main block back to the false front
sbox(rf, FEU0 - 0.02, FEU0 + 0.30, FV0, PARW["v0"] + 0.01,
     lambda u, v: (front_soffit(u, v) - 0.02, Z(hFS(u, v) + PAR_H)), WHITE, "SNEWT")
# a thin white crown lip along the rest of the front cornice and the vestibule's front + E eaves
lip = lambda f: (lambda u, v: (f(u, v) - 0.08, f(u, v) + 0.02))
sbox(rd, PAR_U1, U_VX, FEV1, FEV1 + 0.04, lip(lambda u, v: Z(hFS(u, FEV1))), WHITE, "SNEWTD")
sbox(rd, U_VX, XEU1 + 0.04, VEST["eave_v1"], VEST["eave_v1"] + 0.04, lip(lambda u, v: Z(hV(u))), WHITE, "SNEWTD")
sbox(rd, XEU1, XEU1 + 0.04, XV0, VEST["eave_v1"], lip(lambda u, v: Z(hV(XEU1))), WHITE, "SNEWTD")

# main gable: white rake boards on both gables (covering the skin's top edge), gutters at the eaves
for uf, sg_ in ((RAKE_E, 1), (RAKE_W, -1)):
    pts = [(uf, EAVE_B, hMB(EAVE_B)), (uf, V_CAPB, H_CAP), (uf, V_CAPF, H_CAP), (uf, EAVE_F, hMF(EAVE_F))]
    for k in range(3):
        fascia(rd, pts[k], pts[k + 1], (sg_, 0), drop=ROOF_T + 0.12, th=0.07)


def gutter(u0, u1, v_edge, h_edge, sg):
    """white box gutter hung on the eave fascia (outside sg = +1 N / -1 S)"""
    va, vb = (v_edge, v_edge + 0.13) if sg > 0 else (v_edge - 0.13, v_edge)
    gbox(rd, u0, u1, va, vb, Z(h_edge - 0.16), Z(h_edge - 0.03), WHITE, "SNEWTD")


gutter(RAKE_W, RAKE_E, EAVE_F, hMF(EAVE_F), 1)
gutter(RU1, RAKE_E, EAVE_B, hMB(EAVE_B), -1)

# rear section: white metal coping round the flat roof (S, W, E edges)
cop = lambda u, v: (Z(hR(v)) - 0.14, Z(hR(v)) + 0.06)
sbox(rf, UW - OFF - 0.05, RU1 + OFF + 0.05, RV0 - OFF - 0.05, RV0 + 0.25, cop, WHITE, "SNEWTD")
sbox(rf, UW - OFF - 0.05, UW + 0.25, RV0 + 0.25, VB - 0.02, cop, WHITE, "NEWTD")
sbox(rf, RU1 - 0.25, RU1 + OFF + 0.05, RV0 + 0.25, EAVE_B, cop, WHITE, "NEWTD")

# two vent stacks on the rear flat roof (review: lidar returns h 8.51-8.67 at u 2.25 / 4.8, v ~-0.15); no collide
for uc in (2.25, 4.80):
    gbox(rd, uc - 0.15, uc + 0.15, -0.27, 0.03, Z(hR(-0.27)) - 0.05, Z(8.60), STEEL, "SNEWT")

# chimneys: painted like the walls (SV); a concrete cap
for K_ in (CHIM_W, CHIM_E):
    gbox(rf, K_["u0"] - 0.04, K_["u1"] + 0.04, K_["v0"] - 0.04, K_["v1"] + 0.04, Z(K_["top"]), Z(K_["top"] + 0.05), CONC,
         "SNEWTD")

# W side canopy (lidar u -0.9..-0.2, v 1.2..5.5, h 2.3..2.9; W view: a low white shed roof): white slab on two brackets
CAN_V0, CAN_V1, CAN_U0 = 1.20, 5.50, -0.90
can = lambda u, v: (Z(2.70 + (u - (UW - OFF)) * 0.45) - 0.08, Z(2.70 + (u - (UW - OFF)) * 0.45))
sbox(rd, CAN_U0, UW - OFF, CAN_V0, CAN_V1, can, WHITE, "SNEWTD")
for vv in (CAN_V0 + 0.15, CAN_V1 - 0.15):
    bar(rd, (UW - OFF, vv, Z(2.15)), (CAN_U0 + 0.15, vv, Z(2.52)), 0.025, WHITE)

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0),
                         (esc, "F_Escape_detail", "ESCAPE_DETAIL", 0)):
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
