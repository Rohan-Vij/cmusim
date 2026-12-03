# Greek Quad house OSM way/27630262 (Alpha Sigma Phi, 5031 Forbes Ave) facades, terraces and roof trim for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630262.blend \
#       --python blender/reference/greek_house_27630262/src/facades.py
# 1. re-execs massing.py (rebuilds GREEK_HOUSE_27630262_MASSING; no verify / save), 2. rebuilds every other child
# collection of GREEK_HOUSE_27630262, 3. box UVs, 4. lidar check, save.
# Every wall gets a skin OFF proud of its massing wall (red brick or cream stucco) with recessed openings, so the massing
# stays the shadow / collider source and the roof fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, Forbes Ave pano "5032 Forbes Ave" at (40.444349, -79.941433), heading 2, vfov 40: the wing's
#     E side and the long block's S face E part. Wing S end blank red brick; the wing's E face S part brick with a
#     3-storey glazing slot and a door at its foot; the wing's E face N part cream stucco with 2 window columns; the main
#     S face E part cream stucco with 3 white sliders per upper floor (AC units in the two E ones), raised "ΑΣΦ" letters
#     (cream) over a dark-framed ground-floor storefront; dark coping band. Heights measured with a rectilinear model
#     calibrated on the coping (29.5): top row 27.3-28.4, middle 24.7-25.8, storefront head 23.2, letters 23.4-24.3.
#   Street View Nov 2024, Forbes Ave pano at (40.444429, -79.941329), heading 320: E end wall blank red brick, a brick pier
#     at the SE corner of the stucco face, a white pipe railing on a raised terrace running E past the E end wall.
#   Street View Nov 2024, Forbes Ave pano "5031 Forbes Ave" at (40.444408, -79.941780), heading 30, vfov 35: the W side.
#     Main S face W part cream stucco with a brick pier at the W corner, 3 sliders per upper floor (2 seen, 1 behind the
#     tree), AC units; a dark flat canopy in the re-entrant corner by the wing over the door; the W terrace on a brick
#     plinth with white pipe railings and a stair down E along the plinth to the path by the wing; patio furniture; a
#     small dark plaque low on the wing's S face near its W corner.
#   Street View Nov 2020, Morewood Pl pano at (40.444907, -79.941588), heading 200: N side. Red brick, sliders in 3 rows
#     with window AC units (single / paired columns), the brick chimney proud of the wall, one column of single windows on
#     each projecting end bay, a round exhaust vent and downspout near the NW bay, the NW annex (brick, dark shed roof,
#     white door on its W face), a stair with railings down past it; one column of windows on the W end wall.
#   Google 3D obliques from S, SW, SE and N (Dec 2026): window counts per side, coping, rooftop fans and E unit, decks.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -23.7 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "greek_house_27630262", "GREEK_HOUSE_27630262"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, PLAN, CHIMNEY = MS["G"], MS["PLAN"], MS["CHIMNEY"]
Z_ROOF, Z_PARAPET, Z_SPAR, PAR_W, SPAR_W = MS["Z_ROOF"], MS["Z_PARAPET"], MS["Z_SPAR"], MS["PAR_W"], MS["SPAR_W"]
_c, _s = MS["_c"], MS["_s"]

# ---- levels (NOTES.md "Facades") ----
# window rows (sill, head): Forbes panos (S faces, wing E face): top 27.2-27.35 / 28.2-28.45, middle 24.4-24.75 /
# 25.5-25.75; ground row one floor-to-floor (2.7 m) below the middle one (N side, wing faces)
ROW_T, ROW_M, ROW_G = (27.25, 28.35), (24.60, 25.70), (21.90, 23.00)
Z_DECK_W = 20.25     # W terrace: plinth edge 20.2-20.25, rail top 21.1-21.15 (SW pano); DSM rail tops 21.0-21.1
Z_DECK_E = 20.45     # E terrace: rail top 21.5-21.55 (Forbes panos), 1.05 m rail
Z_COURT = 20.10      # E entrance court at the storefront (DEM 20.0-20.1 against the S face E part)
OFF, G_W = 0.12, 0.02                  # skin plane / glass plane, w outward of the massing wall (0.10 reveal)

BRICK, STUCCO, GLASS = "MAT_BrickRed", "MAT_StuccoCream", "MAT_GlassDark"
BRONZE, WHITE, METAL, CONC = "MAT_DarkBronze", "MAT_WhitePanel", "MAT_MetalPanel", "MAT_Concrete"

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


mat(STUCCO, (0.76, 0.69, 0.52), 0.9)                      # linear; cream / beige EIFS stucco (Street View Nov 2024), new name
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared with the Quad houses)
mat(BRONZE, (0.12, 0.10, 0.08), 0.45, 0.6)                # dark coping, storefront frames, canopies (shared)
mat(WHITE, (0.88, 0.88, 0.85), 0.6)                       # white window frames, AC units, pipe railings, doors (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # deck slabs, stair treads, sills (shared)
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)             # plaque (sign nodes only, shared)
assert all(n in bpy.data.materials for n in (BRICK, METAL, "MAT_RoofMembrane"))   # from massing.py
# the NW annex and the E lean-to have dark shed roofs (Morewood Pl pano, Google 3D SE oblique): swap the massing roof
# slot (MAT_MetalPanel) to dark bronze; geometry unchanged
for nm in ("M_Annex_NW", "M_LeanTo_E"):
    me = bpy.data.objects[nm].data
    me.materials[1] = bpy.data.materials[BRONZE]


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
    `breaks`), with rectangular holes (a, b, za, zb[, no_bottom_reveal]) fully inside [s0, s1]; reveals back to w_in."""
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
        if not (len(h) > 4 and h[4]):          # a window's sill top covers its bottom reveal (no z-fight)
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)


# ------------------------------------------------------------------ openings
def window(W, sc, width, row, frame=WHITE, ac=False, sill=CONC):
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
    W.holes.append((a, b, zs + 0.01, zt))     # threshold 1 cm over the deck / grade
    W.mb.rect_w(a, b, zs, zt, G_W, 1, leaf)
    if glazed:
        W.db.box(a + 0.12, b - 0.12, G_W, G_W + 0.01, zs + 0.35, zt - 0.15, GLASS, "F")
    W.db.box(a + 0.08, a + 0.12, G_W + 0.01, G_W + 0.07, zs + 0.95, zs + 1.15, METAL, "FTDLR")    # pull
    return a, b


def storefront(W, a, b, zs, zt, n, z_tr):
    """ground-floor glazed wall: n bays of dark-bronze framed glass with a transom bar at z_tr"""
    W.holes.append((a, b, zs + 0.01, zt))
    W.mb.rect_w(a, b, zs, zt, G_W, 1, GLASS)
    fw, d = 0.06, 0.08
    W.db.box(a, b, G_W, G_W + d, zt - fw, zt, BRONZE, "FD")
    W.db.box(a, b, G_W, G_W + d, zs, zs + 0.15, BRONZE, "FT")
    W.db.box(a, b, G_W, G_W + d, z_tr - 0.04, z_tr + 0.04, BRONZE, "FTD")
    for k in range(n + 1):
        x = a + (b - a) * k / n
        W.db.box(max(a, x - fw / 2), min(b, x + fw / 2), G_W, G_W + d, zs, zt, BRONZE, "FLR")


def slot(W, s0, s1, z0, z1, bars=5):
    """tall narrow stair glazing slot (3 storeys) with light frames and horizontal glazing bars"""
    W.holes.append((s0, s1, z0, z1))
    W.mb.rect_w(s0, s1, z0, z1, G_W, 1, GLASS)
    W.db.box(s0, s1, G_W, G_W + 0.04, z0, z0 + 0.05, WHITE, "FT")
    W.db.box(s0, s1, G_W, G_W + 0.04, z1 - 0.05, z1, WHITE, "FD")
    for k in range(1, bars):
        z = z0 + (z1 - z0) * k / bars
        W.db.box(s0, s1, G_W, G_W + 0.04, z - 0.03, z + 0.03, WHITE, "FTD")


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


NAMES = {0: "S_W", 1: "WingW_N", 2: "WingW_step", 3: "WingW_S", 4: "Wing_S", 5: "WingE_S", 6: "WingE_step",
         7: "WingE_N", 8: "S_E", 9: "E_End", 10: "N_BayE", 11: "N_BayE_ret", 12: "N_Main", 13: "N_BayW_ret",
         14: "N_BayW", 15: "W_End"}
SIDE = {0: "S", 1: "W", 2: "W", 3: "W", 4: "S", 5: "E", 6: "E", 7: "E", 8: "S", 9: "E", 10: "N", 11: "N", 12: "N",
        13: "N", 14: "N", 15: "W"}
WING_FRONT = 4


def wall_top(i, W):
    """skin top: the parapet coping line; the wing's S front (and the first / last SPAR_W of its side faces) rises to
    Z_SPAR (massing M_Parapet_S_Wing)"""
    if i == WING_FRONT:
        return Z_SPAR, ()
    if i in (3, 5):                       # wing side faces S parts: the 0.5 m next to the S front is the raised parapet
        sb = W.s_at(89.60 + SPAR_W)
        s_front = W.s_at(89.60)
        lo, hi = min(s_front, sb), max(s_front, sb)
        return (lambda s_: Z_SPAR if lo - OFF - 1e-6 <= s_ <= hi + OFF + 1e-6 else Z_PARAPET), (sb,)
    return Z_PARAPET, ()


WALLS = {}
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


PIER = 0.35   # brick pier at the outer corners of the stucco S faces (SW and SE panos)

# ================================================================== S face, E part (Forbes; cream stucco, ΑΣΦ)
# three sliders per upper floor, spacing 2.9 m from 0.25 m off the wing face (Forbes pano Nov 2024, columns measured
# 333.8-335.1 / 336.6-338.1 / 339.5-340.9 after re-anchoring on the wing corner); AC units in the two E ones
W = WALLS["S_E"]     # u 333.6 -> 342.25 (outward S)
for k, uc in enumerate((334.55, 337.45, 340.35)):
    window(W, W.s_at(uc), 1.35, ROW_T, ac=k > 0)
    window(W, W.s_at(uc), 1.35, ROW_M, ac=k > 0)
window(W, W.s_at(334.55), 1.35, ROW_G)                                      # behind the trees; assumed
# ground-floor storefront under the letters (dark frames, 5 bays + transom), court grade 20.0-20.1
storefront(W, W.s_at(335.90), W.s_at(340.30), Z_COURT, 23.20, 4, 22.60)
door(W, W.s_at(341.20), 0.95, Z_DECK_E, 2.25)                               # onto the E terrace (assumed)
sp = W.s_at(342.25 - PIER)
build_skin(W, [(W.s0, sp, STUCCO), (sp, W.s1, BRICK)])
sign(W, "SIGN_1", W.s_at(337.10), W.s_at(339.70), 23.40, 24.30, "ΑΣΦ", m=STUCCO, d=0.06)   # raised cream letters
# (security light: moved to the E end wall's N corner after review, see below)

# ================================================================== S face, W part (cream stucco, brick pier, canopy)
W = WALLS["S_W"]     # u 311.2 -> 319.85 (outward S)
for k, uc in enumerate((313.10, 316.00, 318.90)):
    window(W, W.s_at(uc), 1.35, ROW_T, ac=k > 0)
    window(W, W.s_at(uc), 1.35, ROW_M, ac=k == 2)
# ground floor onto the W terrace: storefront glazing (2019 / 2024 views, behind the furniture) and the entrance door
# under a dark flat canopy in the corner by the wing
storefront(W, W.s_at(312.30), W.s_at(318.00), Z_DECK_W, 22.50, 4, 22.00)
door(W, W.s_at(318.95), 1.00, Z_DECK_W, 2.20)
sp = W.s_at(311.20 + PIER)
build_skin(W, [(W.s0, sp, BRICK), (sp, W.s1, STUCCO)])
cn = MB()     # canopy: u 317.6-319.85, out 1.5 m, 22.65-22.95 (SW pano: underside 22.5-22.6, top 23.3-23.5 on the wall plane)
ca, cb = W.s_at(317.60), W.s_at(319.85) - OFF
cn.box(ca, cb, OFF, 1.50, 22.65, 22.95, BRONZE)
put(cn, "F_Canopy_W", "FACADE_S", W.M)
W.db.box(W.s_at(318.30) - 0.08, W.s_at(318.30) + 0.08, OFF, OFF + 0.15, 22.30, 22.50, WHITE)       # lamp under it

# ================================================================== wing side faces
# N parts (cream stucco): two window columns, v 94.3 / 97.2 (Forbes pano Nov 2024 on the E face; the W face mirrors it)
for nm, acs in (("WingE_N", {("T", 97.2), ("M", 94.3)}), ("WingW_N", {("T", 94.3), ("M", 97.2)})):
    W = WALLS[nm]
    for vc in (94.30, 97.20):
        window(W, W.s_at(vc), 1.20, ROW_T, ac=("T", vc) in acs)
        window(W, W.s_at(vc), 1.20, ROW_M, ac=("M", vc) in acs)
    if nm == "WingE_N":
        window(W, W.s_at(97.20), 1.20, ROW_G)                               # under the E canopy: assumed
    build_skin(W, [(W.s0, W.s1, STUCCO)])

# S parts (red brick): the 3-storey stair glazing slot (E face: Forbes pano, door at its foot to the lawn path; W face:
# mirrored, assumed)
W = WALLS["WingE_S"]   # v 89.6 -> 92.85 (outward E)
slot(W, W.s_at(90.90), W.s_at(91.50), 22.45, 28.60)                       # above the entrance canopy
door(W, W.s_at(91.20), 1.10, W.ground(w=1.0) + 0.05, 2.10, leaf=WHITE)
build_skin(W, [(W.s0, W.s1, BRICK)])
W = WALLS["WingW_S"]   # v 92.85 -> 89.6 (outward W)
slot(W, W.s_at(91.50), W.s_at(90.90), 21.40, 28.60)
build_skin(W, [(W.s0, W.s1, BRICK)])
for nm in ("WingE_step", "WingW_step"):
    W = WALLS[nm]
    build_skin(W, [(W.s0, W.s1, BRICK)])

# ================================================================== wing S end (Forbes): blank red brick, raised parapet
W = WALLS["Wing_S"]    # u 319.3 -> 334.2 (outward S)
build_skin(W, [(W.s0, W.s1, BRICK)])
sign(W, "SIGN_2", W.s_at(319.70), W.s_at(320.45), 20.80, 21.15, "(dark address / chapter plaque, unreadable)")

# ================================================================== E end (Devon Rd): blank brick
# Fix after review: no glazed strip here (the strip in the Devon Rd pano is the wing's E-face slot seen past the corner;
# the Forbes/Devon pano shows blank brick). The security light is high on this wall at its N corner (Devon Rd pano).
W = WALLS["E_End"]     # v 98.95 -> 111.5 (outward E)
build_skin(W, [(W.s0, W.s1, BRICK)])
W.db.box(W.s_at(110.80) - 0.12, W.s_at(110.80) + 0.12, OFF, OFF + 0.18, 28.60, 28.90, BRONZE)      # security light

# ================================================================== N side (parking lot): brick, sliders, AC units
# columns (Morewood Pl pano Nov 2020 + Google 3D from the N): W of the chimney single / pair / single, mirrored E of it;
# one column of single windows on each projecting end bay
N_COLS = [(316.60, 1.20), (319.80, 1.10), (321.20, 1.10), (324.40, 1.20),
          (329.20, 1.20), (332.40, 1.10), (333.80, 1.10), (337.00, 1.20)]
# ground row W of the chimney (fix after review, Morewood Pl pano): single under 324.4, single at 321.2, a wide 3-pane
# window at ~318.3, nothing under 319.8 or 316.6 (the round vent)
N_GROUND = [(324.40, 1.20), (321.20, 1.10), (318.30, 1.70), (329.20, 1.20), (332.40, 1.10), (333.80, 1.10),
            (337.00, 1.20)]
N_AC = {("T", 316.60), ("T", 319.80), ("T", 321.20), ("T", 324.40), ("T", 332.40), ("T", 337.00),
        ("M", 316.60), ("M", 321.20), ("M", 324.40), ("M", 329.20), ("M", 333.80), ("M", 337.00)}
W = WALLS["N_Main"]    # u 338.95 -> 314.85 (outward N)
for uc, wd in N_COLS:
    window(W, W.s_at(uc), wd, ROW_T, ac=("T", uc) in N_AC)
    window(W, W.s_at(uc), wd, ROW_M, ac=("M", uc) in N_AC)
for uc, wd in N_GROUND:
    window(W, W.s_at(uc), wd, ROW_G)
door(W, W.s_at(330.70), 1.00, W.ground(u0=W.s_at(331.5), u1=W.s_at(329.9), w=1.0) + 0.05, 2.15, leaf=BRONZE,
     glazed=False)                                                          # service door (assumed position)
cu0, cu1 = CHIMNEY[1], CHIMNEY[2]
build_skin(W, [(W.s0, W.s_at(cu1) - OFF, BRICK), (W.s_at(cu0) + OFF, W.s1, BRICK)])
W.db.cyl_w(W.s_at(315.55), 22.30, 0.30, OFF, OFF + 0.45, METAL)          # round exhaust vent by the NW bay
W.db.box(W.s_at(315.25) - 0.06, W.s_at(315.25) + 0.06, OFF, OFF + 0.10, W.zg + 0.3, Z_PARAPET - 0.1, METAL, "FLR")   # downspout

W = WALLS["N_BayE"]    # u 342.25 -> 338.95 (outward N)
for row in (ROW_T, ROW_M, ROW_G):
    window(W, W.s_at(340.60), 1.00, row, ac=row == ROW_M)
build_skin(W, [(W.s0, W.s1, BRICK)])
W = WALLS["N_BayW"]    # u 314.85 -> 311.2 (outward N); the ground row is behind the annex
for row in (ROW_T, ROW_M):
    window(W, W.s_at(313.00), 1.00, row)
build_skin(W, [(W.s0, W.s1, BRICK)])
for nm in ("N_BayE_ret", "N_BayW_ret"):
    W = WALLS[nm]
    build_skin(W, [(W.s0, W.s1, BRICK)])

# ================================================================== W end (Morewood Pl): brick, one column of windows
W = WALLS["W_End"]     # v 111.5 -> 98.95 (outward W)
for row in (ROW_T, ROW_M, ROW_G):
    window(W, W.s_at(106.50), 0.90, row)
build_skin(W, [(W.s0, W.s1, BRICK)])

for nm, W in WALLS.items():
    emit(W, SIDE[W.idx])

# ---- chimney: brick skins on its three exposed faces, dark cap ----
_, cu0, cu1, cv0, cv1, ctop = CHIMNEY
for nm, a, b in (("Chimney_E", (cu1, 111.10), (cu1, cv1)), ("Chimney_N", (cu1, cv1), (cu0, cv1)),
                 ("Chimney_W", (cu0, cv1), (cu0, 111.10))):
    W = Wall(nm, a, b)
    W.s0 = {"Chimney_E": OFF, "Chimney_N": -OFF, "Chimney_W": -OFF}[nm]     # concave at the N face, convex at the cap
    W.s1 = W.L + {"Chimney_E": OFF, "Chimney_N": OFF, "Chimney_W": -OFF}[nm]
    zg = W.ground(w=1.0) - 0.30
    skin(W.mb, W.s0, W.s1, zg, ctop - 0.06, [], BRICK, OFF, G_W)
    emit(W, "N")
WC = Wall("Chimney_cap", (cu0, cv1), (cu1, cv1))     # outward S (into the house): w < 0 is toward N
cp_ = MB()
cp_.box(-OFF - 0.03, WC.L + OFF + 0.03, -OFF - 0.03, (cv1 - cv0), ctop - 0.06, ctop + 0.02, BRONZE, "TDFBLR")
put(cp_, "F_Chimney_cap", "ROOFS", WC.M)

# ---- NW annex: white door on its W face (Morewood Pl pano) ----
an = Wall("Annex_W", (311.15, 114.25), (311.15, 111.50))
zg = an.ground(w=1.0)
an.db.box(an.s_at(113.30), an.s_at(112.35), 0.0, 0.04, zg + 0.05, zg + 2.15, WHITE)   # s decreasing with v
put(an.db, "F_Annex_door", "WINDOW_DETAIL", an.M, collide=False)


# ================================================================== coping: dark metal cap over every parapet
cp = MB()


def gxyz(u, v, z):
    return Vector((*G(u, v), z))


def fq(P, N, m=BRONZE):
    cp.face_xyz(P, Vector(N), m)


for i in range(NP):
    W = WALLS[NAMES[i]]
    pw = (SPAR_W if i == WING_FRONT else PAR_W) + 0.01      # back face 1 cm off the parapet's inner face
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
        F = [M @ V(a, OFF + 0.04, zt - 0.20), M @ V(b, OFF + 0.04, zt - 0.20), M @ V(b, OFF + 0.04, zt),
             M @ V(a, OFF + 0.04, zt)]
        fq(F, tuple(W.n))
        fq([M @ V(a, OFF, zt - 0.20), M @ V(b, OFF, zt - 0.20), M @ V(b, OFF + 0.04, zt - 0.20),
            M @ V(a, OFF + 0.04, zt - 0.20)], (0, 0, -1))
        Bk = [M @ V(a, -pw, zt - 0.05), M @ V(b, -pw, zt - 0.05), M @ V(b, -pw, zt), M @ V(a, -pw, zt)]
        fq(Bk, tuple(-W.n))
    for b in br:                                              # step faces where the raised wing-front parapet starts
        zl, zh = Z_PARAPET + 0.03 + dz, Z_SPAR + 0.03 + dz
        M = W.M
        sgn = 1 if tf(b + 0.01) < tf(b - 0.01) else -1
        bs = b + 0.01 * sgn
        fq([M @ V(bs, -pw, zl), M @ V(bs, OFF + 0.04, zl), M @ V(bs, OFF + 0.04, zh), M @ V(bs, -pw, zh)],
           tuple(W.t * sgn))
ob = bpy.data.objects.new("F_Coping", cp.mesh("F_Coping"))
coll("ROOFS").objects.link(ob)

# rooftop: mushroom-fan hoods (round, brown in the top-down / 3D) and louvre bands on the E unit -> trim only
rt = MB()
for nm, u0, u1, v0, v1, ztop in MS["RTU"]:
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    if nm.startswith("M_Fan"):
        r, n = min(u1 - u0, v1 - v0) / 2 + 0.12, 10
        P = [(uc + r * math.cos(2 * math.pi * k / n), vc + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        za, zb = ztop - 0.30, ztop + 0.02                   # round hood skirt over the square curb (massing box)
        for k in range(n):
            (ua, va), (ub, vb) = P[k], P[(k + 1) % n]
            N = Vector(((ua + ub) / 2 - uc, (va + vb) / 2 - vc, 0))
            Nw = Vector((N.x * _c - N.y * _s, N.x * _s + N.y * _c, 0))
            rt.face_xyz([gxyz(ua, va, za), gxyz(ub, vb, za), gxyz(ub, vb, zb), gxyz(ua, va, zb)], Nw, BRONZE)
            rt.face_xyz([gxyz(ua, va, za), gxyz(ub, vb, za), gxyz(ub, vb, zb), gxyz(ua, va, zb)], -Nw, BRONZE)
        rt.face_xyz([gxyz(*p, zb) for p in P], Vector((0, 0, 1)), BRONZE)
    elif nm.startswith("M_Unit"):
        for k in range(4):
            z = Z_ROOF + 0.20 + k * 0.18
            if z + 0.06 > ztop - 0.05:
                break
            for uu, sgn in ((u0 - 0.01, -1), (u1 + 0.01, 1)):
                P = [gxyz(uu, v0 + 0.2, z), gxyz(uu, v1 - 0.2, z), gxyz(uu, v1 - 0.2, z + 0.06), gxyz(uu, v0 + 0.2, z + 0.06)]
                rt.face_xyz(P, Vector((_c * sgn, _s * sgn, 0)), METAL)
# low white unit on the wing roof (fix after review: raw lidar 29.55-29.68 over the 29.34 membrane, white box S of the
# fans in the satellite view), u 326.9-327.9, v 93.8-94.7
_u0, _u1, _v0, _v1 = 326.90, 327.90, 93.80, 94.70
for (ua, va), (ub, vb), N in (((_u0, _v0), (_u1, _v0), (0, -1)), ((_u1, _v0), (_u1, _v1), (1, 0)),
                              ((_u1, _v1), (_u0, _v1), (0, 1)), ((_u0, _v1), (_u0, _v0), (-1, 0))):
    Nw = Vector((N[0] * _c - N[1] * _s, N[0] * _s + N[1] * _c, 0))
    rt.face_xyz([gxyz(ua, va, 29.30), gxyz(ub, vb, 29.30), gxyz(ub, vb, 29.70), gxyz(ua, va, 29.70)], Nw, METAL)
rt.face_xyz([gxyz(_u0, _v0, 29.70), gxyz(_u1, _v0, 29.70), gxyz(_u1, _v1, 29.70), gxyz(_u0, _v1, 29.70)],
            Vector((0, 0, 1)), METAL)
ob = bpy.data.objects.new("F_Roof_detail", rt.mesh("F_Roof_detail"))
coll("ROOF_DETAIL").objects.link(ob)
ob["cm_collide"] = 0


# ================================================================== terraces (brick plinths, concrete decks, stairs)
tm, rl = MB(), MB()     # tm: plinths / decks / stairs / canopy (collide, world coords), rl: pipe railings (no collide)


def gbox(u0, u1, v0, v1, z0, z1, m, mb, sides="SNEWTD"):
    P = {k: gxyz(u, v, 0) for k, (u, v) in {"a": (u0, v0), "b": (u1, v0), "c": (u1, v1), "d": (u0, v1)}.items()}
    def q(p, z): return Vector((p.x, p.y, z))
    nu = Vector((_c, _s, 0))       # +u in world
    nv = Vector((-_s, _c, 0))      # +v in world
    if "T" in sides: mb.face_xyz([q(P["a"], z1), q(P["b"], z1), q(P["c"], z1), q(P["d"], z1)], Vector((0, 0, 1)), m)
    if "D" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["c"], z0), q(P["d"], z0)], Vector((0, 0, -1)), m)
    if "S" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["b"], z1), q(P["a"], z1)], -nv, m)
    if "N" in sides: mb.face_xyz([q(P["d"], z0), q(P["c"], z0), q(P["c"], z1), q(P["d"], z1)], nv, m)
    if "W" in sides: mb.face_xyz([q(P["a"], z0), q(P["d"], z0), q(P["d"], z1), q(P["a"], z1)], -nu, m)
    if "E" in sides: mb.face_xyz([q(P["b"], z0), q(P["c"], z0), q(P["c"], z1), q(P["b"], z1)], nu, m)


def deck(u0, u1, v0, v1, zd, sides):
    zg = min(gz_uv(u, v) for u in (u0, u1) for v in (v0, v1)) - 0.30
    gbox(u0, u1, v0, v1, zg, zd - 0.15, BRICK, tm, sides)                        # brick plinth
    gbox(u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, zd - 0.15, zd, CONC, tm, "SNEWTD")   # slab + nosing
    return zg


def rail_line(u0, v0, u1, v1, zb0, zb1, posts=True, h=1.05, r=0.025):
    """white pipe railing from (u0, v0, zb0) to (u1, v1, zb1): top rail, mid rail, posts every ~1.5 m"""
    A, B = gxyz(u0, v0, 0), gxyz(u1, v1, 0)
    d = B - A
    L = d.length
    t = d / L
    n = Vector((t.y, -t.x, 0))
    for zo in (h, h * 0.5):
        for sgn in (1, -1):
            P = [A + n * r * sgn + Vector((0, 0, zb0 + zo - r)), B + n * r * sgn + Vector((0, 0, zb1 + zo - r)),
                 B + n * r * sgn + Vector((0, 0, zb1 + zo + r)), A + n * r * sgn + Vector((0, 0, zb0 + zo + r))]
            rl.face_xyz(P, n * sgn, WHITE)
        P = [A - n * r + Vector((0, 0, zb0 + zo + r)), B - n * r + Vector((0, 0, zb1 + zo + r)),
             B + n * r + Vector((0, 0, zb1 + zo + r)), A + n * r + Vector((0, 0, zb0 + zo + r))]
        rl.face_xyz(P, Vector((0, 0, 1)), WHITE)
    if posts:
        k = max(1, round(L / 1.5))
        for j in range(k + 1):
            f = j / k
            p = A + d * f
            zb = zb0 + (zb1 - zb0) * f
            for e0, e1, nn in ((-t - n, -t + n, -t), (t - n, t + n, t), (-t - n, t - n, -n), (-t + n, t + n, n)):
                P = [p + e0 * r + Vector((0, 0, zb)), p + e1 * r + Vector((0, 0, zb)), p + e1 * r + Vector((0, 0, zb + h)),
                     p + e0 * r + Vector((0, 0, zb + h))]
                rl.face_xyz(P, nn, WHITE)


def stair_u(v0, v1, u_land, u_top, u_bot, z_top, z_bot):
    """concrete stair running +u: a landing at deck height u_land..u_top, then n risers down to grade at u_bot; each
    tread box shows its S face, its riser (E) and its top (the N face is against the plinth, the W one under the step
    above)"""
    gbox(u_land, u_top, v0, v1, z_bot - 0.3, z_top, CONC, tm, "SWT")
    n = max(2, round((z_top - z_bot) / 0.17))
    rise = (z_top - z_bot) / n
    run = (u_bot - u_top) / (n - 1)
    for j in range(1, n):
        gbox(u_top + (j - 1) * run, u_top + j * run, v0, v1, z_bot - 0.3, z_top - j * rise, CONC, tm, "SET")
    return n


# W terrace (SW pano Nov 2024): brick plinth + concrete deck at 20.25 from the wing W face to u 306.5 (W of the house,
# DSM rail tops 21.0-21.1 at u 307-313, v 91-93), its S edge on v 91.9; white pipe rails on its S and W edges; a stair
# down E along the plinth's S face (v 90.6-91.85, u 312.0 -> 315.6) to the lawn path by the wing, rails both sides.
deck(306.50, 319.30, 91.90, 92.85, Z_DECK_W, "SWT")
deck(306.50, 319.85, 92.85, 98.95 + OFF, Z_DECK_W, "WNT")
zgw = gz_uv(315.9, 91.2)
nW = stair_u(90.60, 91.86, 311.20, 312.00, 315.60, Z_DECK_W, zgw)
rail_line(306.55, 91.95, 311.20, 91.95, Z_DECK_W, Z_DECK_W)          # deck S edge W of the stair landing
rail_line(312.00, 91.95, 319.25, 91.95, Z_DECK_W, Z_DECK_W)          # deck S edge above the stair
rail_line(306.55, 91.95, 306.55, 98.90, Z_DECK_W, Z_DECK_W)          # deck W edge
rail_line(311.20, 90.65, 312.00, 90.65, Z_DECK_W, Z_DECK_W, posts=False)   # landing
rail_line(312.00, 90.65, 315.60, 90.65, Z_DECK_W, zgw)               # stair outer rail

# E terrace (Forbes panos): raised deck at 20.45, u 340.5-346.8 (railing seen from u ~340.5 to past the E end wall),
# v 88.8-98.95; white pipe rails on its S and W edges, a 2-riser stair down W to the entrance court at v 95.4-96.8.
deck(340.50, 346.80, 88.80, 98.95 + OFF, Z_DECK_E, "SWENT")
zge = gz_uv(339.8, 96.1)
gbox(340.16, 340.46, 95.40, 96.80, zge - 0.3, (Z_DECK_E + zge) / 2, CONC, tm, "SNWT")   # 2 risers down to the court
rail_line(340.55, 88.85, 346.75, 88.85, Z_DECK_E, Z_DECK_E)          # deck S edge
rail_line(340.55, 88.85, 340.55, 95.35, Z_DECK_E, Z_DECK_E)          # deck W edge (court side)
rail_line(340.55, 96.85, 340.55, 98.85, Z_DECK_E, Z_DECK_E)

# E entrance canopy (lidar only: a flat surface 21.7-22.4 over u 334.2-339.8, v 92.6-95.0 and a strip u 334.2-335.7,
# v 90-92.6 against the wing's E face; nothing above 1.5 m at v 95-98.95). Read as a dark flat canopy on the wing's E face
# over the door at the slot foot and the court, on two posts. Not seen in Street View (trees).
gbox(333.60 + OFF, 339.40, 92.85, 95.00, 22.00, 22.30, BRONZE, tm)      # u <= 339.4: verify found 339.7 model-only
gbox(334.20 + OFF, 335.70, 90.00, 92.85, 22.00, 22.30, BRONZE, tm, "SEWTD")
for pu, pv in ((339.22, 92.98), (339.22, 94.82), (335.52, 90.18)):
    gbox(pu - 0.08, pu + 0.08, pv - 0.08, pv + 0.08, gz_uv(pu, pv) - 0.2, 22.00, BRONZE, tm, "SNEW")

ob = bpy.data.objects.new("F_Terraces", tm.mesh("F_Terraces"))
coll("TERRACES").objects.link(ob)
ob = bpy.data.objects.new("F_Railings", rl.mesh("F_Railings"))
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
print("STAIRS", nW, round(zgw, 2), round(zge, 2))
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" and not o.name.startswith("SIGN_")
                           for m in o.data.materials}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
