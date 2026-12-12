# William Pitt Union (former Hotel Schenley, Rutan & Russell 1898; University of Pittsburgh, not CMU): facades and roofs.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/william_pitt_union.blend \
#       --python blender/reference/william_pitt_union/src/facades.py
# 1. re-execs massing.py (rebuilds WILLIAM_PITT_UNION_MASSING; no verify / save), 2. rebuilds every other child
# collection of WILLIAM_PITT_UNION, 3. box UVs, 4. lidar check, save.
#
# Method (as webster_hall): each vertical face of each massing prism is clipped against the other prisms (sampled every
# 0.25 m); every exposed band gets a skin OFF proud of the massing with recessed openings (glass at G_W), so the massing
# stays the shadow / collider source and the roof fit is unchanged. Small parts (sashes, grilles, rails, balusters) go
# in *_DETAIL collections (cm_collide = 0).
#
# Evidence (Street View, reference only, nothing saved or traced; NOTES.md "Facades"):
#   Sep 2022, Bigelow lawn (40.44389, -79.95418) heading 226, pitch 92-125: NE elevation. Dark red brick, cream stone
#     surrounds on PAIRED double-hung windows (one stone frame, a stone mullion between the two sashes); 9 pair stacks
#     across the 53 m face, a single-light stack in each outer part, narrow single slots between the central pairs.
#     The centre (the 0.87 m recess, v -6.6..17.2) has 5 pairs; on its 7th floor the 3 middle pairs are round-arched
#     with stone oculi between, over a stone balcony on brackets at the 6th-floor sills; a stone string course over the
#     arches; 3 floors above; light stone cornice and parapet. 8 window rows show above the one-storey NE wing.
#     NE wing (the porch enclosed as the Lower Lounge about 1911): brick piers, 5 bays of dark grille transom windows
#     above a dark metal canopy on slim black posts, glazed walls and doors under it, a stone entablature on top, a
#     wide flight of steps at the centre from the Bigelow plaza.
#   Oct 2024, Fifth Ave (40.44404, -79.95539) heading 136, fov 75 / 20: NW elevation. 5 pair stacks (slots between
#     the 3 central ones), 9 rows above the portico (floors 2-10 over a tall main floor), stone belt at the portico
#     top, string courses under the 8th and 10th floors. Portico: 4 stone columns with small capitals, 3 bays, double
#     doors with transoms behind each bay, deep plain entablature, four risers across the front from Gallagher Plaza;
#     big dark ground-floor windows either side under flat brick arches.
#   Forbes Ave (40.44304, -79.95415 / 40.44311, -79.95391): SE face mostly hidden by trees and parked trucks; the
#     upper floors repeat the paired-window order. The Forbes entrance (1980-83, basement level) is taken from the
#     Wikipedia text and the lidar projection; its details are assumed (NOTES.md "Uncertainties").
# Storeys: 10 (Pittsburgh Magazine "MultiStories": 10 storeys, 121 ft) = main floor 7.15 + floors 2-10 from 13.2 at
# (44.30 - 13.20) / 9 = 3.456 m.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix, geometry
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "william_pitt_union", "WILLIAM_PITT_UNION"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
Lxy = MS["L"]
OX, OY, TH = MS["OX"], MS["OY"], MS["TH"]
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
S_SW, S_NE, S_SE, S_NW = MS["S_SW"], MS["S_NE"], MS["S_SE"], MS["S_NW"]
N_U1, N_V0, N_V1 = MS["N_U1"], MS["N_V0"], MS["N_V1"]
Z_SLAB, Z_PARAPET = MS["Z_SLAB"], MS["Z_PARAPET"]


def toL(x, y):
    dx, dy = x - OX, y - OY
    return dx * _c + dy * _s, -dx * _s + dy * _c


OFF, G_W = 0.12, 0.0            # skin plane / glass plane, w outward of the massing wall (0.12 reveal)
# Export-pass fix (REVIEW defect 1): every pane is knifed into the massing face it lies on (knife_panes at the end),
# so the glass IS the wall surface at w = 0 and never lies over an uncut wall.
BRICK, STONE = "MAT_BrickRed", "MAT_Limestone"
GLASS, BRONZE, WHITE, METAL = "MAT_GlassDark", "MAT_DarkBronze", "MAT_WhitePanel", "MAT_MetalPanel"
# Export-pass (REVIEW defect 11): the shopfront glass and the penthouse paint are merged into MAT_GlassDark /
# MAT_Limestone (near-identical colours), 11 -> 9 materials = 9 draws.
GLASS_SHOP, PAINT = GLASS, STONE

# ---- storeys
Z_MAIN = 7.15                   # main (lobby) floor = the portico deck (DEM 7.0-7.2 under it; plaza 6.55)
Z_BASE = 7.45                   # top of the stone water table
FLOORS = [13.20 + 3.456 * k for k in range(9)]          # floors 2..10
ROWS = [(f + 0.75, f + 2.60) for f in FLOORS]
SLOT_ROWS = [(f + 1.05, f + 2.45) for f in FLOORS]
ROW_GF = (8.10, 11.90)          # main-floor windows
BELT_GF = (12.85, 13.25)        # stone belt at the portico top (Street View NW)
BELT_8 = (33.70, 33.98)         # string course over the 7th-floor arches (under the 8th floor)
BELT_10 = (40.60, 40.85)        # sill course of the 10th floor
COR = (43.75, 44.30)            # crown cornice under the parapet (parapet / coping to 45.2 is massing limestone)
BED = (43.45, 43.75)
HW = 1.05                       # half width of a paired window opening (two 0.75 sashes + a 0.30 stone mullion)
BELT_2 = (FLOORS[1] - 0.30, FLOORS[1])   # NW / SE: main string course under the 3rd-floor sills (REVIEW defect 4)
BELT_PT = (12.95, 13.15)                 # NW / SE: thin band at the portico top

# bay patterns in frame L (from the Street View elevations; symmetric about each face centre)
NE_PAIRS = [-17.82, -9.82, -3.52, 0.88, 5.28, 9.68, 14.08, 21.28, 29.28]   # v of the pair stacks on the NE face
NE_SINGLES = [-13.82, 25.28]
NE_SLOTS = [-1.32, 3.08, 7.48, 11.88]
NE_ARCH = [0.88, 5.28, 9.68]                    # 7th floor round-arched pairs (index 5 in FLOORS)
NE_OCULI = [-1.32, 3.08, 7.48, 11.88]
NW_PAIRS = [1.17, 6.17, 11.17, 16.17, 21.17]   # u of the pair stacks on the NW and SE faces
NW_SLOTS = [8.67, 13.67]
PORTICO_COLS = [3.60, 8.67, 13.73, 18.80]       # u of the four portico columns
PORTICO_DOORS = [6.13, 11.20, 16.27]
COL_V, COL_R = 36.45, 0.38
WING_BAYS = [-7.45 + 5.26 * (k + 0.5) for k in range(5)]   # v of the 5 NE wing bays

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
MCOLL = bpy.data.collections[TOP + "_MASSING"]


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark hotel windows (shared)
mat(BRONZE, (0.12, 0.10, 0.08), 0.45, 0.6)                # doors, canopy, posts, grilles (shared)
mat(WHITE, (0.88, 0.88, 0.85), 0.6)                       # white sashes (shared)
assert all(n in bpy.data.materials for n in (BRICK, STONE, METAL, PAINT))   # from massing.py


# ------------------------------------------------------------------ mesh builder (wall-local coords s, w, z)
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
        if c.dot(Vector(N)) < 0:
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
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(u1, w0, w1, z0, z1, 1, m)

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
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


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


# ================================================================== massing volumes (rings read back from the prisms)
KIND = {
    "M_Slab": "slab", "M_LowSW": "low", "M_AssemblyRoom": "low", "M_NorthStrip": "low", "M_NEWing": "wing",
    "M_TerraceS": "terr", "M_TerraceN": "terr", "M_PorchSE": "porchse", "M_TerraceSE": "terrse",
    "M_ParapetSE": "parapet", "M_ParapetSW": "parapet", "M_CourtRoof": "plain", "M_ServiceCourtSW": "plain",
    "M_AssemblyWallE": "plain",
    "M_PH_West": "ph", "M_PH_Machine": "ph", "M_PH_Overrun": "ph", "M_PH_South": "ph", "M_PH_SouthTop": "ph",
    "M_PorchNW": "entab", "M_PorchNE": "ignore", "M_PorchNWDeck": "deck", "M_PorchNEDeck": "deck",
    "M_LeanTo": "cover", "M_CourtSouth": "cover", "M_CourtSkylight": "cover", "M_AssemblySkylight": "cover",
    "M_RoofRaisedS": "cover", "M_RoofUnitC": "cover", "M_SkylightsW": "cover", "M_RoofUnitW": "cover",
    "M_SkylightsSW": "cover",
}
NO_COVER = {"entab", "ignore"}
VOLS = []
for o in MCOLL.objects:
    if o.name not in KIND:
        continue
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
    if o.name in ("M_CourtSkylight", "M_AssemblySkylight"):
        ring = [(v.x, v.y) for v in vs[:4]]
    else:
        ring = [(v.x, v.y) for v in vs[:len(vs) // 2]]
    kind = KIND[o.name]
    VOLS.append(dict(name=o.name[2:], ring=ring, z0=z0, z1=z1, kind=kind,
                     top=Z_PARAPET if kind == "slab" else z1))


def in_ring(x, y, ring):
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside


class Wall:
    """One vertical face of a massing prism from ring[k] to ring[k+1]; outward = right of travel (rings are CCW)."""

    def __init__(s, vol, k):
        ring = vol["ring"]
        s.vol, s.k = vol, k
        a, b = ring[k], ring[(k + 1) % len(ring)]
        s.p0 = Vector((a[0], a[1], 0.0))
        d = Vector((b[0] - a[0], b[1] - a[1], 0.0))
        s.L = d.length
        s.t = d / max(s.L, 1e-9)
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()
        s.holes = []
        s.noreveal = set()          # holes whose square reveal is not built (oculi: round reveal instead)
        s.zcuts = set()
        s.az = math.degrees(math.atan2(s.n.y, s.n.x)) % 360      # 43.55 = NE, 133.55 = NW, 223.55 = SW, 313.55 = SE
        s.side = ("NE", "NW", "SW", "SE")[int(((s.az - 43.55 + 45) % 360) // 90)]
        mu, mv = toL(*s.xy(s.L / 2, 1.5))
        cu, cv = toL(*s.xy(s.L / 2, 1.0))
        s.court = vol["kind"] == "slab" and S_SW < cu < N_U1 and N_V0 < cv < N_V1
        s.uL, s.vL = toL(*s.xy(s.L / 2))
        s.face = s.side
        if vol["kind"] == "slab":
            if s.court:
                s.face = "COURT"
            elif s.L < 1.2:
                s.face = "RET"
        s.name = f"{vol['name']}_{s.face}{k}"
        s.ext0, s.ext1 = s._ext(ring, k)
        s.zg_min = min(gz(*s.xy(s.L * f / 8, 1.0)) for f in range(9)) - 0.30   # one skin bottom per face
        s.segs = s._segments()

    def _ext(s, ring, k):
        n = len(ring)
        out = []
        for (i0, i1, i2) in ((k - 1, k, k + 1), (k, k + 1, k + 2)):
            a, b, c = ring[i0 % n], ring[i1 % n], ring[i2 % n]
            d1 = Vector((b[0] - a[0], b[1] - a[1]))
            d2 = Vector((c[0] - b[0], c[1] - b[1]))
            if d1.length < 1e-6 or d2.length < 1e-6:
                out.append(0.0)
                continue
            d1.normalize()
            d2.normalize()
            cr = d1.x * d2.y - d1.y * d2.x
            ang = math.atan2(cr, d1.dot(d2))          # >0 left turn = convex for a CCW ring
            e = OFF * math.tan(min(abs(ang), math.radians(80)) / 2)
            out.append(e if ang > 0 else -e)
        return out

    def xy(s, sv, w=0.0):
        p = s.p0 + s.t * sv + s.n * w
        return (p.x, p.y)

    def _cover(s, sv):
        x, y = s.xy(sv, 0.25)       # 0.25: the low block's north edge runs 0-0.25 m off the Assembly Room's
        bot = max(s.zg_min, s.vol["z0"])
        tp = s.vol["top"]
        covs = [v for v in VOLS if v is not s.vol and v["kind"] not in NO_COVER and in_ring(x, y, v["ring"])]
        changed = True
        while changed:
            changed = False
            for v in covs:
                if v["z1"] - v["z0"] < 0.8 and v["z0"] > bot + 1.0:
                    continue
                if v["z0"] <= bot + 1.0 and v["z1"] > bot:
                    bot, changed = v["z1"], True
                elif bot + 1.0 < v["z0"] < tp:
                    tp, changed = v["z0"], True
        return bot, tp

    def _segments(s):
        n = max(2, int(s.L / 0.25) + 1)
        out = []
        for k in range(n - 1):
            a, b = s.L * k / (n - 1), s.L * (k + 1) / (n - 1)
            bot, tp = s._cover((a + b) / 2)
            if tp - bot < 0.05:
                continue
            bot, tp = round(bot, 2), round(tp, 2)
            if out and abs(out[-1][1] - a) < 1e-6 and abs(out[-1][2] - bot) < 0.03 and abs(out[-1][3] - tp) < 0.03:
                out[-1][1] = b
                continue
            out.append([a, b, bot, tp])
        return out

    def band(s, sv):
        for a, b, bo, tp in s.segs:
            if a - 1e-6 <= sv <= b + 1e-6:
                return bo, tp
        return None

    def fits(s, a, b, z0, z1, below=0.30, above=0.25):
        if a < 0.15 or b > s.L - 0.15:
            return False
        n = max(2, int((b - a) / 0.25) + 1)
        for k in range(n):
            bd = s.band(a + (b - a) * k / (n - 1))
            if bd is None or bd[0] > z0 - below or bd[1] < z1 + above:
                return False
        return True

    def ground(s, sv):
        return gz(*s.xy(sv, 1.5))

    def s_at(s, u=None, v=None):
        """position along this wall of the frame-L line u = const or v = const"""
        uu = s.uL if u is None else u
        vv = s.vL if v is None else v
        return (Vector((*Lxy(uu, vv), 0)) - s.p0).dot(s.t)


WALLS = []
for vol in VOLS:
    if vol["kind"] in ("cover", "ignore", "deck"):
        continue
    for k in range(len(vol["ring"])):
        W = Wall(vol, k)
        if W.L < 0.05 or not W.segs:
            continue
        WALLS.append(W)


# ------------------------------------------------------------------ REVIEW defect 10: collinear skins must not overlap
# Where two volumes' walls lie in one plane (slab / terraces, slab / low block, slab / north strip), each skin ran on to
# its own mitred corner, so the two skins overlapped coplanar. The lower-priority skin now stops where the higher one ends.
PRIO = {"slab": 0, "porchse": 1, "wing": 2, "low": 3, "terr": 4, "terrse": 5, "plain": 6, "parapet": 7}


def trim_collinear():
    n_trim = 0
    for i, W in enumerate(WALLS):
        pw = PRIO.get(W.vol["kind"])
        if pw is None:
            continue
        blocks = []
        for j, W2 in enumerate(WALLS):
            p2 = PRIO.get(W2.vol["kind"])
            if W2.vol is W.vol or p2 is None or (p2, j) > (pw, i):
                continue
            if W.n.dot(W2.n) < 0.999 or abs(W.n.dot(W2.p0 - W.p0)) > 0.02:
                continue
            for a2, b2, bo2, tp2 in W2.segs:
                a2e = a2 - W2.ext0 if abs(a2) < 1e-6 else a2
                b2e = b2 + W2.ext1 if abs(b2 - W2.L) < 1e-6 else b2
                q0, q1 = ((W2.p0 + W2.t * x - W.p0).dot(W.t) for x in (a2e, b2e))
                blocks.append((min(q0, q1), max(q0, q1), bo2, tp2))
        if not blocks:
            continue
        out = []
        for a, b, bo, tp in W.segs:
            ea = a - W.ext0 if abs(a) < 1e-6 else a
            eb = b + W.ext1 if abs(b - W.L) < 1e-6 else b
            for c0, c1, bo2, tp2 in blocks:
                if bo2 > bo + 1.0 or tp2 < tp - 0.05 or c1 <= ea + 1e-4 or c0 >= eb - 1e-4:
                    continue
                if c0 <= ea + 1e-4:                 # block covers the start: start where it ends
                    a = ea = c1
                    n_trim += 1
                elif c1 >= eb - 1e-4:               # block covers the end
                    b = eb = c0
                    n_trim += 1
            if eb - ea > 0.05:
                out.append([a, b, bo, tp])
        W.segs = out
    print("TRIM collinear skin ends", n_trim)


trim_collinear()
WALLS = [W for W in WALLS if W.segs]


# ------------------------------------------------------------------ skin with holes, material per (s, z) cell
def m_of(W, sv, z):
    k = W.vol["kind"]
    if k in ("porchse", "terrse", "parapet", "entab"):
        return STONE
    if k == "ph":
        return PAINT
    if k == "slab":
        return STONE if (z < Z_BASE or z > Z_SLAB) else BRICK
    if k == "wing":
        return STONE if (z < 6.90 or z > 12.60) else BRICK
    if k == "terr":
        return STONE if (z < 6.60 or z > 9.60) else BRICK
    if k == "low":
        return STONE if (z < Z_BASE or z > W.vol["top"] - 0.45) else BRICK
    return BRICK


def zcuts_of(W):
    k = W.vol["kind"]
    return {"slab": {Z_BASE, Z_SLAB}, "wing": {6.90, 12.60}, "terr": {6.60, 9.60},
            "low": {Z_BASE, W.vol["top"] - 0.45}}.get(k, set())


def build_skin(W):
    segs = [list(sg) for sg in W.segs]
    if abs(segs[0][0]) < 1e-6:
        segs[0][0] = -W.ext0
    if abs(segs[-1][1] - W.L) < 1e-6:
        segs[-1][1] = W.L + W.ext1
    H = W.holes
    sc = set()
    for (a, b, za, zb) in H:
        sc |= {a, b}
    zc = sorted(W.zcuts | zcuts_of(W))
    for a0, b0, bo, tp in segs:
        cuts = sorted({a0, b0} | {c for c in sc if a0 < c < b0})
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-5:
                continue
            mid = (a + b) / 2
            hs = sorted((h for h in H if h[0] <= mid <= h[1]), key=lambda h: h[2])
            solids, z = [], bo
            for h in hs:
                if h[2] > z:
                    solids.append((z, h[2]))
                z = max(z, h[3])
            if tp > z:
                solids.append((z, tp))
            for z0, z1 in solids:
                zs = [z0] + [c for c in zc if z0 < c < z1] + [z1]
                for za, zb in zip(zs, zs[1:]):
                    W.mb.rect_w(a, b, za, zb, OFF, 1, m_of(W, mid, (za + zb) / 2))
        for (sv, sg) in ((a0, -1), (b0, 1)):
            W.mb.rect_s(sv, 0.0, OFF, bo, tp, sg, m_of(W, sv, bo + 0.1))
        W.mb.rect_z(a0, b0, 0.0, OFF, tp, 1, m_of(W, a0, tp - 0.1))
    for (a, b, za, zb) in H:
        if (a, b, za, zb) in W.noreveal:
            continue
        mm = m_of(W, (a + b) / 2, (za + zb) / 2)
        W.mb.rect_s(a, G_W, OFF, za, zb, 1, mm)
        W.mb.rect_s(b, G_W, OFF, za, zb, -1, mm)
        bd = W.band((a + b) / 2)
        if bd is None or za > bd[0] + 0.02:     # no sill face where the opening starts on a deck (REVIEW defect 9)
            W.mb.rect_z(a, b, G_W, OFF, za, 1, mm)
        W.mb.rect_z(a, b, G_W, OFF, zb, -1, mm)


# ------------------------------------------------------------------ panes (knifed into the massing at the end)
PANES = []


def pane(W, poly, m):
    """glass / door polygon in wall coords (s, z) on the massing wall plane (w = 0); knife_panes() cuts it into the
    massing face so no pane lies over a solid wall (REVIEW defect 1)"""
    PANES.append((W, [tuple(p) for p in poly], m))


def pane_rect(W, a, b, za, zh, m):
    pane(W, [(a, za), (b, za), (b, zh), (a, zh)], m)


# ------------------------------------------------------------------ openings
def sash(W, a, b, za, zh, rail=True):
    """white sash frame (+ meeting rail) in the opening, detail"""
    fw, w1, d = 0.06, G_W + 0.03, W.db
    d.rect_w(a, b, za, za + fw, w1, 1, WHITE)
    d.rect_w(a, b, zh - fw, zh, w1, 1, WHITE)
    d.rect_w(a, a + fw, za + fw, zh - fw, w1, 1, WHITE)
    d.rect_w(b - fw, b, za + fw, zh - fw, w1, 1, WHITE)
    if rail:
        zm = (za + zh) / 2 + 0.08
        d.rect_w(a + fw, b - fw, zm - 0.035, zm + 0.035, w1 + 0.01, 1, WHITE)


def surround(W, a, b, za, zh, lintel=0.28):
    """cream stone surround: jambs, lintel, sill (Street View: one frame round each pair)"""
    m = W.mb
    m.box(a - 0.16, a, OFF, OFF + 0.06, za, zh, STONE, "FLR")
    m.box(b, b + 0.16, OFF, OFF + 0.06, za, zh, STONE, "FLR")
    if lintel:
        m.box(a - 0.16, b + 0.16, OFF, OFF + 0.08, zh, zh + lintel, STONE, "FTDLR")
    m.box(a - 0.22, b + 0.22, OFF, OFF + 0.10, za - 0.12, za, STONE, "FTDLR")


def pair(W, sc, row, frame=True, sur=True):
    za, zh = row
    a, b = sc - HW, sc + HW
    W.holes.append((a, b, za, zh))
    pane_rect(W, a, b, za, zh, GLASS)
    W.mb.box(sc - 0.15, sc + 0.15, G_W, OFF, za, zh, STONE, "FLR")         # stone mullion between the sashes
    if frame:
        sash(W, a, sc - 0.15, za, zh)
        sash(W, sc + 0.15, b, za, zh)
    if sur:
        surround(W, a, b, za, zh)
    else:                                   # plain double-hung in the brick, plain stone sill (REVIEW defect 4)
        W.mb.box(a - 0.06, b + 0.06, OFF, OFF + 0.06, za - 0.10, za, STONE, "FTDLR")


def single(W, sc, row, width=1.0, frame=True, sur=True):
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    pane_rect(W, a, b, za, zh, GLASS)
    if frame:
        sash(W, a, b, za, zh)
    if sur:
        surround(W, a, b, za, zh)
    else:
        W.mb.box(a - 0.05, b + 0.05, OFF, OFF + 0.05, za - 0.08, za, STONE, "FTDLR")


def slot(W, sc, row):
    za, zh = row
    a, b = sc - 0.25, sc + 0.25
    W.holes.append((a, b, za, zh))
    pane_rect(W, a, b, za, zh, GLASS)
    W.mb.box(a - 0.06, b + 0.06, OFF, OFF + 0.06, za - 0.10, za, STONE, "FTDLR")


def arch_ring(W, sc, zs, ri, ro, w0, w1, m, n=8, back=True):
    d = W.mb
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        P = [(sc + ri * math.cos(a0), zs + ri * math.sin(a0)), (sc + ro * math.cos(a0), zs + ro * math.sin(a0)),
             (sc + ro * math.cos(a1), zs + ro * math.sin(a1)), (sc + ri * math.cos(a1), zs + ri * math.sin(a1))]
        d.face([(P[0][0], w1, P[0][1]), (P[1][0], w1, P[1][1]), (P[2][0], w1, P[2][1]), (P[3][0], w1, P[3][1])],
               (0, 1, 0), m)
        am = (a0 + a1) / 2
        d.face([(P[0][0], w0, P[0][1]), (P[3][0], w0, P[3][1]), (P[3][0], w1, P[3][1]), (P[0][0], w1, P[0][1])],
               (-math.cos(am), 0, -math.sin(am)), m)
        if back:
            d.face([(P[1][0], w0, P[1][1]), (P[2][0], w0, P[2][1]), (P[2][0], w1, P[2][1]), (P[1][0], w1, P[1][1])],
                   (math.cos(am), 0, math.sin(am)), m)


def arch_spandrels(W, sc, hw, zs, w, m, n=8):
    d = W.mb
    for sg in (-1, 1):
        pts = [(sc + sg * hw, zs + hw)]
        for i in range(n + 1):
            a = math.pi / 2 * i / n
            pts.append((sc + sg * hw * math.cos(a), zs + hw * math.sin(a)))
        d.face([(p[0], w, p[1]) for p in pts], (0, 1, 0), m)
        for i in range(n):
            a0, a1 = math.pi / 2 * i / n, math.pi / 2 * (i + 1) / n
            p0 = (sc + sg * hw * math.cos(a0), zs + hw * math.sin(a0))
            p1 = (sc + sg * hw * math.cos(a1), zs + hw * math.sin(a1))
            am = (a0 + a1) / 2
            d.face([(p0[0], G_W, p0[1]), (p1[0], G_W, p1[1]), (p1[0], w, p1[1]), (p0[0], w, p0[1])],
                   (-sg * math.cos(am), 0, -math.sin(am)), m)


def arch_pair(W, sc, za, zs):
    """7th-floor round-arched pair (NE centre): rectangle to the springing, semicircular head, stone archivolt"""
    a, b = sc - HW, sc + HW
    W.holes.append((a, b, za, zs + HW))
    pane(W, [(a, za), (b, za)] + [(sc + HW * math.cos(math.pi * i / 8), zs + HW * math.sin(math.pi * i / 8))
                                  for i in range(9)], GLASS)        # arched pane (rect + semicircle)
    arch_spandrels(W, sc, HW, zs, OFF, BRICK)
    arch_ring(W, sc, zs, HW, HW + 0.18, OFF - 0.01, OFF + 0.07, STONE, n=8)
    W.mb.box(sc - 0.15, sc + 0.15, G_W, OFF, za, zs, STONE, "FLR")
    W.mb.box(a, b, G_W, OFF, zs - 0.06, zs + 0.06, STONE, "FTD")              # transom under the fanlight
    sash(W, a, sc - 0.15, za, zs - 0.06)
    sash(W, sc + 0.15, b, za, zs - 0.06)
    W.mb.box(sc - 0.16, sc + 0.16, OFF, OFF + 0.12, zs + HW - 0.05, zs + HW + 0.30, STONE, "FTLR")   # keystone
    W.mb.box(a - 0.22, b + 0.22, OFF, OFF + 0.10, za - 0.12, za, STONE, "FTDLR")


def oculus(W, sc, zc, r=0.40, n=12):
    """round stone-ringed oculus between the arches: a square hole in the skin filled back to the circle, a round reveal,
    and the round pane knifed into the massing (REVIEW defect 1: the old disc lay 5 mm over the skin)"""
    h = (sc - r, sc + r, zc - r, zc + r)
    W.holes.append(h)
    W.noreveal.add(h)
    C = [(sc + r * math.cos(2 * math.pi * i / n), zc + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    pane(W, C, GLASS)
    m = W.mb
    for i in range(n):
        p0, p1 = C[i], C[(i + 1) % n]
        am = 2 * math.pi * (i + 0.5) / n
        cx, cz = sc + r * math.copysign(1, math.cos(am)), zc + r * math.copysign(1, math.sin(am))
        m.face([(cx, OFF, cz), (p0[0], OFF, p0[1]), (p1[0], OFF, p1[1])], (0, 1, 0), BRICK)      # corner fill
        m.face([(p0[0], 0.0, p0[1]), (p1[0], 0.0, p1[1]), (p1[0], OFF, p1[1]), (p0[0], OFF, p0[1])],
               (-math.cos(am), 0, -math.sin(am)), BRICK)                                        # round reveal
    d = W.db
    ro = r + 0.14
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d.face([(sc + r * math.cos(a0), OFF + 0.05, zc + r * math.sin(a0)),
                (sc + ro * math.cos(a0), OFF + 0.05, zc + ro * math.sin(a0)),
                (sc + ro * math.cos(a1), OFF + 0.05, zc + ro * math.sin(a1)),
                (sc + r * math.cos(a1), OFF + 0.05, zc + r * math.sin(a1))], (0, 1, 0), STONE)


def gf_window(W, a, b, za, zh, glass=GLASS, mullions=1, keystone=True, arch=BRICK):
    """tall main-floor window under a flat brick arch with a stone keystone (Street View NW)"""
    W.holes.append((a, b, za, zh))
    pane_rect(W, a, b, za, zh, glass)
    for k in range(1, mullions + 1):
        x = a + (b - a) * k / (mullions + 1)
        W.db.rect_w(x - 0.05, x + 0.05, za, zh, G_W + 0.03, 1, BRONZE)
    W.db.rect_w(a, b, zh - 0.75, zh - 0.67, G_W + 0.03, 1, BRONZE)           # transom bar
    if arch:                                # flat arch (soldier course); stone on the limestone SE projection (defect 6)
        W.mb.box(a - 0.25, b + 0.25, OFF, OFF + 0.03, zh, zh + 0.42, arch, "FTDLR")
    if keystone:
        W.mb.box((a + b) / 2 - 0.18, (a + b) / 2 + 0.18, OFF, OFF + 0.08, zh - 0.05, zh + 0.50, STONE, "FTDLR")
    W.mb.box(a - 0.12, b + 0.12, OFF, OFF + 0.10, za - 0.14, za, STONE, "FTDLR")


def door(W, sc, width, zs, height, transom=0.9, glass=GLASS_SHOP):
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    pane_rect(W, a, b, zs, zt, glass)
    fw, w1, d = 0.08, G_W + 0.04, W.db
    for x0, x1 in ((a, a + fw), (b - fw, b)) + (((sc - 0.04, sc + 0.04),) if width > 1.3 else ()):
        d.rect_w(x0, x1, zs, zt - transom, w1, 1, BRONZE)
    d.rect_w(a, b, zt - transom - 0.08, zt - transom, w1, 1, BRONZE)
    d.rect_w(a, b, zt - fw, zt, w1, 1, BRONZE)
    d.rect_w(a, b, zs, zs + 0.25, w1, 1, BRONZE)                          # kick plates
    for x in ((a + sc) / 2, (sc + b) / 2) if width > 1.3 else (sc,):    # pulls
        d.box(x - 0.02, x + 0.02, w1, w1 + 0.06, zs + 0.9, zs + 1.6, BRONZE, "FLR")


def storefront(W, a, b, z0, z1, n, glass=GLASS_SHOP):
    W.holes.append((a, b, z0, z1))
    pane_rect(W, a, b, z0, z1, glass)
    d, w1 = W.db, G_W + 0.04
    for k in range(n + 1):
        x = a + (b - a) * k / n
        d.rect_w(x - 0.05, x + 0.05, z0, z1, w1, 1, BRONZE)
    d.rect_w(a, b, z1 - 0.85, z1 - 0.77, w1, 1, BRONZE)
    d.rect_w(a, b, z0, z0 + 0.12, w1, 1, BRONZE)


def grille(W, a, b, z0, z1, nx=6, nz=3):
    """dark grille transom window of the NE wing (Street View: dark latticed panels above the canopy)"""
    W.holes.append((a, b, z0, z1))
    pane_rect(W, a, b, z0, z1, GLASS)
    d, w1 = W.db, G_W + 0.04
    for k in range(nx + 1):
        x = a + (b - a) * k / nx
        d.rect_w(x - 0.035, x + 0.035, z0, z1, w1, 1, BRONZE)
    for k in range(nz + 1):
        z = z0 + (z1 - z0) * k / nz
        d.rect_w(a, b, z - 0.035, z + 0.035, w1, 1, BRONZE)


def belt(W, z0, z1, proj, m=STONE, gaps=(), sides="FTD", w0=None, wrap=True):
    """horizontal band proud of the skin over every exposed run that spans z0..z1 (broken at gaps)"""
    w0 = OFF - 0.01 if w0 is None else w0
    runs = []
    for a, b, bo, tp in W.segs:
        if bo <= z0 + 1e-3 and tp >= z1 - 1e-3:
            if runs and abs(runs[-1][1] - a) < 1e-6:
                runs[-1][1] = b
            else:
                runs.append([a, b])
    for a, b in runs:
        if wrap:                        # mitred round the corner (the neighbour face carries the same band)
            a = a - W.ext0 * (proj + OFF) / OFF if abs(a) < 1e-6 else a
            b = b + W.ext1 * (proj + OFF) / OFF if abs(b - W.L) < 1e-6 else b
        else:                           # stops square at the skin corner with closed ends
            a = a - W.ext0 if abs(a) < 1e-6 else a
            b = b + W.ext1 if abs(b - W.L) < 1e-6 else b
        pieces = [(a, b)]
        for g0, g1 in gaps:
            nxt = []
            for p0, p1 in pieces:
                if g1 <= p0 or g0 >= p1:
                    nxt.append((p0, p1))
                    continue
                if g0 > p0:
                    nxt.append((p0, g0))
                if g1 < p1:
                    nxt.append((g1, p1))
            pieces = nxt
        for p0, p1 in pieces:
            W.mb.box(p0, p1, w0, OFF + proj, z0, z1, m, sides + ("L" if (p0 > a + 1e-6 or not wrap) else "") +
                     ("R" if (p1 < b - 1e-6 or not wrap) else ""))


def columns(W, spacing, margin=1.0):
    n = max(1, int((W.L - 2 * margin) / spacing) + 1)
    s0 = (W.L - (n - 1) * spacing) / 2
    return [s0 + i * spacing for i in range(n)]


# ------------------------------------------------------------------ the hotel slab
def slab_face(W):
    f = W.face
    if f == "COURT":
        # light-court walls (inside the old C plan): plain single windows, no stone surrounds
        for c in columns(W, 2.70, 0.9):
            for row in ROWS:
                if W.fits(c - 0.5, c + 0.5, *row):
                    single(W, c, row, 1.0, frame=True, sur=False)
            if W.fits(c - 0.5, c + 0.5, 2.0, 4.4, below=0.3) and W.ground(c) < 6.0:   # light-well bottom
                single(W, c, (W.ground(c) + 1.2, W.ground(c) + 3.0), 1.0, frame=False, sur=False)
        return
    if f == "RET":
        belt(W, *BELT_GF, 0.25)
        belt(W, *BELT_8, 0.18)
        belt(W, *BELT_10, 0.12)
        belt(W, *BED, 0.25)
        belt(W, *COR, 0.55, sides="FTDLR")
        return
    if f in ("NE", "SW"):
        key = "v"
        pairs, singles, slots = NE_PAIRS, NE_SINGLES, (NE_SLOTS if f == "NE" else [])
    else:
        key = "u"
        pairs, singles, slots = NW_PAIRS, [], NW_SLOTS
    S = (lambda q: W.s_at(v=q)) if key == "v" else (lambda q: W.s_at(u=q))
    gaps = []
    # ---- main floor
    if f == "NW":
        for q in PORTICO_DOORS:                 # three double doors behind the portico (deck 7.15)
            c = S(q)
            if 0.5 < c < W.L - 0.5:
                door(W, c, 2.0, Z_MAIN, 3.75, transom=0.95, glass=GLASS)
                W.mb.box(c - 1.25, c - 1.0, OFF, OFF + 0.08, Z_MAIN, Z_MAIN + 4.0, STONE, "FLR")
                W.mb.box(c + 1.0, c + 1.25, OFF, OFF + 0.08, Z_MAIN, Z_MAIN + 4.0, STONE, "FLR")
                W.mb.box(c - 1.25, c + 1.25, OFF, OFF + 0.10, Z_MAIN + 3.75, Z_MAIN + 4.10, STONE, "FTDLR")
        for q in PORTICO_COLS[::3]:             # wall responds behind the end columns
            c = S(q)
            W.mb.box(c - 0.40, c + 0.40, OFF - 0.01, OFF + 0.15, Z_MAIN, 11.45, STONE, "FLR")
    for q in pairs + singles:
        c = S(q)
        hw = HW if q in pairs else 0.5
        if f == "NW" and PORTICO_COLS[0] - 0.5 < q < PORTICO_COLS[-1] + 0.5:
            continue
        if W.fits(c - hw - 0.2, c + hw + 0.2, *ROW_GF, below=0.3, above=0.55):
            gf_window(W, c - hw - 0.05, c + hw + 0.05, *ROW_GF)
    # ---- floors 2-10
    for k, (row, srow) in enumerate(zip(ROWS, SLOT_ROWS)):
        for q in pairs:
            c = S(q)
            if f == "NE" and k == 5 and q in NE_ARCH:
                if W.fits(c - HW - 0.2, c + HW + 0.2, FLOORS[5] + 0.62, FLOORS[5] + 2.0 + 2 * HW, above=0.0):
                    arch_pair(W, c, FLOORS[5] + 0.62, FLOORS[5] + 1.97)
                continue
            if W.fits(c - HW - 0.2, c + HW + 0.2, *row, above=0.30):
                pair(W, c, row, sur=not (k == 0 and f in ("NW", "SE")))   # 2nd floor NW / SE: no surround
        for q in singles:
            c = S(q)
            if W.fits(c - 0.7, c + 0.7, *row, above=0.30):
                single(W, c, row, 1.0)
        for q in slots:
            c = S(q)
            if f == "NE" and k == 5:
                continue                        # oculi there instead
            if W.fits(c - 0.3, c + 0.3, *srow):
                slot(W, c, srow)
    if f == "NE":
        for q in NE_OCULI:
            c = S(q)
            if 0.6 < c < W.L - 0.6:
                oculus(W, c, FLOORS[5] + 2.75)
        # stone balcony on brackets at the 6th-floor sills across the three arched bays
        a, b = S(NE_ARCH[0]) - HW - 0.9, S(NE_ARCH[-1]) + HW + 0.9
        a, b = min(a, b), max(a, b)
        zb = FLOORS[4] + 0.62
        if W.fits(a, b, zb - 0.5, zb, below=0.0, above=0.0):
            W.mb.box(a, b, OFF - 0.01, OFF + 0.75, zb - 0.22, zb, STONE, "FTDLR")
            x = a + 0.4
            while x < b - 0.3:                  # console brackets
                W.mb.box(x - 0.09, x + 0.09, OFF - 0.01, OFF + 0.55, zb - 0.70, zb - 0.22, STONE, "FDLR")
                x += 1.6
            d = W.db                            # balustrade: rail + balusters
            d.box(a, b, OFF + 0.55, OFF + 0.72, zb + 0.82, zb + 0.95, STONE, "FTBDLR")
            d.box(a, a + 0.15, OFF + 0.12, OFF + 0.72, zb, zb + 0.95, STONE, "FTBLR")
            d.box(b - 0.15, b, OFF + 0.12, OFF + 0.72, zb, zb + 0.95, STONE, "FTBLR")
            x = a + 0.25
            while x < b - 0.2:
                d.box(x - 0.05, x + 0.05, OFF + 0.58, OFF + 0.68, zb, zb + 0.82, STONE, "FBLR")
                x += 0.30
    # ---- bands, cornice
    if f in ("NW", "SE"):                       # Street View Fifth Ave: string course above the 2nd floor row
        belt(W, *BELT_2, 0.22, wrap=False)
        belt(W, *BELT_PT, 0.10, wrap=False)
    else:
        belt(W, *BELT_GF, 0.25, gaps=gaps, wrap=False)
    belt(W, *BELT_8, 0.18)
    belt(W, *BELT_10, 0.12)
    belt(W, *BED, 0.25)
    belt(W, *COR, 0.55, sides="FTDLR")
    belt(W, Z_PARAPET - 0.12, Z_PARAPET + 0.04, 0.08)        # parapet coping
    sv = 0.45                                                   # cornice blocks (modillions) every 0.9 m
    while sv < W.L - 0.3:
        if W.fits(sv - 0.1, sv + 0.1, COR[0] - 0.6, COR[0] - 0.3, below=0.0, above=-1.0):
            W.db.box(sv - 0.09, sv + 0.09, OFF, OFF + 0.48, COR[0] - 0.38, COR[0], STONE, "FDLR")
        sv += 0.9


# ------------------------------------------------------------------ low blocks, NE wing, terraces, projections
def low_face(W):
    """one-storey brick blocks (main floor 7.15): tall windows, stone water table and coping"""
    zt = W.vol["top"]
    if W.vol["name"] == "LowSW" and W.side == "SW":
        # Wikipedia: a west entrance faces the Schenley Quadrangle / Litchfield Towers; the lidar shows quad grade
        # 8.9 against this face. Assumed: a glazed double door near its north end (NOTES.md "Uncertainties").
        # Export pass (REVIEW defect 5): moved from v -0.5 to v 1.2, clear of the slot behind M_ServiceCourtSW
        # (which ends at v -0.6), so the whole door faces the open quad path.
        c = W.s_at(v=1.2)
        zg = W.ground(c) + 0.02
        if W.fits(c - 1.2, c + 1.2, zg, zg + 3.0, below=0.0, above=0.3):
            door(W, c, 2.0, zg, 3.0, transom=0.7)
            W.mb.box(c - 1.2, c + 1.2, OFF, OFF + 0.12, zg + 3.0, zg + 3.4, STONE, "FTDLR")
            W.ent = (c, zg)
        else:
            print("WARN west door does not fit", round(c, 2), round(W.L, 2))
    for c in columns(W, 3.6, 1.6):
        if hasattr(W, "ent") and abs(c - W.ent[0]) < 2.6:
            continue
        # REVIEW defect 3: on the quad side the grade (8.9-9.1) is above ROW_GF's sill, so set the sill from the
        # local grade (+0.9) and keep the head under the coping band; not seen in imagery (NOTES "Uncertainties").
        zg = W.ground(c)
        row = ROW_GF
        if zg > ROW_GF[0] - 0.3:
            za = max(ROW_GF[0], zg + 0.9)
            row = (za, min(max(ROW_GF[1], za + 2.5), zt - 0.95))
        if row[1] - row[0] >= 1.8 and W.fits(c - 0.8, c + 0.8, *row, above=0.30):
            gf_window(W, c - 0.8, c + 0.8, *row, keystone=False)
        elif W.side == "SW":
            print("LOWSW-SKIP", W.name, round(c, 2), round(zg, 2), [round(x, 2) for x in row], W.band(c))
        zg = W.ground(c)
        if zg < Z_MAIN - 2.2 and W.fits(c - 0.6, c + 0.6, zg + 0.6, Z_MAIN - 0.6, below=0.25, above=0.2):
            single(W, c, (max(zg + 0.6, 4.2), Z_MAIN - 0.6), 1.2, frame=False, sur=False)   # basement lights
    belt(W, zt - 0.45, zt - 0.20, 0.18)


def wing_face(W):
    """NE wing = the old Bigelow porch, enclosed as the Lower Lounge"""
    zt = W.vol["top"]
    if W.side == "NE":
        for k, q in enumerate(WING_BAYS):
            c = W.s_at(v=q)
            a, b = c - 2.05, c + 2.05
            if k == 2:                          # centre bay: doors behind the steps
                W.holes.append((a, b, 6.50, 9.70))
                pane_rect(W, a, b, 6.50, 9.70, GLASS_SHOP)
                dd = W.db
                for x in (a, c - 1.95, c, c + 1.95, b):
                    dd.rect_w(x - 0.05, x + 0.05, 6.50, 9.70, G_W + 0.04, 1, BRONZE)
                dd.rect_w(a, b, 8.85, 8.95, G_W + 0.04, 1, BRONZE)
                for x in (c - 1.0, c + 1.0):
                    dd.box(x - 0.02, x + 0.02, G_W + 0.04, G_W + 0.10, 7.4, 8.1, BRONZE, "FLR")
            elif W.fits(a, b, 6.52, 9.70, below=0.0, above=0.1):
                storefront(W, a, b, 6.52, 9.70, 3)
            if W.fits(a + 0.2, b - 0.2, 10.35, 12.30, above=0.25):
                grille(W, a + 0.2, b - 0.2, 10.35, 12.30)
        # brick piers stand proud between the bays
        for k in range(6):
            q = -7.45 + 5.26 * k
            c = W.s_at(v=q)
            a, b = max(c - 0.5, -W.ext0), min(c + 0.5, W.L + W.ext1)
            W.mb.box(a, b, OFF - 0.01, OFF + 0.12, 6.50, 12.60, BRICK, "FLR")
    else:
        for c in columns(W, 3.4, 1.4):
            if W.fits(c - 0.8, c + 0.8, 7.0, 12.2, above=0.3):
                gf_window(W, c - 0.8, c + 0.8, 7.0, 12.2, glass=GLASS_SHOP, keystone=False)
    belt(W, 12.60, 12.90, 0.10)                 # architrave
    belt(W, zt - 0.30, zt, 0.32, sides="FTDLR")  # cornice of the entablature


def terr_face(W):
    """flat 10.3 blocks either side of the wing: one storey, glazed bays between brick piers, stone entablature"""
    zt = W.vol["top"]
    for c in columns(W, 3.3, 1.3):
        if W.fits(c - 1.1, c + 1.1, 6.7, 9.3, above=0.25):
            gf_window(W, c - 1.1, c + 1.1, 6.7, 9.3, glass=GLASS_SHOP, keystone=False)
    belt(W, 9.60, 9.80, 0.10)
    belt(W, zt - 0.25, zt, 0.25, sides="FTDLR")


def porchse_face(W):
    """SE (Forbes) projection: the 1980-83 basement-level Forbes entrance below, main-floor windows above"""
    zt = W.vol["top"]
    if W.side == "SE":
        c = W.s_at(u=12.95)
        zg = W.ground(c) + 0.03
        a, b = c - 4.6, c + 4.6
        if W.fits(a, b, zg, zg + 3.6, below=0.0, above=0.3):
            W.holes.append((a, b, zg, zg + 3.6))
            pane_rect(W, a, b, zg, zg + 3.6, GLASS_SHOP)
            dd = W.db
            for k in range(7):
                x = a + (b - a) * k / 6
                dd.rect_w(x - 0.05, x + 0.05, zg, zg + 3.6, G_W + 0.04, 1, BRONZE)
            dd.rect_w(a, b, zg + 2.65, zg + 2.75, G_W + 0.04, 1, BRONZE)
            W.mb.box(a - 0.3, b + 0.3, OFF, OFF + 1.6, zg + 3.6, zg + 3.85, STONE, "FTDLR")   # canopy slab
            W.ent = (c, zg)
        for c in columns(W, 3.3, 1.2):
            if not (hasattr(W, "ent") and abs(c - W.ent[0]) < 5.2):
                zg = W.ground(c)
                if W.fits(c - 0.7, c + 0.7, zg + 0.9, Z_MAIN - 0.5, above=0.2):
                    single(W, c, (zg + 0.9, Z_MAIN - 0.5), 1.4, frame=False, sur=False)
            if W.fits(c - 0.9, c + 0.9, *ROW_GF, above=0.30):
                gf_window(W, c - 0.9, c + 0.9, *ROW_GF, arch=STONE)
    else:
        for c in columns(W, 3.3, 1.2):
            if W.fits(c - 0.9, c + 0.9, *ROW_GF, above=0.30):
                gf_window(W, c - 0.9, c + 0.9, *ROW_GF, arch=STONE)
    belt(W, Z_MAIN - 0.2, Z_MAIN + 0.1, 0.08)
    belt(W, zt - 0.45, zt - 0.10, 0.30, sides="FTDLR")


def entab_face(W):
    """portico entablature (massing M_PorchNW 11.45-13.35): architrave fascia, frieze, cornice"""
    if W.side == "SE":
        return
    m = W.mb
    a, b = -W.ext0 * 3, W.L + W.ext1 * 3
    m.box(a, b, -0.01, 0.06, 11.45, 11.95, STONE, "FTDLR")
    m.box(a - 0.1, b + 0.1, -0.01, 0.10, 12.55, 12.75, STONE, "FTDLR")
    m.box(a - 0.3, b + 0.3, -0.01, 0.32, 12.95, 13.30, STONE, "FTDLR")


def service_face(W):
    """M_ServiceCourtSW (lidar-only block against Bruce Hall, REVIEW defect 7): a steel service door on the quad (NW)
    side and steel louvres high on the NW and SW faces; coping as before. Assumed, not seen (NOTES "Uncertainties")."""
    if W.side == "NW":
        c = W.L / 2 - 1.5
        zg = W.ground(c) + 0.02
        if W.fits(c - 0.8, c + 0.8, zg, zg + 2.4, below=0.0, above=0.3):
            W.holes.append((c - 0.6, c + 0.6, zg, zg + 2.4))
            pane_rect(W, c - 0.6, c + 0.6, zg, zg + 2.4, METAL)
            W.db.box(c - 0.5, c + 0.5, 0.0, 0.07, zg + 1.0, zg + 1.06, BRONZE, "FTD")         # push bar
            W.mb.box(c - 0.75, c + 0.75, OFF, OFF + 0.08, zg + 2.4, zg + 2.6, STONE, "FTDLR")
    if W.side in ("NW", "SW"):
        c = W.L / 2 + (2.0 if W.side == "NW" else 0.0)
        zt = W.vol["top"]
        if W.fits(c - 1.0, c + 1.0, zt - 2.4, zt - 1.0, above=0.2):
            W.holes.append((c - 0.9, c + 0.9, zt - 2.4, zt - 1.0))
            pane_rect(W, c - 0.9, c + 0.9, zt - 2.4, zt - 1.0, METAL)
            z = zt - 2.32
            while z < zt - 1.05:                                                              # louvre blades
                W.db.box(c - 0.9, c + 0.9, 0.0, 0.08, z, z + 0.05, METAL, "FTD")
                z += 0.14


DISPATCH = {"slab": slab_face, "low": low_face, "wing": wing_face, "terr": terr_face, "porchse": porchse_face}
for W in WALLS:
    kind = W.vol["kind"]
    if kind in DISPATCH:
        DISPATCH[kind](W)
        build_skin(W)
    elif kind == "terrse":
        build_skin(W)
        belt(W, W.vol["top"] - 0.30, W.vol["top"], 0.12, sides="FTDLR")
    elif kind in ("parapet", "plain"):
        if W.vol["name"] == "ServiceCourtSW":
            service_face(W)
        build_skin(W)
        belt(W, W.vol["top"] - 0.12, W.vol["top"] + 0.04, 0.05)
    elif kind == "ph":
        belt(W, W.vol["top"] - 0.15, W.vol["top"] + 0.03, 0.06, m=STONE, w0=-0.01)
    elif kind == "entab":
        entab_face(W)

# ------------------------------------------------------------------ objects per wall
for W in WALLS:
    cname = "FACADE_" + W.side if W.face != "COURT" else "FACADE_COURT"
    put(W.mb, f"F_{W.name}", cname, W.M)
    put(W.db, f"F_{W.name}_d", "FACADE_DETAIL", W.M, collide=False)


# ================================================================== portico, porch, steps (frame-L boxes)
TU = Vector((_c, _s, 0))
TV = Vector((-_s, _c, 0))
ZV = Vector((0, 0, 1))


def LB(mb, u0, u1, v0, v1, z0, z1, m, sides="UuVvTD"):
    """box in frame L straight into world coordinates (u = NE, v = NW)"""
    def P(u, v, z):
        return Vector((*Lxy(u, v), z))
    if "U" in sides: mb.face_xyz([P(u1, v0, z0), P(u1, v1, z0), P(u1, v1, z1), P(u1, v0, z1)], TU, m)
    if "u" in sides: mb.face_xyz([P(u0, v0, z0), P(u0, v1, z0), P(u0, v1, z1), P(u0, v0, z1)], -TU, m)
    if "V" in sides: mb.face_xyz([P(u0, v1, z0), P(u1, v1, z0), P(u1, v1, z1), P(u0, v1, z1)], TV, m)
    if "v" in sides: mb.face_xyz([P(u0, v0, z0), P(u1, v0, z0), P(u1, v0, z1), P(u0, v0, z1)], -TV, m)
    if "T" in sides: mb.face_xyz([P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)], ZV, m)
    if "D" in sides: mb.face_xyz([P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0)], -ZV, m)


def cyl(mb, u, v, r0, r1, z0, z1, m, n=12):
    c = Vector((*Lxy(u, v), 0))
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d0, d1 = Vector((math.cos(a0), math.sin(a0), 0)), Vector((math.cos(a1), math.sin(a1), 0))
        P = [c + d0 * r0 + ZV * z0, c + d1 * r0 + ZV * z0, c + d1 * r1 + ZV * z1, c + d0 * r1 + ZV * z1]
        mb.face_xyz(P, (d0 + d1).normalized(), m)


def rod(mb, p0, p1, r, m):
    """thin square rod between two world points"""
    a = (p1 - p0).normalized()
    u = a.cross(Vector((0, 0, 1)))
    if u.length < 1e-6:
        u = Vector((1, 0, 0))
    u.normalize()
    v = a.cross(u).normalized()
    for d1, d2 in ((u, v), (v, -u), (-u, -v), (-v, u)):
        q0, q1 = d1 * r + d2 * r, d1 * r - d2 * r
        mb.face_xyz([p0 + q0, p0 + q1, p1 + q1, p1 + q0], d1, m)


def Lgz(u, v):
    return gz(*Lxy(u, v))


# ---- NW portico (Gallagher Plaza / Fifth Ave): four stone columns, steps across the front
pm = MB()
for u in PORTICO_COLS:
    LB(pm, u - 0.50, u + 0.50, COL_V - 0.50, COL_V + 0.50, Z_MAIN - 0.05, Z_MAIN + 0.35, STONE)   # plinth
    cyl(pm, u, COL_V, COL_R + 0.06, COL_R + 0.06, Z_MAIN + 0.35, Z_MAIN + 0.55, STONE)          # base torus
    cyl(pm, u, COL_V, COL_R, COL_R * 0.86, Z_MAIN + 0.55, 10.95, STONE)                         # shaft (entasis)
    cyl(pm, u, COL_V, COL_R * 0.86 + 0.07, COL_R + 0.12, 10.95, 11.20, STONE)                   # echinus
    LB(pm, u - 0.52, u + 0.52, COL_V - 0.52, COL_V + 0.52, 11.20, 11.45, STONE, "UuVvD")       # abacus
# four risers from the plaza (6.55) to the deck (7.15), 0.35 m treads, across the full portico front
for i in range(3):                              # step tops 7.00 / 6.85 / 6.70, then the plaza
    v0 = 36.90 + 0.35 * i
    LB(pm, 3.10, 19.30, v0, v0 + 0.35, 6.00, Z_MAIN - 0.15 * (i + 1), STONE, "uUVvT")
put(pm, "P_PorticoNW", "PORCH_NW")
# cheek blocks at the ends of the steps
cm = MB()
for u0, u1 in ((2.60, 3.10), (19.30, 19.80)):
    LB(cm, u0, u1, S_NW + 0.10, 37.95, 6.30, Z_MAIN + 0.45, STONE)
put(cm, "P_PorticoCheeks", "PORCH_NW")
# handrails at the step ends and centre (detail)
hr = MB()
for u in (8.20, 14.20):                         # two handrails down the steps, by the inner columns (Street View;
    # REVIEW defect 8: off the side-door axes 6.13 / 16.27 so a straight walk to every door climbs the steps)
    rod(hr, Vector((*Lxy(u, 36.95), Z_MAIN + 0.90)), Vector((*Lxy(u, 37.95), 6.55 + 0.90)), 0.025, BRONZE)
    for q in (36.95, 37.95):
        zq = Z_MAIN if q < 37 else 6.55
        rod(hr, Vector((*Lxy(u, q), zq)), Vector((*Lxy(u, q), zq + 0.92)), 0.025, BRONZE)
put(hr, "P_PorticoRails", "PORCH_DETAIL", collide=False)

# ---- NE porch (Bigelow plaza): posts under the canopy, steps at the centre, rails
nm = MB()
CAN_Z = lambda u: 10.25 + (9.30 - 10.25) * (u - 39.20) / 4.50 - 0.35   # canopy soffit
for k in range(6):                              # posts on the wing's pier lines (v -7.45 + 5.26 k, clamped to the
    v = min(max(-7.45 + 5.26 * k, -5.95), 17.40)  # canopy): two flank the centre door, none on the steps' axis
    LB(nm, 43.35, 43.55, v - 0.10, v + 0.10, 6.50, CAN_Z(43.45), BRONZE, "UuVv")
STEP_V = (2.30, 9.10)
for i in range(6):                              # six 0.15 m risers from the plaza (5.6) to the deck (6.50)
    u0 = 43.70 + 0.33 * i
    LB(nm, u0, u0 + 0.33, *STEP_V, 4.90, 6.50 - 0.15 * (i + 1), STONE, "UVvT")
put(nm, "P_PorchNE", "PORCH_NE")
nr = MB()
for (va, vb) in ((-6.20, STEP_V[0]), (STEP_V[1], 17.60)):          # rail along the deck edge either side
    LB(nr, 43.62, 43.68, va, vb, 7.40, 7.48, BRONZE, "UuVvTD")
    q = va + 0.05
    while q < vb:
        LB(nr, 43.62, 43.68, q, q + 0.04, 6.50, 7.40, BRONZE, "UuVv")
        q += 1.2
for q in (STEP_V[0] + 0.15, STEP_V[1] - 0.15):   # handrails at the step ends (centre rail dropped, REVIEW defect 8)
    rod(nr, Vector((*Lxy(43.70, q), 6.50 + 0.90)), Vector((*Lxy(45.68, q), 5.60 + 0.90)), 0.025, BRONZE)
    rod(nr, Vector((*Lxy(45.68, q), 5.60)), Vector((*Lxy(45.68, q), 5.60 + 0.92)), 0.025, BRONZE)
put(nr, "P_PorchNERails", "PORCH_DETAIL", collide=False)

# ---- SE raised terrace (6.7 over Forbes grade 3.2-4.8): stone balustrade along its open edges (detail)
tb = MB()
for (u0, u1, v0, v1) in ((-13.50, 3.00, -25.30, -25.10), (-13.50, -13.30, -25.30, S_SE)):
    LB(tb, u0, u1, v0, v1, 6.70, 6.85, STONE)
    LB(tb, u0, u1, v0, v1, 7.70, 7.82, STONE)
    if u1 - u0 > v1 - v0:
        q = u0 + 0.2
        while q < u1 - 0.1:
            LB(tb, q - 0.05, q + 0.05, v0 + 0.05, v1 - 0.05, 6.85, 7.70, STONE, "UuVv")
            q += 0.3
    else:
        q = v0 + 0.2
        while q < v1 - 0.1:
            LB(tb, u0 + 0.05, u1 - 0.05, q - 0.05, q + 0.05, 6.85, 7.70, STONE, "UuVv")
            q += 0.3
put(tb, "P_TerraceSERail", "PORCH_DETAIL", collide=False)

# ---- NE terraces (10.3): stone balustrade round their open edges on top (detail)
for nmv, (v0, v1) in (("S", (S_SE, -7.45)), ("N", (18.85, 31.30))):
    bb = MB()
    LB(bb, 29.25, 29.45, v0, v1, 10.30, 10.42, STONE)
    LB(bb, 29.25, 29.45, v0, v1, 11.25, 11.37, STONE)
    q = v0 + 0.2
    while q < v1 - 0.1:
        LB(bb, 29.30, 29.40, q - 0.05, q + 0.05, 10.42, 11.25, STONE, "UuVv")
        q += 0.35
    put(bb, f"P_Terrace{nmv}Rail", "PORCH_DETAIL", collide=False)

# ================================================================== roofs: hatches, vents, skylight ribs
rf = MB()
for (u, v) in ((2.0, -14.0), (18.0, -16.0), (19.0, 28.0), (-0.5, 24.0)):   # roof hatches / vents on the slab roof
    LB(rf, u - 0.6, u + 0.6, v - 0.6, v + 0.6, Z_SLAB - 0.02, Z_SLAB + 0.55, METAL, "UuVvT")
for (u, v) in ((-38.0, -6.0), (-12.0, -14.0), (-12.0, 26.0)):               # vents on the low roofs
    zr = MS["Z_LOW_SW"] if v < 21 else MS["Z_NSTRIP"]
    LB(rf, u - 0.4, u + 0.4, v - 0.4, v + 0.4, zr - 0.02, zr + 0.6, METAL, "UuVvT")
put(rf, "R_Units", "ROOFS")


def ribs(obj_name, step=1.0):
    sk = MCOLL.objects.get(obj_name)
    if sk is None:
        return
    rb = MB()
    me = sk.data
    # REVIEW defect 2: the hip facets are not planar, so a rib offset along the polygon's mean normal can lie in the
    # glass of one of its triangles. Every rib vertex is now put 0.07 m off the nearest glass triangle (BVH).
    me.calc_loop_triangles()
    gl = [t for t in me.loop_triangles
          if me.materials[me.polygons[t.polygon_index].material_index].name == "MAT_SkylightGlass"]
    WV = [sk.matrix_world @ v.co for v in me.vertices]
    bvh = BVHTree.FromPolygons(WV, [tuple(t.vertices) for t in gl])

    def lift(q, nrm):
        loc, nn, _, _ = bvh.find_nearest(q)
        if loc is None:
            return q + nrm * 0.07
        if nn.dot(nrm) < 0:
            nn = -nn
        return loc + nn * 0.07

    for p in me.polygons:
        if me.materials[p.material_index].name != "MAT_SkylightGlass" or p.normal.z > 0.99 or p.normal.z < 0.2:
            continue
        vs = [sk.matrix_world @ me.vertices[i].co for i in p.vertices]
        zmin, zmax = min(v.z for v in vs), max(v.z for v in vs)
        lo = [v for v in vs if abs(v.z - zmin) < 0.05]
        hi = [v for v in vs if abs(v.z - zmax) < 0.05]
        if len(lo) < 2 or zmax - zmin < 0.3:
            continue
        a, b = lo[0], lo[1]
        L_ = (b - a).length
        if L_ < 1.5:
            continue
        t = (b - a) / L_
        dl = min((h - a).dot(t) for h in hi)            # hip run at each end (pyramid faces narrow to the apex)
        dr = L_ - max((h - a).dot(t) for h in hi)
        nrm = p.normal.normalized()
        up = (nrm.cross(t)).normalized()
        if up.z < 0:
            up = -up
        rise = up * ((zmax - zmin) / max(up.z, 1e-3))
        k = step / 2
        while k < L_ - 0.2:
            f = 1.0
            if dl > 1e-3:
                f = min(f, k / dl)
            if dr > 1e-3:
                f = min(f, (L_ - k) / dr)
            q0 = a + t * k
            q1 = q0 + rise * f
            side = t * 0.04
            nseg = 4
            for j in range(nseg):
                r0, r1 = q0 + (q1 - q0) * (j / nseg), q0 + (q1 - q0) * ((j + 1) / nseg)
                rb.face_xyz([lift(r0 - side, nrm), lift(r0 + side, nrm), lift(r1 + side, nrm), lift(r1 - side, nrm)],
                            nrm, METAL)
            k += step
    put(rb, f"R_{obj_name[2:]}Ribs", "ROOF_DETAIL", collide=False)


ribs("M_CourtSkylight", 1.1)
ribs("M_AssemblySkylight", 1.2)


# ------------------------------------------------------------------ REVIEW defect 1: knife the panes into the massing
def _in_poly(p, poly):
    x, y = p
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _tri_area(a, b, c):
    return (b - a).cross(c - a).length / 2


def knife_panes():
    """Each pane is cut into the massing face it lies on (same plane and facing, every vertex strictly inside, no
    face vertex inside the pane): the face is re-tessellated around its holes and each hole becomes a face with the
    pane's material that shares the hole's vertices. The massing stays closed and its shape is unchanged (the proxies
    dissolve coplanar faces), and no glass lies over a solid wall."""
    bms, holes, loose = {}, {}, []
    for W, poly, m in PANES:
        on = "M_" + W.vol["name"]
        if on not in bms:
            bm = bmesh.new()
            bm.from_mesh(bpy.data.objects[on].data)
            bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.1), verts=bm.verts, edges=bm.edges,
                                     delimit={"MATERIAL"})
            bm.faces.ensure_lookup_table()
            bm.normal_update()
            bms[on] = bm
        hit = None
        for f in bms[on].faces:
            if f.normal.dot(W.n) < 0.999 or abs(W.n.dot(f.verts[0].co - W.p0)) > 0.02:
                continue
            f2 = [((v.co - W.p0).dot(W.t), v.co.z) for v in f.verts]
            if all(_in_poly(q, f2) for q in poly) and not any(_in_poly(q, poly) for q in f2):
                hit = f
                break
        if hit is None:
            loose.append((W, poly, m))
            continue
        P = [W.p0 + W.t * sv + Vector((0, 0, z)) for sv, z in poly]
        P = [q - W.n * W.n.dot(q - hit.verts[0].co) for q in P]          # exactly onto the face plane
        holes.setdefault((on, hit), []).append((P, m, poly))
    n_cut, bad = 0, []
    for (on, f), hs in holes.items():
        bm = bms[on]
        me = bpy.data.objects[on].data
        n = f.normal.copy()
        # panes in one face must not overlap (bbox test)
        bb = [(min(q[0] for q in h[2]), max(q[0] for q in h[2]), min(q[1] for q in h[2]), max(q[1] for q in h[2]))
              for h in hs]
        for i in range(len(bb)):
            for j in range(i + 1, len(bb)):
                A, B = bb[i], bb[j]
                if A[0] < B[1] - 1e-4 and B[0] < A[1] - 1e-4 and A[2] < B[3] - 1e-4 and B[2] < A[3] - 1e-4:
                    bad.append((on, A, B))
        loops = [[v.co.copy() for v in f.verts]] + [h[0] for h in hs]
        flat = [p for L_ in loops for p in L_]
        tris = geometry.tessellate_polygon(loops)
        a_face = sum(_tri_area(f.verts[0].co, f.verts[i].co, f.verts[i + 1].co) for i in range(1, len(f.verts) - 1))
        a_holes = sum(sum(_tri_area(h[0][0], h[0][i], h[0][i + 1]) for i in range(1, len(h[0]) - 1)) for h in hs)
        a_tri = sum(_tri_area(flat[t[0]], flat[t[1]], flat[t[2]]) for t in tris)
        if abs(a_tri - (a_face - a_holes)) > 0.01 * a_face + 0.05:
            print("KNIFE-FAIL tessellation", on, round(a_face, 2), round(a_holes, 2), round(a_tri, 2), len(hs))
            loose += [(W_, h[2], h[1]) for h in hs for W_ in [None]]
            continue
        nv = [bm.verts.new(p) for p in flat]
        for t in tris:
            vs = [nv[i] for i in t]
            if (vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co).dot(n) < 0:
                vs = vs[::-1]
            try:
                nf = bm.faces.new(vs)
                nf.material_index = f.material_index
            except ValueError:
                pass
        k = len(loops[0])
        names = [mt.name for mt in me.materials]
        for P, m, _ in hs:
            if m not in names:
                me.materials.append(bpy.data.materials[m])
                names.append(m)
            vs = nv[k:k + len(P)]
            k += len(P)
            if (vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co).dot(n) < 0:
                vs = vs[::-1]
            gf = bm.faces.new(vs)
            gf.material_index = names.index(m)
            n_cut += 1
        bmesh.ops.delete(bm, geom=[f], context="FACES_ONLY")
    for on, bm in bms.items():
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        ng = [f for f in bm.faces if len(f.verts) > 4]
        if ng:
            bmesh.ops.triangulate(bm, faces=ng, quad_method="BEAUTY", ngon_method="BEAUTY")
        me = bpy.data.objects[on].data
        bm.to_mesh(me)
        bm.free()
        me.update()
    print(f"KNIFE {n_cut} panes cut into {len(holes)} massing faces, {len(loose)} loose, {len(bad)} overlapping pairs")
    for b in bad[:10]:
        print("  KNIFE-OVERLAP", b)
    for W, poly, m in loose:
        print("  KNIFE-LOOSE", W.name if W else "?", m, [tuple(round(c, 2) for c in q) for q in poly[:2]])
    return loose


knife_panes()


# ------------------------------------------------------------------ REVIEW defect 11: 11 -> 9 materials
def merge_materials():
    remap = {"MAT_GlassShopfront": GLASS, "MAT_PaintedMasonry": STONE}
    n = 0
    for o in _all_objs(top):
        if o.type != "MESH":
            continue
        me = o.data
        for i, mt in enumerate(me.materials):
            if mt and mt.name in remap:
                me.materials[i] = bpy.data.materials[remap[mt.name]]
                n += 1
    print("MERGED material slots", n)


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


merge_materials()
print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
for W in WALLS:
    print("FACE", W.name, W.vol["kind"], "L", round(W.L, 2), "az", round(W.az), "holes", len(W.holes),
          [(round(a, 1), round(b, 1), round(bo, 2), round(tp, 2)) for a, b, bo, tp in W.segs][:3])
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
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
