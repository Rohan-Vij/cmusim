# 213 S. Craig St. (OSM way/173057618, cmu:false; a dental office): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_213.blend \
#       --python blender/reference/craig_213/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_213_MASSING; no verify / save), 2. rebuilds every other child collection of
# CRAIG_213 (FACADE_W / S / E, ENTRY, ROOFS, TRIM_DETAIL, RAIL_DETAIL, SIGN_DETAIL), 3. box UVs, 4. stats, lidar check,
# save.
# Every detailed wall gets a skin OFF proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Helpers (MB, Wall, skin, grid_frame, gbox,
# gprism, bar, tube, iron_rail, box_uvs, sash, plain_window, back_door, facade_dormer) are craig_211/src/facades.py's
# (craig_207's), copied unchanged.
#
# NOT built here (craig_211 owns them): the shared portico, both doors, both stoop flights, the lanterns and the brick
# strip behind this house's half of the portico (v 126.50..127.95 up to z 9.70). This script keeps its street skin off
# that area: below z 9.70 the street skin starts at v 126.50 (s 1.45), so nothing is coplanar with 211's strip.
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
SLUG, TOP = "craig_213", "CRAIG_213"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
DEM = MS["dem"]
Z_BASE = MS["Z_BASE"]
V_S, V_N = MS["V_S"], MS["V_N"]                      # 121.98 / 127.95
U_WALL, U_CORNICE = MS["U_WALL"], MS["U_CORNICE"]    # -265.98 / -266.32
Z_EAVE, Z_CORN_BOT = MS["Z_EAVE"], MS["Z_CORNICE_BOT"]   # 13.76 / 13.20
U_MAIN_REAR = MS["U_MAIN_REAR"]                      # -255.80
z_main, par_top, PAR_TOP = MS["z_main"], MS["par_top"], MS["PAR_TOP"]
V_PAR, V_RAMP = MS["V_PAR"], MS["V_RAMP"]
DV0, DV1 = MS["DORMER_V"]
DU0, DU1 = MS["DORMER_U"]
D_EAVE, D_RIDGE = MS["DORMER_EAVE"], MS["DORMER_RIDGE"]
V_ELL_S, U_ELL_REAR = MS["V_ELL_S"], MS["U_ELL_REAR"]          # 123.45 / -249.90
Z_ELL_EAVE, Z_ELL_RIDGE = MS["Z_ELL_EAVE"], MS["Z_ELL_RIDGE"]  # 13.84 / 15.76
V_EAVE, V_RIDGE = MS["v_eave"], MS["v_ridge"]
CHIMNEYS, CHIMNEY_REAR = MS["CHIMNEYS"], MS["CHIMNEY_REAR"]
BU0, BU1, BV0, BV1, BZ0, BZ1 = MS["BAY"]             # -255.82 / -254.35, 122.20 / 123.47, 9.30 / 13.90
AU0, AU1 = MS["ADD_U"]                               # -255.82 / -249.95
AV0, AV1 = MS["ADD_V"]                               # 121.85 / 123.47
z_add = MS["z_add"]
OFF, GW = 0.12, 0.03                                  # skin / glass plane (w, m outward of the massing wall)


def z_ell(v):
    if v <= V_EAVE:
        return Z_ELL_EAVE
    if v >= V_RIDGE:
        return Z_ELL_RIDGE
    return Z_ELL_EAVE + (Z_ELL_RIDGE - Z_ELL_EAVE) * (v - V_EAVE) / (V_RIDGE - V_EAVE)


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
NAVY, WOOD, SIDING = "MAT_PaintNavy", "MAT_WoodDeck", "MAT_WoodSidingBrown"
GLASS, SILVER, DARK, CONC, RED = "MAT_Glass", "MAT_MullionSilver", "MAT_TrimDark", "MAT_Concrete", "MAT_AwningRed"
mat(GLASS, (0.10, 0.14, 0.18), 0.06, 0.25, cull=False)   # shared glazing value (craig_207 / 209)
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)                # shared: flashings, gutter, lantern glass frames
mat(DARK, (0.12, 0.10, 0.09), 0.8)                        # shared: black iron stoop rails, lanterns
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # shared: stoop, steps, water table, chimney caps
mat(RED, (0.50, 0.09, 0.09), 0.8)                         # shared: red-painted door, sashes, brackets, downspout
assert all(n in bpy.data.materials for n in (BRICK, SLATE, MEMB, WHITE, NAVY, WOOD, SIDING))     # massing.py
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



# ------------------------------------------------------------------ 213-specific parameters (NOTES.md "Facades")
SIGNB = "MAT_SignNavy"          # shared with craig_207 / 211 (same value): the plaques, the addition's blue-grey frame
mat(SIGNB, (0.23, 0.33, 0.40), 0.5)
L_W = V_N - V_S                 # 5.97: the street face; s = V_N - v
S_STRIP = 1.45                  # craig_211's brick strip / portico covers s 0..1.45 (v 127.95..126.50) up to z 9.70
Z_STRIP = 9.70
UPW, UPC, UPWD = (10.90, 12.60), (0.98, 3.04, 5.10), 0.98     # street 2nd floor: sill, head, centres, width
GWW, GWC, GWD = (7.30, 9.35), (3.04, 5.10), 0.95               # street ground floor
WT = 6.55                       # cream stone base (with the basement windows) top, street face
# Winthrop (S) face of the main block: two window columns (s = u - U_WALL), Street View Nov 2024 + Sep 2026
S_COLA, S_COLB = -262.00 - U_WALL, -259.60 - U_WALL            # 3.98 / 6.38
S3W = (14.25, 15.85)            # third-storey windows (behind the mansard)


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
    W.mb.box(a - 0.07, b + 0.07, OFF, OFF + 0.06, za - 0.10, za, WHITE, "FTDLR")             # stone sill
    W.mb.box(a - 0.09, b + 0.09, OFF, OFF + 0.03, zh, zh + 0.20, WHITE, "FTDLR")            # stone lintel


def plain_window(W, sc, width, za, zh, frame=WHITE):
    """white-framed 1-over-1 window, cream sill and lintel (the ell)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    grid_frame(W, a, b, za, zh, 1, 1, frame, fw=0.06, d=0.05, row_z=[(za + zh) / 2])
    W.mb.box(a - 0.06, b + 0.06, OFF, OFF + 0.05, za - 0.08, za, WHITE, "FTDLR")
    W.mb.box(a - 0.08, b + 0.08, OFF, OFF + 0.02, zh, zh + 0.18, WHITE, "FTDLR")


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
    W.mb.box(d0 - 0.03, d1 + 0.03, 0.0, OFF + 0.03, z0 - 0.05, z0 + 0.02, CONC, "FTLR")    # threshold


def downspout(W, s0, z0, z1, m, w0=OFF, boot=True):
    W.db.box(s0, s0 + 0.10, w0 + 0.02, w0 + 0.12, z0, z1, m, "FLR")
    if boot:
        W.db.box(s0, s0 + 0.10, w0 + 0.02, w0 + 0.30, z0, z0 + 0.08, m, "FTLR")


def lerp(p, q, x):
    return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])


# ================================================================== STREET (W) face, S. Craig St
def facade_w():
    # s = V_N - v; the frame runs on OFF past the S corner so the skin closes the corner with the Winthrop skin
    w = Wall("W_Street", (U_WALL, V_N), (U_WALL, V_S - OFF))
    LE = L_W + OFF
    for sc in UPC:
        sash(w, sc, UPWD, *UPW, blind=0.4)
    for sc in GWC:
        sash(w, sc, GWD, *GWW, blind=0.9)
    # brick: above 211's strip / portico cap only (s 0..1.45), full height from the base south of it
    skin(w, 0.0, S_STRIP, Z_STRIP, Z_CORN_BOT, BRICK)
    skin(w, S_STRIP, LE, WT, Z_CORN_BOT, BRICK)
    # cream stone base with two basement windows (dark grilles), from the portico landing to the corner
    pan = []
    for sc in GWC:
        g0 = max(w.ground(sc - 0.35), w.ground(sc + 0.35)) + 0.10
        pan.append((sc - 0.35, sc + 0.35, g0, WT - 0.12, False, OFF - 0.04, WHITE))
    # (export pass, review L5: the base runs 0.03 past LE so it closes the corner with its new return on Winthrop)
    skin(w, S_STRIP, LE + 0.03, Z_BASE, WT, WHITE, w_out=OFF + 0.03, holes=pan)
    for a, b, za, zb, *_ in pan:
        w.mb.rect_w(a, b, za, zb, OFF - 0.04, 1, GLASS)
        for k in range(1, 6):
            x = a + (b - a) * k / 6
            w.db.box(x - 0.012, x + 0.012, OFF - 0.04, OFF - 0.01, za, zb, DARK, "FLR")
        w.db.box(a, b, OFF - 0.04, OFF - 0.01, (za + zb) / 2 - 0.012, (za + zb) / 2 + 0.012, DARK, "FTD")
    w.mb.rect_z(S_STRIP, LE + 0.03, 0.0, OFF + 0.03, WT, 1, WHITE)     # (the corner end face is the S return's)
    # ---- cornice: corbelled brick band, white soffit under the navy box, red gutter lip, red scroll brackets at the
    #      211 party line (this house's half; 211 built its own) and at the Winthrop corner; navy end cap at the corner
    w.mb.box(0.25, LE - 0.25, OFF, OFF + 0.04, 12.86, 13.02, BRICK, "FTDLR")
    w.mb.box(0.25, LE - 0.25, OFF, OFF + 0.08, 13.02, Z_CORN_BOT, BRICK, "FTDLR")
    dep = U_WALL - U_CORNICE                                                             # 0.34
    w.mb.box(L_W, LE, OFF, dep, Z_CORN_BOT, Z_EAVE, NAVY, "FTDR")                        # cornice end over the corner
    w.db.box(0.0, LE, OFF + 0.08, dep - 0.005, Z_CORN_BOT - 0.012, Z_CORN_BOT, WHITE, "FDLR")
    # (export pass, review L1: the lip and the corner bracket end 5 mm proud of the Winthrop skin plane, not in it)
    w.db.box(0.0, LE + 0.005, -0.10, dep + 0.03, Z_EAVE, Z_EAVE + 0.05, RED, "FTLR")
    for b0, b1, sides in ((0.0, 0.24, "FDR"), (LE - 0.24, LE + 0.005, "FDLR")):
        w.mb.box(b0, b1, OFF, dep - 0.04, 12.90, Z_CORN_BOT, RED, sides)                 # scroll head
        w.mb.box(b0 + 0.03, b1 - 0.03, OFF, OFF + 0.17, 12.50, 12.90, RED, "FDLR")       # tail
    # ---- red downspout at the S corner, from the gutter to the sidewalk
    downspout(w, LE - 0.22, w.ground(LE - 0.2) - 0.05, Z_EAVE, RED)
    # ---- SIGN_1: the dark blue-grey nameplate between the door and the first window (three lines, not legible)
    # (export pass, review L4: about 0.75 m wide in the panos -> v 125.80..126.45)
    sign(w, "SIGN_1", "(nameplate by the door: three stacked blue-grey bars with gold rims and a small crest; "
         "three lines, not legible in Street View)", 1.50, 2.15, OFF, OFF + 0.03, 7.89, 8.29, SIGNB)
    # ---- SIGN_2: blue oval hanging sign on a black iron arm just S of the portico (wording not legible)
    BX = 1.92
    w.db.box(BX - 0.02, BX + 0.02, OFF, OFF + 0.86, 9.60, 9.64, DARK, "FTDLR")           # arm
    for k in range(6):                                                                   # diagonal brace
        t0, t1 = k / 6, (k + 1) / 6
        w.db.box(BX - 0.015, BX + 0.015, OFF + 0.50 * t0, OFF + 0.50 * t1 + 0.02,
                 9.20 + 0.40 * t0, 9.20 + 0.40 * t1 + 0.02, DARK, "FTDLR")
    w.db.box(BX - 0.04, BX + 0.04, OFF, OFF + 0.02, 9.15, 9.70, DARK, "FDLR")             # wall plate
    for hw in (0.38, 0.78):                                                              # hangers
        w.db.box(BX - 0.006, BX + 0.006, OFF + hw - 0.006, OFF + hw + 0.006, 9.47, 9.60, DARK, "FLR")
    pl = MB()
    wc, zc, rw, rz = OFF + 0.58, 9.26, 0.25, 0.21
    ring = [(wc + rw * math.cos(2 * math.pi * k / 12), zc + rz * math.sin(2 * math.pi * k / 12)) for k in range(12)]
    for sx, sg in ((BX - 0.015, -1), (BX + 0.015, 1)):
        pl.face([(sx, ww, z) for ww, z in ring], (sg, 0, 0), SIGNB)
    for k in range(12):
        (w0, z0), (w1, z1) = ring[k], ring[(k + 1) % 12]
        pl.face([(BX - 0.015, w0, z0), (BX - 0.015, w1, z1), (BX + 0.015, w1, z1), (BX + 0.015, w0, z0)],
                (0, w0 + w1 - 2 * wc, (z0 + z1 - 2 * zc) * 2), SIGNB)
    ob = bpy.data.objects.new("SIGN_2", pl.mesh("SIGN_2"))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = w.M
    ob["text"] = ("(oval hanging sign on an iron arm: pale periwinkle face, gold rim, red lettering; the centre word "
                  "is probably DENTIST but unconfirmed, the other lines are not legible in Street View)")
    ob["cm_collide"] = 0
    emit(w, "W")
    return w


# ================================================================== DORMER face (in the mansard)
def facade_dormer():
    wo = 0.04
    w = Wall("W_Dormer", (DU0, DV1), (DU0, DV0))             # s = DV1 - v, outward -u
    L = w.L                                                   # 1.16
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


# ================================================================== WINTHROP (S) face of the main block
def facade_s_main():
    w = Wall("S_Main", (U_WALL, V_S), (U_MAIN_REAR, V_S))     # s = u - U_WALL, outward -v (Winthrop St)
    L = w.L                                                   # 10.18
    top = lambda s: par_top(U_WALL + max(0.0, min(L, s))) - 0.10
    brk = [u - U_WALL for u, _ in PAR_TOP]
    for sc in (S_COLA, S_COLB):
        sash(w, sc, 0.72, *S3W, blind=0.35)                   # third storey
        sash(w, sc, 0.80, *GWW, blind=0.85)                   # ground floor
    sash(w, S_COLB, 0.80, *UPW, blind=0.3)                    # second floor (one, over the rear column)
    # (export pass, review L5) the cream stone base wraps the corner onto Winthrop for SR m (olXQf h70, behind the
    # hedge), closing the corner with the street base (which runs to s -0.15 here); brick below WT behind it
    SR, WB = 1.60, OFF + 0.03
    skin(w, -WB, SR, Z_BASE, WT, WHITE, w_out=WB)
    w.mb.rect_z(0.0, SR, 0.0, WB, WT, 1, WHITE)
    w.mb.rect_s(SR, 0.0, WB, Z_BASE, WT, 1, WHITE)
    skin(w, SR, L, Z_BASE, WT, BRICK)
    skin(w, -OFF, L, WT, top, BRICK, breaks=brk)
    w.mb.rect_s(L, 0.0, OFF, 9.0, top(L), 1, BRICK)           # the step back to the bay / rear wall
    # chimney breasts above the coping (the stacks stand on the wall, flush with it)
    for nm, cu0, cu1, cv0, cv1, cz in CHIMNEYS:
        a, b = cu0 - U_WALL - 0.005, cu1 - U_WALL + 0.005
        w.mb.box(a, b, 0.0, OFF, par_top((cu0 + cu1) / 2) + 0.03, cz - 0.05, BRICK, "FLR")
    # dark downspout near the rear corner (Street View: from the parapet to the ground), security light over the
    # rear ground-floor window
    downspout(w, 9.20, w.ground(9.25) - 0.05, top(9.25) - 0.05, DARK)
    w.db.box(S_COLB + 0.50, S_COLB + 0.62, OFF, OFF + 0.14, 9.55, 9.70, DARK, "FTDLR")
    emit(w, "S")


# ================================================================== the bay (stair window) over the addition
def facade_bay():
    w = Wall("S_Bay", (BU0, BV0), (BU1, BV0))                 # s = u - BU0, outward -v
    L = w.L                                                   # 1.47
    sash(w, L / 2 + 0.05, 0.80, 10.40, 12.80, blind=0.0)
    skin(w, 0.0, L + OFF, BZ0 - 0.05, BZ1 - 0.12, BRICK)
    w.mb.rect_s(0.0, 0.0, OFF, BZ0 - 0.05, BZ1 - 0.12, -1, BRICK)
    # stepped brick corbel courses at the foot of the bay (it is carried out over the addition)
    w.mb.box(0.0, L + OFF, OFF, OFF + 0.05, BZ0, BZ0 + 0.14, BRICK, "FTDLR")
    w.mb.box(0.0, L + OFF + 0.05, OFF, OFF + 0.10, BZ0 + 0.14, BZ0 + 0.26, BRICK, "FTDLR")
    emit(w, "S")
    e = Wall("E_Bay", (BU1, BV0), (BU1, BV1))                 # s = v - BV0, outward +u
    skin(e, -OFF, e.L, BZ0 - 0.05, BZ1 - 0.12, BRICK)
    emit(e, "E")


# ================================================================== the ell's S wall over the addition
def facade_s_ell():
    w = Wall("S_Ell", (BU1, V_ELL_S), (U_ELL_REAR, V_ELL_S))  # s = u - BU1, outward -v
    L = w.L                                                   # 4.45
    for u in (-253.30, -251.30):
        plain_window(w, u - BU1, 0.85, 10.75, 12.70)
    skin(w, OFF, L + OFF, z_add(V_ELL_S - OFF) - 0.08, 13.54, BRICK)
    # corbelled brick cornice: a plain course, a dentil course, a projecting top course
    w.mb.box(OFF, L + OFF, OFF, OFF + 0.05, 13.54, 13.64, BRICK, "FTDR")
    k = 0
    x = OFF + 0.10
    while x + 0.10 < L + OFF - 0.05:
        w.db.box(x, x + 0.10, OFF, OFF + 0.09, 13.64, 13.76, BRICK, "FDLR")
        x += 0.22
    w.mb.box(OFF, L + OFF, OFF, OFF + 0.13, 13.76, Z_ELL_EAVE + 0.04, BRICK, "FTDR")
    emit(w, "S")


# ================================================================== the ell's back (E) wall, on the raised rear yard
def facade_e_ell():
    w = Wall("E_Ell", (U_ELL_REAR, V_ELL_S), (U_ELL_REAR, V_N))   # s = v - V_ELL_S, outward +u
    L = w.L                                                       # 4.50
    top = lambda s: z_ell(V_ELL_S + max(0.0, s)) - 0.04
    brk = [V_EAVE - V_ELL_S, V_RIDGE - V_ELL_S]
    back_door(w, 0.30, 1.15, 6.62)                                # ASSUMED: back door onto the yard landing
    plain_window(w, 0.80, 0.80, 10.90, 12.60)                     # ASSUMED: one window upstairs
    skin(w, -OFF, L, 6.40, top, BRICK, breaks=brk)
    skin(w, -OFF, L, Z_BASE, 6.40, CONC, w_out=OFF + 0.02)
    w.mb.rect_z(-OFF, L, 0.0, OFF + 0.02, 6.40, 1, CONC)
    nm, cu0, cu1, cv0, cv1, cz = CHIMNEY_REAR                     # the stack is flush with this wall
    a, b = cv0 - V_ELL_S - 0.005, cv1 - V_ELL_S + 0.005
    w.mb.box(a, b, 0.0, OFF, min(top(a), top(b)) - 0.02, cz - 0.05, BRICK, "FLR")
    emit(w, "E")


# ================================================================== the wood-sided addition
OFF_A, GW_A = 0.06, 0.02


def siding_laps(W, s0, s1, zlo, zhi, skip=()):
    """horizontal lap shadow lines every 0.21 m (front + drip face only)"""
    z = zlo + 0.18
    while z + 0.03 < zhi:
        cuts = sorted((a, b) for a, b, za, zb in skip if za - 0.03 < z < zb + 0.03)
        x = s0
        for a, b in cuts:
            if a > x:
                W.db.box(x, a, OFF_A, OFF_A + 0.012, z, z + 0.025, SIDING, "FD")
            x = max(x, b)
        if s1 > x:
            W.db.box(x, s1, OFF_A, OFF_A + 0.012, z, z + 0.025, SIDING, "FD")
        z += 0.21


def facade_addition():
    w = Wall("S_Add", (AU0, AV0), (AU1, AV0))                 # s = u - AU0, outward -v
    L = w.L                                                   # 5.87
    zt = z_add(AV0)                                           # 9.17
    sc, a, b, za, zh = 1.77, 1.77 - 0.475, 1.77 + 0.475, 7.65, 8.95
    w.holes.append((a, b, za, zh))
    w.mb.rect_w(a, b, za, zh, GW_A, 1, GLASS)
    grid_frame(w, a, b, za, zh, 1, 1, SIGNB, fw=0.08, d0=GW_A, d=0.05)                      # blue-grey frame
    grid_frame(w, a + 0.08, b - 0.08, za + 0.08, zh - 0.08, 1, 1, RED, fw=0.05, d0=GW_A, d=0.06,
               row_z=[(za + zh) / 2])                                                       # red sash
    w.mb.box(a - 0.06, b + 0.06, OFF_A, OFF_A + 0.06, za - 0.07, za, WHITE, "FTDLR")         # white sill
    gmin = min(w.ground(x, 0.5) for x in (0.2, L / 2, L - 0.2))
    skin(w, 0.0, L + OFF_A, Z_BASE, zt, SIDING, w_out=OFF_A, w_in=GW_A)
    w.mb.rect_s(0.0, 0.0, OFF_A, Z_BASE, zt, -1, SIDING)
    siding_laps(w, 0.10, L - 0.04, gmin, zt - 0.25, skip=[(a - 0.06, b + 0.06, za - 0.07, zh)])
    w.db.box(L - 0.10, L + OFF_A + 0.025, OFF_A, OFF_A + 0.025, gmin - 0.05, zt, SIDING, "FTR")   # corner board
    w.db.box(0.0, 0.10, OFF_A, OFF_A + 0.025, gmin - 0.05, zt, SIDING, "FTL")
    w.mb.box(-0.02, L + OFF_A + 0.03, OFF_A, OFF_A + 0.04, zt - 0.22, zt + 0.05, WHITE, "FTDLR")  # fascia
    emit(w, "S")
    e = Wall("E_Add", (AU1, AV0), (AU1, AV1))                 # s = v - AV0, outward +u
    Le = e.L                                                  # 1.62
    top = lambda s: z_add(AV0 + max(0.0, s))
    skin(e, -OFF_A, Le, Z_BASE, top, SIDING, w_out=OFF_A)
    siding_laps(e, 0.0, Le - 0.15, gmin, zt - 0.25)
    e.db.box(0.0, 0.10, OFF_A, OFF_A + 0.025, gmin - 0.05, zt, SIDING, "FTL")
    pts = [(-0.02, zt + 0.05), (Le, top(Le) + 0.05)]           # rake fascia
    e.mb.face([(pts[0][0], OFF_A + 0.04, pts[0][1] - 0.27), (pts[1][0], OFF_A + 0.04, pts[1][1] - 0.27),
               (pts[1][0], OFF_A + 0.04, pts[1][1]), (pts[0][0], OFF_A + 0.04, pts[0][1])], (0, 1, 0), WHITE)
    emit(e, "E")


facade_w()
facade_dormer()
facade_s_main()
facade_bay()
facade_s_ell()
facade_e_ell()
facade_addition()

ent, ent_d, rf, rd = MB(), MB(), MB(), MB()
# ================================================================== ENTRY: the concrete stair from Winthrop St to the
# raised rear yard, along the addition's E end (Street View Nov 2024), and the landing at the ell's back door.
SU0, SU1 = AU1 + OFF_A + 0.02, AU1 + OFF_A + 1.02          # -249.87 .. -248.87
V_FOOT, V_TOP = 120.00, 123.25                             # foot at the hedge line / top at the yard gate
Z_YARD = 6.30                                              # lidar: 6.3-6.7 behind the ell (the DEM reads 4.7 there)
g0 = gz((SU0 + SU1) / 2, V_FOOT - 0.30)
N_R = 11
r_st = (Z_YARD - g0) / N_R
d_st = (V_TOP - V_FOOT) / (N_R - 1)
gl = g0 - 0.25
for k in range(1, N_R):
    va, vb = V_FOOT + (k - 1) * d_st, V_FOOT + k * d_st
    gbox(ent, SU0, SU1, va, vb, gl, g0 + k * r_st, CONC, "SEWT")
# (export pass, review M1) the landing is no longer a 1.6 m pedestal on the DEM: it grows into the raised rear yard inside
# 213's lot (u SU0..YU1, v V_TOP..YV1, top 6.30; lidar 6.3-6.7 behind the ell, J3mpv h325), closed by a buried timber
# retaining face on its open edges. A board fence (colliding) stands on the S edge E of the stair, in line with the
# gate (over the parking pad, NOTES), and on the N edge (211's yard is 5.2-5.8, v >= 127.95 stays 211's). Black iron
# rail on the E edge: posts + rails collide, pickets don't. The final yard grade stays a landscape hand-off.
YU1, YV1 = -247.30, 127.90
yb = min(gz(uu, vv) for uu in (SU0, (SU0 + YU1) / 2, YU1) for vv in (V_TOP, (V_TOP + YV1) / 2, YV1)) - 0.30
gbox(ent, SU0, YU1, V_TOP, YV1, yb, Z_YARD, CONC, "TW")                       # yard slab (concrete paving)
gbox(ent, SU0, SU1, V_TOP, YV1, yb, Z_YARD, CONC, "S")                        # top riser behind the stair
gbox(ent, SU1, YU1, V_TOP, YV1, yb, Z_YARD, WOOD, "S")                        # timber retaining faces
gbox(ent, SU0, YU1, V_TOP, YV1, yb, Z_YARD, WOOD, "NE")
FT = 0.04                                                                     # board fences, 0.9 m over the yard
gbox(ent, SU1, YU1 - 0.04, V_TOP, V_TOP + FT, Z_YARD - 0.02, Z_YARD + 0.90, WOOD, "SNEWT")
gbox(ent, SU0, YU1 - 0.04, YV1 - FT, YV1, Z_YARD - 0.02, Z_YARD + 0.90, WOOD, "SNEWT")
ue = YU1 - 0.05
ev0, ev1 = V_TOP + FT + 0.03, YV1 - FT - 0.03
for zz, r in ((Z_YARD + 0.92, 0.02), (Z_YARD + 0.12, 0.014)):
    bar(ent, (ue, ev0, zz), (ue, ev1, zz), r, DARK)
for pv in (ev0 + 0.02, (ev0 + ev1) / 2, ev1 - 0.02):
    bar(ent, (ue, pv, Z_YARD - 0.02), (ue, pv, Z_YARD + 0.96), 0.022, DARK)
vv = ev0 + 0.12
while vv < ev1 - 0.06:
    bar(ent_d, (ue, vv, Z_YARD + 0.12), (ue, vv, Z_YARD + 0.92), 0.008, DARK, caps=False)
    vv += 0.12
print("YARD SLAB", SU0, YU1, V_TOP, YV1, "top", Z_YARD, "bottom", round(yb, 2))
gbox(ent, U_ELL_REAR + OFF, -249.43, 123.65, 124.70, Z_YARD - 0.20, 6.46, CONC, "SNET")   # door step
print("YARD STAIR", N_R, "risers of", round(r_st, 3), "treads", round(d_st, 3), "foot", round(g0, 2))
# black iron handrail on the open (E) side: rail on three posts
ur = SU1 - 0.05
p_top = [(V_FOOT + 0.15, g0 + r_st + 0.90), (V_TOP, Z_YARD + 0.90)]
bar(ent_d, (ur, p_top[0][0], p_top[0][1]), (ur, p_top[1][0], p_top[1][1]), 0.02, DARK)
for t in (0.0, 0.5, 1.0):
    vv = p_top[0][0] + (p_top[1][0] - p_top[0][0]) * t
    k = min(N_R - 1, max(1, int((vv - V_FOOT) / d_st) + 1))
    zb = Z_YARD if t == 1.0 else g0 + k * r_st
    bar(ent_d, (ur, vv, zb), (ur, vv, p_top[0][1] + (p_top[1][1] - p_top[0][1]) * t + 0.03), 0.022, DARK)
# black iron gate at the top of the stair (non-colliding)
for uu in (SU0 + 0.03, SU1 - 0.03):
    bar(ent_d, (uu, V_TOP, Z_YARD), (uu, V_TOP, Z_YARD + 1.0), 0.025, DARK)
for zz in (Z_YARD + 0.12, Z_YARD + 0.95):
    bar(ent_d, (SU0 + 0.03, V_TOP, zz), (SU1 - 0.03, V_TOP, zz), 0.015, DARK)
uu = SU0 + 0.13
while uu < SU1 - 0.08:
    bar(ent_d, (uu, V_TOP, Z_YARD + 0.12), (uu, V_TOP, Z_YARD + 0.95), 0.008, DARK, caps=False)
    uu += 0.11
# grey downspout from the ell's eave at its rear corner down to the yard landing
tube(rd, (U_ELL_REAR + 0.08, V_ELL_S - 0.16, Z_ELL_EAVE - 0.05), (U_ELL_REAR + 0.08, V_ELL_S - 0.16, Z_YARD), 0.045,
     SILVER, n=6)
# (export pass, review L3) black iron wall handrail on 213's brick along craig_211's S stoop flight (olXQf h70,
# KVnCd h118): round rail 0.08 m off the brick, about 0.9 m over the nosings, on three wall brackets, both ends returned
# into the wall. Kept off 211's strip (v >= 126.50) and above the cream base (6.55). Non-colliding.
uw, uh = U_WALL - OFF, U_WALL - OFF - 0.08                    # brick face -266.10, rail line -266.18
hr = [(126.45, 7.55), (125.30, 6.75)]
tube(ent_d, (uh, hr[0][0], hr[0][1]), (uh, hr[1][0], hr[1][1]), 0.02, DARK, n=8)
for vv, zz in hr:
    tube(ent_d, (uw, vv, zz), (uh, vv, zz), 0.02, DARK, n=6)                      # end returns into the wall
for vv in (126.20, 125.85, 125.50):
    tube(ent_d, (uw, vv, on_line(hr[::-1], vv) - 0.04), (uh, vv, on_line(hr[::-1], vv) - 0.02), 0.012, DARK, n=6)
# (export pass, review L5) red downspout from the parapet's rear scroll down the bay's W corner onto the addition
# roof (J3mpv h325), with a short leader out of the main block's back wall. Clear of the bay cap and corbels.
dsu, dsv = -255.70, 121.93
tube(rd, (U_MAIN_REAR, dsv, 16.12), (dsu, dsv, 16.12), 0.04, RED, n=6)
tube(rd, (dsu, dsv, 16.16), (dsu, dsv, z_add(dsv) + 0.02), 0.045, RED, n=6)

# ================================================================== ROOFS: parapet coping, chimney caps, flashings
# white stone coping along the shaped Winthrop parapet (it follows the mansard at the front corner, runs level at
# 16.70 and drops at the rear corner), overhanging the brick skin
cop = [(U_WALL - OFF - 0.04, PAR_TOP[0][1] + 0.04)] + [(u, z + 0.04) for u, z in PAR_TOP]
gprism(rf, cop, 0.14, V_S - OFF - 0.05, V_PAR + 0.03, "v", WHITE, WHITE, WHITE, WHITE)
for nm, cu0, cu1, cv0, cv1, cz in CHIMNEYS:
    gbox(rf, cu0 - 0.05, cu1 + 0.05, V_S - OFF - 0.05, cv1 + 0.05, cz - 0.06, cz + 0.02, CONC, "SNEWTD")
nm, cu0, cu1, cv0, cv1, cz = CHIMNEY_REAR
gbox(rf, cu0 - 0.05, cu1 + OFF + 0.05, cv0 - 0.05, cv1 + 0.05, cz - 0.06, cz + 0.02, CONC, "SNEWTD")
for su, sv in ((cu0 + 0.25, cv0 + 0.28), (cu0 + 0.25, cv1 - 0.28)):          # two clay flue pots
    tube(rd, (su, sv, cz + 0.02), (su, sv, cz + 0.30), 0.10, RED, n=8)
# white cap on the bay (the parapet's scroll drops onto it), overhanging the skins
gbox(rf, BU0, BU1 + OFF + 0.06, BV0 - OFF - 0.06, BV1, BZ1 - 0.12, BZ1 + 0.06, WHITE, "SENTD")
# metal flashing along the main roof's back edge over the ell
gbox(rf, U_MAIN_REAR - 0.12, U_MAIN_REAR + 0.02, V_RAMP, V_N, z_main(U_MAIN_REAR) - 0.02,
     z_main(U_MAIN_REAR) + 0.05, SILVER, "SNEWT")
# addition roof: metal flashing up the ell wall E of the bay, two vent pipes
fv0, fv1 = V_ELL_S - OFF - 0.25, V_ELL_S - OFF
gbox(rf, BU1 + OFF, U_ELL_REAR + OFF, fv0, fv1, z_add(fv0) - 0.03, z_add(fv1) + 0.12, SILVER, "SEWT")
for uu, vv in ((-253.0, 122.70), (-251.2, 122.55)):
    tube(rd, (uu, vv, z_add(vv) - 0.05), (uu, vv, z_add(vv) + 0.45), 0.05, DARK, n=6)

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_rail", "RAIL_DETAIL", 0),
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
