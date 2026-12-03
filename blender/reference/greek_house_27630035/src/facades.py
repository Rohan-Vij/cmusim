# Greek house OSM way/27630035 (Alpha Epsilon Pi S half / Sigma Alpha Epsilon N half, 1085 Morewood Ave) facades, terraces
# and roof trim for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630035.blend \
#       --python blender/reference/greek_house_27630035/src/facades.py
# 1. re-execs massing.py (rebuilds GREEK_HOUSE_27630035_MASSING; no verify / save), 2. rebuilds every other child
# collection of GREEK_HOUSE_27630035, 3. box UVs, 4. lidar check, save.
# Every wall gets a skin OFF proud of its massing wall (red brick or tan stucco) with recessed openings, so the massing
# stays the shadow / collider source and the roof fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Apr 2023, Morewood Ave pano "1085" at (40.444982, -79.942863), heading 113: the wing head-on. Two blank
#     red-brick stair towers with a dark coping, a plain tan stucco recess between them; the long block's W faces tan
#     stucco with a red-brick pier at the far corners; raised terraces on brick plinths with light pipe railings.
#   Street View Apr 2023, Morewood Ave pano "1060" at (40.444904, -79.942911), heading 85: S half. "ΣΑΕ" vertical gold/blue
#     letters high on the N tower's W face near its N edge with a crest below; the dark AEPi crest panel low on the S
#     tower's W face near its S edge; a dark flat canopy in the re-entrant corner S of the S tower over the AEPi door; the
#     S part's W face has three dark-bronze two-pane sliders per floor (window AC units in most), brick pier at the corner.
#   Street View Apr 2023, Morewood Ave pano at (40.445058, -79.942818), heading 125: N half. Same three windows per upper
#     floor; on the ground floor a wide dark-framed storefront (5 lights + transom) behind the deck, the SAE door under a
#     dark flat canopy "1085" next to the N tower, a small "ΣΑΕ" + crest on the tower; the N deck's stair runs down N
#     along the plinth; a white vent grille in the plinth.
#   Street View Nov 2024, Forbes Ave pano at (40.444545, -79.942593), heading 15: S end, red brick, "ΑΕΠ" stacked
#     vertically near the W corner (s 0.6-1.35 m, z 18.6-21.7); the E flue rises above the roof at the right.
#   Street View Nov 2020, E lot pano at (40.444814, -79.942365), heading 295 (5 m off the wall, window columns measured
#     with a rectilinear model and re-anchored on the chase edges): three rows of white-framed two-pane sliders, AC units
#     in some, a brick chase with a stainless flue pipe running up it and above the roof, two galvanised round exhaust
#     hoods on the ground floor, meters, AC condensers.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -22.7 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "greek_house_27630035", "GREEK_HOUSE_27630035"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, PLAN, CHASE = MS["G"], MS["PLAN"], MS["CHASE"]
Z_ROOF, Z_PARAPET, Z_WPAR, PAR_W, WPAR_W = MS["Z_ROOF"], MS["Z_PARAPET"], MS["Z_WPAR"], MS["PAR_W"], MS["WPAR_W"]

# ---- levels (NOTES.md "Facades"): terrace decks = first floor; window rows measured per side ----
Z_DECK_S, Z_DECK_N = 15.05, 15.00      # deck surfaces = first floor: lidar DSM flat 14.95-15.10 over both terraces
# window rows: E lot pano (ground 16.2-17.1, mid 18.8-19.8, top 21.6-22.8) and the Morewood panos scaled on the towers
# (mid 19.3-20.4, top 21.8-23.0), averaged; floors ~15.05 / 18.0 / 20.9, sills ~1.0-1.25 above them
ROW_EG, ROW_EM, ROW_ET = (16.30, 17.35), (19.05, 20.15), (21.80, 22.90)
ROW_WG, ROW_WM, ROW_WT = ROW_EG, ROW_EM, ROW_ET
OFF, G_W = 0.12, 0.02                  # skin plane / glass plane, w outward of the massing wall (0.10 reveal)

BRICK, STUCCO, GLASS = "MAT_BrickRed", "MAT_StuccoTan", "MAT_GlassDark"
BRONZE, WHITE, METAL, CONC = "MAT_DarkBronze", "MAT_WhitePanel", "MAT_MetalPanel", "MAT_Concrete"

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


mat(STUCCO, (0.52, 0.42, 0.29), 0.9)                       # linear; tan / beige EIFS stucco panels (Street View 2023), new name
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared with Alumni House)
mat(BRONZE, (0.12, 0.10, 0.08), 0.45, 0.6)                # dark bronze window frames, storefront, canopies, coping (shared)
mat(WHITE, (0.88, 0.88, 0.85), 0.6)                       # white window frames (E side), AC units, vent grille (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # deck slabs, stair treads, sills (shared)
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)             # crest panels (sign nodes only, shared)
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

    def cyl_z(s, sc, wc, r, z0, z1, m, n=8, cap=True):
        """vertical n-gon prism (flue pipe)"""
        P = [(sc + r * math.cos(2 * math.pi * (k + 0.5) / n), wc + r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
        for k in range(n):
            a, b = P[k], P[(k + 1) % n]
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
                   ((a[0] + b[0]) / 2 - sc, (a[1] + b[1]) / 2 - wc, 0), m)
        if cap:
            s.face([(p[0], p[1], z1) for p in P], (0, 0, 1), m)

    def bar(s, s0, z0, s1, z1, w0, w1, h, m):
        """sloped bar in the s-z plane: bottom edge (s0, z0)-(s1, z1), height h, w0..w1 (stair rails, stringers)"""
        A, B, C, D = (s0, z0), (s1, z1), (s1, z1 + h), (s0, z0 + h)
        ds, dz = s1 - s0, z1 - z0
        s.face([(p[0], w1, p[1]) for p in (A, B, C, D)], (0, 1, 0), m)
        s.face([(p[0], w0, p[1]) for p in (A, B, C, D)], (0, -1, 0), m)
        for P, Q in ((A, B), (C, D)):
            nz = 1 if P is C else -1
            s.face([(P[0], w0, P[1]), (Q[0], w0, Q[1]), (Q[0], w1, Q[1]), (P[0], w1, P[1])], (-dz * nz, 0, ds * nz), m)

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
    H = [h for h in holes if h[0] >= s0 - 1e-6 and h[1] <= s1 + 1e-6]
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
    for h in H:
        a, b, za, zb = h[:4]
        mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not (len(h) > 4 and h[4]):          # review fix: a window's sill top covers its bottom reveal (no z-fight)
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)


# ------------------------------------------------------------------ openings
def window(W, sc, width, row, frame, ac=False, sill=CONC):
    """punched two-pane horizontal slider: hole, dark glass, frame + meeting stile, sill, optional window AC unit"""
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh, True))     # no bottom reveal: the sill top below covers it
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    fw, d = 0.05, 0.05
    W.db.box(a, b, G_W, G_W + d, zh - fw, zh, frame, "FD")
    W.db.box(a, b, G_W, G_W + d, za, za + fw, frame, "FT")
    W.db.box(a, a + fw, G_W, G_W + d, za, zh, frame, "FR")
    W.db.box(b - fw, b, G_W, G_W + d, za, zh, frame, "FL")
    W.db.box(sc - 0.03, sc + 0.03, G_W, G_W + d + 0.01, za + fw, zh - fw, frame, "FLR")     # meeting stiles
    W.mb.box(a - 0.04, b + 0.04, 0.0, OFF + 0.04, za - 0.06, za, sill, "FTLR")
    if ac:                                     # window unit in the left pane, on the sill, sticking out ~0.3 m
        W.db.box(a + 0.08, a + 0.08 + 0.58, G_W, OFF + 0.32, za, za + 0.40, WHITE, "FTDLR")
        for k in range(4):                     # louvre ribs on the face
            z = za + 0.08 + k * 0.08
            W.db.box(a + 0.12, a + 0.62, OFF + 0.32, OFF + 0.335, z, z + 0.03, METAL, "FTD")


def door(W, sc, width, zs, height, leaf=BRONZE, glazed=True):
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs + 0.01, zt))     # review fix: threshold 1 cm over the deck (was coplanar with the slab)
    W.mb.rect_w(a, b, zs, zt, G_W, 1, leaf)
    if glazed:
        W.db.box(a + 0.12, b - 0.12, G_W, G_W + 0.01, zs + 0.35, zt - 0.15, GLASS, "F")
    W.db.box(a + 0.08, a + 0.12, G_W + 0.01, G_W + 0.07, zs + 0.95, zs + 1.15, METAL, "FTDLR")    # pull
    return a, b


def storefront(W, a, b, zs, zt, n, z_tr):
    """ground-floor glazed wall: n bays of dark-bronze framed glass with a transom bar at z_tr"""
    W.holes.append((a, b, zs + 0.01, zt))     # review fix: sill 1 cm over the deck (was coplanar with the slab)
    W.mb.rect_w(a, b, zs, zt, G_W, 1, GLASS)
    fw, d = 0.06, 0.08
    W.db.box(a, b, G_W, G_W + d, zt - fw, zt, BRONZE, "FD")
    W.db.box(a, b, G_W, G_W + d, zs, zs + 0.15, BRONZE, "FT")
    W.db.box(a, b, G_W, G_W + d, z_tr - 0.04, z_tr + 0.04, BRONZE, "FTD")
    for k in range(n + 1):
        x = a + (b - a) * k / n
        W.db.box(max(a, x - fw / 2), min(b, x + fw / 2), G_W, G_W + d, zs, zt, BRONZE, "FLR")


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


def tower_front(i):
    (ua, va), (ub, vb) = PLAN[i], PLAN[(i + 1) % NP]
    return ua <= 228.0 and ub <= 228.0


def wall_top(i, W):
    """skin top: parapet coping line; the stair towers' W front strip (0.5 m) rises to Z_WPAR"""
    if tower_front(i):
        return Z_WPAR, ()
    (ua, va), (ub, vb) = PLAN[i], PLAN[(i + 1) % NP]
    if va == vb and min(ua, ub) <= 226.31 and abs(ub - ua) > 2:        # tower side faces (S tower S, N tower N)
        sb = W.s_at(226.30 + WPAR_W)
        lo = min(W.s_at(226.30), sb)
        hi = max(W.s_at(226.30), sb)
        return (lambda s_: Z_WPAR if lo - OFF - 1e-6 <= s_ <= hi + 1e-6 else Z_PARAPET), (sb,)
    return Z_PARAPET, ()


WALLS = {}
NAMES = {0: "S_End", 1: "E1", 2: "E1_ret", 3: "E2", 4: "E2_ret", 5: "E3", 6: "E3_ret", 7: "E4", 8: "N_End",
         9: "W_N", 10: "TowerN_N", 11: "TowerN_W", 12: "Recess_N", 13: "Recess_back", 14: "Recess_S",
         15: "TowerS_W", 16: "TowerS_S", 17: "W_S"}
SIDE = {0: "S", 1: "E", 2: "E", 3: "E", 4: "E", 5: "E", 6: "E", 7: "E", 8: "N", 9: "W", 10: "W", 11: "W", 12: "W",
        13: "W", 14: "W", 15: "W", 16: "W", 17: "W"}
for i in range(NP):
    W = Wall(NAMES[i], PLAN[i], PLAN[(i + 1) % NP])
    W.idx = i
    W.s0, W.s1 = ext(i)
    W.s1 += W.L
    W.zg = W.ground(w=1.0) - 0.30
    WALLS[NAMES[i]] = W


def build_skin(W, segments):
    """segments: [(s_a, s_b, material)] covering W.s0..W.s1 (in order)"""
    t, br = wall_top(W.idx, W)
    for a, b, m in segments:
        skin(W.mb, a, b, W.zg, t, W.holes, m, OFF, G_W, br)


# ================================================================== E side (brick, white sliders, AC units)
# window columns (v centre, width), measured on the E lot pano (see header); rows ROW_E*
E_UPPER = {"E1": [(70.40, 1.00)],
           "E2": [(74.95, 1.10), (77.43, 1.06), (78.80, 1.10), (80.85, 1.00)],
           "E3": [(85.30, 1.10), (87.73, 1.15), (89.26, 1.20), (92.00, 1.20)],
           "E4": [(94.30, 1.00), (96.90, 1.00)]}
E_GROUND = {"E1": [(70.40, 1.00)],
            "E2": [(73.00, 1.00), (75.87, 1.27), (78.57, 1.21), (80.85, 1.00)],
            "E3": [(85.35, 1.16), (88.13, 1.33), (91.16, 1.44)],
            "E4": [(94.30, 1.00), (96.90, 1.00)]}
E_AC = {("T", 77.43), ("T", 78.80), ("T", 92.00), ("M", 78.80), ("M", 80.85), ("M", 85.30), ("T", 70.40), ("M", 96.90)}

for nm in ("E1", "E2", "E3", "E4"):
    W = WALLS[nm]
    for vc, wd in E_UPPER[nm]:
        window(W, W.s_at(vc), wd, ROW_ET, WHITE, ac=("T", vc) in E_AC, sill=BRICK)
        window(W, W.s_at(vc), wd, ROW_EM, WHITE, ac=("M", vc) in E_AC, sill=BRICK)
    for vc, wd in E_GROUND[nm]:
        window(W, W.s_at(vc), wd, ROW_EG, WHITE, sill=BRICK)
    if nm == "E3":   # the chase covers v 82.0-84.6: skin either side of it
        build_skin(W, [(W.s0, W.s_at(CHASE[3]) - OFF, BRICK), (W.s_at(CHASE[4]) + OFF, W.s1, BRICK)])
    else:
        build_skin(W, [(W.s0, W.s1, BRICK)])

# galvanised round exhaust hoods on the ground floor (E lot pano: v ~73.6 on E2, ~93.4 on E4, centre z ~17.9)
for nm, vc in (("E2", 73.55), ("E4", 93.45)):
    W = WALLS[nm]
    W.db.cyl_w(W.s_at(vc), 17.90, 0.42, OFF, OFF + 0.95, METAL)
    W.db.box(W.s_at(vc) - 0.50, W.s_at(vc) + 0.50, OFF, OFF + 0.04, 17.38, 18.42, METAL, "FTDLR")   # wall flange
# meter boxes and conduits (E lot pano: two grey meter cabinets at ~1.5 m)
for nm, vc in (("E2", 76.90), ("E3", 90.20)):
    W = WALLS[nm]
    sc = W.s_at(vc)
    W.db.box(sc - 0.30, sc + 0.30, OFF, OFF + 0.22, 15.30, 16.10, METAL, "FTDLR")
    W.db.box(sc + 0.15, sc + 0.22, OFF, OFF + 0.07, 16.10, 20.60, METAL, "FLR")
for nm in ("E1_ret", "E2_ret", "E3_ret"):
    W = WALLS[nm]
    build_skin(W, [(W.s0, W.s1, BRICK)])

# the brick chase (ground to 25.92) with the stainless flue pipe up its face and above the roof
_, cu0, cu1, cv0, cv1, ctop = CHASE
for nm, a, b in (("Chase_S", (cu0 + 0.15, cv0), (cu1, cv0)), ("Chase_E", (cu1, cv0), (cu1, cv1)),
                 ("Chase_N", (cu1, cv1), (cu0 + 0.15, cv1))):
    W = Wall(nm, a, b)
    W.s0 = OFF if nm == "Chase_S" else -OFF
    W.s1 = W.L + (OFF if nm != "Chase_N" else -OFF)
    zg = W.ground(w=1.0) - 0.30
    skin(W.mb, W.s0, W.s1, zg, ctop - 0.06, [], BRICK, OFF, G_W)
    if nm == "Chase_E":
        sc = W.L / 2
        W.db.cyl_z(sc, OFF + 0.20, 0.17, zg + 0.3, ctop + 0.30, METAL)          # flue, 0.35 m dia, to 26.22
        W.db.cyl_z(sc, OFF + 0.20, 0.22, ctop + 0.22, ctop + 0.32, METAL)       # rain cap
        for z in (17.0, 19.5, 22.0, 24.5):                                        # wall brackets
            W.db.box(sc - 0.05, sc + 0.05, OFF, OFF + 0.05, z, z + 0.08, METAL, "FTDLR")
    emit(W, "E")
WS_ = Wall("Chase_cap", (cu0 + 0.15, cv0), (cu1, cv0))
WS_.db.box(0.0, WS_.L + OFF + 0.03, -(cv1 - cv0) - OFF - 0.03, OFF + 0.03, ctop - 0.06, ctop + 0.02, BRONZE, "TDFBR")
put(WS_.db, "F_Chase_cap", "ROOFS", WS_.M)

# ================================================================== S and N ends (brick; window column assumed)
W = WALLS["S_End"]   # u 235.25 -> 247.95 (outward S)
# review fix: no windows. The Forbes pano (Nov 2024, heading 25) sees the whole wall E of the tree and above it, and the
# Google 3D S oblique shows the S end blank brick but for the "AEP" letters; the assumed column at u 244.6 is gone.
build_skin(W, [(W.s0, W.s1, BRICK)])
sign(W, "SIGN_5", 0.60, 1.35, 18.60, 21.70, "Α\nΕ\nΠ", m=BRICK)          # "ΑΕΠ" stacked (Forbes pano Nov 2024)

W = WALLS["N_End"]   # u 248.45 -> 235.95 (outward N)
for row in (ROW_EG, ROW_EM, ROW_ET):
    window(W, W.s_at(240.00), 1.00, row, WHITE, sill=BRICK)
build_skin(W, [(W.s0, W.s1, BRICK)])

# ================================================================== W side (Morewood Ave)
# S part W face: tan stucco with a red brick pier at the S corner (v 67.85-68.45); three bronze sliders per floor
W = WALLS["W_S"]     # v 76.6 -> 67.85 (outward W)
for vc in (75.10, 72.60, 70.10):
    window(W, W.s_at(vc), 1.20, ROW_WT, BRONZE, ac=vc != 70.10, sill=BRONZE)
    window(W, W.s_at(vc), 1.20, ROW_WM, BRONZE, ac=vc != 72.60, sill=BRONZE)
    window(W, W.s_at(vc), 1.20, ROW_WG, BRONZE, sill=BRONZE)
sp = W.s_at(68.45)
build_skin(W, [(W.s0, sp, STUCCO), (sp, W.s1, BRICK)])

# N part W face: brick pier at the N corner (v 98.2-98.8), stucco; storefront + SAE door on the deck
W = WALLS["W_N"]     # v 98.8 -> 91.1 (outward W)
for vc in (96.95, 94.85, 92.75):
    window(W, W.s_at(vc), 1.20, ROW_WT, BRONZE, ac=vc != 94.85, sill=BRONZE)
    window(W, W.s_at(vc), 1.20, ROW_WM, BRONZE, ac=vc != 96.95, sill=BRONZE)
storefront(W, W.s_at(97.90), W.s_at(93.30), Z_DECK_N, Z_DECK_N + 2.50, 5, Z_DECK_N + 2.10)
door(W, W.s_at(91.95), 1.00, Z_DECK_N, 2.25)
sp = W.s_at(98.20)
build_skin(W, [(W.s0, sp, BRICK), (sp, W.s1, STUCCO)])
# SAE canopy over the door: dark flat slab from the wall to u 234.0, v 91.1-93.4, "1085" on its W fascia (SIGN_6)
cn = MB()
ca, cb = W.s_at(93.40), W.s_at(91.10) - OFF
cn.box(ca, cb, OFF, 1.95, Z_DECK_N + 2.55, Z_DECK_N + 2.80, BRONZE)
put(cn, "F_Canopy_SAE", "FACADE_W", W.M)
sign(W, "SIGN_6", ca + 0.55, ca + 1.45, Z_DECK_N + 2.58, Z_DECK_N + 2.77, "1085", m=BRONZE, d=0.02, w0=1.95)

# stair towers: blank brick, the tall stair slot on the S tower's S face near its W corner
W = WALLS["TowerS_S"]  # u 226.3 -> 235.25 (outward S)
slot = (W.s_at(226.75), W.s_at(227.00), Z_DECK_S + 0.60, 23.60)
W.holes.append(slot)
W.mb.rect_w(slot[0], slot[1], slot[2], slot[3], G_W, 1, GLASS)
W.db.box(slot[0], slot[1], G_W, G_W + 0.04, slot[2], slot[2] + 0.04, BRONZE, "FT")
for k in range(1, 5):                                     # horizontal glazing bars in the slot
    z = slot[2] + (slot[3] - slot[2]) * k / 5
    W.db.box(slot[0], slot[1], G_W, G_W + 0.04, z - 0.02, z + 0.02, BRONZE, "FTD")
door(W, W.s_at(234.05), 1.00, Z_DECK_S, 2.25)             # AEPi door onto the S deck
build_skin(W, [(W.s0, W.s1, BRICK)])
cn = MB()                                                 # AEPi canopy: dark flat slab, u 232.6-235.25, out 1.6 m
cn.box(W.s_at(232.60), W.s_at(235.25) - OFF, OFF, 1.60, Z_DECK_S + 2.55, Z_DECK_S + 2.80, BRONZE)
put(cn, "F_Canopy_AEPi", "FACADE_W", W.M)

W = WALLS["TowerN_N"]  # u 235.95 -> 226.3 (outward N)
build_skin(W, [(W.s0, W.s1, BRICK)])

W = WALLS["TowerS_W"]  # v 83.2 -> 76.6 (outward W)
build_skin(W, [(W.s0, W.s1, BRICK)])
sign(W, "SIGN_4", W.L - 1.30, W.L - 0.55, 15.70, 17.15, "ΑΕΠ")   # AEPi crest panel (dark)
W.db.box(W.L - 2.4, W.L - 2.2, OFF, OFF + 0.15, 17.95, 18.20, BRONZE)               # wall lamp

W = WALLS["TowerN_W"]  # v 91.1 -> 85.0 (outward W)
build_skin(W, [(W.s0, W.s1, BRICK)])
sign(W, "SIGN_1", 0.40, 1.10, 18.50, 21.30, "Σ\nΑ\nΕ", m=BRICK)                     # vertical gold/blue letters
sign(W, "SIGN_2", 0.35, 1.15, 16.85, 17.15, "ΣΑΕ", m=BRICK)     # small letters over the crest
sign(W, "SIGN_3", 0.40, 1.10, 15.75, 16.75, "(Sigma Alpha Epsilon crest)")
W.db.box(2.2, 2.4, OFF, OFF + 0.15, 17.95, 18.20, BRONZE)                           # wall lamp

for nm in ("Recess_N", "Recess_back", "Recess_S"):
    W = WALLS[nm]
    build_skin(W, [(W.s0, W.s1, STUCCO)])

for nm, W in WALLS.items():
    emit(W, SIDE[W.idx])


# ================================================================== coping: dark metal cap over every parapet
cp = MB()


def gxyz(u, v, z):
    return Vector((*G(u, v), z))


def fq(P, N, m=BRONZE):
    cp.face_xyz(P, Vector(N), m)


for i in range(NP):
    W = WALLS[NAMES[i]]
    (ua, va), (ub, vb) = PLAN[i], PLAN[(i + 1) % NP]
    pw = (WPAR_W if tower_front(i) else PAR_W) + 0.01    # review fix: coping back face 1 cm off the parapet's inner face
    t, br = wall_top(i, W)
    tf = t if callable(t) else (lambda s_, _t=t: _t)
    sa = -(OFF + 0.04) if corner_convex(i) else -pw
    sb = W.L + ((OFF + 0.04) if corner_convex((i + 1) % NP) else pw)
    cuts = sorted({sa, sb} | {b for b in br if sa < b < sb})
    dz = 0.004 * (i % 2)
    for a, b in zip(cuts, cuts[1:]):
        zt = tf((a + b) / 2) + 0.03 + dz
        M = W.M
        P = [M @ V(a, -pw, zt), M @ V(b, -pw, zt), M @ V(b, OFF + 0.04, zt), M @ V(a, OFF + 0.04, zt)]
        fq(P, (0, 0, 1))
        F = [M @ V(a, OFF + 0.04, zt - 0.16), M @ V(b, OFF + 0.04, zt - 0.16), M @ V(b, OFF + 0.04, zt),
             M @ V(a, OFF + 0.04, zt)]
        fq(F, tuple(W.n))
        fq([M @ V(a, OFF, zt - 0.16), M @ V(b, OFF, zt - 0.16), M @ V(b, OFF + 0.04, zt - 0.16),
            M @ V(a, OFF + 0.04, zt - 0.16)], (0, 0, -1))
        Bk = [M @ V(a, -pw, zt - 0.05), M @ V(b, -pw, zt - 0.05), M @ V(b, -pw, zt), M @ V(a, -pw, zt)]
        fq(Bk, tuple(-W.n))
    # the raised tower strip's step faces (24.38 -> 24.82) on the tower side faces
    for b in br:
        zl, zh = Z_PARAPET + 0.03 + dz, Z_WPAR + 0.03 + dz
        M = W.M
        sgn = 1 if tf(b + 0.01) < tf(b - 0.01) else -1
        bs = b + 0.01 * sgn        # review fix: 1 cm off the tower parapet's inner face (was coplanar with it)
        fq([M @ V(bs, -pw, zl), M @ V(bs, OFF + 0.04, zl), M @ V(bs, OFF + 0.04, zh), M @ V(bs, -pw, zh)],
           tuple(W.t * sgn))
ob = bpy.data.objects.new("F_Coping", cp.mesh("F_Coping"))
coll("ROOFS").objects.link(ob)

# rooftop: louvred faces / fan rings on the two units (massing boxes) -> trim only
rt = MB()
for nm, u0, u1, v0, v1, ztop in MS["RTU"][:4]:
    if not nm.startswith("M_RTU"):
        continue
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    for k in range(8):                                    # fan guard ring on top
        a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
        r0, r1 = 0.45, 0.55
        P = [gxyz(uc + r0 * math.cos(a0), vc + r0 * math.sin(a0), ztop + 0.02),
             gxyz(uc + r1 * math.cos(a0), vc + r1 * math.sin(a0), ztop + 0.02),
             gxyz(uc + r1 * math.cos(a1), vc + r1 * math.sin(a1), ztop + 0.02),
             gxyz(uc + r0 * math.cos(a1), vc + r0 * math.sin(a1), ztop + 0.02)]
        rt.face_xyz(P, Vector((0, 0, 1)), BRONZE)
    for k in range(6):                                    # louvre bands on the long faces
        z = Z_ROOF + 0.25 + k * 0.18
        for vv, sgn in ((v0 - 0.01, -1), (v1 + 0.01, 1)):
            P = [gxyz(u0 + 0.2, vv, z), gxyz(u1 - 0.2, vv, z), gxyz(u1 - 0.2, vv, z + 0.06), gxyz(u0 + 0.2, vv, z + 0.06)]
            rt.face_xyz(P, Vector((*[q * sgn for q in (-MS["_s"], MS["_c"])], 0)), "MAT_MetalPanel")
ob = bpy.data.objects.new("F_Roof_detail", rt.mesh("F_Roof_detail"))
coll("ROOF_DETAIL").objects.link(ob)
ob["cm_collide"] = 0


# ================================================================== terraces (brick plinths, concrete decks, stairs)
tm, rl = MB(), MB()     # tm: plinths / decks / stairs (collide, world coords), rl: pipe railings (no collide)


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


def gz_uv(u, v):
    return gz(*G(u, v))


def deck(u0, u1, v0, v1, zd, sides):
    zg = min(gz_uv(u, v) for u in (u0, u1) for v in (v0, v1)) - 0.30
    gbox(u0, u1, v0, v1, zg, zd - 0.15, BRICK, tm, sides)                        # brick plinth
    gbox(u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, zd - 0.15, zd, CONC, tm, "SNEWTD")   # slab + nosing
    return zg


def rail_line(u0, v0, u1, v1, zb0, zb1, posts=True, h=1.05, r=0.025):
    """light pipe railing from (u0, v0, zb0) to (u1, v1, zb1): top rail, mid rail, posts every ~1.5 m"""
    A, B = gxyz(u0, v0, 0), gxyz(u1, v1, 0)
    d = B - A
    L = d.length
    t = d / L
    n = Vector((t.y, -t.x, 0))
    for zo in (h, h * 0.5):
        for sgn in (1, -1):
            P = [A + n * r * sgn + Vector((0, 0, zb0 + zo - r)), B + n * r * sgn + Vector((0, 0, zb1 + zo - r)),
                 B + n * r * sgn + Vector((0, 0, zb1 + zo + r)), A + n * r * sgn + Vector((0, 0, zb0 + zo + r))]
            rl.face_xyz(P, n * sgn, METAL)
        P = [A - n * r + Vector((0, 0, zb0 + zo + r)), B - n * r + Vector((0, 0, zb1 + zo + r)),
             B + n * r + Vector((0, 0, zb1 + zo + r)), A + n * r + Vector((0, 0, zb0 + zo + r))]
        rl.face_xyz(P, Vector((0, 0, 1)), METAL)
    if posts:
        k = max(1, round(L / 1.5))
        for j in range(k + 1):
            f = j / k
            p = A + d * f
            zb = zb0 + (zb1 - zb0) * f
            for e0, e1, nn in ((-t - n, -t + n, -t), (t - n, t + n, t), (-t - n, t - n, -n), (-t + n, t + n, n)):
                P = [p + e0 * r + Vector((0, 0, zb)), p + e1 * r + Vector((0, 0, zb)), p + e1 * r + Vector((0, 0, zb + h)),
                     p + e0 * r + Vector((0, 0, zb + h))]
                rl.face_xyz(P, nn, METAL)


def stair_w(v0, v1, u_top, z_top, z_bot):
    """concrete stair running W (down to smaller u) from the deck edge u_top at z_top to grade z_bot, v0..v1 wide;
    risers ~0.175, treads 0.30; returns (risers, u at the bottom)"""
    n = max(2, round((z_top - z_bot) / 0.175))
    rise = (z_top - z_bot) / n
    for k in range(n - 1):
        ua, ub = u_top - (k + 1) * 0.30, u_top - k * 0.30
        gbox(ua, ub, v0, v1, z_bot - 0.3, z_top - (k + 1) * rise, CONC, tm, "SNEWT")
    return n, u_top - (n - 1) * 0.30


# Decks (NOTES.md "Facades"): the lidar DSM over both terraces is flat at 14.95-15.10 (the S one is level with the Forbes
# Ave lawn, DEM 14.9-15.0; the N one 1.4 m over the Morewood Ave lawn, DEM interpolated 13.6-13.9). The 16.7-17.4 DSM
# strips W of them and along the towers' outer faces are shrubs, conifers and the two red-leaf trees in Street View.
# S deck (AEPi): u 230.8-235.25 (plinth W face where the DEM drops off), v 69.6-76.6; a short stair down W at its S end.
deck(230.80, 235.25 + OFF, 69.60, 76.60 - OFF, Z_DECK_S, "SNWT")
zgs = gz_uv(229.6, 70.4)
nS, uS = stair_w(69.70, 71.10, 230.80, Z_DECK_S, zgs)
rail_line(230.85, 71.15, 230.85, 76.45, Z_DECK_S, Z_DECK_S)                          # deck W edge
rail_line(230.85, 69.65, 235.25 + OFF, 69.65, Z_DECK_S, Z_DECK_S)                    # deck S edge (fence seen from Forbes)
rail_line(230.80, 69.75, uS, 69.75, Z_DECK_S, zgs)                                   # stair rails
rail_line(230.80, 71.05, uS, 71.05, Z_DECK_S, zgs)

# N deck (SAE): u 230.0-235.95, v 91.1-98.8, brick plinth 1.4 m over the lawn; stair down W at v 95.4-96.8 toward the
# lion-statue steps (landscape)
deck(230.00, 235.95 + OFF, 91.10 + OFF, 98.80, Z_DECK_N, "SNWT")
zgn = gz_uv(228.4, 96.1)
nN, uN = stair_w(95.40, 96.80, 230.00, Z_DECK_N, zgn)
rail_line(230.05, 91.25, 230.05, 95.35, Z_DECK_N, Z_DECK_N)                          # deck W edge
rail_line(230.05, 96.85, 230.05, 98.75, Z_DECK_N, Z_DECK_N)
rail_line(230.05, 98.75, 235.95 + OFF, 98.75, Z_DECK_N, Z_DECK_N)                    # deck N edge
rail_line(230.00, 95.45, uN, 95.45, Z_DECK_N, zgn)                                   # stair rails
rail_line(230.00, 96.75, uN, 96.75, Z_DECK_N, zgn)
# white vent grille in the N plinth's W face (pano heading 125)
gbox(229.95, 230.00, 92.50, 93.90, Z_DECK_N - 1.00, Z_DECK_N - 0.50, WHITE, tm, "W")

ob = bpy.data.objects.new("F_Terraces", tm.mesh("F_Terraces"))
coll("TERRACES").objects.link(ob)
ob = bpy.data.objects.new("F_Railings", rl.mesh("F_Railings"))
coll("RAIL_DETAIL").objects.link(ob)
ob["cm_collide"] = 0

# AC condensers on the E lot pad (pano heading 295): two boxes off the E wall
ac = MB()
for vc in (77.60, 86.60):
    zg = gz_uv(248.9, vc)
    gbox(248.30, 249.20, vc - 0.45, vc + 0.45, zg, zg + 0.95, METAL, ac)
    gbox(248.25, 249.25, vc - 0.50, vc + 0.50, zg - 0.10, zg, CONC, ac)
ob = bpy.data.objects.new("F_Condensers", ac.mesh("F_Condensers"))
coll("SITE_DETAIL").objects.link(ob)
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
print("STAIRS", nS, round(zgs, 2), nN, round(zgn, 2))
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" and not o.name.startswith("SIGN_")
                           for m in o.data.materials}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
