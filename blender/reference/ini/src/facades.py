# Information Networking Institute (4616 Henry St, front on Winthrop St) facades + roofs for CMU Sim. Re-runnable:
#   blender -b blender/ini.blend --python blender/reference/ini/src/facades.py
# 1. re-execs massing.py (rebuilds INI_MASSING; no verify / save), 2. rebuilds every other child collection of INI
# (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
#
# Imagery (reference only, nothing saved). Street View Nov 2024: Winthrop St pano at the south tower (u -197.8,
# v 120.6; head-on, camera fitted to the door sill 2.85 and the coping 14.27 -> rows below), Winthrop/Zebina corner
# pano (u -217.6, v 120.4; h 20 / 40 / 345), Henry St lot pano (u -203.6, v 178.6; h 183, zoomed). Street View Nov 2020:
# Zebina Way pano (u -220.5, v 141.3; h 25 / 80 / 150, 1.5 m from the west wall).
#   Rows (all elevations): R1 sill 4.85 head 6.00, R2 7.75-8.95, R3 10.75-12.00. Openings are punched ribbons in deep
#       reveals (~0.3 m) with dark frames, a light metal sill and 1-3 lites; smooth off-white stucco everywhere.
#   South: west of the tower R2/R3 = 5.5 m window (u -218.2..-212.7), vent-pipe pier, 8.6 m window (-211.3..-202.7),
#       1.65 m pier, 1.3 m window next to the tower. East of the tower R1/R2/R3 = 6.4 m windows (-193.3..-186.9).
#       Ground floor west: louvre under the 5.5 m window, grey roll-up door (-211.0..-208.6), red/grey "ini" sign and
#       address plaque, glazed entrance (sidelight + door + transom) against the tower. Red serif "Carnegie Mellon
#       University" letters above the R3 window at the SW corner.
#   West (Zebina Way): R2/R3 four windows each (3.1-4.2 m, 1.2 m piers); the Winthrop level is blank (part buried).
#   North (Henry St lot): the half-round north tower; R3 7 m window + 1.15 m window west of it with "Carnegie Mellon
#       University" above, a steel guardrail on the roof behind the parapet; the NW annex has a dark standing-seam
#       roof falling north; the rear block east of the tower holds the Henry St entrance (glass door, "ini" sign,
#       "4616"), a window above; the main block's NE part shows R2/R3 windows over the neighbour.
#   East: party wall, plain stucco.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, th = +5.5 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the measured line.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "ini", "INI"
SRC = ROOT + "/blender/reference/ini/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
M_W, M_E, M_S, M_N = MS["M_W"], MS["M_E"], MS["M_S"], MS["M_N"]
CORE, PAR_W, Z_PAR = MS["CORE"], MS["PAR_W"], MS["Z_PAR"]
z_roof, z_annex = MS["z_roof"], MS["z_annex"]
ST_W, ST_E, ST_S, ST_N, ST_R, Z_ST = (MS[k] for k in ("ST_W", "ST_E", "ST_S", "ST_N", "ST_R", "Z_ST"))
NT_W, NT_E, NT_S, NT_N, NT_R, Z_NT = (MS[k] for k in ("NT_W", "NT_E", "NT_S", "NT_N", "NT_R", "Z_NT"))
AX_W, AX_E, AX_N = MS["AX_W"], MS["AX_E"], MS["AX_N"]
RB_W, RB_E, RB_N, Z_RB = MS["RB_W"], MS["RB_E"], MS["RB_N"], MS["Z_RB"]
roundrectG = MS["roundrectG"]
ZPB = min(z_roof(M_W + PAR_W), z_roof(M_E - PAR_W)) - 0.05     # parapet underside (massing.py): skin top

R1, R2, R3 = (4.85, 6.00), (7.75, 8.95), (10.75, 12.00)          # window rows (sill, head)
W_GL, W_FR = -0.26, -0.20                                       # glass plane / frame front behind the wall face
STUCCO, MEMB, METAL = "MAT_StuccoWhite", "MAT_RoofMembrane", "MAT_MetalPanel"
GLASS, DARK, MDARK = "MAT_Glass", "MAT_MullionDark", "MAT_MetalPanelDark"
SIGNW, SIGND = "MAT_SignWhite", "MAT_SignDark"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzG(u, v):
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


# ------------------------------------------------------------------ materials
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


assert all(n in bpy.data.materials for n in (STUCCO, MEMB, METAL))   # from massing.py
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)     # dark reflective ribbon glazing (shared name)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                  # dark window frames, door frames, lamps (shared name)
mat(MDARK, (0.27, 0.27, 0.27), 0.45, 0.5)                 # NW annex standing-seam roof + eave/rake trim (charcoal)
mat(SIGNW, (0.88, 0.88, 0.86), 0.5)                       # letters on stucco: panel in the wall colour
mat(SIGND, (0.25, 0.26, 0.27), 0.5)                       # dark grey address plaque

# the NW annex roof is dark standing-seam metal (Henry St lot), not membrane
_ax = bpy.data.objects["M_AnnexNW"].data
for i, m in enumerate(_ax.materials):
    if m and m.name == MEMB:
        _ax.materials[i] = bpy.data.materials[MDARK]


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
        """vertical n-gon (pipe) centred at (cs, cw)"""
        P = [(cs + r * math.cos(2 * math.pi * (k + .5) / n), cw + r * math.sin(2 * math.pi * (k + .5) / n)) for k in range(n)]
        for k in range(n):
            a, b = P[k], P[(k + 1) % n]
            mid = ((a[0] + b[0]) / 2 - cs, (a[1] + b[1]) / 2 - cw)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        if "T" in caps:
            s.face([(p[0], p[1], z1) for p in P], (0, 0, 1), m)
        if "D" in caps:
            s.face([(p[0], p[1], z0) for p in P], (0, 0, -1), m)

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
    for mb, cname, suf in ((wall.mb, side if side == "ROOFS" else f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


SIGNS = []


def sign(wall, s0, s1, z0, z1, text, m=SIGNW, side="S", w0=0.0, t=0.02):
    n = len(SIGNS) + 1
    mb = MB()
    mb.box(s0, s1, w0, w0 + t, z0, z1, m, "FTDLR")
    ob = bpy.data.objects.new(f"SIGN_{n}", mb.mesh(f"SIGN_{n}"))
    ob["text"] = text
    ob["cm_collide"] = 0
    coll(f"FACADE_{side}").objects.link(ob)
    ob.matrix_world = wall.M
    SIGNS.append(ob.name)


# ------------------------------------------------------------------ elements
def skin(mb, s0, s1, z0, z1, holes, m, w_out, w_in):
    """Flat skin face at w_out with rectangular holes (s0,s1,za,zb[,w_in]); each hole gets reveals back to w_in."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            H.append((a, b, za, zb, h[4] if len(h) > 4 else w_in))      # w_in None: plain gap (no reveals)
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


def window(wall, holes, s0, s1, row, lites=None):
    """Punched ribbon window: opening in the skin, dark glass deep in the reveal, dark frame + mullions, metal sill."""
    z0, z1 = row
    holes.append((s0, s1, z0, z1))
    wall.mb.rect_w(s0, s1, z0, z1, W_GL, 1, GLASS)
    n = lites or max(1, int(round((s1 - s0) / 1.9)))
    fd0, fd1, fw = W_GL, W_FR, 0.06
    wall.db.box(s0, s1, fd0, fd1, z1 - fw, z1, DARK, "FD")
    wall.db.box(s0, s1, fd0, fd1, z0 + 0.01, z0 + 0.01 + fw, DARK, "FT")
    for k in range(n + 1):
        x = s0 + (s1 - s0) * k / n
        a, b = max(s0, x - (fw if k in (0, n) else 0.035)), min(s1, x + (fw if k in (0, n) else 0.035))
        if k == 0:
            a, b = s0, s0 + fw
        if k == n:
            a, b = s1 - fw, s1
        wall.db.box(a, b, fd0, fd1, z0 + 0.01 + fw, z1 - fw, DARK, "FLR" if 0 < k < n else ("FR" if k == 0 else "FL"))
    wall.mb.box(s0 - 0.03, s1 + 0.03, W_GL, 0.05, z0 - 0.04, z0 + 0.01, METAL, "FTDLR")   # light metal sill


def lamp(wall, s, z, arm=0.35, m=METAL):
    wall.db.box(s - 0.04, s + 0.04, 0.0, arm, z - 0.03, z + 0.03, m, "FTDLR")                 # arm
    wall.db.box(s - 0.13, s + 0.13, arm - 0.12, arm + 0.12, z - 0.16, z + 0.02, m, "FBTDLR")  # head


def coping_lip(wall, s0=None, s1=None):
    s0 = -0.02 if s0 is None else s0
    s1 = wall.L + 0.02 if s1 is None else s1
    wall.mb.box(s0, s1, 0.0, 0.04, Z_PAR - 0.14, Z_PAR + 0.02, METAL, "FTDLR")


# ================================================================== SOUTH (Winthrop St)
w = Wall("Main_S", (M_W, M_S), (M_E, M_S))                  # s = u - M_W (west -> east), outward -v
su = lambda u: u - M_W
zb = w.ground(w=1.0) - 0.4
holes = []
for row in (R2, R3):
    window(w, holes, su(-218.20), su(-212.70), row, 3)
    window(w, holes, su(-211.30), su(-202.70), row, 5)
    window(w, holes, su(-201.05), su(-199.75), row, 1)
for row in (R1, R2, R3):
    window(w, holes, su(-193.30), su(-186.90), row, 3)       # R1: 3 lites (Street View head-on)
# entrance: aluminium sidelight + door with a transom, against the tower
zd = gzG(-200.6, 125.0)
a, b = su(-201.40), su(-199.75)
holes.append((a, b, zd, R1[1], -0.18))
w.mb.rect_w(a, b, zd, R1[1], -0.16, 1, GLASS)
for x0, x1 in ((a, a + 0.07), (su(-200.78), su(-200.70)), (b - 0.07, b)):
    w.db.box(x0, x1, -0.16, -0.08, zd, R1[1], DARK, "FLR")
for z0_, z1_ in ((zd, zd + 0.10), (zd + 2.15, zd + 2.23), (R1[1] - 0.07, R1[1])):
    w.db.box(a, b, -0.16, -0.08, z0_, z1_, DARK, "FTD")
w.db.box(su(-200.62), su(-200.58), -0.08, -0.03, zd + 0.9, zd + 1.3, METAL, "FTDLR")   # pull
# grey roll-up door
zgd = gzG(-209.8, 125.0)
a, b = su(-211.00), su(-208.60)
holes.append((a, b, zgd, 5.60, -0.22))
w.mb.rect_w(a, b, zgd, 5.60, -0.22, 1, METAL)
for k in range(1, 9):                                       # slat lines
    zz = zgd + (5.60 - zgd) * k / 9
    w.db.box(a, b, -0.22, -0.20, zz - 0.015, zz + 0.015, DARK, "FTD")
w.db.box(a, b, -0.22, -0.12, 5.30, 5.60, METAL, "FD")       # hood
# louvre under the 5.5 m window
a, b = su(-214.40), su(-212.90)
holes.append((a, b, 4.80, 5.80, -0.12))
w.mb.rect_w(a, b, 4.80, 5.80, -0.12, 1, DARK)
for k in range(8):
    zz = 4.86 + k * 0.118
    w.db.box(a + 0.03, b - 0.03, -0.12, -0.02, zz, zz + 0.05, METAL, "FTD")
holes.append((su(ST_W), su(ST_E), zb, ZPB, None))          # the tower interrupts the skin (its sides close the core gap)
skin(w.mb, 0, w.L, zb, ZPB, holes, STUCCO, 0.0, -CORE)
coping_lip(w)
# vent pipe on the pier between the two west windows, elbow into the wall over the roll-up door, ~0.6 m over the coping
w.db.prism(su(-211.95), 0.24, 0.15, 5.60, Z_PAR + 0.65, METAL, 8, "T")
w.db.box(su(-212.10), su(-211.80), 0.0, 0.24, 5.45, 5.75, METAL, "FTDLR")
w.db.box(su(-211.98), su(-211.92), 0.0, 0.10, 3.40, 5.45, METAL, "FLR")                     # small drop pipe
lamp(w, su(-218.75), 13.10)                                                                  # SW corner flood
lamp(w, su(-202.95), 5.00, 0.22, DARK)                                                       # wall lamp left of the ini logo
w.db.box(su(-202.12), su(-201.88), 0.0, 0.16, 3.45, 3.75, METAL, "FTDLR")                      # fire-department connection
w.db.prism(su(-202.00), 0.20, 0.05, 3.45, 3.75, METAL, 8, "")                                 # FDC inlet (no red material: 8-mesh budget)
sign(w, su(-202.65), su(-201.50), 4.75, 6.05, "ini\n^Information\n^Networking\n^Institute")
sign(w, su(-202.45), su(-201.75), 4.30, 4.62, "(dark grey address plaque with the red CMU tab; wording illegible in Street View)", SIGND)
sign(w, su(-218.20), su(-213.60), 12.18, 12.75, "Carnegie Mellon University")
emit(w, "S")

# ================================================================== WEST (Zebina Way)
w = Wall("Main_W", (M_W, M_N), (M_W, M_S))                  # s = M_N - v (north -> south), outward -u
sv = lambda v: M_N - v
zb = w.ground(w=1.0) - 0.4
holes = []
for v0, v1 in ((128.80, 133.00), (134.20, 138.40), (139.60, 143.60), (144.80, 147.90)):
    for row in (R2, R3):
        window(w, holes, sv(v1), sv(v0), row, 1)       # single large lites (Street View Zebina Way, review)
skin(w.mb, 0, w.L, zb, ZPB, holes, STUCCO, 0.0, -CORE)
coping_lip(w)
# grey conduit + meter near the SW corner (Street View Winthrop/Zebina corner, review)
zg = gzG(M_W - 1.0, 127.0)
w.db.box(sv(127.25), sv(126.95), 0.0, 0.08, zg, 6.0, METAL, "FLR")
w.db.box(sv(127.70), sv(127.30), 0.0, 0.18, zg + 1.2, zg + 1.75, METAL, "FTDLR")
emit(w, "W")

# ================================================================== EAST (party wall)
w = Wall("Main_E", (M_E, M_S), (M_E, M_N))                  # s = v - M_S, outward +u
zb = w.ground(w=-1.0) - 0.4
skin(w.mb, 0, w.L, zb, ZPB, [], STUCCO, 0.0, -CORE)
coping_lip(w)
emit(w, "E")

# ================================================================== NORTH (Henry St lot)
w = Wall("Main_N", (M_E, M_N), (M_W, M_N))                  # s = M_E - u (east -> west), outward +v
sn = lambda u: M_E - u
zbE = min(min(gzG(u, 148.6), gzG(u, 150.0)) for u in range(-200, -185)) - 0.4   # review: wall-line DEM dips to 5.56
z_ax = min(z_annex(M_N, AX_W), z_annex(M_N, AX_E)) - 0.10    # skin bottom over the annex (hidden inside it)
holes = []
for row in (R2, R3):
    window(w, holes, sn(-195.70), sn(-199.60), row, 2)       # NE part over the neighbour (partly seen)
window(w, holes, sn(-211.45), sn(-218.42), R3, 4)
window(w, holes, sn(-209.25), sn(-210.40), R3, 1)
skin(w.mb, sn(M_E), sn(-200.00), zbE, ZPB, holes, STUCCO, 0.0, -CORE)        # east of the rear block (s0 < s1: review fix)
skin(w.mb, sn(NT_W), sn(M_W), z_ax, ZPB, holes, STUCCO, 0.0, -CORE)          # west of the north tower, over the annex
coping_lip(w)
sign(w, sn(-212.60), sn(-218.40), 12.22, 12.80, "Carnegie Mellon University", side="N")
emit(w, "N")

# rear block (Henry St entrance), faces on its measured lines -> openings are shallow (glass proud of the face)
w = Wall("Rear_N", (RB_E, RB_N), (RB_W, RB_N))              # s = RB_E - u, outward +v
sr = lambda u: RB_E - u
zr = gzG(-203.5, RB_N + 1.0)
a, b = sr(-202.70), sr(-204.50)
w.mb.box(a, b, -0.10, 0.02, zr, zr + 2.20, GLASS, "F")                                   # glass door pair
w.mb.box(a - 0.08, b + 0.08, 0.0, 0.08, zr + 2.20, zr + 2.30, DARK, "FTD")
for x in (a, (a + b) / 2, b):
    w.db.box(x - 0.05, x + 0.05, 0.0, 0.07, zr, zr + 2.20, DARK, "FLR")
w.mb.box(a, b, 0.0, 0.025, R3[0], R3[1] + 0.10, GLASS, "F")                                # window above (R3)
for x0, x1 in ((a - 0.06, a), (b, b + 0.06)):
    w.db.box(x0, x1, 0.0, 0.07, R3[0], R3[1] + 0.10, DARK, "FLR")
w.db.box(a - 0.06, b + 0.06, 0.0, 0.07, R3[1] + 0.10, R3[1] + 0.16, DARK, "FTD")
w.mb.box(a - 0.08, b + 0.08, 0.0, 0.10, R3[0] - 0.05, R3[0], METAL, "FTDLR")
lamp(w, (a + b) / 2, zr + 2.75, 0.30, DARK)
sign(w, sr(-200.50), sr(-201.70), zr + 2.35, zr + 3.60, "ini\n^Information\n^Networking\n^Institute", side="N")
sign(w, sr(-201.65), sr(-202.40), zr + 2.15, zr + 2.50, "4616", side="N")
w.mb.box(-0.02, w.L + 0.02, 0.0, 0.04, Z_RB - 0.12, Z_RB + 0.02, METAL, "FTDLR")       # coping lip
emit(w, "N")


# ================================================================== TOWERS: metal coping bands
def ring_band(name, ring_in, z0, z1, off=0.04):
    """outward band around a CCW ring (world xy), plus the lip top"""
    mb, n = MB(), len(ring_in)
    cx = sum(p[0] for p in ring_in) / n
    cy = sum(p[1] for p in ring_in) / n
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(ring_in[i - 1]), Vector(ring_in[i]), Vector(ring_in[(i + 1) % n])
        n0 = (p1 - p0).normalized()
        n1 = (p2 - p1).normalized()
        a, b = Vector((n0.y, -n0.x)), Vector((n1.y, -n1.x))
        bis = (a + b).normalized()
        out.append(p1 + bis * off / max(0.3, bis.dot(a)))
    for i in range(n):
        A, B = out[i], out[(i + 1) % n]
        mid = (A + B) / 2
        nrm = (mid.x - cx, mid.y - cy)
        mb.face([(A.x, -A.y, z0), (B.x, -B.y, z0), (B.x, -B.y, z1), (A.x, -A.y, z1)], (nrm[0], -nrm[1], 0), METAL)
        mb.face([(A.x, -A.y, z0), (B.x, -B.y, z0), (ring_in[(i + 1) % n][0], -ring_in[(i + 1) % n][1], z0),
                 (ring_in[i][0], -ring_in[i][1], z0)], (0, 0, -1), METAL)
        mb.face([(A.x, -A.y, z1), (B.x, -B.y, z1), (ring_in[(i + 1) % n][0], -ring_in[(i + 1) % n][1], z1),
                 (ring_in[i][0], -ring_in[i][1], z1)], (0, 0, 1), METAL)
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(DETAIL).objects.link(ob)
    ob["cm_collide"] = 0


def ccw(r):
    a = 0.5 * sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


ring_band("F_TowerS_coping", ccw(roundrectG(ST_W, ST_E, ST_S, ST_N, ST_R, ("SW", "SE"), seg=7)), Z_ST - 0.14, Z_ST + 0.02)
ring_band("F_TowerN_coping", ccw(roundrectG(NT_W, NT_E, NT_S, NT_N, NT_R, ("NW", "NE"), seg=7)), Z_NT - 0.14, Z_NT + 0.02)

# south tower: wall lamp on the round front with its conduit (Street View head-on)
w = Wall("TowerS_lamp", (0.0, 0.0), (1.0, 0.0))             # grid G: s = u, w = -v
w.db.box(-196.60, -196.45, -ST_S - 0.0, -ST_S + 0.30, 6.92, 7.04, METAL, "FTDLR")
w.db.box(-196.68, -196.37, -ST_S + 0.22, -ST_S + 0.45, 6.80, 6.98, METAL, "FBTDLR")
emit(w, "S")


# ================================================================== ROOFS
def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="FBTDLR"):
    """Axis-aligned box in grid G (w = -v in the +u wall frame). F = south, B = north, L = west, R = east."""
    mb.box(u0, u1, -v1, -v0, z0, z1, m, sides)


rf = Wall("Roof", (0.0, 0.0), (1.0, 0.0))
# NW annex: standing seams down the slope + charcoal eave fascia and rake trim
for k in range(1, 21):
    u = AX_W + (AX_E - AX_W) * k / 21
    za, zb2 = z_annex(M_N, u), z_annex(AX_N, u)
    p = [(u - 0.02, -M_N, za), (u + 0.02, -M_N, za), (u + 0.02, -AX_N, zb2), (u - 0.02, -AX_N, zb2)]
    rf.db.face([(x, y, z + 0.045) for x, y, z in p], (0, 0, 1), MDARK)
    rf.db.face([(u - 0.02, -M_N, za), (u - 0.02, -AX_N, zb2), (u - 0.02, -AX_N, zb2 + 0.045), (u - 0.02, -M_N, za + 0.045)], (-1, 0, 0), MDARK)
    rf.db.face([(u + 0.02, -M_N, za), (u + 0.02, -AX_N, zb2), (u + 0.02, -AX_N, zb2 + 0.045), (u + 0.02, -M_N, za + 0.045)], (1, 0, 0), MDARK)
ze = z_annex(AX_N)
gbox(rf.mb, AX_W - 0.04, AX_E, AX_N, AX_N + 0.05, ze - 0.22, ze + 0.06, MDARK, "FBTDLR")       # eave fascia / gutter
za_s, za_n = z_annex(M_N, AX_W), z_annex(AX_N, AX_W)
p0, p1 = (AX_W - 0.04, -M_N), (AX_W - 0.04, -AX_N)
rf.mb.face([(p0[0], p0[1], za_s - 0.22), (p1[0], p1[1], za_n - 0.22), (p1[0], p1[1], za_n + 0.06), (p0[0], p0[1], za_s + 0.06)], (-1, 0, 0), MDARK)  # rake
rf.mb.face([(p0[0], p0[1], za_s + 0.06), (p1[0], p1[1], za_n + 0.06), (AX_W + 0.1, p1[1], za_n + 0.06), (AX_W + 0.1, p0[1], za_s + 0.06)], (0, 0, 1), MDARK)
# steel guardrail on the roof behind the north parapet, west of the tower (Henry St lot view)
# (posts against the inner face of the parapet; top ~0.6 m over the coping as seen over it from the lot)
VR = M_N - PAR_W - 0.06
ZR = Z_PAR + 0.60
for k in range(6):
    u = -217.40 + k * (6.80 / 5)
    gbox(rf.db, u - 0.03, u + 0.03, VR - 0.03, VR + 0.03, z_roof(u) - 0.02, ZR, METAL)
for zz in (ZR - 0.55, ZR - 0.05):
    gbox(rf.db, -217.45, -210.55, VR - 0.025, VR + 0.025, zz, zz + 0.05, METAL)
emit(rf, "ROOFS")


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
