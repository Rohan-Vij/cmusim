# Alumni House (OSM way/27630034) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/alumni_house.blend \
#       --python blender/reference/alumni_house/src/facades.py
# 1. re-execs massing.py (rebuilds ALUMNI_HOUSE_MASSING; no verify / save), 2. rebuilds every other child collection of
# ALUMNI_HOUSE (facades, porch, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every wall is a brick skin OFF_B proud of its massing wall with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, pano on Forbes Ave at (40.444468, -79.942125), heading 10, fov 35 / 80: the S front. Buff brick
#     with toothed brick quoins at the corners, 3 bays. Ground floor behind the porch: a wide window in each outer bay
#     (no shutters) and red glazed double doors in a white surround in the centre, a cream "Alumni House" panel over the
#     door and a dark "5017" plaque W of it. Upper floor: three 6-over-6 windows with dark brown shutters. White frieze,
#     dentil course and box cornice; three white gabled dormers with 6-over-6 windows. Full-width porch: white entablature
#     with a bowed centre over the entrance, round white columns paired at the corners and one each side of the entrance
#     (6), red-painted railings between them, centre steps down to the front walk with red handrails.
#   Street View Nov 2020 on Morewood Pl at (40.444729, -79.941940), headings 282 and 300: the E side. The gambrel end is
#     brick up to a white raking cornice with dentils; the box cornice is only a short RETURN at each eave. Attic: a pair of
#     round-arched windows (tracery heads) and a small window under the apex. Upper floor 3 windows (stone lintels, stone
#     sills); a wide stone BELT COURSE (with flat-arch keystones) under them doubles as the head of the ground-floor
#     windows: one tall window at the S end, a pair at the N end. Rough light stone base. The rear wing, one bay, has one
#     window per floor with stone lintels and a gabled dormer with an arched window; toothed quoins at all three corners,
#     a white downspout in the re-entrant corner.
#   Street View Nov 2020 in the back lot at (40.444939, -79.942037), heading 200: the N gable. Three round-arched openings
#     in the attic (the middle one a door onto a fire-escape landing), white raking cornice and returns, a red steel fire
#     escape on the E half (landings at the attic and upper floors, scissor flights), the back door with concrete steps
#     and pipe rails, a ground window at the E end, a short brick stack on the wall over the addition. The one-storey
#     addition: brick, quoins, white fascia, two windows on its N face, two small high windows on its W face.
#   Street View Nov 2020 in the W lot at (40.444814, -79.942365), heading 102: the W side, mostly behind the SW tree; the
#     W gambrel end with its paired arched attic windows (the rest of the W face is mirrored from the E: assumed).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -11.76 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "alumni_house", "ALUMNI_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, WALL, GAM, WING, CORN = MS["G"], MS["WALL"], MS["GAM"], MS["WING"], MS["CORN"]
DS, DE, DORMERS_S, CHIMNEYS, PORCH, ADD = MS["DS"], MS["DE"], MS["DORMERS_S"], MS["CHIMNEYS"], MS["PORCH"], MS["ADD"]
gam_z, wing_z, Z_EAVE, T = MS["gam_z"], MS["wing_z"], MS["Z_EAVE"], MS["T"]
U0, U1, V0, V1 = WALL["u0"], WALL["u1"], WALL["v0"], WALL["v1"]
V_JUNC = 35.40                     # E / W faces: the main block's N corner (quoins), where the wing face starts

# ---- levels (NOTES.md: main floor ~18.35, upper ~21.85, third ~25.3); rows read off the E side (scale 58.8 px/m,
# upper-floor sills = 22.05 from the front pano) ----
Z_BASE = 17.70                     # top of the rough stone base (E side: base cap at z 17.7)
Z_BELT = (20.64, 21.44)            # stone belt course on the gambrel ends (E side y 318-365)
ROW_G = (18.72, 20.60)             # ground-floor windows on the ends (head just under the belt course)
ROW_1 = (22.05, 23.85)             # upper floor
ROW_A = (25.45, 26.90)             # attic arched windows (sill on the cornice-return line)
Z_FLOOR = 18.35                    # main floor / porch deck
Z_FRIEZE = 24.20                   # white frieze 24.20-24.55 under the box cornice (24.55-25.0, massing)
OFF_B, OFF_S, G_W = 0.10, 0.14, 0.03   # brick skin / stone base / glass plane (w outward of the massing wall)
Q_D, Q_H, Q_GAP = 0.035, 0.28, 0.04    # quoin projection, block height, joint

BRICK, SLATE, WHITE, DARK, METAL = "MAT_BuffBrick", "MAT_Slate", "MAT_WhitePanel", "MAT_RoofShingle", "MAT_MetalPanel"
GLASS, CAST, RED = "MAT_GlassDark", "MAT_CastStone", "MAT_PaintRed"
SHUTTER = DARK                     # dark brown shutters (Nov 2024; red in 2014): reuse the dark shingle colour (8 materials)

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # stone belt course, lintels, sills, base, steps (shared)
mat(RED, (0.62, 0.17, 0.12), 0.55, 0.3)                   # red-painted porch rails, front doors, fire escape
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)             # SIGN_2 plaque (shared, sign node only)
mat("MAT_SignCream", (0.88, 0.85, 0.76), 0.6)             # SIGN_1 cream panel over the door (sign node only)
assert all(n in bpy.data.materials for n in (BRICK, SLATE, WHITE, DARK, METAL))   # from massing.py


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

    def bar(s, s0, z0, s1, z1, w0, w1, h, m):
        """sloped bar in the s-z plane: bottom edge (s0, z0)-(s1, z1), height h, w0..w1 (stringers, rails, rakes)"""
        A, B, C, D = (s0, z0), (s1, z1), (s1, z1 + h), (s0, z0 + h)
        ds, dz = s1 - s0, z1 - z0
        s.face([(p[0], w1, p[1]) for p in (A, B, C, D)], (0, 1, 0), m)
        s.face([(p[0], w0, p[1]) for p in (A, B, C, D)], (0, -1, 0), m)
        for P, Q in ((A, B), (C, D)):
            nz = 1 if P is C else -1
            s.face([(P[0], w0, P[1]), (Q[0], w0, Q[1]), (Q[0], w1, Q[1]), (P[0], w1, P[1])], (-dz * nz, 0, ds * nz), m)
        for P, Q in ((B, C), (D, A)):
            sg = 1 if P is B else -1
            s.face([(P[0], w0, P[1]), (Q[0], w0, Q[1]), (Q[0], w1, Q[1]), (P[0], w1, P[1])], (ds * sg, 0, dz * sg), m)

    def octo(s, sc, wc, r, z0, z1, m, n=8):
        """vertical n-gon prism (round porch column shaft), no caps"""
        P = [(sc + r * math.cos(2 * math.pi * (k + 0.5) / n), wc + r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
        for k in range(n):
            a, b = P[k], P[(k + 1) % n]
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
                   ((a[0] + b[0]) / 2 - sc, (a[1] + b[1]) / 2 - wc, 0), m)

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
        s.mb, s.db, s.xb = MB(), MB(), MB()   # facade (collides), non-colliding trim detail, fire-escape detail
        s.holes = []

    def s_of(s, u=None, v=None):
        (ua, va), (ub, vb) = s.a, s.b
        if u is not None:
            return (u - ua) / (ub - ua) * s.L
        return (v - va) / (vb - va) * s.L

    def uv_at(s, sv):
        (ua, va), (ub, vb) = s.a, s.b
        f = sv / s.L
        return ua + (ub - ua) * f, va + (vb - va) * f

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


def emit(wall, side):
    for mb, cname, suf, collide in ((wall.mb, f"FACADE_{side}", "skin", True), (wall.db, "TRIM_DETAIL", "detail", False),
                                    (wall.xb, "FIRE_ESCAPE_DETAIL", "stair", False)):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if not collide:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ skin with holes and a profiled top
def skin(mb, s0, s1, z0, top_, holes, m, w_out, w_in, breaks=()):
    """Flat skin face at w_out from z0 up to top_ (a number or a piecewise-linear function of s whose vertices are in
    `breaks`), with rectangular holes (a, b, za, zb[, arch_r]) fully inside it; each hole gets reveals back to w_in.
    Built in vertical strips between hole edges / profile vertices. A round-headed hole (arch_r > 0) is a rectangle to
    zb whose two spandrels above the arc are filled here; its reveals stop at the spring line and get an arch soffit."""
    tf = top_ if callable(top_) else (lambda s_, _t=top_: _t)
    H = []
    for h in holes:
        a, b, za, zb = h[:4]
        if a >= s0 - 1e-6 and b <= s1 + 1e-6 and za >= z0 - 1e-6 and zb <= tf((a + b) / 2) + 1e-6:
            H.append((a, b, za, zb, h[4] if len(h) > 4 else 0.0))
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
        ta, tb = tf(a + 1e-7), tf(b - 1e-7)
        if ta - z > 1e-5 and tb - z > 1e-5:
            mb.face([(a, w_out, z), (b, w_out, z), (b, w_out, tb), (a, w_out, ta)], (0, 1, 0), m)
    for (a, b, za, zb, r) in H:
        zt = zb - r if r > 0 else zb
        mb.rect_s(a, w_in, w_out, za, zt, 1, m)
        mb.rect_s(b, w_in, w_out, za, zt, -1, m)
        mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if r <= 0:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)
            continue
        c = (a + b) / 2
        n = 8
        P = [(c - r * math.cos(math.pi * k / n), zt + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
        for k in range(n):                                   # spandrels (skin plane) + arch soffit
            (s_a, z_a), (s_b, z_b) = P[k], P[k + 1]
            corner = (a, zb) if k < n // 2 else (b, zb)
            mb.face([(corner[0], w_out, corner[1]), (s_a, w_out, z_a), (s_b, w_out, z_b)], (0, 1, 0), m)
            mid_s, mid_z = (s_a + s_b) / 2, (z_a + z_b) / 2
            mb.face([(s_a, w_in, z_a), (s_b, w_in, z_b), (s_b, w_out, z_b), (s_a, w_out, z_a)],
                    (c - mid_s, 0, zt - mid_z), m)


def arch_poly(c, zt, r, n=8):
    return [(c + r * math.cos(math.pi * k / n), zt + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def sash(W, a, b, za, zh, gw, grid=(3, 2), d=0.05, lights=None):
    """white double-hung sash frame + meeting rail + muntins (grid = lights across, rows per sash).
    lights: None / "6/6" muntins in both sashes, "6/1" upper sash only, "1/1" none (export pass, review defect 5:
    Street View shows 6/1 upstairs and 1/1 on the ground floor; the dormers stay 6/6)"""
    fw = 0.06
    W.db.box(a, b, gw, gw + d, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, gw, gw + d, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, gw, gw + d, za, zh, WHITE, "FR")
    W.db.box(b - fw, b, gw, gw + d, za, zh, WHITE, "FL")
    zr = za + (zh - za) * 0.5
    W.db.box(a, b, gw, gw + d, zr - 0.03, zr + 0.03, WHITE, "FTD")                   # meeting rail
    cols, rows = grid
    if lights == "1/1":
        return
    zlo = zr + 0.03 if lights == "6/1" else za + fw
    for k in range(1, cols):
        x = a + (b - a) * k / cols
        W.db.box(x - 0.012, x + 0.012, gw, gw + 0.025, zlo, zh - fw, WHITE, "FLR")
    for lo, hi in ((za + fw, zr - 0.03), (zr + 0.03, zh - fw)):
        if lights == "6/1" and lo < zr:
            continue
        for k in range(1, rows):
            z = lo + (hi - lo) * k / rows
            W.db.box(a + fw, b - fw, gw, gw + 0.025, z - 0.012, z + 0.012, WHITE, "FTD")


def window(W, sc, width, za, zh, off=OFF_B, grid=(3, 2), lintel=True, sill=True, shutters=False, keystone=False,
           basement=False):
    """punched window centred at s = sc: hole in the skin, dark glass, white double-hung sashes with muntins, a stone
    sill, optional stone lintel (flat, 0.12 wider each side), keystone (in the belt course) and dark shutters"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    if basement:
        W.db.box(a, b, G_W, G_W + 0.04, za, za + 0.05, WHITE, "FT")
        W.db.box(a, b, G_W, G_W + 0.04, zh - 0.05, zh, WHITE, "FD")
        W.db.box(sc - 0.015, sc + 0.015, G_W, G_W + 0.03, za + 0.05, zh - 0.05, WHITE, "FLR")
    else:
        big = grid in ((3, 2), (4, 2))                    # full-size double-hungs (small vents / attic lights keep theirs)
        lights = None if not big else ("1/1" if za < 21.0 else "6/1")
        sash(W, a, b, za, zh, G_W, grid, lights=lights)
    if sill:
        W.mb.box(a - 0.07, b + 0.07, 0.0, off + 0.05, za - 0.08, za + 0.01, CAST, "FTLR")
    if lintel:
        W.mb.box(a - 0.12, b + 0.12, off - 0.01, off + 0.03, zh + 0.01, zh + 0.30, CAST, "FTDLR")
    if keystone:
        # flat-arch keystone standing proud of the belt course over the opening's centre
        W.db.box(sc - 0.14, sc + 0.14, off + 0.04, off + 0.065, Z_BELT[0] + 0.01, Z_BELT[0] + 0.36, CAST, "FTLR")
    if shutters:
        sw = width / 2 + 0.02
        for x0, x1 in ((a - 0.06 - sw, a - 0.06), (b + 0.06, b + 0.06 + sw)):
            W.db.box(x0, x1, off, off + 0.04, za - 0.02, zh + 0.02, SHUTTER, "FTDLR")
            for zz in (za + (zh - za) * 0.33, za + (zh - za) * 0.66):           # panel rails
                W.db.box(x0 + 0.04, x1 - 0.04, off + 0.04, off + 0.055, zz - 0.02, zz + 0.02, SHUTTER, "FTD")


def arched_window(W, sc, width, za, zh, off=OFF_B, door=False):
    """round-headed attic window (or door, sill on the floor): glass rectangle + semicircular head, white frame, a
    centre bar and the tracery spring bar; stone sill"""
    r = width / 2
    a, b = sc - r, sc + r
    zt = zh - r
    W.holes.append((a, b, za, zh, r))
    W.mb.rect_w(a, b, za, zt, G_W, 1, GLASS)
    W.mb.face([(s_, G_W, z_) for s_, z_ in arch_poly(sc, zt, r)], (0, 1, 0), GLASS)
    fw, d = 0.06, 0.05
    W.db.box(a, a + fw, G_W, G_W + d, za, zt, WHITE, "FR")
    W.db.box(b - fw, b, G_W, G_W + d, za, zt, WHITE, "FL")
    W.db.box(a, b, G_W, G_W + d, za, za + fw, WHITE, "FT")
    W.db.box(a, b, G_W, G_W + d, zt - 0.03, zt + 0.03, WHITE, "FTD")                 # spring-line transom
    W.db.box(sc - 0.02, sc + 0.02, G_W, G_W + d, zt, zh - 0.03, WHITE, "FLR")        # tracery centre bar
    if not door:
        W.db.box(sc - 0.02, sc + 0.02, G_W, G_W + 0.03, za, zt, WHITE, "FLR")
        W.db.box(a, b, G_W, G_W + 0.03, za + (zt - za) * 0.5 - 0.02, za + (zt - za) * 0.5 + 0.02, WHITE, "FTD")
        W.mb.box(a - 0.07, b + 0.07, 0.0, off + 0.05, za - 0.08, za + 0.01, CAST, "FTLR")
    P = arch_poly(sc, zt, r + 0.10)                       # stone arch ring, proud of the brick
    Q = arch_poly(sc, zt, r)
    for k in range(len(P) - 1):
        W.db.face([(P[k][0], off + 0.025, P[k][1]), (P[k + 1][0], off + 0.025, P[k + 1][1]),
                   (Q[k + 1][0], off + 0.025, Q[k + 1][1]), (Q[k][0], off + 0.025, Q[k][1])], (0, 1, 0), CAST)


def door(W, sc, width, zs, height, leaf=RED, glazed=0.5, surround=False, double=True):
    """door in the skin: red (or white) leaves with glass upper panes; optional white pilaster + head surround"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    W.mb.rect_w(a, b, zs, zt, G_W, 1, leaf)
    leaves = ((a, sc), (sc, b)) if double else ((a, b),)
    for la, lb in leaves:
        W.db.box(la + 0.10, lb - 0.10, G_W, G_W + 0.01, zs + height * (1 - glazed), zt - 0.12, GLASS, "F")
        W.db.box(la, lb, G_W, G_W + 0.03, zt - 0.06, zt, leaf, "FD")
        W.db.box(la + 0.07, la + 0.11, G_W + 0.03, G_W + 0.07, zs + 0.95, zs + 1.10, METAL, "FTDLR")   # pull
    if double:
        W.db.box(sc - 0.02, sc + 0.02, G_W, G_W + 0.04, zs, zt, leaf, "FLR")
    if surround:
        for x0, x1 in ((a - 0.20, a), (b, b + 0.20)):
            W.db.box(x0, x1, OFF_B, OFF_B + 0.07, zs, zt, WHITE, "FTLR")
        W.db.box(a - 0.26, b + 0.26, OFF_B, OFF_B + 0.10, zt, zt + 0.12, WHITE, "FTDLR")
    return a, b


def quoins(W, s_c, d, z0, z1, wrap, long_first, k0=0):
    """toothed brick quoins at a corner s_c: blocks run from the corner in direction d (+1 / -1) along the skin,
    alternating 0.60 / 0.35 long; a wrapping wall's blocks start Q_D past the corner (covering the corner)"""
    w0, w1 = OFF_B, OFF_B + Q_D
    k, z = k0, Z_BASE + 0.10 + k0 * (Q_H + Q_GAP)          # rows are on one course grid for every wall
    while z < z0 - 1e-6:
        k, z = k + 1, z + Q_H + Q_GAP
    while z + Q_H <= z1 + 1e-6:
        ln = 0.60 if (k % 2 == 0) == long_first else 0.35
        start = s_c - d * (OFF_B + Q_D) if wrap else s_c - d * OFF_B
        end = s_c + d * ln
        lo, hi = min(start, end), max(start, end)
        ends = ("L" if d > 0 else "R") if wrap else ""
        ends += "R" if d > 0 else "L"
        W.mb.box(lo, hi, w0, w1, z, z + Q_H, BRICK, "FTD" + ends)
        z += Q_H + Q_GAP
        k += 1


def stone_base(W, s0, s1, zg, holes_extra=(), gaps=()):
    """rough stone base from below grade to Z_BASE, proud OFF_S, with a chamfer-less cast-stone cap"""
    spans, u = [], s0
    for a, b in sorted(gaps):
        if a > u:
            spans.append((u, a))
        u = max(u, b)
    if s1 > u:
        spans.append((u, s1))
    for a, b in spans:
        skin(W.mb, a, b, zg, Z_BASE, W.holes, CAST, OFF_S, G_W)
        W.mb.box(a - 0.02, b + 0.02, OFF_B, OFF_S + 0.03, Z_BASE, Z_BASE + 0.10, CAST, "FTD" + ("L" if a > s0 else "") +
                 ("R" if b < s1 else ""))


def frieze(W, s0, s1, ztop=CORN["z0"]):
    """white frieze board under the box cornice + dentil course hanging from the cornice soffit"""
    W.db.box(s0, s1, 0.0, OFF_B + 0.04, Z_FRIEZE, ztop - 0.002, WHITE, "FDLR")
    n = int((s1 - s0 - 0.10) / 0.18)
    for k in range(n + 1):
        x = s0 + 0.05 + k * 0.18 + 0.04
        if x + 0.04 > s1:
            break
        W.db.box(x - 0.04, x + 0.04, OFF_B + 0.04, OFF_B + 0.14, ztop - 0.13, ztop - 0.002, WHITE, "FDLR")


def downspout(W, s, z0, z1):
    W.db.box(s - 0.05, s + 0.05, OFF_B, OFF_B + 0.10, z0, z1, WHITE, "FLR")


# ================================================================== top profiles
def under_gam(v):
    return gam_z(v) - T


GAM_BREAKS_V = [GAM["vr"] - GAM["d"], GAM["vr"], GAM["vr"] + GAM["d"]]


def end_top(v):
    """E / W faces: brick up to the gambrel's underside on the main block, to the cornice soffit on the wing"""
    return max(CORN["z0"], under_gam(v)) if v <= V_JUNC else CORN["z0"]


# ================================================================== SOUTH FRONT (outward -v)
def south():
    w = Wall("S", (U0, V0), (U1, V0))
    zg = w.ground(w=1.0) - 0.4
    BAYS = DORMERS_S                                    # 284.70 / 288.75 / 292.80 (Street View: bays under the dormers)
    for k, u in enumerate(BAYS):
        sc = w.s_of(u=u)
        window(w, sc, 1.15, *ROW_1, shutters=True)                     # upper floor: 6/6 with shutters
        if k != 1:
            window(w, sc, 1.30, Z_FLOOR + 0.60, 20.45, lintel=False, grid=(3, 2))   # ground floor under the porch
    # entrance: red glazed double doors in a white surround; the cream "Alumni House" panel above (SIGN_1)
    sc = w.s_of(u=BAYS[1])
    door(w, sc, 1.50, Z_FLOOR, 2.10, surround=True)
    skin(w.mb, -OFF_B, w.L + OFF_B, Z_BASE + 0.10, CORN["z0"], w.holes, BRICK, OFF_B, G_W)
    stone_base(w, -OFF_S, w.L + OFF_S, zg)
    frieze(w, -OFF_B - 0.04, w.L + OFF_B + 0.04)
    quoins(w, 0.0, +1, Z_BASE + 0.10, Z_FRIEZE, True, True)
    quoins(w, w.L, -1, Z_BASE + 0.10, Z_FRIEZE, True, True)
    emit(w, "S")

    sg = MB()
    sg.box(sc - 0.70, sc + 0.70, OFF_B + 0.10, OFF_B + 0.13, Z_FLOOR + 2.10 + 0.13, Z_FLOOR + 2.10 + 0.40, "MAT_SignCream")
    ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = w.M
    ob["text"] = "Alumni House"
    ob["cm_collide"] = 0
    sg = MB()
    s2 = sc - 1.25
    sg.box(s2 - 0.16, s2 + 0.16, OFF_B, OFF_B + 0.02, 19.85, 20.07, "MAT_SignPanel")
    ob = bpy.data.objects.new("SIGN_2", sg.mesh("SIGN_2"))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = w.M
    ob["text"] = "5017"
    ob["cm_collide"] = 0
    return w


WS = south()


# ================================================================== GAMBREL ENDS + WING SIDES (E outward +u, W outward -u)
def side(name, a, b, side_):
    w = Wall(name, a, b)
    v_of = (lambda s: V0 + s) if side_ == "E" else (lambda s: V1 - s)
    zg = w.ground(w=1.0) - 0.4
    sj = w.s_of(v=V_JUNC)
    # ground floor (main block): heads under the stone belt course, flat-arch keystones in the band
    if side_ == "E":
        window(w, w.s_of(v=26.35), 0.95, 18.45, ROW_G[1], lintel=False, keystone=True)      # tall S window
    else:
        window(w, w.s_of(v=26.35), 0.95, *ROW_G, lintel=False, keystone=True)
    for v in (32.65, 34.05):                                                                 # the N pair
        window(w, w.s_of(v=v), 0.95, *ROW_G, lintel=False, keystone=True)
    for v in (26.70, 30.39, 34.05):                                                          # upper floor
        window(w, w.s_of(v=v), 1.15, *ROW_1)
    for v in (GAM["vr"] - 0.70, GAM["vr"] + 0.70):                                           # attic pair
        arched_window(w, w.s_of(v=v), 0.85, *ROW_A)
    window(w, w.s_of(v=GAM["vr"]), 0.38, 29.25, 29.80, lintel=False, grid=(1, 1))           # small apex window
    if side_ == "E":                                  # the wing's one bay (W: its chimney flue; hidden, left blank)
        window(w, w.s_of(v=37.84), 1.15, *ROW_1)
        window(w, w.s_of(v=38.30), 1.40, ROW_G[0], ROW_G[1], grid=(4, 2))
    else:
        # basement windows where the W lot exposes the base (grade 16.6; assumed, behind the SW tree)
        for v in (26.35, 32.65):
            sc = w.s_of(v=v)
            if w.g(sc, 1.0) + 0.15 < 17.0:
                window(w, sc, 0.80, 17.05, 17.55, off=OFF_S, lintel=False, sill=False, basement=True)
    breaks = sorted({w.s_of(v=v) for v in GAM_BREAKS_V} | {sj})
    tf = lambda s: end_top(v_of(s))                                                         # noqa: E731
    skin(w.mb, -OFF_B, w.L + OFF_B, Z_BASE + 0.10, tf, [h for h in w.holes if h[2] > Z_BASE], BRICK, OFF_B, G_W, breaks)
    stone_base(w, -OFF_S, w.L + OFF_S, zg)
    # stone belt course across the main block (not on the wing)
    b0, b1 = (-0.125, sj) if side_ == "E" else (sj, w.L + 0.125)
    w.mb.box(b0, b1, 0.0, OFF_B + 0.04, Z_BELT[0], Z_BELT[1], CAST, "FTD" + ("L" if side_ == "W" else "R"))
    # quoins: the S corner and the N corner (the gable wall wraps), the main block's N corner at the junction
    sS, sN = (0.0, w.L) if side_ == "E" else (w.L, 0.0)
    dS, dN = (+1, -1) if side_ == "E" else (-1, +1)
    quoins(w, sS, dS, Z_BASE + 0.10, Z_FRIEZE, False, False)
    quoins(w, sN, dN, Z_BASE + 0.10, CORN["z0"], side_ == "W", False)
    dj = -1 if side_ == "E" else +1                                    # toward the main block
    for k in range(int((CORN["z0"] - Z_BASE - 0.10) / (Q_H + Q_GAP))):
        z = Z_BASE + 0.10 + k * (Q_H + Q_GAP)
        ln = 0.60 if k % 2 == 0 else 0.35
        lo, hi = (sj - ln, sj + 0.02) if dj < 0 else (sj - 0.02, sj + ln)
        w.mb.box(lo, hi, OFF_B, OFF_B + Q_D, z, z + Q_H, BRICK, "FTDLR")
    # cornice returns / wing eave: frieze + dentils where the massing cornice strips are
    if side_ == "E":
        frieze(w, -0.14, w.s_of(v=CORN["vS1"]) - 0.08)
        frieze(w, w.s_of(v=CORN["vN0"]) + 0.08, w.L + 0.14)
    else:
        frieze(w, w.s_of(v=CORN["vS1"]) + 0.08, w.L + 0.14)
        frieze(w, -0.14, w.s_of(v=CORN["vN0"]) - 0.08)
    s_dn = w.s_of(v=V_JUNC + 0.18)
    downspout(w, s_dn, w.g(s_dn, 0.5) - 0.1, CORN["z0"])
    emit(w, side_)
    return w


WE = side("E", (U1, V0), (U1, V1), "E")
WW = side("W", (U0, V1), (U0, V0), "W")


# ================================================================== N GABLE (outward +v) + fire escape + back door
def north():
    w = Wall("N", (U1, V1), (U0, V1))
    s_add = w.s_of(u=ADD["uw1"])                       # E wall of the addition (u 288.3): W of it the addition covers
    zgE = w.ground(0.0, s_add, w=1.0) - 0.4
    # attic: three round-headed openings centred on the ridge; the middle one a door onto the fire-escape landing
    arched_window(w, w.s_of(u=291.10), 0.80, ROW_A[0] + 0.05, ROW_A[1])
    arched_window(w, w.s_of(u=WING["ur"]), 0.90, 25.30, 27.40, door=True)
    arched_window(w, w.s_of(u=287.00), 0.80, ROW_A[0] + 0.05, ROW_A[1])
    window(w, w.s_of(u=WING["ur"]), 0.30, 29.35, 29.80, lintel=False, grid=(1, 1))       # apex vent window
    # upper floor: window E, door onto the middle landing, small window W (over the addition)
    window(w, w.s_of(u=291.20), 1.00, *ROW_1)
    door(w, w.s_of(u=289.20), 0.90, 21.85, 2.10, leaf=WHITE, glazed=0.6, double=False)
    w.mb.box(w.s_of(u=289.20) - 0.57, w.s_of(u=289.20) + 0.57, OFF_B - 0.01, OFF_B + 0.03, 23.96, 24.25, CAST, "FTDLR")
    window(w, w.s_of(u=286.60), 0.60, 23.00, 23.60, grid=(2, 1))
    # ground floor: back door (steps down to the lot) and one window at the E end
    door(w, w.s_of(u=289.50), 0.95, Z_FLOOR, 2.10, leaf=WHITE, glazed=0.5, double=False)
    w.mb.box(w.s_of(u=289.50) - 0.60, w.s_of(u=289.50) + 0.60, OFF_B - 0.01, OFF_B + 0.03, 20.46, 20.75, CAST, "FTDLR")
    window(w, w.s_of(u=294.10), 1.00, Z_FLOOR + 0.60, 20.55)
    tf = lambda s: max(CORN["z0"], wing_z(U1 - s) - T)                                     # noqa: E731
    br = [w.s_of(u=WING["ur"])]
    z_add_top = ADD["z_eave"] - 0.2                    # the addition's roof box bottom; the skin W of it starts there
    s_cut = s_add - OFF_B                              # meet the addition's E skin (u 288.40)
    skin(w.mb, -OFF_B, s_cut, Z_BASE + 0.10, tf, [h for h in w.holes if h[1] <= s_cut + 1e-6], BRICK, OFF_B, G_W, br)
    skin(w.mb, s_cut, w.L + OFF_B, z_add_top, tf, [h for h in w.holes if h[0] >= s_cut - 1e-6], BRICK, OFF_B, G_W, br)
    stone_base(w, -OFF_S, s_cut - OFF_S + OFF_B, zgE)
    quoins(w, 0.0, +1, Z_BASE + 0.10, CORN["z0"], True, True)
    quoins(w, w.L, -1, 21.10, CORN["z0"], False, True)          # NW: above the addition roof; the W face wraps
    # cornice returns on the gable (the massing's side cornice strips stop at the wall) + their frieze / dentils
    for s0, s1 in ((U1 - CORN["u1"], 0.45), (w.L - 0.65, w.L + (U0 - CORN["u0"]))):
        w.db.box(s0, s1, 0.0, 0.42, CORN["z0"], Z_EAVE, WHITE, "FTDLR")
        frieze(w, max(s0, -0.14) if s0 < 0 else s0, min(s1, w.L + 0.14))
    # brick stack on the wall over the addition roof (Street View heading 200). (export pass, review defect 6) it rises
    # to ~24.3 (under the attic sills); the stone cap sits on top of the brick (24.30-24.38), no shared plane
    sk = w.s_of(u=287.52)
    w.mb.box(sk - 0.52, sk + 0.52, OFF_B - 0.02, 0.58, 20.50, 24.30, BRICK, "FLR")
    w.mb.box(sk - 0.58, sk + 0.58, OFF_B - 0.02, 0.64, 24.30, 24.38, CAST, "FTDLR")
    # back steps: landing at the door, then a straight run N to the lot, concrete, pipe rails
    sd = w.s_of(u=289.50)
    a, b = sd - 0.55, sd + 0.55
    zl = Z_FLOOR - 0.02
    w.mb.box(a, b, OFF_B, 1.10, w.g(sd, 1.0) - 0.3, zl, CAST, "FTLR")
    zgs = w.g(sd, 3.0)
    n = max(1, round((zl - zgs) / 0.18))
    rise = (zl - zgs) / n
    for k in range(n - 1):
        w0 = 1.10 + k * 0.28
        w.mb.box(a, b, w0, w0 + 0.28, zgs - 0.3, zl - (k + 1) * rise, CAST, "FTLR")
    w_end = 1.10 + (n - 1) * 0.28
    for x in (a + 0.04, b - 0.04):
        w.db.box(x - 0.02, x + 0.02, 0.95, 0.99, zl, zl + 0.95, METAL, "FBLR")
        w.db.box(x - 0.02, x + 0.02, w_end - 0.04, w_end, zgs, zgs + 0.95, METAL, "FBLR")
        w.db.face([(x - 0.02, 0.97, zl + 0.95), (x + 0.02, 0.97, zl + 0.95), (x + 0.02, w_end - 0.02, zgs + 0.95),
                   (x - 0.02, w_end - 0.02, zgs + 0.95)], (0, 0, 1), METAL)
        w.db.face([(x - 0.02, 0.97, zl + 0.91), (x + 0.02, 0.97, zl + 0.91), (x + 0.02, w_end - 0.02, zgs + 0.91),
                   (x - 0.02, w_end - 0.02, zgs + 0.91)], (0, 0, -1), METAL)
    fire_escape(w)
    emit(w, "N")
    return w


def fire_escape(w):
    """red steel fire escape on the E half of the N gable (Street View heading 200; lidar cluster u 288.8-290.2,
    v 40.3-41.6, z 21.7-22.6 = the upper-floor landing): attic landing A (25.3) -> flight 1 (inner) E down to landing B
    (23.6) -> flight 2 (outer) W down to landing C (21.85) -> flight 3 (inner) E down to a hung end at ~20.1."""
    X = w.xb
    sA = (w.s_of(u=291.70), w.s_of(u=288.30))
    sB = (w.s_of(u=294.60), w.s_of(u=293.50))
    sC = (w.s_of(u=291.70), w.s_of(u=288.40))
    wi, wm, wo = 0.14, 0.94, 1.74
    for (s0, s1), z, w1, s_end in ((sA, 25.30, wm + 0.06, sA[1]), (sB, 23.60, wo, sB[0]), (sC, 21.85, wo, sC[1])):
        X.box(s0, s1, wi, w1, z - 0.06, z, RED, "FBTDLR")                       # grating platform
        X.box(s0, s1, w1 - 0.04, w1, z + 0.95, z + 1.00, RED, "FBTDLR")         # top rail
        X.box(s0, s1, w1 - 0.04, w1, z + 0.45, z + 0.48, RED, "FBTD")           # mid rail
        for x in [s0 + (s1 - s0) * k / max(1, round((s1 - s0) / 0.9)) for k in range(round((s1 - s0) / 0.9) + 1)]:
            X.box(x - 0.02, x + 0.02, w1 - 0.04, w1, z, z + 0.95, RED, "FBLR")  # posts
        X.box(s_end - 0.02, s_end + 0.02, wi, w1, z + 0.95, z + 1.00, RED, "FBTDLR")   # far-end rail
        for x in (s0, s1):                                                     # brackets to the wall + hangers
            X.box(x - 0.03, x + 0.03, wi, w1, z - 0.16, z - 0.06, RED, "FBDLR")
            X.box(x - 0.03, x + 0.03, wi, wi + 0.06, z - 0.75, z - 0.16, RED, "FLR")

    def flight(sa, za, sb, zb, w0, w1):
        n = max(2, round(abs(za - zb) / 0.21))
        for k in range(n):
            x0 = sa + (sb - sa) * k / n
            x1 = sa + (sb - sa) * (k + 1) / n
            zt = za - (za - zb) * (k + 1) / n
            X.box(min(x0, x1), max(x0, x1), w0 + 0.03, w1 - 0.03, zt - 0.04, zt, RED, "TDLR")
        for ww in (w0, w1 - 0.03):                                             # stringers
            X.bar(sa, za - 0.25, sb, zb - 0.25, ww, ww + 0.03, 0.22, RED)
        X.bar(sa, za + 0.90, sb, zb + 0.90, w1 - 0.04, w1, 0.05, RED)          # handrail (outer side)
    # flight 1: from landing A's E end (inner lane) down E to landing B
    flight(sA[0], 25.30, sB[1], 23.60, wi, wm)
    # flight 2: from landing B (outer lane) down W to landing C
    flight(sB[1], 23.60, sC[0], 21.85, wm, wo)
    # flight 3: from landing C's E end (inner lane) down E, counterbalanced end hung at ~20.1
    flight(sC[0], 21.85, sB[1] + 0.2, 20.10, wi, wm)


WN = north()


# ================================================================== N ADDITION (one storey, brick, quoins)
def addition():
    zt = ADD["z_eave"] - 0.2 - 0.005                  # under the roof box (soffit at 20.45)
    out = []
    # N face (outward +v): two windows
    w = Wall("Add_N", (ADD["uw1"], ADD["vw1"]), (ADD["uw0"], ADD["vw1"]))
    zg = w.ground(w=1.0) - 0.4
    for u in (285.85, 283.35):
        window(w, w.s_of(u=u), 1.00, 18.76, 20.28, lintel=False)
    skin(w.mb, -OFF_B, w.L + OFF_B, Z_BASE + 0.10, zt, w.holes, BRICK, OFF_B, G_W)
    stone_base(w, -OFF_S, w.L + OFF_S, zg)
    quoins(w, 0.0, +1, Z_BASE + 0.10, zt, True, True)
    quoins(w, w.L, -1, Z_BASE + 0.10, zt, True, True)
    downspout(w, w.L + 0.30, w.g(w.L, 1.0) - 0.1, zt)                      # white downspout at the NW corner
    emit(w, "N")
    # W face (outward -u): two small high windows (W lot pano: at 0.25 / 0.6 of the brick length from its N end)
    w = Wall("Add_W", (ADD["uw0"], ADD["vw1"]), (ADD["uw0"], V1 - 0.05))
    zg = w.ground(w=1.0) - 0.4
    for v in (45.05, 42.80):
        window(w, w.s_of(v=v), 0.60, 19.60, 20.15, lintel=False, grid=(2, 1))
    skin(w.mb, -OFF_B, w.L, Z_BASE + 0.10, zt, w.holes, BRICK, OFF_B, G_W)
    stone_base(w, -OFF_S, w.L, zg)
    quoins(w, 0.0, +1, Z_BASE + 0.10, zt, False, False)
    emit(w, "W")
    # S return (outward -v) between the addition's W wall and the house's W wall: plain
    w = Wall("Add_SW", (ADD["uw0"], V1 - 0.05), (U0, V1 - 0.05))
    zg = w.ground(w=1.0) - 0.4
    skin(w.mb, -OFF_B, w.L - OFF_B - 0.002, Z_BASE + 0.10, zt, [], BRICK, OFF_B, G_W)
    stone_base(w, -OFF_S, w.L - OFF_S - 0.002, zg)
    emit(w, "W")
    # E face (outward +u): blank (back door steps beside it)
    w = Wall("Add_E", (ADD["uw1"], V1 + OFF_B + 0.002), (ADD["uw1"], ADD["vw1"]))
    zg = w.ground(w=1.0) - 0.4
    skin(w.mb, 0.0, w.L + OFF_B, Z_BASE + 0.10, zt, [], BRICK, OFF_B, G_W)
    stone_base(w, 0.0, w.L + OFF_S, zg)
    quoins(w, w.L, -1, Z_BASE + 0.10, zt, False, False)
    emit(w, "E")


addition()


# ================================================================== FRONT PORCH (S frame: s = u - U0, w = V0 - v)
def porch():
    w = Wall("Porch", (U0, V0), (U1, V0))
    P_ = PORCH
    su0, su1 = P_["u0"] - U0, P_["u1"] - U0                       # 0.85 / 12.95
    wf, wc = V0 - P_["v0"], V0 - P_["cv0"]                        # front edge 3.85, centre bay front 4.30
    sc0, sc1 = P_["cu0"] - U0, P_["cu1"] - U0                     # centre bay 5.30 / 8.50
    zgp = min(w.g(x, ww) for x in (su0, (su0 + su1) / 2, su1) for ww in (1.0, wf)) - 0.3
    M, D = w.mb, w.db
    # deck: brick plinth + cast-stone floor / nosing (walkable)
    M.box(su0, su1, OFF_B, wf, zgp, Z_FLOOR - 0.15, BRICK, "FLR")
    M.box(sc0, sc1, wf, wc, zgp, Z_FLOOR - 0.15, BRICK, "FLR")
    M.box(su0 - 0.04, su1 + 0.04, OFF_B, wf + 0.04, Z_FLOOR - 0.15, Z_FLOOR, CAST, "FTDLR")
    M.box(sc0 - 0.04, sc1 + 0.04, wf + 0.04, wc + 0.04, Z_FLOOR - 0.15, Z_FLOOR, CAST, "FTDLR")
    # entablature beam under the roof slab (flush with its front edge), bowed centre read as a box
    zb0, zb1 = 20.55, P_["z0"]
    for a, b in ((su0, sc0), (sc1, su1)):
        M.box(a, b, wf - 0.30, wf, zb0, zb1, WHITE, "FBDLR")
    M.box(sc0, sc1, wc - 0.30, wc, zb0, zb1, WHITE, "FBDLR")
    for a in (sc0, sc1 - 0.30):
        M.box(a, a + 0.30, wf, wc - 0.30, zb0, zb1, WHITE, "LRD")
    for a in (su0, su1 - 0.30):
        M.box(a, a + 0.30, OFF_B, wf - 0.30, zb0, zb1, WHITE, "LRD")
    # columns: round Tuscan, paired at the front corners, one each side of the entrance; pilasters at the wall
    col_w = wf - 0.15
    # (export pass, review defect 3) the entrance columns stand at the ends of the bow, ~3.4 m apart (Street View),
    # on the front line under the front beams: u 287.05 / 290.45
    sE0, sE1 = sc0 - 0.10, sc1 + 0.10
    cols = [(su0 + 0.15, col_w), (su0 + 0.75, col_w), (su1 - 0.75, col_w), (su1 - 0.15, col_w),
            (sE0, col_w), (sE1, col_w)]
    for sx, wx in cols:
        M.box(sx - 0.18, sx + 0.18, wx - 0.18, wx + 0.18, Z_FLOOR, Z_FLOOR + 0.14, WHITE, "FBTLR")    # base
        M.octo(sx, wx, 0.14, Z_FLOOR + 0.14, zb0 - 0.12, WHITE)
        M.box(sx - 0.17, sx + 0.17, wx - 0.17, wx + 0.17, zb0 - 0.12, zb0, WHITE, "FBDLR")            # capital
    for sx in (su0 + 0.15, su1 - 0.15):
        D.box(sx - 0.15, sx + 0.15, OFF_B, OFF_B + 0.08, Z_FLOOR, zb0, WHITE, "FLR")
    # red railings between the columns (front, both sides of the entrance; both porch ends)
    def rail_s(a, b, ww):
        D.box(a, b, ww - 0.03, ww + 0.03, Z_FLOOR + 0.06, Z_FLOOR + 0.12, RED, "FBTD")
        D.box(a, b, ww - 0.04, ww + 0.04, Z_FLOOR + 0.86, Z_FLOOR + 0.93, RED, "FBTD")
        n = int((b - a) / 0.11)
        for k in range(1, n):
            x = a + (b - a) * k / n
            D.box(x - 0.018, x + 0.018, ww - 0.018, ww + 0.018, Z_FLOOR + 0.12, Z_FLOOR + 0.86, RED, "FBLR")

    def rail_w(sx, a, b):
        D.box(sx - 0.03, sx + 0.03, a, b, Z_FLOOR + 0.06, Z_FLOOR + 0.12, RED, "LRTD")
        D.box(sx - 0.04, sx + 0.04, a, b, Z_FLOOR + 0.86, Z_FLOOR + 0.93, RED, "LRTD")
        n = int((b - a) / 0.11)
        for k in range(1, n):
            x = a + (b - a) * k / n
            D.box(sx - 0.018, sx + 0.018, x - 0.018, x + 0.018, Z_FLOOR + 0.12, Z_FLOOR + 0.86, RED, "FBLR")
    rail_s(su0 + 0.75 + 0.17, sE0 - 0.17, col_w)
    rail_s(sE1 + 0.17, su1 - 0.75 - 0.17, col_w)
    rail_w(su0 + 0.15, OFF_B + 0.08, col_w - 0.17)
    rail_w(su1 - 0.15, OFF_B + 0.08, col_w - 0.17)
    # centre steps down to the front walk (walkable). (export pass, review defect 4) as wide as the bowed bay (3.2 m;
    # Street View ~3.3), low cast-stone cheek blocks at the bottom treads, one red handrail on the centre line
    s_mid = (sc0 + sc1) / 2
    a, b = sc0, sc1
    zgs = min(w.g(s_mid, wc + 1.5), w.g(a, wc + 1.5), w.g(b, wc + 1.5))
    n = max(1, round((Z_FLOOR - zgs) / 0.18))
    rise = (Z_FLOOR - zgs) / n
    for k in range(n - 1):
        w0 = wc + 0.04 + k * 0.30
        M.box(a, b, w0, w0 + 0.30, zgs - 0.3, Z_FLOOR - (k + 1) * rise, CAST, "FTLR")
    w_end = wc + 0.04 + (n - 1) * 0.30
    wk0 = max(wc + 0.04, w_end - 0.90)                                         # cheek blocks: last ~3 treads
    for x0, x1 in ((a - 0.45, a), (b, b + 0.45)):
        M.box(x0, x1, wk0, w_end, zgs - 0.3, zgs + 0.50, CAST, "FBTLR")
    x = s_mid
    D.box(x - 0.025, x + 0.025, wc + 0.02, wc + 0.07, Z_FLOOR, Z_FLOOR + 0.92, RED, "FBLR")
    D.box(x - 0.025, x + 0.025, w_end - 0.05, w_end, zgs, zgs + 0.92, RED, "FBLR")
    D.face([(x - 0.025, wc + 0.04, Z_FLOOR + 0.92), (x + 0.025, wc + 0.04, Z_FLOOR + 0.92),
            (x + 0.025, w_end - 0.03, zgs + 0.92), (x - 0.025, w_end - 0.03, zgs + 0.92)], (0, 0, 1), RED)
    D.face([(x - 0.025, wc + 0.04, Z_FLOOR + 0.87), (x + 0.025, wc + 0.04, Z_FLOOR + 0.87),
            (x + 0.025, w_end - 0.03, zgs + 0.87), (x - 0.025, w_end - 0.03, zgs + 0.87)], (0, 0, -1), RED)
    for sgn in (-1, 1):                                                         # rail sides
        D.face([(x + sgn * 0.025, wc + 0.04, Z_FLOOR + 0.87), (x + sgn * 0.025, w_end - 0.03, zgs + 0.87),
                (x + sgn * 0.025, w_end - 0.03, zgs + 0.92), (x + sgn * 0.025, wc + 0.04, Z_FLOOR + 0.92)],
               (sgn, 0, 0), RED)
    for mb, cname, suf, collide in ((w.mb, "PORCH", "porch", True), (w.db, "TRIM_DETAIL", "detail", False)):
        ob = bpy.data.objects.new(f"F_Porch_{suf}", mb.mesh(f"F_Porch_{suf}"))
        coll(cname).objects.link(ob)
        ob.matrix_world = w.M
        if not collide:
            ob["cm_collide"] = 0
    return n, round(zgs, 2)


PORCH_STEPS = porch()


# ================================================================== DORMERS (window fronts on the massing prisms)
def dormer_front(name, a, b, z_eave, z_ridge, arched=False):
    w = Wall(name, a, b)
    sc = w.L / 2
    if arched:
        r = 0.36
        x0, x1 = sc - r, sc + r
        zs, zh = 25.45, 26.95
        zt = zh - r
        w.db.box(x0, x1, 0.0, 0.006, zs, zt, GLASS, "F")
        w.db.face([(s_, 0.006, z_) for s_, z_ in arch_poly(sc, zt, r)], (0, 1, 0), GLASS)
        P, Q = arch_poly(sc, zt, r + 0.08), arch_poly(sc, zt, r)
        for k in range(len(P) - 1):
            w.db.face([(P[k][0], 0.05, P[k][1]), (P[k + 1][0], 0.05, P[k + 1][1]),
                       (Q[k + 1][0], 0.05, Q[k + 1][1]), (Q[k][0], 0.05, Q[k][1])], (0, 1, 0), WHITE)
        w.db.box(x0 - 0.08, x0, 0.0, 0.05, zs, zt, WHITE, "FLR")
        w.db.box(x1, x1 + 0.08, 0.0, 0.05, zs, zt, WHITE, "FLR")
        w.db.box(sc - 0.015, sc + 0.015, 0.006, 0.03, zs, zh - 0.02, WHITE, "FLR")
        w.db.box(x0, x1, 0.006, 0.03, zt - 0.015, zt + 0.015, WHITE, "FTD")
        w.db.box(x0 - 0.12, x1 + 0.12, 0.0, 0.08, zs - 0.07, zs, WHITE, "FTDLR")
    else:
        x0, x1, zs, zh = sc - 0.42, sc + 0.42, 25.45, 26.80
        w.db.box(x0, x1, 0.0, 0.006, zs, zh, GLASS, "F")
        sash(w, x0, x1, zs, zh, 0.006, (3, 2), d=0.04)
        for xa, xb in ((x0 - 0.10, x0), (x1, x1 + 0.10)):
            w.db.box(xa, xb, 0.0, 0.06, zs, zh, WHITE, "FLR")                # casing
        w.db.box(x0 - 0.10, x1 + 0.10, 0.0, 0.06, zh, zh + 0.10, WHITE, "FTLR")
        w.db.box(x0 - 0.14, x1 + 0.14, 0.0, 0.09, zs - 0.07, zs, WHITE, "FTDLR")
    # pediment: horizontal cornice + raking boards (white)
    w.db.box(-0.06, w.L + 0.06, 0.0, 0.12, z_eave - 0.12, z_eave + 0.02, WHITE, "FTDLR")
    w.db.bar(-0.06, z_eave - 0.02, sc, z_ridge - 0.02, 0.0, 0.10, 0.14, WHITE)
    w.db.bar(sc, z_ridge - 0.02, w.L + 0.06, z_eave - 0.02, 0.0, 0.10, 0.14, WHITE)
    ob = bpy.data.objects.new(f"F_{name}_detail", w.db.mesh(f"F_{name}_detail"))
    coll("ROOF_DETAIL").objects.link(ob)
    ob.matrix_world = w.M
    ob["cm_collide"] = 0


for k, uc in enumerate(DORMERS_S):
    h = DS["w"] / 2
    dormer_front(f"Dormer_S{k + 1}", (uc - h, DS["v0"]), (uc + h, DS["v0"]), DS["z_eave"], DS["z_ridge"])
h = DE["w"] / 2
dormer_front("Dormer_E", (DE["u1"], DE["vc"] - h), (DE["u1"], DE["vc"] + h), DE["z_eave"], DE["z_ridge"], arched=True)


# ================================================================== ROOFS (world-space builder)
rd = MB()                    # roof trim: all detail (no collision)


def fxyz(P, N, m, mb=None):
    (mb or rd).face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox(u0, u1, v0, v1, z0, z1, m, sides="SNEWTD", mb=None):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        fxyz([(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m, mb)
    if "T" in sides:
        fxyz([(p.x, p.y, z1) for p in c], (0, 0, 1), m, mb)
    if "D" in sides:
        fxyz([(p.x, p.y, z0) for p in c], (0, 0, -1), m, mb)


def W3(u, v, z):
    return (*G(u, v), z)


nrm_u = Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0))
nrm_v = Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0))

# --- gambrel raking cornices (W and E ends): white fascia over the slab end, closed soffit back to the brick skin,
# dentils under the soffit's outer edge (Street View: dentilled raking cornice)
RK_D = 0.18                                                     # depth of the rake box below the slab underside
v_lo = GAM["ve0"] + 0.45 / GAM["b"]                             # where the soffit clears the cornice return (z > 25.0)
v_hi = GAM["ve1"] - 0.45 / GAM["b"]
pv = [v_lo] + [v for v in GAM_BREAKS_V] + [v_hi]
for u_r, u_w, sg in ((GAM["u1"], U1 + OFF_B, +1), (GAM["u0"], U0 - OFF_B, -1)):
    uf = u_r + sg * 0.03
    for va, vb in zip(pv, pv[1:]):
        za, zb = gam_z(va), gam_z(vb)
        fxyz([W3(uf, va, za - T - RK_D), W3(uf, vb, zb - T - RK_D), W3(uf, vb, zb + 0.02), W3(uf, va, za + 0.02)],
             tuple(nrm_u * sg), WHITE)
        fxyz([W3(u_w, va, za - T - RK_D), W3(uf, va, za - T - RK_D), W3(uf, vb, zb - T - RK_D), W3(u_w, vb, zb - T - RK_D)],
             (0, 0, -1), WHITE)
        fxyz([W3(u_r, va, za + 0.02), W3(uf, va, za + 0.02), W3(uf, vb, zb + 0.02), W3(u_r, vb, zb + 0.02)], (0, 0, 1), WHITE)
    for va, sgn in ((v_lo, -1), (v_hi, +1)):                    # end caps
        z = gam_z(va)
        fxyz([W3(u_w, va, z - T - RK_D), W3(uf, va, z - T - RK_D), W3(uf, va, z + 0.02), W3(u_w, va, z + 0.02)],
             tuple(nrm_v * sgn), WHITE)
    nd = int((v_hi - v_lo - 0.2) / 0.2)
    for k in range(nd + 1):
        v = v_lo + 0.12 + k * 0.2
        if v + 0.04 > v_hi:
            break
        zt = gam_z(v) - T - RK_D + 0.005
        ua, ub = sorted((u_r - sg * 0.12, u_r + sg * 0.0))
        gbox(ua, ub, v - 0.04, v + 0.04, zt - 0.11, zt, WHITE, "SNEWD")

# --- wing N raking cornice
u_lo = WING["ur"] - (WING["zr"] - 25.45) / WING["aW"]
u_hi = WING["ur"] + (WING["zr"] - 25.45) / WING["aE"]
vf, v_w = WING["v1"] + 0.03, V1 + OFF_B
pu = [u_lo, WING["ur"], u_hi]
for ua, ub in zip(pu, pu[1:]):
    za, zb = wing_z(ua), wing_z(ub)
    fxyz([W3(ua, vf, za - T - RK_D), W3(ub, vf, zb - T - RK_D), W3(ub, vf, zb + 0.02), W3(ua, vf, za + 0.02)],
         tuple(nrm_v), WHITE)
    fxyz([W3(ua, v_w, za - T - RK_D), W3(ua, vf, za - T - RK_D), W3(ub, vf, zb - T - RK_D), W3(ub, v_w, zb - T - RK_D)],
         (0, 0, -1), WHITE)
    fxyz([W3(ua, WING["v1"], za + 0.02), W3(ua, vf, za + 0.02), W3(ub, vf, zb + 0.02), W3(ub, WING["v1"], zb + 0.02)],
         (0, 0, 1), WHITE)
for ua, sgn in ((u_lo, -1), (u_hi, +1)):
    z = wing_z(ua)
    fxyz([W3(ua, v_w, z - T - RK_D), W3(ua, vf, z - T - RK_D), W3(ua, vf, z + 0.02), W3(ua, v_w, z + 0.02)],
         tuple(nrm_u * sgn), WHITE)
nd = int((u_hi - u_lo - 0.2) / 0.2)
for k in range(nd + 1):
    u = u_lo + 0.12 + k * 0.2
    if u + 0.04 > u_hi:
        break
    zt = wing_z(u) - T - RK_D + 0.005
    gbox(u - 0.04, u + 0.04, WING["v1"] - 0.12, WING["v1"], zt - 0.11, zt, WHITE, "SNEWD")

# (no ridge caps: a 3 cm cap lifted the ridge cells 0.08-0.10 m over a lidar ridge that already reads 0.04-0.07 low,
# pushing roof_residual_median_abs from 0.109 to 0.152)

# --- chimney corbels + stone caps (within the lidar tops)
for nm, u0, u1, v0, v1, ztop in CHIMNEYS:
    gbox(u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, ztop - 0.48, ztop - 0.33, BRICK)
    # stone cap 1 cm over the stack top; its top is a ring around a recessed dark flue (review: a flue face lying on the
    # cap top z-fought; the flue is not raised because the W stack is already 0.01 over its lidar top)
    ca, cb, cc, cd = u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05
    fa, fb, fc, fd = u0 + 0.12, u1 - 0.12, v0 + 0.12, v1 - 0.12
    zc, zf = ztop + 0.01, ztop + 0.01 - 0.05
    gbox(ca, cb, cc, cd, ztop - 0.10, zc, CAST, "SNEWD")
    for P in (((ca, cc), (cb, cc), (fb, fc), (fa, fc)), ((cb, cc), (cb, cd), (fb, fd), (fb, fc)),
              ((cb, cd), (ca, cd), (fa, fd), (fb, fd)), ((ca, cd), (ca, cc), (fa, fc), (fa, fd))):
        fxyz([W3(u, v, zc) for u, v in P], (0, 0, 1), CAST)                                # cap top ring
    for (ua, va), (ub, vb) in (((fa, fc), (fb, fc)), ((fb, fc), (fb, fd)), ((fb, fd), (fa, fd)), ((fa, fd), (fa, fc))):
        A, B = Vector(W3(ua, va, 0)), Vector(W3(ub, vb, 0))
        nn = -Vector(((B - A).y, -(B - A).x, 0))                                         # inward-facing flue walls
        fxyz([W3(ua, va, zf), W3(ub, vb, zf), W3(ub, vb, zc), W3(ua, va, zc)], tuple(nn), DARK)
    fxyz([W3(fa, fc, zf), W3(fb, fc, zf), W3(fb, fd, zf), W3(fa, fd, zf)], (0, 0, 1), DARK)  # flue floor 5 cm down

ob = bpy.data.objects.new("F_Roof_detail", rd.mesh("F_Roof_detail"))
coll("ROOF_DETAIL").objects.link(ob)
ob["cm_collide"] = 0

# --- (export pass, review defect 7) two 0.15 m white posts under the addition's NW eave corner (back-lot and W-lot
# Street View; lidar eave to u 280.36 / v 47.12). The open corner bay behind them is not modelled (brick kept).
pb = MB()
for pu, pv_ in ((280.35, 47.15), (280.35, 46.20)):
    zg_p = gz(*G(pu, pv_)) - 0.10
    gbox(pu - 0.075, pu + 0.075, pv_ - 0.075, pv_ + 0.075, zg_p, ADD["z_eave"] - 0.2, WHITE, "SNEW", mb=pb)
ob = bpy.data.objects.new("F_Add_posts", pb.mesh("F_Add_posts"))
coll("TRIM_DETAIL").objects.link(ob)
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
print("PORCH_STEPS", PORCH_STEPS)
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" and not o.name.startswith("SIGN_")
                           for m in o.data.materials}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
