# 4618 Henry St. (CMU offices; OSM way/543159705): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/henry_4618.blend \
#       --python blender/reference/henry_4618/src/facades.py
# 1. re-execs massing.py (rebuilds HENRY_4618_MASSING; no verify / save) and recolours it (W / rear walls painted grey,
#    roof trim dark brown), 2. rebuilds every other child collection of HENRY_4618 (FACADE_N / W / S, ENTRY, ROOFS,
#    TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Each visible wall gets a skin proud of its massing face with the openings recessed back to the glass, so the massing
# stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, pano IyXG-nqScURsIjF_Roa8nQ (local -207.2, 159.3; in Henry St in front of 4620), heading 178,
#     vertical fov 70, pitch +14: the front nearly head-on. Calibrated on the front width (u -0.50..6.88 = 304 px,
#     41 px/m) and a pinhole model (camera 2.25 m above the forecourt, 11.6 m from the wall); +-0.1 m across, +-0.15 m up.
#   Street View Nov 2024, pano DD552HJDPsp_PJXPAfWgIQ (local -219.5, 158.3), heading 150: the NW corner (front + W wall).
#   Street View Nov 2024, pano 6lWVxcHP5GtqhsvP7mD-YQ (local -229.0, 157.4, Henry St at the INI lot), heading 105: the
#     W gable, the dormer, chimney, rear addition and ell.
# Frames (massing.py): G = house grid, +u ENE (toward 4620), +v NNW (toward Henry St), h = Z - 6.40.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "henry_4618", "HENRY_4618"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z = MS["G"], MS["Z"]
hF, hB, hA, hEW, hL = MS["hF"], MS["hB"], MS["hA"], MS["hEW"], MS["hL"]
MAIN, ADD, CHIM, DORM, ELL, LEAN = MS["MAIN"], MS["ADD"], MS["CHIM"], MS["DORM"], MS["ELL"], MS["LEAN"]
V_RIDGE, H_RIDGE, EAVE_F, EAVE_B, RAKE_W, ROOF_T = (MS[k] for k in ("V_RIDGE", "H_RIDGE", "EAVE_F", "EAVE_B",
                                                                    "RAKE_W", "ROOF_T"))
Z_BASE = Z(MS["hb"])
DEM = MS["dem"]
UW, UE, VS, VN = MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]            # -0.50 / 6.88 / 5.50 / 16.00

TAN, PAINT, SHINGLE, MEMB = "MAT_BrickPaintedTan", "MAT_PaintedMasonry", "MAT_RoofShingle", "MAT_RoofMembraneDark"
DARK, GLASS, CONC, RED = "MAT_TrimDark", "MAT_GlassDark", "MAT_Concrete", "MAT_BrickRed"
WOOD = TAN          # the light-wood bin enclosure: same tone as the tan brick, kept to 8 materials (pack budget)

OFF_F, OFF_W, OFF_R, GW = 0.12, 0.08, 0.06, 0.01     # skin w: front (deep brick reveals), W gable, rear parts; glass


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


ZF = gz(3.0, 17.2)          # brick forecourt in front of the house (all front heights are above it, head-on view)
ZWG = gz(-1.4, 14.0)        # W side (INI lot path)
ZLG = gz(-1.2, 2.3)         # behind the lean-to
print("GROUND front", round(ZF, 2), "W", round(ZWG, 2), "lean-to", round(ZLG, 2), "base", round(Z_BASE, 2))

# front elevation (head-on pano, heights above ZF)
F_PLINTH = ZF + 1.06        # concrete basement plinth top
F_SILL = ZF + 1.20          # door sill = stoop landing
GF = (ZF + 1.62, ZF + 3.88)  # ground-floor windows (tall 1-over-1)
UPW = (ZF + 4.56, ZF + 6.38)  # second-floor windows (review: upper/ground height ratio 0.78-0.85 in the panos; heads
                              # stay under the frieze at ZF + 6.50)
U_PW = MS["PW"]["u1"]       # E end of the party-wall fill (massing.py), 3 cm into the procedural 4620 wall
H_SOFF = 6.58               # cornice soffit (h); fascia v 16.52..16.62 up to the roof edge (eave h 6.84)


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


mat(PAINT, (0.66, 0.67, 0.66), 0.85)        # W gable, rear addition, ell, lean-to, chimney, dormer: grey-painted brick
mat(DARK, (0.22, 0.16, 0.11), 0.75)         # brown cornice, window frames + lintels, door surround, rails, downspouts
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # shared: dark residential windows
mat(CONC, (0.62, 0.61, 0.58), 0.85)         # basement plinth, sills, door side panels, parapet / chimney caps, meters
mat(RED, (0.45, 0.20, 0.15), 0.9)           # the red-brick front stoop
assert all(n in bpy.data.materials for n in (TAN, SHINGLE, MEMB))       # massing.py

# --- recolour the massing: every wall face that does not face Henry St is grey-painted (W / rear, Street View), the
#     chimney and dormer cheeks too; the roof trim slot (rake ends, eave fascia, slab underside) becomes the dark-brown
#     trim (NW view: brown cornice and rake boards).
_nf = Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0))
for o in MS["coll"].objects:
    me = o.data
    for k, m in enumerate(me.materials):
        if m and m.name == "MAT_TrimWhite":
            me.materials[k] = bpy.data.materials[DARK]
    if TAN not in [m.name for m in me.materials if m]:
        continue
    ti = [m.name for m in me.materials].index(TAN)
    me.materials.append(bpy.data.materials[PAINT])
    pi = len(me.materials) - 1
    all_paint = o.name in ("M_Chimney", "M_Dormer", "M_Rear_Addition", "M_Ell_Walls", "M_LeanTo", "M_Ell_FlatPatch")
    for p in me.polygons:
        if p.material_index != ti:
            continue
        n = o.matrix_world.to_3x3() @ p.normal
        if all_paint or n.dot(_nf) < 0.7:
            p.material_index = pi
    if o.name not in ("M_Main_Walls", "M_PartyWall_Fill"):     # only the main block (+ its fill) keeps the tan front
        me.materials[ti] = bpy.data.materials[PAINT]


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
    wall's rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door)
    gets no bottom reveal."""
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
def frame(W, a, b, za, zh, splits=(), fw=0.06, d0=GW, dep=0.05, rail=None):
    """dark-brown sash frame (head-on: brown frames on every window), optional vertical bars and meeting rail"""
    d1 = d0 + dep
    W.db.box(a, b, d0, d1, zh - fw, zh, DARK, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, DARK, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, DARK, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, DARK, "FL")
    for f in splits:
        x = a + (b - a) * f
        W.db.box(x - 0.025, x + 0.025, d0, d1, za + fw, zh - fw, DARK, "FLR")
    if rail:
        W.db.box(a + fw, b - fw, d0, d1 + 0.02, rail - 0.03, rail + 0.03, DARK, "FTD")


def window(W, sc, width, za, zh, splits=(), rail=True, sill=CONC, lintel=None):
    a, b = sc - width / 2, sc + width / 2
    # a sill covers the reveal bottom: no separate bottom reveal face (it was coplanar with the sill top: z-fight)
    W.holes.append((a, b, za, zh, "stepped") if sill else (a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    frame(W, a, b, za, zh, splits, rail=(za + zh) / 2 if rail else None)
    if sill:                                                # stone sill, proud of the skin
        W.mb.box(a - 0.05, b + 0.05, GW, W.off + 0.05, za - 0.08, za, sill, "FTDLR")
    if lintel:                                              # flat brown-painted lintel (head-on: over every front window)
        W.mb.box(a - 0.06, b + 0.06, W.off, W.off + 0.02, zh, zh + lintel, DARK, "FTDLR")


def downspout(W, sc, z0, z1, w=None):
    w = W.off if w is None else w
    W.db.box(sc - 0.04, sc + 0.04, w + 0.02, w + 0.10, z0, z1, DARK, "FTLR")


# ================================================================== N FRONT (Henry St, outward +v)
def facade_front():
    w = Wall("Front", (UE, VN), (UW, VN), OFF_F)            # s = UE - u
    S = lambda u: UE - u
    for u0, u1 in ((2.84, 3.91), (0.71, 1.79)):               # head-on: middle and W bay, tall 1-over-1
        window(w, S((u0 + u1) / 2), u1 - u0, *GF, lintel=0.12)
    for uc in (5.70, 3.37, 1.25):                             # head-on / NW: three second-floor windows over the bays
        window(w, S(uc), 0.95, *UPW, lintel=0.10)
    # entrance (head-on): blue-grey painted surround (two posts + lintel + flat hood) round a recess with cream side
    # panels, a glazed wood door u 5.33..6.16 and a transom light
    ra, rb, rt = S(6.39), S(4.90), ZF + 4.00
    w.holes.append((ra, rb, F_SILL, rt, "stepped"))
    la, lb, lt = S(6.16), S(5.33), ZF + 3.70
    w.mb.rect_w(ra, la, F_SILL, rt, 0.02, 1, CONC)                                  # side panels
    w.mb.rect_w(lb, rb, F_SILL, rt, 0.02, 1, CONC)
    w.mb.rect_w(la, lb, lt, rt, 0.02, 1, CONC)
    w.mb.rect_w(la + 0.06, lb - 0.06, ZF + 3.77, ZF + 3.94, 0.025, 1, GLASS)        # transom light
    w.mb.rect_w(la, lb, F_SILL, lt, 0.03, 1, DARK)                                  # door leaf
    w.db.box(la + 0.13, lb - 0.13, 0.03, 0.035, F_SILL + 0.85, lt - 0.18, GLASS, "F")   # its glass panel
    w.db.box(lb - 0.14, lb - 0.08, 0.03, 0.09, F_SILL + 0.95, F_SILL + 1.02, CONC, "FTDLR")  # handle
    for a, b in ((S(6.55), ra), (rb, S(4.74))):                                     # posts
        w.mb.box(a, b, OFF_F, OFF_F + 0.05, F_SILL, rt, DARK, "FTDLR")
    w.mb.box(S(6.55), S(4.74), OFF_F, OFF_F + 0.05, rt, ZF + 4.23, DARK, "FTDLR")   # lintel board
    w.mb.box(S(6.62), S(4.67), OFF_F, OFF_F + 0.20, ZF + 4.23, ZF + 4.30, DARK, "FTDLR")   # flat metal hood
    # house number "4618" just W of the door (head-on, dark numerals on the brick)
    sg = MB()
    sg.box(S(4.55) - 0.17, S(4.55) + 0.17, OFF_F, OFF_F + 0.01, ZF + 3.19, ZF + 3.31, TAN, "FTDLR")
    ob_ = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = w.M
    ob_["text"] = "4618"
    ob_["cm_collide"] = 0
    # skins: concrete basement plinth (0.03 proud), tan brick above; the W end wraps the corner to the W skin plane
    # the E end runs over the party-wall fill to U_PW (s0 < 0), closing the slot to the procedural 4620 block
    s0, s1 = S(U_PW), w.L + OFF_W
    skin(w, s0, s1, Z_BASE, F_PLINTH, CONC, w_out=OFF_F + 0.03)
    w.mb.rect_s(s1, OFF_F, OFF_F + 0.03, Z_BASE, F_PLINTH, 1, CONC)
    w.mb.rect_z(s0, s1, OFF_F, OFF_F + 0.03, F_PLINTH, 1, CONC)
    skin(w, s0, s1, F_PLINTH, Z(H_SOFF), TAN)
    # frieze board under the cornice (NW view: brown band at the top of the wall)
    w.mb.box(s0, s1, OFF_F, OFF_F + 0.03, Z(H_SOFF) - 0.22, Z(H_SOFF), DARK, "FDR")
    emit(w, "N")


# ================================================================== W gable (INI lot side, outward -u)
def roof_under(v):
    return Z((hF(v) if v >= V_RIDGE else hB(v)) - ROOF_T - 0.02)


def facade_west():
    w = Wall("West", (UW, VN), (UW, VS), OFF_W)               # s = VN - v
    S = lambda v: VN - v
    tf = lambda s: roof_under(VN - s)
    window(w, S(11.30), 0.66, Z(7.25), Z(8.25), rail=False)   # W view: one small attic window under the peak
    skin(w, -OFF_F, w.L + OFF_R, Z_BASE, tf, PAINT, breaks=(S(V_RIDGE),))
    # W view: downspout at the front corner, two meter boxes + conduit, a wall lamp, a downspout at the rear corner
    downspout(w, 0.12, ZWG - 0.05, Z(6.70))
    for s0, z0 in ((0.45, ZWG + 2.55), (0.85, ZWG + 2.25)):
        w.db.box(s0, s0 + 0.30, OFF_W, OFF_W + 0.16, z0, z0 + 0.40, CONC, "FTDLR")
        w.db.box(s0 + 0.12, s0 + 0.18, OFF_W, OFF_W + 0.06, ZWG + 0.3, z0, DARK, "FLR")
    w.db.box(S(13.30) - 0.08, S(13.30) + 0.08, OFF_W, OFF_W + 0.06, ZWG + 3.35, ZWG + 3.60, DARK, "FTDLR")
    w.db.box(S(13.30) - 0.06, S(13.30) + 0.06, OFF_W + 0.06, OFF_W + 0.18, ZWG + 3.20, ZWG + 3.42, GLASS, "FTDLR")
    downspout(w, w.L - 0.12, ZWG - 0.05, Z(6.70))
    emit(w, "W")

    # rear addition's W face above the back slope (u 0.30; W view: one window)
    w = Wall("Add_W", (ADD["u0"], ADD["v1"]), (ADD["u0"], ADD["v0"]), OFF_R)     # s = 10.96 - v
    S = lambda v: ADD["v1"] - v
    window(w, S(6.20), 0.70, Z(7.70), Z(8.75), rail=True)
    skin(w, 0.0, w.L + OFF_R, Z(hB(ADD["v0"]) - 0.3), lambda s: Z(hA(ADD["v1"] - s)) - 0.02, PAINT)
    emit(w, "W")

    # rear ell's W face above the lean-to (u 1.60): two second-floor windows; down to grade over the open passage
    w = Wall("Ell_W", (ELL["u0"], ELL["v1"]), (ELL["u0"], ELL["v0"]), OFF_R)     # s = 5.55 - v
    S = lambda v: ELL["v1"] - v
    zt = Z(hEW(ELL["u0"]) - ROOF_T - 0.02)
    for vc in (3.60, 1.30):
        window(w, S(vc), 0.80, Z(4.30), Z(5.80))
    sp = S(LEAN["v1"])
    skin(w, 0.0, sp, Z_BASE, zt, PAINT)
    skin(w, sp, w.L + OFF_R, Z(hL(LEAN["u1"])) - 0.05, zt, PAINT)
    emit(w, "W")

    # one-storey lean-to's W face (u -0.55): two windows, solid parapet with a light cap (W view)
    w = Wall("Lean_W", (LEAN["u0"], LEAN["v1"]), (LEAN["u0"], LEAN["v0"]), OFF_R)  # s = 4.75 - v
    S = lambda v: LEAN["v1"] - v
    for vc in (3.30, 1.20):
        window(w, S(vc), 0.80, ZLG + 0.95, ZLG + 2.35)
    skin(w, -OFF_R, w.L + OFF_R, Z_BASE, Z(hL(LEAN["u0"])), PAINT)
    emit(w, "W")


# ================================================================== S: main back wall over the open passage
def facade_south():
    w = Wall("Back", (UW, VS), (ELL["u0"], VS), OFF_W)       # s = u - UW, outward -v
    skin(w, -OFF_W, w.L, Z_BASE, Z(hB(VS) - ROOF_T - 0.02), PAINT)
    emit(w, "S")


facade_front()
facade_west()
facade_south()

# dormer front (v 14.52, outward +v): one window (W view: grey-clad dormer with a window toward Henry St)
w = Wall("Dormer", (DORM["u1"], DORM["v1"]), (DORM["u0"], DORM["v1"]), OFF_R)   # s = 4.35 - u
S = lambda u: DORM["u1"] - u
window(w, S(3.60), 0.74, Z(7.98), Z(8.82), sill=None)
skin(w, -OFF_R, w.L + OFF_R, Z(hF(DORM["v1"]) - 0.05), Z(DORM["top_front"]) - 0.02, PAINT)
emit(w, "N")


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


def gprism(mb, top_pts, t, a0, a1, axis, m):
    """slab of vertical thickness t under the polyline top_pts [(s, z), ...] (s = v for axis 'u', u for axis 'v'),
    extruded along `axis` from a0 to a1"""
    P = (lambda a, s, z: (a, s, z)) if axis == "u" else (lambda a, s, z: (s, a, z))
    ax = (1, 0, 0) if axis == "u" else (0, 1, 0)
    poly = list(top_pts) + [(s, z - t) for s, z in reversed(top_pts)]
    for k in range(len(top_pts) - 1):
        (s0, z0), (s1, z1) = top_pts[k], top_pts[k + 1]
        ns, nzz = -(z1 - z0), s1 - s0
        if nzz < 0:
            ns, nzz = -ns, -nzz
        n3 = (0, ns, nzz) if axis == "u" else (ns, 0, nzz)
        fxyz(mb, [P(a0, s0, z0), P(a0, s1, z1), P(a1, s1, z1), P(a1, s0, z0)], n3, m)
        n3b = (0, -ns, -nzz) if axis == "u" else (-ns, 0, -nzz)
        fxyz(mb, [P(a0, s0, z0 - t), P(a0, s1, z1 - t), P(a1, s1, z1 - t), P(a1, s0, z0 - t)], n3b, m)
    for s, z, sg in ((top_pts[0][0], top_pts[0][1], -1), (top_pts[-1][0], top_pts[-1][1], 1)):
        n3 = (0, sg, 0) if axis == "u" else (sg, 0, 0)
        fxyz(mb, [P(a0, s, z - t), P(a1, s, z - t), P(a1, s, z), P(a0, s, z)], n3, m)
    fxyz(mb, [P(a0, s, z) for s, z in poly], tuple(-c for c in ax), m)
    fxyz(mb, [P(a1, s, z) for s, z in poly], ax, m)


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


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roofs (collide), roof detail
VF = VN + OFF_F                                  # front skin plane

# ================================================================== ENTRY: red-brick stoop (head-on: 6 risers up to the
# door sill, from the door's W post to the 4620 wall) with a black rail on its W side
SU0, SU1 = 4.72, U_PW - 0.03                     # to the procedural 4620 wall (u 7.47)
n_r = 6
rise = (F_SILL - 0.02 - ZF) / n_r
LV1 = VF + 0.85                                  # landing depth
gbox(ent, SU0, SU1, VF, LV1, ZF - 0.20, F_SILL - 0.02, RED, "NWT")
for k in range(1, n_r):
    gbox(ent, SU0, SU1, LV1 + 0.28 * (k - 1), LV1 + 0.28 * k, ZF - 0.20, F_SILL - 0.02 - rise * k, RED, "NWT")
v_end = LV1 + 0.28 * (n_r - 1)
print("STOOP rise", round(rise, 3), "front v", round(v_end, 2))
ur = SU0 + 0.06
for v, z in ((VF + 0.05, F_SILL), (LV1, F_SILL), (v_end - 0.10, ZF + rise)):
    bar(ent_d, (ur, v, z - 0.02), (ur, v, z + 0.86), 0.02, DARK)
bar(ent_d, (ur, VF + 0.05, F_SILL + 0.86), (ur, LV1, F_SILL + 0.86), 0.022, DARK)
bar(ent_d, (ur, LV1, F_SILL + 0.86), (ur, v_end - 0.10, ZF + rise + 0.86), 0.022, DARK)

# bench along the plinth in front of the W windows (head-on: two dark wooden posts carrying a plank)
for u in (3.40, 0.35):
    gbox(ent, u - 0.07, u + 0.07, VF + 0.03, VF + 0.40, ZF - 0.05, ZF + 0.85, DARK, "SNEWT")
gbox(ent, 0.10, 3.65, VF + 0.03, VF + 0.45, ZF + 0.85, ZF + 0.92, DARK)

# light-wood bin enclosure at the W front corner (NW + W views: ~1.9 m board fence, front panel + side gate)
EU, EV0, EV1, EH = -1.40, 13.20, 15.75, ZWG + 1.90
gbox(ent, EU, EU + 0.04, EV0, EV1, ZWG - 0.05, EH, WOOD)
gbox(ent, EU + 0.04, UW - OFF_W, EV1 - 0.04, EV1, ZWG - 0.05, EH, WOOD)
for v in (EV0, EV1 - 0.09, (EV0 + EV1) / 2 - 0.045):
    gbox(ent_d, EU - 0.03, EU, v, v + 0.09, ZWG - 0.05, EH + 0.04, DARK if v != EV0 and v != EV1 - 0.09 else WOOD)
for z in (ZWG + 0.35, ZWG + 1.55):                                # rails on the inner face of the side gate
    gbox(ent_d, EU + 0.04, EU + 0.08, EV0 + 0.05, EV1 - 0.05, z, z + 0.09, WOOD, "EWTD")

# ================================================================== ROOFS
# front boxed cornice (NW view: brown cornice, fascia + soffit + crown) to the lidar eave (v 16.58)
CU0, CU1 = RAKE_W, U_PW
gbox(rf, CU0, CU1, VF, EAVE_F + 0.04, Z(H_SOFF) - 0.04, Z(H_SOFF), DARK, "NWD")                  # soffit
gbox(rf, CU0, CU1, EAVE_F - 0.04, EAVE_F + 0.04, Z(H_SOFF) - 0.04, Z(hF(EAVE_F)) + 0.04, DARK, "NWTD")  # fascia
gbox(rd, CU0 - 0.03, CU1, EAVE_F + 0.04, EAVE_F + 0.10, Z(hF(EAVE_F)) - 0.06, Z(hF(EAVE_F)) + 0.06, DARK, "NWTD")
gbox(rd, CU0, CU1, VF, VF + 0.06, Z(H_SOFF) - 0.10, Z(H_SOFF) - 0.04, DARK, "NWD")               # bed moulding
# W end of the cornice box: closes the slit between the soffit and the sloping roof slab underside
fxyz(rf, [(CU0, VF, Z(H_SOFF) - 0.04), (CU0, EAVE_F + 0.04, Z(H_SOFF) - 0.04), (CU0, EAVE_F + 0.04, Z(hF(EAVE_F))),
          (CU0, VF, Z(hF(VF) - ROOF_T))], (-1, 0, 0), DARK)
# W rake board along the gable verge (W view: thin dark board), front eave -> ridge -> back eave
rake = [(EAVE_F + 0.04, Z(hF(EAVE_F)) + 0.04), (V_RIDGE, Z(H_RIDGE) + 0.04), (EAVE_B, Z(hB(EAVE_B)) + 0.04)]
gprism(rd, rake, 0.24, RAKE_W - 0.04, RAKE_W, "u", DARK)
# back eave gutter (main) and the ell's W eave gutter
gbox(rd, RAKE_W, UE, EAVE_B - 0.14, EAVE_B, Z(hB(EAVE_B)) - 0.16, Z(hB(EAVE_B)) - 0.02, DARK, "SEWTD")
gbox(rd, ELL["eave_u"] - 0.14, ELL["eave_u"], ELL["eave_v"], ELL["v1"] - 0.05,
     Z(hEW(ELL["eave_u"])) - 0.16, Z(hEW(ELL["eave_u"])) - 0.02, DARK, "SNWTD")
# chimney (W view: grey-painted stack): corbel course, concrete cap, flue tile
u0, u1, v0, v1, ztop = CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], Z(CHIM["top"])
gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, ztop - 0.30, ztop - 0.20, PAINT)
gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, ztop, ztop + 0.05, CONC, "SNEWT")
uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
gbox(rd, uc - 0.12, uc + 0.12, vc - 0.12, vc + 0.12, ztop + 0.05, ztop + 0.22, CONC, "SNEWT")
# dormer: dark fascia on its front roof edge
gbox(rd, DORM["u0"] - 0.04, DORM["u1"] + 0.04, DORM["v1"] + OFF_R, DORM["v1"] + OFF_R + 0.04,
     Z(DORM["top_front"]) - 0.14, Z(DORM["top_front"]) + 0.02, DARK, "SNEWTD")
# rear addition: dark coping on its exposed W and S edges (shed roof rising to the ridge)
cop = [(ADD["v0"] - OFF_R, Z(hA(ADD["v0"])) + 0.05), (ADD["v1"], Z(hA(ADD["v1"])) + 0.05)]
gprism(rd, cop, 0.16, ADD["u0"] - OFF_R - 0.02, ADD["u0"] + 0.06, "u", DARK)
gbox(rd, ADD["u0"] - OFF_R - 0.02, U_PW, ADD["v0"] - OFF_R - 0.02, ADD["v0"] + 0.06,
     Z(hA(ADD["v0"])) - 0.11, Z(hA(ADD["v0"])) + 0.05, DARK, "SNEWTD")
# lean-to: light parapet cap on its W and N edges (W view)
zc = Z(hL(LEAN["u0"]))
gbox(rf, LEAN["u0"] - OFF_R - 0.03, LEAN["u0"] + 0.20, LEAN["v0"], LEAN["v1"] + OFF_R, zc, zc + 0.08, CONC)
gbox(rf, LEAN["u0"] - OFF_R - 0.03, LEAN["u1"], LEAN["v1"] - 0.20, LEAN["v1"] + OFF_R + 0.03,
     Z(hL(LEAN["u1"])) + 0.0, zc + 0.08, CONC)

# rooftop equipment (review defect 4; Google top-down / 3D): HVAC / vent boxes on the rear-addition flat roof, a low box
# on the front slope near the E end, a plumbing vent stack near the W apex. Non-colliding detail, no new material.
for u0, u1, v0, v1, ht in ((1.20, 2.20, 7.00, 7.85, 0.75), (3.40, 4.30, 6.30, 7.10, 0.60),
                           (4.80, 5.70, 8.50, 9.40, 0.65), (2.60, 3.05, 9.50, 9.95, 0.40)):
    gbox(rd, u0, u1, v0, v1, Z(hA(v1)) - 0.03, Z(hA(v1)) + ht, CONC if ht > 0.5 else PAINT, "SNEWT")
gbox(rd, 5.60, 6.30, 13.70, 14.30, Z(hF(13.70)) - 0.05, Z(hF(13.70)) + 0.30, PAINT, "SNEWT")
gbox(rd, 0.55, 0.65, 11.15, 11.25, Z(hF(11.15)) - 0.05, Z(hF(11.15)) + 0.55, DARK, "SNEWT")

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
