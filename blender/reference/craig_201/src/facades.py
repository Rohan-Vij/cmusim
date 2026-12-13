# 201 S. Craig St. (the Craig-Henry Building, c. 1895, private, cmu:false; OSM way/173057992): facades + roofs for
# CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_201.blend \
#       --python blender/reference/craig_201/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_201_MASSING; no verify / save), 2. rebuilds every other child collection of
# CRAIG_201 (FACADE_W / N / E / S, ENTRY, ROOFS, TRIM_DETAIL, RAIL_DETAIL, SIGN_DETAIL), 3. box UVs, 4. stats, lidar
# check, save.
# Every detailed wall gets a skin OFF proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Helpers (MB, Wall, skin, gbox, gprism,
# bar, box_uvs) are craig_205/src/facades.py's.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   SV Sep 2026 pano fLDdWgq9vNOkQ5aN8HYKsg (Craig x Henry NW corner), heading 130: both street faces of the corner
#     block. Craig (W) face: the "201" door at its N end (glazed aluminium double door, limestone pilasters, a
#     limestone transom panel with "201" between two stars, a thin dark hood, a limestone panel with 3 recessed
#     tablets above), a storefront window S of it on a limestone water table, basement lights under it, a limestone
#     string course over the ground storey, 3 white 1-over-1 windows on each upper floor, plain parapet with a thin
#     coping. Henry (N) face: a tall 4-light storefront near the corner, brick 2nd floor (4 windows), the top floor
#     in cream siding with 4 windows behind a brick corner pier.
#   SV Sep 2026 pano 5UmyRvj9aM2WVCXVyCvElA (Craig, in front of 203), headings 40 / 85: the Craig face from the S
#     (storefront, basement lights, FOR RENT placard: temporary, skipped).
#   SV Nov 2024 pano 3iSTYAGsvEaBJsOzPVYYrw (4699 Henry St), headings 150 / 200: the main block's Henry face. Dark
#     rusticated stone plinth with basement lights; the entrance (white pilasters with stars, flat white hood on the
#     lidar's 9.7 ledge, a dark glazed door, 2-3 steps between brick planters, a mailbox panel to the right); a
#     round oculus over the hood and a white-cased window over that; a black steel fire-escape balcony across the
#     entrance bay at the 2nd floor; dark-framed 1-over-1 windows with flat limestone lintels and sills; a white
#     bracketed cornice under the eave; dormer N_B (one window) beside the brick chimney; the decorated N cross gable
#     (white bargeboards, finial, a pair of attic windows); the small dormer N_C.
#   SV Nov 2024 pano 6Hh7qyQp7shX-WnJcf_mdw (4611 Henry St), heading 225: the E end: brick, a ground-floor door near
#     the S end with trash bins in the yard, one wide and one narrow window on the 2nd floor, the cream gable with
#     one window and an AC box under it.
#   No tenant signs (the task names Oliverio Hair & Nails and offices) are legible in any of these views: the only
#   lettering modelled is "201" over the Craig door.
# Frames: G = building grid (massing.py): u east (away from Craig), v north (Henry St), TH = +5.525 deg.
#   Z = NAVD88 - 272. Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the
#   massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_201", "CRAIG_201"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
DEM = MS["dem"]
Z_BASE = MS["Z_BASE"]
CB, CBX, WALL, NBAY = MS["CB"], MS["CBX"], MS["WALL"], MS["NBAY"]
CB_TOP = MS["CB_TOP"]                               # 17.22
Z_SOFFIT, Z_EAVE = MS["Z_SOFFIT"], MS["Z_EAVE"]     # 14.85 / 15.10
RIDGE_V, RIDGE_Z = MS["RIDGE_V"], MS["RIDGE_Z"]
SL_S, SL_N = MS["SL_S"], MS["SL_N"]
EAVE_S_V, EAVE_N_V = MS["EAVE_S_V"], MS["EAVE_N_V"]
ROOF_E_U = MS["ROOF_E_U"]
NG, SG = MS["NG"], MS["SG"]
DORMERS, SHED = MS["DORMERS"], MS["SHED"]

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)

BRICK, WHITE, CREAM = "MAT_BrickRed", "MAT_TrimWhite", "MAT_SidingCream"       # massing.py
SHINGLE, MEMB = "MAT_RoofShingle", "MAT_RoofMembrane"
GLASS, LIME, PLINTH = "MAT_Glass", "MAT_Limestone", "MAT_LimestoneDark"
BRONZE, STEEL, CONC = "MAT_DarkBronze", "MAT_RailSteel", "MAT_Concrete"
SILVER = "MAT_MullionSilver"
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

# ------------------------------------------------------------------ materials (shared names / values)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # shared glazing value (= craig_203 / 205)
mat(LIME, (0.76, 0.72, 0.63), 0.85)                       # shared: limestone surround, water table, sills, lintels
mat(PLINTH, (0.24, 0.21, 0.17), 0.85)                     # dark rusticated stone plinth of the main block (SV)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                 # shared: storefront frames, door leaves, main-block sash
mat(STEEL, (0.16, 0.17, 0.18), 0.5, 0.6)                  # shared: black steel fire escape
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # shared: stoops, AC box
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)                # shared: mailbox panel, door pulls
assert all(n in bpy.data.materials for n in (BRICK, WHITE, CREAM, SHINGLE, MEMB))     # massing.py

# ------------------------------------------------------------------ levels (Street View proportions, lidar ground)
# Sidewalks: Craig 6.65-6.69 at the face, Henry 6.51-6.67 (REF_terrain / ref.json DEM).
CB_DOOR = 7.02                  # "201" door sill: two risers over the Craig sidewalk (6.68)
WT = (7.55, 7.75)               # corner block limestone water table / storefront sill
SF_HEAD, SF_TR = 10.35, 9.70    # storefront head, transom bar
SC = (10.98, 11.15)             # limestone string course over the ground storey
CORB = (13.95, 14.10)           # brick corbel band under the top floor (Craig) / cream band trim (Henry)
CW2, CW3 = (11.35, 13.35), (14.35, 16.35)     # corner block upper windows
CREAM_Z = 14.0                  # Henry face of the corner block + bay: cream siding top floor from here
PL_TOP = 7.70                   # main block dark stone plinth (raised basement)
F1, F2 = (8.60, 10.60), (11.80, 13.75)        # main block 1st / 2nd floor windows
BSM = (6.90, 7.45)              # basement lights
HN_DOOR = 7.05                  # Henry St entrance sill (3 risers between brick planters)
FRIEZE = (14.40, 14.85)         # white frieze board under the bracketed eave
E_DOOR = 6.95                   # E side door sill (one riser over the yard, 6.79)
NE_DOOR, NE_DOOR_V = 7.30, (170.80, 171.70)    # NE corner door: landing + 4 risers N to the Henry sidewalk


def win(W, sc, width, za, zh, frame=BRONZE, sill=LIME, lintel=LIME, cols=1, rows=2):
    """punched window: glass on GW, sash frame, stone sill and flat stone lintel"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    grid_frame(W, a, b, za, zh, cols, rows, frame, fw=0.06, d=0.05)
    if sill:
        W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.06, za - 0.09, za, sill, "FTDLR")
    if lintel:
        W.mb.box(a - 0.10, b + 0.10, 0.0, OFF + 0.03, zh, zh + 0.22, lintel, "FTDLR")


def basement(W, sc, width=0.85):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, BSM[0], BSM[1]))
    W.mb.rect_w(a, b, BSM[0], BSM[1], GW, 1, GLASS)
    grid_frame(W, a, b, BSM[0], BSM[1], 2, 1, BRONZE, fw=0.05, d=0.04)


def storefront(W, a, b, cols):
    W.holes.append((a, b, WT[1], SF_HEAD))
    W.mb.rect_w(a, b, WT[1], SF_HEAD, GW, 1, GLASS)
    grid_frame(W, a, b, WT[1], SF_HEAD, cols, 2, BRONZE, fw=0.07, row_z=[SF_TR])


def brackets(W, s0, s1, depth, step=0.95):
    n = max(1, int(round((s1 - s0) / step)))
    for k in range(n + 1):
        x = s0 + (s1 - s0) * k / n
        W.db.box(x - 0.05, x + 0.05, OFF + 0.03, depth, FRIEZE[0] + 0.08, FRIEZE[1], WHITE, "FBDLR")


def frieze(W, s0, s1):
    W.mb.box(s0, s1, OFF, OFF + 0.03, FRIEZE[0], FRIEZE[1], WHITE, "FTDLR")


def plinth_skin(W, s0, s1, top=Z_SOFFIT, gaps=()):
    skin(W, s0, s1, Z_BASE, PL_TOP, PLINTH)
    skin(W, s0, s1, PL_TOP, top, BRICK)
    xs = [s0] + [x for g in sorted(gaps) for x in g] + [s1]          # stone cap on the plinth, broken at doors
    for a, b in zip(xs[::2], xs[1::2]):
        W.mb.box(a, b, 0.0, OFF + 0.05, PL_TOP - 0.06, PL_TOP + 0.06, LIME, "FTDLR")


# ================================================================== CORNER BLOCK, S. Craig (W) face
def facade_corner_w():
    w = Wall("W_Corner", (CB[0], CB[3]), (CB[0], CB[2]))       # s = 173.20 - v, outward -u (S. Craig St)
    L = w.L                                                     # 8.60
    d0, d1 = 0.70, 2.20                                         # "201" double door (v 172.50..171.00)
    # door: glazed aluminium double door in a limestone surround, 0.08-0.16 m reveal
    w.holes.append((d0, d1, Z_BASE - 0.05, 9.35, True, 0.02, LIME))
    w.mb.rect_w(d0, d1, CB_DOOR, 9.35, 0.02, 1, GLASS)
    for x0, x1 in ((d0, d0 + 0.09), ((d0 + d1) / 2 - 0.04, (d0 + d1) / 2 + 0.04), (d1 - 0.09, d1)):
        w.db.box(x0, x1, 0.02, 0.07, CB_DOOR, 9.35, BRONZE, "FLR")
    for z0, z1 in ((CB_DOOR, CB_DOOR + 0.20), (9.25, 9.35)):
        w.db.box(d0, d1, 0.02, 0.07, z0, z1, BRONZE, "FTD")
    for x in ((d0 + d1) / 2 - 0.14, (d0 + d1) / 2 + 0.11):
        w.db.box(x, x + 0.03, 0.07, 0.12, CB_DOOR + 0.85, CB_DOOR + 1.45, SILVER, "FTDLR")   # pulls
    w.mb.box(0.45, d0, 0.0, OFF + 0.08, CB_DOOR, 9.35, LIME, "FTLR")                         # pilasters
    w.mb.box(d1, 2.45, 0.0, OFF + 0.08, CB_DOOR, 9.35, LIME, "FTLR")
    w.mb.box(0.45, 2.45, 0.0, OFF + 0.06, 9.35, 9.85, LIME, "FDLR")                           # transom panel
    w.mb.box(0.35, 2.55, 0.0, OFF + 0.35, 9.85, 10.00, BRONZE, "FTDLR")                       # thin dark hood
    w.mb.box(0.55, 2.35, 0.0, OFF + 0.03, 10.05, 10.95, LIME, "FTDLR")                        # tablet panel
    for k in range(3):                                                                         # 3 recessed tablets
        x0 = 0.62 + k * 0.58
        w.db.box(x0, x0 + 0.50, OFF + 0.03, OFF + 0.045, 10.17, 10.83, LIME, "FTDLR")
    sign(w, "SIGN_1", "201", 1.12, 1.78, OFF + 0.06, OFF + 0.075, 9.45, 9.77, LIME)
    # tenant directory board on the brick pier N of the door surround (review defect 3; strips not legible: no text)
    w.db.box(0.10, 0.40, OFF, OFF + 0.03, 7.70, 8.70, BRONZE, "FTDLR")
    # storefront S of the door on the water table, basement lights under it
    storefront(w, 3.30, 6.80, 2)                                # 2 lights + transom (SV)
    for sc in (4.45, 5.75):
        basement(w, sc)
    # upper floors: 3 white 1-over-1 windows each, limestone sills and lintels
    for sc in (1.60, 4.30, 7.00):
        win(w, sc, 1.00, *CW2, frame=WHITE)
        win(w, sc, 1.00, *CW3, frame=WHITE)
    skin(w, -OFF, L + OFF, Z_BASE, 17.60, BRICK)
    for s0, s1 in ((-OFF - 0.06, 0.45), (2.45, L + OFF + 0.06)):
        w.mb.box(s0, s1, 0.0, OFF + 0.06, *WT, LIME, "FTDLR")                                 # water table
    w.mb.box(-OFF - 0.06, L + OFF + 0.06, 0.0, OFF + 0.07, *SC, LIME, "FTDLR")                # string course
    w.mb.box(-OFF - 0.04, L + OFF + 0.04, 0.0, OFF + 0.05, *CORB, BRICK, "FTDLR")             # brick corbel band
    w.mb.box(-OFF - 0.05, L + OFF + 0.05, -0.30, OFF + 0.05, 17.60, 17.68, LIME, "FTDLR")     # parapet coping
    emit(w, "W")


# ================================================================== CORNER BLOCK + BAY, Henry (N) face
def facade_corner_n():
    w = Wall("N_Corner", (CBX[1], CB[3]), (CB[0], CB[3]))      # s = -256.40 - u, outward +v (Henry St)
    L = w.L                                                     # 8.10
    PIER = L - 0.50                                             # brick corner pier, u -264.00..-264.50
    PARA = L - 0.30                                             # W parapet (u -264.20..-264.50) reaches 17.60
    storefront(w, 5.00, 7.50, 4)                                # tall 4-light storefront near the corner
    basement(w, 6.25, 1.0)
    win(w, 1.45, 0.90, 8.30, SF_HEAD, frame=WHITE)              # the bay's ground-floor window
    basement(w, 1.45)
    for sc in (1.00 + 0.45, 2.90, 4.90, 6.90):                  # 4 bays
        win(w, sc, 0.95, *CW2, frame=WHITE)
        gable_window(w, sc, 0.95, 14.45, 16.45)                 # cream top floor: white-cased sash
    skin(w, -OFF, L + OFF, Z_BASE, CREAM_Z, BRICK)
    skin(w, PIER, L + OFF, CREAM_Z, lambda s: 17.60 if s > PARA else CB_TOP, BRICK, breaks=[PARA])
    skin(w, -OFF, PIER, CREAM_Z, CB_TOP, CREAM)
    w.mb.box(-OFF, L + OFF + 0.06, 0.0, OFF + 0.06, *WT, LIME, "FTDLR")
    w.mb.box(-OFF, L + OFF + 0.06, 0.0, OFF + 0.07, *SC, LIME, "FTDLR")
    w.mb.box(PIER, L + OFF + 0.04, 0.0, OFF + 0.05, *CORB, BRICK, "FTDR")
    w.mb.box(-OFF - 0.02, PIER, 0.0, OFF + 0.05, CORB[0], CORB[1] + 0.02, WHITE, "FTDL")     # cream band sill board
    w.mb.box(-OFF - 0.02, PIER, 0.0, OFF + 0.08, 16.95, CB_TOP + 0.03, WHITE, "FTDL")        # fascia
    downspout(w, -0.02, Z_BASE + 0.4, 16.95, m=BRONZE)
    emit(w, "N")

    r = Wall("E_Bay", (CBX[1], WALL[3]), (CBX[1], CB[3]))      # bay's E return, s = v - 172.00, outward +u
    Lr = r.L                                                    # 1.20
    cut = EAVE_N_V - WALL[3]                                    # 0.55: N of the main eave the return runs to 17.22
    skin(r, OFF, Lr + OFF, Z_BASE, CREAM_Z, BRICK)
    skin(r, OFF, Lr + OFF, CREAM_Z, lambda s: CB_TOP if s > cut else Z_SOFFIT, CREAM, breaks=[cut])
    r.mb.box(OFF, Lr + OFF, 0.0, OFF + 0.06, *WT, LIME, "FTDLR")
    r.mb.box(OFF, Lr + OFF, 0.0, OFF + 0.07, *SC, LIME, "FTDLR")
    r.mb.box(cut, Lr + OFF, 0.0, OFF + 0.08, 16.95, CB_TOP + 0.03, WHITE, "FTDLR")
    emit(r, "N")


# ================================================================== MAIN BLOCK, Henry (N) faces
def facade_main_n():
    # --- W of the N bay: the entrance bay, oculus, cased window, fire escape
    w = Wall("N_MainW", (NBAY[0], WALL[3]), (CBX[1], WALL[3]))  # s = -249.40 - u, outward +v
    L = w.L                                                     # 7.00
    se = -249.40 - (-252.60)                                    # entrance axis, s 3.20
    for sc in (1.10, 5.30):
        win(w, sc, 0.95, *F1)
        win(w, sc, 0.95, *F2)
        basement(w, sc)
    # entrance: dark glazed single door, white pilasters (stars), white frieze, flat white hood on the 9.7 ledge
    a, b = se - 0.55, se + 0.55
    w.holes.append((a, b, Z_BASE - 0.05, 9.35, True, 0.02, WHITE))
    # black-framed, almost fully glazed leaf (review defect 4): glass recessed 0.03 behind a 0.10 bronze frame
    w.mb.rect_w(a, b, HN_DOOR, 9.35, 0.02, 1, GLASS)
    w.db.box(a, a + 0.10, 0.02, 0.05, HN_DOOR, 9.35, BRONZE, "FLR")
    w.db.box(b - 0.10, b, 0.02, 0.05, HN_DOOR, 9.35, BRONZE, "FLR")
    w.db.box(a + 0.10, b - 0.10, 0.02, 0.05, HN_DOOR, HN_DOOR + 0.22, BRONZE, "FT")
    w.db.box(a + 0.10, b - 0.10, 0.02, 0.05, 9.25, 9.35, BRONZE, "FD")
    w.db.box(b - 0.24, b - 0.21, 0.05, 0.10, HN_DOOR + 0.90, HN_DOOR + 1.40, SILVER, "FTDLR")   # pull
    w.mb.box(a - 0.40, a, 0.0, OFF + 0.12, HN_DOOR, 9.35, WHITE, "FTLR")
    w.mb.box(b, b + 0.40, 0.0, OFF + 0.12, HN_DOOR, 9.35, WHITE, "FTLR")
    w.mb.box(a - 0.40, b + 0.40, 0.0, OFF + 0.10, 9.35, 9.55, WHITE, "FDLR")
    w.db.box(b + 0.55, b + 0.85, OFF, OFF + 0.05, 8.00, 8.90, SILVER, "FTDLR")               # mailbox / buzzer panel
    # oculus over the hood: round glazed light in a reddish-brown ring with a thin white sash ring (12 segments;
    # review defect 5, SV 4699 Henry h185)
    zc, n = 10.95, 12
    ring = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
    w.db.face([(se + 0.30 * c, OFF + 0.005, zc + 0.30 * s_) for c, s_ in ring], (0, 1, 0), GLASS)
    for r0, r1, wz, m in ((0.30, 0.34, OFF + 0.045, WHITE), (0.34, 0.42, OFF + 0.04, BRICK)):
        for k in range(n):
            (c0, s0_), (c1, s1_) = ring[k], ring[(k + 1) % n]
            w.db.face([(se + r0 * c0, wz, zc + r0 * s0_), (se + r1 * c0, wz, zc + r1 * s0_),
                       (se + r1 * c1, wz, zc + r1 * s1_), (se + r0 * c1, wz, zc + r0 * s1_)],
                      (0, 1, 0), m)
    # white-cased window over the oculus (2nd floor, on the entrance axis)
    gable_window(w, se, 0.80, F2[0], 13.60)
    plinth_skin(w, 0.10, L - 0.10, gaps=[(a - 0.40, b + 0.40)])
    frieze(w, 0.10, L - 0.10)
    brackets(w, 0.25, L - 0.25, EAVE_N_V - WALL[3] - 0.05)
    downspout(w, L - 0.25, Z_BASE + 0.4, Z_SOFFIT, m=BRONZE)
    emit(w, "N")

    # --- E of the N bay
    w = Wall("N_MainE", (WALL[1], WALL[3]), (NBAY[1], WALL[3]))  # s = -235.95 - u, outward +v
    L = w.L                                                     # 7.85
    for sc in (1.65, 3.95, 6.25):
        win(w, sc, 0.95, *F1)
        win(w, sc, 0.95, *F2)
        basement(w, sc)
    plinth_skin(w, -OFF, L - 0.10)
    frieze(w, -OFF, L - 0.10)
    brackets(w, 0.15, L - 0.25, EAVE_N_V - WALL[3] - 0.05)
    downspout(w, 0.15, Z_BASE + 0.4, Z_SOFFIT, m=BRONZE)
    downspout(w, L - 0.25, Z_BASE + 0.4, Z_SOFFIT, m=BRONZE)
    emit(w, "N")

    # --- the shallow N bay under the decorated cross gable: front + returns
    w = Wall("N_Bay", (NBAY[1], NBAY[3]), (NBAY[0], NBAY[3]))   # s = -243.80 - u, outward +v
    L = w.L                                                     # 5.60
    for sc in (1.50, 4.10):
        win(w, sc, 1.00, *F1)
        win(w, sc, 1.00, *F2)
        basement(w, sc)
    plinth_skin(w, -OFF, L + OFF)
    frieze(w, -OFF, L + OFF)
    brackets(w, 0.10, L - 0.10, NG["v1"] - NBAY[3] - 0.03, step=0.9)
    emit(w, "N")
    for nm, a, b in (("N_BayE", (NBAY[1], WALL[3]), (NBAY[1], NBAY[3])),
                     ("N_BayW", (NBAY[0], NBAY[3]), (NBAY[0], WALL[3]))):
        w = Wall(nm, a, b)
        s0, s1 = (OFF, w.L + OFF) if nm == "N_BayE" else (-OFF, w.L - OFF)
        plinth_skin(w, s0, s1)
        frieze(w, s0, s1)
        emit(w, "N")


# ================================================================== MAIN BLOCK E end (side yard) + S wall E of 203
def facade_main_e():
    w = Wall("E_Main", (WALL[1], WALL[2]), (WALL[1], WALL[3]))  # s = v - 165.20, outward +u
    L = w.L                                                     # 6.80
    a, b = 0.90, 1.80                                           # side door near the S end (SV 4611 Henry h225)
    w.holes.append((a, b, Z_BASE - 0.05, E_DOOR + 2.10, True))
    w.mb.rect_w(a, b, E_DOOR, E_DOOR + 2.10, GW, 1, BRONZE)
    w.db.box(a + 0.18, b - 0.18, GW, GW + 0.01, E_DOOR + 1.20, E_DOOR + 1.95, GLASS, "F")
    w.mb.box(a - 0.10, b + 0.10, 0.0, OFF + 0.03, E_DOOR + 2.10, E_DOOR + 2.32, LIME, "FTDLR")
    # NE corner door up the steel-railed stair (review defect 1; SV 4611 Henry h225, massing notes): v 170.80..171.70
    na, nb = NE_DOOR_V[0] - WALL[2], NE_DOOR_V[1] - WALL[2]
    w.holes.append((na, nb, Z_BASE - 0.05, NE_DOOR + 2.10, True))
    w.mb.rect_w(na, nb, NE_DOOR, NE_DOOR + 2.10, GW, 1, BRONZE)
    w.db.box(na + 0.18, nb - 0.18, GW, GW + 0.01, NE_DOOR + 1.20, NE_DOOR + 1.95, GLASS, "F")
    w.mb.box(na - 0.10, nb + 0.10, 0.0, OFF + 0.03, NE_DOOR + 2.10, NE_DOOR + 2.32, LIME, "FTDLR")
    win(w, 3.60, 0.90, *F1)                                     # one 1st-floor window mid-face (review defect 2)
    win(w, 1.15, 0.70, *F2)                                     # narrow / wide 3-light / narrow on the 2nd floor
    win(w, 3.00, 1.60, *F2, cols=3)
    win(w, 5.60, 0.70, *F2)
    plinth_skin(w, -OFF, L + OFF, gaps=[(a - 0.10, b + 0.10), (na - 0.10, nb + 0.10)])
    frieze(w, -OFF, L + OFF)
    emit(w, "E")

    # cream E gable on the roof's end cap (u -235.65): one window, an AC box under it, white rakes
    wo = 0.04
    g = Wall("E_Gable", (ROOF_E_U, EAVE_S_V), (ROOF_E_U, EAVE_N_V))   # s = v - 164.75, outward +u
    L = g.L
    fs, sr, fn = MS["FOOT_S_V"] - EAVE_S_V, RIDGE_V - EAVE_S_V, MS["FOOT_N_V"] - EAVE_S_V

    def roof(s):
        if s <= fs or s >= fn:
            return Z_EAVE
        return Z_EAVE + (RIDGE_Z - Z_EAVE) * ((s - fs) / (sr - fs) if s <= sr else (fn - s) / (fn - sr))

    gable_window(g, sr, 0.90, 15.75, 17.00, w_glass=0.01, w_out=wo)
    skin(g, 0.0, L, Z_SOFFIT, lambda s: max(Z_SOFFIT + 0.05, roof(s) - 0.20), CREAM, breaks=[fs, sr, fn],
         w_out=wo, w_in=0.01)
    rake(g, fs, Z_EAVE, sr, RIDGE_Z, wo + 0.02)
    rake(g, sr, RIDGE_Z, fn, Z_EAVE, wo + 0.02)
    g.db.box(sr - 0.33, sr + 0.33, wo, wo + 0.45, 15.10, 15.52, CONC, "FTDLR")                 # AC box
    emit(g, "E")

    s = Wall("S_Main", (-246.50, WALL[2]), (WALL[1], WALL[2]))  # s = u + 246.50, outward -v (203's rear yard)
    L = s.L                                                     # 10.55; windows ASSUMED (not surveyed)
    for sc in (2.00, 6.00, 9.00):
        win(s, sc, 0.90, *F1)
        win(s, sc, 0.90, *F2)
    plinth_skin(s, 0.0, L + OFF)
    frieze(s, 0.0, L + OFF)
    emit(s, "S")


# ================================================================== dormers + cross-gable faces (cream, white trim)
def lerp(p, q, x):
    return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])


def dormer_face(nm, side, a, b, ztop, windows):
    wo = 0.04
    w = Wall(nm, a, b)
    L = w.L
    for sc, width, lights in windows:
        gable_window(w, sc, width, 15.38, min(16.60, ztop - 0.36), w_glass=0.01, w_out=wo, lights=lights)
    skin(w, -0.02, L + 0.02, Z_EAVE - 0.02, ztop - 0.18, CREAM, w_out=wo, w_in=0.01)
    w.mb.box(-0.10, L + 0.10, -0.05, wo + 0.12, ztop - 0.20, ztop + 0.02, WHITE, "FTDLR")      # cornice cap
    emit(w, side)


def facade_dormers():
    for name, du0, du1, dv, dz in DORMERS:
        if dv > RIDGE_V:                                        # N dormers, outward +v
            a, b = (du1, dv), (du0, dv)
            L = du1 - du0
            if name.endswith("N_B"):
                wins = [(du1 - (-254.60), 0.80, 1)]             # one window W of centre (SV 4699 Henry h200)
            else:
                wins = [(L / 2, 1.30, 2)]                       # N_C: a pair
            dormer_face("N_" + name[2:], "N", a, b, dz, wins)
        else:                                                   # S_1, outward -v; E cheek dies into the S gable
            du1v = -249.60
            dormer_face("S_" + name[2:], "S", (du0, dv), (du1v, dv), dz, [((du1v - du0) / 2, 0.80, 1)])
    L = SHED["u1"] - SHED["u0"]
    dormer_face("S_Dormer_Shed", "S", (SHED["u0"], SHED["v_face"]), (SHED["u1"], SHED["v_face"]), SHED["z_face"],
                [(1.60, 0.80, 1), (4.20, 0.80, 1), (6.80, 0.80, 1)])


def facade_cross_gables():
    for g, side in ((NG, "N"), (SG, "S")):
        hw = (g["z"] - Z_EAVE) / g["sl"]
        wo = 0.04
        if side == "N":
            w = Wall("N_XGable", (g["u"] + hw, g["v1"]), (g["u"] - hw, g["v1"]))
        else:
            w = Wall("S_XGable", (g["u"] - hw, g["v1"]), (g["u"] + hw, g["v1"]))
        L = w.L
        pa, pr, pb = (0.0, Z_EAVE), (L / 2, g["z"]), (L, Z_EAVE)

        def roof(s, pa=pa, pr=pr, pb=pb):
            return lerp(pa, pr, s) if s <= pr[0] else lerp(pr, pb, s)

        if side == "N":
            # decorated gable: a pair of attic windows, deep white bargeboards, a king-post / collar tie, finial
            gable_window(w, L / 2, 1.40, 15.45, 16.85, w_glass=0.01, w_out=wo, lights=2)
            dep = 0.32
            skin(w, 0.0, L, Z_SOFFIT, lambda s: max(Z_SOFFIT + 0.05, roof(s) - dep), CREAM, breaks=[L / 2],
                 w_out=wo, w_in=0.01)
            rake(w, 0.0, Z_EAVE, L / 2, g["z"], wo + 0.03, depth=dep)
            rake(w, L / 2, g["z"], L, Z_EAVE, wo + 0.03, depth=dep)
            zt = 17.30
            dd = (g["z"] - dep - zt) / g["sl"]
            w.db.box(L / 2 - dd, L / 2 + dd, wo, wo + 0.06, zt - 0.10, zt, WHITE, "FTDLR")      # collar tie
            w.db.box(L / 2 - 0.05, L / 2 + 0.05, wo, wo + 0.07, zt, g["z"] - dep + 0.02, WHITE, "FLR")  # king post
            w.db.box(L / 2 - 0.05, L / 2 + 0.05, wo - 0.05, wo + 0.08, g["z"] - 0.05, 18.95, WHITE, "FBTLR")  # finial
            w.db.box(-0.02, L + 0.02, 0.0, wo + 0.04, Z_SOFFIT, Z_SOFFIT + 0.25, WHITE, "FTDLR")   # frieze board
        else:
            gable_window(w, L / 2, 0.80, 15.40, 16.60, w_glass=0.01, w_out=wo)
            skin(w, 0.0, L, Z_SOFFIT, lambda s: max(Z_SOFFIT + 0.05, roof(s) - 0.20), CREAM, breaks=[L / 2],
                 w_out=wo, w_in=0.01)
            rake(w, 0.0, Z_EAVE, L / 2, g["z"], wo + 0.02)
            rake(w, L / 2, g["z"], L, Z_EAVE, wo + 0.02)
        emit(w, side)


facade_corner_w()
facade_corner_n()
facade_main_n()
facade_main_e()
facade_dormers()
facade_cross_gables()

ent, ent_d, rf, rd, rl = MB(), MB(), MB(), MB(), MB()   # entry, entry detail, roofs, roof detail, railing detail

# ================================================================== ENTRY: stoops, hood, planters
UW = CB[0] - OFF                                            # Craig skin plane, u -264.60
# "201" door: a landing at the door sill and one step down to the Craig sidewalk (6.65-6.69)
gbox(ent, UW - 0.45, CB[0], 170.75, 172.75, Z_BASE + 0.2, CB_DOOR, LIME, "SNWT")
gbox(ent, UW - 0.75, UW - 0.45, 170.65, 172.85, Z_BASE + 0.2, CB_DOOR - 0.17, LIME, "SNWT")
print("CRAIG stoop grade", round(gz(UW - 0.9, 171.75), 2), "sill", CB_DOOR)
# Henry St entrance: landing + 2 steps between brick planters; the flat white hood on the lidar ledge (z 9.7)
VN = WALL[3]
gbox(ent, -253.95, -251.25, VN, 172.95, Z_BASE + 0.2, HN_DOOR, CONC, "SNEWT")
gbox(ent, -253.95, -251.25, 172.95, 173.25, Z_BASE + 0.2, HN_DOOR - 0.15, CONC, "NEWT")
gbox(ent, -253.95, -251.25, 173.25, 173.55, Z_BASE + 0.2, HN_DOOR - 0.30, CONC, "NEWT")
for u0, u1 in ((-255.00, -253.95), (-251.25, -250.20)):
    gbox(ent, u0, u1, VN + OFF, 173.55, Z_BASE + 0.2, 7.30, BRICK, "SNEWT")
    gbox(ent, u0 - 0.03, u1 + 0.03, VN + OFF, 173.58, 7.30, 7.36, LIME, "SNEWTD")
print("HENRY stoop grade", round(gz(-252.6, 173.8), 2), "sill", HN_DOOR)
gbox(ent, -253.95, -251.25, VN + OFF, 173.10, 9.55, 9.75, WHITE)                                # hood
for u in (-253.80, -251.40):
    gbox(ent_d, u - 0.05, u + 0.05, VN + OFF, VN + 0.55, 9.15, 9.55, WHITE, "SNEWD")            # hood brackets
# E side door: a single concrete step
gbox(ent, WALL[1], WALL[1] + 0.95, 165.95, 167.15, Z_BASE + 0.2, E_DOOR, CONC, "SNET")
print("E stoop grade", round(gz(WALL[1] + 1.2, 166.55), 2), "sill", E_DOOR)
# NE corner door (review defect 1): concrete landing at the sill along the E wall, then 4 steps running N to the Henry
# sidewalk (grade 6.65 at v 172.0 falling to 6.58 at v 173.15), black steel handrails both sides (cm_collide 0)
NU0, NU1 = WALL[1] + OFF, WALL[1] + 1.30                    # u -235.85 .. -234.65
gbox(ent, NU0, NU1, 170.55, 171.95, Z_BASE + 0.2, NE_DOOR, CONC, "SNEWT")
NSTEPS = [(171.95 + 0.30 * k, 171.95 + 0.30 * (k + 1), NE_DOOR - 0.14 * (k + 1)) for k in range(4)]
for v0, v1, zt in NSTEPS:
    gbox(ent, NU0, NU1, v0, v1, Z_BASE + 0.2, zt, CONC, "NEWT")
VF = NSTEPS[-1][1]
print("NE stoop grade", round(gz(NU0 + 0.6, VF + 0.15), 2), "last tread", round(NSTEPS[-1][2], 2), "sill", NE_DOOR)
for u, va in ((NU1 - 0.05, 170.60), (NU0 + 0.05, 172.15)):
    pts = [(va, NE_DOOR + 0.90)] if va < 171.9 else []
    pts += [(max(va, 171.95), NE_DOOR + 0.90 if va < 171.9 else NE_DOOR - 0.14 + 0.90), (VF - 0.05, NSTEPS[-1][2] + 0.90)]
    for (v0, z0), (v1, z1) in zip(pts, pts[1:]):
        bar(rl, (u, v0, z0), (u, v1, z1), 0.022, STEEL)
    for v, z in pts:
        zt = NE_DOOR if v <= 171.95 else max(st[2] for st in NSTEPS if st[0] - 1e-6 <= v <= st[1] + 1e-6)
        bar(rl, (u, v, zt), (u, v, z + 0.02), 0.02, STEEL)
bar(rl, (NU0 + 0.02, 170.60, NE_DOOR + 0.90), (NU1 - 0.05, 170.60, NE_DOOR + 0.90), 0.022, STEEL)   # landing S rail
bar(rl, (NU0 + 0.02, 170.60, NE_DOOR), (NU0 + 0.02, 170.60, NE_DOOR + 0.92), 0.02, STEEL)

# ================================================================== FIRE ESCAPE (black steel, 2nd floor, entrance bay)
FU0, FU1, FV0, FV1, FZ = -255.40, -249.80, VN + OFF, 173.00, 11.70
gbox(rl, FU0, FU1, FV0, FV1, FZ - 0.08, FZ, STEEL)
RT = FZ + 1.00
for (u0, v0), (u1, v1) in (((FU0, FV0), (FU0, FV1)), ((FU0, FV1), (FU1, FV1)), ((FU1, FV1), (FU1, FV0))):
    bar(rl, (u0, v0, RT), (u1, v1, RT), 0.02, STEEL)
    bar(rl, (u0, v0, FZ + 0.10), (u1, v1, FZ + 0.10), 0.012, STEEL)
    n = max(2, int(math.hypot(u1 - u0, v1 - v0) / 0.14))
    for k in range(n + 1):
        t = k / n
        u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
        gbox(rl, u - 0.008, u + 0.008, v - 0.008, v + 0.008, FZ, RT, STEEL, "SNEW")
for k in range(6):                                                     # 6 diagonal brackets to the wall (SV)
    u = FU0 + 0.15 + (FU1 - FU0 - 0.30) * k / 5
    bar(rl, (u, FV0, FZ - 0.75), (u, FV1 - 0.05, FZ - 0.08), 0.025, STEEL)

# ================================================================== ROOFS: copings, chimney cap
gbox(rf, CB[0] - 0.05, CB[1], CB[2] - 0.05, CB[2] + 0.35, 17.60, 17.68, LIME)                   # S parapet coping
for (u0, u1, v0, v1, zt) in MS["PAR_E"]:                                                        # stepped E parapet
    gbox(rf, u0 - 0.04, u1 + 0.04, v0, v1, zt, zt + 0.06, LIME)
gbox(rf, -256.95, -256.00, 171.05, 172.20, 18.42, 18.58, BRICK)                                 # chimney corbel cap

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0),
                         (rl, "F_FireEscape_detail", "RAIL_DETAIL", 0)):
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
