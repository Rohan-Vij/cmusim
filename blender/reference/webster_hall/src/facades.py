# Webster Hall (4415 Fifth Ave, OSM way/44157445; Henry Hornbostel 1926; not CMU): facades and roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/webster_hall.blend \
#       --python blender/reference/webster_hall/src/facades.py
# 1. re-execs massing.py (rebuilds WEBSTER_HALL_MASSING; no verify / save), 2. rebuilds every other child collection of
# WEBSTER_HALL, 3. box UVs, 4. lidar check, save.
#
# Method: every vertical face of every massing prism is clipped against the other prisms (sampled every 0.25 m); each
# exposed band gets a skin OFF proud of the massing with recessed openings (glass at G_W), so the massing stays the
# shadow / collider source and the roof fit is unchanged. Small parts (frames, mullions, brackets, lanterns, posts,
# letters panels) go in *_DETAIL collections with cm_collide = 0.
#
# Evidence (Street View, reference only, nothing saved or traced; NOTES.md "Facades"):
#   Dec 2024 Fifth Ave, panos at (40.44673, -79.95111) heading 5 (pitch 15 / 40) and (40.44674, -79.95099) heading
#     320: 2-storey rusticated limestone base, eared stone surrounds on the ground-floor windows, iron lanterns between
#     them, the round-arched entrance (5 heavy white mullions in the arch) under a red marquee "WEBSTER / HALL"; brick
#     piers between the window stacks of floors 3-9 joined by round arches over the 9th-floor windows under the copper
#     cornice; a 3-storey attic with two windows per bay; a wide dark shop window at the east end.
#   Apr 2024 Fifth Ave (40.44659, -79.95121) heading 5: front elevation, 18 window stacks, attic pairs, bay count.
#   Dec 2024 Fifth / Dithridge (40.44677, -79.95063) heading 310: the acute SE corner is ROUNDED full height (cornice
#     and attic wrap it), "WEBSTER HALL" carved on the base at the curve; the red Dithridge marquee.
#   Nov 2024 N Dithridge St (40.44716, -79.95066) heading 240: same order as the front; a deep dark ledge over the tall
#     ground-floor windows; marquee fascia reads "...MENTS", "WEBSTER HALL", "OFFICES" south to north.
#   Dec 2024 Fifth Ave west (40.44663, -79.95159) heading 40: square SW corner, one-storey stone block (west annex)
#     with a dark door in front of the alley.
# Lidar (src/_pts.npy): Dithridge brick face at 0.6 m inside the cornice line (z 16-36), ledge top 15.2 out 1.2 m from
#   the wall, a band at 18.5-19.2; Fifth marquee front edge 7.3 m out at 12.6 (see massing.py).
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "webster_hall", "WEBSTER_HALL"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
X, line, shift, along, B = MS["X"], MS["line"], MS["shift"], MS["along"], MS["B"]
A_BAR, A_EW, A_WW = MS["A_BAR"], MS["A_EW"], MS["A_WW"]
S_WALL, E_WALL, W_WALL = MS["S_WALL"], MS["E_WALL"], MS["W_WALL"]
Z_COR_BOT, Z_LEDGE = MS["Z_COR_BOT"], MS["Z_LEDGE"]

OFF, G_W = 0.12, 0.02           # skin plane / glass plane, w outward of the massing wall (0.10 reveal)
BRICK, STONE, COPPER = "MAT_BuffBrick", "MAT_Limestone", "MAT_CopperRoof"
GLASS, BRONZE, WHITE, METAL = "MAT_GlassDark", "MAT_DarkBronze", "MAT_WhitePanel", "MAT_MetalPanel"
GLASS_SHOP, RED, MEMB = "MAT_GlassShopfront", "MAT_CanopyRed", "MAT_RoofMembraneDark"
RBRICK = "MAT_BrickRed"          # export pass: the west annex (neighbour's brown-brick vestibule)

# ---- storeys (Street View + lidar). Fifth Ave sidewalk 9.65-10.0, Dithridge rising to 10.7.
ROW_G = (10.85, 13.95)          # tall ground-floor windows (eared stone surrounds)
LEDGE = (14.85, 15.25)          # base ledge (lidar top 15.2 on Dithridge, 1.2 m out from the wall)
ROW_2 = (16.25, 17.95)          # 2nd floor, still in the rusticated stone
BELT = (18.70, 19.20)           # top of the stone base (lidar band 18.5-19.2)
Z_STONE = 19.20
FL = [19.20 + 2.88 * k for k in range(7)]          # floors 3..9 (7 x 2.88 = 20.2 m up to the cornice)
ROWS_SHAFT = [(b + 0.80, b + 2.30) for b in FL[:-1]] + [(37.05, 38.35)]   # 9th floor: shorter, under the arches
ARCH_SPRING, ARCH_RI, ARCH_RO = 37.55, 1.22, 1.38  # arcade over the 9th-floor windows, outer crown 38.93 under the
#                                                    modillions (38.95-39.10) and the bed mould (39.10-39.35)
FL_ATT = [39.95, 42.95, 45.95]
ROWS_ATT = [(b + 0.95, b + 2.40) for b in FL_ATT]
ROWS_TOWER = [(50.70, 52.10), (53.60, 55.00)]
ROWS_REAR = [(12.10, 13.80), (15.50, 17.20), (18.90, 20.60), (22.20, 23.90)]
BAY = 3.20                      # window stack spacing (18 stacks on the 60 m Fifth Ave front)
PIER_W, PIER_D = 0.62, 0.14     # brick piers between the stacks (floors 3-9), proud of the skin
U_ENT = -458.3                  # bar-frame u of the entrance axis (lidar marquee u -461.6..-455.8)
# Export pass (review defect 1, Apr 2024 frontal pano): a pier sits on the entrance axis and the arch spans the two
# central stacks, 9 stacks each side (8 + 2 over the arch + 8); the S grid is anchored at U_ENT +- BAY_S/2 with BAY_S
# chosen so the 9th west stack still clears the SW corner (about 3.09 m, set in street_face).
ENT_HW, ENT_SPRING = 2.60, 15.40  # entrance arch half width / springing (crown 18.0, under the base belt)
SHAFT_COLS = {}                 # side -> (world xy of the shaft window stacks, bay): the attic bays line up on them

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(GLASS_SHOP, (0.10, 0.13, 0.15), 0.05, 0.4, cull=False)  # shop / lobby glazing (shared)
mat(BRONZE, (0.12, 0.10, 0.08), 0.45, 0.6)                # lanterns, door frames, posts (shared)
mat(WHITE, (0.88, 0.88, 0.85), 0.6)                       # white sashes, arch mullions (shared)
mat(METAL, (0.55, 0.56, 0.57), 0.5, 0.5)                  # rooftop units (shared)
assert all(n in bpy.data.materials for n in (BRICK, STONE, COPPER, RED, MEMB, RBRICK))   # from massing.py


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
PRISMS = {  # name: (kind, skin top override)
    "M_Shaft": ("shaft", None), "M_AtticBar": ("attic", MS["Z_BAR_PAR"]), "M_AtticW": ("attic", MS["Z_WW_PAR"]),
    "M_AtticE": ("attic", MS["Z_EW_PAR"]), "M_Junction": ("attic", None), "M_Tower": ("tower", None),
    "M_Court": ("plain", None), "M_CourtStrip": ("plain", None), "M_CourtStep": ("plain", None),
    "M_RearLink": ("plain", None),
    "M_Rear": ("rear", MS["Z_REAR_PAR"]), "M_NorthLow": ("low", None), "M_WestAnnex": ("annex", None),
    "M_WestPassage": ("plain", None),
    # covers only (never skinned)
    "M_CorniceSE": ("cover", None), "M_CorniceW": ("cover", None), "M_CanopyE": ("cover", None),
    "M_CanopyS": ("cover", None), "M_Stack": ("cover", None), "M_FlueW": ("cover", None), "M_FlueE": ("cover", None),
    "M_Skylight": ("cover", None),
}
VOLS = []
for o in MCOLL.objects:
    if o.name not in PRISMS:
        continue
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
    if o.name == "M_Skylight":
        ring = [(v.x, v.y) for v in vs[:4]]
    else:
        n = len(vs) // 2
        ring = [(v.x, v.y) for v in vs[:n]]
    kind, sk = PRISMS[o.name]
    VOLS.append(dict(name=o.name[2:], ring=ring, z0=z0, z1=z1, kind=kind, top=sk or z1))


def in_ring(x, y, ring):
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside


COURT = next(v for v in VOLS if v["name"] == "Court")["ring"]


def dist_line(p, L):
    (px, py), (dx, dy) = L
    return abs((p[0] - px) * dy - (p[1] - py) * dx)


class Wall:
    """One vertical face of a massing prism from ring[k] to ring[k+1]; outward = right of travel (rings are CCW)."""

    def __init__(s, vol, k):
        ring = vol["ring"]
        s.vol, s.k = vol, k
        a, b = ring[k], ring[(k + 1) % len(ring)]
        s.p0 = Vector((a[0], a[1], 0.0))
        d = Vector((b[0] - a[0], b[1] - a[1], 0.0))
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()
        s.holes = []
        s.zcuts = set()
        mid = s.xy(s.L / 2)
        s.mid = mid
        s.az = math.degrees(math.atan2(s.n.y, s.n.x)) % 360
        s.court = in_ring(*s.xy(s.L / 2, 1.5), COURT)
        s.street = None
        if vol["kind"] == "shaft":
            se = X(S_WALL, E_WALL)
            if s.L < 1.0 and math.hypot(mid[0] - se[0], mid[1] - se[1]) < 4.5:
                s.street = "ARC"
            else:
                for nm, Lw in (("S", S_WALL), ("E", E_WALL), ("W", W_WALL)):
                    if dist_line(mid, Lw) < 0.3 and dist_line((s.p0.x, s.p0.y), Lw) < 0.3:
                        s.street = nm
        s.side = s._side()
        s.name = f"{vol['name']}_{s.side}{k}"
        s.ext0, s.ext1 = s._ext(ring, k)
        s.zg_min = min(gz(*s.xy(s.L * f / 8, 1.0)) for f in range(9)) - 0.30   # one skin bottom per face
        s.segs = s._segments()

    def _side(s):
        if s.street in ("S", "E", "W"):
            return s.street
        if s.street == "ARC":
            return "S"
        if s.court:
            return "COURT"
        az = s.az
        if 230 <= az < 320:
            return "S"
        if az >= 320 or az < 60:
            return "E"
        if 60 <= az < 150:
            return "N"
        return "W"

    def _ext(s, ring, k):
        """skin extension at each end so adjacent skins meet at convex corners (negative at reflex corners)"""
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
        """(bottom, top) of the exposed band at sv: grounded covers raise the bottom, capping covers lower the top;
        thin floating covers (canopies) are ignored."""
        x, y = s.xy(sv, 0.06)
        bot = max(s.zg_min, s.vol["z0"])
        tp = s.vol["top"]
        covs = [v for v in VOLS if v is not s.vol and in_ring(x, y, v["ring"])]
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
        n = max(2, int((b - a) / 0.25) + 1)
        for k in range(n):
            bd = s.band(a + (b - a) * k / (n - 1))
            if bd is None or bd[0] > z0 - below or bd[1] < z1 + above:
                return False
        return True

    def ground(s, sv):
        return gz(*s.xy(sv, 1.5))


WALLS = []
for vol in VOLS:
    if vol["kind"] == "cover":
        continue
    for k in range(len(vol["ring"])):
        W = Wall(vol, k)
        if W.L < 0.05 or not W.segs:
            continue
        WALLS.append(W)


# ------------------------------------------------------------------ skin with holes, material per (s, z) cell
def m_of(W, sv, z):
    if W.vol["kind"] == "annex":
        return RBRICK
    if W.street and z < Z_STONE:
        return STONE
    return BRICK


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
    zc = sorted(W.zcuts | ({Z_STONE} if W.street else set()))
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
            # end caps of the skin slab where it stops at a segment end (no neighbour)
        for (sv, sg) in ((a0, -1), (b0, 1)):
            W.mb.rect_s(sv, 0.0, OFF, bo, tp, sg, m_of(W, sv, bo + 0.1))
        W.mb.rect_z(a0, b0, 0.0, OFF, tp, 1, m_of(W, a0, tp - 0.1))
    for (a, b, za, zb) in H:
        mm = m_of(W, (a + b) / 2, (za + zb) / 2)
        W.mb.rect_s(a, G_W, OFF, za, zb, 1, mm)
        W.mb.rect_s(b, G_W, OFF, za, zb, -1, mm)
        W.mb.rect_z(a, b, G_W, OFF, za, 1, mm)
        W.mb.rect_z(a, b, G_W, OFF, zb, -1, mm)


# ------------------------------------------------------------------ openings
def window(W, sc, width, row, frame=True, sill=True, glass=GLASS, rail=True):
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, glass)
    if frame:                                   # white sash frame + meeting rail (front faces only)
        fw, w1 = 0.06, G_W + 0.03
        d = W.db
        d.rect_w(a, b, za, za + fw, w1, 1, WHITE)
        d.rect_w(a, b, zh - fw, zh, w1, 1, WHITE)
        d.rect_w(a, a + fw, za + fw, zh - fw, w1, 1, WHITE)
        d.rect_w(b - fw, b, za + fw, zh - fw, w1, 1, WHITE)
        if rail:
            zm = (za + zh) / 2 + 0.08
            d.rect_w(a + fw, b - fw, zm - 0.035, zm + 0.035, w1 + 0.01, 1, WHITE)
    if sill:
        W.mb.box(a - 0.06, b + 0.06, 0.0, OFF + 0.06, za - 0.09, za + 0.012, STONE, "FTLR")


def door(W, sc, width, zs, height, transom=0.5):
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    W.mb.rect_w(a, b, zs, zt, G_W, 1, GLASS_SHOP)
    fw, w1 = 0.07, G_W + 0.04
    d = W.db
    for x0, x1 in ((a, a + fw), (b - fw, b)) + (((sc - 0.035, sc + 0.035),) if width > 1.3 else ()):
        d.rect_w(x0, x1, zs, zt - transom, w1, 1, BRONZE)
    d.rect_w(a, b, zt - transom - 0.07, zt - transom, w1, 1, BRONZE)
    d.rect_w(a, b, zt - fw, zt, w1, 1, BRONZE)
    d.rect_w(a, b, zs, zs + 0.18, w1, 1, BRONZE)


def lantern(W, sc, z):
    """black iron wall lantern on a bracket (Street View: between the ground-floor windows)"""
    d = W.db
    d.box(sc - 0.03, sc + 0.03, OFF, OFF + 0.28, z + 0.50, z + 0.55, BRONZE, "FTDLR")
    d.box(sc - 0.12, sc + 0.12, OFF + 0.16, OFF + 0.40, z, z + 0.40, BRONZE, "FTDLR")
    d.box(sc - 0.09, sc + 0.09, OFF + 0.401, OFF + 0.405, z + 0.06, z + 0.34, WHITE, "F")


def surround(W, a, b, za, zh, ear=0.12, wd=0.16, dp=0.07):
    """eared stone architrave round a ground-floor window"""
    m = W.mb
    m.box(a - wd, a, OFF, OFF + dp, za, zh, STONE, "FLR")
    m.box(b, b + wd, OFF, OFF + dp, za, zh, STONE, "FLR")
    m.box(a - wd - ear, b + wd + ear, OFF, OFF + dp, zh, zh + wd + 0.05, STONE, "FTDLR")
    m.box(a - wd - ear, a - wd, OFF, OFF + dp, zh - 0.30, zh, STONE, "FDL")
    m.box(b + wd, b + wd + ear, OFF, OFF + dp, zh - 0.30, zh, STONE, "FDR")


def belt(W, z0, z1, proj, m=STONE, gaps=(), sides="FTD"):
    """horizontal band proud of the skin over every exposed run that spans z0..z1 (broken at gaps)"""
    runs = []
    for a, b, bo, tp in W.segs:
        if bo <= z0 + 1e-3 and tp >= z1 - 1e-3:
            if runs and abs(runs[-1][1] - a) < 1e-6:
                runs[-1][1] = b
            else:
                runs.append([a, b])
    for a, b in runs:
        a = a - W.ext0 * (proj + OFF) / OFF if abs(a) < 1e-6 else a
        b = b + W.ext1 * (proj + OFF) / OFF if abs(b - W.L) < 1e-6 else b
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
            W.mb.box(p0, p1, OFF - 0.01, OFF + proj, z0, z1, m, sides + ("L" if p0 > a + 1e-6 else "") +
                     ("R" if p1 < b - 1e-6 else ""))


def columns(W, s_anchor=None, spacing=BAY, margin=1.1):
    """window-stack centres along the wall: on a grid through s_anchor, else centred"""
    if s_anchor is None:
        n = max(1, int((W.L - 2 * margin) / spacing) + 1)
        s0 = (W.L - (n - 1) * spacing) / 2
        return [s0 + i * spacing for i in range(n)]
    k0 = math.ceil((margin - s_anchor) / spacing)
    k1 = math.floor((W.L - margin - s_anchor) / spacing)
    return [s_anchor + k * spacing for k in range(k0, k1 + 1)]


def s_of(W, xy):
    return (Vector((xy[0], xy[1], 0)) - W.p0).dot(W.t)


# ------------------------------------------------------------------ the street order (Fifth Ave, Dithridge, west)
def arch_ring(W, sc, zs, ri, ro, w0, w1, m, n=8, back=True):
    """semicircular archivolt (front annulus + intrados) centred at (sc, zs), proud between w0 and w1"""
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
    """fill the two corners between a rectangular hole (sc +- hw, top zs + hw) and its semicircular arch, at plane w"""
    d = W.mb
    for sg in (-1, 1):
        pts = [(sc + sg * hw, zs + hw)]
        for i in range(n + 1):
            a = math.pi / 2 * i / n
            pts.append((sc + sg * hw * math.cos(a), zs + hw * math.sin(a)))
        d.face([(p[0], w, p[1]) for p in pts], (0, 1, 0), m)
        for i in range(n):                         # intrados strip back to the glass
            a0, a1 = math.pi / 2 * i / n, math.pi / 2 * (i + 1) / n
            p0 = (sc + sg * hw * math.cos(a0), zs + hw * math.sin(a0))
            p1 = (sc + sg * hw * math.cos(a1), zs + hw * math.sin(a1))
            am = (a0 + a1) / 2
            d.face([(p0[0], G_W, p0[1]), (p1[0], G_W, p1[1]), (p1[0], w, p1[1]), (p0[0], w, p0[1])],
                   (-sg * math.cos(am), 0, -math.sin(am)), m)


def street_face(W):
    side = W.street
    bay = BAY
    if side == "S":
        s_ent = s_of(W, B(U_ENT, 300.0))
        bay = min(BAY, (s_ent - 0.80) / 8.5)       # 9 stacks west of the axis, the outermost 0.8 m from the corner
        cols = [s_ent + (k + 0.5) * bay for k in range(-9, 9)]
        cols = [c for c in cols if 0.5 < c < W.L - 0.5]
        print("S GRID s_ent", round(s_ent, 2), "bay", round(bay, 3), "L", round(W.L, 2), "cols", len(cols),
              "first", round(cols[0], 2), "last", round(cols[-1], 2))
    else:
        s_ent = None
        cols = columns(W, None, margin=1.2)
    W.cols = cols
    SHAFT_COLS[side] = ([W.xy(c) for c in cols], bay)
    ent = (s_ent - ENT_HW - 0.45, s_ent + ENT_HW + 0.45) if s_ent is not None else None
    # ---- ground floor
    shop = cols[-2:] if side == "S" else []
    # export pass (review defect 3, Apr / Dec 2024 Fifth Ave): the west end of the ground floor has a wide dark
    # opening down to the sidewalk at the corner bay and a 2-bay plate-glass shopfront east of it (no lanterns)
    wdark = cols[0] if side == "S" else None
    wshop = cols[1:3] if side == "S" else []
    canopy_e = []
    if side == "E":                               # Dithridge marquee: t 0..18 along E_COR (massing M_CanopyE)
        s_c0 = (Vector((*MS["X"](MS["E_COR"], shift(S_WALL, 2.0)), 0)) - W.p0).dot(W.t)
        canopy_e = (s_c0, s_c0 + 16.5)
    for i, c in enumerate(cols):
        if ent and ent[0] - 0.7 < c < ent[1] + 0.7:
            continue
        if c in shop or c in wshop or c == wdark:
            continue
        zgl = W.ground(c)
        if canopy_e and canopy_e[0] < c < canopy_e[1]:
            if i % 2 == 0 and W.fits(c - 0.9, c + 0.9, zgl + 0.05, zgl + 3.2, below=0.0):
                door(W, c, 1.8, zgl + 0.05, 3.2, transom=0.7)
                surround(W, c - 0.9, c + 0.9, zgl + 0.05, zgl + 3.25)
                continue
        row = (max(ROW_G[0], zgl + 0.9), ROW_G[1])
        if row[1] - row[0] > 1.6 and W.fits(c - 0.65, c + 0.65, *row):
            window(W, c, 1.30, row, rail=False)
            surround(W, c - 0.65, c + 0.65, *row)
    if shop and W.fits(shop[0] - 0.7, shop[-1] + 0.7, 10.6, 13.95):
        a, b = shop[0] - 0.75, shop[-1] + 0.75
        W.holes.append((a, b, 10.6, 13.95))
        W.mb.rect_w(a, b, 10.6, 13.95, G_W, 1, GLASS_SHOP)
        for x in [a + (b - a) * k / 4 for k in range(1, 4)]:
            W.db.rect_w(x - 0.04, x + 0.04, 10.6, 13.95, G_W + 0.03, 1, BRONZE)
        W.db.rect_w(a, b, 12.95, 13.03, G_W + 0.03, 1, BRONZE)
        surround(W, a, b, 10.6, 13.95)
    if wshop and W.fits(wshop[0] - 0.7, wshop[-1] + 0.7, 10.6, 13.95):
        a, b = wshop[0] - 0.75, wshop[-1] + 0.75
        W.holes.append((a, b, 10.6, 13.95))
        W.mb.rect_w(a, b, 10.6, 13.95, G_W, 1, GLASS_SHOP)
        for x in (a + (b - a) / 4, (a + b) / 2, a + 3 * (b - a) / 4):
            W.db.rect_w(x - 0.04, x + 0.04, 10.6, 13.95, G_W + 0.03, 1, BRONZE)
        W.db.rect_w(a, b, 12.95, 13.03, G_W + 0.03, 1, BRONZE)
        surround(W, a, b, 10.6, 13.95)
    if wdark is not None:
        a, b = max(0.45, wdark - 0.9), min(wdark + 1.0, wshop[0] - 0.75 - 0.45 if wshop else wdark + 1.0)
        zgl = W.ground((a + b) / 2) + 0.03
        if W.fits(a, b, zgl, 13.6, below=0.0):
            W.holes.append((a, b, zgl, 13.6))
            W.mb.rect_w(a, b, zgl, 13.6, G_W, 1, GLASS)            # dark recessed opening
            W.db.rect_w(a, b, 13.45, 13.6, G_W + 0.03, 1, BRONZE)
            surround(W, a, b, zgl, 13.6)
    if side == "S":                                # lanterns between the ground-floor bays
        for c0, c1 in zip(cols, cols[1:]):
            m = (c0 + c1) / 2
            if (ent and ent[0] - 0.4 < m < ent[1] + 0.4) or m > shop[0] or m < wshop[-1] + 0.75:
                continue
            if W.fits(m - 0.2, m + 0.2, 12.2, 13.0):
                lantern(W, m, 12.55)
    # ---- entrance (Fifth Ave): round arch through the ground floor, five white mullions in the fanlight
    if s_ent is not None:
        zs0 = W.ground(s_ent) + 0.05
        a, b = s_ent - ENT_HW, s_ent + ENT_HW
        crown = ENT_SPRING + ENT_HW
        W.holes.append((a, b, zs0, crown))
        W.mb.rect_w(a, b, zs0, crown, G_W, 1, GLASS_SHOP)
        arch_spandrels(W, s_ent, ENT_HW, ENT_SPRING, OFF, STONE)
        arch_ring(W, s_ent, ENT_SPRING, ENT_HW, ENT_HW + 0.42, OFF - 0.01, OFF + 0.12, STONE, n=10)
        W.mb.box(a - 0.42, a, OFF - 0.01, OFF + 0.12, zs0, ENT_SPRING, STONE, "FL")
        W.mb.box(b, b + 0.42, OFF - 0.01, OFF + 0.12, zs0, ENT_SPRING, STONE, "FR")
        W.mb.box(s_ent - 0.28, s_ent + 0.28, OFF + 0.12, OFF + 0.30, crown - 0.15, crown + 0.42, STONE, "FTLR")  # keystone
        d = W.db
        zt = 12.25                                 # transom under the marquee, doors below
        d.box(a, b, G_W, G_W + 0.10, zt - 0.12, zt + 0.12, BRONZE, "FTD")
        for k in range(5):                         # heavy white mullions in the fanlight (Street View)
            x = s_ent + (k - 2) * ENT_HW * 0.36
            ztop = ENT_SPRING + math.sqrt(max(ENT_HW ** 2 - (x - s_ent) ** 2, 0)) - 0.02
            d.box(x - 0.11, x + 0.11, G_W, G_W + 0.16, zt + 0.12, ztop, WHITE, "FLR")
        for x in (a + 0.9, s_ent - 0.04, b - 0.9):   # door frames
            d.box(x - 0.04, x + 0.04, G_W, G_W + 0.06, zs0, zt - 0.12, BRONZE, "FLR")
    # ---- 2nd floor (rusticated stone)
    for c in cols:
        if ent and ent[0] - 0.4 < c < ent[1] + 0.4:
            continue
        if W.fits(c - 0.58, c + 0.58, *ROW_2):
            window(W, c, 1.16, ROW_2)
    # ---- floors 3-9, piers, arcade
    for c in cols:
        for row in ROWS_SHAFT:
            if W.fits(c - 0.58, c + 0.58, *row, above=0.15):
                window(W, c, 1.16, row)
    piers = [(c0 + c1) / 2 for c0, c1 in zip(cols, cols[1:])]
    if cols:
        piers = [cols[0] - bay / 2] + piers + [cols[-1] + bay / 2]
    if side == "W":
        # export pass (review defect 9): Dec 2024 from Fifth Ave west shows the west face as plain buff brick with
        # regular windows and no piers; the base, the 9th-floor arcade (seen from the SW in the facade pass) and the
        # cornice stay
        piers = []
    for p in piers:
        a, b = p - PIER_W / 2, p + PIER_W / 2
        if a < 0.1 - W.ext0 or b > W.L + W.ext1 - 0.1:
            continue
        if not W.fits(a, b, Z_STONE + 0.05, ARCH_SPRING, below=0.0, above=0.0):
            continue
        W.mb.box(a, b, OFF - 0.01, OFF + PIER_D, Z_STONE, ARCH_SPRING, BRICK, "FLR")
        W.mb.box(a - 0.08, b + 0.08, OFF - 0.01, OFF + PIER_D + 0.08, ARCH_SPRING - 0.30, ARCH_SPRING, STONE,
                 "FTDLR")                          # pier capital (terracotta corbel)
    for c in cols:
        if W.fits(c - ARCH_RO, c + ARCH_RO, ARCH_SPRING, ARCH_SPRING + ARCH_RO, below=0.0, above=-0.05):
            arch_ring(W, c, ARCH_SPRING, ARCH_RI, ARCH_RO, OFF - 0.01, OFF + PIER_D, BRICK, n=8, back=False)
    # ---- bands
    gaps = [ent] if ent else []
    proj = 1.15 if side == "E" else 0.45            # Dithridge ledge: lidar top 15.2, 1.2 m out from the wall
    belt(W, LEDGE[0], LEDGE[1], proj, STONE, gaps)
    belt(W, BELT[0], BELT[1], 0.22, STONE, gaps)
    belt(W, Z_COR_BOT - 0.25, Z_COR_BOT, 0.30, COPPER)   # bed mould under the copper cornice
    # rustication: proud courses 0.44 high with 0.08 joints over the stone base
    zz = 10.30
    while zz + 0.44 < Z_STONE - 0.5:
        if not (LEDGE[0] - 0.05 < zz + 0.44 and zz < LEDGE[1] + 0.05) and not (BELT[0] - 0.05 < zz + 0.44):
            rust(W, zz, zz + 0.44)
        zz += 0.52
    # copper modillions under the cornice soffit, every 0.8 m
    sv = 0.4
    while sv < W.L - 0.2:
        if W.fits(sv - 0.1, sv + 0.1, Z_COR_BOT - 0.6, Z_COR_BOT - 0.3, below=0.0, above=-1.0):
            W.db.box(sv - 0.08, sv + 0.08, OFF, OFF + 0.55, Z_COR_BOT - 0.40, Z_COR_BOT - 0.25, COPPER, "FDLR")
        sv += 0.8


def rust(W, z0, z1):
    """one rusticated course: a slab 3 cm proud of the skin over the solid parts of the stone base"""
    for a0, b0, bo, tp in W.segs:
        if bo > z0 or tp < z1:
            continue
        a0 = a0 - W.ext0 * 1.25 if abs(a0) < 1e-6 else a0
        b0 = b0 + W.ext1 * 1.25 if abs(b0 - W.L) < 1e-6 else b0
        cuts = [(a0, b0)]
        for (ha, hb, hz0, hz1) in W.holes:
            if hz1 <= z0 or hz0 >= z1:
                continue
            nxt = []
            for p0, p1 in cuts:
                if hb + 0.20 <= p0 or ha - 0.20 >= p1:
                    nxt.append((p0, p1))
                    continue
                if ha - 0.20 > p0:
                    nxt.append((p0, ha - 0.20))
                if hb + 0.20 < p1:
                    nxt.append((hb + 0.20, p1))
            cuts = nxt
        for p0, p1 in cuts:
            if p1 - p0 > 0.1:
                W.mb.box(p0, p1, OFF - 0.01, OFF + 0.03, z0, z1, STONE, "FTD")


def attic_cols(W):
    """street attic bays on the shaft's window stacks of the same side (projected onto this face), else centred"""
    src = SHAFT_COLS.get(W.side)
    if src:
        cs = [s_of(W, p) for p in src[0]]
        cs = [c for c in cs if 1.0 < c < W.L - 1.0]
        if cs:
            return cs, src[1]
    return columns(W, None, margin=1.0), BAY


def attic_face(W, street):
    zr = W.vol["z1"]
    if street:
        # export pass (review defect 6, Google 3D of the Fifth front): close pairs (0.92 m windows, 0.38 m apart) on
        # each shaft stack, with brick pilasters on the bay lines continuing the shaft rhythm
        cols, bay = attic_cols(W)
        for c in cols:
            for row in ROWS_ATT:
                for dx in (-0.65, 0.65):
                    if W.fits(c + dx - 0.46, c + dx + 0.46, *row, above=0.2):
                        window(W, c + dx, 0.92, row)
        z0p, z1p = FL_ATT[0] + 0.25, zr - 0.55
        ps = [(c0 + c1) / 2 for c0, c1 in zip(cols, cols[1:])]
        if cols:
            ps = [cols[0] - bay / 2] + ps + [cols[-1] + bay / 2]
        for p in ps:
            a, b = p - 0.25, p + 0.25
            if a < 0.05 or b > W.L - 0.05 or not W.fits(a, b, z0p, z1p, below=0.0, above=0.0):
                continue
            W.db.box(a, b, OFF - 0.01, OFF + 0.08, z0p, z1p, BRICK, "FLR")
    else:
        for c in columns(W, None, margin=1.0):
            for row in ROWS_ATT:
                if W.fits(c - 0.55, c + 0.55, *row, above=0.2):
                    window(W, c, 1.10, row, sill=False)
    if street:                                       # light terracotta top cornice of the attic
        belt(W, zr - 0.55, zr - 0.20, 0.22, STONE, sides="FTD")
        belt(W, FL_ATT[0] - 0.05, FL_ATT[0] + 0.25, 0.10, STONE, sides="FTD")
    belt(W, W.vol["top"] - 0.10, W.vol["top"] + 0.06, 0.06, STONE, sides="FTD")   # parapet coping


def grid_face(W, rows, width=1.10, frame=False, sill=False):
    for c in columns(W, None, margin=1.0):
        for row in rows:
            if W.fits(c - width / 2, c + width / 2, *row, above=0.2):
                window(W, c, width, row, frame=frame, sill=sill)


# ------------------------------------------------------------------ dispatch (street shaft faces first: SHAFT_COLS)
WALLS.sort(key=lambda W: 0 if (W.vol["kind"] == "shaft" and W.street in ("S", "E", "W")) else 1)
for W in WALLS:
    kind = W.vol["kind"]
    if kind == "shaft" and W.street in ("S", "E", "W"):
        street_face(W)
    elif kind == "shaft" and W.street == "ARC":
        belt(W, LEDGE[0], LEDGE[1], 0.45, STONE)
        belt(W, BELT[0], BELT[1], 0.22, STONE)
        belt(W, Z_COR_BOT - 0.25, Z_COR_BOT, 0.30, COPPER)
    elif kind == "shaft":
        grid_face(W, [ROW_2] + ROWS_SHAFT, frame=not W.court, sill=not W.court)
    elif kind == "attic":
        attic_face(W, (not W.court) and W.side in ("S", "E", "W") and W.L > 2.5)
    elif kind == "tower":
        grid_face(W, ROWS_SHAFT + ROWS_ATT + ROWS_TOWER, width=1.0, frame=True)
        belt(W, W.vol["z1"] - 0.45, W.vol["z1"] - 0.15, 0.15, STONE)
    elif kind == "rear":
        # export pass (review defect 8): the garage deck (18-23 m) abuts the N face; only the top row shows above it
        grid_face(W, ROWS_REAR[-1:] if W.side == "N" else ROWS_REAR, frame=True, sill=True)
        belt(W, W.vol["top"] - 0.10, W.vol["top"] + 0.06, 0.06, STONE, sides="FTD")
    elif kind == "low":
        grid_face(W, [(11.70, 13.30)], width=1.4, frame=True, sill=True)
    elif kind == "annex":
        if W.side == "S":
            # export pass (review defect 2, Dec 2024 Street View): the neighbour's (4401 Fifth Ave) brown-brick
            # vestibule, glazed double doors with bronze frames up a 3-step flight
            c = W.L / 2
            zgl = W.ground(c)
            zd = zgl + 0.54
            if W.fits(c - 0.9, c + 0.9, zd, zd + 2.7, below=0.6):
                door(W, c, 1.8, zd, 2.7, transom=0.55)
                surround(W, c - 0.9, c + 0.9, zd, zd + 2.75)
                for k in range(3):
                    W.mb.box(c - 1.3, c + 1.3, OFF - 0.01, OFF + 0.32 * (3 - k), zgl - 0.30, zgl + 0.18 * (k + 1),
                             STONE, "FTLR")
        belt(W, W.vol["z1"] - 0.45, W.vol["z1"] - 0.10, 0.04, STONE)
    build_skin(W)

# ------------------------------------------------------------------ objects per wall
for W in WALLS:
    cname = "FACADE_" + W.side
    put(W.mb, f"F_{W.name}", cname, W.M)
    put(W.db, f"F_{W.name}_d", "FACADE_DETAIL", W.M, collide=False)


# ================================================================== canopies: posts, fascia signs, Dithridge soffit
def world_box(mb, p, t, n, s0, s1, w0, w1, z0, z1, m, sides="FBTDLR"):
    """box in a local frame at p (t along, n outward) built straight into world coordinates"""
    def P(sv, wv, zv):
        q = p + t * sv + n * wv
        return Vector((q.x, q.y, zv))
    Z = Vector((0, 0, 1))
    if "F" in sides: mb.face_xyz([P(s0, w1, z0), P(s1, w1, z0), P(s1, w1, z1), P(s0, w1, z1)], n, m)
    if "B" in sides: mb.face_xyz([P(s0, w0, z0), P(s1, w0, z0), P(s1, w0, z1), P(s0, w0, z1)], -n, m)
    if "T" in sides: mb.face_xyz([P(s0, w0, z1), P(s1, w0, z1), P(s1, w1, z1), P(s0, w1, z1)], Z, m)
    if "D" in sides: mb.face_xyz([P(s0, w0, z0), P(s1, w0, z0), P(s1, w1, z0), P(s0, w1, z0)], -Z, m)
    if "L" in sides: mb.face_xyz([P(s0, w0, z0), P(s0, w1, z0), P(s0, w1, z1), P(s0, w0, z1)], -t, m)
    if "R" in sides: mb.face_xyz([P(s1, w0, z0), P(s1, w1, z0), P(s1, w1, z1), P(s1, w0, z1)], t, m)


def sign(name, text, p, t, n, s0, s1, z0, z1, w=0.04, m=None):
    mb = MB()
    world_box(mb, p, t, n, s0, s1, 0.0, w, z0, z1, m or RED)          # red fabric fascia panels
    ob = put(mb, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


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


cd = MB()
# Fifth Ave marquee: front fascia at bar-frame v 247.1, u -461.6..-455.8, z 12.25-12.68.
# Export pass (review defect 7, Dec 2024 Street View): the red box hangs under a thin grey flat canopy slab about 1.5x
# its width, wall-hung on tie rods; no posts at the front (the two modelled posts are removed).
tS = Vector((math.cos(math.radians(A_BAR)), math.sin(math.radians(A_BAR)), 0))
nS = Vector((tS.y, -tS.x, 0))                                   # south (outward)
pS = Vector((*B(-461.6, 247.1), 0))
sign("SIGN_1", "WEBSTER\n^HALL", pS, tS, nS, 0.6, 5.2, 12.29, 12.64)
_vw = S_WALL[0][0] * -math.sin(math.radians(A_BAR)) + S_WALL[0][1] * math.cos(math.radians(A_BAR))  # wall v
pW = Vector((*B(U_ENT, _vw), 0))                                # entrance axis on the massing wall
_dep = _vw - 247.1 + 0.15                                       # slab depth out from the wall
world_box(cd, pW, tS, nS, -4.25, 4.25, OFF, _dep, 12.68, 12.83, METAL, "FTDLR")
for su in (-3.4, 0.0, 3.4):
    rod(cd, pW + tS * su + nS * (_dep - 0.25) + Vector((0, 0, 12.83)), pW + tS * su + nS * (OFF + 0.02) +
        Vector((0, 0, 14.70)), 0.025, BRONZE)
# Dithridge marquee: outer edge 5.8 m out from the wall, t 0..16.5 m from 2 m north of the Fifth Ave wall line
tE = Vector((math.cos(math.radians(A_EW)), math.sin(math.radians(A_EW)), 0))
nE = Vector((tE.y, -tE.x, 0))                                   # outward (east-northeast)
eo = MS["shift"](E_WALL, -5.8)
pE = Vector((*X(eo, shift(S_WALL, 2.0)), 0))
LE = (Vector((*X(eo, line(along(MS["E_COR"], 18.0), A_EW - 90)), 0)) - pE).length
for k in range(5):
    sv = 0.3 + (LE - 0.6) * k / 4
    zgp = gz(*(pE + tE * sv - nE * 0.3).xy)
    world_box(cd, pE, tE, nE, sv - 0.06, sv + 0.06, -0.42, -0.30, zgp, MS["Z_SE"] - 0.42, BRONZE, "FBLR")
sign("SIGN_2", "APARTMENTS", pE, tE, nE, 0.8, 4.8, MS["Z_SE"] - 0.38, MS["Z_SE"] - 0.06)
sign("SIGN_3", "WEBSTER\n^HALL", pE, tE, nE, 6.3, 10.8, MS["Z_SE"] - 0.38, MS["Z_SE"] - 0.06)
sign("SIGN_4", "OFFICES", pE, tE, nE, 12.2, 15.6, MS["Z_SE"] - 0.38, MS["Z_SE"] - 0.06)
ob = bpy.data.objects.new("F_Canopy_detail", cd.mesh("F_Canopy_detail"))
coll("CANOPY_DETAIL").objects.link(ob)
ob["cm_collide"] = 0
# carved "WEBSTER HALL" on the rounded corner (Street View heading 310: on the stone base above the ledge)
arc = [W for W in WALLS if W.street == "ARC"]
if arc:
    Wm = arc[len(arc) // 2]
    pc = Vector((*Wm.xy(Wm.L / 2), 0))
    sign("SIGN_5", "WEBSTER HALL", pc - Wm.t * 0.85 + Wm.n * (OFF + 0.01), Wm.t, Wm.n, 0.0, 1.7, 16.50, 16.92, w=0.03, m=STONE)

# ================================================================== roofs: rooftop units (lidar), skylight ribs, roof edges
rf = MB()
Zv = Vector((0, 0, 1))
tX, nY = Vector((1, 0, 0)), Vector((0, -1, 0))


def wbox(mb, x0, x1, y0, y1, z0, z1, m):
    world_box(mb, Vector((0, 0, 0)), tX, Vector((0, -1, 0)), x0, x1, -y1, -y0, z0, z1, m, "FBTLR")


# lidar: unit on the court roof x -480..-474.5, y 228.2..232, top 19.0; unit on the strip x -487.3..-484.6,
# y 234.9..237.4, top 21.63
wbox(rf, -479.2, -474.6, 228.3, 231.9, MS["Z_COURT"] - 0.05, 18.95, METAL)   # export: clear of the new strip edge
wbox(rf, -487.2, -484.7, 235.0, 237.3, MS["Z_STRIP"] - 0.05, 21.60, METAL)
# two small hatches / vents on the bar attic roof (low, not seen by lidar >0.5 m)
for (u, v) in ((-475.0, 262.0), (-440.0, 265.0)):
    p = B(u, v)
    wbox(rf, p[0] - 0.6, p[0] + 0.6, p[1] - 0.6, p[1] + 0.6, MS["Z_BAR"] - 0.02, MS["Z_BAR"] + 0.45, METAL)
ob = bpy.data.objects.new("R_Units", rf.mesh("R_Units"))
coll("ROOFS").objects.link(ob)

# skylight glazing bars: ribs over the hipped court skylight (pale ribbed glazing in the imagery)
sk = MCOLL.objects.get("M_Skylight")
if sk is not None:
    rb = MB()
    me = sk.data
    for p in me.polygons:
        if me.materials[p.material_index].name != "MAT_SkylightGlass" or abs(p.normal.z) > 0.99 or p.normal.z < 0.2:
            continue
        vs = [sk.matrix_world @ me.vertices[i].co for i in p.vertices]
        zmin, zmax = min(v.z for v in vs), max(v.z for v in vs)
        lo = [v for v in vs if abs(v.z - zmin) < 0.05]
        hi = [v for v in vs if abs(v.z - zmax) < 0.05]
        if len(lo) < 2:
            continue
        a, b = lo[0], lo[1]
        L = (b - a).length
        if L < 1.5:
            continue
        t = (b - a) / L
        nrm = p.normal.normalized()
        up = (nrm.cross(t)).normalized()          # steepest direction up the slope
        if up.z < 0:
            up = -up
        rise = up * ((zmax - zmin) / max(up.z, 1e-3))
        run = Vector((rise.x, rise.y)).length      # hip ends: keep the ribs inside the trapezoid
        k = run + 0.6
        while k < L - run - 0.4:
            q0 = a + t * k
            q1 = q0 + rise
            side = t * 0.04
            off = nrm * 0.06
            rb.face_xyz([q0 - side + off, q0 + side + off, q1 + side + off, q1 - side + off], nrm, METAL)
            k += 1.2
    ob = bpy.data.objects.new("R_SkylightRibs", rb.mesh("R_SkylightRibs"))
    coll("ROOF_DETAIL").objects.link(ob)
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
for W in WALLS:
    print("FACE", W.name, W.street, "L", round(W.L, 2), "az", round(W.az), "holes", len(W.holes),
          [(round(a, 1), round(b, 1), round(bo, 2), round(tp, 2)) for a, b, bo, tp in W.segs][:4])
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
