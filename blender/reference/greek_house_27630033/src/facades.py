# Alpha Phi house (Greek Quad, 1079 Morewood Ave; OSM way/27630033) facades, NW deck and roof trim for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630033.blend \
#       --python blender/reference/greek_house_27630033/src/facades.py
# 1. re-execs massing.py (rebuilds GREEK_HOUSE_27630033_MASSING; no verify / save), 2. rebuilds every other child
# collection of GREEK_HOUSE_27630033, 3. box UVs, 4. lidar check, save.
# Every wall gets a skin OFF proud of its massing wall (red brick, or tan stucco infill in the N notches) with recessed
# openings, so the massing stays the shadow / collider source and the roof fit is unchanged.
#
# Identity: the W end wall carries stacked Greek letters "ΑΦ" (Alpha Phi) in Street View Apr 2023 (pano 1079 Morewood
# Ave, (40.4452927, -79.9426773), heading 98, fov 12: read clearly) and Nov 2020 (pano (40.4454403, -79.9426814),
# heading 125). CMU's polling-locations-by-housing PDF (Oct 2024) lists Alpha Phi at 1079 Morewood Ave. The Google Maps
# "Kappa Alpha Theta" pin is stale / mis-placed (it floats between this house and Tri Delt).
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2020, parking-lot pano (40.4450425, -79.9423534), heading 24, pitch 0, fov 90: the S face head-on.
#     Scale 40 px/m on the wall plane, anchored on the chimney (centre u 242.8) and the SE bay (u 254.4-258.4).
#     Brick, four rows: three floors of aluminium two-pane sliders (1.4 x 1.1 m; window AC units in many) and a basement
#     row of louvres and glass-block lights (W half) / small windows (E half); a narrow stair-window column near each end
#     at half-landing heights; two big galvanised exhaust hoods with conduit down to grey meter boxes.
#   Street View Apr 2023, Morewood Ave pano (heading 100 / 135): the W end is a blank brick wall with "ΑΦ" high near its
#     N end and a wall lamp high near its S end; the N wing's W face is a brick pier with a full-height glazed stair strip,
#     then tan stucco infill with two sliders per floor (AC units); the NW deck on a brick plinth with white picket rails.
#   Google Maps 3D from the N, E and SW: the main block's N faces either side of the wing and the wing's inner side faces
#     are tan stucco with two windows per floor; the wing's outer 4 m, its N face and the E end are brick; dark hooded
#     vent stacks and a white bulkhead on the roof.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -23.6 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "greek_house_27630033", "GREEK_HOUSE_27630033"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, PLAN, Z_ROOF, CHIMNEY, PARAPET_N = MS["G"], MS["FOOT"], MS["Z_ROOF"], MS["CHIMNEY"], MS["PARAPET_N"]
NOTCH_N = MS["NOTCH_N"]
ear_clip = MS["ear_clip"]

# ---- levels (S face, parking-lot pano at 40 px/m, grade 14.2 at the wall) ----
ROW_B = (15.10, 16.00)          # basement lights / louvres (S face only)
ROW_1 = (17.55, 18.65)          # first floor (deck level 16.2)
ROW_2 = (20.40, 21.50)
ROW_3 = (23.20, 24.30)
Z_DECK = 16.20                  # NW deck (lidar: flat returns p5-p50 16.20-16.30)
Z_SKIN = Z_ROOF + 0.05          # skin top under the coping cap
Z_PAR_SKIN = PARAPET_N["z1"] - 0.10   # cap 2 cm over the massing parapet top
OFF, G_W = 0.10, 0.02           # skin plane / glass plane, w outward of the massing wall (0.08 reveal)
SILL_UP = 0.005                 # sill top sits 5 mm over the reveal floor (review: coplanar sill / reveal z-fight)

BRICK, STUCCO, GLASS = "MAT_BrickRed", "MAT_StuccoTan", "MAT_GlassDark"
BRONZE, WHITE, METAL, CONC = "MAT_DarkBronze", "MAT_WhitePanel", "MAT_MetalPanel", "MAT_Concrete"
FRAME = METAL                   # clear-anodised aluminium sliders

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
    return gz(*G(u, v))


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


mat(STUCCO, (0.52, 0.42, 0.29), 0.9)                       # tan stucco infill (as the AEPi / SAE house next door)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(BRONZE, (0.12, 0.10, 0.08), 0.45, 0.6)                # dark louvres, vent hoods, basement door (shared)
mat(WHITE, (0.88, 0.88, 0.85), 0.6)                       # window AC units, white deck railings, glass block (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # sills, deck slab, stair treads, chimney cap (shared)
assert all(n in bpy.data.materials for n in (BRICK, METAL, "MAT_RoofMembrane"))   # from massing.py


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

    def cyl_w(s, sc, zc, r, w0, w1, m, n=10, cap=True):
        """horizontal n-gon cylinder along w (wall exhaust hood), centre (sc, zc)"""
        P = [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        for k in range(n):
            a, b = P[k], P[(k + 1) % n]
            s.face([(a[0], w0, a[1]), (b[0], w0, b[1]), (b[0], w1, b[1]), (a[0], w1, a[1])],
                   ((a[0] + b[0]) / 2 - sc, 0, (a[1] + b[1]) / 2 - zc), m)
        if cap:
            s.face([(p[0], w1, p[1]) for p in P], (0, 1, 0), m)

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
        s.a, s.b = a, b
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()   # skin (collides), non-colliding window / trim detail
        s.holes = []

    def s_at(s, q):
        """s of a grid coordinate along the wall (u for walls along u, v for walls along v)"""
        (ua, va), (ub, vb) = s.a, s.b
        if abs(ub - ua) > abs(vb - va):
            return (q - ua) / (ub - ua) * s.L
        return (q - va) / (vb - va) * s.L

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def ground(s, u0=0.0, u1=None, w=1.0, fn=min):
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


def put(mb, name, cname, M=None, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if M is not None:
        ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


def emit(wall, side):
    put(wall.mb, f"F_{wall.name}_skin", f"FACADE_{side}", wall.M)
    put(wall.db, f"F_{wall.name}_detail", "WINDOW_DETAIL", wall.M, collide=False)


def sign(wall, name, s0, s1, z0, z1, text, m="MAT_SignPanel", d=0.03, w0=OFF):
    sg = MB()
    sg.box(s0, s1, w0, w0 + d, z0, z1, m)
    ob = put(sg, name, "SIGN_DETAIL", wall.M, collide=False)
    ob["text"] = text
    return ob


# ------------------------------------------------------------------ skin with holes and a profiled top
def skin(mb, s0, s1, z0, top_, holes, m, w_out, w_in, breaks=()):
    """Flat skin face at w_out from z0 up to top_ (a number or a piecewise-constant function of s whose steps are in
    `breaks`), with rectangular holes (a, b, za, zb) fully inside [s0, s1]; each hole gets reveals back to w_in."""
    tf = top_ if callable(top_) else (lambda s_, _t=top_: _t)
    H = [h for h in holes if h[0] >= s0 - 1e-6 and h[1] <= s1 + 1e-6 and h[2] >= z0 - 1e-6]
    cuts = sorted({s0, s1} | {h[0] for h in H} | {h[1] for h in H} | {b for b in breaks if s0 < b < s1})
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-5:
            continue
        mid = (a + b) / 2
        z = z0
        for h in sorted((h for h in H if h[0] <= mid <= h[1]), key=lambda h: h[2]):
            if h[2] - z > 1e-5:
                mb.rect_w(a, b, z, h[2], w_out, 1, m)
            z = max(z, h[3])
        t = tf(mid)
        if t - z > 1e-5:
            mb.rect_w(a, b, z, t, w_out, 1, m)
    for (a, b, za, zb) in H:
        mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, za, 1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)


# ------------------------------------------------------------------ openings
def window(W, sc, width, row, ac=False, sill=CONC):
    """punched aluminium two-pane horizontal slider: hole, dark glass, frame + meeting stile, sill, optional AC unit"""
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    fw, d = 0.05, 0.05
    W.db.box(a, b, G_W, G_W + d, zh - fw, zh, FRAME, "FD")
    W.db.box(a, b, G_W, G_W + d, za, za + fw, FRAME, "FT")
    W.db.box(a, a + fw, G_W, G_W + d, za, zh, FRAME, "FR")
    W.db.box(b - fw, b, G_W, G_W + d, za, zh, FRAME, "FL")
    W.db.box(sc - 0.03, sc + 0.03, G_W, G_W + d + 0.01, za + fw, zh - fw, FRAME, "FLR")     # meeting stiles
    W.mb.box(a - 0.04, b + 0.04, 0.0, OFF + 0.04, za - 0.06, za + SILL_UP, sill, "FTLR")   # 5 mm over the reveal floor (no z-fight)
    if ac:                                     # window unit in one pane, on the sill, sticking out ~0.3 m
        a0 = a + 0.08 if int(sc * 10) % 2 else b - 0.66
        W.db.box(a0, a0 + 0.58, G_W, OFF + 0.30, za, za + 0.40, WHITE, "FTDLR")
        for k in range(4):                     # louvre ribs on the face
            z = za + 0.08 + k * 0.08
            W.db.box(a0 + 0.04, a0 + 0.54, OFF + 0.30, OFF + 0.315, z, z + 0.03, METAL, "FTD")


def louvre(W, sc, width, za, zh, m=BRONZE):
    """recessed dark louvre (or basement door) with horizontal blades"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, m)
    n = max(2, int((zh - za) / 0.09))
    for k in range(1, n):
        z = za + (zh - za) * k / n
        W.db.box(a + 0.03, b - 0.03, G_W, G_W + 0.04, z - 0.012, z + 0.012, m, "FTD")


def glass_block(W, sc, width, za, zh):
    """basement glass-block light: whitish panel with a 0.2 m grid"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, WHITE)
    nx, nz = max(2, round(width / 0.2)), max(2, round((zh - za) / 0.2))
    for k in range(1, nx):
        x = a + (b - a) * k / nx
        W.db.box(x - 0.008, x + 0.008, G_W, G_W + 0.015, za, zh, CONC, "FLR")
    for k in range(1, nz):
        z = za + (zh - za) * k / nz
        W.db.box(a, b, G_W, G_W + 0.015, z - 0.008, z + 0.008, CONC, "FTD")
    W.mb.box(a - 0.04, b + 0.04, 0.0, OFF + 0.04, za - 0.06, za + SILL_UP, CONC, "FTLR")


def door(W, sc, width, zs, height, leaf=FRAME, single=False, hole=True):
    """aluminium-framed glazed double (or single) door"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    if hole:
        W.holes.append((a, b, zs, zt))
    W.mb.rect_w(a, b, zs, zt, G_W, 1, GLASS)
    fw, d = 0.07, 0.06
    W.db.box(a, b, G_W, G_W + d, zt - fw, zt, leaf, "FD")
    W.db.box(a, b, G_W, G_W + d, zs, zs + 0.20, leaf, "FT")
    stiles = ((a, a + fw), (b - fw, b)) if single else ((a, a + fw), (sc - fw / 2, sc + fw / 2), (b - fw, b))
    for x0, x1 in stiles:
        W.db.box(x0, x1, G_W, G_W + d, zs, zt, leaf, "FLR")
    for x in ((b - 0.16,) if single else (sc - 0.12, sc + 0.08)):                          # pulls
        W.db.box(x, x + 0.04, G_W + d, G_W + d + 0.06, zs + 0.9, zs + 1.2, METAL, "FTDLR")
    return a, b


# ------------------------------------------------------------------ the outline walls (PLAN is CCW: right = outward)
NP = len(PLAN)


def corner_convex(i):
    """vertex i (start of edge i): convex (left turn of a CCW ring) -> skins extend OFF past it, else trim OFF"""
    (u0, v0), (u1, v1), (u2, v2) = PLAN[i - 1], PLAN[i], PLAN[(i + 1) % NP]
    return (u1 - u0) * (v2 - v1) - (v1 - v0) * (u2 - u1) > 0


def ext(i):
    s0 = -OFF if corner_convex(i) else OFF
    j = (i + 1) % NP
    return s0, (OFF if corner_convex(j) else -OFF)


# one name per PLAN edge (PLAN order); the wing's N face is split by the full-height recess (Notch_*)
_NS = [("S_Main", "S"), ("SE_Ret", "S"), ("SE_Bay", "S"), ("E_End", "E"), ("N_East", "N"), ("WingE_In", "E"),
       ("WingE_Step", "E"), ("WingE_Out", "E"), ("Wing_N_E", "N"), ("Notch_E", "N"), ("Notch_Back", "N"),
       ("Notch_W", "N"), ("Wing_N_W", "N"), ("WingW_Out", "W"), ("WingW_Step", "W"), ("WingW_In", "W"),
       ("N_West", "N"), ("W_End", "W")]
assert len(_NS) == NP
NAMES = {i: n for i, (n, _) in enumerate(_NS)}
SIDE = {i: sd for i, (_, sd) in enumerate(_NS)}
PAR_FULL = ("Wing_N_E", "Wing_N_W")               # the wing N face carries the raised parapet over its whole length
PW = {i: PARAPET_N["v1"] - PARAPET_N["v0"] for i, n in NAMES.items() if n in PAR_FULL}   # coping depth (default ring)


def wall_top(i, W):
    """skin top: under the coping cap; the wing's N parapet (0.5 m deep, z 25.95) also lifts the last 0.5 m of every
    wall along v that crosses v = PARAPET_N v0 (the wing's outer side faces and the recess side faces)"""
    if W.name in PAR_FULL:
        return Z_PAR_SKIN, ()
    (ua, va), (ub, vb) = W.a, W.b
    v0 = PARAPET_N["v0"]
    if abs(ub - ua) < 1e-6 and min(va, vb) < v0 < max(va, vb):
        sb = W.s_at(v0)
        if vb > va:
            return (lambda s_: Z_PAR_SKIN if s_ >= sb else Z_SKIN), (sb,)
        return (lambda s_: Z_PAR_SKIN if s_ <= sb else Z_SKIN), (sb,)
    return Z_SKIN, ()


WALLS = {}
for i in range(NP):
    W = Wall(NAMES[i], PLAN[i], PLAN[(i + 1) % NP])
    W.idx = i
    W.s0, W.s1 = ext(i)
    W.s1 += W.L
    W.zg = W.ground(w=1.0) - 0.30
    WALLS[NAMES[i]] = W


def build_skin(W, segments, z_split=None, below=BRICK):
    """segments: [(s_a, s_b, material)] covering W.s0..W.s1; with z_split, everything below it is `below` (brick
    plinth under the stucco infill) and holes only cut the part above"""
    t, br = wall_top(W.idx, W)
    for a, b, m in segments:
        if z_split is None:
            skin(W.mb, a, b, W.zg, t, W.holes, m, OFF, G_W, br)
        else:
            skin(W.mb, a, b, W.zg, z_split, [], below, OFF, G_W)
            skin(W.mb, a, b, z_split, t, W.holes, m, OFF, G_W, br)


# ================================================================== S face (parking lot): brick, 3 floors + basement
W = WALLS["S_Main"]            # u 227.4 -> 254.8 (outward S)
UPPER = [(232.40, 1.40), (236.00, 1.40), (237.80, 1.40), (240.60, 1.25), (245.05, 1.30), (248.00, 1.40),
         (249.80, 1.40), (253.30, 1.40)]
FIRST = [(234.50, 1.40), (237.80, 1.40), (240.60, 1.25), (245.05, 1.30), (248.00, 1.40), (251.30, 1.40)]
AC = {("3", 232.40), ("3", 245.05), ("3", 248.00), ("3", 249.80), ("3", 253.30),
      ("2", 232.40), ("2", 237.80), ("2", 240.60), ("2", 245.05), ("2", 249.80), ("2", 253.30)}
for uc, wd in UPPER:
    window(W, W.s_at(uc), wd, ROW_3, ac=("3", uc) in AC)
    window(W, W.s_at(uc), wd, ROW_2, ac=("2", uc) in AC)
for uc, wd in FIRST:
    window(W, W.s_at(uc), wd, ROW_1)
window(W, W.s_at(232.00), 0.55, (17.45, 18.60))                  # narrow W stair lights (half landings)
window(W, W.s_at(228.85), 0.55, (19.00, 20.30))
window(W, W.s_at(228.85), 0.55, (21.85, 23.15))
window(W, W.s_at(253.80), 0.60, (17.50, 18.65))                  # narrow E stair light, first floor
# basement row: louvres, glass block (W half), small windows (E half), a louvred basement door W of the chimney
louvre(W, W.s_at(231.90), 0.75, ROW_B[0], ROW_B[1] - 0.10)
for uc in (234.65, 236.60, 238.45):
    glass_block(W, W.s_at(uc), 1.10, *ROW_B)
louvre(W, W.s_at(240.60), 1.10, W.zg + 0.30 + 0.15, ROW_B[1] + 0.05)
louvre(W, W.s_at(245.05), 1.10, ROW_B[0] - 0.05, ROW_B[1])
for uc in (247.30, 249.20, 251.10):
    window(W, W.s_at(uc), 1.10, ROW_B)
louvre(W, W.s_at(253.80), 0.70, ROW_B[0], ROW_B[1] - 0.05)
# the chimney (massing, u 241.4-244.2, proud of the skin) splits the skin
build_skin(W, [(W.s0, W.s_at(CHIMNEY[1]), BRICK), (W.s_at(CHIMNEY[2]), W.s1, BRICK)])
# galvanised exhaust hoods with conduit down to grey meter boxes (pano: u ~232.2 and ~253.4, between rows 1 and 2)
for uc, zc, ub in ((232.20, 19.00, 232.60), (253.35, 19.30, 252.60)):
    sc = W.s_at(uc)
    W.db.cyl_w(sc, zc, 0.35, OFF, OFF + 0.70, METAL)
    W.db.box(sc - 0.42, sc + 0.42, OFF, OFF + 0.04, zc - 0.42, zc + 0.42, METAL, "FTDLR")      # wall flange
    sb = W.s_at(ub)
    W.db.box(sb - 0.04, sb + 0.04, OFF, OFF + 0.08, 16.10, zc - 0.20, METAL, "FLR")              # conduit
    W.db.box(sb - 0.25, sb + 0.25, OFF, OFF + 0.22, 15.20, 16.10, METAL, "FTDLR")                # meter box
emit(W, "S")

W = WALLS["SE_Ret"]
build_skin(W, [(W.s0, W.s1, BRICK)])
emit(W, "S")

W = WALLS["SE_Bay"]            # u 254.8 -> 258.8 (outward S): blank brick bay with the E stair's narrow lights
window(W, W.s_at(257.05), 0.60, (19.05, 20.30))
window(W, W.s_at(257.05), 0.60, (21.95, 23.20))
build_skin(W, [(W.s0, W.s1, BRICK)])
emit(W, "S")

# ================================================================== E end (brick; faces Tri Delt across a service strip)
W = WALLS["E_End"]             # v 118.95 -> 132.05 (outward E); not seen in Street View, Google 3D shows plain brick
build_skin(W, [(W.s0, W.s1, BRICK)])
emit(W, "E")

# ================================================================== N notches: tan stucco infill, brick piers at the corners
PIER = 0.45
W = WALLS["N_East"]            # u 258.8 -> 250.25 (outward N); brick pier at the NE corner
for uc in (256.20, 253.40):
    for row, ac in ((ROW_1, False), (ROW_2, uc > 255), (ROW_3, uc < 255)):
        window(W, W.s_at(uc), 1.20, row, ac=ac)
build_skin(W, [(W.s0, W.s_at(258.8 - PIER), BRICK), (W.s_at(258.8 - PIER), W.s1, STUCCO)], z_split=Z_DECK)
emit(W, "N")

W = WALLS["WingE_In"]          # v 132.05 -> 137.3 (outward E)
for vc in (133.60, 135.90):
    for row, ac in ((ROW_1, False), (ROW_2, vc > 135), (ROW_3, vc < 135)):
        window(W, W.s_at(vc), 1.20, row, ac=ac)
build_skin(W, [(W.s0, W.s1, STUCCO)], z_split=Z_DECK)
emit(W, "E")

W = WALLS["WingW_In"]          # v 137.3 -> 132.05 (outward W): two sliders per floor, AC units (Morewood pano)
for vc in (135.90, 133.60):
    for row, ac in ((ROW_1, False), (ROW_2, True), (ROW_3, vc > 135)):
        window(W, W.s_at(vc), 1.20, row, ac=ac)
build_skin(W, [(W.s0, W.s1, STUCCO)], z_split=Z_DECK)
emit(W, "W")

W = WALLS["N_West"]            # u 236.25 -> 227.4 (outward N): onto the deck; brick pier at the NW corner
for uc in (233.30, 230.60):
    for row, ac in ((ROW_1, False), (ROW_2, uc > 232), (ROW_3, uc < 232)):
        if uc < 232 and row is ROW_1:
            continue                                            # patio door below (deck level)
        window(W, W.s_at(uc), 1.20, row, ac=ac)
window(W, W.s_at(235.20), 1.10, ROW_1)                          # deck-level window (review defect 2: the door is
window(W, W.s_at(235.20), 1.10, ROW_2)                          # on the wing's W outer face, not here)
window(W, W.s_at(235.20), 1.10, ROW_3)
# wide dark glazed opening at deck level near the W end (Apr 2023 pano, heading 132: u ~228-231): sliding patio door
door(W, W.s_at(229.65), 2.90, Z_DECK, ROW_1[1] - Z_DECK)
build_skin(W, [(W.s0, W.s_at(227.4 + PIER), STUCCO), (W.s_at(227.4 + PIER), W.s1, BRICK)], z_split=Z_DECK)
emit(W, "N")

# ================================================================== the wing's brick outer piers and N face
def stair_strip(W, sa, sb, z0, z1, bars=(19.05, 21.90), plain=(), glass_from=None):
    """full-height glazed stair strip between brick piers: hole z0..z1, dark glass (from glass_from, so a door can fill
    the foot), jambs, floor-line bars with dark spandrel panels over them, and plain transom bars"""
    W.holes.append((sa, sb, z0, z1))
    W.mb.rect_w(sa, sb, glass_from if glass_from is not None else z0, z1, G_W, 1, GLASS)
    jz = glass_from if glass_from is not None else z0
    for x0, x1 in ((sa, sa + 0.05), (sb - 0.05, sb)):
        W.db.box(x0, x1, G_W, G_W + 0.05, jz, z1, FRAME, "FLR")
    for z in sorted({z0, z1 - 0.05} | set(bars) | set(plain)):
        W.db.box(sa, sb, G_W, G_W + 0.05, z, z + 0.05, FRAME, "FTD")
    for zb in bars:
        W.db.box(sa + 0.05, sb - 0.05, G_W, G_W + 0.03, zb + 0.05, zb + 0.50, BRONZE, "F")


W = WALLS["WingW_Out"]         # v 141.3 -> 137.3 (outward W): full-height glazed stair strip (Street View 2020 / 2023)
# Deck entrance (review defect 2; Apr 2023 pano m7FAWmiFNn91NBBHNvdQLw, heading 132, fov 20): a glazed door at deck
# level at the foot of the stair strip, under a flat dark canopy spanning the strip and the brick pier S of it.
sa, sb = W.s_at(139.80), W.s_at(139.00)
D_TOP = Z_DECK + 2.20
stair_strip(W, sa, sb, Z_DECK, 24.60, plain=(D_TOP,), glass_from=D_TOP)
door(W, (sa + sb) / 2, sb - sa, Z_DECK, D_TOP - Z_DECK, single=True, hole=False)
build_skin(W, [(W.s0, W.s1, BRICK)])
cn = MB()                                                       # flat metal canopy, ~2.0 x 1.2 m, over the door
cn.box(W.s_at(140.40), W.s_at(138.40), OFF, OFF + 1.20, D_TOP + 0.10, D_TOP + 0.27, BRONZE)
put(cn, "F_Canopy_Deck", "FACADE_W", W.M)
emit(W, "W")

# ================================================================== wing N face recess (review defect 1)
# Raw lidar: an open full-height recess u 242.3-244.1, 1.8 m deep (back face v 139.5). Google 3D top-down shows the
# coping notch, the N oblique a dark vertical glazed strip down it: a second stair, glazed like the W one. No grade door
# modelled (the Morewood Pl side at grade was not visible in any view reached).
W = WALLS["Notch_Back"]        # u 244.10 -> 242.30 (outward N)
sa, sb = W.s_at(243.70), W.s_at(242.70)
stair_strip(W, sa, sb, W.zg + 0.30 + 0.45, 24.60, plain=(Z_DECK,))
build_skin(W, [(W.s0, W.s1, BRICK)])
emit(W, "N")

for nm in ("WingW_Step", "WingE_Step", "WingE_Out", "Wing_N_E", "Wing_N_W", "Notch_E", "Notch_W"):
    W = WALLS[nm]
    build_skin(W, [(W.s0, W.s1, BRICK)])
    emit(W, SIDE[W.idx])

# ================================================================== W end (Morewood Ave): blank brick, "ΑΦ", wall lamp
W = WALLS["W_End"]             # v 132.05 -> 119.35 (outward W)
# grade-level details (review defect 3; 1079 Morewood Ave pano, Apr 2023, heading 98): beige panel service door near
# the SW corner (v ~120.3-121.5, head ~z 16.9) with a small wall light over it, a horizontal metal band at ~z 17.9 over
# v ~120.2-125.9, and a galvanised exhaust elbow out of the wall at v ~126-127, z ~17-18, turning down.
da, db_ = W.s_at(121.50), W.s_at(120.30)
zd0 = W.ground(da, db_, w=0.8, fn=min) + 0.05
W.holes.append((da, db_, zd0, 16.90))
W.mb.rect_w(da, db_, zd0, 16.90, G_W, 1, WHITE)
for x0, x1 in ((da, da + 0.06), (db_ - 0.06, db_)):                    # dark frame
    W.db.box(x0, x1, G_W, G_W + 0.05, zd0, 16.90, BRONZE, "FLR")
W.db.box(da, db_, G_W, G_W + 0.05, 16.84, 16.90, BRONZE, "FD")
for zp in (zd0 + 0.35, zd0 + 1.25, 16.45):                             # panel rails on the door
    W.db.box(da + 0.10, db_ - 0.10, G_W, G_W + 0.015, zp, zp + 0.04, WHITE, "FTD")
W.db.box(db_ - 0.25, db_ - 0.20, G_W + 0.015, G_W + 0.07, zd0 + 0.95, zd0 + 1.10, METAL, "FTDLR")   # handle
sc = (da + db_) / 2                                                   # small wall light over the door
W.db.box(sc - 0.10, sc + 0.10, OFF, OFF + 0.14, 17.05, 17.30, BRONZE, "FTDLR")
W.db.box(sc - 0.07, sc + 0.07, OFF + 0.03, OFF + 0.145, 17.08, 17.20, WHITE, "F")
W.db.box(W.s_at(125.90), W.s_at(120.20), OFF, OFF + 0.04, 17.85, 18.00, METAL, "FTDLR")             # metal band
se = W.s_at(126.50)                                                   # exhaust elbow: out of the wall, then down
W.db.cyl_w(se, 17.75, 0.12, OFF, OFF + 0.35, METAL, n=8, cap=False)
W.db.box(se - 0.18, se + 0.18, OFF, OFF + 0.03, 17.57, 17.93, METAL, "FTDLR")                       # wall flange
W.db.box(se - 0.11, se + 0.11, OFF + 0.24, OFF + 0.46, 17.10, 17.87, METAL, "FTDLR")                 # down leg
build_skin(W, [(W.s0, W.s1, BRICK)])
# stacked Greek letters high near the N end (Apr 2023 pano, heading 98, fov 12: "Α" over "Φ", lilac with white
# outline): ~0.8 m wide, z 20.0-21.65 (re-measured on the Apr 2023 pano against the wing's window rows: 61 px/m at
# 32 m, 92 px/m at 21 m), centre ~1.15 m from the NW corner. Panel in brick so only the letters show.
sign(W, "SIGN_1", 0.70, 1.60, 19.95, 21.75, "Α\nΦ", m=BRICK)
sl = W.s_at(119.75)                                                    # wall lamp near the SW corner, high
W.db.box(sl - 0.12, sl + 0.12, OFF, OFF + 0.10, 22.95, 23.25, BRONZE, "FTDLR")
W.db.box(sl - 0.03, sl + 0.03, OFF + 0.10, OFF + 0.35, 23.05, 23.12, BRONZE, "FTDLR")
W.db.box(sl - 0.12, sl + 0.12, OFF + 0.30, OFF + 0.50, 22.90, 23.05, WHITE, "FTDLR")
emit(W, "W")


# ================================================================== coping: light metal cap over every wall
cp = MB()


def gxyz(u, v, z):
    return Vector((*G(u, v), z))


def fq(P, N, m=METAL):
    cp.face_xyz(P, Vector(N), m)


for i in range(NP):
    W = WALLS[NAMES[i]]
    pw = PW.get(i, MS["COPING_W"])
    t, br = wall_top(i, W)
    tf = t if callable(t) else (lambda s_, _t=t: _t)
    sa = -(OFF + 0.04) if corner_convex(i) else -pw
    sb = W.L + ((OFF + 0.04) if corner_convex((i + 1) % NP) else pw)
    cuts = sorted({sa, sb} | {b for b in br if sa < b < sb})
    dz = 0.004 * (i % 2)
    for a, b in zip(cuts, cuts[1:]):
        zt = tf((a + b) / 2) + 0.12 + dz
        M = W.M
        fq([M @ V(a, -pw, zt), M @ V(b, -pw, zt), M @ V(b, OFF + 0.04, zt), M @ V(a, OFF + 0.04, zt)], (0, 0, 1))
        fq([M @ V(a, OFF + 0.04, zt - 0.16), M @ V(b, OFF + 0.04, zt - 0.16), M @ V(b, OFF + 0.04, zt),
            M @ V(a, OFF + 0.04, zt)], tuple(W.n))
        fq([M @ V(a, OFF, zt - 0.16), M @ V(b, OFF, zt - 0.16), M @ V(b, OFF + 0.04, zt - 0.16),
            M @ V(a, OFF + 0.04, zt - 0.16)], (0, 0, -1))
        fq([M @ V(a, -pw, zt - 0.05), M @ V(b, -pw, zt - 0.05), M @ V(b, -pw, zt), M @ V(a, -pw, zt)], tuple(-W.n))
    for b in br:                                       # step faces where the wing parapet rises
        zl, zh = Z_SKIN + 0.12 + dz, Z_PAR_SKIN + 0.12 + dz
        M = W.M
        sgn = 1 if tf(b + 0.01) < tf(b - 0.01) else -1
        fq([M @ V(b, -pw, zl), M @ V(b, OFF + 0.04, zl), M @ V(b, OFF + 0.04, zh), M @ V(b, -pw, zh)], tuple(W.t * sgn))
ob = bpy.data.objects.new("F_Coping", cp.mesh("F_Coping"))
coll("ROOFS").objects.link(ob)


# ================================================================== roof trim (world coords)
def gbox(u0, u1, v0, v1, z0, z1, m, mb, sides="SNEWTD"):
    P = {k: gxyz(u, v, 0) for k, (u, v) in {"a": (u0, v0), "b": (u1, v0), "c": (u1, v1), "d": (u0, v1)}.items()}
    def q(p, z): return Vector((p.x, p.y, z))
    nu = Vector((MS["_c"], MS["_s"], 0))       # +u in world
    nv = Vector((-MS["_s"], MS["_c"], 0))      # +v in world
    if "T" in sides: mb.face_xyz([q(P["a"], z1), q(P["b"], z1), q(P["c"], z1), q(P["d"], z1)], Vector((0, 0, 1)), m)
    if "D" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["c"], z0), q(P["d"], z0)], Vector((0, 0, -1)), m)
    if "S" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["b"], z1), q(P["a"], z1)], -nv, m)
    if "N" in sides: mb.face_xyz([q(P["d"], z0), q(P["c"], z0), q(P["c"], z1), q(P["d"], z1)], nv, m)
    if "W" in sides: mb.face_xyz([q(P["a"], z0), q(P["d"], z0), q(P["d"], z1), q(P["a"], z1)], -nu, m)
    if "E" in sides: mb.face_xyz([q(P["b"], z0), q(P["c"], z0), q(P["c"], z1), q(P["b"], z1)], nu, m)


rt = MB()
# dark hood caps on the two brick vent stacks (top-down / N 3D: dark hooded boxes), within their lidar tops
for nm, u0, u1, v0, v1, ztop, _m in MS["ROOF_BOXES"]:
    if nm.startswith("M_Roof_Vent"):
        gbox(u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, ztop - 0.14, ztop + 0.02, BRONZE, rt)
    else:   # W bulkhead: white box, the sloped glazed top read as a dark glass band on its long faces
        gbox(u0 + 0.10, u1 - 0.10, v0 + 0.15, v1 - 0.15, ztop, ztop + 0.01, GLASS, rt, "T")
# chimney stone cap (1 cm over the massing top)
_, cu0, cu1, cv0, cv1, ctop = CHIMNEY
gbox(cu0 - 0.05, cu1 + 0.05, cv0 - 0.05, cv1 + 0.05, ctop - 0.10, ctop + 0.01, CONC, rt)
# vent pipes (lidar: (241.1, 126.6) and (244.9, 126.6), top z 26.2) and the small box on the SE bay (255.6, 119.6, 26.0)
for pu in (241.10, 244.90):
    gbox(pu - 0.08, pu + 0.08, 126.52, 126.68, Z_ROOF, 26.20, METAL, rt, "SNEWT")
gbox(255.35, 255.90, 119.30, 119.85, Z_ROOF, 26.00, METAL, rt, "SNEWT")
# roof hatch next to the bulkhead
gbox(232.40, 233.30, 123.40, 124.30, Z_ROOF, Z_ROOF + 0.35, METAL, rt)
ob = bpy.data.objects.new("F_Roof_detail", rt.mesh("F_Roof_detail"))
coll("ROOF_DETAIL").objects.link(ob)
ob["cm_collide"] = 0


# ================================================================== NW deck (brick plinth, concrete slab, white rails)
# Lidar: flat returns p5-p50 16.20-16.30 over u 225-236, v 132-141.5 (the notch W of the wing) and u 224-231,
# v 141.3-145 (a strip N of it); DEM under it 14.5-14.8 (interpolated), falling to 13.7-14.2 toward Morewood Ave.
# Street View: brick plinth ~1.5 m over the lawn, white picket railings, steps down at its NW end.
tm, rl = MB(), MB()
DECK = [(225.00, 132.05 + OFF), (236.25 - OFF, 132.05 + OFF), (236.25 - OFF, 137.30 - OFF), (235.65 - OFF, 137.30 - OFF),
        (235.65 - OFF, 141.30), (231.00, 141.30), (231.00, 145.00), (224.00, 145.00), (224.00, 141.50),
        (225.00, 141.50)]
zg_deck = min(gz_uv(u, v) for u, v in DECK) - 0.30
lo = [gxyz(u, v, zg_deck) for u, v in DECK]
hi = [gxyz(u, v, Z_DECK) for u, v in DECK]
mid = [gxyz(u, v, Z_DECK - 0.15) for u, v in DECK]
for a, b, c in ear_clip(DECK):
    tm.face_xyz([hi[a], hi[b], hi[c]], Vector((0, 0, 1)), CONC)
nd = len(DECK)
for i in range(nd):
    j = (i + 1) % nd
    e = hi[j] - hi[i]
    n = Vector((e.y, -e.x, 0)).normalized()
    tm.face_xyz([lo[i], lo[j], mid[j], mid[i]], n, BRICK)
    tm.face_xyz([mid[i], mid[j], hi[j], hi[i]], n, CONC)                 # slab edge

# stair from the N strip's W edge (v 142.3-143.9): an upper flight W to a landing, then a short flight turning N down
# to the Morewood Pl walk (review defect 5: Apr 2023 pano, headings 132-140, and Google top-down; the lidar here is
# tree canopy only, so the landing height comes from the DEM: lawn ~13.2 at the foot, 5 risers)
ST_V0, ST_V1, ST_U = 142.30, 143.90, 224.00
RISE = 0.174
n1 = 12                                                          # upper flight risers, deck to landing
zL = Z_DECK - n1 * RISE
L1 = ST_U - (n1 - 1) * 0.30                                      # landing E edge (foot of the upper flight)
L0 = L1 - 1.60
zfoot = gz_uv((L0 + L1) / 2, ST_V1 + 1.8)
n2 = max(2, round((zL - zfoot) / 0.17))
rise2 = (zL - zfoot) / n2
z_st0 = min(gz_uv(u, v) for u in (L0, (L0 + ST_U) / 2, ST_U) for v in (ST_V0, ST_V1, ST_V1 + 0.3 * n2)) - 0.30
for k in range(n1 - 1):
    ua, ub = ST_U - (k + 1) * 0.30, ST_U - k * 0.30
    gbox(ua, ub, ST_V0, ST_V1, z_st0, Z_DECK - (k + 1) * RISE, CONC, tm, "SNEWT")
gbox(L0, L1, ST_V0, ST_V1, z_st0, zL, CONC, tm, "SNEWT")         # landing
for k in range(n2 - 1):
    va, vb = ST_V1 + k * 0.30, ST_V1 + (k + 1) * 0.30
    gbox(L0, L1, va, vb, z_st0, zL - (k + 1) * rise2, CONC, tm, "SNEWT")
v_bot = ST_V1 + (n2 - 1) * 0.30
n_r, rise, zbot, u_bot = n1 + n2, RISE, zfoot, L0                # report


def rail_line(u0, v0, u1, v1, zb0, zb1, h=1.07, pick=0.12):
    """white picket railing (Street View): top rail, bottom rail, square pickets every `pick` m, posts every ~1.8 m"""
    A, B = gxyz(u0, v0, 0), gxyz(u1, v1, 0)
    d = B - A
    L = d.length
    t = d / L
    n = Vector((t.y, -t.x, 0))

    def bx(p, hw, hd, z0, z1):
        c = [p + t * sx * hw + n * sy * hd for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(4):
            a_, b_ = c[k], c[(k + 1) % 4]
            nn = ((a_ + b_) / 2 - p)
            rl.face_xyz([a_ + Vector((0, 0, z0)), b_ + Vector((0, 0, z0)), b_ + Vector((0, 0, z1)),
                         a_ + Vector((0, 0, z1))], nn, WHITE)
    for zo, hh in ((h - 0.05, 0.05), (0.08, 0.04)):                       # rails
        for sgn in (1, -1):
            P = [A + n * 0.025 * sgn + Vector((0, 0, zb0 + zo)), B + n * 0.025 * sgn + Vector((0, 0, zb1 + zo)),
                 B + n * 0.025 * sgn + Vector((0, 0, zb1 + zo + hh)), A + n * 0.025 * sgn + Vector((0, 0, zb0 + zo + hh))]
            rl.face_xyz(P, n * sgn, WHITE)
        rl.face_xyz([A - n * 0.025 + Vector((0, 0, zb0 + zo + hh)), B - n * 0.025 + Vector((0, 0, zb1 + zo + hh)),
                     B + n * 0.025 + Vector((0, 0, zb1 + zo + hh)), A + n * 0.025 + Vector((0, 0, zb0 + zo + hh))],
                    Vector((0, 0, 1)), WHITE)
    k = max(1, round(L / pick))
    for j in range(k + 1):
        f = j / k
        zb = zb0 + (zb1 - zb0) * f
        post = j % max(1, round(1.8 / pick)) == 0 or j == k
        bx(A + d * f, 0.04 if post else 0.012, 0.04 if post else 0.012, zb, zb + h)


rail_line(227.40 - OFF, 132.05 + OFF + 0.03, 225.05, 132.05 + OFF + 0.03, Z_DECK, Z_DECK)      # S edge, off the NW corner
rail_line(225.05, 132.20, 225.05, 141.45, Z_DECK, Z_DECK)                                     # W edge (Morewood Ave)
rail_line(225.05, 141.45, 224.05, 141.45, Z_DECK, Z_DECK)
rail_line(224.05, 141.55, 224.05, ST_V0 - 0.05, Z_DECK, Z_DECK)                                # strip W edge, stair gap
rail_line(224.05, ST_V1 + 0.05, 224.05, 144.95, Z_DECK, Z_DECK)
rail_line(224.05, 144.95, 230.95, 144.95, Z_DECK, Z_DECK)                                     # N edge (Morewood Pl)
rail_line(230.95, 144.95, 230.95, 141.25, Z_DECK, Z_DECK)
rail_line(230.95, 141.25, 235.65 - OFF - 0.03, 141.25, Z_DECK, Z_DECK)
rail_line(ST_U, ST_V0 + 0.05, L1, ST_V0 + 0.05, Z_DECK, zL + RISE, h=0.95, pick=0.6)           # upper flight handrails
rail_line(ST_U, ST_V1 - 0.05, L1, ST_V1 - 0.05, Z_DECK, zL + RISE, h=0.95, pick=0.6)
rail_line(L1, ST_V0 + 0.05, L0 + 0.05, ST_V0 + 0.05, zL, zL, h=0.95, pick=0.6)                 # landing S and W
rail_line(L0 + 0.05, ST_V0 + 0.05, L0 + 0.05, ST_V1, zL, zL, h=0.95, pick=0.6)
rail_line(L0 + 0.05, ST_V1, L0 + 0.05, v_bot, zL, zfoot + rise2, h=0.95, pick=0.6)             # lower flight
rail_line(L1 - 0.05, ST_V1, L1 - 0.05, v_bot, zL, zfoot + rise2, h=0.95, pick=0.6)

ob = bpy.data.objects.new("F_Deck", tm.mesh("F_Deck"))
coll("DECK").objects.link(ob)
ob = bpy.data.objects.new("F_Deck_rails", rl.mesh("F_Deck_rails"))
coll("RAIL_DETAIL").objects.link(ob)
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
print("STAIR", n_r, round(rise, 3), round(zbot, 2), round(u_bot, 2), "DECK_BASE", round(zg_deck, 2))
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" and not o.name.startswith("SIGN_")
                           for m in o.data.materials}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
