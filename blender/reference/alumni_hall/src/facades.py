# Alumni Hall (Central Catholic High School gymnasium, 1978) facades + roofs for CMU Sim. Re-runnable:
#   blender -b blender/alumni_hall.blend --python blender/reference/alumni_hall/src/facades.py
# 1. re-execs massing.py (rebuilds ALUMNI_HALL_MASSING from the lidar lines; no verify / save),
# 2. rebuilds every other child collection of ALUMNI_HALL (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
#
# Imagery (reference only; Street View Mar 2025 on S Neville St: pano at the school-lot entrance looking ESE at the
# annex (h 96-120), pano opposite the west face (h 40 / 72, head-on); Google 3D obliques from S, E (h 252), NE, NW):
#   West (Neville St): a flat brick south section (v 86.05-98.1) with a light louvre, a low brick enclosure on the
#       step in the bank, a service door and wall-packs; then 5 recessed panels (4.9 m) between 0.6 m piers up to a
#       2.3 m corner pier at the north. Each panel: a clerestory band of blue-grey glass (~0.9 m) right under a flush
#       brick frieze, plain brick below with a stepped edge strip at both sides (the "double lines" in the photos).
#   East (lot / field): the same rhythm. Lidar wall returns: flat section / piers at u -26.72, panel zone -26.95,
#       first panel edge at v ~99.0 (returns -26.6..-26.8 up to v 98.7, -27.0 from v 99.3).
#   South (yard over the tunnel portal): flat brick; 4 pairs of narrow slit windows high up (3D oblique, ~5.5 m
#       apart); lower wall hidden by sheds / bleachers (not modeled).
#   North annex: tier C (north-most) is an open entrance porch: 5 deep brick fins under a 1.5 m brick fascia; a
#       yellow "Welcome! / Visitor Parking" sign on tier B's west face (Street View h104); a dark door on tier A's west face by the gym
#       corner. The gym's north wall above the annex is blank brick (3D oblique).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, th = +18.45 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the measured line.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "alumni_hall", "ALUMNI_HALL"
SRC = ROOT + "/blender/reference/alumni_hall/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
M_W, M_E, M_S, M_N = MS["M_W"], MS["M_E"], MS["M_S"], MS["M_N"]
A_W, A_E, A_N = MS["A_W"], MS["A_E"], MS["A_N"]
B_W, B_E, B_N = MS["B_W"], MS["B_E"], MS["B_N"]
C_W, C_E, C_N = MS["C_W"], MS["C_E"], MS["C_N"]
Z_ROOF, Z_PAR, Z_ANNEX = MS["Z_ROOF"], MS["Z_PAR"], MS["Z_ANNEX"]
CWE, CS = MS["CORE_WE"], MS["CORE_S"]

Z_WIN0, Z_WIN1 = 2.80, 3.70        # clerestory glass (Street View head-on: ~0.9 m band, top ~1.85 m below the coping)
R_PANEL, R_GLASS = 0.20, 0.30      # recess of the panel brick / glass behind the pier line (lidar: ~0.2 m)
PANEL, PIER = 4.90, 0.60
Z_SOFFIT = -0.45                   # annex porch: underside of the brick fascia (openings ~2.65 m)

BRICK, METAL, MEMB = "MAT_BrickRed", "MAT_MetalPanel", "MAT_RoofMembraneDark"
GLASS, DARK = "MAT_Glass", "MAT_MullionDark"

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


# ------------------------------------------------------------------ materials
def mat(name, rgb, rough, metal=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, alpha)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = True    # every face is built facing outward (review: culled renders show no holes)
    return m


assert all(n in bpy.data.materials for n in (BRICK, METAL, MEMB))   # from massing.py
mat(GLASS, (0.10, 0.14, 0.18), 0.08, 0.25)          # blue-grey tinted clerestory / slit glazing (shared name)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)            # window frames, dark bronze doors, wall-packs (shared name)
mat("MAT_SignYellow", (0.84, 0.76, 0.42), 0.6)      # "Welcome!" visitor sign
mat("MAT_SignWhite", (0.88, 0.88, 0.86), 0.5)       # "B" door label plate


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

    def face(s, pts, nrm, m):
        P = [V(*p) for p in pts]
        N = V(*nrm)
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

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_s(s, u, w0, w1, z0, z1, sign, m):
        """face at s = u (normal sign * s) spanning w0..w1, z0..z1"""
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
        s.mb, s.db = MB(), MB()          # facade, non-colliding detail

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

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
    for mb, cname, suf in ((wall.mb, f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ elements
def skin(mb, s0, s1, z0, z1, holes, m, w_out, w_in):
    """Flat skin face at w_out with rectangular holes (s0,s1,za,zb); each hole gets reveals back to w_in."""
    H = [(max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)) for h in holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb) in H:
        mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, za, 1, m)


def clerestory(wall, s0, s1):
    """Glass band in a recessed panel at w = -R_GLASS with a dark frame and 2 mullions (3 lites)."""
    wall.mb.rect_w(s0, s1, Z_WIN0, Z_WIN1, -R_GLASS, 1, GLASS)
    fd0, fd1 = -R_GLASS, -R_GLASS + 0.07
    wall.db.box(s0, s1, fd0, fd1, Z_WIN1 - 0.07, Z_WIN1, DARK, "FD")
    wall.db.box(s0, s1, fd0, fd1, Z_WIN0 + 0.02, Z_WIN0 + 0.09, DARK, "FT")
    for k in range(4):
        x = s0 + (s1 - s0) * k / 3
        wall.db.box(max(s0, x - 0.04), min(s1, x + 0.04), fd0, fd1, Z_WIN0 + 0.09, Z_WIN1 - 0.07, DARK, "FLR")
    wall.mb.box(s0, s1, -R_GLASS, -0.08, Z_WIN0 - 0.06, Z_WIN0 + 0.02, METAL, "FTD")      # metal sill


def gym_long(wall, panels, zb, side):
    """W / E face: flush frieze, piers / flat sections on the measured line, recessed panels (list of s ranges)
    with a stepped edge strip and a clerestory band. Core face sits at w = -CWE (massing.py)."""
    mb = wall.mb
    L = wall.L
    mb.rect_w(0, L, Z_WIN1, Z_ROOF, 0, 1, BRICK)                                 # frieze
    mb.rect_z(0, L, -CWE, 0, Z_ROOF, 1, BRICK)                                   # closes the core gap at the roof
    solid, u = [], 0.0
    for a, b in panels:
        solid.append((u, a))
        u = b
    solid.append((u, L))
    for a, b in solid:
        mb.rect_w(a, b, zb, Z_WIN1, 0, 1, BRICK)
    for a, b in panels:
        mb.rect_s(a, -R_GLASS, 0, zb, Z_WIN1, 1, BRICK)                          # pier returns
        mb.rect_s(b, -R_GLASS, 0, zb, Z_WIN1, -1, BRICK)
        mb.rect_z(a, b, -R_GLASS, 0, Z_WIN1, -1, BRICK)                          # frieze soffit over the glass
        st = 0.30                                                                # stepped edge strips
        mb.rect_w(a, a + st, zb, Z_WIN0 - 0.06, -0.10, 1, BRICK)
        mb.rect_w(b - st, b, zb, Z_WIN0 - 0.06, -0.10, 1, BRICK)
        mb.rect_s(a + st, -R_PANEL, -0.10, zb, Z_WIN0 - 0.06, 1, BRICK)
        mb.rect_s(b - st, -R_PANEL, -0.10, zb, Z_WIN0 - 0.06, -1, BRICK)
        mb.rect_w(a + st, b - st, zb, Z_WIN0 - 0.06, -R_PANEL, 1, BRICK)        # panel brick (up to the sill)
        clerestory(wall, a, b)                                                   # glass across the whole panel
    # end caps where the core is inset but no other skin closes it (north end; the S skin closes the south end)
    if side == "W":
        mb.rect_s(0, -CWE, 0, zb, Z_ROOF, -1, BRICK)
    else:
        mb.rect_s(L, -CWE, 0, zb, Z_ROOF, 1, BRICK)
    mb.box(-0.02, L + 0.02, 0.0, 0.04, Z_PAR - 0.13, Z_PAR + 0.02, METAL, "FTDLR")   # coping fascia lip


def panels_from(v_first, s_of_v):
    out = []
    v = v_first
    for _ in range(5):
        a, b = sorted((s_of_v(v), s_of_v(v + PANEL)))
        out.append((a, b))
        v += PANEL + PIER
    return sorted(out)                                       # gym_long walks the panels in ascending s


def wallpack(wall, s, z):
    wall.db.box(s - 0.18, s + 0.18, 0.0, 0.20, z - 0.14, z + 0.14, DARK, "FTDLR")


# ================================================================== WEST (S Neville St)
w = Wall("Gym_W", (M_W, M_N), (M_W, M_S))                  # s = M_N - v (north -> south)
sv = lambda v: M_N - v
zb = w.ground(w=1.0) - 0.4
gym_long(w, panels_from(98.10, sv), zb, "W")                # panels v 98.10..125.00, 2.28 m corner pier (Street View)
zl = w.ground(sv(92.0), sv(86.5), w=1.5)                    # lower yard south of the bank step (DEM -4.7)
w.mb.box(sv(97.40), sv(95.65), 0.0, 0.04, -1.95, -1.15, METAL, "FTDLR")               # louvre
w.db.box(sv(97.45), sv(95.60), 0.04, 0.07, -1.20, -1.15, DARK, "FTD")                  # louvre hood
w.mb.box(sv(98.40), sv(95.00), 0.0, 2.20, zb, -1.95, BRICK, "FLR")                    # low brick enclosure (lidar top -1.95)
w.mb.box(sv(98.45), sv(94.95), 0.0, 2.25, -1.95, -1.87, METAL, "FTDLR")                # its cap
w.mb.box(sv(93.60), sv(92.60), 0.0, 0.05, zl, zl + 2.20, METAL, "FTLR")               # service door "D"
w.db.box(sv(93.66), sv(92.54), 0.0, 0.07, zl + 2.20, zl + 2.27, DARK, "FTDLR")
wallpack(w, sv(95.30), 4.0)
wallpack(w, sv(94.90), -1.0)
emit(w, "W")

# ================================================================== EAST (parking lot / field)
w = Wall("Gym_E", (M_E, M_S), (M_E, M_N))                  # s = v - M_S (south -> north)
sv = lambda v: v - M_S
zb = w.ground(w=1.0) - 0.4
gym_long(w, panels_from(99.00, sv), zb, "E")                # lidar: panel zone starts at v ~99.0
zg = w.ground(sv(96.0), sv(98.5), w=1.5)
w.mb.box(sv(88.50), sv(90.00), 0.0, 0.04, -1.90, -1.10, METAL, "FTDLR")               # louvre (3D oblique)
w.db.box(sv(88.45), sv(90.05), 0.04, 0.07, -1.15, -1.10, DARK, "FTD")
w.mb.box(sv(96.40), sv(98.20), 0.0, 0.05, zg, zg + 2.25, DARK, "FTLR")                # double service door
w.db.box(sv(97.28), sv(97.32), 0.05, 0.07, zg, zg + 2.25, METAL, "FLR")
w.db.box(sv(96.34), sv(98.26), 0.0, 0.08, zg + 2.25, zg + 2.32, DARK, "FTDLR")
wallpack(w, sv(97.30), zg + 2.9)
emit(w, "E")

# ================================================================== SOUTH (yard above the tunnel portal)
w = Wall("Gym_S", (M_W, M_S), (M_E, M_S))                  # s = u - M_W (west -> east)
su = lambda u: u - M_W
zb = w.ground(w=1.0) - 0.4
holes = []
for c in (-48.85, -43.06, -37.60, -32.16):                  # 4 pairs of slit windows (3D oblique from the south)
    for a, b in ((c - 0.90, c - 0.30), (c + 0.30, c + 0.90)):
        holes.append((su(a), su(b), 2.55, 3.75))
        w.mb.rect_w(su(a), su(b), 2.55, 3.75, -0.15, 1, GLASS)
        w.mb.box(su(a), su(b), -0.15, 0.03, 2.49, 2.57, METAL, "FTDLR")         # sill
zd = w.ground(su(-52.8), su(-51.4), w=1.5)
holes.append((su(-52.60), su(-51.60), zd, zd + 2.20))       # service door at the SW (low yard)
w.mb.rect_w(su(-52.60), su(-51.60), zd, zd + 2.20, -0.12, 1, METAL)
for a, b in ((-46.4, -44.2), (-35.5, -33.3)):              # light louvres between slit pairs 1-2 / 3-4 (3D from the S)
    w.db.box(su(a), su(b), 0.0, 0.04, 3.35, 3.70, METAL, "FTDLR")
skin(w.mb, 0, w.L, zb, Z_ROOF, holes, BRICK, 0.0, -CS)
w.mb.rect_z(0, w.L, -CS, 0, Z_ROOF, 1, BRICK)
w.mb.box(-0.02, w.L + 0.02, 0.0, 0.04, Z_PAR - 0.13, Z_PAR + 0.02, METAL, "FTDLR")   # coping fascia lip
emit(w, "S")

# ================================================================== NORTH: gym coping lip + annex
w = Wall("Gym_N", (M_E, M_N), (M_W, M_N))
w.mb.box(-0.02, w.L + 0.02, 0.0, 0.04, Z_PAR - 0.13, Z_PAR + 0.02, METAL, "FTDLR")
emit(w, "N")

# annex outline incl. the porch (tier C), counter-clockwise (outward = right of each edge)
OUT = [(A_W, M_N), (A_W, A_N), (B_W, A_N), (B_W, B_N), (C_W, B_N), (C_W, C_N), (C_E, C_N), (C_E, B_N),
       (B_E, B_N), (B_E, A_N), (A_E, A_N), (A_E, M_N)][::-1]
for i in range(len(OUT) - 1):                               # metal coping on every free edge (parapet returns 1.17-1.23)
    a, b = OUT[i], OUT[i + 1]
    e = Wall(f"Annex_cope{i}", a, b)
    e.mb.box(-0.03, e.L + 0.03, -0.30, 0.03, Z_ANNEX, Z_ANNEX + 0.14, METAL, "FBTDLR")
    emit(e, "N")

# porch (tier C): brick fascia / roof slab and 5 deep fins (Street View: 4 openings)
rb = Wall("Annex_porch", (0.0, 0.0), (1.0, 0.0))            # grid G: s = u, w = -v


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="FBTDLR"):
    """Axis-aligned box in grid G (w = -v in the +u wall frame). F = south, B = north, L = west, R = east."""
    mb.box(u0, u1, -v1, -v0, z0, z1, m, sides)


zp = min(gz(*G(u, C_N + 1.0)) for u in (C_W, (C_W + C_E) / 2, C_E)) - 0.3
gbox(rb.mb, C_W, C_E, B_N, C_N, Z_SOFFIT, Z_ANNEX, BRICK, "BLRD")
gbox(rb.mb, C_W, C_E, B_N, C_N, Z_SOFFIT, Z_ANNEX, MEMB, "T")
FIN = 0.40
bay = (C_E - C_W - 5 * FIN) / 4
for k in range(5):
    u0 = C_W + k * (FIN + bay)
    gbox(rb.mb, u0, u0 + FIN, B_N, C_N, zp, Z_SOFFIT, BRICK, "BLR")
emit(rb, "N")

# tier B north face: glass entrance doors in the two middle porch bays, the visitor sign further west
w = Wall("Annex_B_N", (B_E, B_N), (B_W, B_N))              # s = B_E - u, outward +v
su = lambda u: B_E - u
zd = w.ground(su(C_E), su(C_W), w=2.5)
for k in (1, 2):
    uc = C_W + FIN + k * (FIN + bay) + bay / 2              # centre of porch bay k (0..3 from the west)
    a, b = sorted((su(uc - 0.90), su(uc + 0.90)))
    w.mb.rect_w(a, b, zd, zd + 2.30, 0.02, 1, GLASS)
    for x in (a, (a + b) / 2, b):
        w.db.box(x - 0.05, x + 0.05, 0.0, 0.08, zd, zd + 2.30, DARK, "FLR")
    w.db.box(a - 0.05, b + 0.05, 0.0, 0.08, zd + 2.30, zd + 2.42, DARK, "FTD")
    w.db.box(a + 0.1, b - 0.1, 0.05, 0.10, zd + 1.0, zd + 1.05, DARK, "FTD")             # push bars
emit(w, "N")
sg = Wall("Annex_sign", (B_W, B_N), (B_W, A_N))              # tier B WEST face (Street View h104), s = B_N - v
sg.mb.box(B_N - 135.55, B_N - 134.50, 0.0, 0.03, -1.30, -0.40, "MAT_SignYellow", "FTDLR")   # ~1.05 x 0.9 m
ob = bpy.data.objects.new("SIGN_1", sg.mb.mesh("SIGN_1"))
ob["text"] = "Welcome!\n^Visitor Parking"
ob["cm_collide"] = 0
coll("FACADE_N").objects.link(ob)
ob.matrix_world = sg.M

# tier A west / east faces: dark bronze service doors next to the gym corners (west seen; east assumed symmetric)
for name, a, b, v0, v1 in (("Annex_A_W", (A_W, A_N), (A_W, M_N), A_N - 128.6, A_N - 127.6),
                           ("Annex_A_E", (A_E, M_N), (A_E, A_N), 127.6 - M_N, 128.6 - M_N)):
    w = Wall(name, a, b)
    zd = w.ground(v0, v1, w=1.5)
    w.mb.box(v0, v1, 0.0, 0.05, zd, zd + 2.20, DARK, "FTLR")
    w.db.box(v0 - 0.06, v1 + 0.06, 0.0, 0.08, zd + 2.20, zd + 2.28, DARK, "FTDLR")
    wallpack(w, (v0 + v1) / 2, zd + 2.75)
    emit(w, "N")
    if name == "Annex_A_W":                                 # white "B" door label on the north jamb (Street View h104)
        lb = Wall("Annex_label", a, b)
        lb.mb.box(A_N - 129.10, A_N - 128.80, 0.0, 0.02, -1.60, -1.25, "MAT_SignWhite", "FTDLR")
        ob = bpy.data.objects.new("SIGN_2", lb.mb.mesh("SIGN_2"))
        ob["text"] = "B"
        ob["cm_collide"] = 0
        coll("FACADE_N").objects.link(ob)
        ob.matrix_world = lb.M

# ================================================================== ROOFS
rf = Wall("Roof_seams", (0.0, 0.0), (1.0, 0.0))
ZS = Z_ROOF + 0.04                                          # 40 mm proud: no z-fight at the sim's depth precision
ui0, ui1, vi0, vi1 = M_W + 0.35, M_E - 0.35, M_S + 0.35, M_N - 0.35
v = 91.5
while v < vi1 - 0.5:                                        # light seam lines across the gym (~5.5 m, 3D top-down)
    gbox(rf.mb, ui0, ui1, v - 0.05, v + 0.05, Z_ROOF, ZS, METAL, "TFB")
    v += 5.5
for u in (-47.0, -40.3, -33.5):                             # long seams 20 mm above the cross seams
    gbox(rf.mb, u - 0.05, u + 0.05, vi0, vi1, Z_ROOF, ZS + 0.02, METAL, "TLR")
for u in (-46.0, -34.5):                                    # annex roof seams (tiers A/B)
    gbox(rf.mb, u - 0.05, u + 0.05, M_N + 0.3, A_N - 0.3, Z_ANNEX, Z_ANNEX + 0.04, METAL, "TLR")
ob = bpy.data.objects.new("F_Roof_seams", rf.mb.mesh("F_Roof_seams"))
coll("ROOFS").objects.link(ob)
ob.matrix_world = rf.M
ob["cm_collide"] = 0

# field floodlights on short masts at the south roof edge (lidar objects above the coping, z 6.2-6.5)
fl = Wall("Floodlights", (0.0, 0.0), (1.0, 0.0))
for u, v, zt in ((-52.3, 87.5, 6.5), (-39.0, 87.4, 6.2), (-27.9, 87.6, 6.2)):
    gbox(fl.db, u - 0.075, u + 0.075, v - 0.075, v + 0.075, Z_ROOF, zt - 0.70, DARK)   # 0.15 m mast
    gbox(fl.db, u - 0.90, u + 0.90, v - 0.15, v + 0.15, zt - 0.70, zt, METAL)         # ~1.8 m multi-lamp array
emit(fl, "ROOF")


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
        R3 = o.matrix_world.to_3x3()
        for p in me.polygons:
            n = R3 @ p.normal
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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
