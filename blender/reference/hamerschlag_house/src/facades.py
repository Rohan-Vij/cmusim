# Hamerschlag House (OSM way/27591466) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hamerschlag_house.blend \
#       --python blender/reference/hamerschlag_house/src/facades.py
# 1. re-execs massing.py (rebuilds HAMERSCHLAG_HOUSE_MASSING; no verify / save), 2. splits each wing prism into the
#    lidar-true pieces the facades need (column-storey core, slab band, residence block inset behind the sawtooth, roof
#    slab), 3. rebuilds every other child collection of HAMERSCHLAG_HOUSE, 4. box UVs, 5. lidar check, save.
# The roof slab keeps the full lidar outline at 38.62 (and the coping 0.1 m over it), so the lidar fit is unchanged; the
# walls and the slab band (28.95-29.60) stand behind the roof edge (export pass, REVIEW.md defects 1-8): sawtooth tips
# 0.24-0.46 m and end walls 0.5 m behind it, teeth 1.05-1.25 m deep, court faces with their steps turned S.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2022, pano A on Skibo Dr at world (516.7, -405.8) (W of the W wing's NW corner), heading 120: the W
#     wing's W face and N end. Buff brick. The long face is a sawtooth of ~10 canted panels per face: each panel carries
#     one horizontal strip window per floor (light frames, 3 lights, ~2.0 x 0.6 m, near the panel's N end), and each
#     step between panels is a narrow dark-brown face turned to the N holding one tall narrow window per floor (2 lights).
#     A straight light roof edge runs over the teeth; a straight concrete slab edge runs under them, carried on square
#     concrete columns (~every second tooth) over an open storey (bikes) with glazing set well back. The N end is mostly
#     blank brick with a dark-brown vertical band holding two columns of tall windows.
#   Street View Sep 2022, pano B at (523.7, -410.4), heading 20: the NW corner: the column storey (beam on square columns,
#     glazed lobby behind at the N end), the strip windows (one light hinged out) and the brown window slot of the N end.
#   Google Maps 3D (heading 60 from the W; heading 151 from behind Boss / McGill; heading 155 between the wings): the
#     sawtooth on all four long faces, the blank N ends with dark slots, the light roofs with coping, small vents and
#     hatches, and the low link with a light fascia on its pointed N front behind the deck.
#   CDFD (published): the 2024 Neighborhood Commons sits at plaza level under the wings' N ends and between them
#     (exposed concrete frame, glass); its roof is the first-floor deck. No sign found.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +29.4 deg.
# Plane frame: a along p0->p1, w outward (right of p0->p1 seen from above), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "hamerschlag_house", "HAMERSCHLAG_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, meet, pip = MS["G"], MS["meet"], MS["pip"]
WING_W, WING_E, LINK, DECK = MS["WING_W"], MS["WING_E"], MS["LINK"], MS["DECK"]
Z_WING, Z_LINK, Z_DECK = MS["Z_WING"], MS["Z_LINK"], MS["Z_DECK"]

# ---- levels (CMU Housing: First, Second, Third over a column storey) ----
Z_SLAB0, Z_SLAB1 = 28.95, 29.60      # concrete slab edge under the brick (Street View: a band over the columns)
FLOORS = (29.62, 32.62, 35.62)       # First / Second / Third (First = deck level, ~3.0 m floors)
Z_RS0 = 38.00                        # roof slab underside / top of brick; roof 38.62, coping +0.10
STRIP = (1.05, 1.65, 2.00)           # strip window: sill / head above the floor, width
SLOT = (0.25, 2.55, 0.50)            # tall window in the brown step: sill / head above the floor, width
P_SAW = 3.56                         # target tooth pitch (~10 teeth on a 35.6 m face, one room per tooth)
CORE_IN = 1.60                       # column-storey enclosure set back from the roof edge on the ends
# tooth depth / setback per face: FACES below (export pass, after REVIEW.md)
COL = 0.45                           # square column side
REV = 0.12                           # window reveal depth

BRICK, BROWN, CONC, ROOFM = "MAT_BuffBrick", "MAT_BrickBrown", "MAT_Concrete", "MAT_RoofMembrane"
GLASS, FRAME, RAIL, AHU = "MAT_GlassDark", "MAT_MullionSilver", "MAT_RailSteel", "MAT_AHU"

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
MASS = bpy.data.collections[TOP + "_MASSING"]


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


mat(BROWN, (0.30, 0.245, 0.215), 0.9)                     # dark-brown step faces / window slots (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # residence windows + Commons glazing (shared)
mat(FRAME, (0.62, 0.64, 0.66), 0.35, 0.7)                 # light window frames, Commons mullions (shared)
mat(RAIL, (0.16, 0.17, 0.18), 0.5, 0.6)                   # deck guard rail (shared)
mat(AHU, (0.70, 0.71, 0.70), 0.45, 0.4)                   # rooftop units, hatches, vents (shared)
assert all(n in bpy.data.materials for n in (BRICK, CONC, ROOFM))   # from massing.py


# ------------------------------------------------------------------ builders
class MB:
    """world-space mesh builder"""

    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face_xyz(s, P, N, m):
        P = [Vector(p) for p in P]
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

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


class Plane:
    """vertical plane through world xy p0 -> p1; outward w = right of p0->p1"""

    def __init__(s, p0, p1):
        s.p0 = Vector((p0[0], p0[1], 0.0))
        d = Vector((p1[0] - p0[0], p1[1] - p0[1], 0.0))
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))

    def X(s, a, w, z):
        return s.p0 + s.t * a + s.n * w + Vector((0, 0, z))

    def N(s, na, nw, nz):
        return s.t * na + s.n * nw + Vector((0, 0, nz))

    def g(s, a, w=1.5):
        p = s.X(a, w, 0)
        return gz(p.x, p.y)


def plane_facing(pa, pb, want):
    """Plane through pa, pb whose outward normal points along world xy `want`"""
    P = Plane(pa, pb)
    return P if P.n.x * want[0] + P.n.y * want[1] >= 0 else Plane(pb, pa)


class LB:
    """local (a, w, z) faces on a Plane, written into a world MB"""

    def __init__(s, mb, P):
        s.mb, s.P = mb, P

    def face(s, pts, nrm, m):
        s.mb.face_xyz([s.P.X(*p) for p in pts], s.P.N(*nrm), m)

    def rect_w(s, a0, a1, z0, z1, w, sign, m):
        if a1 - a0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(a0, w, z0), (a1, w, z0), (a1, w, z1), (a0, w, z1)], (0, sign, 0), m)

    def rect_a(s, a, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(a, w0, z0), (a, w1, z0), (a, w1, z1), (a, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, a0, a1, w0, w1, z, sign, m):
        if a1 - a0 > 1e-4 and w1 - w0 > 1e-4:
            s.face([(a0, w0, z), (a1, w0, z), (a1, w1, z), (a0, w1, z)], (0, 0, sign), m)

    def box(s, a0, a1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if a1 - a0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face([(a0, w1, z0), (a1, w1, z0), (a1, w1, z1), (a0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(a0, w0, z0), (a1, w0, z0), (a1, w0, z1), (a0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(a0, w0, z1), (a1, w0, z1), (a1, w1, z1), (a0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(a0, w0, z0), (a1, w0, z0), (a1, w1, z0), (a0, w1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(a0, w0, z0), (a0, w1, z0), (a0, w1, z1), (a0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(a1, w0, z0), (a1, w1, z0), (a1, w1, z1), (a1, w0, z1)], (1, 0, 0), m)


def skin(lb, a0, a1, z0, z1, holes, m, w_out, w_in):
    """flat face at w_out with rectangular holes (a, b, za, zb); each hole gets reveals back to w_in"""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], a0), min(h[1], a1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            H.append((a, b, za, zb))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = a0
        for a, b in cut + [(a1, a1)]:
            if a - u > 1e-4:
                lb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb) in H:
        lb.rect_a(a, w_in, w_out, za, zb, 1, m)
        lb.rect_a(b, w_in, w_out, za, zb, -1, m)
        if za > z0 + 1e-4:              # a hole that reaches the slab / roof slab needs no reveal floor / soffit there
            lb.rect_z(a, b, w_in, w_out, za, 1, m)
        if zb < z1 - 1e-4:
            lb.rect_z(a, b, w_in, w_out, zb, -1, m)


def window(lb, dl, a, b, za, zb, wg, mullions, transom=None, sill=True):
    """glass at wg (the back of the reveal), light frame + mullions on the detail builder dl"""
    lb.rect_w(a, b, za, zb, wg, 1, GLASS)
    fw, d = 0.05, 0.05
    dl.box(a, b, wg, wg + d, zb - fw, zb, FRAME, "FD")
    dl.box(a, b, wg, wg + d, za, za + fw, FRAME, "FT")
    dl.box(a, a + fw, wg, wg + d, za, zb, FRAME, "FR")
    dl.box(b - fw, b, wg, wg + d, za, zb, FRAME, "FL")
    for k in range(1, mullions + 1):
        x = a + (b - a) * k / (mullions + 1)
        dl.box(x - 0.025, x + 0.025, wg, wg + d, za + fw, zb - fw, FRAME, "FLR")
    if transom is not None:
        dl.box(a + fw, b - fw, wg, wg + d, transom - 0.025, transom + 0.025, FRAME, "FTD")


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


BUILD = {}       # collection key -> MB


def mb(key):
    if key not in BUILD:
        BUILD[key] = MB()
    return BUILD[key]


def emit_all():
    for key, b in BUILD.items():
        if not b.f:
            continue
        name = "F_" + key.lower()
        ob = bpy.data.objects.new(name, b.mesh(name))
        coll(key).objects.link(ob)
        if key.endswith("_DETAIL"):
            ob["cm_collide"] = 0


# ------------------------------------------------------------------ massing split (lidar-true pieces)
def offset_ring(ring, dists):
    """ring (CCW, grid G) with edge i moved inward by dists[i]"""
    n = len(ring)
    L = []
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        t = (b[0] - a[0], b[1] - a[1])
        ln = math.hypot(*t)
        nin = (-t[1] / ln, t[0] / ln)
        L.append(((a[0] + nin[0] * dists[i], a[1] + nin[1] * dists[i]), t))
    return [meet(*L[i - 1], *L[i]) for i in range(n)]


def prism(name, ring_g, z0, z1, side, topm, botm, cap_top=True, cap_bot=True):
    ring = [G(u, v) for u, v in ring_g]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    tp = [bm.verts.new((x, y, z1)) for x, y in ring]
    mats = list(dict.fromkeys([side, topm, botm]))
    mi = {m: mats.index(m) for m in mats}
    if cap_bot:
        bm.faces.new(list(reversed(bot))).material_index = mi[botm]
    if cap_top:
        bm.faces.new(tp).material_index = mi[topm]
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], tp[j], tp[i]]).material_index = mi[side]
    caps = [f for f in bm.faces if len(f.verts) > 4]
    bmesh.ops.triangulate(bm, faces=caps, quad_method="BEAUTY", ngon_method="EAR_CLIP")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    MASS.objects.link(ob)
    return ob


# ---- review fixes (REVIEW.md defects 1, 2, 5; renders/review/saw_lidar.py on the raw lidar wall returns) ----
# The walls stand behind the roof edge (the roof slab overhangs them): every long face is a sawtooth whose tips are
# `set` behind the roof edge and whose recesses are `set + D` behind it. Outer faces turn their steps N, the two
# courtyard faces turn them S (W court face fit 0.104 vs 0.182; the E court face is a tie, taken as the mirror).
FACES = {   # (wing, ring edge): (tip setback, tooth depth, steps face, facade key)
    ("W", 4): (0.42, 1.05, "N", "W"),
    ("W", 1): (0.24, 1.25, "S", "COURT"),
    ("E", 7): (0.40, 1.20, "S", "COURT"),
    ("E", 4): (0.46, 1.10, "N", "E"),
}
END_SET = 0.50        # end walls and chamfers: lidar p50 0.58, p10 0.43 behind the roof edge
ROOMS_BACK = 0.30     # Rooms prism this far behind the deepest wall line (glass never closer than 0.16 m)
ENDS = {  # (wing, ring edge): (facade key, brown slot position along the edge or None)
    ("W", 3): ("N", 0.42), ("W", 2): ("N", None), ("W", 0): ("S", 0.45), ("W", 5): ("S", None),
    ("E", 5): ("N", 0.58), ("E", 6): ("N", None), ("E", 0): ("S", 0.50),
    ("E", 1): ("S", None), ("E", 2): ("S", None), ("E", 3): ("S", None),
}
RINGS = {"W": WING_W, "E": WING_E}
# W wing: edges 0 S, 1 E(court), 2 NE chamfer, 3 N, 4 W, 5 SW chamfer
# E wing: edges 0 S, 1-2 notch, 3 SE chamfer, 4 E, 5 N, 6 NW chamfer, 7 W(court)
SIDE_W = {0: "S", 1: "COURT", 2: "N", 3: "N", 4: "W", 5: "S"}
SIDE_E = {0: "S", 1: "S", 2: "S", 3: "S", 4: "E", 5: "N", 6: "N", 7: "COURT"}
SIDES = {"W": SIDE_W, "E": SIDE_E}


def zslot(zf):
    """slot window sill / head on floor zf; the head stays 0.13 m under the roof slab (defect 4)"""
    return zf + SLOT[0], min(zf + SLOT[1], Z_RS0 - 0.13)


def prism_w(name, ring_w, z0, z1, side, topm, botm, cap_top=True, cap_bot=True):
    """prism() for a world-space ring"""
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring_w]
    tp = [bm.verts.new((x, y, z1)) for x, y in ring_w]
    mats = list(dict.fromkeys([side, topm, botm]))
    mi = {m: mats.index(m) for m in mats}
    if cap_bot:
        bm.faces.new(list(reversed(bot))).material_index = mi[botm]
    if cap_top:
        bm.faces.new(tp).material_index = mi[topm]
    n = len(ring_w)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], tp[j], tp[i]]).material_index = mi[side]
    caps = [f for f in bm.faces if len(f.verts) > 4]
    bmesh.ops.triangulate(bm, faces=caps, quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    MASS.objects.link(ob)
    return ob


def wing_outline(nm):
    """the wall line at the slab band (CCW world points, each tagged with the kind of segment it starts) and the tooth
    tips per long edge. Long edges: sawtooth on the wall ring (tips at w 0, recesses at -D); other edges: straight."""
    ring = RINGS[nm]
    n = len(ring)
    wd = [FACES[(nm, i)][0] if (nm, i) in FACES else END_SET for i in range(n)]
    wall = [G(*p) for p in offset_ring(ring, wd)]
    pts, tips = [], {}
    for i in range(n):
        A, B = wall[i], wall[(i + 1) % n]
        if (nm, i) not in FACES:
            pts.append((A, "end", i))
            continue
        s, D, steps, key = FACES[(nm, i)]
        northplus = ring[(i + 1) % n][1] > ring[i][1]          # does a increase toward the north?
        fwd = northplus if steps == "N" else not northplus     # tip at the larger-a end of each panel
        W = Plane(A, B)
        m = max(1, round(W.L / P_SAW))
        P = W.L / m
        if fwd:
            seq = [((0.0, 0.0), "step"), ((0.0, -D), "panel_r")]
            for j in range(1, m):
                seq += [((j * P, 0.0), "step"), ((j * P, -D), "panel_r")]
            ts = [(j * P, -1) for j in range(1, m + 1)]
        else:
            seq = [((0.0, 0.0), "panel_t")]
            for j in range(1, m):
                seq += [((j * P, -D), "step"), ((j * P, 0.0), "panel_t")]
            seq += [((W.L, -D), "step")]
            ts = [(j * P, +1) for j in range(m)]
        for (a, w), kind in seq:
            p = W.X(a, w, 0)
            pts.append(((p.x, p.y), kind, i))
        tips[i] = (W, ts, D)
    return pts, tips


# ---- link infill under the court overhangs: the link roof and its N front run in to the recessed court walls ----
def _u_on(line, v):
    return lerp_v(*line, v)[0]


lerp_v, WE_L, EW_L, L_S = MS["lerp_v"], MS["WE"], MS["EW"], MS["L_S"]
V_LF = -626.1                                  # link front ends (massing.py)
EXT_W = FACES[("W", 1)][0] + FACES[("W", 1)][1] + 0.10
EXT_E = FACES[("E", 7)][0] + FACES[("E", 7)][1] + 0.10
LINK_EXT_W = [(_u_on(WE_L, L_S) - EXT_W, L_S), (_u_on(WE_L, L_S), L_S), (_u_on(WE_L, V_LF), V_LF),
              (_u_on(WE_L, V_LF) - EXT_W, V_LF)]
LINK_EXT_E = [(_u_on(EW_L, L_S), L_S), (_u_on(EW_L, L_S) + EXT_E, L_S), (_u_on(EW_L, V_LF) + EXT_E, V_LF),
              (_u_on(EW_L, V_LF), V_LF)]
LINK_X = [LINK_EXT_W[0], LINK_EXT_E[1], LINK_EXT_E[2], LINK[2], LINK[3], LINK[4], LINK_EXT_W[3]]
LINK_W = [G(u, v) for u, v in LINK_X]
DECK_W = [G(u, v) for u, v in DECK]


def in_ring_w(p, ring_w):
    return pip(p[0], p[1], ring_w)


OUTLINES = {}
for nm, ring in RINGS.items():
    o = MASS.objects.get(f"M_Wing_{nm}")
    zb = o["z_base"]
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(me)
    n = len(ring)
    deep = [FACES[(nm, i)][0] + FACES[(nm, i)][1] if (nm, i) in FACES else END_SET for i in range(n)]
    core = offset_ring(ring, [d + 0.35 if (nm, i) in FACES else CORE_IN for i, d in enumerate(deep)])
    rooms = offset_ring(ring, [d + ROOMS_BACK for d in deep])
    OUTLINES[nm] = wing_outline(nm) + (core,)
    prism(f"M_Wing_{nm}_Core", core, zb, Z_SLAB0, CONC, CONC, CONC, cap_top=False)
    prism_w(f"M_Wing_{nm}_Slab", [p for p, _, _ in OUTLINES[nm][0]], Z_SLAB0, Z_SLAB1, CONC, CONC, CONC)
    prism(f"M_Wing_{nm}_Rooms", rooms, Z_SLAB1, Z_RS0, BRICK, BRICK, BRICK, cap_top=False, cap_bot=False)
    prism(f"M_Wing_{nm}_Roof", ring, Z_RS0, Z_WING, CONC, ROOFM, CONC)
prism("M_Link_Ext_W", LINK_EXT_W, Z_SLAB0 + 0.02, Z_LINK, CONC, ROOFM, CONC)
prism("M_Link_Ext_E", LINK_EXT_E, Z_SLAB0 + 0.02, Z_LINK, CONC, ROOFM, CONC)


def under_link(Pp, a, za):
    c = Pp.X(a, 0.05, 0)
    return in_ring_w((c.x, c.y), LINK_W) and za < Z_LINK + 0.15


# ------------------------------------------------------------------ wing long faces: the sawtooth
def panel(Pp, tip0, key):
    """canted buff panel: one strip window per floor next to the step at its recessed end (defect 3)"""
    f, dt = LB(mb(f"FACADE_{key}"), Pp), LB(mb("WINDOW_DETAIL"), Pp)
    holes = []
    for zf in FLOORS:
        a0 = Pp.L - 0.30 - STRIP[2] if tip0 else 0.30
        a1 = a0 + STRIP[2]
        za, zh = zf + STRIP[0], zf + STRIP[1]
        if za < Pp.g((a0 + a1) / 2, 1.5) + 0.3 or under_link(Pp, (a0 + a1) / 2, za):
            continue
        holes.append((a0, a1, za, zh))
        window(f, dt, a0, a1, za, zh, -REV, 2)
        dt.box(a0 - 0.05, a1 + 0.05, 0.0, 0.06, za - 0.055, za + 0.005, CONC, "FTLR")   # sill (defect 6: off the reveal)
    skin(f, 0.0, Pp.L, Z_SLAB1, Z_RS0, holes, BRICK, 0.0, -REV)


def step(Pp, key):
    """dark-brown step face with one tall narrow window per floor"""
    f, dt = LB(mb(f"FACADE_{key}"), Pp), LB(mb("WINDOW_DETAIL"), Pp)
    holes = []
    a0 = (Pp.L - SLOT[2]) / 2
    a1 = a0 + SLOT[2]
    for zf in FLOORS:
        za, zh = zslot(zf)
        if za < Pp.g(Pp.L / 2, 1.5) + 0.3 or under_link(Pp, Pp.L / 2, za):
            continue
        holes.append((a0, a1, za, zh))
        window(f, dt, a0, a1, za, zh, -0.10, 0, transom=za + 0.55 * (zh - za))
    skin(f, 0.0, Pp.L, Z_SLAB1, Z_RS0, holes, BROWN, 0.0, -0.10)


def end_wall(Pp, key, slot_at=None, slot_w=1.70):
    """blank buff brick on the wall line (0.5 m under the roof overhang), with a dark-brown slot of two window columns"""
    f, dt = LB(mb(f"FACADE_{key}"), Pp), LB(mb("WINDOW_DETAIL"), Pp)
    holes = []
    if slot_at is not None and Pp.L > slot_w + 1.0:
        sc = Pp.L * slot_at
        b0, b1 = sc - slot_w / 2, sc + slot_w / 2
        holes.append((b0, b1, Z_SLAB1, Z_RS0))
        wh = []
        for zf in FLOORS:
            za, zh = zslot(zf)
            if za < Pp.g(sc, 1.5) + 0.3:
                continue
            for c in (sc - 0.38, sc + 0.38):
                wh.append((c - 0.27, c + 0.27, za, zh))
                window(f, dt, c - 0.27, c + 0.27, za, zh, -0.14, 0, transom=za + 0.55 * (zh - za))
        skin(f, b0, b1, Z_SLAB1, Z_RS0, wh, BROWN, -0.06, -0.14)
    skin(f, 0.0, Pp.L, Z_SLAB1, Z_RS0, holes, BRICK, 0.0, -0.06)


def columns(W, ts, key):
    """one square concrete column under every tooth tip (defect 5), on the panel side, where the storey is open"""
    f = LB(mb(f"FACADE_{key}"), W)
    w1 = -0.17
    w0 = w1 - COL
    for a, d in ts:
        a0, a1 = (a - COL, a) if d < 0 else (a, a + COL)
        a0, a1 = max(a0, 0.0), min(a1, W.L)
        am = (a0 + a1) / 2
        c = W.X(am, (w0 + w1) / 2, 0)
        if in_ring_w((c.x, c.y), DECK_W):
            continue                    # inside the 2024 Commons (exposed frame inside the deck block)
        zg = min(gz(c.x, c.y), W.g(am, 0.5)) - 0.3
        if zg > Z_SLAB0 - 0.3:
            continue                    # buried by the rising grade toward the S ends
        f.box(a0, a1, w0, w1, zg, Z_SLAB0, CONC, "FBLR")


def core_glazing(core, key_of_edge):
    """storefront skin on the column-storey enclosure (glass, light mullions every 1.5 m) where it is open"""
    for i in range(len(core)):
        key = key_of_edge(i)
        a, b = core[i], core[(i + 1) % len(core)]
        Pc = Plane(G(*a), G(*b))
        f, dt = LB(mb(f"FACADE_{key}"), Pc), LB(mb("WINDOW_DETAIL"), Pc)
        nseg = max(1, round(Pc.L / 1.5))
        for k in range(nseg):
            a0, a1 = Pc.L * k / nseg, Pc.L * (k + 1) / nseg
            am = (a0 + a1) / 2
            c = Pc.X(am, 0.5, 0)
            if in_ring_w((c.x, c.y), DECK_W):
                continue
            zg = Pc.g(am, 0.8) - 0.2
            if zg > Z_SLAB0 - 0.5:
                continue
            f.rect_w(a0, a1, zg, Z_SLAB0, 0.02, 1, GLASS)
            dt.box(a0, a0 + 0.06, 0.02, 0.10, zg, Z_SLAB0, FRAME, "FLR")
            dt.box(a0, a1, 0.02, 0.10, zg + 2.4, zg + 2.46, FRAME, "FTD") if zg + 2.6 < Z_SLAB0 else None


for nm, (pts, tips, core) in OUTLINES.items():
    for k, (p, kind, i) in enumerate(pts):
        q = pts[(k + 1) % len(pts)][0]
        Pp = Plane(p, q)
        if Pp.L < 1e-3:
            continue
        if kind == "end":
            end_wall(Pp, *ENDS[(nm, i)])
        elif kind == "step":
            step(Pp, FACES[(nm, i)][3])
        else:
            panel(Pp, kind == "panel_t", FACES[(nm, i)][3])
    for i, (W, ts, D) in tips.items():
        columns(W, ts, FACES[(nm, i)][3])
    core_glazing(core, lambda i, s=SIDES[nm]: s[i])


# ------------------------------------------------------------------ Commons (deck block) + link
def storefront(P, key, a0, a1, z_top, door_at=None, frame_every=6.0, mull=1.5):
    """2024 Commons glazing at grade under a concrete fascia, exposed concrete columns"""
    f, dt = LB(mb(f"FACADE_{key}"), P), LB(mb("WINDOW_DETAIL"), P)
    nseg = max(1, round((a1 - a0) / mull))
    for k in range(nseg):
        s0, s1 = a0 + (a1 - a0) * k / nseg, a0 + (a1 - a0) * (k + 1) / nseg
        sm = (s0 + s1) / 2
        zg = P.g(sm, 0.8) - 0.2
        if zg > z_top - 0.5:
            continue
        f.rect_w(s0, s1, zg, z_top, 0.03, 1, GLASS)
        dt.box(s0, s0 + 0.07, 0.03, 0.13, zg, z_top, FRAME, "FLR")
        if zg + 3.0 < z_top:
            dt.box(s0, s1, 0.03, 0.13, zg + 2.7, zg + 2.76, FRAME, "FTD")
    ncol = max(1, round((a1 - a0) / frame_every))
    for k in range(ncol + 1):
        s = a0 + (a1 - a0) * k / ncol
        s = min(max(s, a0 + 0.25), a1 - 0.25)
        zg = P.g(s, 0.8) - 0.3
        if zg < z_top - 0.5:
            f.box(s - 0.25, s + 0.25, 0.0, 0.35, zg, z_top, CONC, "FLR")
    if door_at is not None:
        zg = P.g(door_at, 1.0)
        a, b = door_at - 0.95, door_at + 0.95
        dt.box(a, b, 0.03, 0.14, zg + 2.3, zg + 2.38, FRAME, "FTD")
        dt.box(door_at - 0.04, door_at + 0.04, 0.03, 0.14, zg, zg + 2.3, FRAME, "FLR")
        for x in (door_at - 0.3, door_at + 0.22):
            dt.box(x, x + 0.08, 0.14, 0.19, zg + 0.9, zg + 1.3, FRAME, "FTDLR")
        f.box(a - 0.3, b + 0.3, 0.0, 0.9, zg - 0.3, zg + 0.02, CONC, "FTLR")      # landing


def fascia(P, key, a0, a1, z0, z1, proud=0.05):
    LB(mb(f"FACADE_{key}"), P).box(a0, a1, -0.02, proud, z0, z1, CONC, "FTDLR")


# deck edges: N (edge 6), W (edge 7), E (edge 5), and the S walls under the wings (edges 0, 4)
for i, key, door in ((6, "N", 0.5), (7, "W", None), (5, "E", None), (0, "COURT", None), (4, "COURT", None)):
    a, b = DECK[i], DECK[(i + 1) % len(DECK)]
    P = Plane(G(*a), G(*b))
    storefront(P, key, 0.0, P.L, Z_SLAB0, door_at=None if door is None else P.L * door)
    if i in (6, 7, 5):
        fascia(P, key, -0.05, P.L + 0.05, Z_SLAB0, Z_DECK + 0.02)

# guard rail round the open deck edges (N, W, E): top rail 1.07 m, posts every ~1.5 m, two mid rails
for i in (6, 7, 5):
    a, b = DECK[i], DECK[(i + 1) % len(DECK)]
    P = Plane(G(*a), G(*b))
    r = LB(mb("RAIL_DETAIL"), P)
    z0 = Z_DECK + 0.02
    r.box(0.0, P.L, -0.20, -0.14, z0 + 1.02, z0 + 1.07, RAIL, "FBTDLR")
    for zz in (z0 + 0.12, z0 + 0.55):
        r.box(0.0, P.L, -0.19, -0.15, zz, zz + 0.03, RAIL, "FBTD")
    npost = max(1, round(P.L / 1.5))
    for k in range(npost + 1):
        s = min(max(P.L * k / npost, 0.03), P.L - 0.03)
        r.box(s - 0.03, s + 0.03, -0.20, -0.14, z0, z0 + 1.02, RAIL, "FBLR")

# link: pointed N front (edges 2, 3) glazed under a light fascia, plus the infill fronts under the court overhangs;
# S wall on the courtyard (extended ring LINK_X)
def link_front(P, doors=False):
    f, dt = LB(mb("FACADE_N"), P), LB(mb("WINDOW_DETAIL"), P)
    zt = Z_LINK - 0.70
    f.rect_w(0.0, P.L, Z_DECK + 0.02, zt, 0.03, 1, GLASS)
    nseg = max(1, round(P.L / 1.2))
    for k in range(nseg + 1):
        s = min(max(P.L * k / nseg, 0.04), P.L - 0.04)
        dt.box(s - 0.04, s + 0.04, 0.03, 0.15, Z_DECK + 0.02, zt, FRAME, "FLR")
    dt.box(0.0, P.L, 0.03, 0.15, Z_DECK + 2.6, Z_DECK + 2.66, FRAME, "FTD")
    f.box(-0.02, P.L + 0.02, -0.02, 0.35, zt, Z_LINK + 0.08, CONC, "FTDLR")         # light fascia
    if doors:                                                                       # doors to the deck by the peak
        dt.box(0.3, 2.2, 0.03, 0.16, Z_DECK + 2.25, Z_DECK + 2.33, FRAME, "FTD")


for i in (2, 3):
    a, b = LINK[i], LINK[(i + 1) % len(LINK)]
    link_front(Plane(G(*a), G(*b)), doors=(i == 3))
for ext in (LINK_EXT_W, LINK_EXT_E):
    a, b = ext[2], ext[3]
    link_front(Plane(G(*a), G(*b)))
a, b = LINK_X[0], LINK_X[1]
P = Plane(G(*a), G(*b))
skin(LB(mb("FACADE_S"), P), 0.0, P.L, P.g(P.L / 2, 1.0) - 0.4, Z_LINK - 0.10, [], BRICK, 0.08, 0.0)
fascia(P, "S", -0.02, P.L + 0.02, Z_LINK - 0.10, Z_LINK + 0.10, proud=0.15)


# ------------------------------------------------------------------ roofs: coping, units, hatches
rf = MB()


def fxyz(P, N, m):
    rf.face_xyz(P, N, m)


def coping(ring, z, w=0.30, h=0.10):
    inner = offset_ring(ring, [w] * len(ring))
    O = [G(*p) for p in ring]
    I = [G(*p) for p in inner]
    n = len(O)
    for i in range(n):
        j = (i + 1) % n
        fxyz([(*O[i], z + h), (*O[j], z + h), (*I[j], z + h), (*I[i], z + h)], (0, 0, 1), CONC)
        nn = (O[j][1] - O[i][1], -(O[j][0] - O[i][0]), 0)
        fxyz([(*O[i], z - 0.02), (*O[j], z - 0.02), (*O[j], z + h), (*O[i], z + h)], nn, CONC)
        fxyz([(*I[i], z), (*I[j], z), (*I[j], z + h), (*I[i], z + h)], (-nn[0], -nn[1], 0), CONC)


def gbox(u0, u1, v0, v1, z0, z1, m, sides="SNEWT"):
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        fxyz([(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m)
    if "T" in sides:
        fxyz([(p.x, p.y, z1) for p in c], (0, 0, 1), m)


def gcyl(u, v, r, z0, z1, m, n=8):
    P = [G(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    cx, cy = G(u, v)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        fxyz([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
             ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0), m)
    fxyz([(p[0], p[1], z1) for p in P], (0, 0, 1), m)


coping(WING_W, Z_WING)
coping(WING_E, Z_WING)
coping(LINK, Z_LINK)
# lidar roof units (NOTES.md "Roof elements")
gbox(273.6, 274.6, -636.7, -634.7, Z_WING, 39.50, AHU)
gcyl(276.8, -635.4, 0.30, Z_WING, 40.10, AHU)
gbox(273.6, 274.3, -630.4, -629.7, Z_WING, 39.60, AHU)
gbox(293.9, 295.0, -636.5, -635.7, Z_WING, 40.10, AHU)
gbox(296.4, 296.9, -630.3, -629.9, Z_WING, 39.60, AHU)
# Google 3D: small light hatches / vents in a row along each wing's roof (kept 0.15 m high: the lidar shows no bump)
for u, vs in ((272.5, (-616.5, -623.0, -643.5)), (298.3, (-617.0, -623.5, -642.5))):
    for v in vs:
        gbox(u - 0.45, u + 0.45, v - 0.45, v + 0.45, Z_WING, Z_WING + 0.15, AHU)
for u, v in ((270.0, -620.0), (275.5, -640.0), (301.0, -620.5), (295.5, -646.0)):
    gcyl(u, v, 0.18, Z_WING, Z_WING + 0.9, AHU, n=6)

ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)

emit_all()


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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
