"""Carnegie Museum of Natural History (Carnegie Institute; Longfellow, Alden & Harlow 1895, Alden & Harlow 1903-07;
OSM way/154257481): facades and roofs (PASS 2).  Not a CMU building.  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/carnegie_natural_history.blend \
        --python blender/reference/carnegie_natural_history/src/facades.py

1. re-execs massing.py (rebuilds CARNEGIE_NATURAL_HISTORY_MASSING, no save), then splits the open Forbes portico into
   its real parts (rusticated base with the three doorways to the loggia floor 8.0, architrave + frieze 17.8-19.4 flush
   with the piers, cornice 19.4-20.2 projecting 0.5) and adds the projecting west end bay of the Forbes range
   (u -483.5..-479, to the 20.2 cornice; the Music Hall lane measured 20.2 returns out to v -4.5 there).  Seen from
   above nothing changes, so the lidar fit does not move.
2. rebuilds every other child collection of CARNEGIE_NATURAL_HISTORY:
     _FACADE_N/E/S/W     cornices, belt and string courses, plinths, pilasters (stone, collide); the portico's
                         columns, base, steps, statue pedestals
     _WINDOW_DETAIL      windows: round-arched piano-nobile windows with voussoir surrounds, rectangular ground-storey
                         windows, small frieze windows under the cornice, the portico doorways (no collide)
     _STONE_DETAIL       rustication joints, balusters, pier panels, the seated bronze figures (no collide)
     _ROOFS              skylight glazing strips on the glazed roofs, the hall lantern's clerestory glazing, the
                         dinosaur-hall monitor glazing
     SIGN_1..4           the portico frieze names and the range frieze inscription (note)
3. box UVs (1 unit = 1 m), report, lidar check, save.

Every wall of the massing gets the same Beaux-Arts storey scheme, read from Street View (Sep 2026) and Google 3D (Dec
2026; reference only, nothing saved or traced).  Elements are placed only where the wall is exposed: a sample point
0.6 m out from the wall must lie outside every massing volume and outside the plan of the abutting Music Hall, Library
and Art museum heroes (their src/_plan.json).  See NOTES.md "Facades".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "carnegie_natural_history", "CARNEGIE_NATURAL_HISTORY"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__", "__file__": SRC + "massing.py"}
exec(open(SRC + "massing.py").read(), MS)           # fresh massing (no save)
W, box, PLAN, ccw = MS["W"], MS["box"], MS["PLAN"], MS["ccw"]
PU0, PU1, PV0, PV1 = MS["PU0"], MS["PU1"], MS["PV0"], MS["PV1"]
FACE_W, FACE_E, PARTY_W, ART_E = MS["FACE_W"], MS["FACE_E"], MS["PARTY_W"], MS["ART_E"]
MASS = bpy.data.collections[TOP + "_MASSING"]
TH = math.radians(18.5)
CT, ST = math.cos(TH), math.sin(TH)


def UV(x, y):
    return x * CT + y * ST, -x * ST + y * CT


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


STONE, ROOFM, FLAT = "MAT_Sandstone", "MAT_MetalRoof", "MAT_RoofMembrane"
mat("MAT_GlassDark", (0.09, 0.11, 0.13), 0.06, 0.3)          # shared: the sash windows read dark in every pano
mat("MAT_DarkBronze", (0.12, 0.10, 0.08), 0.5, 0.4)          # shared: doors, window bars, the bronze figures
mat("MAT_Joint", (0.30, 0.30, 0.29), 0.8)                    # shared: stone joints, sunk panels, baluster voids
mat("MAT_SkylightGlassGrey", (0.66, 0.70, 0.73), 0.12, 0.2, cull=False)   # roof glazing: pale grey panes between the darker bars (Google 3D)
GLASS, BRONZE, JOINT, SKY = "MAT_GlassDark", "MAT_DarkBronze", "MAT_Joint", "MAT_SkylightGlassGrey"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


_s = ref["dsm"]


def dsm(x, y):
    i = min(max(int(round((x - _s["x0"]) / _s["cell"])), 0), _s["nx"] - 1)
    j = min(max(int(round((y - _s["y0"]) / _s["cell"])), 0), _s["ny"] - 1)
    return _s["z"][j * _s["nx"] + i]


# ------------------------------------------------------------------------------------------------ 1. massing edits
def drop(name):
    ob = bpy.data.objects.get(name)
    if ob is not None:
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    PLAN.pop(name, None)


Z_LOGGIA = 8.0          # portico base top = loggia floor (balustrade 8.0-9.1, column pedestals to 9.2)
Z_COL0, Z_ARCH = 9.2, 17.8     # column base / architrave soffit (lidar: the portico slab is 17.8-20.2)
Z_FRIEZE0, Z_CORN0, Z_CORN1 = 18.5, 19.4, 20.2
PIER_W = 4.5
LU0, LU1 = PU0 + PIER_W, PU1 - PIER_W            # the loggia between the piers (-428.5..-413.5)
PFACE = 9.8                                      # pier / base / frieze face (v)
drop("M_Portico_Roof")
box("M_Portico_Entab", PU0, PU1, PV0, PFACE, Z_CORN0, z0=Z_ARCH, roof_mat=STONE)
box("M_Portico_Roof", PU0, PU1, PV0, PV1, Z_CORN1, z0=Z_CORN0)           # cornice, projecting 0.5 past the piers
box("M_Portico_Base", LU0, LU1, PV0, PFACE, Z_LOGGIA, roof_mat=STONE)    # rusticated base with the three doorways
# projecting west end bay of the Forbes range (Music Hall lane: 20.2 returns to v -4.5 for u -488..-479)
WB_U1, WB_V = -479.0, -4.7
box("M_Front_WBay", PARTY_W, WB_U1, FACE_W - 0.05, WB_V, 20.2, roof_mat=FLAT)
for nm in ("M_Statue_W", "M_Statue_E"):          # the sculpture groups on the piers read dark (weathered bronze/stone)
    me = bpy.data.objects[nm].data
    for i in range(len(me.materials)):
        me.materials[i] = bpy.data.materials[BRONZE]

# export pass (review defect 4): the dinosaur block's roofs.  Google 3D: a rust-red flat roof (with RTUs) directly west of
# wing B2 = M_Dino_Slope / M_Dino_Flat, pale monitor roofs = M_Dino_Mon_*.  The monitors take the pale stone colour (no 9th
# material); M_Dino_Base keeps the dark membrane (the dark brown-grey roof at the Library line).
mat("MAT_RoofRust", (0.33, 0.16, 0.10), 0.85)
for nm in ("M_Dino_Slope", "M_Dino_Flat"):
    bpy.data.objects[nm].data.materials[1] = bpy.data.materials["MAT_RoofRust"]
for nm in ("M_Dino_Mon_1", "M_Dino_Mon_2", "M_Dino_Mon_3", "M_Dino_Mon_4", "M_Dino_Mon_4b"):
    bpy.data.objects[nm].data.materials[1] = bpy.data.materials[STONE]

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
    """Vertical wall plane from world point a to b (x, y); n = outward unit normal (x, y).  Local coords: s along,
    w outward (0 = wall), z absolute."""

    def __init__(s, a, b, n):
        s.p0 = Vector((a[0], a[1], 0.0))
        d = Vector((b[0] - a[0], b[1] - a[1], 0.0))
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((n[0], n[1], 0.0)).normalized()

    def P(s, sv, w, z):
        return s.p0 + s.t * sv + s.n * w + EZ * z

    def box(s, mb, a0, a1, w0, w1, z0, z1, m, sides="xXyYzZ"):
        frame_box(mb, s.p0, s.t, s.n, EZ, a0, a1, w0, w1, z0, z1, m, sides)

    def rect(s, mb, a0, a1, z0, z1, w, m):
        if a1 - a0 > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(a0, w, z0), s.P(a1, w, z0), s.P(a1, w, z1), s.P(a0, w, z1)], s.n, m)

    def ground(s, sv, w=1.0):
        p = s.P(sv, w, 0)
        return gz(p.x, p.y)

    def side(s):
        nu = UV(s.n.x, s.n.y)          # outward normal in the plan frame
        if abs(nu[1]) >= abs(nu[0]):
            return "N" if nu[1] > 0 else "S"
        return "E" if nu[0] > 0 else "W"


def FaceUV(a, b, nuv):
    n = W(*nuv)
    return Face(W(*a), W(*b), n)


# ------------------------------------------------------------------------------------------------ exposure tests
MOBJ = [o for o in MASS.objects if o.type == "MESH"]
BV = []
for o in MOBJ:
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    BV.append((o.name, BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in o.data.polygons]),
               min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs),
               min(v.z for v in vs), max(v.z for v in vs)))
BVD = {b[0]: b[1] for b in BV}


def inside_obj(bv, p):
    """ray parity (+z) inside a closed mesh"""
    n, q = 0, Vector(p)
    for _ in range(12):
        loc, nrm, idx, dist = bv.ray_cast(q, EZ, 200.0)
        if loc is None:
            break
        n += 1
        q = loc + EZ * 1e-4
    return n % 2 == 1


NEIGH = []
for nb in ("carnegie_music_hall", "carnegie_library_oakland", "carnegie_museum_of_art"):
    pth = Path(ROOT) / f"blender/reference/{nb}/src/_plan.json"
    if pth.exists():
        for nm, ring in json.loads(pth.read_text()).items():
            NEIGH.append((nb, nm, ring))


def in_ring(x, y, ring):
    c = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def exposed(p):
    for nm, bv, x0, x1, y0, y1, z0, z1 in BV:
        if x0 - 0.01 <= p.x <= x1 + 0.01 and y0 - 0.01 <= p.y <= y1 + 0.01 and z0 <= p.z <= z1:
            if inside_obj(bv, p):
                return False
    for nb, nm, ring in NEIGH:
        if in_ring(p.x, p.y, ring):
            # the neighbour hides the wall only up to its own roof: lidar DSM, lowest of four samples round the point
            # (so a 1 m cell straddling this building's own wall top does not count)
            if min(dsm(p.x + dx, p.y + dy) for dx in (-0.7, 0.7) for dy in (-0.7, 0.7)) > p.z - 0.3:
                return False
    return gz(p.x, p.y) < p.z - 0.15


def roof_at(name, x, y):
    loc, nrm, idx, dist = BVD[name].ray_cast(Vector((x, y, 150.0)), -EZ, 300.0)
    return loc.z if loc is not None else None


def runs(f, s0, s1, z, step=0.5, w=0.6, top=None):
    """exposed intervals of the wall line at height z (sampled every step)"""
    n = max(1, int(math.ceil((s1 - s0) / step)))
    out, cur = [], None
    for k in range(n):
        a, b = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
        sm = 0.5 * (a + b)
        ok = exposed(f.P(sm, w, z)) and (top is None or z < top(sm) - 0.05)
        if ok:
            cur = [cur[0], b] if cur else [a, b]
        elif cur:
            out.append(cur)
            cur = None
    if cur:
        out.append(cur)
    return [(a, b) for a, b in out if b - a > 0.3]


def cut(iv, holes):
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
    return [(a, b) for a, b in out if b - a > 0.12]


# ------------------------------------------------------------------------------------------------ builders
FAC = {k: MB() for k in "NESW"}       # stone relief (collides)
WIN = MB()                            # windows, doors (no collide)
STD = MB()                            # joints, balusters, panels (no collide)
ROOFG = MB()                          # roof glazing (no collide)
G_W = 0.012
NARC = 6


def arch_window(f, c, wd, z0, crown, glass=True, ring=0.28, depth=0.13, mullion=True, keystone=True, fill=True):
    """round-arched opening: glass (or a sunk stone panel for a blind arch), jambs, voussoir ring, keystone, sill.
    fill=False leaves the opening face out (the caller draws its own door / fanlight there)"""
    r = wd / 2
    a, b = c - r, c + r
    zs = crown - r
    pts = [f.P(a, G_W, z0), f.P(b, G_W, z0)]
    pts += [f.P(c + r * math.cos(math.pi * k / NARC), G_W, zs + r * math.sin(math.pi * k / NARC)) for k in range(NARC + 1)]
    if fill:
        WIN.face(pts, f.n, GLASS if glass else JOINT)
    f.box(WIN, a - ring * 0.8, a, 0, depth, z0, zs, STONE, "YxX")
    f.box(WIN, b, b + ring * 0.8, 0, depth, z0, zs, STONE, "YxX")
    for k in range(NARC):
        t0, t1 = math.pi * k / NARC, math.pi * (k + 1) / NARC
        i0 = (c + r * math.cos(t0), zs + r * math.sin(t0))
        i1 = (c + r * math.cos(t1), zs + r * math.sin(t1))
        o0 = (c + (r + ring) * math.cos(t0), zs + (r + ring) * math.sin(t0))
        o1 = (c + (r + ring) * math.cos(t1), zs + (r + ring) * math.sin(t1))
        WIN.face([f.P(i0[0], depth, i0[1]), f.P(i1[0], depth, i1[1]), f.P(o1[0], depth, o1[1]), f.P(o0[0], depth, o0[1])], f.n, STONE)
        mid = (0.5 * (i0[0] + i1[0]) - c, 0.5 * (i0[1] + i1[1]) - zs)
        WIN.face([f.P(i0[0], 0, i0[1]), f.P(i1[0], 0, i1[1]), f.P(i1[0], depth, i1[1]), f.P(i0[0], depth, i0[1])],
                 -(f.t * mid[0] + EZ * mid[1]), STONE)                                      # soffit (faces the opening)
        WIN.face([f.P(o0[0], 0, o0[1]), f.P(o1[0], 0, o1[1]), f.P(o1[0], depth, o1[1]), f.P(o0[0], depth, o0[1])],
                 f.t * mid[0] + EZ * mid[1], STONE)                                         # extrados
    if keystone:
        f.box(WIN, c - 0.17, c + 0.17, 0, depth + 0.06, crown - 0.05, crown + ring + 0.12, STONE, "YxXZ")
    f.box(WIN, a - ring, b + ring, 0, 0.2, z0 - 0.2, z0, STONE, "YxXZ")                     # sill
    if glass and mullion:
        f.box(WIN, c - 0.04, c + 0.04, G_W, G_W + 0.04, z0, zs, BRONZE, "Y")
        f.box(WIN, a, b, G_W, G_W + 0.04, zs - 0.05, zs + 0.03, BRONZE, "Y")
    return (a - ring, b + ring, z0 - 0.2, crown + ring + 0.12)


def rect_window(f, c, wd, z0, z1, frame=0.2, depth=0.12, sill=True, bars=True, cornice=False):
    a, b = c - wd / 2, c + wd / 2
    f.rect(WIN, a, b, z0, z1, G_W, GLASS)
    f.box(WIN, a - frame, a, 0, depth, z0, z1, STONE, "YxX")
    f.box(WIN, b, b + frame, 0, depth, z0, z1, STONE, "YxX")
    f.box(WIN, a - frame, b + frame, 0, depth, z1, z1 + frame, STONE, "YxXZ")
    zt = z1 + frame
    if cornice:
        f.box(WIN, a - frame - 0.12, b + frame + 0.12, 0, depth + 0.12, zt, zt + 0.16, STONE, "YxXzZ")
        zt += 0.16
    if sill:
        f.box(WIN, a - frame - 0.08, b + frame + 0.08, 0, depth + 0.06, z0 - 0.16, z0, STONE, "YxXZ")
    if bars:
        f.box(WIN, c - 0.03, c + 0.03, G_W, G_W + 0.035, z0, z1, BRONZE, "Y")
        if z1 - z0 > 1.6:
            zm = 0.5 * (z0 + z1)
            f.box(WIN, a, b, G_W, G_W + 0.035, zm - 0.03, zm + 0.03, BRONZE, "Y")
    return (a - frame - 0.08, b + frame + 0.08, z0 - 0.16, zt)


def band(f, s0, s1, z0, z1, proud, side, sides="YzZxX", mat_=STONE, w=0.6, top=None, holes=()):
    """a continuous horizontal course along the exposed parts of a wall (cut at holes, (s0, s1) pairs)"""
    for a, b in runs(f, s0, s1, 0.5 * (z0 + z1), w=max(w, proud + 0.3), top=top):
        for a2, b2 in cut((a, b), holes):
            f.box(FAC[side], a2, b2, 0, proud, z0, z1, mat_, sides)


def joints(f, s0, s1, z0, z1, pitch, holes, w=0.6):
    """rustication: horizontal joint strips every pitch from z0 to z1, cut round the openings"""
    z = z0 + pitch
    while z < z1 - 0.05:
        hs = [(h0, h1) for h0, h1, hz0, hz1 in holes if hz0 - 0.05 <= z <= hz1 + 0.05]
        for a, b in runs(f, s0, s1, z, w=w):
            for a2, b2 in cut((a, b), hs):
                f.rect(STD, a2, b2, z - 0.025, z + 0.025, 0.006, JOINT)
        z += pitch


def cornice(f, s0, s1, ztop, side, scale=1.0, w=0.6):
    """bed mould, corona and cyma under a wall top (projection ~0.75 m)"""
    k = scale
    for a, b in runs(f, s0, s1, ztop - 0.6 * k, w=w):
        mb = FAC[side]
        f.box(mb, a, b, 0, 0.12 * k, ztop - 2.1 * k, ztop - 1.65 * k, STONE, "YzZxX")       # architrave fascia
        f.box(mb, a, b, 0, 0.30 * k, ztop - 1.15 * k, ztop - 0.75 * k, STONE, "YzxX")       # bed mould
        f.rect(STD, a, b, ztop - 1.1 * k, ztop - 0.8 * k, 0.30 * k + 0.004, JOINT)          # modillion shadow band
        f.box(mb, a, b, 0, 0.68 * k, ztop - 0.75 * k, ztop - 0.25 * k, STONE, "YzxX")       # corona
        f.box(mb, a, b, 0, 0.78 * k, ztop - 0.25 * k, ztop - 0.02, STONE, "YzZxX")           # cyma


# ------------------------------------------------------------------------------------------------ 2. Forbes front
# Street View Sep 2026 (Forbes Ave, u -421, heading 165-225) and Google 3D: west of the portico the range is a channel-
# rusticated base (hidden behind the 8.6 m clipped hedge), a string course, nine tall round-arched windows with Corinthian
# pilasters between them, an architrave, a frieze with an inscription, the main cornice at 20.2 (the Music Hall's and
# the Library's cornice), then a plain ashlar attic to 24.35.  The end bays project: two blind arches each.
FZ = dict(string=(9.6, 10.0), win=(11.2, 15.8), pil=(10.0, 16.9), arch=(16.9, 17.5), frieze=(17.5, 18.7), corn=20.2)
HOLES = {}


def forbes_courses(f, s0, s1, side, top_attic):
    g = min(f.ground(s) for s in (s0, 0.5 * (s0 + s1), s1))
    band(f, s0, s1, g - 0.4, g + 1.0, 0.14, side)                                          # granite water table
    band(f, s0, s1, *FZ["string"], 0.22, side)
    band(f, s0, s1, *FZ["arch"], 0.12, side)
    cornice(f, s0, s1, FZ["corn"], side, scale=1.1)
    band(f, s0, s1, FZ["corn"], FZ["corn"] + 0.35, 0.10, side)                             # attic base
    if top_attic:
        band(f, s0, s1, top_attic - 0.55, top_attic - 0.05, 0.22, side)                     # attic coping


def pilaster(f, sc, side, z0=FZ["pil"][0], z1=FZ["pil"][1], wd=0.8):
    if not exposed(f.P(sc, 0.6, 0.5 * (z0 + z1))):
        return
    mb = FAC[side]
    f.box(mb, sc - wd / 2, sc + wd / 2, 0, 0.18, z0 + 0.4, z1 - 0.55, STONE, "YxX")
    f.box(mb, sc - wd / 2 - 0.08, sc + wd / 2 + 0.08, 0, 0.26, z0, z0 + 0.4, STONE, "YxXZ")         # base
    f.box(mb, sc - wd / 2 - 0.12, sc + wd / 2 + 0.12, 0, 0.30, z1 - 0.55, z1, STONE, "YxXzZ")       # capital
    for k in (-1, 1):                                                                       # flutes
        f.rect(STD, sc + k * wd * 0.22 - 0.02, sc + k * wd * 0.22 + 0.02, z0 + 0.6, z1 - 0.7, 0.186, JOINT)


def forbes_face(f, side, bays, blind, top_attic, pil_at):
    holes = []
    for sc in bays:
        g = f.ground(sc)
        if exposed(f.P(sc, 0.6, 13.5)):
            holes.append(arch_window(f, sc, 2.3, FZ["win"][0], FZ["win"][1], glass=sc not in blind))
            f.box(WIN, sc - 1.35, sc + 1.35, 0, 0.08, 10.25, FZ["win"][0] - 0.2, STONE, "YxXZ")   # apron panel
            f.rect(STD, sc - 1.15, sc + 1.15, 10.45, FZ["win"][0] - 0.4, 0.084, JOINT)
        if exposed(f.P(sc, 0.6, 5.5)) and 4.2 > g + 1.2:
            holes.append(rect_window(f, sc, 1.5, 4.2, 6.9, cornice=True))
    for sc in pil_at:
        pilaster(f, sc, side)
    g = min(f.ground(s) for s in (0, f.L))
    joints(f, 0, f.L, g + 1.0, FZ["string"][0], 0.6, holes)
    forbes_courses(f, 0, f.L, side, top_attic)
    HOLES[id(f)] = holes


ATTIC = 24.35 + 0.2
# centre: u -479 .. -443 at v -6.6, nine windows on 4.0 m bays
fN = FaceUV((WB_U1, FACE_W), (-443.0, FACE_W), (0, 1))
forbes_face(fN, "N", [4.0 * k + 2.0 for k in range(9)], [], ATTIC, [0.4] + [4.0 * k for k in range(1, 9)] + [fN.L - 0.4])
# west end bay (projecting, to the 20.2 cornice only): one blind arch here, the other is in the Music Hall's half
fWB = FaceUV((PARTY_W, WB_V), (WB_U1, WB_V), (0, 1))
forbes_face(fWB, "N", [fWB.L / 2 + 0.25], [fWB.L / 2 + 0.25], None, [fWB.L - 0.45])
fWBe = FaceUV((WB_U1, WB_V), (WB_U1, FACE_W), (1, 0))                                       # its east return
forbes_courses(fWBe, 0, fWBe.L, "N", None)
# east end bay west of the pavilion: u -443 .. -435 at v -3.8, two blind arches
fEB = FaceUV((-443.0, FACE_E), (-435.0, FACE_E), (0, 1))
forbes_face(fEB, "N", [2.0, 6.0], [2.0, 6.0], ATTIC + 0.25, [0.75, 4.0])
fEBw = FaceUV((-443.0, FACE_W), (-443.0, FACE_E), (-1, 0))                                   # its west return
forbes_courses(fEBw, 0, fEBw.L, "N", ATTIC + 0.25)
# east of the pavilion to the Art museum: u -407.3 .. -398.6 (behind trees in every pano; same order assumed)
fEE = FaceUV((-407.3, FACE_E), (ART_E, FACE_E), (0, 1))
forbes_face(fEE, "N", [2.3, 6.5], [], ATTIC + 0.25, [0.45, 4.4])
# pavilion side faces (v -3.8 .. 3.5) and the pavilion's north face above the portico: courses only
for a, b, n in (((-435.0, FACE_E), (-435.0, 3.5), (-1, 0)), ((-407.3, 3.5), (-407.3, FACE_E), (1, 0))):
    forbes_courses(FaceUV(a, b, n), 0, 7.3, "N", None)

# ------------------------------------------------------------------------------------------------ 3. portico
# Street View Sep 2026: the base storey (rusticated, three arched doorways at the top of a short flight between two big
# pedestals carrying seated bronze figures), a balustrade at the loggia floor, four fluted Corinthian columns in antis
# between two piers (each with an engaged column on its inner corner and a sunk panel), architrave, the frieze names
# FRANKLIN BRAMANTE PHIDIAS (DARWIN on the east pier, ICTINVS on the west pier), cornice, a balustrade attic and a
# sculpture group on each pier.  Behind the columns: the loggia's back wall with three arched niches over the balustrade.
NSEG = 16


def column_mesh(H, r0=0.43, r1=0.37):
    """fluted Corinthian column, local z from the pedestal top (0) to the architrave soffit (H)"""
    prof = [(0.0, r0 + 0.17), (0.35, r0 + 0.17), (0.35, r0 + 0.06), (0.55, r0), (H - 1.25, r1), (H - 1.25, r1 + 0.04),
            (H - 1.1, r1 + 0.04), (H - 1.1, r1 + 0.02), (H - 0.32, r1 + 0.28)]
    bm = bmesh.new()
    rings = []
    for z, r in prof:
        ring = []
        for k in range(NSEG):
            t = 2 * math.pi * (k + 0.5) / NSEG
            rr = r * (0.94 if (k % 2 and 0.55 <= z <= H - 1.25) else 1.0)       # flutes: alternate verts set in
            ring.append(bm.verts.new((rr * math.cos(t), rr * math.sin(t), z)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for k in range(NSEG):
            l = (k + 1) % NSEG
            bm.faces.new((A[k], A[l], B[l], B[k]))
    bm.faces.new(rings[0][::-1])

    def bx(x0, x1, y0, y1, z0, z1):
        v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in q])

    e = r1 + 0.30
    bx(-e, e, -e, e, H - 0.32, H)                                   # abacus
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):             # corner volutes
        bx(sx * e - 0.13, sx * e + 0.13, sy * e - 0.13, sy * e + 0.13, H - 0.62, H - 0.3)
    me = bpy.data.meshes.new("F_CorinthianColumn")       # winding is explicit (outward); the shaft is open at the top
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[STONE])
    out = sum(1 for p in me.polygons if Vector((p.center.x, p.center.y, 0)).dot(Vector((p.normal.x, p.normal.y, 0))) > 0
              or abs(p.normal.z) > 0.9)
    print("COLUMN faces outward", out, "/", len(me.polygons))
    return me


COL_H = Z_ARCH - Z_COL0
COL_ME = column_mesh(COL_H)
COL_V = PFACE - 0.55
COL_U = [LU0 + 3.0 * k for k in range(1, 5)]                                  # -425.5, -422.5, -419.5, -416.5
yaw = TH
for i, u in enumerate(COL_U + [LU0 + 0.25, LU1 - 0.25]):                      # + the two engaged columns at the piers
    o = bpy.data.objects.new(f"F_Column_{i + 1}", COL_ME)
    o.matrix_world = Matrix.Translation(wv(u, COL_V, Z_COL0)) @ Matrix.Rotation(yaw, 4, "Z")
    coll("FACADE_N").objects.link(o)

fP = FaceUV((LU0, PFACE), (LU1, PFACE), (0, 1))            # front of the base and the frieze between the piers
gP = fP.ground(fP.L / 2, 3.0)
P_STEP = 0.16
NSTEP = 5
z_door = gP + NSTEP * P_STEP
pholes = []
for k, sc in enumerate((3.5, 7.5, 11.5)):
    # rusticated arched doorway: bronze doors to the springing, dark fanlight above
    wd, zs = 2.6, z_door + 3.4
    a, b = sc - wd / 2, sc + wd / 2
    fP.rect(WIN, a, b, z_door, zs, G_W, BRONZE)
    pts = [fP.P(a, G_W, zs), fP.P(b, G_W, zs)] + [fP.P(sc + wd / 2 * math.cos(math.pi * j / NARC), G_W,
                                                       zs + wd / 2 * math.sin(math.pi * j / NARC)) for j in range(NARC + 1)]
    WIN.face(pts, fP.n, GLASS)
    for sv in (a + 0.06, sc, b - 0.06):
        fP.box(WIN, sv - 0.05, sv + 0.05, G_W, G_W + 0.06, z_door, zs, BRONZE, "YxX")
    for sv in (sc - 0.65, sc + 0.65):                                       # door panels
        fP.rect(WIN, sv - 0.4, sv + 0.4, z_door + 0.4, z_door + 1.5, G_W + 0.012, JOINT)
        fP.rect(WIN, sv - 0.4, sv + 0.4, z_door + 1.8, zs - 0.3, G_W + 0.012, JOINT)
    # export pass (review defect 1): fill=False, the door leaf and fanlight are the opening (no stone panel behind them)
    pholes.append(arch_window(fP, sc, wd, z_door, zs + wd / 2, glass=False, ring=0.55, depth=0.22, mullion=False,
                              fill=False))
fP.rect(STD, 0.2, fP.L - 0.2, 7.2, 7.25, 0.006, JOINT)
joints(fP, 0, fP.L, gP + 0.2, Z_LOGGIA - 0.6, 0.55, pholes, w=3.5)
fP.box(FAC["N"], 0, fP.L, 0, 0.18, Z_LOGGIA - 0.55, Z_LOGGIA - 0.05, STONE, "YzZ")           # base cornice
# steps up to the doors and the two statue pedestals
for k in range(NSTEP):
    fP.box(FAC["N"], -0.5, fP.L + 0.5, 0, 0.42 * (NSTEP - k), gP - 0.4, gP + (k + 1) * P_STEP, STONE, "YxXZ")
PED = []
for u0, u1 in ((PU0 - 1.0, PU0 + 5.0), (PU1 - 5.0, PU1 + 1.0)):
    fp = FaceUV((u0, PFACE), (u1, PFACE), (0, 1))
    g = fp.ground(3.0, 2.0)
    fp.box(FAC["N"], 0, 6.0, 0, 4.2, g - 0.4, g + 1.75, STONE, "YxXZ")
    fp.box(FAC["N"], -0.15, 6.15, -0.0, 4.35, g + 1.75, g + 2.0, STONE, "YxXzZ")
    PED.append((fp, g + 2.0))


def loft(mb, f, rings, m):
    """closed solid through rings of local (s, w, z) points (same count each): side quads and two end caps"""
    R = [[f.P(*p) for p in ring] for ring in rings]
    cen = [sum(r, Vector()) / len(r) for r in R]
    n = len(R[0])
    for i in range(len(R) - 1):
        cc = 0.5 * (cen[i] + cen[i + 1])
        for k in range(n):
            q = [R[i][k], R[i][(k + 1) % n], R[i + 1][(k + 1) % n], R[i + 1][k]]
            mb.face(q, sum(q, Vector()) / 4 - cc, m)
    mb.face(R[0], cen[0] - cen[1], m)
    mb.face(R[-1], cen[-1] - cen[-2], m)


def ell(cs, cw, z, rs, rw, n=8):
    return [(cs + rs * math.cos(2 * math.pi * (k + 0.5) / n), cw + rw * math.sin(2 * math.pi * (k + 0.5) / n), z) for k in range(n)]


def rectz(s0, s1, w0, w1, z):
    return [(s0, w0, z), (s1, w0, z), (s1, w1, z), (s0, w1, z)]


def limb(mb, f, pts, r, m):
    """a square-section tube along local points (an arm)"""
    rings = []
    for i, p in enumerate(pts):
        d = Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])
        d.normalize()
        e1 = d.cross(Vector((1, 0, 0)))
        if e1.length < 0.3:
            e1 = d.cross(Vector((0, 1, 0)))
        e1.normalize()
        e2 = d.cross(e1).normalized()
        rings.append([tuple(Vector(p) + (e1 * math.cos(t) + e2 * math.sin(t)) * r)
                      for t in (0.25 * math.pi, 0.75 * math.pi, 1.25 * math.pi, 1.75 * math.pi)])
    loft(mb, f, rings, m)


def seated_figure(f, c, z, m=BRONZE):
    """low-poly seated bronze (about 220 triangles) facing +w: throne, draped lap, torso, head, arms on the knees"""
    mb = STD
    loft(mb, f, [rectz(c - 0.85, c + 0.85, 0.9, 2.4, z), rectz(c - 0.85, c + 0.85, 0.9, 2.4, z + 1.0)], m)      # throne seat
    loft(mb, f, [rectz(c - 0.85, c + 0.85, 0.9, 1.3, z + 1.0), rectz(c - 0.72, c + 0.72, 0.95, 1.25, z + 2.25)], m)  # back
    loft(mb, f, [[(c - 0.55, 1.45, z + 1.0), (c + 0.55, 1.45, z + 1.0), (c + 0.55, 1.45, z + 1.5), (c - 0.55, 1.45, z + 1.5)],
                 [(c - 0.5, 2.85, z + 1.0), (c + 0.5, 2.85, z + 1.0), (c + 0.5, 2.85, z + 1.42), (c - 0.5, 2.85, z + 1.42)]],
         m)                                                                                                    # lap
    loft(mb, f, [rectz(c - 0.62, c + 0.62, 2.45, 3.2, z), rectz(c - 0.5, c + 0.5, 2.4, 2.95, z + 1.2)], m)          # drapery
    loft(mb, f, [rectz(c - 0.45, c + 0.45, 3.15, 3.45, z), rectz(c - 0.42, c + 0.42, 3.15, 3.4, z + 0.16)], m)     # feet
    loft(mb, f, [ell(c, 1.75, z + 1.35, 0.5, 0.38), ell(c, 1.7, z + 1.95, 0.47, 0.33),
                 ell(c, 1.64, z + 2.27, 0.58, 0.3), ell(c, 1.64, z + 2.4, 0.26, 0.2)], m)                  # torso, shoulders
    loft(mb, f, [ell(c, 1.7, z + 2.38, 0.12, 0.12), ell(c, 1.72, z + 2.52, 0.19, 0.21),
                 ell(c, 1.72, z + 2.74, 0.2, 0.22), ell(c, 1.7, z + 2.88, 0.11, 0.12)], m)                 # head
    for k in (-1, 1):
        limb(mb, f, [(c + k * 0.6, 1.64, z + 2.2), (c + k * 0.62, 1.95, z + 1.62), (c + k * 0.38, 2.6, z + 1.55)],
             0.12, m)                                                                                          # arm


for fp, z in PED:                                       # seated bronze figure on each pedestal, facing Forbes Ave
    seated_figure(fp, 3.0, z)                           # export pass (review defect 6): a seated silhouette, not boxes
# loggia: balustrade between column pedestals, the back wall's three arched niches, pier relief
fL = FaceUV((LU0, PFACE - 0.25), (LU1, PFACE - 0.25), (0, 1))
peds = [0.55] + [u - LU0 for u in COL_U] + [fL.L - 0.55]
for sc in peds:
    fL.box(FAC["N"], sc - 0.55, sc + 0.55, -0.85, 0.2, Z_LOGGIA, Z_COL0, STONE, "YxXZ")
for a, b in zip(peds, peds[1:]):
    a, b = a + 0.55, b - 0.55
    fL.box(FAC["N"], a, b, -0.4, 0.05, Z_LOGGIA, Z_LOGGIA + 0.2, STONE, "YyZ")
    fL.box(FAC["N"], a, b, -0.45, 0.1, Z_COL0 - 0.17, Z_COL0, STONE, "YyzZ")
    nb = int((b - a) / 0.32)
    for j in range(nb):
        s = a + (j + 0.5) * (b - a) / nb
        fL.box(STD, s - 0.08, s + 0.08, -0.3, -0.05, Z_LOGGIA + 0.2, Z_COL0 - 0.17, STONE, "YyxX")
fB = FaceUV((LU0, PV0), (LU1, PV0), (0, 1))            # loggia back wall = the pavilion's north face
for sc in (4.5, 7.5, 10.5):
    arch_window(fB, sc, 2.0, Z_COL0 + 0.6, 14.4, glass=True)
    fB.box(WIN, sc - 1.1, sc + 1.1, 0, 0.1, 15.2, 16.6, STONE, "YxXzZ")
    fB.rect(STD, sc - 0.95, sc + 0.95, 15.35, 16.45, 0.104, JOINT)
fB.box(FAC["N"], 0, fB.L, 0, 0.35, Z_ARCH - 0.6, Z_ARCH, STONE, "YxXz")               # back-wall cornice under the ceiling
# piers: sunk panels, capital band, base moulding; the frieze strip and the attic balustrade
for u0, u1 in ((PU0, LU0), (LU1, PU1)):
    fp = FaceUV((u0, PFACE), (u1, PFACE), (0, 1))
    fp.rect(STD, 0.55, PIER_W - 1.0, Z_COL0 + 1.0, 15.9, 0.006, JOINT)
    fp.box(FAC["N"], 0.7, PIER_W - 1.15, 0, 0.04, Z_COL0 + 1.15, 15.75, STONE, "YxXzZ")
    fp.box(FAC["N"], -0.1, PIER_W + 0.1, 0, 0.25, Z_ARCH - 1.0, Z_ARCH, STONE, "YxXzZ")
    fp.box(FAC["N"], -0.08, PIER_W + 0.08, 0, 0.2, Z_LOGGIA - 0.5, Z_COL0, STONE, "YxXZ")
    joints(fp, 0, PIER_W, gP + 0.2, Z_LOGGIA - 0.6, 0.55, [], w=3.5)
    for fs in (FaceUV((u0, PV0 + 0.5), (u0, PFACE), (-1, 0)), FaceUV((u1, PFACE), (u1, PV0 + 0.5), (1, 0))):
        if exposed(fs.P(fs.L / 2, 0.6, 12.0)):
            fs.box(FAC["N"], 0, fs.L, 0, 0.2, Z_ARCH - 1.0, Z_ARCH, STONE, "YxXzZ")
            fs.box(FAC["N"], 0, fs.L, 0, 0.2, Z_LOGGIA - 0.5, Z_COL0, STONE, "YxXZ")
            joints(fs, 0, fs.L, gP + 0.2, Z_LOGGIA - 0.6, 0.55, [], w=1.0)
fF = FaceUV((PU0, PFACE), (PU1, PFACE), (0, 1))
fF.box(FAC["N"], 0, fF.L, 0, 0.08, Z_ARCH, Z_ARCH + 0.3, STONE, "YxXz")                # architrave fasciae
fF.box(FAC["N"], 0, fF.L, 0, 0.14, Z_ARCH + 0.4, Z_FRIEZE0, STONE, "YxXz")
fA = FaceUV((LU0, PV1 - 0.5), (LU1, PV1 - 0.5), (0, 1))                                  # attic front (v 9.8)
fA.rect(STD, 0.3, fA.L - 0.3, Z_CORN1 + 0.25, 21.75, 0.004, JOINT)
nb = int((fA.L - 0.6) / 0.34)
for j in range(nb):
    s = 0.3 + (j + 0.5) * (fA.L - 0.6) / nb
    fA.box(STD, s - 0.09, s + 0.09, 0.0, 0.14, Z_CORN1 + 0.25, 21.75, STONE, "YxX")
fA.box(FAC["N"], 0, fA.L, 0, 0.12, 21.75, 22.3, STONE, "YxXz")

# ------------------------------------------------------------------------------------------------ 4. every other wall
# Google 3D obliques (east court, south front, apse) and the Library lane's Street View: the 1903-07 wings carry the
# same storeys all round: a granite water table, a channel-rusticated ground storey with rectangular windows, a belt
# course, round-arched windows in the piano nobile, small square windows in the frieze under the cornice, and the main
# cornice at the eave.  The apse adds pilasters between its bays; the turrets get small windows.
SKIP = ("M_RTU", "M_Chimney", "M_Statue", "M_Portico", "M_Hall_Finial", "M_Dino_Mon", "M_Dino_Slope", "M_Dino_Flat",
        "M_Spine", "M_WestStrip", "M_Front_W", "M_Front_E", "M_Front_Band", "M_Front_WBay", "M_Pavilion", "M_Turret")
PLAIN = ("M_Hall", "M_Shed")          # high hall walls: cornice only
BAY = 4.6
Z_LO = (3.6, 6.6)
Z_BELT = (8.4, 8.85)
Z_UP0, Z_UP1 = 9.8, 14.4
nwin = {"arch": 0, "rect": 0, "frieze": 0, "basement": 0}


def sunk_panel(f, c, wd, z0, z1, frame=0.2, depth=0.12):
    """a blind stone panel in a rusticated storey: a moulded frame round plain ashlar, with the recess's shadow along
    its top and one side"""
    a, b = c - wd / 2, c + wd / 2
    f.box(WIN, a - frame, a, 0, depth, z0, z1, STONE, "YxX")
    f.box(WIN, b, b + frame, 0, depth, z0, z1, STONE, "YxX")
    f.box(WIN, a - frame, b + frame, 0, depth, z1, z1 + frame, STONE, "YxXZ")
    f.box(WIN, a - frame - 0.08, b + frame + 0.08, 0, depth + 0.06, z0 - 0.16, z0, STONE, "YxXZ")
    f.rect(STD, a, b, z1 - 0.1, z1, 0.008, JOINT)
    f.rect(STD, a, a + 0.08, z0, z1 - 0.1, 0.008, JOINT)
    return (a - frame - 0.08, b + frame + 0.08, z0 - 0.16, z1 + frame)


COURT_SIGNS = []


def court_door(f, c, g, wd=2.6, h=2.9):
    """the at-grade east-court entrance: glazed doors in a stone surround under a dark canopy (no collide)"""
    a, b = c - wd / 2, c + wd / 2
    z0, z1 = g + 0.02, g + h
    f.rect(WIN, a, b, z0, z1, G_W, GLASS)
    for sv in (a + 0.05, c, b - 0.05):                                                       # door frames
        f.box(WIN, sv - 0.05, sv + 0.05, G_W, G_W + 0.06, z0, z1, BRONZE, "YxX")
    f.box(WIN, a, b, G_W, G_W + 0.06, z1 - 0.65, z1 - 0.55, BRONZE, "YzZ")                  # transom
    f.box(WIN, a - 0.3, a, 0, 0.14, z0, z1 + 0.3, STONE, "YxX")                              # surround
    f.box(WIN, b, b + 0.3, 0, 0.14, z0, z1 + 0.3, STONE, "YxX")
    f.box(WIN, a - 0.3, b + 0.3, 0, 0.14, z1, z1 + 0.3, STONE, "YxXZ")
    cz0, cz1, cw = z1 + 0.35, z1 + 0.95, 1.8                                                 # canopy: soffit, fascia
    f.box(WIN, c - 2.3, c + 2.3, 0, cw, cz0, cz1, BRONZE)
    COURT_SIGNS.append((f, c, cw, cz0, cz1))
    return (a - 0.3, b + 0.3, z0 - 0.4, z1 + 0.3)


def generic_edge(name, a, b):
    d = Vector((b[0] - a[0], b[1] - a[1]))
    L = d.length
    if L < 1.0:
        return
    t = d / L
    f = Face(a, b, (t.y, -t.x))
    side = f.side()
    roof = [roof_at(name, *(f.P(s, -0.06, 0).xy)) for s in (0.3, 0.25 * L, 0.5 * L, 0.75 * L, L - 0.3)]
    roof = [r for r in roof if r is not None]
    if not roof:
        return
    eave = min(roof)
    top = lambda s: (roof_at(name, *(f.P(s, -0.06, 0).xy)) or eave)
    is_apse, is_turret = name == "M_Apse", name.startswith("M_Turret")
    if name in PLAIN:
        cornice(f, 0, L, eave, side)
        return
    if eave < 12.0:
        return
    n = max(1, round(L / BAY))
    bw = L / n
    holes = []
    # export pass (review defect 3): wing B2's east face is the public face of the east court (drop-off).  The Apr 2024
    # user pano there shows a basement storey at grade with rectangular windows and the at-grade "Portal Entry" door under
    # a dark canopy, blind sunk panels (not windows) in the rusticated storey, arches alternating glazed / blind and
    # larger frieze windows.  The door is about two-thirds of the way north (v ~ -88..-95): the bay nearest v -91.5.
    court = name == "M_Wing_B2" and side == "E"
    door_k = min(range(n), key=lambda k: abs((k + 0.5) * bw - (-91.5 - (-115.5)))) if court else -1
    door_cut = []
    for k in range(n):
        sc = (k + 0.5) * bw
        g = f.ground(sc)
        # piano nobile: round-arched windows
        wd = min(2.3, 0.5 * bw)
        crown = min(Z_UP1, eave - 2.6)
        if crown - wd / 2 - Z_UP0 > 1.0 and all(exposed(f.P(s, 0.6, z)) for s in (sc - wd / 2, sc, sc + wd / 2)
                                                for z in (Z_UP0 + 0.3, crown - 0.3)):
            holes.append(arch_window(f, sc, wd, Z_UP0, crown, glass=not (court and k % 2)))
            nwin["arch"] += 1
        # ground storey
        w2 = min(1.6, 0.42 * bw)
        z0 = max(Z_LO[0], g + 1.3)
        if Z_LO[1] - z0 > 1.2 and all(exposed(f.P(s, 0.6, z)) for s in (sc - w2 / 2, sc + w2 / 2) for z in (z0 + 0.2, Z_LO[1] - 0.2)):
            holes.append(sunk_panel(f, sc, w2, z0, Z_LO[1]) if court else rect_window(f, sc, w2, z0, Z_LO[1], cornice=True))
            nwin["panel" if court else "rect"] = nwin.get("panel" if court else "rect", 0) + 1
        # raised basement where the ground falls away (east side); the court entrance takes one bay at grade
        if k == door_k and exposed(f.P(sc, 0.6, g + 1.5)):
            h = court_door(f, sc, g)
            holes.append(h)
            door_cut.append((h[0], h[1]))
        elif Z_LO[0] - g > 3.3 and all(exposed(f.P(s, 0.6, g + 1.6)) for s in (sc - w2 / 2, sc + w2 / 2)):
            holes.append(rect_window(f, sc, w2, g + 0.9, g + 2.3, frame=0.15, bars=False))
            nwin["basement"] += 1
        # frieze windows under the cornice
        if eave >= 18.5 and not is_turret:
            w3 = min(1.5 if court else 1.1, 0.25 * bw if not court else 0.36 * bw)
            fz0, fz1 = (eave - 3.75, eave - 2.3) if court else (eave - 3.5, eave - 2.35)
            if all(exposed(f.P(s, 0.6, z)) for s in (sc - w3 / 2, sc + w3 / 2) for z in (fz0 + 0.1, fz1 - 0.1)):
                holes.append(rect_window(f, sc, w3, fz0, fz1, frame=0.14, sill=False, bars=False))
                nwin["frieze"] += 1
    if is_apse:
        for sv in (0.0,):
            pilaster(f, sv, side, z0=Z_BELT[1], z1=eave - 2.2, wd=0.7)
    gmin = min(f.ground(s) for s in (0.2, L / 2, L - 0.2))
    band(f, 0, L, gmin - 0.4, gmin + 0.9, 0.14, side, top=top, holes=door_cut)              # water table
    joints(f, 0, L, gmin + 0.9, Z_BELT[0], 0.55, holes)
    band(f, 0, L, *Z_BELT, 0.16, side, top=top)
    band(f, 0, L, Z_UP0 - 0.2, Z_UP0, 0.08, side, top=top)                                  # sill course
    if is_turret:
        band(f, 0, L, eave - 0.55, eave - 0.02, 0.35, side)
    else:
        cornice(f, 0, L, eave, side)
    HOLES[(name, a, b)] = holes


for o in MOBJ:
    if o.name.startswith(SKIP) or o.name not in PLAN:
        continue
    ring = PLAN[o.name]
    area = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    if area < 0:
        ring = ring[::-1]
    for i in range(len(ring)):
        generic_edge(o.name, ring[i], ring[(i + 1) % len(ring)])


# turrets (review defect 5): plain round drums (16 sides in massing.py), a plinth ring, a top ring with a low metal cap and
# three small stair windows climbing round the outward side (Google 3D close south oblique)
def turret(tu, tv, r=2.4, nt=16):
    ac = (-440.2, -158.25)                                       # the apse centre (massing.py AC_U, AC_V)
    out = math.atan2(tv - ac[1], tu - ac[0])
    org = Face((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))               # identity frame: P(s, w, z) = world (s, w, z)

    def ringw(rr, z):
        return [(*W(tu + rr * math.cos(2 * math.pi * j / nt), tv + rr * math.sin(2 * math.pi * j / nt)), z) for j in range(nt)]
    cx, cy = W(tu, tv)
    g = min(gz(*W(tu + (r + 1) * math.cos(t), tv + (r + 1) * math.sin(t))) for t in (out - 1, out, out + 1))
    loft(STD, org, [ringw(r + 0.14, g - 0.4), ringw(r + 0.14, g + 0.9)], STONE)                 # plinth
    loft(STD, org, [ringw(r + 0.1, 8.4), ringw(r + 0.1, 8.75)], STONE)                          # belt (the wall's)
    loft(STD, org, [ringw(r + 0.28, 14.45), ringw(r + 0.28, 15.1)], STONE)                      # top ring
    loft(STD, org, [ringw(r + 0.12, 15.1), ringw(r * 0.55, 15.45)], ROOFM)                     # low cap
    jo = round((out / (2 * math.pi)) * nt - 0.5)                                                 # facet facing out
    side = 1 if tu > ac[0] else -1
    nw = 0
    for k, z0 in ((-1, 3.4), (0, 6.6), (1, 10.6)):
        j = (jo + side * k) % nt
        t0, t1 = 2 * math.pi * j / nt, 2 * math.pi * (j + 1) / nt
        tm = 0.5 * (t0 + t1)
        f = FaceUV((tu + r * math.cos(t0), tv + r * math.sin(t0)), (tu + r * math.cos(t1), tv + r * math.sin(t1)),
                   (math.cos(tm), math.sin(tm)))
        if exposed(f.P(f.L / 2, 0.6, z0 + 0.5)) and z0 > g + 1.2:
            rect_window(f, f.L / 2, 0.6, z0, z0 + 1.0, frame=0.08, depth=0.08)
            nw += 1
    return nw


for tu, tv in ((-428.2, -165.8), (-452.4, -165.8)):
    nwin["turret"] = nwin.get("turret", 0) + turret(tu, tv)
print("WINDOWS", json.dumps(nwin))

# ------------------------------------------------------------------------------------------------ 5. roofs
# Google 3D: the Forbes range, the pavilion, the big hall's pyramid, the gallery gable east of it, the lean-to and the long
# east wing are skylit (grey glazing in long strips between metal bars, running down the slope); the cross wings, links,
# south wing and apse are plain grey metal.  The hall's lantern is glazed all round.
# export pass (review defect 2): cross wing A is glazed too (rows of pale panes from the Library line to its glazed east hip
# above the Art museum's copper gallery; Google 3D top-down and east oblique).  Exact names: wing B2, cross wing C, the links,
# the south wing and the apse are plain metal (review).  Strips hidden inside another volume are left out.
GLAZED = {"M_Front_W", "M_Front_E", "M_Pavilion", "M_Hall", "M_Gable_1", "M_Shed", "M_Wing_B", "M_Cross_A"}
SK_PERIOD, SK_W, SK_END, SK_OFF = 1.75, 1.15, 0.7, 0.035


def covered(p):
    """inside some massing volume (a strip there would be hidden)"""
    for nm, bv, x0, x1, y0, y1, z0, z1 in BV:
        if x0 - 0.01 <= p.x <= x1 + 0.01 and y0 - 0.01 <= p.y <= y1 + 0.01 and z0 <= p.z <= z1 and inside_obj(bv, p):
            return True
    return False


def glaze_poly(V, nrm):
    """glazing strips (running down the slope) over a convex sloped roof polygon V (world), normal nrm"""
    h = Vector((-nrm.y, nrm.x, 0)).normalized()
    q = nrm.cross(h).normalized()                          # in-plane, up-slope or down-slope
    o = V[0]
    P2 = [((p - o).dot(h), (p - o).dot(q)) for p in V]
    hmin, hmax = min(p[0] for p in P2), max(p[0] for p in P2)

    def qext(hh):
        qs = []
        n = len(P2)
        for i in range(n):
            (h0, q0), (h1, q1) = P2[i], P2[(i + 1) % n]
            if (h0 - hh) * (h1 - hh) <= 0 and abs(h1 - h0) > 1e-9:
                qs.append(q0 + (q1 - q0) * (hh - h0) / (h1 - h0))
            elif abs(h0 - hh) < 1e-9:
                qs.append(q0)
        return (min(qs), max(qs)) if qs else None

    nst = int((hmax - hmin - 0.6) / SK_PERIOD)
    if nst < 1:
        return 0
    h0 = hmin + 0.5 * (hmax - hmin - nst * SK_PERIOD)
    cnt = 0
    for k in range(nst):
        a = h0 + k * SK_PERIOD + 0.5 * (SK_PERIOD - SK_W)
        b = a + SK_W
        ea, eb = qext(a), qext(b)
        if not ea or not eb:
            continue
        qa0, qa1 = ea[0] + SK_END, ea[1] - SK_END
        qb0, qb1 = eb[0] + SK_END, eb[1] - SK_END
        if qa1 - qa0 < 0.8 or qb1 - qb0 < 0.8:
            continue
        P = lambda hh, qq: o + h * hh + q * qq + nrm * SK_OFF
        if all(covered(P(0.5 * (a + b), qa0 + (qa1 - qa0) * t) + EZ * 0.05) for t in (0.2, 0.5, 0.8)):
            continue
        ROOFG.face([P(a, qa0), P(b, qb0), P(b, qb1), P(a, qa1)], nrm, SKY)
        cnt += 1
    return cnt


nsk = 0
for o in MOBJ:
    if o.name not in GLAZED:
        continue
    me = o.data
    R = o.matrix_world.to_3x3()
    for p in me.polygons:
        nrm = (R @ p.normal).normalized()
        V = [o.matrix_world @ me.vertices[i].co for i in p.vertices]
        if 0.3 < nrm.z < 0.97 and min(v.z for v in V) < 37.0:              # sloped roof planes (not the lantern cap)
            nsk += glaze_poly(V, nrm)
        elif o.name == "M_Hall" and abs(nrm.z) < 0.1 and min(v.z for v in V) > 37.0:      # lantern clerestory
            hdir = Vector((-nrm.y, nrm.x, 0)).normalized()
            s_ = [(v - V[0]).dot(hdir) for v in V]
            s0, s1 = min(s_), max(s_)
            z0, z1 = min(v.z for v in V) + 0.25, max(v.z for v in V) - 0.3
            base = V[0] - hdir * (V[0] - V[0]).dot(hdir)
            f = Face((V[0].x, V[0].y), (V[0].x + hdir.x, V[0].y + hdir.y), (nrm.x, nrm.y))
            s0 -= 0.0
            f.rect(ROOFG, s0 + 0.3, s1 - 0.3, z0, z1, 0.02, SKY)
            nm_ = int((s1 - s0) / 1.2)
            for j in range(1, nm_):
                sv = s0 + j * (s1 - s0) / nm_
                f.box(ROOFG, sv - 0.04, sv + 0.04, 0.02, 0.08, z0, z1, BRONZE, "YxX")
print("SKYLIGHT strips", nsk)
# dinosaur hall: the raised monitors' east faces are glazed (a grid of panes in Google 3D)
for nm in ("M_Dino_Mon_1", "M_Dino_Mon_2"):
    ring = PLAN[nm]
    us = [UV(*p) for p in ring]
    u1 = max(p[0] for p in us)
    v0, v1 = min(p[1] for p in us), max(p[1] for p in us)
    f = FaceUV((u1, v0), (u1, v1), (1, 0))
    z0, z1 = 19.6, 22.45 - 0.3
    f.rect(ROOFG, 0.3, f.L - 0.3, z0, z1, 0.02, SKY)
    for j in range(1, int(f.L / 1.5)):
        sv = 0.3 + j * (f.L - 0.6) / int(f.L / 1.5)
        f.box(ROOFG, sv - 0.04, sv + 0.04, 0.02, 0.08, z0, z1, BRONZE, "YxX")
    f.box(ROOFG, 0.3, f.L - 0.3, 0.02, 0.08, 0.5 * (z0 + z1) - 0.04, 0.5 * (z0 + z1) + 0.04, BRONZE, "YzZ")

# ------------------------------------------------------------------------------------------------ 6. signs
SG = []


def sign(f, a, b, z0, z1, text):
    mb = MB()
    f.box(mb, a, b, 0.0, 0.03, z0, z1, STONE)
    ob = mb.obj(f"SIGN_{len(SG) + 1}", "SIGN_DETAIL", collide=False)
    ob["text"] = text
    SG.append(ob)


fFr = FaceUV((PU0, PFACE + 0.001), (PU1, PFACE + 0.001), (0, 1))
sign(fFr, PIER_W + 0.3, fFr.L - PIER_W - 0.3, Z_FRIEZE0 + 0.08, Z_CORN0 - 0.12, "FRANKLIN      BRAMANTE      PHIDIAS")
sign(fFr, fFr.L - PIER_W + 0.4, fFr.L - 0.4, Z_FRIEZE0 + 0.08, Z_CORN0 - 0.12, "DARWIN")
sign(fFr, 0.4, PIER_W - 0.4, Z_FRIEZE0 + 0.08, Z_CORN0 - 0.12, "ICTINVS")
fFz = FaceUV((WB_U1, FACE_W + 0.001), (-443.0, FACE_W + 0.001), (0, 1))
sign(fFz, 1.0, fFz.L - 1.0, FZ["frieze"][0] + 0.15, FZ["frieze"][1] - 0.15,
     "(Range frieze inscription: 'THIS BUILDING DEDICATED TO LITERA...' is legible in the Sep 2026 Street View from the "
     "portico steps; the rest is behind trees and lamp posts, so it is not drawn)")

for f, c, cw, cz0, cz1 in COURT_SIGNS:                  # the east-court entrance canopy (review defect 3)
    fo = Face((f.P(0, cw + 0.001, 0).x, f.P(0, cw + 0.001, 0).y), (f.P(f.L, cw + 0.001, 0).x, f.P(f.L, cw + 0.001, 0).y),
              (f.n.x, f.n.y))
    sign(fo, c - 2.0, c + 2.0, cz0 + 0.08, cz1 - 0.08, "Portal Entry")
    SG[-1].data.materials[0] = bpy.data.materials[BRONZE]

# ------------------------------------------------------------------------------------------------ write objects
for k, mb in FAC.items():
    mb.obj(f"F_Facade_{k}", f"FACADE_{k}")
WIN.obj("F_Windows", "WINDOW_DETAIL", collide=False)
STD.obj("F_StoneDetail", "STONE_DETAIL", collide=False)
ob = ROOFG.obj("F_RoofGlazing", "ROOFS", collide=False)


# ------------------------------------------------------------------------------------------------ box UVs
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

# ------------------------------------------------------------------------------------------------ report, verify, save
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
print("GRADES portico", round(gP, 2), "door sill", round(z_door, 2))
gl = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), gl)
r = dict(gl["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
