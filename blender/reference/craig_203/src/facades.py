# 203 S. Craig St. (CMU; OSM way/172658859): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_203.blend \
#       --python blender/reference/craig_203/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_203_MASSING; no verify / save), 2. rebuilds every other child collection of
# CRAIG_203 (FACADE_W / N / S / E, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. stats, lidar check, save.
# Every detailed wall gets a skin OFF proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Helpers (MB, Wall, skin, gbox, gprism,
# bar, tube, box_uvs) are the ones in craig_205/src/facades.py (the twin next door), copied so each lane stays
# self-contained.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facade notes" and "Facades"):
#   Street View Sep 2026, pano 5UmyRvj9aM2WVCXVyCvElA (in front of 201 S Craig), headings 60-85: the street front
#     head-on and the N wall in the ~1 m gap to 201. Pano B6uiMNLp1wo66XhBBuBy5g (in front of 200 S Craig), heading
#     50: the street front from the SW with the stoop.
#   Street (W) wall: yellow-painted brick over a dark charcoal base course; raised first floor (~7.6). Ground floor:
#     the entrance in the S bay (v 154.3-155.8; a glass door with "203" on it, dark frame, sidelight and transom,
#     a charcoal lintel cap with a small light; a concrete stoop of 4-5 steps with black handrails both sides) and one
#     wide single-pane window in the N half (centre v ~158.5, 1.9 m; a charcoal hood cap and sill). Second floor: three
#     white 1-over-1 double-hung sashes (centres v ~155.0 / 157.4 / 159.8) with charcoal hood caps and sills. A
#     charcoal cornice band at the eave with paired brackets under the front gable's returns.
#   Front gable (v 156.25-161.22): yellow clapboard, charcoal rake boards and short eave returns, one small
#     single-sash attic window (dark frame) under the apex (v 158.85).
#   N wall in the gap: plain dark red brick at the front; chimney C1 a narrow brick stack above the eave.
#   S wall (hidden by 205, a 1.35 m slot), rear wall and rear gable (not visible from the street) are ASSUMED and
#     marked below: windows in the same bays as craig_205's N / E walls (the twins), a back door on a concrete stoop.
# Frames: G = building grid (massing.py): u east (away from the street), v north, TH = +4.957 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_203", "CRAIG_203"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
DEM = MS["dem"]
Z_BASE = MS["Z_BASE"]
WU0, WU1, WV0, WV1 = MS["WALL"]                     # -260.70 / -246.15 / 153.70 / 161.05
Z_SOFFIT, Z_EAVE = MS["Z_SOFFIT"], MS["Z_EAVE"]     # 14.62 / 14.90
EAVE_S_V, EAVE_N_V = MS["EAVE_S_V"], MS["EAVE_N_V"]
EAVE_W_U, EAVE_E_U = MS["EAVE_W_U"], MS["EAVE_E_U"]
RIDGE_V, RIDGE_Z = MS["RIDGE_V"], MS["RIDGE_Z"]
RIDGE_W_U, RIDGE_E_U = MS["RIDGE_W_U"], MS["RIDGE_E_U"]
GUTTER_S_V, GUTTER_N_V = MS["GUTTER_S_V"], MS["GUTTER_N_V"]
FG_RIDGE_V, FG_RIDGE_Z = MS["FG_RIDGE_V"], MS["FG_RIDGE_Z"]
FG_EAVE_S_V, FG_EDGE_S_V, FG_RAKE_U = MS["FG_EAVE_S_V"], MS["FG_EDGE_S_V"], MS["FG_RAKE_U"]
RG_RIDGE_V, RG_RIDGE_Z = MS["RG_RIDGE_V"], MS["RG_RIDGE_Z"]
RG_EAVE_S_V, RG_EAVE_N_V, RG_RAKE_U = MS["RG_EAVE_S_V"], MS["RG_EAVE_N_V"], MS["RG_RAKE_U"]
CROSS, CHIMNEYS = MS["CROSS"], MS["CHIMNEYS"]
SLOPE_S = (RIDGE_Z - Z_EAVE) / (RIDGE_V - EAVE_S_V)
SLOPE_N = (RIDGE_Z - Z_EAVE) / (EAVE_N_V - RIDGE_V)

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
FF = 7.60                       # raised first floor = door sill (Street View: ~1 m over the sidewalk, 4-5 steps)
Z_PLINTH = 7.45                 # top of the charcoal base course (SV: just under the door sill)
Z_CORN = 14.25                  # charcoal cornice band 14.25 .. soffit 14.62
GR = (8.25, 10.40)              # first-floor window sill / head (SV: same hood line as the door)
UP = (11.50, 13.45)             # second-floor sashes
DOOR_V = (154.30, 155.80)       # entrance opening (Street View: the S bay)
DOOR_HEAD = 10.40

BRICK, PBRICK, SIDING, SHINGLE = "MAT_BrickRed", "MAT_PaintedBrickYellow", "MAT_SidingYellow", "MAT_RoofShingleBrown"
DARK = "MAT_TrimCharcoal"
GLASS, WHITE, CONC = "MAT_Glass", "MAT_TrimWhite", "MAT_Concrete"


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # shared glazing value (= craig_205)
mat(WHITE, (0.86, 0.85, 0.81), 0.8)                       # shared: white sash frames
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # shared: stoop, back step
assert all(n in bpy.data.materials for n in (BRICK, PBRICK, SIDING, SHINGLE, DARK))     # massing.py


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
    """1-over-1 double-hung: frame and meeting rail"""
    grid_frame(W, a, b, za, zh, 1, 2, m, fw=0.07, d0=d0, d=0.05)


def hood(W, a, b, zh, m=DARK):
    """flat lintel cap with a small projecting cornice (Street View: charcoal hood caps over every street opening)"""
    W.mb.box(a - 0.10, b + 0.10, 0.0, OFF + 0.05, zh, zh + 0.20, m, "FTDLR")
    W.mb.box(a - 0.15, b + 0.15, 0.0, OFF + 0.11, zh + 0.20, zh + 0.27, m, "FTDLR")


def sill(W, a, b, za, m=DARK):
    W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.07, za - 0.08, za, m, "FTDLR")


def street_window(W, sc, width, za, zh, cols=1, rows=2):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    grid_frame(W, a, b, za, zh, cols, rows, WHITE, fw=0.07, d=0.05)
    # charcoal casings up both jambs, hood cap to sill, 0.02 proud of the skin (SV; review defect 2), non-colliding
    for c0, c1 in ((a - 0.08, a), (b, b + 0.08)):
        W.db.box(c0, c1, OFF, OFF + 0.02, za, zh, DARK, "FLR")
    hood(W, a, b, zh)
    sill(W, a, b, za)


def house_window(W, sc, width, za, zh):
    """ASSUMED side / rear window: white 1-over-1 sash in a punched opening, stone sill and lintel (as craig_205)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash11(W, a, b, za, zh)
    W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.06, za - 0.09, za, CONC, "FTDLR")
    W.mb.box(a - 0.10, b + 0.10, 0.0, OFF + 0.03, zh, zh + 0.22, CONC, "FTDLR")


def attic_window(W, sc, width, za, zh, w_glass=0.01, w_out=0.04, m=DARK):
    """single-sash attic window in a gable face, dark frame and casing (Street View: front gable)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, w_glass, 1, GLASS)
    grid_frame(W, a, b, za, zh, 1, 1, m, fw=0.06, d0=w_glass, d=0.04)
    W.db.box(a - 0.09, a, w_out, w_out + 0.025, za, zh + 0.09, m, "FTLR")
    W.db.box(b, b + 0.09, w_out, w_out + 0.025, za, zh + 0.09, m, "FTLR")
    W.db.box(a - 0.12, b + 0.12, w_out, w_out + 0.05, zh + 0.09, zh + 0.19, m, "FTDLR")
    W.db.box(a - 0.08, b + 0.08, w_glass, w_out + 0.06, za - 0.07, za, m, "FTDLR")


def rake(W, s0, z0, s1, z1, w, m=DARK, depth=0.22):
    """rake board under a gable's roof line, from (s0, z0) to (s1, z1) at w"""
    W.db.face([(s0, w, z0 - depth), (s1, w, z1 - depth), (s1, w, z1), (s0, w, z0)], (0, 1, 0), m)
    W.db.face([(s0, w - 0.03, z0 - depth), (s1, w - 0.03, z1 - depth), (s1, w, z1 - depth), (s0, w, z0 - depth)],
              (0, 0, -1), m)


def downspout(W, sc, z0, z1, m=DARK):
    W.db.box(sc - 0.04, sc + 0.04, OFF + 0.02, OFF + 0.10, z0, z1, m, "FTLR")


def bracket(W, sc, w0, w1, z0, z1, m=DARK, t=0.08):
    """scroll-less eave bracket: profile in (w, z) extruded t along s; tapers from w1 at the top to w0 at the foot"""
    prof = [(w0, z0), (w0, z1), (w1, z1), (w1, z1 - 0.16), (w0 + 0.05, z0)]
    a, b = sc - t / 2, sc + t / 2
    W.db.face([(a, w, z) for w, z in prof], (-1, 0, 0), m)
    W.db.face([(b, w, z) for w, z in prof], (1, 0, 0), m)
    n = len(prof)
    for i in range(1, n):                                   # edge 0 (the back, against the wall) is left open
        (wa, za), (wb, zb) = prof[i], prof[(i + 1) % n]
        W.db.face([(a, wa, za), (b, wa, za), (b, wb, zb), (a, wb, zb)], (0, -(zb - za), (wb - wa)), m)


def lerp(p, q, x):
    return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])


def clapboard(W, s0, s1, z0, roof, w, top_gap=0.25, step=0.20, m=SIDING):
    """lap lines on a gable face: a thin board edge every `step` m, clipped under roof(s) - top_gap and broken
    round the wall's holes (window + casing)"""
    z = z0 + step
    while True:
        lo, hi = None, None
        k = 0
        N = 200
        for i in range(N + 1):
            s = s0 + (s1 - s0) * i / N
            if roof(s) - top_gap > z + 0.025:
                lo = s if lo is None else lo
                hi = s
        if lo is None or hi - lo < 0.15:
            break
        segs = [(lo, hi)]
        for h in W.holes:
            a, b, za, zb = h[:4]
            if za - 0.10 < z + 0.025 and zb + 0.22 > z:
                segs = [p for s_, e_ in segs for p in ((s_, min(e_, a - 0.13)), (max(s_, b + 0.13), e_))
                        if p[1] - p[0] > 0.05]
        for a, b in segs:
            W.db.box(a, b, w, w + 0.015, z, z + 0.025, m, "FD")
        z += step


# ================================================================== STREET (W) wall: yellow-painted brick
def facade_w():
    w = Wall("W_Main", (WU0, WV1), (WU0, WV0))                 # s = WV1 - v, outward -u (S. Craig St)
    L = w.L                                                    # 7.35
    S = lambda v: WV1 - v
    # ground floor, N half: one wide single pane (blind down), charcoal hood and sill (SV: centre v ~158.5, 1.9 m)
    street_window(w, S(158.50), 1.90, *GR, cols=1, rows=1)
    gb = S(158.50) + 0.95
    w.db.box(gb + 0.02, gb + 0.14, OFF + 0.05, OFF + 0.17, GR[1] + 0.27, GR[1] + 0.40, DARK, "FTDLR")  # small light
    # second floor: three white 1-over-1 sashes, centres v 159.8 / 157.4 / 155.0
    for v in (159.80, 157.40, 155.00):
        street_window(w, S(v), 0.86, *UP)
    # entrance (S bay): sidelight (N) | glass door (S) under a transom, dark frames, stepped sill at FF
    e0, e1 = S(DOOR_V[1]), S(DOOR_V[0])                         # 5.25 .. 6.75
    w.holes.append((e0, e1, FF, DOOR_HEAD, True))
    w.mb.rect_w(e0, e1, FF, DOOR_HEAD, GW, 1, GLASS)
    d0, d1 = GW, GW + 0.06
    zt = DOOR_HEAD - 0.45                                       # transom bar
    sl1 = S(155.38)                                             # sidelight s e0 .. sl1, door leaf sl1+0.08 .. e1
    dl0 = sl1 + 0.08
    for a, b, za, zb in ((e0, e0 + 0.08, FF, DOOR_HEAD), (e1 - 0.08, e1, FF, DOOR_HEAD),
                         (e0, e1, DOOR_HEAD - 0.08, DOOR_HEAD), (e0, e1, zt - 0.05, zt + 0.05),
                         (sl1, dl0, FF, zt - 0.05)):                    # frame, transom bar, mullion
        w.db.box(a, b, d0, d1, za, zb, WHITE, "FTDLR")                 # light frame (SV; review defect 3)
    w.db.box(e0 + 0.08, sl1, d0, d1, FF, FF + 0.45, DARK, "FTDLR")     # sidelight kick panel stays charcoal
    for a, b, za, zb in ((dl0, dl0 + 0.10, FF, zt - 0.05), (e1 - 0.18, e1 - 0.08, FF, zt - 0.05),
                         (dl0, e1 - 0.08, FF, FF + 0.28), (dl0, e1 - 0.08, zt - 0.17, zt - 0.05)):  # door stiles/rails
        w.db.box(a, b, d1, d1 + 0.03, za, zb, WHITE, "FTDLR")
    w.db.box(dl0 + 0.12, dl0 + 0.15, d1 + 0.03, d1 + 0.08, FF + 0.85, FF + 1.25, DARK, "FTDLR")      # pull handle
    dc = (dl0 + e1 - 0.08) / 2
    sign(w, "SIGN_1", "203", dc - 0.20, dc + 0.20, d0 + 0.002, d0 + 0.012, FF + 1.55, FF + 1.80, GLASS)
    hood(w, e0, e1, DOOR_HEAD)
    w.db.box(e1 + 0.18, e1 + 0.30, OFF, OFF + 0.14, DOOR_HEAD + 0.08, DOOR_HEAD + 0.24, DARK, "FTDLR")  # camera
    # charcoal base course, painted brick to the cornice band, cornice band at the eave line
    skin(w, -OFF, L + OFF, Z_BASE, Z_PLINTH, DARK, w_out=OFF + 0.03)
    w.mb.rect_z(-OFF, L + OFF, OFF, OFF + 0.03, Z_PLINTH, 1, DARK)
    w.mb.rect_s(-OFF, OFF, OFF + 0.03, Z_BASE, Z_PLINTH, -1, DARK)
    w.mb.rect_s(L + OFF, OFF, OFF + 0.03, Z_BASE, Z_PLINTH, 1, DARK)
    skin(w, -OFF, L + OFF, Z_PLINTH, Z_CORN, PBRICK)
    w.mb.box(-OFF - 0.04, L + OFF + 0.04, 0.0, OFF + 0.08, Z_CORN, Z_SOFFIT, DARK, "FTDLR")
    w.mb.box(-OFF - 0.06, L + OFF + 0.06, 0.0, OFF + 0.11, Z_CORN - 0.06, Z_CORN, DARK, "FTDLR")   # bed moulding
    # paired brackets under the front gable's eave returns (gable v 156.25 .. 161.22 = s -0.17 .. 4.80)
    for sc in (0.10, 0.34, 4.32, 4.56):
        bracket(w, sc, OFF, 0.30, 13.95, Z_SOFFIT)
    emit(w, "W")


# ================================================================== FRONT GABLE face: yellow clapboard, charcoal trim
def facade_front_gable():
    wo = 0.04
    w = Wall("W_Gable", (FG_RAKE_U, EAVE_N_V), (FG_RAKE_U, FG_EDGE_S_V))   # s = EAVE_N_V - v, outward -u
    L = w.L                                                                # 4.97
    pr = EAVE_N_V - FG_RIDGE_V                                             # apex s 2.37
    ps = EAVE_N_V - FG_EAVE_S_V                                            # S foot s 4.77
    pN, pR, pS = (0.0, Z_EAVE), (pr, FG_RIDGE_Z), (ps, Z_EAVE)

    def roof(s):
        return lerp(pN, pR, s) if s <= pr else (lerp(pR, pS, s) if s <= ps else Z_EAVE)

    attic_window(w, pr, 0.90, 14.98, 15.85, w_out=wo)          # SV: ~0.9 x 0.85, just over the frieze
    skin(w, 0.0, L, Z_SOFFIT, lambda s: max(Z_SOFFIT, roof(s) - 0.22), SIDING, breaks=[pr, ps], w_out=wo, w_in=0.01)
    clapboard(w, 0.0, L, Z_SOFFIT + 0.22, roof, wo)
    rake(w, 0.0, Z_EAVE, pr, FG_RIDGE_Z, wo + 0.03)
    rake(w, pr, FG_RIDGE_Z, ps, Z_EAVE, wo + 0.03)
    w.db.box(-0.02, L + 0.02, 0.0, wo + 0.04, Z_SOFFIT, Z_SOFFIT + 0.22, DARK, "FTDLR")      # frieze board
    # short eave returns at both feet of the rakes (Street View: bracketed returns)
    w.mb.box(-0.06, 0.50, 0.0, wo + 0.14, Z_SOFFIT + 0.22, Z_EAVE + 0.06, DARK, "FTDLR")
    w.mb.box(ps - 0.40, L + 0.06, 0.0, wo + 0.14, Z_SOFFIT + 0.22, Z_EAVE + 0.06, DARK, "FTDLR")
    emit(w, "W")


# ================================================================== N wall (gap to 201): dark red brick
def facade_n():
    w = Wall("N_Main", (WU1, WV1), (WU0, WV1))                 # s = WU1 - u, outward +v
    L = w.L
    S = lambda u: WU1 - u
    # Street View: the front part of the wall is plain brick. ASSUMED: two bays flanking the C2 chimney breast.
    for u in (-255.00, -250.60):
        house_window(w, S(u), 0.86, *GR)
        house_window(w, S(u), 0.86, *UP)
    skin(w, -OFF, L + OFF - 0.02, Z_BASE, Z_SOFFIT, BRICK)
    downspout(w, 0.12, w.ground(0.12) - 0.05, Z_SOFFIT)
    emit(w, "N")


# ================================================================== S wall (1.35 m slot to 205; never seen): ASSUMED
def facade_s():
    w = Wall("S_Main", (WU0, WV0), (WU1, WV0))                 # s = u - WU0, outward -v
    L = w.L
    S = lambda u: u - WU0
    for u in (-252.75, -248.40):                                # the bays of craig_205's N wall (ASSUMED)
        house_window(w, S(u), 0.86, *GR)
        house_window(w, S(u), 0.86, *UP)
    house_window(w, S(-257.20), 0.70, 11.10, 12.60)              # stair-landing window over the entrance hall
    skin(w, -OFF, L + OFF - 0.02, Z_BASE, Z_SOFFIT, BRICK)
    downspout(w, 0.30, w.ground(0.30) - 0.05, Z_SOFFIT)
    emit(w, "S")


# ================================================================== REAR (E) wall: ASSUMED (not visible from the street)
def facade_e():
    w = Wall("E_Main", (WU1, WV0), (WU1, WV1))                 # s = v - WV0, outward +u
    L = w.L
    S = lambda v: v - WV0
    for v in (155.00, 159.60):
        house_window(w, S(v), 0.86, *GR)
    for v in (155.00, 157.30, 159.60):
        house_window(w, S(v), 0.86, *UP)
    sd = S(157.30)                                              # back door on a concrete stoop
    a, b = sd - 0.45, sd + 0.45
    w.holes.append((a, b, FF, FF + 2.10, True))
    w.mb.rect_w(a, b, FF, FF + 2.10, GW, 1, WHITE)
    w.db.box(a + 0.15, b - 0.15, GW, GW + 0.01, FF + 1.20, FF + 1.95, GLASS, "F")
    w.mb.box(a - 0.10, b + 0.10, 0.0, OFF + 0.03, FF + 2.10, FF + 2.30, CONC, "FTDLR")
    skin(w, -OFF, L + OFF, Z_BASE, Z_SOFFIT, BRICK)
    for sc in (0.12, L - 0.12):
        downspout(w, sc, w.ground(sc) - 0.05, Z_SOFFIT)
    emit(w, "E")


# ================================================================== REAR GABLE face (ASSUMED: siding like the front)
def facade_rear_gable():
    wo = 0.04
    s0v = EAVE_S_V + 0.03                                       # massing cap: v 154.45 .. RG_EAVE_N_V
    w = Wall("E_Gable", (RG_RAKE_U, s0v), (RG_RAKE_U, RG_EAVE_N_V))   # s = v - 154.45, outward +u
    L = w.L
    pS, pR, pN = (RG_EAVE_S_V - s0v, Z_EAVE), (RG_RIDGE_V - s0v, RG_RIDGE_Z), (L, Z_EAVE)

    def roof(s):
        return Z_EAVE if s <= pS[0] else (lerp(pS, pR, s) if s <= pR[0] else lerp(pR, pN, s))

    attic_window(w, pR[0], 0.90, 14.98, 15.85, w_out=wo)       # ASSUMED, as the front
    skin(w, 0.0, L, Z_SOFFIT, lambda s: max(Z_SOFFIT, roof(s) - 0.22), SIDING, breaks=[pS[0], pR[0]], w_out=wo,
         w_in=0.01)
    clapboard(w, 0.0, L, Z_SOFFIT + 0.22, roof, wo)
    rake(w, pS[0], Z_EAVE, pR[0], RG_RIDGE_Z, wo + 0.03)
    rake(w, pR[0], RG_RIDGE_Z, L, Z_EAVE, wo + 0.03)
    w.db.box(-0.02, L + 0.02, 0.0, wo + 0.04, Z_SOFFIT, Z_SOFFIT + 0.22, DARK, "FTDLR")
    emit(w, "E")


# ================================================================== CROSS GABLE faces
def facade_cross_gables():
    for name, xu, xz, xsl, xv0, xv1 in CROSS:
        half = (xz - Z_EAVE) / xsl
        wo = 0.04
        if name.endswith("_N"):                                 # N gable end over the gap to 201, outward +v
            w = Wall("N_XGable", (xu + half, xv1), (xu - half, xv1))
            L = w.L
            pa, pr, pb = (0.0, Z_EAVE), (L / 2, xz), (L, Z_EAVE)
            roof = lambda s, pa=pa, pr=pr, pb=pb: lerp(pa, pr, s) if s <= pr[0] else lerp(pr, pb, s)
            # siding with charcoal trim like the front gable; no window (it faces 201's wall 0.4 m away)
            skin(w, 0.0, L, Z_SOFFIT, lambda s: max(Z_SOFFIT, roof(s) - 0.22), SIDING, breaks=[L / 2], w_out=wo,
                 w_in=0.01)
            clapboard(w, 0.0, L, Z_SOFFIT + 0.22, roof, wo)
            rake(w, 0.0, Z_EAVE, L / 2, xz, wo + 0.03)
            rake(w, L / 2, xz, L, Z_EAVE, wo + 0.03)
            w.db.box(-0.02, L + 0.02, 0.0, wo + 0.04, Z_SOFFIT, Z_SOFFIT + 0.22, DARK, "FTDLR")
            emit(w, "N")
        # S1 / S2: no skins. Their end caps (the seam with craig_205 at v 152.84 and the valley at v 153.80) are
        # MAT_RoofShingleBrown in the massing itself (export fix, review defects 1 / 4 / 5).


facade_w()
facade_front_gable()
facade_n()
facade_s()
facade_e()
facade_rear_gable()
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



ent, ent_d, nb, rf, rd = MB(), MB(), MB(), MB(), MB()   # entry, entry detail, N chimney breast, roofs, roof detail

# ================================================================== ENTRY: concrete stoop with black handrails
U_DOOR = WU0 - GW                                          # door plane, u -260.73
U_LAND = WU0 - 1.00                                        # landing front edge, u -261.70
SV0, SV1 = DOOR_V[0] - 0.25, DOOR_V[1] + 0.25              # stoop width v 154.05 .. 156.05
NST, TREAD = 5, 0.28                                       # 5 steps + the landing (Street View: 4-5 steps)
g_st = gz(U_LAND - TREAD * NST - 0.10, (SV0 + SV1) / 2)    # grade at the foot (review defect 7: was sampled mid-flight)
RISE = (FF - g_st) / (NST + 1)
gbox(ent, U_LAND, U_DOOR, SV0, SV1, g_st - 0.25, FF, CONC, "SNWT")
for k in range(1, NST + 1):
    gbox(ent, U_LAND - TREAD * k, U_LAND - TREAD * (k - 1), SV0, SV1, g_st - 0.25, FF - RISE * k, CONC, "SNWT")
U_FOOT = U_LAND - TREAD * NST
print("STOOP grade", round(g_st, 2), "rise", round(RISE, 3), "foot u", round(U_FOOT, 2))
# handrails on both sides: posts at the wall, the landing edge and the foot; a top rail and a mid rail
for v in (SV0 + 0.05, SV1 - 0.05):
    pts = [(WU0 - OFF - 0.05, FF), (U_LAND + 0.03, FF), (U_FOOT + 0.10, g_st + RISE)]
    for u, z in pts:
        gbox(ent_d, u - 0.022, u + 0.022, v - 0.022, v + 0.022, z, z + 0.92, DARK, "SNEWT")
    for h in (0.90, 0.45):
        for (ua, za), (ub, zb) in zip(pts, pts[1:]):
            bar(ent_d, (ua, v, za + h), (ub, v, zb + h), 0.018, DARK)

# rear stoop (ASSUMED) under the back door
g_r = gz(WU1 + 1.2, 157.30)
for k, (u0, u1) in enumerate(((WU1 + OFF, WU1 + 1.20), (WU1 + 1.20, WU1 + 1.50), (WU1 + 1.50, WU1 + 1.80))):
    ztop = FF - 0.03 - k * (FF - 0.03 - g_r) / 3
    gbox(ent, u0, u1, 156.60, 158.00, g_r - 0.25, ztop, CONC, "SNEWT")
print("REAR stoop grade", round(g_r, 2))

# ================================================================== chimney C2 breast on the N wall (ASSUMED)
# The lidar stack (u -253.40..-252.35) reaches v 161.55, 0.5 m past the measured N wall (161.05): an exterior
# chimney breast, carried here from the ground to the soffit (not visible from the street).
c2 = [c for c in CHIMNEYS if c[0] == "M_Chimney_2"][0]
g_c2 = gz((c2[1] + c2[2]) / 2, 161.6)
gbox(nb, c2[1], c2[2], WV1 + OFF - 0.02, c2[4], g_c2 - 0.25, Z_SOFFIT, BRICK, "NEWT")
gbox(nb, c2[1] - 0.06, c2[2] + 0.06, WV1 + OFF - 0.02, c2[4] + 0.06, g_c2 - 0.25, 7.40, BRICK, "NEWT")   # footing
gbox(nb, c2[1] - 0.06, c2[2] + 0.06, WV1 + OFF - 0.02, c2[4] + 0.06, 7.40, 7.55, CONC, "NEWT")           # wash

# ================================================================== ROOFS
# ridge caps (asphalt shingle) along the gable and cross-gable ridges; none on the main ridge (the massing ridge
# 18.80 already sits on the highest raw returns 18.66-18.74)
fg_end = EAVE_W_U + (FG_RIDGE_Z - Z_EAVE) / (RIDGE_Z - Z_EAVE) * (RIDGE_W_U - EAVE_W_U)   # front gable meets W hip
rg_end = EAVE_E_U + (RG_RIDGE_Z - Z_EAVE) / (RIDGE_Z - Z_EAVE) * (RIDGE_E_U - EAVE_E_U)   # rear gable meets E hip
gbox(rf, FG_RAKE_U, fg_end, FG_RIDGE_V - 0.08, FG_RIDGE_V + 0.08, FG_RIDGE_Z - 0.10, FG_RIDGE_Z + 0.02, SHINGLE,
     "SNEWT")
gbox(rf, rg_end, RG_RAKE_U, RG_RIDGE_V - 0.08, RG_RIDGE_V + 0.08, RG_RIDGE_Z - 0.10, RG_RIDGE_Z + 0.02, SHINGLE,
     "SNEWT")
for name, xu, xz, xsl, xv0, xv1 in CROSS:
    if name.endswith("_N"):
        va, vb = RIDGE_V + (RIDGE_Z - xz) / SLOPE_N, xv1
    elif name.endswith("_S2"):
        va, vb = xv0, RIDGE_V - (RIDGE_Z - xz) / SLOPE_S
    else:
        va, vb = xv0, xv1
    gbox(rf, xu - 0.08, xu + 0.08, va, vb, xz - 0.10, xz + 0.02, SHINGLE, "SNEWT")
print("RIDGE ends: front gable u", round(fg_end, 2), "rear gable u", round(rg_end, 2))
# chimneys: a corbelled brick band near the top and a concrete cap
for name, cu0, cu1, cv0, cv1, ctop in CHIMNEYS:
    gbox(rf, cu0 - 0.05, cu1 + 0.05, cv0 - 0.05, cv1 + 0.05, ctop - 0.42, ctop - 0.26, BRICK, "SNEWTD")
    gbox(rf, cu0 - 0.04, cu1 + 0.04, cv0 - 0.04, cv1 + 0.04, ctop - 0.08, ctop + 0.02, CONC, "SNEWTD")

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (nb, "F_ChimneyBreast_N", "FACADE_N", 1),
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
