# Resnik House (5125 Margaret Morrison St, OSM way/27591352) facades + roofs for CMU Sim. Re-runnable:
#   blender -b blender/resnik_house.blend --python blender/reference/resnik_house/src/facades.py
# 1. re-execs massing.py (rebuilds RESNIK_HOUSE_MASSING; no verify / save), 2. rebuilds every other child collection of
# RESNIK_HOUSE (facades, roofs, detail), 3. box UVs, 4. lidar check, save. RESNIK_HOUSE_MASSING is never edited here:
# every facade is a brick skin 0.15 m proud of its massing wall with real recessed openings (glass 0.04 m proud of the
# massing face, i.e. 0.11 m reveals), so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Imagery (reference only, nothing saved; NOTES.md "Facades"):
#   Street View Jun 2013, south walk pano at (u 508.7, v -151.6) looking N: tall ground-floor French windows (white
#     frames, 2 leaves + transom) in cast-stone surrounds over a light base course; cast-stone string course; punched
#     white-framed windows with stone sills / lintels on floors 2-4; a cornice band under the top floor.
#   Street View Nov 2017, SE plaza pano (octagon SE face) and the round-tower pano (u 537, v -156): octagon faces with tall
#     white-gridded glazed bays over the string course, thin stone floor bands on the brick piers, a white double door
#     + transom on the SE face (De Fer Coffee), narrow French windows on the other faces. Round tower = cafe entrance:
#     glazed drum (white grid) on columns over recessed double doors, a grey curved fascia with red script "Cafe" and
#     small "Carnegie Mellon ..." lettering.
#   Google 3D (Dec 2026) obliques from S (h 16), N (h 196), E (h 280), SE (h 330), W (h 75): bar = 9 window bays at
#     ~3.9 m on both long faces (middle bay a triple), ground + 3 floors of punched windows + a top floor of wide 3-lite
#     windows over a cornice band at the 30.45 ledge; the west bay of the south face and the N faces of the west
#     pavilion and the wing carry full-height white-gridded stair curtains; the set-back top storeys over the ledge are
#     VERTICAL walls with paired windows (not mansards); octagon drum faces = 3-lite group + narrow side lights; glazed
#     octagonal lantern with radial white ribs; NE pavilion = one tall storey of French windows under a cross gable.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -15.9 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "resnik_house", "RESNIK_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
Z_LEDGE, Z_BAR = MS["Z_LEDGE"], MS["Z_BAR"]
PW, PW_OUT, WG, WG_OUT, CN, RT, NE = (MS[k] for k in ("PW", "PW_OUT", "WG", "WG_OUT", "CN", "RT", "NE"))
OC_U, OC_V, OC_A, OC_UP, OC_EAVE = (MS[k] for k in ("OC_U", "OC_V", "OC_A", "OC_UP", "OC_EAVE"))
OC_LAN_A, OC_LAN_TOP, OC_LAN_APEX, OC_SLOPE = (MS[k] for k in ("OC_LAN_A", "OC_LAN_TOP", "OC_LAN_APEX", "OC_SLOPE"))
oct_pts, g_ns, g_ew = MS["oct_pts"], MS["g_ns"], MS["g_ew"]
NOTCH_U, NOTCH_V = MS["NOTCH_U"], MS["NOTCH_V"]

# ---- levels (Street View + lidar ledge; 5 floors: tall dining ground floor + 3 floors + top floor) ----
Z_BASE = 17.35                  # top of the light base course = French-window sill
L2, L3, L4 = 21.60, 24.55, 27.50  # floor lines over the string course (21.3-21.6); ledge 30.45 = floor 5
WIN = (0.80, 2.25)              # punched window sill / head above a floor line
FR_HEAD, FR_TR = 20.70, 20.00   # French window head / transom
CUR = (21.75, 29.85)            # stair / octagon glazed curtains
TOPW = (31.00, 32.60)           # bar top-floor 3-lite windows
OFF, G_W = 0.15, 0.04           # brick skin face / glass plane (w, metres outward of the massing wall)
T22 = math.tan(math.radians(22.5))

BRICK, CAST, GLASS, WHITE = "MAT_BuffBrick", "MAT_CastStone", "MAT_Glass", "MAT_WhiteMetal"
METAL, MROOF, MEMB = "MAT_MetalPanel", "MAT_MetalRoof", "MAT_RoofMembrane"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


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


mat(BRICK, (0.80, 0.72, 0.56), 0.85)                      # pale cream-buff brick (Street View; shared campus value)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # base course, string course, bands, sills, lintels, cornices
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)     # dark reflective glazing (shared name)
mat(WHITE, (0.88, 0.88, 0.86), 0.45, 0.3)                 # white window frames, curtain grids, eave fascias, lantern ribs
assert all(n in bpy.data.materials for n in (METAL, MROOF, MEMB))   # from massing.py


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
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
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
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def prism(s, cs, cw, r, z0, z1, m, n=8, caps="T"):
        """vertical n-gon (column) centred at (cs, cw)"""
        P = [(cs + r * math.cos(2 * math.pi * (k + .5) / n), cw + r * math.sin(2 * math.pi * (k + .5) / n)) for k in range(n)]
        for k in range(n):
            a, b = P[k], P[(k + 1) % n]
            mid = ((a[0] + b[0]) / 2 - cs, (a[1] + b[1]) / 2 - cw)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        if "T" in caps:
            s.face([(p[0], p[1], z1) for p in P], (0, 0, 1), m)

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


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above."""

    def __init__(s, name, a, b):
        s.name = name
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def g(s, u, w=1.0):
        return gz(*s.xy(u, w))

    def ground(s, u0=0.0, u1=None, w=1.5, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int((u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))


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
    for mb, cname, suf in ((wall.mb, side if side == "ROOFS" else f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


SIGNS = []


def sign(wall, s0, s1, z0, z1, text, m=METAL, side="S", w0=0.0, t=0.03):
    n = len(SIGNS) + 1
    mb = MB()
    mb.box(s0, s1, w0, w0 + t, z0, z1, m, "FTDLR")
    ob = bpy.data.objects.new(f"SIGN_{n}", mb.mesh(f"SIGN_{n}"))
    ob["text"] = text
    ob["cm_collide"] = 0
    coll(f"FACADE_{side}").objects.link(ob)
    ob.matrix_world = wall.M
    SIGNS.append(ob.name)


# ------------------------------------------------------------------ skin with holes
def skin(mb, s0, s1, z0, z1, holes, m, w_out, w_in):
    """Flat skin face at w_out with rectangular holes (s0,s1,za,zb[,w_in]); each hole gets reveals back to w_in."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            H.append((a, b, za, zb, h[4] if len(h) > 4 else w_in))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb, wi) in H:
        if wi is None:
            continue
        mb.rect_s(a, wi, w_out, za, zb, 1, m)
        mb.rect_s(b, wi, w_out, za, zb, -1, m)
        mb.rect_z(a, b, wi, w_out, zb, -1, m)
        mb.rect_z(a, b, wi, w_out, za, 1, m)


def frame(W, s0, s1, za, zb, cols=1, rows=(), fw=0.07, mw=0.05, d=0.07, wg=G_W):
    """white frame + mullions (cols lites) + transoms at the z values in rows, on the glass plane wg"""
    w0, w1 = wg, wg + d
    W.db.box(s0, s1, w0, w1, zb - fw, zb, WHITE, "FD")
    W.db.box(s0, s1, w0, w1, za, za + fw, WHITE, "FT")
    W.db.box(s0, s0 + fw, w0, w1, za + fw, zb - fw, WHITE, "FR")
    W.db.box(s1 - fw, s1, w0, w1, za + fw, zb - fw, WHITE, "FL")
    for k in range(1, cols):
        x = s0 + (s1 - s0) * k / cols
        W.db.box(x - mw / 2, x + mw / 2, w0, w1, za + fw, zb - fw, WHITE, "FLR")
    for z in rows:
        W.db.box(s0 + fw, s1 - fw, w0, w1, z - mw / 2, z + mw / 2, WHITE, "FTD")


def punched(W, sc, width, za, zb, lites=2, sill=True, lintel=True):
    """punched window centred at sc: recessed glass, white frame, stone sill and lintel"""
    s0, s1 = sc - width / 2, sc + width / 2
    W.holes.append((s0, s1, za, zb))
    W.mb.rect_w(s0, s1, za, zb, G_W, 1, GLASS)
    frame(W, s0, s1, za, zb, lites, (za + 0.62 * (zb - za),) if zb - za > 1.2 else ())
    if sill:
        W.db.box(s0 - 0.08, s1 + 0.08, G_W, OFF + 0.06, za - 0.09, za, CAST, "FTDLR")
    if lintel:
        W.db.box(s0 - 0.12, s1 + 0.12, OFF, OFF + 0.03, zb, zb + 0.20, CAST, "FTDLR")   # starts at OFF (defect 7)


def french(W, sc, width=1.55, za=None, zb=FR_HEAD, zt=FR_TR, door=False):
    """tall ground-floor French window / door pair with a transom, in a cast-stone surround"""
    s0, s1 = sc - width / 2, sc + width / 2
    if za is None:
        za = max(Z_BASE, W.g(sc) + 0.05) if not door else W.g(sc) + 0.02
    W.holes.append((s0, s1, za, zb))
    W.mb.rect_w(s0, s1, za, zb, G_W, 1, GLASS)
    frame(W, s0, s1, za, zb, 2, (zt,), fw=0.08, mw=0.07)
    if door:
        for x in (sc - 0.12, sc + 0.12):                              # push bars
            W.db.box(x - 0.02, x + 0.02, G_W + 0.07, G_W + 0.11, za + 0.95, za + 1.05, METAL, "FTDLR")
    sw = 0.16                                                         # surround
    W.db.box(s0 - sw, s0, OFF - 0.01, OFF + 0.04, za, zb, CAST, "FLR")
    W.db.box(s1, s1 + sw, OFF - 0.01, OFF + 0.04, za, zb, CAST, "FLR")
    W.db.box(s0 - sw - 0.05, s1 + sw + 0.05, OFF, OFF + 0.06, zb, zb + 0.28, CAST, "FTDLR")


def curtain(W, sc, width, za=CUR[0], zb=CUR[1], cols=4, rows=7, ground_door=None):
    """full-height white-gridded glazed bay (stairs / octagon), framed proud of the brick"""
    s0, s1 = sc - width / 2, sc + width / 2
    W.holes.append((s0, s1, za, zb))
    W.mb.rect_w(s0, s1, za, zb, G_W, 1, GLASS)
    frame(W, s0, s1, za, zb, cols, [za + (zb - za) * k / rows for k in range(1, rows)], fw=0.10, mw=0.07, d=0.09)
    fw = 0.20                                                         # white surround proud of the brick
    W.db.box(s0 - fw, s0, OFF - 0.01, OFF + 0.12, za - 0.15, zb + 0.15, WHITE, "FLRT")
    W.db.box(s1, s1 + fw, OFF - 0.01, OFF + 0.12, za - 0.15, zb + 0.15, WHITE, "FLRT")
    W.db.box(s0, s1, OFF - 0.01, OFF + 0.12, zb, zb + 0.15, WHITE, "FTD")
    W.db.box(s0 - fw - 0.06, s1 + fw + 0.06, G_W, OFF + 0.14, za - 0.15, za, CAST, "FTDLR")   # stone sill


def quad_prism(mb, Q, z0, z1, m, caps="TD"):
    """vertical prism over a convex (s, w) polygon Q, from z0 to z1"""
    cs = sum(q[0] for q in Q) / len(Q)
    cw = sum(q[1] for q in Q) / len(Q)
    for k in range(len(Q)):
        a, b = Q[k], Q[(k + 1) % len(Q)]
        nm = ((a[0] + b[0]) / 2 - cs, (a[1] + b[1]) / 2 - cw)
        mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (nm[0], nm[1], 0), m)
    if "T" in caps:
        mb.face([(q[0], q[1], z1) for q in Q], (0, 0, 1), m)
    if "D" in caps:
        mb.face([(q[0], q[1], z0) for q in Q], (0, 0, -1), m)


def seg_bar(mb, a, b, z0, z1, d, m, inset=0.0):
    """thin bar along the (s, w) segment a->b (shortened by inset at each end), d deep on its outward (+w) side"""
    ds, dw = b[0] - a[0], b[1] - a[1]
    L = math.hypot(ds, dw)
    ts, tw = ds / L, dw / L
    ns, nw = -tw, ts
    if nw < 0:
        ns, nw = -ns, -nw
    a2 = (a[0] + ts * inset, a[1] + tw * inset)
    b2 = (b[0] - ts * inset, b[1] - tw * inset)
    quad_prism(mb, [a2, b2, (b2[0] + ns * d, b2[1] + nw * d), (a2[0] + ns * d, a2[1] + nw * d)], z0, z1, m)


def oriel(W, sc, width=3.3, front=2.3, proj=0.55, za=CUR[0], zb=CUR[1], cols=4, rows=7):
    """projecting three-sided glazed bay (octagon, review defect 3): a wide gridded front at OFF+proj, two narrow side
    lights angled back to the hole edges, a white cap and a cast-stone sill / corbel. The hole and its reveals stay."""
    s0, s1 = sc - width / 2, sc + width / 2
    f0, f1 = sc - front / 2, sc + front / 2
    WF = OFF + proj
    W.holes.append((s0, s1, za, zb))
    W.mb.rect_w(s0, s1, za, zb, G_W, 1, GLASS)                       # back (interior) plane
    W.mb.rect_w(f0, f1, za, zb, WF, 1, GLASS)                         # front
    W.mb.face([(s0, OFF, za), (f0, WF, za), (f0, WF, zb), (s0, OFF, zb)], (-proj, f0 - s0, 0), GLASS)
    W.mb.face([(f1, WF, za), (s1, OFF, za), (s1, OFF, zb), (f1, WF, zb)], (proj, s1 - f1, 0), GLASS)
    trs = [za + (zb - za) * k / rows for k in range(1, rows)]
    frame(W, f0, f1, za, zb, cols, trs, fw=0.08, mw=0.06, d=0.07, wg=WF)
    for a, b in (((s0, OFF), (f0, WF)), ((f1, WF), (s1, OFF))):     # side-light transoms (1 column each)
        for z in trs:
            seg_bar(W.db, a, b, z - 0.03, z + 0.03, 0.06, WHITE, inset=0.04)
    fw = 0.20                                                         # white jambs on the brick
    W.db.box(s0 - fw, s0, OFF - 0.01, OFF + 0.12, za - 0.20, zb + 0.20, WHITE, "FLR")
    W.db.box(s1, s1 + fw, OFF - 0.01, OFF + 0.12, za - 0.20, zb + 0.20, WHITE, "FLR")
    e = 0.08
    cap = [(s0 - fw, OFF - 0.01), (s1 + fw, OFF - 0.01), (f1 + e, WF + e + 0.02), (f0 - e, WF + e + 0.02)]
    quad_prism(W.mb, cap, zb, zb + 0.20, WHITE)                      # white cap
    sill = [(s0 - fw - 0.06, OFF - 0.01), (s1 + fw + 0.06, OFF - 0.01), (f1 + e, WF + e), (f0 - e, WF + e)]
    quad_prism(W.mb, sill, za - 0.20, za, CAST)                      # stone sill / corbel


def band(W, z0, z1, proj, ext, m=CAST):
    """horizontal band from -ext to L+ext at (OFF-0.01 .. OFF+proj), interrupted where a hole crosses it"""
    cuts = sorted((h[0], h[1]) for h in W.holes if h[2] < z1 - 1e-3 and h[3] > z0 + 1e-3)
    u = -ext
    for a, b in cuts + [(W.L + ext, W.L + ext)]:
        if a - u > 0.05:
            W.db.box(u, a, OFF - 0.01, OFF + proj, z0, z1, m, "FTDLR")
        u = max(u, b)


def finish(W, side, ztop, z0=None, topt="coping", base=True, string=True, floorbands=False, barband=False,
           prof=None, ext=OFF, octo=False):
    """skin + bands + top trim, then emit. prof: [(s, z)] roof line for gable ends (skin rect up to min z)."""
    if z0 is None:
        z0 = W.ground(w=1.0) - 0.5
    cx = (lambda p: p * T22) if octo else (lambda p: p)               # corner extension for a band of projection p
    zr = ztop if prof is None else min(z for _, z in prof)
    skin(W.mb, -ext, W.L + ext, z0, zr, W.holes, BRICK, OFF, G_W)
    if prof:
        P = [(-ext if i == 0 else (W.L + ext if i == len(prof) - 1 else s), z) for i, (s, z) in enumerate(prof)]
        poly = []
        for p in [(P[0][0], OFF, zr)] + [(s, OFF, z) for s, z in P] + [(P[-1][0], OFF, zr)]:
            if not poly or (abs(p[0] - poly[-1][0]) > 1e-3 or abs(p[2] - poly[-1][2]) > 1e-3):
                poly.append(p)
        if len(poly) >= 3:
            W.mb.face(poly, (0, 1, 0), BRICK)
        for (sa, za), (sb, zb) in zip(P, P[1:]):                      # rake fascia along the roof edge
            if sa == 0 and sb == 0:
                continue
            ea = -0.25 if sa <= 0 else 0.0
            eb = 0.25 if sb >= W.L else 0.0
            q = lambda w, dz: [(sa + ea, w, za + dz), (sb + eb, w, zb + dz)]
            f0, f1 = q(OFF + 0.25, -0.18), q(OFF + 0.25, 0.04)
            W.db.face([f0[0], f0[1], f1[1], f1[0]], (0, 1, 0), WHITE)
            t0 = q(-0.30, 0.04)
            W.db.face([t0[0], t0[1], f1[1], f1[0]], (0, 0, 1), WHITE)
            b0 = q(-0.30, -0.18)
            W.db.face([b0[0], b0[1], f0[1], f0[0]], (0, 0, -1), WHITE)
    if base and z0 < Z_BASE:
        band(W, z0, Z_BASE, 0.04, ext + cx(0.04))
    if string and z0 < 21.30 < zr:
        band(W, 21.30, 21.60, 0.06, ext + cx(0.06))
    if floorbands:
        for z in (24.40, 27.35):
            if z0 < z < zr:
                band(W, z, z + 0.12, 0.03, ext + cx(0.03))
    if barband:
        band(W, 28.10, 28.30, 0.10, ext + cx(0.10))                  # floor-4 sill string course (defect 1)
        band(W, 30.05, 30.45, 0.14, ext + cx(0.14))
    if topt == "coping":
        e = ext + cx(OFF + 0.06)
        W.db.box(-e, W.L + e, -0.30, OFF + 0.06, ztop - 0.14, ztop + 0.08, METAL, "FBTDLR")
    elif topt == "cornice":
        e = ext + cx(OFF + 0.30)
        W.db.box(-e, W.L + e, -0.35, OFF + 0.30, Z_LEDGE - 0.28, Z_LEDGE + 0.07, CAST, "FBTDLR")
        e = ext + cx(OFF + 0.14)
        W.db.box(-e, W.L + e, OFF - 0.01, OFF + 0.14, Z_LEDGE - 0.48, Z_LEDGE - 0.28, CAST, "FTDLR")
    elif topt == "eave":
        e = ext + cx(OFF + 0.42)
        W.db.box(-e, W.L + e, -0.30, OFF + 0.42, ztop - 0.22, ztop + 0.03, WHITE, "FBTDLR")
    emit(W, side)


def floors_punched(W, sc, width=1.15, levels=(L2, L3, L4), lites=2, course4=False):
    """course4: the floor-4 sill string course is the sill, so no separate L4 sill"""
    for L in levels:
        punched(W, sc, width, L + WIN[0], L + WIN[1], lites, sill=not (course4 and L == L4))


def mid_bay(W, sc, levels=(L2, L3, L4), course4=False):
    """bar middle bay (review defect 6): a 2-lite window with a narrow sidelight each side, split by brick piers,
    under one lintel and on one sill"""
    for L in levels:
        za, zb = L + WIN[0], L + WIN[1]
        punched(W, sc, 1.15, za, zb, 2, sill=False, lintel=False)
        for dx in (-0.95, 0.95):
            punched(W, sc + dx, 0.35, za, zb, 1, sill=False, lintel=False)
        if not (course4 and L == L4):
            W.db.box(sc - 1.20, sc + 1.20, G_W, OFF + 0.06, za - 0.09, za, CAST, "FTDLR")
        W.db.box(sc - 1.25, sc + 1.25, OFF, OFF + 0.03, zb, zb + 0.20, CAST, "FTDLR")


def pilaster(W, sc, width, z0, z1, proj=0.05, m=BRICK):
    """flat brick pier / pilaster slightly proud of the skin"""
    W.db.box(sc - width / 2, sc + width / 2, OFF - 0.01, OFF + proj, z0, z1, m, "FTLR")


BAYS = [500.10 + 3.875 * k for k in range(9)]       # bar window axes (u), both long faces (Google 3D S + N)
MID = BAYS[4]                                         # middle bay: triple window

# ================================================================== BAR, south face (v -146.95, outward -v)
w = Wall("BarS_ledge", (489.2, -146.95), (489.9, -146.95))
finish(w, "S", Z_LEDGE, topt="cornice")

w = Wall("BarS", (489.9, -146.95), (533.25, -146.95))   # s = u - 489.9
su = lambda u: u - 489.9
for u in BAYS:
    french(w, su(u))
    if u == MID:
        mid_bay(w, su(u), course4=True)
    else:
        floors_punched(w, su(u), course4=True)
    punched(w, su(u), 2.70, TOPW[0], TOPW[1], 3, lintel=False)
    for dx in (-1.31, 1.31):                             # ground-floor brick piers framing each French window (defect 5)
        pilaster(w, su(u + dx), 0.75, Z_BASE, 21.30)
# floor-4 pilasters midway between the bays and at the bar ends (Street View Nov 2017; review defect 1)
for u in [BAYS[0] - 3.875 / 2] + [b + 3.875 / 2 for b in BAYS[:-1]]:
    pilaster(w, su(u), 0.55, 28.30, 30.05)
for s_ in (0.275, w.L - 0.275):
    pilaster(w, s_, 0.55, 28.30, 30.05)
# west bay: stair curtain over a door, one 3-lite top window (Google 3D S oblique)
curtain(w, su(494.3), 3.6, cols=4, rows=8)
french(w, su(494.3), 1.9, door=True)
punched(w, su(494.3), 2.70, TOPW[0], TOPW[1], 3, lintel=False)
finish(w, "S", Z_BAR, barband=True)

# bar east end above the round tower (u 533.25, v -146.95..-142.8) and the connector's south face above it
w = Wall("BarE_top", (533.25, -146.95), (533.25, -142.8))
punched(w, w.L / 2, 1.0, L4 + WIN[0], L4 + WIN[1], 2, sill=False)
punched(w, w.L / 2, 1.2, TOPW[0], TOPW[1], 2, lintel=False)
finish(w, "E", Z_BAR, z0=RT["top"] - 0.3, base=False, string=False, barband=True)
w = Wall("Conn_S", (533.25, -142.8), (538.5, -142.8))
punched(w, 2.65, 1.0, L4 + WIN[0], L4 + WIN[1], 2, sill=False)
punched(w, 2.65, 1.2, TOPW[0], TOPW[1], 2, lintel=False)
finish(w, "S", Z_BAR, z0=RT["top"] - 0.3, base=False, string=False, barband=True)

# ================================================================== BAR, north face (v -132.6, outward +v)
# Tartan's Pavilion (way/1000419332, roof 20.1-21.8) covers the ground floor from u 496.6 to 532.5: plain brick there.
w = Wall("BarN", (532.3, -132.6), (496.0, -132.6))      # s = 532.3 - u
sn = lambda u: 532.3 - u
# floor-4 sill course as on the S face (and on twin West Wing's N face); pilasters left off: the N face was only seen
# from the air
for u in BAYS:
    if u == MID:
        mid_bay(w, sn(u), course4=True)
    else:
        floors_punched(w, sn(u), course4=True)
    punched(w, sn(u), 2.70, TOPW[0], TOPW[1], 3, lintel=False)
finish(w, "N", Z_BAR, barband=True)

# bar west face above the ledge (u 489.9, v -139.2..-146.95) and the ledge wall below it (u 489.2)
w = Wall("BarW_top", (489.9, -139.2), (489.9, -146.95))
punched(w, 3.9, 1.2, TOPW[0], TOPW[1], 2, lintel=False)
finish(w, "W", Z_BAR, z0=Z_LEDGE - 0.3, base=False, string=False)
w = Wall("BarW_ledge", (489.2, -139.2), (489.2, -146.95))
floors_punched(w, 3.9)
french(w, 3.9, 1.4)
finish(w, "W", Z_LEDGE, topt="cornice", floorbands=True)

# ================================================================== WEST PAVILION (base to the ledge, hip-roofed top storey)
u0, u1, v0, v1 = PW_OUT
w = Wall("PavW_S", (u0, v0), (489.2, v0))
finish(w, "S", Z_LEDGE, topt="cornice", floorbands=True)
w = Wall("PavW_W", (u0, v1), (u0, v0))                  # s = v1 - v (north -> south), faces West Wing
for s in (4.8, 7.8):
    floors_punched(w, s)
french(w, 4.8, 1.8, door=True)
french(w, 7.8)
finish(w, "W", Z_LEDGE, topt="cornice", floorbands=True)
w = Wall("PavW_N", (u1, v1), (u0, v1))                  # s = 496.0 - u
curtain(w, 496.0 - 491.3, 3.6, cols=4, rows=8)
french(w, 496.0 - 491.3, 1.9, door=True)
finish(w, "N", Z_LEDGE, topt="cornice", floorbands=True)
w = Wall("PavW_E", (u1, -132.6), (u1, v1))              # s = v + 132.6 (Tartan's Pavilion over the ground floor)
floors_punched(w, 3.0)
finish(w, "E", Z_LEDGE, topt="cornice", floorbands=True)

a0, a1, b0, b1, EP = PW["u0"], PW["u1"], PW["v0"], PW["v1"], PW["eave"]
UPW = (31.05, 33.05)
w = Wall("PavWU_N", (a1, b1), (a0, b1))                 # s = 495.2 - u
for u in (492.8, 490.0):
    punched(w, a1 - u, 1.2, *UPW, 2, lintel=False)
finish(w, "N", EP, z0=Z_LEDGE - 0.3, topt="eave", base=False, string=False)
w = Wall("PavWU_W", (a0, b1), (a0, b0))                 # s = b1 - v
for v in (-131.4, -135.3):
    punched(w, b1 - v, 1.2, *UPW, 2, lintel=False)
finish(w, "W", EP, z0=Z_LEDGE - 0.3, topt="eave", base=False, string=False)
w = Wall("PavWU_S", (a0, b0), (a1, b0))
finish(w, "S", EP, z0=Z_LEDGE - 0.3, topt="eave", base=False, string=False)
w = Wall("PavWU_E", (a1, b0), (a1, b1))                 # s = v - b0; north part over the base ledge
punched(w, -130.05 - b0, 1.2, *UPW, 2, lintel=False)
finish(w, "E", EP, z0=Z_LEDGE - 0.3, topt="eave", base=False, string=False)

# ================================================================== NORTH WING (base to the ledge, gabled top storey)
u0, u1, v0, v1 = WG_OUT
WCOL = (-121.2, -125.2, -129.2)                         # wing window columns (v)
w = Wall("Wing_W", (u0, v1), (u0, -132.6))              # s = v1 - v; Tartan's Pavilion covers v -132.4..-121.6
for v in WCOL:
    floors_punched(w, v1 - v)
french(w, v1 - (-119.7), 1.4)
finish(w, "W", Z_LEDGE, topt="cornice", floorbands=True)
w = Wall("Wing_N", (u1, v1), (u0, v1))                  # s = 541.6 - u, gable end toward the stadium
curtain(w, u1 - 536.95, 3.6, cols=4, rows=8)
french(w, u1 - 536.95, 1.9, door=True)
finish(w, "N", Z_LEDGE, topt="cornice", floorbands=True)
w = Wall("Wing_E", (u1, -132.6), (u1, v1))              # s = v + 132.6; NE pavilion roof (<= 24.9) below
for v in WCOL:
    floors_punched(w, v + 132.6, levels=(L3, L4))
finish(w, "E", Z_LEDGE, topt="cornice", floorbands=True)

a0, a1, b0, b1, EW, RW = WG["u0"], WG["u1"], WG["v0"], WG["v1"], WG["eave"], WG["ridge"]
UWG = (31.05, 32.85)
w = Wall("WingU_N", (a1, b1), (a0, b1))                 # s = 540.4 - u, gable end
for u in (538.4, 535.3):
    punched(w, a1 - u, 1.2, *UWG, 2, lintel=False)
finish(w, "N", EW, z0=Z_LEDGE - 0.3, topt=None, base=False, string=False,
       prof=[(0, EW), (a1 - WG["ru"], RW), (w.L, EW)])
w = Wall("WingU_W", (a0, b1), (a0, b0))                 # s = b1 - v
for v in WCOL:
    punched(w, b1 - v, 1.2, *UWG, 2, lintel=False)
finish(w, "W", EW, z0=Z_LEDGE - 0.3, topt="eave", base=False, string=False)
w = Wall("WingU_E", (a1, b0), (a1, b1))                 # s = v - b0
for v in WCOL:
    punched(w, v - b0, 1.2, *UWG, 2, lintel=False)
finish(w, "E", EW, z0=Z_LEDGE - 0.3, topt="eave", base=False, string=False)
w = Wall("WingU_S", (a0, b0), (a1, b0))                 # gable end over the connector roof (33.15)
finish(w, "S", EW, z0=Z_BAR - 0.2, topt=None, base=False, string=False,
       prof=[(0, EW), (WG["ru"] - a0, RW), (w.L, EW)])

# ================================================================== OCTAGON (De Fer Coffee): base to the ledge + drum
DIRS = ["NE", "N", "NW", "W", "SW", "S", "SE", "E"]
SIDE = {"NE": "E", "N": "N", "NW": "N", "W": "W", "SW": "S", "S": "S", "SE": "E", "E": "E"}
EXT_O = OFF * T22
P = oct_pts(OC_A)
for k in range(8):
    dname = DIRS[k]
    w = Wall(f"Oct_{dname}", P[k], P[(k + 1) % 8])
    c = w.L / 2
    z0 = None
    if dname in ("NE", "SW", "S", "SE", "E"):
        oriel(w, c)                                      # projecting three-sided bay (review defect 3)
        french(w, c, 2.0 if dname == "SE" else 1.4, door=dname == "SE")
    elif dname == "N":                                   # NE pavilion roof (<= 24.9) covers the lower part
        floors_punched(w, c, levels=(L3, L4))
    elif dname == "W":                                   # behind the connector / round tower
        z0 = RT["top"] - 0.3
    finish(w, SIDE[dname], Z_LEDGE, z0=z0, topt="cornice", floorbands=True, ext=EXT_O, octo=True,
           base=z0 is None, string=z0 is None)
P = oct_pts(OC_UP)
UOC = (31.05, 32.80)
for k in range(8):
    dname = DIRS[k]
    w = Wall(f"OctU_{dname}", P[k], P[(k + 1) % 8])
    c = w.L / 2
    if dname == "W":                                     # inside the connector up to 33.15
        finish(w, "W", OC_EAVE, z0=Z_BAR - 0.25, topt="eave", base=False, string=False, ext=EXT_O, octo=True)
        continue
    punched(w, c, 2.4, *UOC, 3, lintel=False)
    for dx in (-2.30, 2.30):
        punched(w, c + dx, 0.6, *UOC, 1, lintel=False)
    finish(w, SIDE[dname], OC_EAVE, z0=Z_LEDGE - 0.3, topt="eave", base=False, string=False, ext=EXT_O, octo=True)

# ================================================================== NE PAVILION (one tall dining storey, cross gable)
nu0, nu1, nv0, nv1 = NE["u0"], NE["u1"], NE["v0"], NE["v1"]
zroof = lambda u, v: max(g_ns(u), g_ew(v))
w = Wall("PavNE_N", (NOTCH_U, nv1), (nu0, nv1))         # s = 552.5 - u
for u in (550.6, 547.4, 544.2):
    french(w, NOTCH_U - u, 1.5)
finish(w, "N", None, topt=None, string=False,
       prof=[(0, zroof(NOTCH_U, nv1)), (NOTCH_U - NE["ru"], NE["ridge"]), (w.L, zroof(nu0, nv1))])
w = Wall("PavNE_NotchW", (NOTCH_U, NOTCH_V), (NOTCH_U, nv1))
finish(w, "N", None, topt=None, string=False, prof=[(0, zroof(NOTCH_U, NOTCH_V)), (w.L, zroof(NOTCH_U, nv1))])
w = Wall("PavNE_NotchN", (nu1, NOTCH_V), (NOTCH_U, NOTCH_V))
finish(w, "N", None, topt=None, string=False, prof=[(0, zroof(nu1, NOTCH_V)), (w.L, zroof(NOTCH_U, NOTCH_V))])
w = Wall("PavNE_E", (nu1, nv0), (nu1, NOTCH_V))         # s = v - nv0
for v in (-127.7, -123.1):
    french(w, v - nv0, 1.5)
finish(w, "E", None, topt=None, string=False,
       prof=[(0, zroof(nu1, nv0)), (NE["rv"] - nv0, zroof(nu1, NE["rv"])), (w.L, zroof(nu1, NOTCH_V))])
w = Wall("PavNE_S", (553.3, nv0), (nu1, nv0))           # the sliver east of the octagon's NE face
finish(w, "E", None, topt=None, string=False, prof=[(0, zroof(553.3, nv0)), (w.L, zroof(nu1, nv0))])
w = Wall("PavNE_W", (nu0, nv1), (nu0, nv0))             # 0.6 m from the wing: plain
finish(w, "W", None, topt=None, string=False,
       prof=[(0, zroof(nu0, nv1)), (nv1 - NE["rv"], NE["ridge"]), (w.L, zroof(nu0, nv0))])

# ================================================================== ROUND TOWER (cafe entrance: glazed drum on columns)
cu, cv, r = (RT["u0"] + RT["u1"]) / 2, RT["cv"], RT["r"]
ZT = RT["top"]
ZF0, ZF1 = 20.75, 21.55                                  # curved fascia band ("Cafe")
TRANS = (22.70, 23.85, 25.00, 26.10)
for k in range(12):
    a, b = math.radians(180 + 15 * k), math.radians(195 + 15 * k)
    w = Wall(f"Tower_{k}", (cu + r * math.cos(a), cv + r * math.sin(a)), (cu + r * math.cos(b), cv + r * math.sin(b)))
    L = w.L
    tx = lambda wd: wd * math.tan(math.radians(7.5))      # end extension at depth wd (closes the facets)
    zg = w.ground(w=1.0) - 0.4
    zgr = w.g(L / 2) + 0.02
    w.mb.rect_w(-tx(0.03), L + tx(0.03), zg, zgr, 0.03, 1, CAST)                     # plinth stub below the doors
    w.mb.rect_w(-tx(0.03), L + tx(0.03), zgr, ZF0, 0.03, 1, GLASS)                   # recessed porch glazing / doors
    w.db.box(-0.04, 0.04, 0.03, 0.11, min(w.g(0.0), zgr) - 0.05, ZF0, WHITE, "FLR")  # mullions to the DEM (defect 8)
    w.db.box(-tx(0.11), L + tx(0.11), 0.03, 0.11, FR_TR - 0.04, FR_TR + 0.04, WHITE, "FTD")
    e = tx(0.6)                                                                      # fascia + soffit
    w.mb.box(-e, L + e, 0.0, 0.60, ZF0, ZF1, METAL, "FTD")
    w.mb.rect_w(-tx(0.03), L + tx(0.03), ZF1, CUR[0] - 0.15, 0.03, 1, BRICK)
    w.mb.rect_w(-tx(0.03), L + tx(0.03), CUR[0] - 0.15, ZT - 0.40, 0.03, 1, GLASS)   # glazed drum
    w.db.box(-0.05, 0.05, 0.03, 0.14, CUR[0] - 0.15, ZT - 0.40, WHITE, "FLR")
    for z in TRANS + (CUR[0] - 0.15,):
        w.db.box(-tx(0.12), L + tx(0.12), 0.03, 0.12, z - 0.04, z + 0.04, WHITE, "FTD")
    e = tx(0.14)
    w.mb.box(-e, L + e, -0.25, 0.14, ZT - 0.40, ZT + 0.40, CAST, "FTD")              # parapet band + cap (lidar 27.9-28.0)
    if k in (1, 4, 7, 10):                                                           # porch columns
        w.mb.prism(0.0, 0.32, 0.22, zgr - 0.05, ZF0, CAST, 10, "")
    emit(w, "S")
# the tower's straight flanks where they show (west of the drum south of the bar, east of the drum south of the octagon)
for nm, a, b in (("Tower_Wflank", (RT["u0"], -146.95), (RT["u0"], cv)), ("Tower_Eflank", (RT["u1"], cv), (RT["u1"], -145.4))):
    w = Wall(nm, a, b)
    zg = w.ground(w=1.0) - 0.4
    w.mb.box(-0.02, w.L + 0.02, 0.0, 0.03, zg, ZT - 0.40, BRICK, "F")
    w.mb.box(-0.02, w.L + 0.02, -0.25, 0.14, ZT - 0.40, ZT + 0.40, CAST, "FTD")
    w.mb.box(-0.02, w.L + 0.02, 0.0, 0.60, ZF0, ZF1, METAL, "FTD")
    emit(w, "S")
# "Cafe" sign on the fascia at the south apex (Street View Nov 2017: red script "Cafe", small "Carnegie Mellon" text)
w = Wall("Tower_sign", (cu - 1.1, cv - r), (cu + 1.1, cv - r))
sign(w, 0.0, 2.2, ZF0 + 0.08, ZF1 - 0.05, "Café", side="S", w0=0.60)

# ================================================================== SW SCREEN WALL (review defect 2)
# Free-standing buff-brick wall W of the bar's SW corner in the plane of the S face (Street View Jun 2013, h60; DSM-DEM
# 3.3-4.6 m at u 485-488). West Wing's lane models the western run (Screen_SE, ends at u 478.1 in this grid), which
# leaves the opening at u ~478-484.5.
w = Wall("ScreenSW", (484.5, -147.10), (489.10, -147.10))     # outward = S; s = u - 484.5, w 0..0.40 = v -147.10..-147.50
zg = w.ground(w=0.2, fn=min) - 0.4
w.mb.box(0.70, w.L, 0.0, 0.40, zg, 21.25, BRICK, "FB")
w.mb.box(0.0, 0.70, -0.15, 0.55, zg, 21.25, BRICK, "FBLR")      # end pier toward the opening
w.mb.box(0.70, w.L, -0.05, 0.45, 21.25, 21.50, CAST, "FBTD")    # cast-stone cap
w.mb.box(-0.05, 0.75, -0.20, 0.60, 21.25, 21.55, CAST, "FBTDLR")  # pier cap
w.db.box(0.70, w.L, 0.40, 0.43, 19.30, 19.45, CAST, "FTD")      # mid band, S face
w.db.box(0.70, w.L, -0.03, 0.0, 19.30, 19.45, CAST, "BTD")      # mid band, N face
emit(w, "W")

# ================================================================== ROOFS (world-space builder)
rf = MB()


def fxyz(P, N, m):
    rf.face_xyz([Vector(p) for p in P], Vector(N), m)


def roof_facets(obj, mname=MROOF, zmax=None):
    me, Mw = obj.data, obj.matrix_world
    out = []
    for p in me.polygons:
        if me.materials[p.material_index].name != mname:
            continue
        n = (Mw.to_3x3() @ p.normal).normalized()
        if not (0.05 < n.z < 0.999):
            continue
        pts = [Mw @ me.vertices[i].co for i in p.vertices]
        if zmax is not None and max(q.z for q in pts) > zmax:
            continue
        out.append((pts, n))
    return out


def seams(pts, n, sp=0.55, wd=0.05, h=0.045):
    """standing seams down the slope of a planar convex roof facet"""
    gx, gy = -n.x / n.z, -n.y / n.z                       # dz/dx, dz/dy (uphill gradient in plan)
    gl = math.hypot(gx, gy)
    if gl < 1e-6:
        return
    g = Vector((gx / gl, gy / gl))
    e = Vector((-g.y, g.x))
    P2 = [Vector((q.x, q.y)) for q in pts]
    area = sum(P2[i - 1].x * P2[i].y - P2[i].x * P2[i - 1].y for i in range(len(P2)))
    if area < 0:
        P2 = P2[::-1]
    p0 = pts[0]
    zat = lambda x, y: p0.z + gx * (x - p0.x) + gy * (y - p0.y)
    ts = [q.dot(e) for q in P2]
    t = min(ts) + sp / 2
    while t < max(ts) - sp / 4:
        lo, hi = -1e9, 1e9
        O = e * t
        for i in range(len(P2)):
            A, B = P2[i], P2[(i + 1) % len(P2)]
            ed = B - A
            cr_d = ed.x * g.y - ed.y * g.x                # cross(edge, dir)
            cr_o = ed.x * (O.y - A.y) - ed.y * (O.x - A.x)  # cross(edge, O - A) >= 0 inside
            if abs(cr_d) < 1e-9:
                if cr_o < 0:
                    lo, hi = 1, 0
                continue
            lam = -cr_o / cr_d
            if cr_d > 0:
                lo = max(lo, lam)
            else:
                hi = min(hi, lam)
        if hi - lo > 0.3:
            a, b = O + g * (lo + 0.08), O + g * (hi - 0.08)
            q = []
            for c in (a, b):
                for sgn in (-1, 1):
                    x, y = c.x + e.x * sgn * wd / 2, c.y + e.y * sgn * wd / 2
                    q.append((x, y, zat(x, y)))
            (a0, a1, b0, b1) = q
            up = lambda p: (p[0], p[1], p[2] + h)
            fxyz([up(a0), up(a1), up(b1), up(b0)], (n.x, n.y, n.z), MROOF)
            fxyz([a0, b0, up(b0), up(a0)], (-e.x, -e.y, 0), MROOF)
            fxyz([a1, b1, up(b1), up(a1)], (e.x, e.y, 0), MROOF)
        t += sp


def ridge_caps(obj, mname=MROOF, wdt=0.14, h=0.05, zmax=None):
    """caps over the edges where two sloped roof facets meet (ridges and hips)"""
    me, Mw = obj.data, obj.matrix_world
    roof = {}
    for p in me.polygons:
        if me.materials[p.material_index].name != mname:
            continue
        n = (Mw.to_3x3() @ p.normal).normalized()
        if 0.05 < n.z < 0.999 and (zmax is None or max((Mw @ me.vertices[i].co).z for i in p.vertices) <= zmax):
            roof[p.index] = (n, Mw @ p.center)
    ek = {}
    for p in me.polygons:
        if p.index in roof:
            for k in p.edge_keys:
                ek.setdefault(k, []).append(p.index)
    for k, ps in ek.items():
        if len(ps) != 2:
            continue
        A, B = Mw @ me.vertices[k[0]].co, Mw @ me.vertices[k[1]].co
        if (B - A).length < 0.3 or abs((B - A).normalized().z) > 0.9:
            continue
        (n1, c1), (n2, c2) = roof[ps[0]], roof[ps[1]]
        if n1.dot(n2) > 0.9995:
            continue                                     # coplanar split, not a ridge
        ed = (B - A).normalized()
        upv = (n1 + n2).normalized() * h
        for n, c in ((n1, c1), (n2, c2)):
            d = n.cross(ed).normalized()
            if d.dot(c - A) < 0:
                d = -d
            off = d * wdt + n * 0.015
            fxyz([A + upv, B + upv, B + off, A + off], tuple(n), MROOF)


OB = bpy.data.objects
for nm in ("M_PavW_Upper", "M_Wing_Upper"):
    for pts, n in roof_facets(OB[nm]):
        seams(pts, n)
    ridge_caps(OB[nm])
Z_LANB = OC_EAVE + OC_SLOPE * (OC_UP - OC_LAN_A)         # lantern base on the octagon roof
for pts, n in roof_facets(OB["M_Oct_Upper"], zmax=Z_LANB + 0.05):
    seams(pts, n)
ridge_caps(OB["M_Oct_Upper"], zmax=Z_LANB + 0.05)

# octagon lantern: glass on the 8 walls and on the cap, white corner posts and radial ribs (Google 3D)
LP = [Vector((*G(u, v), 0)) for u, v in oct_pts(OC_LAN_A + 0.03)]
LC = Vector((*G(OC_U, OC_V), 0))
apex = Vector((LC.x, LC.y, OC_LAN_APEX + 0.03))
for k in range(8):
    A, B = LP[k], LP[(k + 1) % 8]
    mid = (A + B) / 2 - LC
    fxyz([(A.x, A.y, Z_LANB + 0.08), (B.x, B.y, Z_LANB + 0.08), (B.x, B.y, OC_LAN_TOP - 0.05), (A.x, A.y, OC_LAN_TOP - 0.05)],
         (mid.x, mid.y, 0), GLASS)
    fxyz([(A.x, A.y, OC_LAN_TOP + 0.03), (B.x, B.y, OC_LAN_TOP + 0.03), tuple(apex)],
         (mid.x * 0.3, mid.y * 0.3, 1), GLASS)
    d = (A - LC).normalized()
    t = Vector((-d.y, d.x, 0)) * 0.05
    q = A + d * 0.03
    fxyz([(q - t).to_tuple()[:2] + (Z_LANB,), (q + t).to_tuple()[:2] + (Z_LANB,),
          (q + t).to_tuple()[:2] + (OC_LAN_TOP + 0.06,), (q - t).to_tuple()[:2] + (OC_LAN_TOP + 0.06,)], (d.x, d.y, 0), WHITE)
    top0 = Vector((q.x, q.y, OC_LAN_TOP + 0.06))
    fxyz([top0 - t, top0 + t, apex + Vector((0, 0, 0.04)) + t, apex + Vector((0, 0, 0.04)) - t], (d.x, d.y, 1.5), WHITE)
# lantern sill band
for k in range(8):
    A, B = LP[k], LP[(k + 1) % 8]
    mid = (A + B) / 2 - LC
    fxyz([(A.x, A.y, Z_LANB - 0.02), (B.x, B.y, Z_LANB - 0.02), (B.x, B.y, Z_LANB + 0.08), (A.x, A.y, Z_LANB + 0.08)],
         (mid.x, mid.y, 0), WHITE)


# bar roof: small exhaust vents in two rows on the bay axes (Google 3D) + the taller vent at u 501.75 (lidar 34.05)
def gbox_w(u0, u1, v0, v1, z0, z1, m):
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i in range(4):
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        fxyz([(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m)
    fxyz([(p.x, p.y, z1) for p in c], (0, 0, 1), m)


for u in BAYS:
    for v in (-137.6, -142.0):
        gbox_w(u - 0.30, u + 0.30, v - 0.22, v + 0.22, Z_BAR - 0.05, Z_BAR + 0.38, METAL)
gbox_w(501.5, 502.0, -141.0, -140.0, Z_BAR - 0.05, 34.05, METAL)

ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)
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
print("SIGNS", SIGNS)

# ------------------------------------------------------------------ report, verify, save
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
