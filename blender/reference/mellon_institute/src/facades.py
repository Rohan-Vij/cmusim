"""Mellon Institute (Janssen & Cocken, 1931-37; OSM way/25795368): facades and roofs (PASS 2). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mellon_institute.blend \
        --python blender/reference/mellon_institute/src/facades.py

1. re-execs massing.py (rebuilds MELLON_INSTITUTE_MASSING, no save), then splits M_Base into horizontal bands so the
   colonnade loggia is open: M_Base_Lo (podium + stylobate, to the 12.78 loggia floor), M_Base_Loggia (the back wall
   3.9 m behind the cornice line between the corner piers, 12.78-24.2), M_Base_Frieze (architrave + frieze, 0.55 m
   behind the cornice line, 24.2-27.0) and M_Base_Corona (the cornice, 27.0-28.2, roof on top).  Seen from above the
   block is unchanged (the corona covers the loggia), so the lidar fit does not move.
2. rebuilds every other child collection of MELLON_INSTITUTE:
     _FACADE_N/S/W/E    62 monolithic unfluted Ionic columns (16 Fifth Ave, 17 Bellefield, 17 Dithridge, 12 south
                        alley; one shared mesh), loggia ceiling beams, Fifth Ave grand stair, Bellefield doors, south
                        alley dock openings
     _WINDOW_DETAIL     the window wall behind the columns (stone surrounds, glass, bronze spandrels and mullions),
                        the bronze entrance screen on Fifth Ave
     _STONE_DETAIL      entablature mouldings, attic coping, podium coping and rustication joints, stylobate base course
     _COURTS_DETAIL     the >1000 windows of the four glazed terra-cotta light courts
     SIGN_1 / SIGN_2    "MELLON INSTITUTE" on the Fifth Ave architrave; the Bellefield entrance sign
3. box UVs (1 unit = 1 m), report, save.  Evidence and numbers: NOTES.md "Facades".
"""
import json
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "mellon_institute", "MELLON_INSTITUTE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__", "__file__": SRC + "massing.py"}
exec(open(SRC + "massing.py").read().replace("bpy.ops.wm.save_mainfile()", "pass"), MS)   # fresh massing, no save
W, UC, K, hw, tpoly, inset = MS["W"], MS["UC"], MS["K"], MS["hw"], MS["tpoly"], MS["inset"]
O8, Q4, QMAP, IMAP8 = MS["O8"], MS["Q4"], MS["QMAP"], MS["IMAP8"]
O_N, O_S, O_HW, O_CH = MS["O_N"], MS["O_S"], MS["O_HW"], MS["O_CH"]
A_N, A_S, A_HW, A_CH = MS["A_N"], MS["A_S"], MS["A_HW"], MS["A_CH"]
Q_N, Q_S, Q_HW, SP_W, SP_E = MS["Q_N"], MS["Q_S"], MS["Q_HW"], MS["SP_W"], MS["SP_E"]
LK_S, LK_N, Z_LK_HI, NW_LOW_N = MS["LK_S"], MS["LK_N"], MS["Z_LK_HI"], MS["NW_LOW_N"]
Z_ROOF, Z_APAR, Z_PL, BOT, Z_CORN = MS["Z_ROOF"], MS["Z_APAR"], MS["Z_PL"], MS["BOT"], MS["Z_CORN"]
PL_N, PL_HW = MS["PL_N"], MS["PL_HW"]
MASS = bpy.data.collections[TOP + "_MASSING"]

# ------------------------------------------------------------------------------------------------ section numbers
Z_STY = 12.78          # stylobate / loggia floor (lidar)
Z_ARCH = 24.2          # architrave soffit = column top
Z_FRIEZE_TOP = 27.0    # top of the frieze; the cornice corona projects above it
FRIEZE_IN = 0.55       # architrave/frieze face behind the cornice line
LOGGIA = 3.9           # back (window) wall behind the cornice line (lidar, N face)
COL_W = -1.35          # column axis behind the cornice line (top diameter flush with the architrave face)

# per face: columns, spacing (m, centre to centre), corner pier front width (m).  Counts from Street View (Dec 2024
# Fifth Ave and Bellefield, Mar 2024 south alley): 16 on Fifth Ave, 12 on the alley; the PSC total of 62 leaves 17 on
# each slanted side.  Spacing ~4.1 m from the Fifth Ave frontal pano (end bay clear = intercolumniation).
COLS = {"N": (16, 4.10), "W": (17, 4.00), "E": (17, 4.00), "S": (12, 4.00)}

# ------------------------------------------------------------------------------------------------ materials
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


STONE, GRANITE, TC = "MAT_Limestone", "MAT_Granite", "MAT_TerraCotta"
mat("MAT_GlassDark", (0.09, 0.11, 0.13), 0.06, 0.3)        # shared: the steel sash windows read dark in the shaded loggia
mat("MAT_DarkBronze", (0.12, 0.10, 0.08), 0.5, 0.4)        # shared: bronze frames, spandrels, entrance screen
mat("MAT_Joint", (0.30, 0.30, 0.29), 0.8)                  # shared: stone joints
mat("MAT_Void", (0.035, 0.035, 0.04), 0.9)                 # shared: open dock bays
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)              # shared: SIGN_2
mat("MAT_LimestoneDark", (0.24, 0.21, 0.17), 0.85)         # the weathered ashlar of the loggia back wall (review: about
                                                           # half the columns' value in the Fifth, Dithridge, alley panos)
mat("MAT_CopperPatina", (0.36, 0.52, 0.45), 0.5, 0.4)      # shared: green copper crown on the cornice (Google 3D)
GLASS, BRONZE, JOINT, VOID, METAL = "MAT_GlassDark", "MAT_DarkBronze", "MAT_Joint", "MAT_Void", "MAT_MetalGrey"
DARK, COPPER = "MAT_LimestoneDark", "MAT_CopperPatina"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


# ------------------------------------------------------------------------------------------------ clean previous pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(top.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for o in list(bpy.data.objects):
    if o.name.startswith(("SIGN_", "F_")) and not o.users_collection:
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------------------------------------ mesh builder
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def face(s, P, N, m):
        P = [Vector(p) for p in P]
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if N is not None and c.dot(N) < 0:
            P = P[::-1]
        if m not in s.mats:
            s.mats.append(m)
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s.mats.index(m))

    def obj(s, name, cname, collide=True, target=None):
        if not s.f:
            return None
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
        ob = bpy.data.objects.new(name, me)
        (target or coll(cname)).objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        return ob


def frame_box(mb, P, ex, ey, ez, a0, a1, b0, b1, c0, c1, m, sides="xXyYzZ"):
    if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or c1 - c0 < 1e-4:
        return
    Q = lambda a, b, c: P + ex * a + ey * b + ez * c
    F = {
        "x": ([Q(a0, b0, c0), Q(a0, b1, c0), Q(a0, b1, c1), Q(a0, b0, c1)], -ex),
        "X": ([Q(a1, b0, c0), Q(a1, b1, c0), Q(a1, b1, c1), Q(a1, b0, c1)], ex),
        "y": ([Q(a0, b0, c0), Q(a1, b0, c0), Q(a1, b0, c1), Q(a0, b0, c1)], -ey),
        "Y": ([Q(a0, b1, c0), Q(a1, b1, c0), Q(a1, b1, c1), Q(a0, b1, c1)], ey),
        "z": ([Q(a0, b0, c0), Q(a1, b0, c0), Q(a1, b1, c0), Q(a0, b1, c0)], -ez),
        "Z": ([Q(a0, b0, c1), Q(a1, b0, c1), Q(a1, b1, c1), Q(a0, b1, c1)], ez),
    }
    for k in sides:
        mb.face(*F[k], m)


EZ = Vector((0, 0, 1))


def wv(u, v, z=0.0):
    return Vector((*W(u, v), z))


class Face:
    """Vertical plane along the plan segment a -> b (u, v), travelled CCW round the block, so the outward normal is
    to the right of travel.  Local coords: s along the face, w outward (0 = on the line), z absolute."""

    def __init__(s, a, b):
        s.a = Vector(a)
        d = Vector(b) - s.a
        s.L = d.length
        s.tu = d / s.L
        s.nu = Vector((s.tu.y, -s.tu.x))
        s.p0 = wv(*s.a)
        s.t = wv(*s.tu) - wv(0, 0)
        s.n = wv(*s.nu) - wv(0, 0)

    def uv(s, sv, w):
        q = s.a + s.tu * sv + s.nu * w
        return (q.x, q.y)

    def P(s, sv, w, z):
        return s.p0 + s.t * sv + s.n * w + EZ * z

    def box(s, mb, a0, a1, w0, w1, z0, z1, m, sides="xXyYzZ"):
        frame_box(mb, s.p0, s.t, s.n, EZ, a0, a1, w0, w1, z0, z1, m, sides)

    def rect(s, mb, a0, a1, z0, z1, w, m):
        if a1 - a0 > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(a0, w, z0), s.P(a1, w, z0), s.P(a1, w, z1), s.P(a0, w, z1)], s.n, m)

    def ground(s, sv, w=1.0):
        return gz(*W(*s.uv(sv, w)))

    def yaw(s):
        return math.atan2(s.t.y, s.t.x)


FACES = {"S": Face(O8[0], O8[1]), "E": Face(O8[2], O8[3]), "N": Face(O8[4], O8[5]), "W": Face(O8[6], O8[7])}
for k, f in FACES.items():
    n, sp = COLS[k]
    f.ncol, f.sp = n, sp
    f.pier = (f.L - (n + 1) * sp + 1.83) / 2          # corner pier front width (end bay clear = intercolumniation)
    f.e = f.pier + sp - 0.915                          # first column axis from the face end
    f.cols = [f.e + i * sp for i in range(n)]

# ------------------------------------------------------------------------------------------------ 1. open the loggia
ob = bpy.data.objects.get("M_Base")
if ob is not None:
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
ring = MS["ring"]
ring("M_Base_Lo", O8, Q4, QMAP, BOT, Z_STY, Z_STY, STONE, STONE)                     # podium + stylobate, loggia floor
d = FRIEZE_IN
OF = tpoly(O_N - d, O_S + d, inset(O_HW, d), O_CH - 0.586 * d)
ring("M_Base_Frieze", OF, Q4, QMAP, Z_ARCH, Z_FRIEZE_TOP, Z_FRIEZE_TOP, STONE, STONE)  # loggia ceiling at 24.2
ring("M_Base_Corona", O8, Q4, QMAP, Z_FRIEZE_TOP, Z_ROOF, Z_ROOF, STONE, "MAT_RoofMembraneRed")

# loggia band: the window wall LOGGIA behind the cornice line between the corner piers, piers and chamfers full out
lp, back = [], set()
for k, i0, i1 in (("S", 0, 1), ("E", 2, 3), ("N", 4, 5), ("W", 6, 7)):
    f = FACES[k]
    back.add(len(lp) + 2)                                  # the recessed back wall segment: dark ashlar
    lp += [O8[i0], f.uv(f.pier, 0), f.uv(f.pier, -LOGGIA), f.uv(f.L - f.pier, -LOGGIA), f.uv(f.L - f.pier, 0), O8[i1]]
mb = MB()
for i in range(len(lp)):
    a, b = lp[i], lp[(i + 1) % len(lp)]
    if (Vector(a) - Vector(b)).length < 1e-4:
        continue
    t = (Vector(b) - Vector(a)).normalized()
    nrm = wv(t.y, -t.x) - wv(0, 0)
    mb.face([wv(*a, Z_STY), wv(*b, Z_STY), wv(*b, Z_ARCH), wv(*a, Z_ARCH)], nrm, DARK if i in back else STONE)
for i in range(4):
    a, b = Q4[i], Q4[(i + 1) % 4]
    t = (Vector(b) - Vector(a)).normalized()
    nrm = wv(-t.y, t.x) - wv(0, 0)                       # court walls face into the courts
    mb.face([wv(*a, Z_STY), wv(*b, Z_STY), wv(*b, Z_ARCH), wv(*a, Z_ARCH)], nrm, TC)
mb.obj("M_Base_Loggia", None, target=MASS)
MS["PLAN"]["M_Base"] = MS["PLAN"].get("M_Base_Lo")

# ------------------------------------------------------------------------------------------------ 2a. Ionic column
NSEG = 16


def column_mesh():
    """One unfluted Ionic limestone column, local frame: x along the face, y across, z from the stylobate (0) to the
    architrave soffit (11.42).  Shaft 1.83 m at the base tapering to 1.53 m (PSC: ~6 ft / 5 ft)."""
    H = Z_ARCH - Z_STY
    prof = [(0.30, 1.05), (0.52, 1.05), (0.52, 0.97), (0.70, 0.97), (0.80, 0.915), (H - 0.86, 0.765),
            (H - 0.86, 0.83), (H - 0.74, 0.83), (H - 0.74, 0.80), (H - 0.58, 0.95)]
    bm = bmesh.new()
    rings = []
    for z, r in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * (k + 0.5) / NSEG), r * math.sin(2 * math.pi * (k + 0.5) / NSEG), z))
                      for k in range(NSEG)])
    for A, B in zip(rings, rings[1:]):
        for k in range(NSEG):
            l = (k + 1) % NSEG
            bm.faces.new((A[k], A[l], B[l], B[k]))
    bm.faces.new(rings[-1])                                  # echinus top (under the cushion)

    def bx(x0, x1, y0, y1, z0, z1):
        v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in q])

    bx(-1.15, 1.15, -1.15, 1.15, 0.0, 0.30)                   # plinth
    bx(-0.98, 0.98, -0.86, 0.86, H - 0.58, H - 0.22)         # volute cushion (balusters to the sides)
    bx(-1.06, 1.06, -1.06, 1.06, H - 0.22, H)                # abacus
    # volutes: two 8-sided scrolls on each end of the cushion, axis across the face (front and back show the spiral)
    for sx in (-1.0, 1.0):
        vs = []
        for yy in (-0.9, 0.9):
            vs.append([bm.verts.new((sx * 0.98 + 0.36 * math.cos(2 * math.pi * k / 8 + math.pi / 8) * 0.9, yy,
                                     H - 0.60 + 0.36 * math.sin(2 * math.pi * k / 8 + math.pi / 8))) for k in range(8)])
        for k in range(8):
            l = (k + 1) % 8
            bm.faces.new((vs[0][k], vs[0][l], vs[1][l], vs[1][k]))
        bm.faces.new(vs[0][::-1])
        bm.faces.new(vs[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("F_IonicColumn")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[STONE])
    return me


COL_ME = column_mesh()
for k, f in FACES.items():
    c = coll("FACADE_" + k)
    for i, a in enumerate(f.cols):
        o = bpy.data.objects.new(f"F_Column_{k}{i + 1:02d}", COL_ME)
        o.matrix_world = Matrix.Translation(f.P(a, COL_W, Z_STY)) @ Matrix.Rotation(f.yaw(), 4, "Z")
        c.objects.link(o)

# ------------------------------------------------------------------------------------------------ 2b. loggia: beams, windows
WIN = MB()          # glass, bronze, surrounds (no collide)
for k, f in FACES.items():
    mbk = MB()
    # ceiling beams from each column (and each pier face) back to the window wall
    for a in f.cols:
        f.box(mbk, a - 0.5, a + 0.5, -LOGGIA, COL_W - 1.0, Z_ARCH - 0.45, Z_ARCH, STONE, "xXYz")
    # bays between columns
    nb = f.ncol - 1
    mid = (nb - 1) / 2.0
    for i in range(nb):
        ac = (f.cols[i] + f.cols[i + 1]) / 2
        wall = -LOGGIA
        centre = i in {"W": (7, 8), "E": (7, 8), "S": (5, 6), "N": ()}[k]   # full-height glazed bays (Street View)
        if k == "N" and abs(i - mid) > 1.1:
            # Fifth Ave: the wall behind the colonnade is blank dark ashlar (Street View Dec 2024 frontal pano), with
            # only a narrow slit in the bays between columns 4-5 and 12-13 (u UC -+ 16.4)
            if abs(abs(i - mid) - 4) < 0.1:
                hwid, z0, z1 = 0.25, Z_STY + 0.75, Z_ARCH - 1.25
                f.box(WIN, ac - hwid - 0.18, ac - hwid, wall, wall + 0.10, z0 - 0.2, z1 + 0.2, DARK, "xXYZ")
                f.box(WIN, ac + hwid, ac + hwid + 0.18, wall, wall + 0.10, z0 - 0.2, z1 + 0.2, DARK, "xXYZ")
                f.box(WIN, ac - hwid, ac + hwid, wall, wall + 0.10, z1, z1 + 0.2, DARK, "zYZ")
                f.box(WIN, ac - hwid, ac + hwid, wall, wall + 0.12, z0 - 0.2, z0, DARK, "YZ")
                f.rect(WIN, ac - hwid, ac + hwid, z0, z1, wall + 0.01, GLASS)
            continue
        if k == "N":
            # Fifth Ave main entrance: a three-bay bronze screen (between columns 7-8, 8-9, 9-10), bronze doors in the
            # centre bay only, bronze panels under the transom in the side bays
            door = abs(i - mid) < 0.1
            hwid, z0, zd, z1 = 1.35, Z_STY, Z_STY + 4.6, Z_ARCH - 1.1
            f.box(WIN, ac - hwid - 0.35, ac - hwid, wall, wall + 0.14, z0, z1 + 0.35, DARK, "xXYZ")
            f.box(WIN, ac + hwid, ac + hwid + 0.35, wall, wall + 0.14, z0, z1 + 0.35, DARK, "xXYZ")
            f.box(WIN, ac - hwid, ac + hwid, wall, wall + 0.14, z1, z1 + 0.35, DARK, "zYZ")
            f.rect(WIN, ac - hwid, ac + hwid, z0 if door else zd, z1, wall + 0.01, GLASS)
            if not door:
                f.rect(WIN, ac - hwid, ac + hwid, z0, zd, wall + 0.01, BRONZE)
            for bz in [zd] + [zd + 0.62 * j for j in range(1, 11) if zd + 0.62 * j < z1 - 0.1]:
                f.box(WIN, ac - hwid, ac + hwid, wall, wall + (0.10 if bz == zd else 0.05), bz - (0.12 if bz == zd else 0.03), bz + (0.12 if bz == zd else 0.03), BRONZE, "Yz")
            for j in range(1, 6):
                xa = ac - hwid + j * 2 * hwid / 6
                f.box(WIN, xa - (0.06 if j == 3 else 0.03), xa + (0.06 if j == 3 else 0.03), wall, wall + 0.06, z0, z1, BRONZE, "xXY")
            continue
        wide = centre
        hwid = 1.0 if wide else 0.35        # ordinary bays: ~0.7 m slits (review, panos)
        z0, z1 = Z_STY + 0.75, Z_ARCH - 1.25
        # stone surround (the same weathered ashlar as the wall)
        f.box(WIN, ac - hwid - 0.22, ac - hwid, wall, wall + 0.10, z0 - 0.25, z1 + 0.25, DARK, "xXYZ")
        f.box(WIN, ac + hwid, ac + hwid + 0.22, wall, wall + 0.10, z0 - 0.25, z1 + 0.25, DARK, "xXYZ")
        f.box(WIN, ac - hwid, ac + hwid, wall, wall + 0.10, z1, z1 + 0.25, DARK, "zYZ")
        f.box(WIN, ac - hwid, ac + hwid, wall, wall + 0.14, z0 - 0.25, z0, DARK, "YZ")
        f.rect(WIN, ac - hwid, ac + hwid, z0, z1, wall + 0.01, GLASS)
        # three tiers: bronze spandrels between them, a muntin grid of steel sash
        tier = (z1 - z0 - 2 * 0.7) / 3
        for j in (1, 2):
            zs = z0 + j * tier + (j - 1) * 0.7
            f.rect(WIN, ac - hwid, ac + hwid, zs, zs + 0.7, wall + 0.02, BRONZE)
        nv = 3 if wide else 1
        for j in range(1, nv + 1):
            xa = ac - hwid + j * 2 * hwid / (nv + 1)
            f.box(WIN, xa - 0.035, xa + 0.035, wall, wall + 0.05, z0, z1, BRONZE, "xXY")
        for t in range(3):
            zt0 = z0 + t * (tier + 0.7)
            for q in (1, 2):
                zq = zt0 + q * tier / 3
                f.box(WIN, ac - hwid, ac + hwid, wall, wall + 0.04, zq - 0.03, zq + 0.03, BRONZE, "Yz")
    mbk.obj(f"F_LoggiaBeams_{k}", "FACADE_" + k)
WIN.obj("F_LoggiaWindows", "WINDOW_DETAIL", collide=False)

# ------------------------------------------------------------------------------------------------ 2c. stone mouldings
ST = MB()


def ring_strip(mb, outer, z0, z1, proud, m, sides="yYzZ"):
    """a moulding strip round a CCW ring: `proud` metres outside each edge, from z0 to z1 (no end caps)"""
    n = len(outer)
    for i in range(n):
        a, b = outer[i], outer[(i + 1) % n]
        if (Vector(a) - Vector(b)).length < 0.05:
            continue
        f = Face(a, b)
        f.box(mb, 0.0, f.L, -0.02, proud, z0, z1, m, sides.replace("y", ""))


# architrave: two fasciae; bed mould under the corona; crown on the blocking course; attic coping
ring_strip(ST, OF, Z_ARCH + 0.55, Z_ARCH + 0.62, 0.05, STONE)
ring_strip(ST, OF, Z_ARCH + 1.15, Z_ARCH + 1.30, 0.10, STONE)                   # architrave crown / frieze base
ring_strip(ST, OF, Z_FRIEZE_TOP - 0.30, Z_FRIEZE_TOP, 0.30, STONE)              # bed mould (dentil course)
ring_strip(ST, O8, Z_ROOF - 0.12, Z_ROOF + 0.02, 0.10, STONE)                          # corona crown
CU = MB()                                                    # green copper crown on the cornice lip (Google 3D)
for i in range(len(O8)):
    fc = Face(O8[i], O8[(i + 1) % len(O8)])
    fc.box(CU, 0.0, fc.L, -0.25, 0.02, Z_CORN - 0.02, Z_CORN + 0.13, COPPER, "yYZ")
CU.obj("F_CopperCrown", "STONE_DETAIL", collide=False)
A8 = tpoly(A_N, A_S, A_HW, A_CH)
ring_strip(ST, A8, Z_APAR - 0.22, Z_APAR, 0.10, STONE)                          # attic coping
ring_strip(ST, A8, Z_ROOF, Z_ROOF + 0.35, 0.08, STONE)                          # attic plinth course
# stylobate: base course on the platform and a cap under the column plinths
for k, f in FACES.items():
    f.box(ST, -0.2, f.L + 0.2, -0.02, 0.12, Z_PL, Z_PL + 0.35, GRANITE, "YZ")
    f.box(ST, 0.0, f.L, -0.02, 0.06, Z_STY - 0.18, Z_STY + 0.02, STONE, "YZz")

# podium: coping at the platform edge and rustication joints every 0.8 m down to the street
plat = MS["ccw"](MS["plat"])
o8set = {(round(p[0], 3), round(p[1], 3)) for p in O8}
for i in range(len(plat)):
    a, b = plat[i], plat[(i + 1) % len(plat)]
    if (round(a[0], 3), round(a[1], 3)) in o8set and (round(b[0], 3), round(b[1], 3)) in o8set:
        continue                                          # an edge against the building, not a podium face
    f = Face(a, b)
    if f.L < 0.5:
        continue
    f.box(ST, 0.0, f.L, -0.02, 0.10, Z_PL - 0.30, Z_PL + 0.03, STONE, "YZz")
    npc = max(1, int(f.L // 4))
    for q in range(npc):
        s0, s1 = f.L * q / npc, f.L * (q + 1) / npc
        g = max(f.ground(s0 + 0.05), f.ground((s0 + s1) / 2), f.ground(s1 - 0.05))
        z = Z_PL - 1.1
        while z > g + 0.15:
            f.rect(ST, s0, s1, z - 0.025, z + 0.025, 0.008, JOINT)
            z -= 0.8
# south face (alley): the podium wall runs down to the alley under the colonnade: same rustication
fS = FACES["S"]
npc = int(fS.L // 4)
for q in range(npc):
    s0, s1 = fS.L * q / npc, fS.L * (q + 1) / npc
    g = max(fS.ground(s0 + 0.05, 2.0), fS.ground((s0 + s1) / 2, 2.0), fS.ground(s1 - 0.05, 2.0))
    z = Z_PL - 1.1
    while z > g + 0.15:
        fS.rect(ST, s0, s1, z - 0.025, z + 0.025, 0.008, JOINT)
        z -= 0.8
ST.obj("F_StoneDetail", "STONE_DETAIL", collide=False)

# ------------------------------------------------------------------------------------------------ 2d. street-level openings
# south alley: three dock bays in the podium (Street View, Mar 2024): offsets from the face centre, width
SB = MB()
for off, wd in ((-17.5, 4.8), (-3.1, 5.6), (12.6, 6.1)):
    sc = fS.L / 2 + off                     # S face runs west -> east
    g = fS.ground(sc, 2.0)
    fS.rect(SB, sc - wd / 2, sc + wd / 2, g - 0.3, g + 4.4, 0.012, VOID)
    fS.box(SB, sc - wd / 2 - 0.3, sc + wd / 2 + 0.3, -0.02, 0.10, g + 4.4, g + 4.85, STONE, "xXYZz")
SB.obj("F_AlleyDocks", "FACADE_S")

# Bellefield Ave: the sidewalk entrance in the podium (a recessed glass door between two grey steel double doors)
plat_w = Face((UC - hw(PL_HW, PL_N), PL_N), (UC - hw(PL_HW, MS["PL_S"]), MS["PL_S"]))     # runs north -> south
BD = MB()
for vc, kind in ((224.4, "steel"), (220.0, "glass"), (215.6, "steel")):
    sc = plat_w.L * (PL_N - vc) / (PL_N - MS["PL_S"])
    g = plat_w.ground(sc, 1.5)
    hwid = 1.0 if kind == "steel" else 0.85
    if kind == "steel":
        plat_w.box(BD, sc - hwid, sc + hwid, -0.02, 0.03, g, g + 2.6, METAL, "xXYZ")
        plat_w.rect(BD, sc - 0.02, sc + 0.02, g + 0.05, g + 2.55, 0.035, JOINT)
    else:
        plat_w.rect(BD, sc - hwid, sc + hwid, g, g + 2.6, 0.012, GLASS)
        plat_w.box(BD, sc - hwid - 0.12, sc - hwid, -0.02, 0.06, g, g + 2.72, BRONZE, "xXYZ")
        plat_w.box(BD, sc + hwid, sc + hwid + 0.12, -0.02, 0.06, g, g + 2.72, BRONZE, "xXYZ")
        plat_w.box(BD, sc - hwid, sc + hwid, -0.02, 0.06, g + 2.6, g + 2.72, BRONZE, "zYZ")
    plat_w.box(BD, sc - hwid - 0.35, sc + hwid + 0.35, -0.02, 0.12, g + 2.75, g + 3.0, STONE, "xXYZz")   # lintel
BD.obj("F_BellefieldDoors", "DOOR_DETAIL", collide=False)

# Fifth Ave: the granite grand stair from the platform terrace down to the sidewalk (Street View Dec 2024: about
# eight risers across most of the front; below the lidar's 1.5 m floor, so the massing leaves it out)
fN = FACES["N"]
GS = MB()
# about 66 m wide (UC-32 .. UC+34, Dec 2024 pano); the lower risers sink into the rising grade at the east end.
# One stepped solid (profile in w-z, extruded along the face): no coplanar cheeks between the risers (review).
fst = Face((UC + 34.0, PL_N), (UC - 32.0, PL_N))          # runs west along the terrace edge, normal north
prof = [(-0.05, 8.0), (3.2, 8.0)]
for k in range(8, 0, -1):
    prof += [(0.40 * k, Z_PL - 0.19 * k), (0.40 * (k - 1), Z_PL - 0.19 * k)]
prof[-1] = (-0.05, Z_PL - 0.19)
pa = [fst.P(0.0, w, z) for w, z in prof]
pb = [fst.P(fst.L, w, z) for w, z in prof]
GS.face(pa, -fst.t, GRANITE)
GS.face(pb[::-1], fst.t, GRANITE)
for i in range(len(prof)):
    j = (i + 1) % len(prof)
    q = [pa[i], pa[j], pb[j], pb[i]]
    GS.face(q, None, GRANITE)
GS.obj("F_GrandStair", "FACADE_N")
_gs = bpy.data.objects["F_GrandStair"].data                  # side faces: point them out of the solid
_bm = bmesh.new(); _bm.from_mesh(_gs); bmesh.ops.recalc_face_normals(_bm, faces=_bm.faces); _bm.to_mesh(_gs); _bm.free()

# ------------------------------------------------------------------------------------------------ 2e. light courts
# glazed ivory terra cotta: a window every ~2.4 m on eight floors (-0.3 .. 34), skipped where the connecting wings,
# the NW court infill or the spine plant cover the wall
CW = MB()
FLOOR = (34.0 + 0.3) / 8


def covered(v, z, side):
    if LK_S - 0.2 < v < MS["LK_N"] + 0.2 and z < Z_LK_HI + 0.5:
        return True
    if side == "W" and MS["LK_N"] < v < NW_LOW_N + 0.2 and z < MS["Z_NW_LOW"] + 0.5:
        return True
    return False


def court_wall(a, b, side, ztop, centre):
    """windows on the wall a - b, on the side that faces the court centre"""
    f = Face(a, b)
    if f.nu.dot(Vector(centre) - (Vector(a) + Vector(b)) / 2) < 0:
        f = Face(b, a)
    n = max(1, int(f.L // 2.4))
    for i in range(n):
        sc = f.L * (i + 0.5) / n
        uu, vv = f.uv(sc, 0.0)
        g = max(-0.3, f.ground(sc, 1.0))
        for fl in range(8):
            z0 = -0.3 + fl * FLOOR + 1.0
            z1 = z0 + 2.3
            if z0 < g + 0.4 or z1 > ztop - 0.5 or covered(vv, z0, side):
                continue
            f.rect(CW, sc - 0.6, sc + 0.6, z0, z1, 0.015, GLASS)


wcq = lambda v: UC - hw(Q_HW, v)
ecq = lambda v: UC + hw(Q_HW, v)
ZC = MS["Z_SLOPE1"]
for side in ("W", "E"):
    if side == "W":
        outer_a, outer_b = (wcq(Q_N), Q_N), (wcq(Q_S), Q_S)          # west court wall, court to the east
        spine_a, spine_b = (SP_W, Q_S), (SP_W, Q_N)                  # spine west face
        s_a, s_b = (SP_W, Q_S), (wcq(Q_S), Q_S)
        n_a, n_b = (wcq(Q_N), Q_N), (SP_W, Q_N)
    else:
        outer_a, outer_b = (ecq(Q_S), Q_S), (ecq(Q_N), Q_N)
        spine_a, spine_b = (SP_E, Q_N), (SP_E, Q_S)
        s_a, s_b = (ecq(Q_S), Q_S), (SP_E, Q_S)
        n_a, n_b = (SP_E, Q_N), (ecq(Q_N), Q_N)
    cen = ((wcq(220) + SP_W) / 2 if side == "W" else (ecq(220) + SP_E) / 2, (Q_S + Q_N) / 2)
    for a, b, zt in ((outer_a, outer_b, ZC), (spine_a, spine_b, MS["Z_SPINE"]), (s_a, s_b, ZC), (n_a, n_b, ZC)):
        court_wall(a, b, side, zt, cen)
CW.obj("F_CourtWindows", "COURTS_DETAIL", collide=False)

# ------------------------------------------------------------------------------------------------ signs
def sign(name, f, sc, w, z0, z1, text, m, proud=0.03):
    mb = MB()
    f.box(mb, sc - w / 2, sc + w / 2, 0.0, proud, z0, z1, m)
    o = mb.obj(name, "SIGN_DETAIL", collide=False)
    o["text"] = text
    return o


# the inscription carved on the Fifth Ave architrave, centred over the entrance (Street View Dec 2024)
mbs = MB()
fN.box(mbs, fN.L / 2 - 5.5, fN.L / 2 + 5.5, -FRIEZE_IN - 0.01, -FRIEZE_IN + 0.02, Z_ARCH + 0.68, Z_ARCH + 1.12, STONE)
o = mbs.obj("SIGN_1", "SIGN_DETAIL", collide=False)
o["text"] = "MELLON INSTITUTE"
# Bellefield entrance: CMU-style dark sign panel beside the doors (wording not legible in the Dec 2024 pano: a note)
sc2 = plat_w.L * (PL_N - 218.0) / (PL_N - MS["PL_S"])
g2 = plat_w.ground(sc2, 1.5)
sign("SIGN_2", plat_w, sc2, 1.5, g2 + 1.25, g2 + 1.65, "(Carnegie Mellon sign panel, wording not legible)", "MAT_SignPanel", 0.04)

# ------------------------------------------------------------------------------------------------ 3. UVs, report, save
def _all_objs(c):
    out = list(c.objects)
    for chl in c.children:
        out += _all_objs(chl)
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
mats = sorted({s.material.name for o in _all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("MATS", len(mats), mats)
print("FACES", {k: (round(f.L, 2), f.ncol, f.sp, round(f.pier, 2)) for k, f in FACES.items()})
print("GRADES", {k: round(f.ground(f.L / 2, 4.0), 2) for k, f in FACES.items()})
bpy.ops.wm.save_mainfile()
