# The Atrium (Atrium Condominium, 307 S Dithridge St, OSM way/855155659): facades and roofs. Not CMU (cmu:false).
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/the_atrium.blend \
#       --python blender/reference/the_atrium/src/facades.py
# 1. re-execs massing.py (rebuilds THE_ATRIUM_MASSING; no verify / save) and moves the W entrance piers to where
#    Street View has them, 2. rebuilds every other child collection of THE_ATRIUM, 3. box UVs, 4. lidar check, save.
#
# Method (as fairfax_apartments): every vertical face of every massing volume is clipped against the others; each
# exposed band gets a brick skin OFF proud of the massing with recessed openings, so the massing stays the shadow /
# collider source and the roof fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024: S Dithridge St panos uFmbvPA-HJPHZGzssMAihQ (headings 84.5 / 95, pitch 5-35: the whole W
#     front, the street-line band "The ATRIUM", both piers with "307"), fNoIGiodfm2xX6zdL87c3A (heading 80: drive B,
#     loggia, S wing ground floor and its steel door), the 301 S Dithridge pano (heading 100: drive A, the N pier,
#     the recessed-face balconies) and LpughK (heading 130: the NW corner); Filmore St 4504 (heading 60), 4536
#     (heading 0) and 4556 (heading 320: the SE corner, garage door, E wing wall); Winthrop St 4541 (heading 185).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +5.5 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "the_atrium", "THE_ATRIUM"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
Z_ROOF, Z_PARAPET, PARAPET_W = MS["Z_ROOF"], MS["Z_PARAPET"], MS["PARAPET_W"]
S_V, N_V, E_U, W_U = MS["S_V"], MS["N_V"], MS["E_U"], MS["W_U"]
REC_U, REC_V0, REC_V1 = MS["REC_U"], MS["REC_V0"], MS["REC_V1"]

OFF, G_W = 0.10, 0.04           # skin plane / glass plane, w outward of the massing wall (0.06 reveal; review
                                # defect 9: 0.04 off the massing face against far-range depth fighting)
BRICK, CONC, METAL = "MAT_BrickRed", "MAT_Concrete", "MAT_MetalPanel"
GLASS, BRONZE = "MAT_GlassDark", "MAT_DarkBronze"

# ---- storeys. Ground ~7.0-7.9 (Filmore 7.05, Dithridge 7.0-7.9, Winthrop 7.9-7.4). Street View (S Dithridge,
# heading 95 pitch 35) counts 7 balcony rows over one window row without balconies over the ground floor, i.e. 9
# storeys: a 2.6 m garage-level ground floor (the drive openings are ~2.2 m clear under the band at 9.6-10.6), floor 2
# at 9.90 whose sill line is the band top, then floors 3-9 at the lidar balcony pitch (rail tops 13.8 .. 30.9 = floor
# + 1.05). OSM says 8 levels; the count is in NOTES.md "Uncertainties".
FLOORS = [9.90] + [12.75 + 2.85 * k for k in range(7)]
ROWS = [(f + 0.75, f + 2.15) for f in FLOORS]
BALC_FLOORS = FLOORS[1:]
BAND_Z = (10.42, 10.60)         # brick soldier band at the floor-2 sill (continues the entrance band line)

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
mat(BRONZE, (0.12, 0.10, 0.08), 0.45, 0.6)                # window frames, rails, doors, drive voids (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # balcony slab soffits, thresholds (shared)
assert all(n in bpy.data.materials for n in (BRICK, METAL, "MAT_RoofMembrane", "MAT_AtriumGlass"))   # massing.py


# ------------------------------------------------------------------ W entrance piers (massing correction)
# Street View straight on (pano uFmbvPA, heading 84.5, the recess spans px 45..1135 = v 98.65..75.80): two square brick
# piers at the street line, "30(7)" at px 790-825 (v 82.3-83.0) and "307" at px 390-440 (v 90.4-91.4). Between them the
# pedestrian loggia (planters, the entrance doors); S of the first pier drive B (to the S wing), N of the second drive A
# (to the N wing); both drives run on into the building. No end piers: the band springs from the wing walls.
for o in list(MCOLL.objects):
    if o.name.startswith("M_EntryPier"):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
EU0, EU1, EZ0, EZ1 = MS["ENTRY"]
PIERS = [(82.25, 83.10), (90.45, 91.30)]
for k, (v0, v1) in enumerate(PIERS):
    MS["box"](f"M_EntryPier{k}", EU0, EU1, v0, v1, MS["z_ground"], EZ0 + 0.05, BRICK, BRICK)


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
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def face(s, pts, nrm, m):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m)

    def quad_w(s, a, b, za0, zb0, za1, zb1, w, m):
        if b - a > 1e-4 and (za1 - za0 > 1e-4 or zb1 - zb0 > 1e-4):
            s.face([(a, w, za0), (b, w, zb0), (b, w, zb1), (a, w, za1)], (0, 1, 0), m)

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


# ================================================================== massing volumes (grid G)
def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


VOLS = [dict(name="Main", ring=MS["U_RING"], z=Z_ROOF, top=Z_PARAPET, kind="main")]
pu0, pu1, pv0, pv1, pz = MS["PH"]
VOLS.append(dict(name="Penthouse", ring=rect(pu0, pu1, pv0, pv1), z=pz, top=pz, kind="roof"))
for nm, u0, u1, v0, v1, zt, m in MS["BOXES"]:
    if m == BRICK:
        VOLS.append(dict(name=nm[2:], ring=rect(u0, u1, v0, v1), z=zt, top=zt, kind="roof"))
VOLS.append(dict(name="EastWing", ring=MS["E_WING"], z=MS["Z_E_WING"], top=MS["Z_E_WING"], kind="low"))


def in_ring(u, v, ring):
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > v) != (y2 > v) and u < (x2 - x1) * (v - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside


def cover_at(u, v, me):
    best = None
    for vol in VOLS:
        if vol is me or not in_ring(u, v, vol["ring"]):
            continue
        if best is None or vol["z"] > best["z"]:
            best = vol
    return best


class Wall:
    """One vertical face of a massing volume, between grid points a and b; outward = right of a->b."""

    def __init__(s, vol, k):
        ring = vol["ring"]
        s.vol, s.k = vol, k
        s.a, s.b = ring[k], ring[(k + 1) % len(ring)]
        (ua, va), (ub, vb) = s.a, s.b
        s.along_u = abs(ub - ua) > abs(vb - va)
        du, dv = ub - ua, vb - va
        L = math.hypot(du, dv)
        s.du, s.dv = du / L, dv / L
        s.nu, s.nv = s.dv, -s.du
        s.side = "E" if s.nu > 0.5 else "W" if s.nu < -0.5 else "N" if s.nv > 0.5 else "S"
        s.line = va if s.along_u else ua
        s.name = f"{vol['name']}_{s.side}{k}"
        s.p0 = Vector((*G(*s.a), 0.0))
        s.p1 = Vector((*G(*s.b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()
        s.holes = []
        s.scuts = set()
        s.zg = min(gz_uv(*s.uv(s.L * f, 1.0)) for f in (0, 0.25, 0.5, 0.75, 1.0)) - 0.30
        s.segs = s._segments()

    def uv(s, sv, w=0.0):
        return s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w

    def s_at(s, q):
        (ua, va), (ub, vb) = s.a, s.b
        if s.along_u:
            return (q - ua) / (ub - ua) * s.L
        return (q - va) / (vb - va) * s.L

    def xy(s, sv, w=0.0):
        return G(*s.uv(sv, w))

    def ground(s, s0=0.0, s1=None, w=1.0, fn=min):
        s1 = s.L if s1 is None else s1
        n = max(2, int(abs(s1 - s0) / 1.0) + 1)
        return fn(gz(*s.xy(s0 + (s1 - s0) * k / (n - 1), w)) for k in range(n))

    def _segments(s):
        cuts = {0.0, s.L}
        for vol in VOLS:
            if vol is s.vol:
                continue
            for (u, v) in vol["ring"]:
                q = u if s.along_u else v
                sq = s.s_at(q)
                if 0 < sq < s.L:
                    cuts.add(sq)
        cuts = sorted(cuts)
        out = []
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-4:
                continue
            cv = cover_at(*s.uv((a + b) / 2, 0.05), s.vol)
            bot = max(s.zg, cv["z"]) if cv is not None else s.zg
            tp = s.vol["top"]
            if tp - bot < 0.02:
                continue
            if out and abs(out[-1][1] - a) < 1e-6 and abs(out[-1][2] - bot) < 1e-4:
                out[-1][1] = b
                continue
            out.append([a, b, bot, tp])
        return out

    def band(s, sv):
        for a, b, bo, tp in s.segs:
            if a - 1e-6 <= sv <= b + 1e-6:
                return bo, tp
        return None

    def fits(s, a, b, z0, z1, below=0.25, above=0.30):
        n = max(2, int((b - a) / 0.3) + 1)
        for k in range(n):
            bd = s.band(a + (b - a) * k / (n - 1))
            if bd is None or bd[0] > z0 - below or bd[1] < z1 + above:
                return False
        return True

    def free(s, a, b, z0, z1, pad=0.3):
        return not any(h[0] - pad < b and h[1] + pad > a and h[2] < z1 + pad and h[3] > z0 - pad for h in s.holes)


# ------------------------------------------------------------------ skin with holes
def build_skin(W, m_of=lambda W, s, z: BRICK):
    segs = [list(sg) for sg in W.segs]
    if not segs:
        return
    if abs(segs[0][0]) < 1e-6:
        segs[0][0] = -OFF
    if abs(segs[-1][1] - W.L) < 1e-6:
        segs[-1][1] = W.L + OFF
    H = W.holes
    sc_cuts = set()
    for (a, b, za, zb) in H:
        sc_cuts |= {a, b}
    for a0, b0, bo, tp in segs:
        cuts = sorted({a0, b0} | {c for c in sc_cuts if a0 < c < b0} | {c for c in W.scuts if a0 < c < b0})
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
                W.mb.quad_w(a, b, z0, z0, z1, z1, OFF, m_of(W, mid, (z0 + z1) / 2))
    for (a, b, za, zb) in H:
        mm = m_of(W, (a + b) / 2, (za + zb) / 2)
        W.mb.rect_s(a, G_W, OFF, za, zb, 1, mm)
        W.mb.rect_s(b, G_W, OFF, za, zb, -1, mm)
        W.mb.rect_z(a, b, G_W, OFF, za, 1, mm)
        W.mb.rect_z(a, b, G_W, OFF, zb, -1, mm)


# ------------------------------------------------------------------ openings
def window(W, sc, width, row, sill=True):
    """punched window: dark glass in a dark bronze frame with a centre meeting stile (horizontal sliders, Street View),
    a brick rowlock sill"""
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    fw, w1 = 0.05, G_W + 0.03
    d = W.db
    d.rect_w(a, b, za, za + fw, w1, 1, BRONZE)
    d.rect_w(a, b, zh - fw, zh, w1, 1, BRONZE)
    d.rect_w(a, a + fw, za + fw, zh - fw, w1, 1, BRONZE)
    d.rect_w(b - fw, b, za + fw, zh - fw, w1, 1, BRONZE)
    d.rect_w(sc - 0.03, sc + 0.03, za + fw, zh - fw, w1 + 0.01, 1, BRONZE)
    if width > 1.3:                               # wider units: a fixed light each side of the slider
        for x in (a + width / 3, b - width / 3):
            d.rect_w(x - 0.025, x + 0.025, za + fw, zh - fw, w1 + 0.005, 1, BRONZE)
    if sill:
        W.mb.box(a - 0.06, b + 0.06, 0.0, OFF + 0.05, za - 0.10, za + 0.01, BRICK, "FTLR")


def patio_door(W, sc, width, fl):
    """sliding glass door onto a balcony, floor to head"""
    za, zh = fl + 0.02, fl + 2.15
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    fw, w1 = 0.06, G_W + 0.03
    d = W.db
    d.rect_w(a, b, zh - fw, zh, w1, 1, BRONZE)
    d.rect_w(a, a + fw, za, zh - fw, w1, 1, BRONZE)
    d.rect_w(b - fw, b, za, zh - fw, w1, 1, BRONZE)
    d.rect_w(sc - 0.035, sc + 0.035, za, zh - fw, w1 + 0.01, 1, BRONZE)
    d.rect_w(a, b, za, za + 0.08, w1, 1, BRONZE)


def door(W, sc, width, zs, height, leaf=BRONZE, transom=0.0, leaves=1):
    """street door: hollow-metal (leaf=BRONZE) or glazed (leaf=GLASS) in a bronze frame, optional transom"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    W.mb.rect_w(a, b, zs, zt, G_W, 1, leaf)
    fw, w1 = 0.07, G_W + 0.04
    d = W.db
    d.rect_w(a, a + fw, zs, zt, w1, 1, BRONZE)
    d.rect_w(b - fw, b, zs, zt, w1, 1, BRONZE)
    d.rect_w(a, b, zt - fw, zt, w1, 1, BRONZE)
    for k in range(1, leaves):
        x = a + (b - a) * k / leaves
        d.rect_w(x - 0.035, x + 0.035, zs, zt, w1, 1, BRONZE)
    if transom:
        d.rect_w(a, b, zt - transom - 0.06, zt - transom, w1, 1, BRONZE)
    if leaf == GLASS:
        d.rect_w(a, b, zs, zs + 0.20, w1, 1, BRONZE)
    W.mb.box(a - 0.10, b + 0.10, 0.0, OFF + 0.30, zs - 0.20, zs, CONC, "FTLR")          # threshold slab
    return zs, zt


def void(W, a, b, zs, zt):
    """drive / passage opening into the building: a dark void plane deep in the reveal"""
    W.holes.append((a, b, zs, zt))
    W.mb.rect_w(a, b, zs, zt, G_W, 1, BRONZE)


def louvre(W, sc, width, z0, z1):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1))
    W.mb.rect_w(a, b, z0, z1, G_W, 1, BRONZE)
    k = 1
    while z0 + k * 0.10 < z1 - 0.02:
        z = z0 + k * 0.10
        W.db.box(a + 0.03, b - 0.03, G_W, G_W + 0.05, z - 0.02, z, METAL, "FT")
        k += 1


def lamp(W, sc, z):
    """small dark wall sconce with a light lens (Street View: beside the loggia doors and on the piers)"""
    d = W.db
    d.box(sc - 0.10, sc + 0.10, OFF, OFF + 0.16, z, z + 0.30, BRONZE, "FTDLR")
    d.box(sc - 0.07, sc + 0.07, OFF + 0.16, OFF + 0.17, z + 0.06, z + 0.24, CONC, "F")


# ------------------------------------------------------------------ balconies
# Projecting balcony stacks (lidar returns 0.65-1.0 m beyond the walls, rail tops floor + 1.05; Street View: a brick
# parapet front on the slab, a thin dark metal rail above it, light concrete soffits). Floors 3-9.
P_FRONT = 0.20                  # brick front thickness


def balcony(W, a, b, P, fl, door_w=1.8, extra_windows=()):
    mb, d = W.mb, W.db
    mb.box(a, b, OFF, P, fl - 0.22, fl, CONC, "TD")                                    # slab (top + soffit)
    mb.box(a, b, P - P_FRONT, P, fl - 0.28, fl + 0.82, BRICK, "FBTDLR")              # brick front
    for x0, x1 in ((a, a + P_FRONT), (b - P_FRONT, b)):                             # brick side cheeks
        mb.box(x0, x1, OFF, P - P_FRONT, fl - 0.22, fl + 0.82, BRICK, "TLR")
        mb.box(x0, x1, OFF, P - P_FRONT, fl - 0.28, fl - 0.22, BRICK, "D")
    zr = fl + 1.05                                                                    # metal rail on top
    d.box(a + 0.02, b - 0.02, P - 0.13, P - 0.07, zr - 0.05, zr, BRONZE, "FBTDLR")
    for side_x in (a + 0.05, b - 0.09):
        d.box(side_x, side_x + 0.04, OFF + 0.05, P - 0.07, zr - 0.05, zr, BRONZE, "TDLRF")
    n = max(2, int((b - a) / 1.6) + 1)
    for k in range(n):
        x = a + 0.06 + (b - a - 0.16) * k / (n - 1)
        d.box(x, x + 0.04, P - 0.12, P - 0.08, fl + 0.82, zr - 0.05, BRONZE, "FBLR")
    sc = (a + b) / 2
    patio_door(W, sc, min(door_w, b - a - 0.7), fl)
    for x in extra_windows:
        if W.free(x - 0.55, x + 0.55, fl + 0.75, fl + 2.15, pad=0.15):
            window(W, x, 1.10, (fl + 0.75, fl + 2.15), sill=False)


def recessed(W, a, b, fl, door_w=1.6, zh=2.40):
    """recessed (inset) balcony bay: a dark opening in the skin from the floor to floor + zh, a patio door at the back
    framed by a dark bronze back plane, a concrete slab lip at the floor line and a thin dark rail across the wall
    plane at floor + 1.05 (review defects 1 and 5). The real recess is ~1.0-1.2 m deep; here it stops at the glass
    plane in front of the lidar-verified massing (the massing is the shadow / collider source and stays solid), so the
    bay reads as a dark void with a slab and rail, like the Street View voids between the projecting balconies."""
    mb, d = W.mb, W.db
    z0, z1 = fl, fl + zh
    W.holes.append((a, b, z0, z1))
    dw = min(door_w, b - a - 0.40)
    sc = (a + b) / 2
    da, db_ = sc - dw / 2, sc + dw / 2
    dz1 = fl + 2.15
    mb.rect_w(da, db_, fl + 0.02, dz1, G_W, 1, GLASS)                                   # patio door glass
    mb.rect_w(a, da, z0, z1, G_W, 1, BRONZE)                                            # dark back plane
    mb.rect_w(db_, b, z0, z1, G_W, 1, BRONZE)
    mb.rect_w(da, db_, dz1, z1, G_W, 1, BRONZE)
    mb.rect_w(da, db_, z0, fl + 0.02, G_W, 1, CONC)
    fw, w1 = 0.06, G_W + 0.03                                                           # door frame
    d.rect_w(da, db_, dz1 - fw, dz1, w1, 1, BRONZE)
    d.rect_w(da, da + fw, fl + 0.02, dz1 - fw, w1, 1, BRONZE)
    d.rect_w(db_ - fw, db_, fl + 0.02, dz1 - fw, w1, 1, BRONZE)
    d.rect_w(sc - 0.035, sc + 0.035, fl + 0.02, dz1 - fw, w1 + 0.01, 1, BRONZE)
    mb.box(a - 0.05, b + 0.05, OFF, OFF + 0.12, fl - 0.20, fl + 0.01, CONC, "FTDLR")    # slab lip
    mb.rect_z(a, b, G_W, OFF, fl + 0.01, 1, CONC)                                       # slab top in the reveal
    zr = fl + 1.05                                                                      # rail across the opening
    d.box(a + 0.02, b - 0.02, OFF + 0.02, OFF + 0.08, zr - 0.05, zr, BRONZE, "FBTDLR")
    d.box(a + 0.02, b - 0.02, OFF + 0.03, OFF + 0.07, fl + 0.12, fl + 0.16, BRONZE, "FBTD")
    n = max(2, int((b - a) / 1.2) + 1)
    for k in range(n):
        x = a + 0.04 + (b - a - 0.12) * k / (n - 1)
        d.box(x, x + 0.04, OFF + 0.03, OFF + 0.07, fl + 0.01, zr - 0.05, BRONZE, "FBLR")


def stack(W, q0, q1, P, units=1, door_w=1.8, extra=None, gap=0.6, stagger=False):
    """balcony stack of `units` bays on every balcony floor. stagger=True (review defect 1, S and N faces): the bays
    alternate floor by floor between a projecting balcony and a recessed dark balcony, so the stack reads as the
    checkerboard in Street View 4536 / 4556 Filmore and 4541 Winthrop (one floor projects the outer bays, the next
    the bay(s) between them)."""
    s0, s1 = sorted((W.s_at(q0), W.s_at(q1)))
    s0, s1 = max(s0, 0.0), min(s1, W.L)
    bw = (s1 - s0 - (units - 1) * gap) / units
    for i in range(units):
        a = s0 + i * (bw + gap)
        b = a + bw
        ex = [(a + b) / 2 + e for e in (extra or ())]
        for k, fl in enumerate(BALC_FLOORS):
            if stagger and (i + k) % 2:
                recessed(W, a + 0.15, b - 0.15, fl, door_w)
            else:
                balcony(W, a, b, P, fl, door_w, ex)
    W.stack_ranges.append((s0, s1))


def auto_windows(W, rows, width=1.10, spacing=3.0, margin=0.9):
    for row in rows:
        run, runs = None, []
        n = max(2, int(W.L / 0.25) + 1)
        for k in range(n):
            sv = W.L * k / (n - 1)
            ok = W.fits(sv - 0.01, sv + 0.01, *row)
            if ok and run is None:
                run = sv
            if (not ok or k == n - 1) and run is not None:
                runs.append((run, sv if ok else W.L * (k - 1) / (n - 1)))
                run = None
        for A, B in runs:
            span = B - A - 2 * margin - width
            if span < -1e-6:
                continue
            cnt = int(span / spacing + 1e-6) + 1
            step = span / (cnt - 1) if cnt > 1 else 0
            for j in range(cnt):
                sc = A + margin + width / 2 + (j * step if cnt > 1 else span / 2)
                if not W.fits(sc - width / 2, sc + width / 2, *row):
                    continue
                if W.ground(sc - width / 2 - 0.2, sc + width / 2 + 0.2, w=0.6, fn=max) > row[0] - 0.30:
                    continue
                if not W.free(sc - width / 2, sc + width / 2, row[0], row[1]):
                    continue
                window(W, sc, width, row)


# ================================================================== build every face
WALLS = []
for vol in VOLS:
    for k in range(len(vol["ring"])):
        W = Wall(vol, k)
        if W.segs:
            W.stack_ranges = []
            WALLS.append(W)
BY = {(W.vol["name"], W.k): W for W in WALLS}
DONE = set()


def zdoor(W, sc, hw=0.6):
    return W.ground(sc - hw, sc + hw, w=0.8, fn=max) + 0.02


# ---- U_RING edges: 0 S (Filmore), 1 E (service drive), 2 N (Winthrop), 3 W of the N wing, 4 recess side (N wing,
# faces S), 5 recessed W face, 6 recess side (S wing, faces N), 7 W of the S wing.
WS, WE, WN = BY[("Main", 0)], BY[("Main", 1)], BY[("Main", 2)]
WW_N, WR_N, WR, WR_S, WW_S = (BY[("Main", k)] for k in (3, 4, 5, 6, 7))

# ---------------------------------------------------------------- W wing ends (S Dithridge): one continuous balcony
# across each wing end per floor (Street View heading 84.5 / 95), a slider door and two windows behind it; floor 2
# (no balcony) has two tall windows. Ground floor plain brick; the S wing has a steel service door near the SW corner
# (pano fNoIG heading 80, px 1245-1300).
for W in (WW_S, WW_N):
    stack(W, W.a[1], W.b[1], 0.75, units=1, door_w=2.4, extra=(-3.6, 3.6))
    # review defect 3: two tall narrow double casements on floor 2 (uFmbvPA headings 115 / 84.5), at L/2 - 2.0 and
    # L/2 + 1.0 measured from the recess side (s = 0 on WW_S, s = L on WW_N), plain brick to the outer corner
    for x in (W.L / 2 - 2.0, W.L / 2 + 1.0):
        window(W, x if W is WW_S else W.L - x, 0.80, (10.55, 12.05))
door(WW_S, WW_S.s_at(67.2), 1.00, zdoor(WW_S, WW_S.s_at(67.2)), 2.25)
lamp(WW_S, WW_S.s_at(67.2) + 0.9, 9.20)

# ---------------------------------------------------------------- recessed W face (behind the court): balconies on
# v 88..97 (lidar to u -397.5, ~1.0 m), windows elsewhere; at grade the two drive passages and the glazed lobby doors
# in the loggia between them, with a sconce each side.
stack(WR, 97.0, 88.0, 1.00, units=2, door_w=1.8)
zc = WR.ground(w=1.0, fn=max)
for v0, v1 in ((76.40, 81.70), (91.90, 98.05)):                 # drive B (S) / drive A (N)
    a, b = sorted((WR.s_at(v0), WR.s_at(v1)))
    void(WR, a, b, WR.ground(a, b, w=1.0, fn=min) - 0.05, 9.55)
LOBBY_V = 86.70
sc = WR.s_at(LOBBY_V)
zl = zdoor(WR, sc, 1.4)
door(WR, sc, 1.90, zl, 2.40, leaf=GLASS, transom=0.45, leaves=2)
for x in (sc - 1.45, sc + 1.45):                                  # glazed sidelights
    window(WR, x, 0.70, (zl + 0.25, zl + 2.40), sill=False)
for x in (sc - 2.15, sc + 2.15):
    lamp(WR, x, zl + 2.0)
louvre(WR, WR.s_at(83.4), 0.6, zl + 0.3, zl + 1.2)                 # intercom / meter panel beside the doors

# ---------------------------------------------------------------- S face (Filmore St): two balcony stacks (lidar
# u -391.5..-377.5 and -361..-350, out to v 63.5-63.7) of paired boxes (pano 4536 heading 0); punched windows on a
# ~3 m rhythm elsewhere; ground floor: louvre grilles in the W part, a steel door and the dark overhead garage door at
# the E end (pano 4556 heading 320).
stack(WS, -391.5, -377.5, 0.70, units=4, door_w=1.6, stagger=True)
stack(WS, -361.0, -350.0, 0.70, units=3, door_w=1.6, stagger=True)
# review defect 2: a row of small high windows along the W half of the ground floor (S 3D oblique; 4536 Filmore:
# 1.6-2.4 m above the sidewalk), one low louvre at u -366, and two open bays with guard rails under the E stack
# (a parked car visible inside; 4536 Filmore)
for u in [-390.0 + 3.0 * k for k in range(8)]:
    sc = WS.s_at(u)
    zl = WS.ground(sc - 0.8, sc + 0.8, w=0.8, fn=max)
    window(WS, sc, 1.20, (zl + 1.6, zl + 2.4))
sc = WS.s_at(-366.0)
zl = WS.ground(sc - 0.6, sc + 0.6, w=0.8, fn=max)
louvre(WS, sc, 0.80, zl + 0.2, zl + 1.2)
for u0, u1 in ((-363.0, -360.8), (-359.8, -357.6)):
    a, b = WS.s_at(u0), WS.s_at(u1)
    zl = WS.ground(a, b, w=0.8, fn=max)
    zv = WS.ground(a, b, w=1.0, fn=min) - 0.05
    void(WS, a, b, zv, zl + 2.30)
    WS.mb.box(a - 0.02, b + 0.02, OFF - 0.02, OFF + 0.02, zl - 0.30, zl + 0.02, CONC, "FT")     # curb at the sill
    WS.db.box(a + 0.03, b - 0.03, OFF - 0.06, OFF - 0.01, zl + 0.95, zl + 1.00, BRONZE, "FBTDLR")  # guard rail
    WS.db.box(a + 0.03, b - 0.03, OFF - 0.06, OFF - 0.01, zl + 0.45, zl + 0.50, BRONZE, "FBTDLR")
    for x in (a + 0.03, (a + b) / 2 - 0.02, b - 0.07):
        WS.db.box(x, x + 0.04, OFF - 0.06, OFF - 0.01, zl + 0.02, zl + 0.95, BRONZE, "FBLR")
sc = WS.s_at(-353.4)
door(WS, sc, 1.00, zdoor(WS, sc), 2.25)
lamp(WS, sc + 0.85, 9.30)
a, b = WS.s_at(-350.6), WS.s_at(-344.6)
zgd = WS.ground(a, b, w=0.8, fn=max) + 0.02
WS.holes.append((a, b, zgd, zgd + 2.60))
WS.mb.rect_w(a, b, zgd, zgd + 2.60, G_W, 1, BRONZE)         # dark overhead door (pano 4556)
for k in range(1, 9):                                              # overhead door panel joints
    z = zgd + k * 2.60 / 9
    WS.db.box(a + 0.05, b - 0.05, G_W, G_W + 0.03, z - 0.02, z, METAL, "FT")
WS.mb.box(a - 0.05, b + 0.05, 0.0, OFF + 0.02, zgd + 2.60, zgd + 2.80, CONC, "FDLR")   # steel lintel

# ---------------------------------------------------------------- N face (Winthrop St): balcony stacks mirroring the
# S face (lidar u -391.5..-377.5 and -364..-349 out to v 111.0) and a short run at the NW corner (u -399.5..-396);
# ground floor: steel doors near the middle and near the W end, a louvre (pano 4541 heading 185).
stack(WN, -391.5, -377.5, 0.85, units=4, door_w=1.6, stagger=True)
stack(WN, -364.0, -349.0, 0.85, units=4, door_w=1.6, stagger=True)
stack(WN, -399.5, -396.0, 0.85, units=1, door_w=1.6)
for u in (-369.0, -397.6):
    sc = WN.s_at(u)
    door(WN, sc, 1.00, zdoor(WN, sc), 2.25)
    lamp(WN, sc - 0.85, zdoor(WN, sc) + 2.10)
louvre(WN, WN.s_at(-375.5), 0.80, 8.30, 9.20)

# ---------------------------------------------------------------- recess side walls: one window column each
for W in (WR_N, WR_S):
    for row in ROWS:
        window(W, W.L / 2 + (0.35 if W is WR_N else -0.35), 1.10, row)

# ---------------------------------------------------------------- E face: two vertical columns of recessed balconies,
# 1.2 m wide, shifted +-0.45 m floor by floor to give the staggered read (review defect 5; 4556 Filmore heading 305),
# floors 3-9
for k, fl in enumerate(BALC_FLOORS):
    for v in (80.0, 95.0):
        sc = WE.s_at(v) + (0.45 if k % 2 else -0.45)
        recessed(WE, sc - 0.60, sc + 0.60, fl, door_w=0.80)

# ---------------------------------------------------------------- every face: the remaining window rhythm (the W
# wing ends keep only their explicit floor-2 pair, defect 3)
for W in WALLS:
    kind = W.vol["kind"]
    if kind == "main" and W not in (WR_N, WR_S):
        auto_windows(W, ROWS[1:] if W in (WW_S, WW_N) else ROWS, width=1.10, spacing=3.0)

# ---------------------------------------------------------------- E wing (one storey, brick, flat roof at 10.6):
# a steel door on its S end (pano 4556 heading 320) and two on the drive side with louvres
EW = [W for W in WALLS if W.vol["name"] == "EastWing"]
for W in EW:
    if W.side == "S":
        sc = W.L / 2
        door(W, sc, 1.00, zdoor(W, sc), 2.25)
    elif W.side == "E" and W.L > 20:
        for f in (0.30, 0.70):
            sc = W.L * f
            door(W, sc, 1.00, zdoor(W, sc), 2.25)
            louvre(W, sc + 2.2, 1.20, zdoor(W, sc) + 1.2, zdoor(W, sc) + 2.2)

# ---------------------------------------------------------------- rooftop penthouses: steel doors, louvres
for W in WALLS:
    if W.vol["kind"] != "roof":
        continue
    nm = W.vol["name"]
    if nm == "PenthouseS" and W.side == "S":          # StairSE is now a metal unit, no door (defect 6)
        door(W, W.L / 2, 0.95, Z_ROOF + 0.05, 2.10)
    if nm == "Penthouse" and W.side in "EW" and W.L > 4:
        louvre(W, W.L / 2, 1.6, W.vol["top"] - 2.2, W.vol["top"] - 1.0)

# ---------------------------------------------------------------- build the skins
for W in WALLS:
    build_skin(W)

# ---------------------------------------------------------------- soldier band at the floor-2 sill line (all main
# faces; Street View: a dark course level with the top of the entrance band)
for W in WALLS:
    if W.vol["kind"] != "main":
        continue
    for a0, b0, bo, tp in W.segs:
        if bo > BAND_Z[0] - 0.05:
            continue
        a = -OFF - 0.03 if a0 < 1e-6 else a0
        b = W.L + OFF + 0.03 if b0 > W.L - 1e-6 else b0
        cuts = [a, b]
        for h in W.holes:
            if h[2] < BAND_Z[1] and h[3] > BAND_Z[0] and h[1] > a and h[0] < b:
                cuts += [h[0], h[1]]
        cuts = sorted(cuts)
        for x0, x1 in zip(cuts[::2], cuts[1::2]):
            W.db.box(x0, x1, OFF, OFF + 0.03, BAND_Z[0], BAND_Z[1], BRICK, "FTD")

for W in WALLS:
    put(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}", W.M)
    put(W.db, f"F_{W.name}_detail", "WINDOW_DETAIL", W.M, collide=False)


# ================================================================== W entrance band, piers, signs, planters
def gxyz(u, v, z):
    return Vector((*G(u, v), z))


NU = Vector((MS["_c"], MS["_s"], 0))
NV = Vector((-MS["_s"], MS["_c"], 0))


def gbox(u0, u1, v0, v1, z0, z1, m, mb, sides="SNEWTD"):
    P = {k: gxyz(u, v, 0) for k, (u, v) in {"a": (u0, v0), "b": (u1, v0), "c": (u1, v1), "d": (u0, v1)}.items()}

    def q(p, z):
        return Vector((p.x, p.y, z))
    if "T" in sides: mb.face_xyz([q(P["a"], z1), q(P["b"], z1), q(P["c"], z1), q(P["d"], z1)], Vector((0, 0, 1)), m)
    if "D" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["c"], z0), q(P["d"], z0)], Vector((0, 0, -1)), m)
    if "S" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["b"], z1), q(P["a"], z1)], -NV, m)
    if "N" in sides: mb.face_xyz([q(P["d"], z0), q(P["c"], z0), q(P["c"], z1), q(P["d"], z1)], NV, m)
    if "W" in sides: mb.face_xyz([q(P["a"], z0), q(P["d"], z0), q(P["d"], z1), q(P["a"], z1)], -NU, m)
    if "E" in sides: mb.face_xyz([q(P["b"], z0), q(P["c"], z0), q(P["c"], z1), q(P["b"], z1)], NU, m)


en = MB()
# metal coping cap on the entrance band, a concrete soffit under it, base courses on the piers
gbox(EU0 - 0.04, EU1 + 0.04, REC_V0, REC_V1, EZ1, EZ1 + 0.06, METAL, en, "TWE")
gbox(EU0, EU1, REC_V0, REC_V1, EZ0 - 0.02, EZ0, CONC, en, "D")
for v0, v1 in PIERS:
    zp = gz_uv(EU0 - 0.3, (v0 + v1) / 2)
    gbox(EU0 - 0.05, EU1 + 0.05, v0 - 0.05, v1 + 0.05, zp - 0.20, zp + 0.25, CONC, en, "SNEWT")
# lamps on the inner (court) faces of the piers
for v0, v1 in PIERS:
    vc = (v0 + v1) / 2
    zp = gz_uv(EU1 + 0.3, vc)                       # review defect 4: fixtures near the pier top (~2.0 m up)
    zl0 = min(zp + 1.90, EZ0 - 0.30)
    gbox(EU1, EU1 + 0.16, vc - 0.10, vc + 0.10, zl0, zl0 + 0.25, BRONZE, en, "SNETD")
# large planters in the loggia (Street View: four dark round pots with shrubs; boxes here)
def pot(uc, vc, z0, r0, r1, h, m, mb, n=8):
    """n-sided tapered pot (round planters, Street View)"""
    B = [gxyz(uc + r0 * math.cos(2 * math.pi * (k + 0.5) / n), vc + r0 * math.sin(2 * math.pi * (k + 0.5) / n), z0)
         for k in range(n)]
    T = [gxyz(uc + r1 * math.cos(2 * math.pi * (k + 0.5) / n), vc + r1 * math.sin(2 * math.pi * (k + 0.5) / n), z0 + h)
         for k in range(n)]
    c = gxyz(uc, vc, z0)
    for k in range(n):
        j = (k + 1) % n
        mid = (B[k] + B[j]) / 2 - c
        mb.face_xyz([B[k], B[j], T[j], T[k]], Vector((mid.x, mid.y, 0)), m)
    mb.face_xyz(T, Vector((0, 0, 1)), m)


for vc in (84.1, 85.4, 88.3, 89.6):
    zp = gz_uv(-398.4, vc)
    pot(-398.4, vc, zp, 0.36, 0.46, 0.80, BRONZE, en)                                  # dark round pot
    pot(-398.4, vc, zp + 0.80, 0.42, 0.30, 0.65, "MAT_RoofMembraneDark", en, n=6)      # clipped shrub
ob = bpy.data.objects.new("F_Entrance_detail", en.mesh("F_Entrance_detail"))
coll("ENTRANCE_DETAIL").objects.link(ob)
ob["cm_collide"] = 0


def sign(name, text, u, v0, v1, z0, z1, m=BRICK):
    """flat panel just proud of a W-facing face at u (outward = -u); the runtime draws the wording"""
    sm = MB()
    gbox(u - 0.02, u, v0, v1, z0, z1, m, sm, "WNSTD")
    ob = bpy.data.objects.new(name, sm.mesh(name))
    coll("SIGN_DETAIL").objects.link(ob)
    ob["text"] = text
    ob["cm_collide"] = 0
    return ob


# "The ATRIUM" in raised light capitals (small "The") across the band, over drive B / the S pier (pano uFmbvPA
# heading 84.5: px ~800-915 -> v 80.4..82.8; fNoIG zoom); "307" on the street face of both piers (~1.4 m up).
sign("SIGN_1", "The ATRIUM", EU0, 80.30, 83.00, 9.88, 10.32)
for i, (v0, v1) in enumerate(PIERS):
    zp = gz_uv(EU0 - 0.3, (v0 + v1) / 2)
    sign(f"SIGN_{i + 2}", "307", EU0, v0 + 0.15, v1 - 0.15, zp + 1.25, zp + 1.50, CONC)


# ================================================================== copings and roof
cp = MB()
for i, W in enumerate(WALLS):
    dz = 0.004 * (i % 2)
    M = W.M
    kind = W.vol["kind"]
    pw = PARAPET_W if kind == "main" else 0.25
    h = 0.14
    for a, b, bo, tp in W.segs:
        if a < 1e-6:
            a = -(OFF + 0.05)
        if b > W.L - 1e-6:
            b = W.L + OFF + 0.05
        z = tp + 0.06 + dz
        ov = OFF + 0.05

        def P(s_, w_, z_):
            return M @ V(s_, w_, z_)
        cp.face_xyz([P(a, -pw, z), P(b, -pw, z), P(b, ov, z), P(a, ov, z)], (0, 0, 1), METAL)
        cp.face_xyz([P(a, ov, z - h), P(b, ov, z - h), P(b, ov, z), P(a, ov, z)], tuple(W.n), METAL)
        cp.face_xyz([P(a, OFF, z - h), P(b, OFF, z - h), P(b, ov, z - h), P(a, ov, z - h)], (0, 0, -1), METAL)
        if kind == "main":
            cp.face_xyz([P(a, -pw, tp), P(b, -pw, tp), P(b, -pw, z), P(a, -pw, z)], tuple(-W.n), METAL)
ob = bpy.data.objects.new("F_Coping", cp.mesh("F_Coping"))
coll("ROOFS").objects.link(ob)

rt = MB()
# atrium A-frame glazing: light aluminium glazing bars, ~11 panes per slope (review defect 7: top-down / W oblique),
# a ridge cap and eave rails
SKY_U0, SKY_U1, SKY_HW = MS["SKY_U0"], MS["SKY_U1"], MS["SKY_HW"]
ZE, ZR = MS["Z_SKY_EAVE"], MS["Z_SKY_RIDGE"]
nb = 11
for vc in MS["SKY_V"]:
    for sg in (-1, 1):
        ve = vc + sg * SKY_HW
        for k in range(nb + 1):
            u = SKY_U0 + 0.05 + (SKY_U1 - SKY_U0 - 0.10) * k / nb
            if MS["PH"][0] - 0.1 < u < MS["PH"][1] + 0.1 and vc < MS["PH"][3] + 0.5:
                continue                                           # row 1 runs into the penthouse
            rt.face_xyz([gxyz(u - 0.03, ve, ZE + 0.02), gxyz(u + 0.03, ve, ZE + 0.02),
                         gxyz(u + 0.03, vc, ZR + 0.02), gxyz(u - 0.03, vc, ZR + 0.02)],
                        Vector((0, 0, 1)) + NV * (sg * (ZR - ZE) / SKY_HW), METAL)
        gbox(SKY_U0, SKY_U1, min(ve, ve - sg * 0.06), max(ve, ve - sg * 0.06), ZE - 0.02, ZE + 0.04, METAL, rt, "SNT")
    gbox(SKY_U0, SKY_U1, vc - 0.06, vc + 0.06, ZR - 0.01, ZR + 0.05, METAL, rt, "SNT")
# review defect 6: fan grilles on the SE mechanical unit (2, on its larger lower top) and on the N condenser (4)
for uc, vc, zt, r in ((-365.0, 71.95, 38.05, 0.75), (-362.6, 71.95, 38.05, 0.75),
                      (-372.2, 99.70, 37.33, 0.60), (-369.3, 99.70, 37.33, 0.60),
                      (-372.2, 101.10, 37.33, 0.60), (-369.3, 101.10, 37.33, 0.60)):
    pot(uc, vc, zt, r, r, 0.05, BRONZE, rt)
# small rooftop vents / exhaust caps on the membrane (Google 3D: scattered small units)
for u, v in ((-395.0, 68.0), (-350.0, 68.5), (-394.0, 106.0), (-349.0, 106.5), (-360.0, 105.5), (-383.0, 105.0),
             (-391.0, 86.0), (-348.5, 86.0)):
    gbox(u - 0.30, u + 0.30, v - 0.30, v + 0.30, Z_ROOF, Z_ROOF + 0.60, METAL, rt, "SNEWT")
# roof hatch frames on the curb box and the penthouse roof
gbox(-370.0, -368.2, 75.0, 76.4, MS["PH"][4], MS["PH"][4] + 0.25, METAL, rt, "SNEWT")
ob = bpy.data.objects.new("F_Roof_detail", rt.mesh("F_Roof_detail"))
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
    print("FACE", W.name, round(W.line, 2), "L", round(W.L, 2), "zg", round(W.zg, 2), "holes", len(W.holes),
          [(round(a, 2), round(b, 2), round(bo, 2), round(tp, 2)) for a, b, bo, tp in W.segs])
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
