# Carnegie Music Hall (Carnegie Institute, 4400 Forbes Ave; OSM way/154257484): facades and roofs for CMU Sim.
# Not a CMU building. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/carnegie_music_hall.blend \
#       --python blender/reference/carnegie_music_hall/src/facades.py
# 1. re-execs massing.py (rebuilds CARNEGIE_MUSIC_HALL_MASSING), 2. rebuilds every other child collection of
# CARNEGIE_MUSIC_HALL, 3. box UVs, 4. lidar check, save.
#
# Method: the massing walls ARE the ashlar. Everything here is built outward of them (rustication slabs, string
# courses, pilasters, cornices, surrounds), so openings read as recessed behind their stone surrounds without cutting
# the lidar-verified volumes. The loggia of the Forbes pavilion is real depth: massing.py (facades pass) opens the
# centre bay between the corner piers to a back wall at v 5.5.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026, Forbes Ave in front of the pavilion (u -500.7, v 27.9, headings 135-165): rusticated ground
#     storey with three arched doorways (dark green doors, grilled fanlights) at the top of a 9-riser stair between two
#     stone plinths carrying seated bronze figures; four lamp posts on the landing; a balcony string course; a loggia of
#     four free Corinthian columns between corner piers with paired pilasters, three arched windows over a balustrade
#     on the back wall with panels above; entablature with the frieze "HANDEL  BEETHOVEN  MOZART" (front), "BACH"
#     (east return), "WAGNER" (west return), "...AHMS" on the range frieze west of the pavilion; an attic balustrade in
#     three bays between the corner dies, which carry the two bronze figure groups.
#   User panos Mar/Apr 2024 from Schenley Dr Ext (west lawn, Dippy): foyer block west face = rusticated base with two
#     wall lanterns, a carved balcony panel, three arched windows above, the 20.2 cornice; the auditorium west wall set
#     back 5 m: rusticated base with square windows and one door near the south end, a string course, eight round-
#     arched two-light windows with small paired lights under them, cornice at the 17 m eave.
#   Google satellite top-down (Dec 2026): the foyer hip is glazed in panels between ribs on all faces; the pavilion hip
#     and the auditorium gable + monitor are plain metal.
#   Lidar (src/lidar_grid.py): attic balustrade top 22.4 at v 6-7.9; the front plinths top 2.35 at u -511.6..-507.9 and
#     -493.6..-490.4, v 10..13.6, figures to 4.3 / 4.1; attic figure groups to 27.0 at (u -509.6, v 6.8) and (-491.6, 6.8).
import json
import math

import bmesh
import bpy
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "carnegie_music_hall", "CARNEGIE_MUSIC_HALL"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__", "__file__": SRC + "massing.py"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (it saves; this script saves again at the end)
W = MS["W"]
PAV, PIERS, PIER_V, PAV2 = MS["PAV"], MS["PIERS"], MS["PIER_V"], MS["PAV2"]
LOGGIA_V, LOG_Z0, LOG_Z1 = MS["LOGGIA_V"], MS["LOG_Z0"], MS["LOG_Z1"]
PAV_ATTIC, FOY, FOY_ATTIC, AUD, MON = MS["PAV_ATTIC"], MS["FOY"], MS["FOY_ATTIC"], MS["AUD"], MS["MON"]
AUD_W, AUD_E, MON_W, MON_E, FOY_HIP = MS["AUD_W"], MS["AUD_E"], MS["MON_W"], MS["MON_E"], MS["FOY_HIP"]
CUT_E = MS["CUT_E"]
AUD_BAYS, GABLE_V, GABLE_RISE, MON_RISE, SHOULDER = MS["AUD_BAYS"], MS["GABLE_V"], MS["GABLE_RISE"], MS["MON_RISE"], MS["SHOULDER"]
FOY_RIDGE_E, RANGE, PAV_HIP, FOY_STEP, keep_west = MS["FOY_RIDGE_E"], MS["RANGE"], MS["PAV_HIP"], MS["FOY_STEP"], MS["keep_west"]


def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


# export pass (review defects 6, 8, 9): the Carnegie siblings' names and values for the same real materials.
#   MAT_GlassDark / MAT_DarkBronze: as carnegie_natural_history and carnegie_library_oakland (sash bars, grilles, doors,
#   lanterns and the bronze figures; metallic 0.4, so the statues no longer mirror the sky).
#   MAT_SkylightGlassGrey: NH's Forbes range glazing, because the foyer hip, the range stub and NH's range are one
#   continuous glazed roof (Google near-top-down) and must not change colour at the party line.
SAND, ROOFM, BRONZE = "MAT_Sandstone", "MAT_MetalRoof", "MAT_DarkBronze"
GLASS, SKY, DOOR = "MAT_GlassDark", "MAT_SkylightGlassGrey", "MAT_DoorGreen"
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3)                      # shared (NH, Library)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                      # shared (NH, Library)
mat(SKY, (0.66, 0.70, 0.73), 0.12, 0.2, cull=False)            # shared (NH)
mat(DOOR, (0.12, 0.24, 0.19), 0.5)                             # shared value (baker_hall): the dark green doors
for _old in ("MAT_Glass", "MAT_SkylightGlass", "MAT_Bronze"):    # names of the facade pass, no longer used
    if _old in bpy.data.materials and bpy.data.materials[_old].users == 0:
        bpy.data.materials.remove(bpy.data.materials[_old])
assert all(n in bpy.data.materials for n in (SAND, ROOFM, BRONZE))

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzu(u, v):
    return gz(*W(u, v))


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

COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [Vector(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def obj(s, name, cname, collide=True):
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
        coll(cname).objects.link(ob)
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


def P(u, v, z=0.0):
    return Vector((*W(u, v), z))


O2 = P(0, 0)


def dirv(du, dv):
    return (P(du, dv) - O2).normalized()


class F:
    """A vertical facade plane at axis = c ('v': the plane v = c, s = u; 'u': the plane u = c, s = v), outward sgn.
    Local (s, w, z): s = the plan coordinate along the face, w = distance outward of the plane, z absolute."""

    def __init__(s, axis, c, sgn):
        s.axis, s.c, s.sgn = axis, c, sgn
        s.t = dirv(1, 0) if axis == "v" else dirv(0, 1)
        s.n = dirv(0, sgn) if axis == "v" else dirv(sgn, 0)
        s.p0 = P(0, c) if axis == "v" else P(c, 0)

    def uv(s, sv, w=0.0):
        return (sv, s.c + s.sgn * w) if s.axis == "v" else (s.c + s.sgn * w, sv)

    def pt(s, sv, w, z):
        return s.p0 + s.t * sv + s.n * w + EZ * z

    def box(s, mb, a0, a1, w0, w1, z0, z1, m, sides="xXyYzZ"):
        frame_box(mb, s.p0, s.t, s.n, EZ, a0, a1, w0, w1, z0, z1, m, sides)

    def poly(s, mb, sz, w, m):
        mb.face([s.pt(a, w, z) for a, z in sz], s.n, m)

    def ground(s, sv, w=1.5):
        return gzu(*s.uv(sv, w))

    def gmin(s, a, b, w=1.5):
        return min(s.ground(a + (b - a) * k / 6, w) for k in range(7))


def cut(iv, holes):
    """subtract intervals from interval iv"""
    out = [iv]
    for h0, h1 in holes:
        nxt = []
        for a, b in out:
            if h1 <= a or h0 >= b:
                nxt.append((a, b))
                continue
            if h0 > a:
                nxt.append((a, h0))
            if h1 < b:
                nxt.append((h1, b))
        out = nxt
    return [(a, b) for a, b in out if b - a > 0.08]


# ------------------------------------------------------------------ element helpers
G_W = 0.012                       # glass / door plane outward of the wall


def arch_pts(a, b, zs, n=8, reverse=False):
    """semicircle over a..b springing at zs: points from b over the top to a"""
    r, c = (b - a) / 2, (a + b) / 2
    pts = [(c + r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return pts[::-1] if reverse else pts


def arch_ring(f, mb, a, b, zs, bw, d, m=SAND, n=8):
    """archivolt: front face and inner soffit of a ring of width bw, depth d (outward of the wall)"""
    r, c = (b - a) / 2, (a + b) / 2
    for k in range(n):
        t0, t1 = math.pi * k / n, math.pi * (k + 1) / n
        i0 = (c + r * math.cos(t0), zs + r * math.sin(t0))
        i1 = (c + r * math.cos(t1), zs + r * math.sin(t1))
        o0 = (c + (r + bw) * math.cos(t0), zs + (r + bw) * math.sin(t0))
        o1 = (c + (r + bw) * math.cos(t1), zs + (r + bw) * math.sin(t1))
        f.poly(mb, [i0, i1, o1, o0], d, m)
        tm = (t0 + t1) / 2
        nin = -(f.t * math.cos(tm) + EZ * math.sin(tm))          # soffit faces the arch centre
        mb.face([f.pt(i0[0], 0, i0[1]), f.pt(i1[0], 0, i1[1]), f.pt(i1[0], d, i1[1]), f.pt(i0[0], d, i0[1])], nin, m)
        no = f.t * math.cos(tm) + EZ * math.sin(tm)
        mb.face([f.pt(o0[0], 0, o0[1]), f.pt(o1[0], 0, o1[1]), f.pt(o1[0], d, o1[1]), f.pt(o0[0], d, o0[1])], no, m)


def arched_opening(f, mb, db, a, b, z0, zs, fill=GLASS, bw=0.32, d=0.28, key=True, mull=True, sill=True,
                   n=8, door_to=None):
    """round-arched opening a..b, sill z0, springing zs: glass (or a door to door_to with a grilled fanlight), stone
    jambs + archivolt + keystone projecting d, a bronze mullion; returns the hole (s0, s1, z0, z1) it occupies"""
    r = (b - a) / 2
    if door_to is not None:
        f.poly(mb, [(a, z0), (b, z0), (b, door_to), (a, door_to)], G_W, DOOR)
        f.poly(mb, [(a, door_to), (b, door_to)] + arch_pts(a, b, zs, n), G_W, GLASS)              # fanlight
        f.box(db, a, b, G_W, G_W + 0.08, door_to - 0.06, door_to + 0.08, BRONZE, "YzZ")       # transom
        for k in range(1, 6):                                                               # fanlight grille
            sv = a + (b - a) * k / 6
            f.box(db, sv - 0.025, sv + 0.025, G_W, G_W + 0.05, door_to + 0.08, zs + r * math.sin(math.acos(min(1, abs(sv - (a + b) / 2) / r))) - 0.02, BRONZE, "YxX")
        f.box(db, (a + b) / 2 - 0.03, (a + b) / 2 + 0.03, G_W, G_W + 0.06, z0, door_to - 0.06, BRONZE, "YxX")  # leaf meet
    else:
        f.poly(mb, [(a, z0), (b, z0)] + arch_pts(a, b, zs, n), G_W, fill)
        if mull:
            f.box(db, (a + b) / 2 - 0.05, (a + b) / 2 + 0.05, G_W, G_W + 0.08, z0, zs + r - 0.03, BRONZE, "YxX")
            f.box(db, a, b, G_W, G_W + 0.07, zs - 0.04, zs + 0.04, BRONZE, "YzZ")
    f.box(mb, a - bw, a, 0, d, z0, zs, SAND, "YxX")
    f.box(mb, b, b + bw, 0, d, z0, zs, SAND, "YxX")
    arch_ring(f, mb, a, b, zs, bw, d, n=n)
    if key:
        c = (a + b) / 2
        f.box(mb, c - 0.18, c + 0.18, 0, d + 0.06, zs + r - 0.05, zs + r + bw + 0.12, SAND, "YzZxX")
    if sill:
        f.box(mb, a - bw - 0.08, b + bw + 0.08, 0, d + 0.08, z0 - 0.16, z0, SAND, "YzZxX")
    return (a - bw - 0.1, b + bw + 0.1, z0 - 0.2, zs + r + bw + 0.15)


def rect_window(f, mb, db, a, b, z0, z1, bw=0.18, d=0.16, mull=0, transom=None, cornice=False):
    f.poly(mb, [(a, z0), (b, z0), (b, z1), (a, z1)], G_W, GLASS)
    for k in range(1, mull + 1):
        sv = a + (b - a) * k / (mull + 1)
        f.box(db, sv - 0.04, sv + 0.04, G_W, G_W + 0.07, z0, z1, BRONZE, "YxX")
    if transom:
        f.box(db, a, b, G_W, G_W + 0.07, transom - 0.04, transom + 0.04, BRONZE, "YzZ")
    f.box(mb, a - bw, a, 0, d, z0, z1, SAND, "YxX")
    f.box(mb, b, b + bw, 0, d, z0, z1, SAND, "YxX")
    f.box(mb, a - bw, b + bw, 0, d, z1, z1 + bw, SAND, "YzZxX")
    f.box(mb, a - bw - 0.06, b + bw + 0.06, 0, d + 0.06, z0 - 0.14, z0, SAND, "YzZxX")
    if cornice:
        f.box(mb, a - bw - 0.12, b + bw + 0.12, 0, d + 0.16, z1 + bw, z1 + bw + 0.18, SAND, "YzZxX")
    return (a - bw - 0.1, b + bw + 0.1, z0 - 0.2, z1 + bw + (0.3 if cornice else 0.1))


def panel(f, mb, a, b, z0, z1, t=0.12, d=0.06):
    """moulded frame of a blind panel"""
    f.box(mb, a, b, 0, d, z0, z0 + t, SAND, "YzZxX")
    f.box(mb, a, b, 0, d, z1 - t, z1, SAND, "YzZxX")
    f.box(mb, a, a + t, 0, d, z0 + t, z1 - t, SAND, "YxX")
    f.box(mb, b - t, b, 0, d, z0 + t, z1 - t, SAND, "YxX")


def rusticate(f, mb, s0, s1, z0, z1, holes=(), course=0.6, gap=0.06, proud=0.035):
    """banded rustication: courses of slabs proud of the wall with shadow joints, broken around holes"""
    n = math.ceil((z1 - z0) / course)
    zb = z1 - n * course
    for k in range(n):
        a0, a1 = zb + k * course + gap / 2, zb + (k + 1) * course - gap / 2
        for p, q in cut((s0, s1), [(h0, h1) for h0, h1, hz0, hz1 in holes if hz0 < a1 and hz1 > a0]):
            f.box(mb, p, q, 0, proud, a0, a1, SAND, "YzZxX")


def cornice(f, mb, db, s0, s1, ztop, sc=1.0, dent=True, ext=(True, True)):
    """bed mould, dentils, corona, cyma; ends run on by their projection so corners meet"""
    for dz0, dz1, pr in ((-0.95, -0.62, 0.20), (-0.50, -0.20, 0.58), (-0.20, 0.0, 0.68)):
        pr *= sc
        f.box(mb, s0 - (pr if ext[0] else 0), s1 + (pr if ext[1] else 0), 0, pr,
              ztop + dz0 * sc, ztop + dz1 * sc, SAND, "YzZxX")
    # fillet behind the dentils: as deep as the bed mould, so the dentil blocks (0.2..0.38) stand free of it
    # (review defect 11: the dentils used to sit inside a 0.4 m fillet, bottoms coplanar with it)
    f.box(mb, s0 - (0.2 * sc if ext[0] else 0), s1 + (0.2 * sc if ext[1] else 0), 0, 0.2 * sc,
          ztop - 0.62 * sc, ztop - 0.50 * sc, SAND, "YzZxX")
    if dent:
        k = math.floor((s0 + 0.15) / 0.36)
        while k * 0.36 < s1 - 0.15:
            sv = k * 0.36
            f.box(db, sv - 0.08, sv + 0.08, 0.2 * sc + 0.002, 0.38 * sc, ztop - 0.62 * sc + 0.002, ztop - 0.50 * sc - 0.002,
                  SAND, "YzxX")
            k += 1


def string_course(f, mb, s0, s1, z0, z1, pr=0.3, ext=(True, True)):
    f.box(mb, s0 - (pr if ext[0] else 0), s1 + (pr if ext[1] else 0), 0, pr, z0, z1, SAND, "YzZxX")


def pilaster(f, mb, a, b, z0, z1, d=0.2, cap=0.75):
    f.box(mb, a - 0.08, b + 0.08, 0, d + 0.08, z0, z0 + 0.45, SAND, "YZxX")            # base
    f.box(mb, a, b, 0, d, z0 + 0.45, z1 - cap, SAND, "YxX")                             # shaft
    f.box(mb, a - 0.12, b + 0.12, 0, d + 0.12, z1 - cap, z1, SAND, "YzZxX")           # capital


def prism(mb, uc, vc, z0, z1, r0, r1, m, n=12, top=False):
    pts = lambda r, z: [P(uc + r * math.cos(2 * math.pi * k / n), vc + r * math.sin(2 * math.pi * k / n), z)
                        for k in range(n)]
    A, B = pts(r0, z0), pts(r1, z1)
    for k in range(n):
        am = 2 * math.pi * (k + 0.5) / n
        N = dirv(math.cos(am), math.sin(am))
        mb.face([A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]], N, m)
    if top:
        mb.face(B, EZ, m)


def ubox(mb, u0, u1, v0, v1, z0, z1, m, sides="xXyYzZ"):
    frame_box(mb, P(0, 0), dirv(1, 0), dirv(0, 1), EZ, u0, u1, v0, v1, z0, z1, m, sides)


def eprism(mb, uc, vc, z0, z1, rx0, ry0, rx1, ry1, m=BRONZE, n=10, top=True, bot=False, du=0.0, dv=0.0):
    """tapered elliptical prism (frustum) from (uc, vc, z0) to (uc + du, vc + dv, z1)"""
    A = [P(uc + rx0 * math.cos(2 * math.pi * k / n), vc + ry0 * math.sin(2 * math.pi * k / n), z0) for k in range(n)]
    B = [P(uc + du + rx1 * math.cos(2 * math.pi * k / n), vc + dv + ry1 * math.sin(2 * math.pi * k / n), z1)
         for k in range(n)]
    for k in range(n):
        am = 2 * math.pi * (k + 0.5) / n
        mb.face([A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]], dirv(math.cos(am), math.sin(am)), m)
    up = EZ if z1 >= z0 else -EZ
    if top and rx1 > 1e-3:
        mb.face(B, up, m)
    if bot:
        mb.face(A, -up, m)


def head(mb, uc, vc, z0, h, m=BRONZE):
    eprism(mb, uc, vc, z0, z0 + 0.55 * h, 0.30 * h, 0.34 * h, 0.40 * h, 0.44 * h, m, n=8, top=False)
    eprism(mb, uc, vc, z0 + 0.55 * h, z0 + h, 0.40 * h, 0.44 * h, 0.12 * h, 0.14 * h, m, n=8)


def figure_standing(mb, uc, vc, zb, H, m=BRONZE):
    """standing draped figure facing +v: base, robe flaring to the feet, torso, shoulders, head, one arm raised
    to the chest, one hanging (review defect 8: tapered prisms, not stacked boxes; ~230 tris)"""
    h = H
    eprism(mb, uc, vc, zb, zb + 0.07 * h, 0.27 * h, 0.21 * h, 0.25 * h, 0.19 * h, m)                    # bronze base
    eprism(mb, uc, vc, zb + 0.07 * h, zb + 0.50 * h, 0.17 * h, 0.13 * h, 0.12 * h, 0.09 * h, m, top=False)  # robe
    eprism(mb, uc, vc, zb + 0.50 * h, zb + 0.74 * h, 0.12 * h, 0.09 * h, 0.15 * h, 0.09 * h, m, top=False)  # torso
    eprism(mb, uc, vc, zb + 0.74 * h, zb + 0.82 * h, 0.15 * h, 0.09 * h, 0.06 * h, 0.05 * h, m)            # shoulders
    eprism(mb, uc, vc, zb + 0.81 * h, zb + 0.86 * h, 0.045 * h, 0.045 * h, 0.04 * h, 0.04 * h, m, n=6, top=False)
    head(mb, uc, vc + 0.005 * h, zb + 0.855 * h, 0.15 * h, m)
    eprism(mb, uc + 0.16 * h, vc, zb + 0.46 * h, zb + 0.79 * h, 0.035 * h, 0.035 * h, 0.045 * h, 0.045 * h, m, n=6,
           bot=True)                                                                                    # hanging arm
    eprism(mb, uc - 0.15 * h, vc, zb + 0.78 * h, zb + 0.60 * h, 0.045 * h, 0.045 * h, 0.035 * h, 0.035 * h, m, n=6,
           du=0.08 * h, dv=0.12 * h, top=True, bot=True)                                               # arm to the chest


def figure_seated(mb, uc, vc, zb, H, m=BRONZE):
    """seated draped figure facing +v (north, to Forbes), H = seated height: drapery falling over the seat to the
    feet, lap, torso, shoulders, head, arms on the lap (~240 tris)"""
    h = H
    eprism(mb, uc, vc - 0.10 * h, zb, zb + 0.40 * h, 0.30 * h, 0.26 * h, 0.27 * h, 0.22 * h, m, top=False)  # seat + robe
    eprism(mb, uc, vc + 0.25 * h, zb, zb + 0.40 * h, 0.27 * h, 0.22 * h, 0.22 * h, 0.13 * h, m, dv=-0.06 * h)  # shins
    eprism(mb, uc, vc + 0.08 * h, zb + 0.40 * h, zb + 0.46 * h, 0.26 * h, 0.30 * h, 0.24 * h, 0.27 * h, m)    # lap
    eprism(mb, uc, vc - 0.10 * h, zb + 0.40 * h, zb + 0.72 * h, 0.19 * h, 0.14 * h, 0.21 * h, 0.12 * h, m, top=False)
    eprism(mb, uc, vc - 0.10 * h, zb + 0.72 * h, zb + 0.80 * h, 0.21 * h, 0.12 * h, 0.07 * h, 0.06 * h, m)    # shoulders
    head(mb, uc, vc - 0.08 * h, zb + 0.79 * h, 0.21 * h, m)
    for sg in (-1, 1):                                                                                 # arms on the lap
        eprism(mb, uc + sg * 0.21 * h, vc - 0.10 * h, zb + 0.74 * h, zb + 0.50 * h, 0.05 * h, 0.05 * h, 0.045 * h,
               0.045 * h, m, n=6, du=sg * 0.02 * h, dv=0.26 * h, bot=True)


def sign(f, name, a, b, z0, z1, text, w=0.0):
    sg = MB()
    f.box(sg, a, b, w + 0.004, w + 0.016, z0, z1, SAND, "YxXzZ")
    ob = sg.obj(name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


# builders: facade stone (collides), detail (no collision), rustication, glass/doors, roofs, sculpture
fa, fd, ru, rf, sc_ = MB(), MB(), MB(), MB(), MB()

PW0, PW1 = PIERS[0]             # west pier u
PE0, PE1 = PIERS[1]             # east pier u
UC = (PAV["u0"] + PAV["u1"]) / 2          # pavilion axis u -500.35
Z_ST0, Z_ST1 = 8.4, 8.8                   # balcony string course (top = loggia floor LOG_Z0)
Z_ARCH, Z_FRIEZE, Z_CORN = 18.2, 19.25, PAV["top"]   # pavilion architrave top, frieze top, cornice top
GF = 0.45                                 # Forbes sidewalk at the foot of the stair (DEM 0.3-0.6)
NRISE = 9
LAND = GF + NRISE * 0.165                 # landing / door sill 1.94
COLS = [PW1 + 0.6, -502.25, -498.45, PE0 - 0.6]   # loggia column axes (u)
BAYS = [(COLS[i] + COLS[i + 1]) / 2 for i in range(3)]
COL_V = PAV["v1"] - 0.6                   # column axis v 7.9

# ================================================================== N: Forbes pavilion front
fC = F("v", PAV["v1"], 1)                 # centre bay (ground storey + entablature) at v 8.5
fPi = F("v", PIER_V, 1)                   # pier fronts at v 9.5
fLog = F("v", LOGGIA_V, 1)                # loggia back wall at v 5.5
# ground storey: three arched doorways
holes = []
for c in BAYS:
    holes.append(arched_opening(fC, fa, fd, c - 1.15, c + 1.15, LAND, LAND + 3.05, d=0.38, bw=0.42, door_to=LAND + 2.95))
rusticate(fC, ru, PW1, PE0, GF - 0.4, Z_ST0, holes)
for a, b in PIERS:
    rusticate(fPi, ru, a, b, GF - 0.4, Z_ST0)
    string_course(fPi, fa, a, b, Z_ST0, Z_ST1, 0.32)
string_course(fC, fa, PW1, PE0, Z_ST0, Z_ST1, 0.32, ext=(False, False))
# landing, stair, plinths with the seated bronzes, lamp posts
ST_U0, ST_U1 = -507.9, -493.6             # stair between the plinths
ubox(fa, ST_U0, ST_U1, PAV["v1"] - 0.1, 10.0, GF - 0.5, LAND, SAND, "xXYZ")
tread = (13.6 - 10.0) / (NRISE - 1)
for k in range(NRISE - 1):
    ubox(fa, ST_U0, ST_U1, 10.0, 10.0 + (NRISE - 1 - k) * tread, GF - 0.5, GF + (k + 1) * 0.165, SAND, "xXYZ")
PLINTHS = [(-511.6, -507.9, -509.6, 11.8, 1.95), (-493.6, -490.4, -492.0, 12.0, 1.75)]
for a, b, uc, vc, H in PLINTHS:
    gb = min(gzu(a, 13.6), gzu(b, 13.6), GF)
    ubox(fa, a, b, 9.5, 13.6, gb - 0.5, 2.05, SAND, "xXYZ")
    ubox(fa, a - 0.1, b + 0.1, 9.5, 13.7, 2.05, 2.35, SAND, "xXYzZ")           # cap moulding
    ubox(fa, a - 0.1, b + 0.1, 9.5, 13.7, gb - 0.5, gb + 0.35, SAND, "xXYZ")  # base course
    figure_seated(sc_, uc, vc - 0.2, 2.35, H)
for uc in COLS:
    prism(fd, uc, 9.65, LAND, LAND + 2.5, 0.13, 0.10, SAND, n=8)
    prism(fd, uc, 9.65, LAND + 2.5, LAND + 2.95, 0.24, 0.24, SAND, n=8, top=True)    # globe (pale)
    prism(fd, uc, 9.65, LAND - 0.01, LAND + 0.35, 0.22, 0.22, SAND, n=8, top=True)   # foot
# loggia: four Corinthian columns on pedestals, balustrade between, back wall with arched windows + panels
for uc in COLS:
    ubox(fa, uc - 0.62, uc + 0.62, COL_V - 0.62, COL_V + 0.62, LOG_Z0, LOG_Z0 + 1.1, SAND, "xXyYZ")       # pedestal
    ubox(fa, uc - 0.7, uc + 0.7, COL_V - 0.7, COL_V + 0.7, LOG_Z0 + 0.95, LOG_Z0 + 1.1, SAND, "xXyYz")
    prism(fa, uc, COL_V, LOG_Z0 + 1.1, LOG_Z0 + 1.45, 0.62, 0.55, SAND)                                   # base
    prism(fa, uc, COL_V, LOG_Z0 + 1.45, LOG_Z1 - 1.0, 0.50, 0.43, SAND)                                   # shaft
    prism(fa, uc, COL_V, LOG_Z1 - 1.0, LOG_Z1 - 0.2, 0.45, 0.68, SAND)                                    # capital
    ubox(fa, uc - 0.75, uc + 0.75, COL_V - 0.75, COL_V + 0.75, LOG_Z1 - 0.2, LOG_Z1, SAND, "xXyYz")      # abacus
for i in range(3):
    a, b = COLS[i] + 0.62, COLS[i + 1] - 0.62
    ubox(fa, a, b, COL_V - 0.22, COL_V + 0.22, LOG_Z0, LOG_Z0 + 0.2, SAND, "yYZ")
    ubox(fa, a, b, COL_V - 0.26, COL_V + 0.26, LOG_Z0 + 0.88, LOG_Z0 + 1.1, SAND, "yYzZ")
    nb = int((b - a) / 0.3)
    for k in range(nb):
        uc = a + (k + 0.5) * (b - a) / nb
        ubox(fd, uc - 0.08, uc + 0.08, COL_V - 0.08, COL_V + 0.08, LOG_Z0 + 0.2, LOG_Z0 + 0.88, SAND, "xXyY")
for c in BAYS:
    arched_opening(fLog, fa, fd, c - 0.85, c + 0.85, 10.0, 12.3, bw=0.25, d=0.2)
    fLog.box(fa, c - 1.25, c + 1.25, 0, 0.3, 13.35, 13.55, SAND, "YzZxX")         # hood
    panel(fLog, fa, c - 1.2, c + 1.2, 13.9, 15.5)
for uc in COLS:
    pilaster(fLog, fa, uc - 0.45, uc + 0.45, LOG_Z0 + 1.1, LOG_Z1, d=0.12, cap=0.8)   # responds
fLog.box(fa, PW1, PE0, 0, 0.1, 15.85, 16.2, SAND, "YzZ")                                 # carved band
# piers: paired pilasters with a panel between (front), the same on the returns
for a, b in PIERS:
    pilaster(fPi, fa, a + 0.2, a + 1.25, Z_ST1, LOG_Z1)
    pilaster(fPi, fa, b - 1.25, b - 0.2, Z_ST1, LOG_Z1)
    panel(fPi, fa, a + 1.6, b - 1.6, 10.4, 15.9)
    panel(fPi, fa, a + 1.6, b - 1.6, 16.25, 17.05, t=0.08)
# entablature: architrave fascias, frieze (inscription), cornice; breaks forward over the piers
for f_, a, b, ext in ((fC, PW1, PE0, (False, False)), (fPi, PW0, PW1, (True, False)), (fPi, PE0, PE1, (False, True))):
    f_.box(fa, a - (0.06 if ext[0] else 0), b + (0.06 if ext[1] else 0), 0, 0.06, LOG_Z1, LOG_Z1 + 0.4, SAND, "YzZxX")
    f_.box(fa, a - (0.1 if ext[0] else 0), b + (0.1 if ext[1] else 0), 0, 0.1, LOG_Z1 + 0.4, Z_ARCH, SAND, "YzZxX")
    cornice(f_, fa, fd, a, b, Z_CORN, ext=ext)
sign(fC, "SIGN_1", PW1 + 0.4, PE0 - 0.4, Z_ARCH + 0.12, Z_FRIEZE - 0.12, "HANDEL      BEETHOVEN      MOZART")
for a, b in PIERS:                        # cornice returns where the centre bay steps back 1 m
    for sv, sgn in ((b, 1), (a, -1)):
        if (sgn == 1 and a == PW0) or (sgn == -1 and a == PE0):
            fr = F("u", sv, sgn)
            cornice(fr, fa, fd, PAV["v1"], PIER_V, Z_CORN, dent=False, ext=(False, False))
# attic balustrade in three bays between the corner dies (lidar top 22.4 at v 6-7.9)
AB_V0, AB_V1, AB_TOP = 6.1, 7.8, 22.4
dies = [MS["STATUES"][0][1], COLS[1], COLS[2], MS["STATUES"][1][0]]
for i in range(3):
    a, b = dies[i] + (0 if i == 0 else 0.45), dies[i + 1] - (0 if i == 2 else 0.45)
    ubox(fa, a, b, AB_V0, AB_V1, Z_CORN - 0.05, Z_CORN + 0.55, SAND, "yYZ")
    ubox(fa, a, b, AB_V0 + 0.35, AB_V1 - 0.35, AB_TOP - 0.3, AB_TOP, SAND, "yYzZ")
    nb = int((b - a) / 0.36)
    for k in range(nb):
        uc = a + (k + 0.5) * (b - a) / nb
        ubox(fd, uc - 0.12, uc + 0.12, 6.95 - 0.12, 6.95 + 0.12, Z_CORN + 0.55, AB_TOP - 0.3, SAND, "xXyY")
for uc in dies[1:3]:
    ubox(fa, uc - 0.45, uc + 0.45, AB_V0, AB_V1, Z_CORN - 0.05, AB_TOP + 0.05, SAND, "xXyYZ")
# the two bronze figure groups on the corner dies (to 27.0)
for (uc, uc2, sg), (sa, sb) in zip(((-509.6, -508.2, 1), (-491.6, -490.4, -1)), MS["STATUES"]):
    ubox(fa, sa + 0.2, sb - 0.2, 4.4, 7.8, 22.6, 22.9, SAND, "xXyYZ")
    figure_standing(sc_, uc, 6.8, 22.9, 4.1)
    figure_seated(sc_, uc2 + 0.2 * sg, 5.2, 22.9, 2.6)

# ================================================================== pavilion returns, rear block, range faces
Z_TOPF = FOY["top"]                       # 20.2 cornice of the Forbes range
for sgn, uface, ur, label, txt in ((-1, PAV["u0"], PAV2["u0"], "SIGN_3", "WAGNER"), (1, PAV["u1"], PAV2["u1"], "SIGN_2", "BACH")):
    f = F("u", uface, sgn)                # pavilion return v 2.9 .. 9.5
    s0, s1 = PAV2["v1"], PIER_V
    rusticate(f, ru, s0, s1, f.gmin(s0, s1) - 0.4, Z_ST0)
    string_course(f, fa, s0, s1, Z_ST0, Z_ST1, 0.32, ext=(False, True))
    pilaster(f, fa, s1 - 1.25, s1 - 0.2, Z_ST1, LOG_Z1)
    pilaster(f, fa, s0 + 0.3, s0 + 1.35, Z_ST1, LOG_Z1)
    panel(f, fa, s0 + 1.7, s1 - 1.6, 10.4, 15.9)
    f.box(fa, s0, s1 + 0.06, 0, 0.06, LOG_Z1, LOG_Z1 + 0.4, SAND, "YzZxX")
    f.box(fa, s0, s1 + 0.1, 0, 0.1, LOG_Z1 + 0.4, Z_ARCH, SAND, "YzZxX")
    cornice(f, fa, fd, s0, s1, Z_CORN, ext=(False, True))
    sign(f, label, s0 + 1.0, s1 - 0.6, Z_ARCH + 0.12, Z_FRIEZE - 0.12, txt)
    fr = F("u", ur, sgn)                  # rear block return v -4.7 .. 2.9 (20.2)
    a, b = PAV2["v0"], PAV2["v1"]
    rusticate(fr, ru, a, b, fr.gmin(a, b) - 0.4, Z_ST0)
    string_course(fr, fa, a, b, Z_ST0, Z_ST1, 0.3)
    holes_r = [rect_window(fr, fa, fd, (a + b) / 2 - 0.8, (a + b) / 2 + 0.8, 10.6, 14.6, mull=1, transom=13.4, cornice=True)]
    cornice(fr, fa, fd, a, b, Z_TOPF)
    fn = F("v", b, 1)                     # the 1.7 m north face of the rear block beside the pavilion
    u0, u1 = (ur, uface) if sgn < 0 else (uface, ur)
    rusticate(fn, ru, u0, u1, fn.gmin(u0, u1) - 0.4, Z_ST0)
    string_course(fn, fa, u0, u1, Z_ST0, Z_ST1, 0.3)
    cornice(fn, fa, fd, u0, u1, Z_TOPF)

# Forbes range north face west of the pavilion (v -4.7, u -523.9 .. -514.3): rusticated, a blind panel, "...AHMS"
fNW = F("v", FOY["v1"], 1)
a, b = FOY["u0"], PAV2["u0"]
rusticate(fNW, ru, a, b, fNW.gmin(a, b) - 0.4, Z_ST0)
string_course(fNW, fa, a, b, Z_ST0, Z_ST1, 0.3)
panel(fNW, fa, a + 2.4, b - 2.4, 10.2, 16.2)
fNW.box(fa, a, b + 0.06, 0, 0.06, 17.15, 17.55, SAND, "YzZxX")
cornice(fNW, fa, fd, a, b, Z_TOPF)
sign(fNW, "SIGN_4", a + 1.2, b - 1.2, 18.0, 19.0, "BRAHMS")
# east of the pavilion: 2.9 m of the range face up to the Natural History party line (their lane continues it)
# export pass (review defect 7): this strip is the west half of NH's projecting end bay (M_Front_WBay, u -483.5..-479),
# so it takes NH's Forbes-range storeys, not the pavilion's: rustication to the string course 9.6-10.0, a blind arch
# (NH: "one blind arch here, the other is in the Music Hall's half"; sill 11.2, crown 15.8), the architrave band
# 16.9-17.5 and the 20.2 cornice.  The courses now run straight across the party line u -483.5; the change of level is
# at the inside corner with the pavilion's rear block (u -486.4), where the pavilion's 8.4-8.8 balcony string stops.
NH_STR, NH_WIN, NH_ARCH = (9.6, 10.0), (11.2, 15.8), (16.9, 17.5)
fNE = F("v", FOY["v1"], 1)
a, b = PAV2["u1"], CUT_E
c = (a + b) / 2
holes = [arched_opening(fNE, fa, fd, c - 0.85, c + 0.85, NH_WIN[0], NH_WIN[1] - 0.85, fill=SAND, bw=0.3, d=0.25,
                        mull=False)]
rusticate(fNE, ru, a, b, fNE.gmin(a, b) - 0.4, NH_STR[0])
string_course(fNE, fa, a, b, *NH_STR, 0.22, ext=(True, False))
fNE.box(fa, a - 0.12, b, 0, 0.12, *NH_ARCH, SAND, "YzZx")
cornice(fNE, fa, fd, a, b, Z_TOPF, ext=(True, False))

# ================================================================== W: foyer block (u -523.9), its south return, attic
fFW = F("u", FOY["u0"], -1)
a, b = FOY["v0"], FOY["v1"]
holes = []
WC = (a + b) / 2                          # three arched windows over a carved balcony
for c in (WC - 3.3, WC, WC + 3.3):          # blind arches: stone-filled in the Mar 2024 lawn pano (review defect 4)
    holes.append(arched_opening(fFW, fa, fd, c - 0.85, c + 0.85, 10.7, 13.3, fill=SAND, bw=0.3, d=0.25, mull=False))
rusticate(fFW, ru, a, b, fFW.gmin(a, b) - 0.4, Z_ST0)
string_course(fFW, fa, a, b, Z_ST0, Z_ST1, 0.3)
fFW.box(fa, WC - 4.6, WC + 4.6, 0, 0.75, Z_ST1, Z_ST1 + 0.25, SAND, "YzZxX")             # balcony slab
fFW.box(fa, WC - 4.5, WC + 4.5, 0.35, 0.7, Z_ST1 + 0.25, Z_ST1 + 1.25, SAND, "yYZxX")      # carved parapet panel
panel(F("u", FOY["u0"] - 0.7, -1), fa, WC - 4.3, WC + 4.3, Z_ST1 + 0.35, Z_ST1 + 1.15, t=0.1, d=0.05)
for k in range(5):                                                                          # brackets
    sv = WC - 4.0 + k * 2.0
    fFW.box(fa, sv - 0.15, sv + 0.15, 0, 0.6, Z_ST1 - 0.9, Z_ST1, SAND, "YzxX")
for c in (WC - 4.45, WC + 4.45):                                                            # wall lanterns
    fFW.box(fd, c - 0.06, c + 0.06, 0, 0.45, 4.9, 5.0, BRONZE, "YzZxX")
    fFW.box(fd, c - 0.16, c + 0.16, 0.3, 0.62, 4.4, 5.2, BRONZE, "yYzZxX")
fFW.box(fa, a, b, 0, 0.06, 17.1, 17.5, SAND, "YzZxX")
cornice(fFW, fa, fd, a, b, Z_TOPF)
# balustrade over the west cornice (review defect 5): lidar column u -523..-522 reads a steady 22.3-22.5 from v -24 to
# -7 (cornice column 20.2, no return on the north or south ledge); the lawn pano shows solid dies at the ends and the
# centre with two runs of balusters.  Same section as the pavilion attic balustrade.
WB_U0, WB_U1, WB_V0, WB_V1 = -523.05, -522.3, -24.3, -7.1
WB_DIES = [WB_V0, (WB_V0 + WB_V1) / 2, WB_V1]
ubox(fa, WB_U0, WB_U1, WB_V0, WB_V1, Z_TOPF - 0.05, Z_TOPF + 0.5, SAND, "xXyYZ")                    # plinth
for k in range(2):
    p0, p1 = WB_DIES[k] + 0.35, WB_DIES[k + 1] - 0.35
    ubox(fa, WB_U0 + 0.05, WB_U1 - 0.05, p0, p1, 22.1, 22.4, SAND, "xXzZ")                       # rail
    nb = int((p1 - p0) / 0.36)
    for j in range(nb):
        vc = p0 + (j + 0.5) * (p1 - p0) / nb
        ubox(fd, (WB_U0 + WB_U1) / 2 - 0.12, (WB_U0 + WB_U1) / 2 + 0.12, vc - 0.12, vc + 0.12, Z_TOPF + 0.5, 22.1,
             SAND, "xXyY")
for vd in WB_DIES:
    ubox(fa, WB_U0 - 0.05, WB_U1 + 0.05, vd - 0.35, vd + 0.35, Z_TOPF + 0.5, 22.45, SAND, "xXyYZ")
fFS = F("v", FOY["v0"], -1)               # the 5 m south return in front of the auditorium
a, b = FOY["u0"], AUD["u0"]
rusticate(fFS, ru, a, b, fFS.gmin(a, b) - 0.4, Z_ST0)
string_course(fFS, fa, a, b, Z_ST0, Z_ST1, 0.3, ext=(True, False))
rect_window(fFS, fa, fd, (a + b) / 2 - 0.7, (a + b) / 2 + 0.7, 10.8, 14.4, mull=1, transom=13.3, cornice=True)
cornice(fFS, fa, fd, a, b, Z_TOPF, ext=(True, False))
# attic walls above the 20.2 cornices: a cap and a plinth band
for f_, a, b in ((F("u", FOY_ATTIC["u0"], -1), FOY_ATTIC["v0"], FOY_ATTIC["v1"]),
                 (F("v", FOY_ATTIC["v1"], 1), FOY_ATTIC["u0"], PAV_ATTIC["u0"]),
                 (F("v", FOY_ATTIC["v1"], 1), PAV_ATTIC["u1"], CUT_E),
                 (F("v", PAV_ATTIC["v1"], 1), PAV_ATTIC["u0"], PAV_ATTIC["u1"]),
                 (F("u", PAV_ATTIC["u0"], -1), FOY_ATTIC["v1"], PAV_ATTIC["v1"]),
                 (F("u", PAV_ATTIC["u1"], 1), FOY_ATTIC["v1"], PAV_ATTIC["v1"]),
                 (F("v", FOY_ATTIC["v0"], -1), FOY_ATTIC["u0"], AUD["u0"])):
    if b - a < 0.2:
        continue
    f_.box(fa, a - 0.25, b + 0.25, 0, 0.25, FOY_ATTIC["z1"] - 0.35, FOY_ATTIC["z1"], SAND, "YzZxX")
    f_.box(fa, a - 0.12, b + 0.12, 0, 0.12, Z_TOPF, Z_TOPF + 0.45, SAND, "YZxX")

# ================================================================== W: auditorium (u -518.9), eight bays
fA = F("u", AUD["u0"], -1)
a, b = AUD["v0"], AUD["v1"]
EAVE_W = AUD_W[0] + AUD_W[1] * AUD["u0"]  # 16.97
NB = 8
bw = (AUD_BAYS[1] - AUD_BAYS[0]) / NB      # the bays keep the facade pass's fit (v -62.9..-26.0); the runs (rustication,
holes = []                                # string, cornice) go on to the gable at v -64.6, inside the Library's west body
for k in range(NB):
    c = AUD_BAYS[1] - (k + 0.5) * bw      # bay 0 at the foyer (north)
    holes.append(arched_opening(fA, fa, fd, c - 1.05, c + 1.05, 10.1, 13.0, bw=0.3, d=0.25))
    for dc in (-0.45, 0.45):              # the small paired lights under each arched window
        rect_window(fA, fa, fd, c + dc - 0.28, c + dc + 0.28, 8.65, 9.45, bw=0.1, d=0.1)
    holes.append((c - 1.0, c + 1.0, 8.4, 9.65))
    g = fA.ground(c)
    if k == 6:                            # the west door near the south end
        fA.poly(fa, [(c - 0.8, g + 0.15), (c + 0.8, g + 0.15), (c + 0.8, g + 2.95), (c - 0.8, g + 2.95)], G_W, DOOR)
        fA.box(fd, c - 0.03, c + 0.03, G_W, G_W + 0.06, g + 0.15, g + 2.95, BRONZE, "YxX")
        fA.box(fa, c - 1.1, c - 0.8, 0, 0.3, g + 0.15, g + 3.25, SAND, "YxX")
        fA.box(fa, c + 0.8, c + 1.1, 0, 0.3, g + 0.15, g + 3.25, SAND, "YxX")
        fA.box(fa, c - 1.3, c + 1.3, 0, 0.42, g + 2.95, g + 3.55, SAND, "YzZxX")
        fA.box(fa, c - 1.2, c + 1.2, -0.0, 0.9, g - 0.3, g + 0.15, SAND, "YZxX")             # door step
        holes.append((c - 1.4, c + 1.4, g - 1, g + 3.6))
        for dc in (-1.75, 1.75):                                                             # lanterns
            fA.box(fd, c + dc - 0.16, c + dc + 0.16, 0.25, 0.57, g + 2.4, g + 3.2, BRONZE, "yYzZxX")
            fA.box(fd, c + dc - 0.05, c + dc + 0.05, 0, 0.3, g + 2.85, g + 2.95, BRONZE, "YzZxX")
    else:
        holes.append(rect_window(fA, fa, fd, c - 0.55, c + 0.55, 4.6, 5.9, mull=1))
ST_A0, ST_A1 = 7.6, 8.0
rusticate(fA, ru, a, b, fA.gmin(a, b) - 0.4, ST_A0, holes)
string_course(fA, fa, a, b, ST_A0, ST_A1, 0.28, ext=(False, True))
fA.box(fa, a, b, 0, 0.06, 15.1, 15.45, SAND, "YzZxX")                                         # architrave band
cornice(fA, fa, fd, a, b, EAVE_W, sc=0.8, ext=(False, True))
# south gable (review defect 1): a sandstone end wall (massing M_GableS, M_GableS_Mon, M_GableS_Shoulder) standing
# GABLE_RISE over the main slopes and MON_RISE over the monitor, with flat shoulders at 27.0 either side of the monitor
# pediment (lidar row v -65..-63); a coping runs along its top, 0.12 m proud outside, 0.1 m over the roof side.
fS = F("v", AUD["v0"], -1)
RIDGE_U = (AUD_E[0] - AUD_W[0]) / (AUD_W[1] - AUD_E[1])
RIDGE_Z = AUD_W[0] + AUD_W[1] * RIDGE_U
EAVE_E = AUD_E[0] + AUD_E[1] * AUD["u1"]
MON_RU = (MON_E[0] - MON_W[0]) / (MON_W[1] - MON_E[1])
MON_RZ = MON_W[0] + MON_W[1] * MON_RU
GT = GABLE_V[1] - GABLE_V[0]              # parapet thickness


def rake(f, mb, pts, w0=-(GT + 0.1), w1=0.12, h=0.14, lo=0.14):
    """coping along a polyline (s, z) of the parapet top on face f: top, outer, inner faces and the two end caps"""
    for (s0, z0), (s1, z1) in zip(pts[:-1], pts[1:]):
        mb.face([f.pt(s0, w0, z0 + h), f.pt(s1, w0, z1 + h), f.pt(s1, w1, z1 + h), f.pt(s0, w1, z0 + h)], EZ, SAND)
        mb.face([f.pt(s0, w1, z0 - lo), f.pt(s1, w1, z1 - lo), f.pt(s1, w1, z1 + h), f.pt(s0, w1, z0 + h)], f.n, SAND)
        mb.face([f.pt(s0, w0, z0 - lo), f.pt(s1, w0, z1 - lo), f.pt(s1, w0, z1 + h), f.pt(s0, w0, z0 + h)], -f.n, SAND)
    for (sv, z), sg in ((pts[0], -1), (pts[-1], 1)):
        mb.face([f.pt(sv, w0, z - lo), f.pt(sv, w1, z - lo), f.pt(sv, w1, z + h), f.pt(sv, w0, z + h)], f.t * sg, SAND)


zSW = lambda u: AUD_W[0] + GABLE_RISE + AUD_W[1] * u
zSE = lambda u: AUD_E[0] + GABLE_RISE + AUD_E[1] * u
SH0, SH1, SHZ = SHOULDER["u0"], SHOULDER["u1"], SHOULDER["z1"]
u_sw = (SHZ - MON_W[0] - MON_RISE) / MON_W[1]       # where the monitor pediment rises out of the flat shoulder
u_se = (SHZ - MON_E[0] - MON_RISE) / MON_E[1]
rake(fS, fa, [(AUD["u0"], zSW(AUD["u0"])), (SH0, zSW(SH0))])
rake(fS, fa, [(SH1, zSE(SH1)), (AUD["u1"], zSE(AUD["u1"]))])
rake(fS, fa, [(SH0 - 0.1, SHZ), (u_sw, SHZ), (MON_RU, MON_RZ + MON_RISE), (u_se, SHZ), (SH1 + 0.1, SHZ)])

# ================================================================== roofs
# auditorium + monitor: standing seams (0.75 m) down each slope
def seam_rib(mb, u0, u1, v, za, zb, h=0.05, wd=0.035):
    A0, A1 = P(u0, v - wd), P(u1, v - wd)
    B0, B1 = P(u0, v + wd), P(u1, v + wd)
    za, zb = za + 0.005, zb + 0.005
    mb.face([A0 + EZ * za, A1 + EZ * zb, A1 + EZ * (zb + h), A0 + EZ * (za + h)], dirv(0, -1), ROOFM)
    mb.face([B0 + EZ * za, B1 + EZ * zb, B1 + EZ * (zb + h), B0 + EZ * (za + h)], dirv(0, 1), ROOFM)
    mb.face([A0 + EZ * (za + h), A1 + EZ * (zb + h), B1 + EZ * (zb + h), B0 + EZ * (za + h)], EZ, ROOFM)


zW = lambda u: AUD_W[0] + AUD_W[1] * u
zE = lambda u: AUD_E[0] + AUD_E[1] * u
mW = lambda u: MON_W[0] + MON_W[1] * u
mE = lambda u: MON_E[0] + MON_E[1] * u
ns = int((AUD["v1"] - AUD["v0"]) / 0.75)
for k in range(1, ns):
    v = AUD["v0"] + k * (AUD["v1"] - AUD["v0"]) / ns
    if v > FOY["v0"] - 0.3 or v < GABLE_V[1] + 0.2:
        continue
    seam_rib(rf, AUD["u0"], MON["u0"], v, zW(AUD["u0"]), zW(MON["u0"]))
    seam_rib(rf, MON["u1"], AUD["u1"], v, zE(MON["u1"]), zE(AUD["u1"]))
    seam_rib(rf, MON["u0"], MON_RU, v, mW(MON["u0"]), mW(MON_RU))
    seam_rib(rf, MON_RU, MON["u1"], v, mE(MON_RU), mE(MON["u1"]))
# ridge caps
for u0_, u1_, z_ in ((MON_RU - 0.18, MON_RU + 0.18, MON_RZ + 0.04),):
    ubox(rf, u0_, u1_, GABLE_V[1], MON["v1"], z_ - 0.08, z_ + 0.08, ROOFM, "xXyYZ")


# foyer hip: glazed panels between ribs on every face (Google top-down), 3 cm over the hip planes
def clip(poly, a, b, c):
    """keep a*u + b*v + c >= 0"""
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        fp, fq = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def plane_coef(pl):
    var, a, b = pl
    return (b, 0.0, a) if var == "u" else (0.0, b, a)     # z = cu*u + cv*v + c0


def face_polys(planes, rect, zbase, marg=0.0, eave_in=0.0, extra=()):
    """for each roof plane (cu, cv, c0) of a hip/gable: the plan polygon where it is the roof surface (lowest of the
    planes by marg), at least eave_in (plan) in from the zbase eave line, cut by extra half-planes (a, b, c)"""
    u0, u1, v0, v1 = rect
    out = []
    for i, (cu, cv, c0) in enumerate(planes):
        poly = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for j, (du, dv, d0) in enumerate(planes):
            if j != i:
                poly = clip(poly, du - cu, dv - cv, d0 - c0 - marg)
        poly = clip(poly, cu, cv, c0 - zbase - eave_in * abs(cu + cv))
        for e in extra:
            poly = clip(poly, *e)
        if len(poly) >= 3:
            out.append(((cu, cv, c0), poly))
    return out


def glaze(planes, rect, zbase, extra=(), strip=1.3, only=None):
    """skylight panes 3 cm over each face: strips across the slope every `strip` m (ribs = the 0.12 m gaps), two rows"""
    n_ = 0
    for (cu, cv, c0), poly in face_polys(planes, rect, zbase, MARG_Z, EAVE_IN, extra):
        if only is not None and (cu, cv, c0) != planes[only]:
            continue
        along_u = abs(cv) > abs(cu)
        lo = min(p[0] if along_u else p[1] for p in poly)
        hi = max(p[0] if along_u else p[1] for p in poly)
        n = max(1, round((hi - lo) / strip))
        zs = [c0 + cu * p[0] + cv * p[1] for p in poly]
        zmid = (min(zs) + max(zs)) / 2
        for k in range(n):
            s0, s1 = lo + (hi - lo) * k / n + 0.06, lo + (hi - lo) * (k + 1) / n - 0.06
            q = clip(poly, 1, 0, -s0) if along_u else clip(poly, 0, 1, -s0)
            q = clip(q, -1, 0, s1) if along_u else clip(q, 0, -1, s1)
            for side in (1, -1):                  # two rows split by a rib at mid height
                r_ = clip(q, side * cu, side * cv, side * (c0 - zmid) - 0.06)
                if len(r_) < 3:
                    continue
                pts = [P(u, v, c0 + cu * u + cv * v + 0.03) for u, v in r_]
                rf.face(pts, P(-cu, -cv, 1.0) - O2, SKY)
                n_ += 1
    return n_


MARG_Z, EAVE_IN = 0.45, 1.3
# foyer hip: glazed panels on its N, S and W faces up to the diagonal step lines (review defect 2)
sky_n = glaze([plane_coef(p) for p in FOY_HIP], (FOY_ATTIC["u0"], CUT_E, FOY_ATTIC["v0"], FOY_ATTIC["v1"]),
              FOY_ATTIC["z1"], extra=[keep_west(*ln, off=0.45) for ln in FOY_STEP])
# the range-roof stub u -487.5..-483.5 (review defect 6): the same glazing on both slopes, on to the party line where
# NH's Forbes range glazing continues (same material)
(va, za), (vr, zr), (vb, zb) = RANGE["prof"]
sS, sN = (zr - za) / (vr - va), (zb - zr) / (vb - vr)
RANGE_PL = [(0.0, sS, za - sS * va), (0.0, sN, zr - sN * vr)]
for k, ln in ((0, FOY_STEP[1]), (1, FOY_STEP[0])):
    kw = keep_west(*ln, off=-0.3)                       # east of the step line (and 0.3 m off it)
    sky_n += glaze(RANGE_PL, (RANGE["u0"], CUT_E, RANGE["v0"], RANGE["v1"]), 24.4, extra=[(-kw[0], -kw[1], -kw[2])],
                   strip=1.3, only=k)


# pavilion hip: standing seams every 0.75 m on its four faces (review defect 10; Google 3D)
def seam_on(mb, pl, poly, along_u, sv, h=0.05, wd=0.035, end=0.15):
    """a seam rib on plane pl along the fall line u = sv (along_u False) or v = sv (along_u True), clipped to poly"""
    cu, cv, c0 = pl
    if along_u:
        q = clip(clip(poly, 0, 1, -(sv - wd)), 0, -1, sv + wd)
        ts = [p[0] for p in q]
    else:
        q = clip(clip(poly, 1, 0, -(sv - wd)), -1, 0, sv + wd)
        ts = [p[1] for p in q]
    if len(q) < 3 or max(ts) - min(ts) < 2 * end + 0.2:
        return 0
    t0, t1 = min(ts) + end, max(ts) - end
    uvp = (lambda t, o: (t, sv + o)) if along_u else (lambda t, o: (sv + o, t))
    zf = lambda u, v: c0 + cu * u + cv * v + 0.005
    A = [uvp(t0, -wd), uvp(t1, -wd), uvp(t1, wd), uvp(t0, wd)]
    Pz = lambda uv_, dz: P(uv_[0], uv_[1], zf(*uv_) + dz)
    side_n = dirv(0, 1) if along_u else dirv(1, 0)
    mb.face([Pz(A[0], 0), Pz(A[1], 0), Pz(A[1], h), Pz(A[0], h)], -side_n, ROOFM)
    mb.face([Pz(A[3], 0), Pz(A[2], 0), Pz(A[2], h), Pz(A[3], h)], side_n, ROOFM)
    mb.face([Pz(A[0], h), Pz(A[1], h), Pz(A[2], h), Pz(A[3], h)], EZ, ROOFM)
    return 1


seam_n = 0
for pl, poly in face_polys([plane_coef(p) for p in PAV_HIP],
                           (PAV_ATTIC["u0"], PAV_ATTIC["u1"], PAV_ATTIC["v0"], PAV_ATTIC["v1"]), PAV_ATTIC["z1"]):
    cu, cv, c0 = pl
    along_u = abs(cu) > abs(cv)          # W/E faces fall along u: ribs run along u at constant v
    lo = min(p[1] if along_u else p[0] for p in poly)
    hi = max(p[1] if along_u else p[0] for p in poly)
    k = math.floor(lo / 0.75) + 1
    while k * 0.75 < hi - 0.1:
        seam_n += seam_on(rf, pl, poly, along_u, k * 0.75)
        k += 1
print("PAV HIP seams", seam_n)
print("SKY panels", sky_n)

# ------------------------------------------------------------------ objects
fa.obj("F_Facade_stone", "FACADE")
fd.obj("F_Facade_detail", "ORNAMENT_DETAIL", collide=False)
ru.obj("F_Rustication", "RUSTICATION_DETAIL", collide=False)
rf.obj("F_Roof_seams_skylights", "ROOFS", collide=False)     # 3-5 cm over the massing roofs, which collide
sc_.obj("F_Bronze_figures", "SCULPTURE_DETAIL", collide=False)


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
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
mats = sorted({s.material.name for o in _all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("MATS", len(mats), mats)
print("GRADES landing", round(LAND, 2), "foyer W", round(fFW.ground(-15.35), 2), "aud W", round(fA.ground(-45), 2))
gl = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), gl)
r = dict(gl["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
