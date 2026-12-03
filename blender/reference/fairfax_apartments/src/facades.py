# Fairfax Apartments (4614 Fifth Ave, OSM way/152567349) + Annex (4630 Fifth Ave, way/172944551): facades and roofs.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fairfax_apartments.blend \
#       --python blender/reference/fairfax_apartments/src/facades.py
# 1. re-execs massing.py (rebuilds FAIRFAX_APARTMENTS_MASSING; no verify / save) and replaces its three block-step
#    pavilion gables with curvilinear Jacobethan gables + finials, 2. rebuilds every other child collection of
#    FAIRFAX_APARTMENTS, 3. box UVs, 4. lidar check, save.
#
# Method (as greek_house_27630030): every vertical face of every massing volume is clipped against the others; each
# exposed band gets a skin OFF proud of the massing with recessed openings, so the massing stays the shadow / collider
# source and the roof fit is unchanged. The skin material is chosen per (s, z) cell (limestone base / quoined bays /
# centre window stack vs brick).
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026, Fifth Ave: pano GXSruw2IVyYRTLgaJ_wUKg (40.4470201, -79.948117; ~u -199, v 245) headings
#     174 (pitch 12 / 35) and 225: the centre pavilion, Tudor-arch entrance, base and upper floors; pano
#     -txXJE4Ww2csMvnI3-7H-A (40.4469636, -79.948586; ~u -239) heading 125: the NW corner, W end face, quoins;
#     pano hW__d8y9s4OfFJ8tTnnMmw (40.4470382, -79.9478976; ~u -181) heading 130: the E end of the front, the base
#     (basement grilles, carved spandrel panels, 6-over-6 white sashes) and the annex beyond.
#   Google Maps 3D (massing pass): gables, roof. Review fixes (REVIEW.md): fire escapes on the wing S end faces (Henry St
#   pano xbjQq08J), annex front (pano ikAouDoT), no annex entry pavilion (a shrub).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +5.55 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "fairfax_apartments", "FAIRFAX_APARTMENTS"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
Z_ROOF, Z_PARAPET, N_V = MS["Z_ROOF"], MS["Z_PARAPET"], MS["N_V"]
U_W, U_E = MS["U_W"], MS["U_E"]
UC = -203.04                                       # symmetry axis of the front (lidar plan)

OFF, G_W = 0.10, 0.02           # skin plane / glass plane, w outward of the massing wall (0.08 reveal)
BRICK, BRICK_AX, STONE = "MAT_BrickBrown", "MAT_BrickRed", "MAT_Limestone"
GLASS, BRONZE, WHITE, METAL = "MAT_GlassDark", "MAT_DarkBronze", "MAT_WhitePanel", "MAT_MetalPanel"

# ---- storeys (main block). Fifth Ave sidewalk 6.96; roof 35.56; 9 storeys (Street View: ground + 2nd floor in the
# limestone base, stringcourse, 7 brick floors, a thin band under the top storey). Ground storey ~4.2 m, then 3.04 m.
PLINTH_FRONT = 8.00             # stone plinth with the basement grilles, ~1 m above the sidewalk
R_G = (8.10, 10.35)             # ground-floor windows
R_2 = (11.95, 13.75)            # 2nd floor (still in the stone base)
SC_Z = (14.05, 14.40)           # stringcourse above the base
BASES = [14.25 + 3.04 * k for k in range(7)]       # floors 3..9
R_UP = [(b + 0.85, b + 2.50) for b in BASES]
TOPBAND_Z = (32.28, 32.44)      # thin band under the top storey
CORNICE_Z = (35.62, 35.84)      # stone band at the roof line
ROWS_MAIN = [R_G, R_2] + R_UP
FLOOR_Z = [11.20] + BASES       # fire-escape platform levels (floors 2..9)
# ---- annex: 3 storeys, ground 6.45 (Fifth Ave end) -> 4.35 (rear), roof 14.84
ROWS_AX = [(7.55, 9.05), (10.30, 11.80), (13.05, 14.35)]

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
mat(BRONZE, (0.12, 0.10, 0.08), 0.45, 0.6)                # lanterns, AC sleeves, grilles, fire escapes, plaques (shared)
mat(WHITE, (0.88, 0.88, 0.85), 0.6)                       # white painted sashes / muntins (shared)
assert all(n in bpy.data.materials for n in (BRICK, BRICK_AX, STONE, METAL, "MAT_RoofMembrane"))   # from massing.py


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


def put(mb, name, cname, M=None, collide=True, target=None):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    (target or coll(cname)).objects.link(ob)
    if M is not None:
        ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


# ================================================================== curvilinear pavilion gables (replace the massing
# block steps). Lidar per 0.5 m slice (massing.py GABLES): W u -230.2..-220.9 shoulders 38.3-38.9, peak 39.15; C
# u -207.5..-199.3 shoulders ~39.0, peak 40.12; E u -185.8..-176.3 shoulders 38.3-38.8, peak 39.07; finials 39.0-39.1
# at both ends. Street View (heading 174, pitch 35): shaped stone gables, a pedestal + finial at each end, S-curved
# (ogee) flanks rising to a small round-topped crest; the centre one carries a carved panel.
for o in list(MCOLL.objects):
    if o.name.startswith("M_Gable"):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)

GABLES = [  # (name, centre u, half width, shoulder z, crest z, peak z, finial top z)
    ("M_GableW", -225.55, 4.70, 38.30, 38.80, 39.15, 39.30),
    ("M_GableC", -203.30, 4.10, 38.90, 39.55, 40.10, 39.35),
    ("M_GableE", -181.05, 4.70, 38.30, 38.80, 39.05, 39.30),
]
GV0, GV1 = N_V - 0.60, N_V + OFF + 0.04


def gable_profile(hw, z0, zs, zc, zp):
    half = [(hw, z0), (hw, zs), (hw - 0.55, zs)]
    x0, x1 = hw - 0.55, 0.75
    for k in range(1, 7):                          # ogee flank: smoothstep rise from the shoulder to the crest
        t = k / 6
        half.append((x0 + (x1 - x0) * t, zs + (zc - zs) * (3 * t * t - 2 * t ** 3)))
    for k in range(1, 5):                          # round-topped crest
        a = math.pi / 2 * k / 4
        half.append((x1 * math.cos(a), zc + (zp - zc) * math.sin(a)))
    left = [(-x, z) for x, z in reversed(half[:-1])]
    return half + left


gb = MB()
for nm, uc, hw, zs, zc, zp, zf in GABLES:
    z0 = Z_PARAPET - 0.30
    prof = gable_profile(hw, z0, zs, zc, zp)
    # dedupe the mirrored apex
    pts = []
    for p in prof:
        if not pts or (abs(p[0] - pts[-1][0]) > 1e-6 or abs(p[1] - pts[-1][1]) > 1e-6):
            pts.append(p)
    if abs(pts[0][0] - pts[-1][0]) < 1e-6 and abs(pts[0][1] - pts[-1][1]) < 1e-6:
        pts.pop()
    nu = Vector((MS["_c"], MS["_s"], 0))
    nv = Vector((-MS["_s"], MS["_c"], 0))
    F = [Vector((*G(uc + x, GV1), z)) for x, z in pts]
    B = [Vector((*G(uc + x, GV0), z)) for x, z in pts]
    gb.face_xyz(F, nv, STONE)
    gb.face_xyz(B, -nv, STONE)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        (xa, za), (xb, zb) = pts[i], pts[j]
        # outward normal of the 2D edge: the profile runs CCW in (x east, z up), so outward = (dz, -dx)
        nrm = nu * (zb - za) - Vector((0, 0, 1)) * (xb - xa)
        gb.face_xyz([F[i], F[j], B[j], B[i]], nrm, STONE)
    # finials: square pedestal over each shoulder, then a tapered obelisk
    for sgn in (-1, 1):
        fu = uc + sgn * (hw - 0.27)
        for (h0, h1, r0, r1) in ((zs, zs + 0.30, 0.30, 0.30), (zs + 0.30, zf, 0.20, 0.06)):
            vc = (GV0 + GV1) / 2
            P0 = [Vector((*G(fu + du, vc + dv), h0)) for du, dv in ((-r0, -r0), (r0, -r0), (r0, r0), (-r0, r0))]
            P1 = [Vector((*G(fu + du, vc + dv), h1)) for du, dv in ((-r1, -r1), (r1, -r1), (r1, r1), (-r1, r1))]
            for i in range(4):
                j = (i + 1) % 4
                mid = (P0[i] + P0[j]) / 2 - Vector((*G(fu, vc), h0))
                gb.face_xyz([P0[i], P0[j], P1[j], P1[i]], Vector((mid.x, mid.y, 0)), STONE)
            gb.face_xyz(P1, Vector((0, 0, 1)), STONE)
ob = bpy.data.objects.new("M_Gables", gb.mesh("M_Gables"))
MCOLL.objects.link(ob)


# ================================================================== massing volumes (grid G)
def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


VOLS = [dict(name="Main", ring=MS["U_RING"], z=Z_ROOF, top=Z_PARAPET, kind="main")]
VOLS.append(dict(name="PhW", ring=MS["PH_W"], z=MS["PH_W_TOP"], top=MS["PH_W_TOP"], kind="roof"))
pu0, pu1, pv0, pv1, pz = MS["PH_E"]
VOLS.append(dict(name="PhE", ring=rect(pu0, pu1, pv0, pv1), z=pz, top=pz, kind="roof"))
for nm, u0, u1, v0, v1, zt, m in MS["BOXES"]:
    if m == BRICK:
        VOLS.append(dict(name=nm[2:], ring=rect(u0, u1, v0, v1), z=zt, top=zt, kind="roof"))
au0, au1, av0, av1 = MS["AX"]
VOLS.append(dict(name="Annex", ring=rect(au0, au1, av0, av1), z=MS["Z_AX_ROOF"], top=MS["Z_AX_PARAPET"], kind="annex"))
for nm, u0, u1, v0, v1, zt in MS["LOW_BOXES"]:
    VOLS.append(dict(name=nm[2:], ring=rect(u0, u1, v0, v1), z=zt, top=zt, kind="low"))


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
        n = max(2, int((s1 - s0) / 1.0) + 1)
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


# ------------------------------------------------------------------ skin with holes, material per (s, z) cell
def build_skin(W, m_of, zcuts=()):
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
                zs = [z0] + [c for c in zcuts if z0 < c < z1] + [z1]
                for za, zb in zip(zs, zs[1:]):
                    W.mb.quad_w(a, b, za, za, zb, zb, OFF, m_of(W, mid, (za + zb) / 2))
    for (a, b, za, zb) in H:
        mm = m_of(W, (a + b) / 2, (za + zb) / 2)
        W.mb.rect_s(a, G_W, OFF, za, zb, 1, mm)
        W.mb.rect_s(b, G_W, OFF, za, zb, -1, mm)
        W.mb.rect_z(a, b, G_W, OFF, za, 1, mm)
        W.mb.rect_z(a, b, G_W, OFF, zb, -1, mm)


# ------------------------------------------------------------------ windows
def sash(W, a, b, za, zh, muntins):
    """white painted double-hung sash: frame, meeting rail; optional 6-over-1 muntins (front faces: a 3 x 2 grid in
    the upper sash, a single pane below; review defect 5)"""
    w1 = G_W + 0.035
    fw = 0.055
    zm = (za + zh) / 2
    db = W.db
    db.rect_w(a, b, za, za + fw, w1, 1, WHITE)
    db.rect_w(a, b, zh - fw, zh, w1, 1, WHITE)
    db.rect_w(a, a + fw, za + fw, zh - fw, w1, 1, WHITE)
    db.rect_w(b - fw, b, za + fw, zh - fw, w1, 1, WHITE)
    db.rect_w(a + fw, b - fw, zm - 0.035, zm + 0.035, w1 + 0.01, 1, WHITE)
    if muntins:
        for f in (1 / 3, 2 / 3):
            x = a + (b - a) * f
            db.rect_w(x - 0.012, x + 0.012, zm + 0.035, zh - fw, w1 - 0.01, 1, WHITE)
        z = (zm + zh) / 2
        db.rect_w(a + fw, b - fw, z - 0.012, z + 0.012, w1 - 0.005, 1, WHITE)


KIND = {  # width, sashes, mullion
    "pair": (1.80, 2, 0.20), "single": (0.95, 1, 0.0), "slit": (0.50, 1, 0.0), "triple": (3.30, 3, 0.15),
    "narrow": (0.75, 1, 0.0), "annexpair": (1.60, 2, 0.12),
}


def window(W, sc, kind, row, muntins=False, mull_m=STONE, sill_m=STONE, ac=False):
    width, n, mw = KIND[kind]
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    sw = (width - (n - 1) * mw) / n
    for i in range(n):
        x0 = a + i * (sw + mw)
        sash(W, x0, x0 + sw, za, zh, muntins and kind != "slit")
        if i < n - 1:
            W.db.box(x0 + sw, x0 + sw + mw, G_W, OFF, za, zh, mull_m, "F")
    W.mb.box(a - 0.05, b + 0.05, 0.0, OFF + 0.05, za - 0.08, za + 0.015, sill_m, "FTLR")   # 15 mm over the reveal
    if ac:                                     # through-wall AC sleeve grille under one sash (Street View)
        x0 = a + 0.08 if int(abs(sc) * 7) % 2 else b - 0.08 - 0.70
        W.db.rect_w(x0, x0 + 0.70, za - 0.50, za - 0.16, OFF + 0.015, 1, BRONZE)


def door(W, sc, width, zs, height, leaf=GLASS, transom=0.45):
    """glazed door (dark bronze frame) with a transom"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    W.mb.rect_w(a, b, zs, zt, G_W, 1, leaf)
    fw = 0.07
    for x0, x1 in ((a, a + fw), (b - fw, b)) + (((sc - 0.035, sc + 0.035),) if width > 1.3 else ()):
        W.db.rect_w(x0, x1, zs, zt - transom, G_W + 0.04, 1, BRONZE)
    W.db.rect_w(a, b, zt - transom - 0.06, zt - transom, G_W + 0.04, 1, BRONZE)
    W.db.rect_w(a, b, zt - fw, zt, G_W + 0.04, 1, BRONZE)
    W.db.rect_w(a, b, zs, zs + 0.18, G_W + 0.04, 1, BRONZE)
    return zs, zt


def lantern(W, sc, z):
    """black iron wall lantern on a bracket (Street View: between the ground-floor bays)"""
    d = W.db
    d.box(sc - 0.03, sc + 0.03, OFF, OFF + 0.30, z + 0.55, z + 0.60, BRONZE, "FTDLR")      # bracket
    d.box(sc - 0.13, sc + 0.13, OFF + 0.17, OFF + 0.43, z, z + 0.42, BRONZE, "FTDLR")      # lamp body
    d.box(sc - 0.09, sc + 0.09, OFF + 0.21, OFF + 0.39, z + 0.42, z + 0.56, BRONZE, "FTLR")
    d.box(sc - 0.10, sc + 0.10, OFF + 0.44, OFF + 0.445, z + 0.06, z + 0.36, WHITE, "F")


def auto_windows(W, rows, kind="pair", spacing=3.6, margin=0.9, muntins=False, ac_every=0, skip=()):
    width = KIND[kind][0]
    for ri, row in enumerate(rows):
        run, runs = None, []
        n = max(2, int(W.L / 0.25) + 1)
        for k in range(n):
            sv = W.L * k / (n - 1)
            ok = W.fits(sv - 0.01, sv + 0.01, *row) and not any(x0 <= sv <= x1 for x0, x1 in skip)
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
                if any(h[0] - 0.3 < sc + width / 2 and h[1] + 0.3 > sc - width / 2 and h[2] < row[1] + 0.3
                       and h[3] > row[0] - 0.3 for h in W.holes):
                    continue
                window(W, sc, kind, row, muntins=muntins,
                       mull_m=W.vol.get("brick", BRICK), ac=bool(ac_every) and (ri * 5 + j * 3) % ac_every == 0)


# ------------------------------------------------------------------ material maps
FRONT_COLS = []                                   # (u, kind) on the Fifth Ave face, W -> E
_half = [(-28.71, "pair"), (-24.56, "pair"), (-20.46, "pair"), (-15.81, "pair"), (-11.96, "pair"),
         (-8.86, "slit"), (-6.56, "pair"), (-3.31, "slit")]
for off, kd in _half:
    FRONT_COLS.append((UC + off, kd))
FRONT_COLS.append((UC, "triple"))
for off, kd in reversed(_half):
    FRONT_COLS.append((UC - off, kd))
# quoined piers (Street View): building corners, the end pavilions' edges, a pier in each in-between section and the
# centre pavilion's edges; symmetric about UC
QUOIN_OFF = [27.21, 17.81, 9.96, 4.36]
QUOINS_U = sorted([UC - o for o in QUOIN_OFF] + [UC + o for o in QUOIN_OFF])
TRIPLE_HALF = 2.20                                # stone-framed centre window stack


def m_front(W, sv, z):
    u = W.uv(sv)[0]
    if z < PLINTH_FRONT:
        return STONE
    if abs(u - UC) < TRIPLE_HALF:
        return STONE
    if z < SC_Z[0]:
        for cu, kd in FRONT_COLS:
            if abs(u - cu) < KIND[kd][0] / 2 + 0.30:
                return STONE
    return BRICK


def m_plain(W, sv, z):
    if z < W.plinth:
        return STONE
    return W.vol.get("brick", BRICK)


# ================================================================== build every face
WALLS = []
for vol in VOLS:
    if vol["kind"] == "annex" or vol["name"].startswith("Annex"):
        vol["brick"] = BRICK_AX
    for k in range(len(vol["ring"])):
        W = Wall(vol, k)
        if W.segs:
            W.scuts = set()
            W.plinth = min(7.90, W.zg + 1.30) if vol["kind"] == "main" else min(W.zg + 0.60, vol["z"])
            WALLS.append(W)
BY = {}
for W in WALLS:
    BY[(W.vol["name"], W.side, round(W.line, 2))] = W


def wall(vname, side, line):
    return BY[(vname, side, round(line, 2))]


DONE = set()

# ---------------------------------------------------------------- Fifth Ave (N) face of the main block
W = wall("Main", "N", N_V)                       # u U_E -> U_W (s = U_E - u), outward N
FW = W
zs_front = W.ground(w=1.0, fn=min)
for cu, kd in FRONT_COLS:
    sv = W.s_at(cu)
    off = cu - UC
    W.scuts |= {sv - KIND[kd][0] / 2 - 0.30, sv + KIND[kd][0] / 2 + 0.30}
    # upper floors (3..9) + the 2nd floor
    for ri, row in enumerate([R_2] + R_UP):
        window(W, sv, kd, row, muntins=True, ac=(kd == "pair" and ri > 0))
    # ground storey
    if kd == "triple":
        continue                                  # the entrance (below)
    if kd == "slit" and abs(off) < 4:
        continue                                  # lantern + plaque beside the entrance, no opening
    g = W.ground(sv - 0.6, sv + 0.6, w=1.0, fn=max)
    if abs(off) < 9.5:                            # lobby bays beside the entrance: tall glazing / a door to the sidewalk
        if kd == "slit":
            door(W, sv, 0.95, g + 0.02, R_G[1] - g - 0.02, transom=0.60)
        else:
            window(W, sv, "pair", (g + 0.25, R_G[1]), muntins=False)
    else:
        window(W, sv, kd, R_G, muntins=True)
        for x in (sv - 0.45, sv + 0.45):          # basement grilles in the plinth (dark, Street View)
            if g < R_G[0] - 1.0:
                W.db.rect_w(x - 0.36, x + 0.36, max(g + 0.12, R_G[0] - 0.95), R_G[0] - 0.30, OFF + 0.015, 1, BRONZE)
    # carved spandrel panel between the ground and 2nd floor windows (diamond relief)
    if kd != "slit":
        wd = KIND[kd][0] / 2
        zc = (R_G[1] + R_2[0]) / 2
        h = (R_2[0] - R_G[1]) / 2 - 0.12
        for x in ((sv - wd / 2, sv + wd / 2) if kd == "pair" else (sv,)):
            P = [(x - 0.55, OFF + 0.03, zc), (x, OFF + 0.03, zc - h), (x + 0.55, OFF + 0.03, zc), (x, OFF + 0.03, zc + h)]
            W.db.face(P, (0, 1, 0), STONE)

# ---- Tudor-arch main entrance in the centre bay (Street View heading 174 / 225): a flat four-centred arch in a
# moulded limestone surround with clustered colonnettes, glazed bronze double doors with a fanlight, a carved
# cartouche over the arch, a lantern and a bronze plaque each side.
sv = W.s_at(UC)
ze = W.ground(sv - 1.6, sv + 1.6, w=1.0, fn=max) + 0.03
EH, ESP, EAP = 1.50, 9.45, 10.10                 # half width, springing, apex
W.holes.append((sv - EH, sv + EH, ze, EAP))
W.mb.rect_w(sv - EH, sv + EH, ze, EAP, G_W, 1, GLASS)
for x0, x1 in ((sv - EH, sv - EH + 0.08), (sv - 0.04, sv + 0.04), (sv + EH - 0.08, sv + EH)):
    W.db.rect_w(x0, x1, ze, ESP - 0.10, G_W + 0.04, 1, BRONZE)
for z0, z1 in ((ze, ze + 0.22), (ESP - 0.85, ESP - 0.75), (ESP - 0.18, ESP - 0.08)):
    W.db.rect_w(sv - EH, sv + EH, z0, z1, G_W + 0.04, 1, BRONZE)
for x in (sv - EH * 0.5, sv + EH * 0.5):           # fanlight bars
    W.db.rect_w(x - 0.025, x + 0.025, ESP - 0.08, EAP, G_W + 0.04, 1, BRONZE)


HAUNCH = 0.30                                    # four-centred (Tudor) arch: steep 0.30 m haunch, then straight flanks


def arch_z(x):
    """review defect 6: a short steep haunch at each springing, then nearly straight flanks to a shallow apex point"""
    ax = min(abs(x), EH)
    if ax > EH - HAUNCH:
        return ESP + HAUNCH * min(1.0, (EH - ax) / HAUNCH) ** 0.5
    return ESP + HAUNCH + (EAP - ESP - HAUNCH) * (1 - ax / (EH - HAUNCH))


_hx = [0.0, 0.6, EH - HAUNCH, EH - 0.21, EH - 0.12, EH - 0.05, EH - 0.01, EH]
xs = [-h for h in reversed(_hx[1:])] + _hx
NA = len(xs) - 1
SUR_D, SUR_W = 0.40, 0.42                        # surround projection / width
for k in range(NA):                              # stone spandrels filling the rectangle above the arch curve
    x0, x1 = xs[k], xs[k + 1]
    W.mb.face([(sv + x0, G_W + 0.06, arch_z(x0)), (sv + x1, G_W + 0.06, arch_z(x1)),
               (sv + x1, G_W + 0.06, EAP), (sv + x0, G_W + 0.06, EAP)], (0, 1, 0), STONE)
# moulded arch ring (front face between the intrados and an offset extrados, plus the soffit)
for k in range(NA):
    x0, x1 = xs[k], xs[k + 1]
    zi0, zi1 = arch_z(x0), arch_z(x1)
    W.mb.face([(sv + x0, OFF + SUR_D, zi0), (sv + x1, OFF + SUR_D, zi1),
               (sv + x1 * (1 + SUR_W / EH), OFF + SUR_D, zi1 + SUR_W + 0.1),
               (sv + x0 * (1 + SUR_W / EH), OFF + SUR_D, zi0 + SUR_W + 0.1)], (0, 1, 0), STONE)
    W.mb.face([(sv + x0, G_W, zi0), (sv + x1, G_W, zi1), (sv + x1, OFF + SUR_D, zi1), (sv + x0, OFF + SUR_D, zi0)],
              (0, 0, -1), STONE)
# jambs with clustered colonnettes and carved capitals
for sgn in (-1, 1):
    j0 = sv + sgn * EH
    j1 = sv + sgn * (EH + SUR_W)
    a, b = min(j0, j1), max(j0, j1)
    W.mb.box(a, b, OFF, OFF + SUR_D, ze - 0.05, ESP, STONE, "FTLR")
    for k in range(3):
        x = j0 + sgn * (0.07 + 0.12 * k)
        W.mb.box(x - 0.045, x + 0.045, OFF + SUR_D, OFF + SUR_D + 0.07, ze + 0.35, ESP - 0.35, STONE, "FLR")
    W.mb.box(a - 0.05, b + 0.05, OFF, OFF + SUR_D + 0.12, ESP - 0.35, ESP, STONE, "FTDLR")    # capital block
    W.mb.box(a - 0.06, b + 0.06, OFF, OFF + SUR_D + 0.10, ze - 0.05, ze + 0.35, STONE, "FTLR")  # base block
# square hood mould over the arch and the carved cartouche (shield with scrolls) above it
W.mb.box(sv - EH - SUR_W - 0.10, sv + EH + SUR_W + 0.10, OFF, OFF + 0.22, EAP + SUR_W + 0.10, EAP + SUR_W + 0.28,
         STONE, "FTDLR")
# review defect 4: the cartouche sits ABOVE the 2nd-floor triple window, breaking through the stringcourse at the base
# of the 3rd floor (pano GXSruw2 heading 174 / 190), ~1.3 m wide, with a small stone corbel each side
zc0 = R_2[1] + 0.05                              # 13.80
CW = 0.65                                        # half width
W.mb.box(sv - CW, sv + CW, OFF, OFF + 0.20, zc0, zc0 + 1.05, STONE, "FTDLR")
W.mb.face([(sv - 0.46, OFF + 0.24, zc0 + 0.95), (sv + 0.46, OFF + 0.24, zc0 + 0.95), (sv + 0.46, OFF + 0.24, zc0 + 0.45),
           (sv, OFF + 0.24, zc0 + 0.10), (sv - 0.46, OFF + 0.24, zc0 + 0.45)], (0, 1, 0), STONE)
for sgn in (-1, 1):
    x = sv + sgn * (CW + 0.10)
    W.mb.box(x - 0.10, x + 0.10, OFF, OFF + 0.14, zc0 + 0.05, zc0 + 0.55, STONE, "FTDLR")
# entrance step / threshold
W.mb.box(sv - EH - 0.2, sv + EH + 0.2, 0.0, OFF + 0.55, ze - 0.35, ze, STONE, "FTLR")
for off in (-3.31, 3.31):
    x = W.s_at(UC + off)
    lantern(W, x, 9.05)
    W.db.box(x - 0.30, x + 0.30, OFF, OFF + 0.03, 8.15, 8.55, BRONZE, "FTDLR")             # bronze plaque
for off in (-7.92, 7.92, -17.81, 17.81):
    lantern(W, W.s_at(UC + off), 9.05)

# ---- centre window stack: carved stone panels (shields) between the triple windows
cs = W.s_at(UC)
for r0, r1 in zip([R_2] + R_UP, R_UP):
    z0, z1 = r0[1] + 0.12, r1[0] - 0.14
    for x in ((cs - 1.1, cs + 1.1) if r0 is R_2 else (cs - 1.1, cs, cs + 1.1)):   # the cartouche fills the first one
        W.db.box(x - 0.38, x + 0.38, OFF, OFF + 0.05, z0, z1, STONE, "FTLR")
        W.db.face([(x - 0.24, OFF + 0.07, z1 - 0.08), (x + 0.24, OFF + 0.07, z1 - 0.08), (x + 0.24, OFF + 0.07, (z0 + z1) / 2),
                   (x, OFF + 0.07, z0 + 0.06), (x - 0.24, OFF + 0.07, (z0 + z1) / 2)], (0, 1, 0), STONE)
build_skin(W, m_front, zcuts=(PLINTH_FRONT, SC_Z[0]))
DONE.add(W.name)

# ---------------------------------------------------------------- bar end faces (W: Street View heading 125;
# E mirrored): a paired window near the front, two singles further back, the stringcourse and corner quoins.
for side, line in (("W", U_W), ("E", U_E)):
    W = wall("Main", side, line)
    for vc, kd in ((231.60, "pair"), (227.00, "single"), (223.60, "single")):
        sv = W.s_at(vc)
        for row in ROWS_MAIN:
            if W.fits(sv - KIND[kd][0] / 2, sv + KIND[kd][0] / 2, *row) and \
                    W.ground(sv - 1, sv + 1, w=0.6, fn=max) < row[0] - 0.30:
                window(W, sv, kd, row, muntins=True, mull_m=BRICK, ac=row not in (R_G, R_2))
    build_skin(W, m_plain, zcuts=(W.plinth,))
    DONE.add(W.name)

# ---------------------------------------------------------------- annex Fifth Ave front (review defect 3, pano
# ikAouDoT heading 200): buff stone ground storey to 9.20 with the glazed entrance (u -166.5) under the hipped canopy,
# three narrow windows W of it and one E; floors 2-3 red brick with a window pair near each end and a round oculus on
# the centre line. (The one-storey "entry pavilion" W of it was a shrub and is gone: review defect 1.)
AX_BASE = 9.20
AX_OCULUS_U, AX_OCULUS_R = (MS["AX"][0] + MS["AX"][1]) / 2, 0.30
W = wall("Annex", "N", MS["AX"][3])
sv = W.s_at(-166.50)
door(W, sv, 1.10, W.ground(sv - 0.8, sv + 0.8, w=1.0, fn=max) + 0.03, 2.30)
ROW_AXG = (7.55, 8.80)                           # ground windows stay under the canopy / stone base
for u, kd in ((-170.0, "narrow"), (-169.0, "narrow"), (-168.0, "narrow"), (-162.0, "single")):
    window(W, W.s_at(u), kd, ROW_AXG, mull_m=STONE)
for row in ROWS_AX[1:]:
    for u in (-168.2, -161.8):
        window(W, W.s_at(u), "annexpair", row, mull_m=BRICK_AX)
    # round oculus: a 12-sided glass disc in a projecting limestone ring
    oc, zc, R, R2 = W.s_at(AX_OCULUS_U), (row[0] + row[1]) / 2, AX_OCULUS_R, AX_OCULUS_R + 0.12
    ring = [(math.cos(2 * math.pi * k / 12), math.sin(2 * math.pi * k / 12)) for k in range(12)]
    W.db.face([(oc + R * c, OFF + 0.015, zc + R * sn) for c, sn in ring], (0, 1, 0), GLASS)
    for k in range(12):
        (c0, s0), (c1, s1) = ring[k], ring[(k + 1) % 12]
        W.db.face([(oc + R * c0, OFF + 0.06, zc + R * s0), (oc + R2 * c0, OFF + 0.06, zc + R2 * s0),
                   (oc + R2 * c1, OFF + 0.06, zc + R2 * s1), (oc + R * c1, OFF + 0.06, zc + R * s1)], (0, 1, 0), STONE)
        mx, mz = (c0 + c1) / 2, (s0 + s1) / 2
        W.db.face([(oc + R * c0, OFF + 0.015, zc + R * s0), (oc + R * c1, OFF + 0.015, zc + R * s1),
                   (oc + R * c1, OFF + 0.06, zc + R * s1), (oc + R * c0, OFF + 0.06, zc + R * s0)], (-mx, 0, -mz), STONE)
        W.db.face([(oc + R2 * c0, OFF, zc + R2 * s0), (oc + R2 * c1, OFF, zc + R2 * s1),
                   (oc + R2 * c1, OFF + 0.06, zc + R2 * s1), (oc + R2 * c0, OFF + 0.06, zc + R2 * s0)], (mx, 0, mz), STONE)
build_skin(W, lambda W_, sv_, z_: STONE if z_ < AX_BASE else BRICK_AX, zcuts=(AX_BASE,))
DONE.add(W.name)

# ---------------------------------------------------------------- wing S end faces (review defect 2, Henry St /
# Zebina Way pano xbjQq08J heading 0 + the N-looking Google 3D oblique): each floor reads pair | opening | pair, the
# centre opening (floors 2-9, sill at floor level) gives onto the steel fire escape, and a door at grade under it.
WING_S = (("Main", "S", MS["WW_S"], -218.63), ("Main", "S", MS["EW_S"], -187.51))
for vname, side, line, uc in WING_S:
    W = wall(vname, side, line)
    sc = W.s_at(uc)
    g = W.ground(sc - 0.7, sc + 0.7, w=1.0, fn=max)
    door(W, sc, 1.00, g + 0.03, 2.30, transom=0.40)
    for ri, row in enumerate(ROWS_MAIN):
        for du in (-4.6, 4.6):
            sv = W.s_at(uc + du)
            if W.ground(sv - 1.1, sv + 1.1, w=0.6, fn=max) < row[0] - 0.30:
                window(W, sv, "pair", row, mull_m=BRICK, ac=ri >= 2 and (ri + (du > 0)) % 3 == 0)
    for zf, row in zip(FLOOR_Z, ROWS_MAIN[1:]):
        window(W, sc, "single", (zf + 0.08, row[1]), mull_m=BRICK)
    build_skin(W, m_plain, zcuts=(W.plinth,))
    DONE.add(W.name)

# ---------------------------------------------------------------- every other face: window rhythm / blank
for W in WALLS:
    if W.name in DONE:
        continue
    kind = W.vol["kind"]
    if kind == "main":
        auto_windows(W, ROWS_MAIN, kind="pair", spacing=3.6, ac_every=3)
        build_skin(W, m_plain, zcuts=(W.plinth,))
    elif kind == "annex":
        auto_windows(W, ROWS_AX, kind="single", spacing=2.7, margin=0.8)
        build_skin(W, m_plain, zcuts=(W.plinth,))
    else:
        build_skin(W, m_plain, zcuts=(W.plinth,) if kind == "low" else ())
    DONE.add(W.name)

# ---------------------------------------------------------------- quoins (alternating long / short limestone blocks)
QH = 0.62
for W in WALLS:
    if W.vol["kind"] != "main":
        continue
    pos = []
    if W is FW:
        pos = [(W.s_at(u), 0) for u in QUOINS_U] + [(0.0, 1), (W.L, -1)]
    elif W.side in ("W", "E") and abs(W.line - (U_W if W.side == "W" else U_E)) < 0.01:
        pos = [(W.s_at(N_V), -1 if W.s_at(N_V) > W.L / 2 else 1)]
    for sv, edge in pos:
        z, k = PLINTH_FRONT if W is FW else W.plinth, 0
        while z + QH <= CORNICE_Z[0] + 1e-6:
            if not (SC_Z[0] - QH < z < SC_Z[1]) and not (TOPBAND_Z[0] - QH < z < TOPBAND_Z[1]):
                long_ = (k % 2 == 0)
                wd = 0.62 if long_ else 0.40
                if edge == 0:
                    a, b = sv - wd / 2, sv + wd / 2
                elif edge == 1:
                    a, b = -OFF, -OFF + wd
                else:
                    a, b = W.L + OFF - wd, W.L + OFF
                W.db.box(a, b, OFF, OFF + 0.04, z + 0.02, z + QH - 0.02, STONE, "FTDLR")
            z += QH
            k += 1

# ---------------------------------------------------------------- stone bands: stringcourse, top band, roof band
for W in WALLS:
    if W.vol["kind"] != "main":
        continue
    bands = [SC_Z, CORNICE_Z] + ([TOPBAND_Z] if W is FW else [])
    for a0, b0, bo, tp in W.segs:
        a = -OFF - 0.06 if a0 < 1e-6 else a0
        b = W.L + OFF + 0.06 if b0 > W.L - 1e-6 else b0
        for z0, z1 in bands:
            if bo < z0:
                W.db.box(a, b, OFF, OFF + 0.07, z0, z1, STONE, "FTD")

# ---------------------------------------------------------------- steel fire escapes, centred on the S end faces of
# both wings (review defect 2): grated platforms with rails at every floor from the 2nd up, stairs between them.
for vname, side, line, uc in WING_S:
    W = wall(vname, side, line)
    sc = W.s_at(uc)
    a, b = sc - 2.4, sc + 2.4
    D = 0.85
    d = W.db
    for i, zf in enumerate(FLOOR_Z):
        d.box(a, b, OFF, OFF + D, zf - 0.10, zf - 0.04, BRONZE, "FTDLR")                    # platform
        d.box(a, b, OFF + D - 0.04, OFF + D, zf + 0.92, zf + 0.97, BRONZE, "FTDLR")          # top rail
        d.box(a, b, OFF + D - 0.03, OFF + D, zf + 0.45, zf + 0.48, BRONZE, "FT")             # mid rail
        for x in (a, b - 0.04):
            d.box(x, x + 0.04, OFF, OFF + D, zf + 0.92, zf + 0.97, BRONZE, "TLR")            # end rails
            d.box(x, x + 0.04, OFF + D - 0.04, OFF + D, zf - 0.04, zf + 0.92, BRONZE, "FLR")  # posts
        if i < len(FLOOR_Z) - 1:                                                           # stair to the next floor
            zn = FLOOR_Z[i + 1]
            x0, x1 = (a + 0.2, b - 1.0) if i % 2 == 0 else (b - 0.2, a + 1.0)
            for wv in (OFF + 0.15, OFF + 0.75):
                d.face([(x0, wv, zf - 0.04), (x1, wv, zn - 0.04), (x1, wv, zn + 0.20), (x0, wv, zf + 0.20)], (0, 1, 0), BRONZE)
            d.face([(x0, OFF + 0.15, zf), (x1, OFF + 0.15, zn), (x1, OFF + 0.75, zn), (x0, OFF + 0.75, zf)], (0, 0, 1), BRONZE)

for W in WALLS:
    side = W.side
    put(W.mb, f"F_{W.name}_skin", f"FACADE_{side}", W.M)
    put(W.db, f"F_{W.name}_detail", "WINDOW_DETAIL", W.M, collide=False)


# ================================================================== copings and roof trim (world coords)
def gxyz(u, v, z):
    return Vector((*G(u, v), z))


cp = MB()
for i, W in enumerate(WALLS):
    dz = 0.004 * (i % 2)
    M = W.M
    kind = W.vol["kind"]
    pw = {"main": MS["PARAPET_W"], "annex": MS["AX_PARAPET_W"]}.get(kind, 0.25)
    h = 0.16
    for a, b, bo, tp in W.segs:
        if a < 1e-6:
            a = -(OFF + 0.06)
        if b > W.L - 1e-6:
            b = W.L + OFF + 0.06
        z = tp + 0.08 + dz
        ov = OFF + 0.06
        P = lambda s_, w_, z_: M @ V(s_, w_, z_)
        cm = STONE if kind in ("main", "annex", "roof") else METAL
        cp.face_xyz([P(a, -pw, z), P(b, -pw, z), P(b, ov, z), P(a, ov, z)], (0, 0, 1), cm)
        cp.face_xyz([P(a, ov, z - h), P(b, ov, z - h), P(b, ov, z), P(a, ov, z)], tuple(W.n), cm)
        cp.face_xyz([P(a, OFF, z - h), P(b, OFF, z - h), P(b, ov, z - h), P(a, ov, z - h)], (0, 0, -1), cm)
        cp.face_xyz([P(a, -pw, tp), P(b, -pw, tp), P(b, -pw, z), P(a, -pw, z)], tuple(-W.n), cm)
ob = bpy.data.objects.new("F_Coping", cp.mesh("F_Coping"))
coll("ROOFS").objects.link(ob)


def gbox(u0, u1, v0, v1, z0, z1, m, mb, sides="SNEWTD"):
    P = {k: gxyz(u, v, 0) for k, (u, v) in {"a": (u0, v0), "b": (u1, v0), "c": (u1, v1), "d": (u0, v1)}.items()}
    def q(p, z): return Vector((p.x, p.y, z))
    nu = Vector((MS["_c"], MS["_s"], 0))
    nv = Vector((-MS["_s"], MS["_c"], 0))
    if "T" in sides: mb.face_xyz([q(P["a"], z1), q(P["b"], z1), q(P["c"], z1), q(P["d"], z1)], Vector((0, 0, 1)), m)
    if "D" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["c"], z0), q(P["d"], z0)], Vector((0, 0, -1)), m)
    if "S" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["b"], z1), q(P["a"], z1)], -nv, m)
    if "N" in sides: mb.face_xyz([q(P["d"], z0), q(P["c"], z0), q(P["c"], z1), q(P["d"], z1)], nv, m)
    if "W" in sides: mb.face_xyz([q(P["a"], z0), q(P["d"], z0), q(P["d"], z1), q(P["a"], z1)], -nu, m)
    if "E" in sides: mb.face_xyz([q(P["b"], z0), q(P["c"], z0), q(P["c"], z1), q(P["b"], z1)], nu, m)


rt = MB()
# steel doors onto the roof from the penthouses / stair bulkheads (the S faces, toward the wing roofs)
for u0, u1, v in ((-216.8, -215.8, 222.78), (-187.5, -186.5, 222.99)):
    gbox(u0, u1, v - OFF - 0.02, v - OFF, Z_ROOF + 0.05, Z_ROOF + 2.15, METAL, rt, "STD")
# grey utility cabinet against the annex W end in the slot beside the bar (review defect 1, pano ikAouDoT heading 200)
_cg = gz_uv(-171.75, 229.8)
gbox(-172.20, -171.30, 229.50, 230.10, _cg - 0.10, _cg + 1.50, METAL, rt, "SNEWT")
# chimney cap and flue
gbox(-190.65, -189.25, 205.35, 207.75, 40.20, 40.32, STONE, rt)
# skylight glazing on the bar skylight curb, vents
gbox(-206.8, -203.7, 224.7, 228.8, 36.96, 37.02, GLASS, rt, "T")
for u, v in ((-196.0, 228.0), (-212.0, 228.5), (-214.0, 200.0), (-192.0, 195.0), (-166.0, 210.0)):
    zr = Z_ROOF if u < -172 else MS["Z_AX_ROOF"]
    gbox(u - 0.25, u + 0.25, v - 0.25, v + 0.25, zr, zr + 0.55, METAL, rt, "SNEWT")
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
