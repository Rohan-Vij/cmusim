# Chipotle, 4611 Forbes Avenue (OSM way/171843174, amenity=fast_food, NOT CMU): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_4611_chipotle.blend \
#       --python blender/reference/forbes_4611_chipotle/src/facades.py
# 1. re-execs massing.py (rebuilds FORBES_4611_CHIPOTLE_MASSING, no verify / save), then pulls the Forbes face of the
#    massing back from v -0.42 to v +0.02 (FRONT_SHIFT): the oblique lidar returns on the front wall itself (Z 4-12.5)
#    sit at v -0.13..+0.1 in every 0.5 m u-bin (median about -0.07), and only the parapet-top / blade-sign returns reach
#    -0.35..-0.55. The panel skin then goes on at OFF = 0.10 m (plane v -0.08, on the measured wall) with the glazing
#    recessed behind it;
# 2. rebuilds every other child collection of FORBES_4611_CHIPOTLE (FACADE_S/E/N/W, ROOFS, TRIM_DETAIL, ROOF_DETAIL,
#    SIGN_DETAIL); 3. box UVs; 4. lidar check; save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Nov 2024, pano tPdINucm0Jm4...
# on the south side of Forbes opposite the building (heading 347 / 350 / 5, fov 45-80: the whole front, the
# storefront and the upper floor), and pano W01zy8uCYTWl... in front of 4615 Forbes (heading 300: the SE corner, the
# blade sign's east face and the Zebina Way wall). Scale from the 5.9 m front (about 80 px/m in the heading-347 view,
# eye about 2.4 m over the sidewalk): every height below is sidewalk (2.92) + px / 80, +-0.15 m.
#   SOUTH (Forbes Ave), white aluminium-composite panels, thin dark joints:
#   - piers: west u 0.10..0.78 (red fire-department connection low, a red alarm bell at 2.4 m), east u 5.18..6.00;
#   - storefront u 0.80..5.18, dark aluminium: single glass door u 0.80..1.86 at the west end, a wide post, two big
#     lights split at u 3.62 over a 0.2 m grey kick plate, a transom row of three lights (door head +2.30, head +2.94);
#   - the flat dark steel canopy over it, u 0.55..5.40, 1.1 m out, fascia Z 5.86..6.17;
#   - the 4-light transom ribbon Z 6.36..7.11, u 0.80..5.20; the 4-light upper window Z 8.90..10.80, u 0.85..5.30;
#   - panel joints: horizontal Z 7.60, 8.90, 10.80, 11.85; vertical u 0.78, 2.90, 5.18;
#   - the red blade sign at the SE corner (u 5.55..5.67, 0.45 m out, Z 8.95..11.05: lidar returns u 5.4-5.7,
#     v -0.39..-0.55, Z 8.7-10.5), CHIPOTLE in white capitals on both faces (rotated 90 deg in reality; the runtime
#     draws upright lines only, so the letters are stacked: SIGN_1);
#   - the round red medallion on the glass right of the door: a plain red disc with its wording as text (SIGN_2), no
#     traced artwork.
#   EAST (Zebina Way): white panels for the first 4.5 m (joints as the front), then dark ribbed siding on both blocks; a
#     grey cabinet hung on the wall at v 7.95..8.75 (lidar top 5.06), a small grey box near the front (photo), and a
#     kitchen service door on the rear block (not seen: a likely position, low confidence).
#   WEST (review fixes, pano QOiI / 9O0d Nov 2024): the front block's wall above Pepper Space is dark ribbed siding, with a
#     white panel return only v -0.08..2.10 at the SW corner; the rear parapet above the filler dark siding too. The
#     party-wall filler tops out at 8.75 (just under procedural Pepper Space part 1, 8.78), raised to 11.08 only where
#     Pepper Space part 2 (11.11) meets our edge (v 3.68..8.03). The brick strip between Pepper Space and our west pier
#     stops at 8.75 and wraps the filler's exposed west face in front of Pepper Space's set-back facade (v 0.02..0.86).
#   NORTH / back wall of the front block above the rear roof: dark ribbed siding (Google 3D).
#   ROOFS: grey metal copings on both parapet rings, unit louvres and fan grilles, the stack cap.
# Frames: G = building grid (massing.py): u east (toward Zebina Way), v north (away from Forbes), TH 2.5 deg; Z = world.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_4611_chipotle", "FORBES_4611_CHIPOTLE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, rect, dem_at = MS["G"], MS["rect"], MS["dem_at"]
WEST, EAST, FRONT0, MID, REAR = MS["WEST"], MS["EAST"], MS["FRONT"], MS["MID"], MS["REAR"]
roof_f, roof_r = MS["roof_f"], MS["roof_r"]
PF, PR = MS["PARA_F_TOP"], MS["PARA_R_TOP"]        # 12.86 / 9.00 parapet tops
T_W, T_E, T_S, T_MID, T_N = MS["T_W"], MS["T_E"], MS["T_S"], MS["T_MID"], MS["T_N"]
osm_w = MS["osm_w"]
Z_BASE = MS["Z_BASE"]
PARTY_F_TOP, PARTY_R_TOP = MS["PARTY_F_TOP"], MS["PARTY_R_TOP"]

OFF, GW = 0.10, 0.02          # front skin plane / glass plane (w, metres outward of the massing wall)
OFF_E = 0.04                  # skin on the other walls (they keep the massing line)
FRONT_SHIFT = 0.44
FRONT = FRONT0 + FRONT_SHIFT  # +0.02: massing front face; skin plane v -0.08 (measured wall)

WHITE, SIDING, MEMB, METAL = "MAT_WhitePanel", "MAT_MetalSidingDark", "MAT_RoofMembraneDark", "MAT_MetalGrey"
GLASS, DARK, RED, BRICK = "MAT_GlassDark", "MAT_MullionDark", "MAT_SignRed", "MAT_BrickRed"

top = bpy.data.collections[TOP]
mcoll = bpy.data.collections[TOP + "_MASSING"]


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark storefront / window glazing (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # black frames, canopy, panel joints (shared)
mat(RED, (0.80, 0.10, 0.14), 0.4)                        # blade sign, medallion, FDC (shared name / colour)
mat(BRICK, (0.47, 0.20, 0.14), 0.85)                     # the brick strip toward Pepper Space (shared)
for n in (WHITE, SIDING, MEMB, METAL):
    assert n in bpy.data.materials, n                    # from massing.py


# ------------------------------------------------------------------ 1. pull the massing's Forbes face back
def _v(x, y):
    dx, dy = x - MS["OX"], y - MS["OY"]
    return -dx * MS["_s"] + dy * MS["_c"]


_ns = Vector((-MS["_s"], MS["_c"], 0.0))           # +v in world xy
_moved = 0
for o in mcoll.objects:
    me = o.data
    for vx in me.vertices:
        if abs(_v(vx.co.x, vx.co.y) - FRONT0) < 0.03:
            vx.co += _ns * FRONT_SHIFT
            _moved += 1
    me.update()
print("FRONT_SHIFT moved verts", _moved)

# ------------------------------------------------------------------ 1b. party-wall filler faces (review defects 1, 2)
# Forbes face and the west face in front of Pepper Space's set-back facade: brick; the end faces of the raised piece and
# the north end (seen down the slot above the rear filler): dark siding; tops: membrane (from massing.py).
PEPPER_FRONT, PARTY_F2 = MS["PEPPER_FRONT"], MS["PARTY_F2"]
_fc = {}
for _nm in ("M_PartyWall_WF", "M_PartyWall_WF2"):
    _me = bpy.data.objects[_nm].data
    for _mn in (BRICK, SIDING):
        if _mn not in [m.name for m in _me.materials]:
            _me.materials.append(bpy.data.materials[_mn])
    _ix = {m.name: i for i, m in enumerate(_me.materials)}
    for p in _me.polygons:
        n, c = p.normal, p.center
        nu, nv = n.x * MS["_c"] + n.y * MS["_s"], -n.x * MS["_s"] + n.y * MS["_c"]
        vc = _v(c.x, c.y)
        if abs(n.z) > 0.9:
            continue
        if nv < -0.9 and vc < 0.5:
            p.material_index = _ix[BRICK]
        elif abs(nv) > 0.9:
            p.material_index = _ix[SIDING]
        elif nu < -0.9 and vc < PEPPER_FRONT:
            p.material_index = _ix[BRICK]
        else:
            continue
        _fc[_nm] = _fc.get(_nm, 0) + 1
    _me.update()
print("FILLER faces reclad", _fc)

# ------------------------------------------------------------------ 2. clean the previous facade pass
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

# ------------------------------------------------------------------ terrain sampler (REF_terrain, what the sim walks on)
_TER = bpy.data.objects["REF_terrain"]
_TB = BVHTree.FromPolygons([_TER.matrix_world @ v.co for v in _TER.data.vertices],
                           [tuple(p.vertices) for p in _TER.data.polygons])


def ter_xy(x, y):
    h = _TB.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else dem_at(x, y)


# ------------------------------------------------------------------ mesh builder (world coordinates)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        Q = []
        for p in P:
            p = Vector(p)
            if not Q or (p - Q[-1]).length > 1e-5:
                Q.append(p)
        if len(Q) > 2 and (Q[0] - Q[-1]).length < 1e-5:
            Q.pop()
        if len(Q) < 3:
            return
        c = Vector((0, 0, 0))
        for i in range(1, len(Q) - 1):
            c += (Q[i] - Q[0]).cross(Q[i + 1] - Q[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            Q = Q[::-1]
        i = len(s.v)
        s.v += Q
        s.f.append(tuple(range(i, i + len(Q))))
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


def emit(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


DETAIL = "TRIM_DETAIL"


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above.
    Local coordinates (s, w, z): s along a->b, w outward, z world Z."""

    def __init__(s, name, a, b, side):
        s.name, s.side = name, side
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def quad(s, mb, pts, nrm, m):
        mb.face([s.P(*p) for p in pts], s.N(*nrm), m)

    def rect_w(s, mb, a, b, z0, z1, w, m, sign=1):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, sign, 0), m)

    def rect_s(s, mb, sc, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(sc, w0, z0), (sc, w1, z0), (sc, w1, z1), (sc, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, mb, a, b, w0, w1, z, sign, m):
        if b - a > 1e-4 and w1 - w0 > 1e-4:
            s.quad(mb, [(a, w0, z), (b, w0, z), (b, w1, z), (a, w1, z)], (0, 0, sign), m)

    def box(s, mb, a, b, w0, w1, z0, z1, m, sides="FBTDLR"):
        if b - a < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(mb, a, b, z0, z1, w1, m, 1)
        if "B" in sides: s.rect_w(mb, a, b, z0, z1, w0, m, -1)
        if "T" in sides: s.rect_z(mb, a, b, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(mb, a, b, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(mb, a, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(mb, b, w0, w1, z0, z1, 1, m)

    def ngon(s, mb, sc, zc, r, w, m, n=8, rot=math.pi / 8):
        """flat regular n-gon facing outward at w"""
        pts = [(sc + r * math.cos(rot + 2 * math.pi * k / n), w, zc + r * math.sin(rot + 2 * math.pi * k / n))
               for k in range(n)]
        s.quad(mb, pts, (0, 1, 0), m)

    def cyl(s, mb, sc, zc, r, w0, w1, m, n=8):
        """short horizontal cylinder along w (a pipe stub / bell), open at the wall"""
        ring = [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            (a0, b0), (a1, b1) = ring[k], ring[j]
            s.quad(mb, [(a0, w0, b0), (a1, w0, b1), (a1, w1, b1), (a0, w1, b0)],
                   ((a0 + a1) / 2 - sc, 0, (b0 + b1) / 2 - zc), m)
        s.quad(mb, [(a, w1, b) for a, b in ring], (0, 1, 0), m)


# ------------------------------------------------------------------ skin with rectangular holes
def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF):
    """Flat skin at w_out from s0..s1, z0..z1, cut by W.holes (a, b, za, zt, nobot, rev); reveals (material rev) run
    back to the massing face (w 0)."""
    s0 = 0.0 if s0 is None else s0
    s1 = W.L if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt, h[4], h[5] or m))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, nobot, rev in H:
        W.rect_z(W.mb, a, b, 0.0, w_out, zt, -1, rev)
        W.rect_s(W.mb, a, 0.0, w_out, za, zt, 1, rev)
        W.rect_s(W.mb, b, 0.0, w_out, za, zt, -1, rev)
        if not nobot:
            W.rect_z(W.mb, a, b, 0.0, w_out, za, 1, rev)


def hole(W, a, b, za, zt, nobot=False, rev=None):
    W.holes.append((a, b, za, zt, nobot, rev))


def frame(W, a, b, za, zt, m=DARK, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=(), mb=None):
    """window frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    mb = W.db if mb is None else mb
    W.box(mb, a, b, w, w + d, za, za + fw, m, "FT")
    W.box(mb, a, a + fw, w, w + d, za, zt, m, "FR")
    W.box(mb, b - fw, b, w, w + d, za, zt, m, "FL")
    W.box(mb, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        W.box(mb, a + fw, b - fw, w, w + d * 0.8, z - 0.035, z + 0.035, m, "FTD")
    for x in bars_s:
        W.box(mb, x - 0.035, x + 0.035, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def joints(W, segs, w, m=DARK, t=0.022, d=0.004):
    """panel joints: thin dark strips 4 mm proud of the skin; segs = [('h', z, s0, s1) | ('v', s, z0, z1)]"""
    for kind, c, a, b in segs:
        if kind == "h":
            W.box(W.db, a, b, w, w + d, c - t / 2, c + t / 2, m, "FTD")
        else:
            W.box(W.db, c - t / 2, c + t / 2, w, w + d, a, b, m, "FLR")


def ribs(W, s0, s1, z0, z1, w, m=SIDING, pitch=0.30, t=0.04, d=0.025):
    """vertical ribs of the ribbed metal siding (pitch 0.30 m), z0 / z1 numbers or f(s)"""
    n = int((s1 - s0) / pitch)
    for k in range(1, n + 1):
        sc = s0 + k * pitch - pitch / 2
        if sc + t / 2 > s1:
            break
        za = z0(sc) if callable(z0) else z0
        zb = z1(sc) if callable(z1) else z1
        W.box(W.db, sc - t / 2, sc + t / 2, w, w + d, za, zb, m, "FLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def gprism(mb, poly, z0, z1, m, sides=True, bottom=True):
    """closed prism over a CCW (u, v) polygon; z0 / z1 world Z numbers or f(u, v)"""
    zf = lambda z, u, v: z(u, v) if callable(z) else z
    b = [Vector((*G(u, v), zf(z0, u, v))) for u, v in poly]
    t = [Vector((*G(u, v), zf(z1, u, v))) for u, v in poly]
    mb.face(t, (0, 0, 1), m)
    if bottom:
        mb.face(b[::-1], (0, 0, -1), m)
    if sides:
        cx = sum(p.x for p in b) / len(b)
        cy = sum(p.y for p in b) / len(b)
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            mid = (b[i] + b[j]) / 2
            mb.face([b[i], b[j], t[j], t[i]], (mid.x - cx, mid.y - cy, 0), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m):
    gprism(mb, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, m)


# ================================================================== SOUTH: the Forbes Ave front
S = Wall("S", (WEST, FRONT), (EAST, FRONT), "S")        # s = u - WEST, outward = south
L = S.L                                                 # 5.90
su = lambda u: u - WEST


def front_ground(a, b, w=0.35):
    """highest REF_terrain across s a..b, w out from the massing wall"""
    return max(ter_xy(*S.P(a + (b - a) * k / 6, w, 0.0).xy) for k in range(7))


SF_A, SF_B = su(0.80), su(5.18)                         # storefront opening
DR_A, DR_B = su(0.80), su(1.86)                         # glass door (with its frame)
POST_A, POST_B = su(1.86), su(2.04)                     # wide post east of the door
MUL = su(3.62)                                          # mullion between the two big lights
Z_SW = round(front_ground(SF_A, SF_B, OFF + 0.30), 3)   # sidewalk at the storefront
Z_SILL = round(front_ground(DR_A, DR_B, OFF + 0.30) + 0.02, 3)
Z_DH = Z_SILL + 2.30                                    # door head / transom bar
Z_SFH = Z_SW + 2.94                                     # storefront head (photo)
Z_KICK = Z_SW + 0.20                                    # kick plate top
Z_CAN0, Z_CAN1, CAN_P = 5.86, 6.17, 1.10                # canopy fascia bottom / top, projection
CAN_A, CAN_B = su(0.55), su(5.40)
Z_TR0, Z_TR1 = 6.36, 7.11                               # transom ribbon
TR_A, TR_B = su(0.80), su(5.20)
Z_UW0, Z_UW1 = 8.90, 10.80                              # upper window
UW_A, UW_B = su(0.85), su(5.30)
print("FRONT DOOR SILL", Z_SILL, "sidewalk W/E", round(front_ground(0, 0.3), 3), round(front_ground(5.6, 5.9), 3))

# --- storefront: one opening, glass at GW, dark frame members; the door leaf collides like the glass
hole(S, SF_A, SF_B, Z_SILL - 0.02, Z_SFH, nobot=True, rev=DARK)
S.rect_w(S.mb, SF_A, SF_B, Z_SILL - 0.02, Z_SFH, GW, GLASS)
frame(S, SF_A, SF_B, Z_SILL - 0.02, Z_SFH, fw=0.07, d=0.06, bars_z=[Z_DH])
S.box(S.db, POST_A, POST_B, GW, GW + 0.07, Z_SILL, Z_SFH, DARK, "FLR")                   # wide post
S.box(S.db, MUL - 0.04, MUL + 0.04, GW, GW + 0.06, Z_SILL, Z_SFH, DARK, "FLR")           # mullion
S.box(S.mb, POST_B, SF_B - 0.07, GW, GW + 0.05, Z_SW - 0.05, Z_KICK, METAL, "FTLR")       # grey kick plate
# door leaf: wide dark stiles and rails, a push / pull bar, the threshold on the sidewalk
S.box(S.db, DR_A + 0.07, DR_A + 0.17, GW, GW + 0.05, Z_SILL, Z_DH - 0.035, DARK, "FLR")
S.box(S.db, DR_B - 0.17, DR_B, GW, GW + 0.05, Z_SILL, Z_DH - 0.035, DARK, "FLR")
S.box(S.db, DR_A + 0.07, DR_B - 0.17, GW, GW + 0.05, Z_SILL, Z_SILL + 0.25, DARK, "FTD")
S.box(S.db, DR_B - 0.30, DR_B - 0.26, GW + 0.05, GW + 0.11, Z_SILL + 0.85, Z_SILL + 1.35, METAL, "FTDLR")
_dlo = min(ter_xy(*S.P(x, OFF + 0.25, 0.0).xy) for x in (DR_A, DR_B))
S.box(S.mb, DR_A - 0.04, DR_B + 0.04, 0.0, OFF + 0.06, _dlo - 0.05, Z_SILL, METAL, "FTLR")               # threshold

# --- street number 4611 in white sans on the door transom glass (pano mpxx Nov 2024, heading 15): SIGN_3, a glass-
#     coloured panel 4 mm in front of the glass so only the numerals read (HERO_DEFAULT style, no signs.json entry)
NB = MB()
S.rect_w(NB, su(0.95), su(1.75), 5.50, 5.80, GW + 0.004, GLASS)
ob = emit(NB, "SIGN_3", "SIGN_DETAIL", collide=False)
ob["text"] = "4611"

# --- transom ribbon and upper window (4 equal lights each)
for a, b, z0, z1, fw in ((TR_A, TR_B, Z_TR0, Z_TR1, 0.06), (UW_A, UW_B, Z_UW0, Z_UW1, 0.08)):
    hole(S, a, b, z0, z1, rev=DARK)
    S.rect_w(S.mb, a, b, z0, z1, GW, GLASS)
    q = (b - a) / 4
    frame(S, a, b, z0, z1, fw=fw, d=0.06, bars_s=[a + q * k for k in (1, 2, 3)])
    S.box(S.db, a - 0.02, b + 0.02, OFF, OFF + 0.04, z0 - 0.03, z0, METAL, "FTDLR")      # sill flashing

# --- panel skin from the base to the parapet top; joints
skin(S, Z_BASE, PF, WHITE, s0=-OFF_E, s1=L + OFF_E)
S.rect_s(S.mb, -OFF_E, 0.0, OFF, Z_BASE, PARTY_F_TOP, -1, WHITE)  # west return of the skin up to the filler top
# (above it the west wall's white return runs to the skin plane; the east skin starts at s = -OFF and covers the east
#  return, so neither is drawn twice: review defect 5)
JW = OFF
VJ = [su(0.78), su(2.90), su(5.18)]
segs = [("h", z, -OFF_E, L + OFF_E) for z in (7.60, 11.85)]
segs += [("h", Z_UW0, -OFF_E, UW_A), ("h", Z_UW0, UW_B, L + OFF_E), ("h", Z_UW1, -OFF_E, UW_A),
         ("h", Z_UW1, UW_B, L + OFF_E)]
segs += [("v", x, Z_TR1, Z_UW0) for x in VJ] + [("v", x, Z_UW1, PF - 0.02) for x in VJ]
segs += [("v", VJ[0], Z_UW0, Z_UW1)]
segs += [("h", 6.26, -OFF_E, TR_A), ("h", 6.26, TR_B, L + OFF_E)]
joints(S, segs, JW)

# --- the brick strip on the party-wall filler's Forbes face (between Pepper Space and our west pier)
_bw0 = osm_w(FRONT) - WEST
S.rect_w(S.mb, _bw0, -OFF_E + 0.001, Z_BASE, PARTY_F_TOP, 0.06, BRICK)
S.rect_s(S.mb, _bw0, 0.0, 0.06, Z_BASE, PARTY_F_TOP, -1, BRICK)
S.rect_z(S.mb, _bw0, -OFF_E, 0.0, 0.06, PARTY_F_TOP, 1, BRICK)

# --- red fire-department connection (low) and alarm bell (2.4 m) on the west pier
_pc = su(0.42)
S.box(S.db, _pc - 0.16, _pc + 0.16, OFF, OFF + 0.03, Z_SW + 0.72, Z_SW + 0.92, RED, "FTDLR")
for dx in (-0.09, 0.09):
    S.cyl(S.db, _pc + dx, Z_SW + 0.82, 0.05, OFF + 0.03, OFF + 0.16, RED)
S.cyl(S.db, _pc, Z_SW + 2.40, 0.11, OFF, OFF + 0.08, RED)

emit_wall(S)

# --- canopy: flat dark steel, fascia on three sides, soffit downlights (collides: it is far overhead)
CN = MB()
# (deck between the fascias, end fascias without the faces hidden against the wall and the front fascia: defect 5)
S.box(CN, CAN_A + 0.05, CAN_B - 0.05, OFF, OFF + CAN_P - 0.05, Z_CAN1 - 0.08, Z_CAN1, DARK, "TD")    # deck
S.box(CN, CAN_A, CAN_B, OFF + CAN_P - 0.05, OFF + CAN_P, Z_CAN0, Z_CAN1, DARK, "FBTDLR")             # front fascia
for a in (CAN_A, CAN_B - 0.05):
    S.box(CN, a, a + 0.05, OFF, OFF + CAN_P - 0.05, Z_CAN0, Z_CAN1, DARK, "TDLR")                    # end fascias
emit(CN, "F_S_canopy", "FACADE_S")
LT = MB()
for sc in (CAN_A + 0.9, (CAN_A + CAN_B) / 2, CAN_B - 0.9):
    S.box(LT, sc - 0.09, sc + 0.09, OFF + 0.45, OFF + 0.63, Z_CAN1 - 0.10, Z_CAN1 - 0.08, METAL, "D")
emit(LT, "F_S_canopy_lights", DETAIL, collide=False)

# --- blade sign: red box, dark brackets, SIGN_1 = two single-sided text panels (E and W faces)
BS_A, BS_B = su(5.55), su(5.67)
BS_W0, BS_W1, BS_Z0, BS_Z1 = OFF + 0.08, OFF + 0.53, 8.95, 11.05
BL = MB()
S.box(BL, BS_A, BS_B, BS_W0, BS_W1, BS_Z0, BS_Z1, RED, "FBTDLR")
S.box(BL, su(5.50), su(5.72), OFF, BS_W0 + 0.01, 9.05, 10.95, DARK, "FTDLR")                       # backing box
S.box(BL, BS_A + 0.01, BS_B - 0.01, BS_W0 + 0.05, BS_W1 - 0.05, BS_Z0 - 0.12, BS_Z0, DARK, "FBDLR")  # base cap
emit(BL, "F_S_blade", "SIGN_DETAIL", collide=False)
SG = MB()
for sc, sg in ((BS_A - 0.003, -1), (BS_B + 0.003, 1)):
    S.quad(SG, [(sc, BS_W0 + 0.02, BS_Z0 + 0.03), (sc, BS_W1 - 0.02, BS_Z0 + 0.03), (sc, BS_W1 - 0.02, BS_Z1 - 0.03),
                (sc, BS_W0 + 0.02, BS_Z1 - 0.03)], (sg, 0, 0), RED)
ob = emit(SG, "SIGN_1", "SIGN_DETAIL", collide=False)
ob["text"] = "C\nH\nI\nP\nO\nT\nL\nE"

# --- the round medallion on the glass right of the door: a red disc, its wording as text (SIGN_2)
MD = MB()
S.ngon(MD, su(2.89), Z_SW + 1.52, 0.44, GW + 0.004, RED, n=16, rot=0.0)
ob = emit(MD, "SIGN_2", "SIGN_DETAIL", collide=False)
ob["text"] = "CHIPOTLE\n^MEXICAN GRILL"

# ================================================================== EAST: Zebina Way
E = Wall("E", (EAST, FRONT), (EAST, REAR), "E")         # s = v - FRONT, outward = east
sv = lambda v: v - FRONT
S_WH = sv(4.50)                                         # white panels end
S_MID = sv(MID)
Z_EP = lambda s: PF if s < S_MID else PR                # parapet top along the wall

# service door on the rear block (not seen in any imagery: the likely kitchen door; low confidence)
DE0, DE1 = sv(17.20), sv(18.20)
Z_ED = round(max(ter_xy(*E.P(x, OFF_E + 0.25, 0.0).xy) for x in (DE0, (DE0 + DE1) / 2, DE1)) + 0.02, 3)
print("EAST DOOR SILL", Z_ED)
hole(E, DE0, DE1, Z_ED, Z_ED + 2.15, nobot=True, rev=SIDING)
E.rect_w(E.mb, DE0, DE1, Z_ED, Z_ED + 2.15, 0.01, METAL)
frame(E, DE0, DE1, Z_ED, Z_ED + 2.15, m=DARK, w=0.01, fw=0.05, d=0.03)
E.box(E.db, DE1 - 0.20, DE1 - 0.12, 0.01, 0.07, Z_ED + 0.95, Z_ED + 1.05, DARK, "FTDLR")                 # handle
E.box(E.db, (DE0 + DE1) / 2 - 0.10, (DE0 + DE1) / 2 + 0.10, OFF_E, OFF_E + 0.15, Z_ED + 2.35, Z_ED + 2.55, DARK,
      "FTDLR")                                                                                              # lamp
_elo = min(ter_xy(*E.P(x, OFF_E + 0.2, 0.0).xy) for x in (DE0, DE1))
E.box(E.mb, DE0 - 0.05, DE1 + 0.05, 0.0, OFF_E + 0.20, _elo - 0.05, Z_ED, METAL, "FTLR")                   # step

skin(E, Z_BASE, PF, WHITE, s0=-OFF, s1=S_WH, w_out=OFF_E)
skin(E, Z_BASE, PF, SIDING, s0=S_WH, s1=S_MID, w_out=OFF_E)
skin(E, Z_BASE, PR, SIDING, s0=S_MID, s1=E.L + OFF_E, w_out=OFF_E)
E.rect_z(E.mb, S_MID, E.L + OFF_E, 0.0, OFF_E, PR, 1, SIDING)            # top of the skin under the coping
E.rect_s(E.mb, E.L + OFF_E, 0.0, OFF_E, Z_BASE, PR, 1, SIDING)
# the front block's exposed east wall end above the rear parapet (s = S_MID, Z 9.00..12.86) is the back wall's skin
joints(E, [("h", z, -OFF, S_WH) for z in (7.60, Z_UW0, Z_UW1, 11.85)] +
       [("v", sv(2.10), Z_BASE + 0.3, PF - 0.02), ("v", S_WH - 0.011, Z_BASE + 0.3, PF - 0.02)], OFF_E)
ribs(E, S_WH, S_MID, Z_BASE, PF - 0.02, OFF_E)
_rz0 = lambda s: Z_BASE if not (DE0 - 0.05 < s < DE1 + 0.05) else Z_ED + 2.15
ribs(E, S_MID, E.L, _rz0, PR - 0.02, OFF_E)
# grey cabinet hung on the wall (lidar: u 6.04..6.39, v 7.95..8.75, top 5.06) and the small box near the front
E.box(E.mb, sv(7.95), sv(8.75), OFF_E, 0.40, 3.90, 5.06, METAL, "FTDLR")
_g2 = ter_xy(*E.P(sv(2.4), OFF_E + 0.2, 0.0).xy)
E.box(E.mb, sv(2.15), sv(2.65), OFF_E, OFF_E + 0.22, _g2 + 0.45, _g2 + 1.05, METAL, "FTDLR")
emit_wall(E)

# ================================================================== NORTH: rear wall (yard) and the back wall of the front block
N = Wall("N", (EAST, REAR), (WEST, REAR), "N")          # s = EAST - u, outward = north
skin(N, Z_BASE, PR, SIDING, s0=-OFF_E, s1=N.L + OFF_E, w_out=OFF_E)
N.rect_s(N.mb, -OFF_E, 0.0, OFF_E, Z_BASE, PR, -1, SIDING)
N.rect_s(N.mb, N.L + OFF_E, 0.0, OFF_E, Z_BASE, PR, 1, SIDING)
ribs(N, 0.0, N.L, Z_BASE, PR - 0.02, OFF_E)
emit_wall(N)

B = Wall("B", (EAST, MID), (WEST, MID), "N")            # front block back wall above the rear roof
_zb = min(roof_r(u, MID) for u in (WEST, EAST)) - 0.10
skin(B, _zb, PF, SIDING, s0=-OFF_E, s1=B.L + OFF_E, w_out=OFF_E)
B.rect_s(B.mb, -OFF_E, 0.0, OFF_E, PR, PF, -1, SIDING)
B.rect_s(B.mb, B.L + OFF_E, 0.0, OFF_E, PR, PF, 1, SIDING)
_wb = MS["WALLBOX"]                                     # skip ribs behind the hung box
for a, b in ((0.0, EAST - _wb[1]), (EAST - _wb[0], B.L)):
    ribs(B, a, b, _zb + 0.12, PF - 0.02, OFF_E)
_s0, _s1 = EAST - _wb[1], EAST - _wb[0]
ribs(B, _s0, _s1, _wb[5], PF - 0.02, OFF_E)
emit_wall(B)

# ================================================================== WEST: above Pepper Space
WF = Wall("WF", (WEST, MID), (WEST, FRONT), "W")        # s = MID - v, outward = west
swf = lambda v: MID - v
P2V0, P2V1, P2T = PARTY_F2
S_WWH = swf(2.10)                                       # white corner return ends (pano QOiI: about 2.2 m +- 0.5)
# skin from the filler top (8.75, or 11.08 over the raised piece) to the parapet top; it sits on the filler
for a, b, z0, m in ((-OFF_E, swf(P2V1), PARTY_F_TOP, SIDING), (swf(P2V1), swf(P2V0), P2T, SIDING),
                    (swf(P2V0), S_WWH, PARTY_F_TOP, SIDING), (S_WWH, WF.L + OFF, PARTY_F_TOP, WHITE)):
    skin(WF, z0, PF, m, s0=a, s1=b, w_out=OFF_E)
    if m == SIDING:
        ribs(WF, max(a, 0.0), b, z0, PF - 0.02, OFF_E)
WF.rect_s(WF.mb, -OFF_E, 0.0, OFF_E, PARTY_F_TOP, PF, -1, SIDING)
joints(WF, [("h", z, S_WWH, WF.L + OFF) for z in (Z_UW0, Z_UW1, 11.85)] +
       [("v", S_WWH + 0.011, PARTY_F_TOP, PF - 0.02)], OFF_E)
emit_wall(WF)

WR = Wall("WR", (WEST, REAR), (WEST, MID), "W")
skin(WR, PARTY_R_TOP, PR, SIDING, s0=-OFF_E, s1=WR.L, w_out=OFF_E)
WR.rect_z(WR.mb, -OFF_E, WR.L, 0.0, OFF_E, PARTY_R_TOP, -1, SIDING)
WR.rect_s(WR.mb, -OFF_E, 0.0, OFF_E, PARTY_R_TOP, PR, -1, SIDING)
ribs(WR, 0.0, WR.L, PARTY_R_TOP, PR - 0.02, OFF_E)
emit_wall(WR)

# ================================================================== ROOFS: copings on both parapet rings
RM = MB()
CO = 0.03                                               # coping overhang beyond the skin
cf0 = FRONT - OFF - CO                                  # front coping outer edge
uw0, ue1 = WEST - OFF_E - CO, EAST + OFF_E + CO
# front ring
gbox(RM, uw0, WEST + T_W, cf0, MID + OFF_E + CO, PF, PF + 0.06, METAL)
gbox(RM, EAST - T_E, ue1, cf0, MID + OFF_E + CO, PF, PF + 0.06, METAL)
gbox(RM, WEST + T_W, EAST - T_E, cf0, FRONT0 + T_S, PF, PF + 0.06, METAL)
gbox(RM, WEST + T_W, EAST - T_E, MID - T_MID, MID + OFF_E + CO, PF, PF + 0.06, METAL)
# rear ring (W, E, N; the front block's back wall closes the south side)
gbox(RM, uw0, WEST + T_W, MID + OFF_E + CO, REAR + OFF_E + CO, PR, PR + 0.06, METAL)
gbox(RM, EAST - T_E, ue1, MID + OFF_E + CO, REAR + OFF_E + CO, PR, PR + 0.06, METAL)
gbox(RM, WEST + T_W, EAST - T_E, REAR - T_N, REAR + OFF_E + CO, PR, PR + 0.06, METAL)
# base flashing turned up the parapets inside both roof wells (0.25 m, light grey)
FL = 0.25
for rf, u0, u1, v0, v1 in ((roof_f, WEST + T_W, EAST - T_E, FRONT0 + T_S, MID - T_MID),
                           (roof_r, WEST + T_W, EAST - T_E, MID, REAR - T_N)):
    zf0 = lambda u, v, rf=rf: rf(u, v) - 0.02
    zf1 = lambda u, v, rf=rf: rf(u, v) + FL
    gprism(RM, rect(u0, u0 + 0.04, v0, v1), zf0, zf1, METAL, bottom=False)
    gprism(RM, rect(u1 - 0.04, u1, v0, v1), zf0, zf1, METAL, bottom=False)
    gprism(RM, rect(u0, u1, v1 - 0.04, v1), zf0, zf1, METAL, bottom=False)
    if rf is roof_f:
        gprism(RM, rect(u0, u1, v0, v0 + 0.04), zf0, zf1, METAL, bottom=False)
emit(RM, "F_Roofs", "ROOFS")

# ------------------------------------------------------------------ roof detail: unit louvres, fan grilles, stack cap
RD = MB()
UNITS = {n: (u0, u1, v0, v1, ht) for n, u0, u1, v0, v1, ht in MS["RTUS"]}
_west = Vector((*G(-1, 0), 0)) - Vector((*G(0, 0), 0))
for n in ("M_RTU_1", "M_RTU_1b", "M_RTU_2", "M_RTU_3", "M_RTU_4", "M_RTU_5"):
    u0, u1, v0, v1, zt = UNITS[n]
    zb = roof_r(u0, (v0 + v1) / 2)
    P0, P1 = Vector((*G(u0 - 0.012, v0 + 0.12), 0)), Vector((*G(u0 - 0.012, v1 - 0.12), 0))
    if zt - zb > 0.55:                                  # louvre panel on the W face
        RD.face([P0 + Vector((0, 0, zb + 0.15)), P1 + Vector((0, 0, zb + 0.15)), P1 + Vector((0, 0, zt - 0.15)),
                 P0 + Vector((0, 0, zt - 0.15))], _west, DARK)
    fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
    rr = min(u1 - u0, v1 - v0) * 0.28
    if n == "M_RTU_1":                                  # condensing unit: two fans
        for uu in (u0 + (u1 - u0) * 0.27, u0 + (u1 - u0) * 0.73):
            gbox(RD, uu - 0.45, uu + 0.45, fv - 0.45, fv + 0.45, zt, zt + 0.04, DARK)
    else:
        gbox(RD, fu - rr, fu + rr, fv - rr, fv + rr, zt, zt + 0.04, DARK)
su0, su1, sv0, sv1, st = UNITS["M_Stack_1"]             # exhaust stack: a rain cap on short legs, its top kept at
_sk = bpy.data.objects["M_Stack_1"]                     # the measured 9.70 (the massing box is cut down 0.24 under it)
for vx in _sk.data.vertices:
    if vx.co.z > st - 0.01:
        vx.co.z = st - 0.24
_sk.data.update()
gbox(RD, su0 - 0.08, su1 + 0.08, sv0 - 0.08, sv1 + 0.08, st - 0.06, st, METAL)
for uu, vv in ((su0, sv0), (su1 - 0.04, sv0), (su0, sv1 - 0.04), (su1 - 0.04, sv1 - 0.04)):
    gbox(RD, uu, uu + 0.04, vv, vv + 0.04, st - 0.24, st - 0.06, METAL)
emit(RD, "F_Roof_detail", "ROOF_DETAIL", collide=False)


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
mats_used = set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        mats_used |= {m.name for m in o.data.materials if m}
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats_used), sorted(mats_used))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
