# 413 South Craig Street, Union Grill (OSM way/172662341, amenity=restaurant, NOT CMU): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_413.blend \
#       --python blender/reference/craig_413/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_413_MASSING, no verify / save), then replaces M_Canopy_E with M_Cabinet_E:
#    the flat returns at h 1.98-2.16 off the rear wall sit only ~1.9 m above the yard (terrain 5.56-5.68), too low for a
#    door canopy, so they are read as the lid of a free-standing metal utility / storage cabinet (same plan, same top);
# 2. rebuilds every other child collection of CRAIG_413 (FACADE_W/E, ROOFS, TRIM_DETAIL, ROOF_DETAIL, SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Sep 2026, pano ApjC4... on S Craig
# St opposite 411 (heading 95, vertical fov 70: the whole front; heading 110, vfov 30: the storefront close up) and pano
# 7nfrLS... (heading 140, from the north). Horizontal positions: the band ends at px 655 / 1095 in the heading-95 view
# (f 496 px), which puts the camera 8.2 m out (the pano's own position gives 7.8 m), and s = 8.2 (tan a + 0.049) for each
# storefront edge (s = distance from the N corner along the front); the close-up agrees to ~0.1 m once its heading is
# fitted to the band's south end.
# Heights: the band top is lidar (Z 9.77); the band bottom / awning head is the lidar ledge at h 3.25 (Z 8.69), which
# matches the photo (band 1.07 m tall, letters 0.38..0.88 of it from the top).
#   WEST (S Craig St), all dark navy paint, north to south:
#   - s 0..0.45 navy pier; s 0.45..3.62 the wide bar front (folding windows, open in the pano, modelled closed: four
#     dark lights over a navy bulkhead); s 3.62..3.74 a slim light grey post;
#   - s 3.78..4.56 the entrance: a navy panelled door with an octagonal lite, a transom over it;
#   - s 4.62..5.40 a display window with the "UNION GRILL" logo etched high and the LATE NIGHT HAPPY HOUR poster;
#   - s 5.62..7.85 a dark window (behind the cafe umbrella: low confidence); s 7.85..8.17 navy pier;
#   - a black retractable awning across the full width (head Z 8.68, 1.55 m out, valance 7.42..7.72, white piping);
#   - the navy sign band Z 8.70..9.77: a white line at its foot, a gold line at its top, gold serif "UNION * GRILL"
#     (SIGN_1) and five black gooseneck lamps over the letters.
#   EAST (rear, Zebina Way yard): plain grey painted masonry, a service door north of the cabinet (no imagery).
#   ROOF: light tan membrane (massing), flashing up both party walls, metal copings, unit louvres / fan grilles, the
#     black pipe across the middle (top-down view).
# Frames: G = building grid (massing.py): u east (away from S Craig St), v north, TH 5.0 deg; Z = world.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_413", "CRAIG_413"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
FRONT, REAR, SOUTH = MS["FRONT"], MS["REAR"], MS["SOUTH"]
SOUTH_IN = MS["SOUTH_IN"]
north_v, roof_h = MS["north_v"], MS["roof_h"]
Z_BASE, hb = MS["Z_BASE"], MS["hb"]
dem_at = MS["dem_at"]
Z_BAND = Z(MS["SIGN_TOP"])                          # 9.77 sign-band top (lidar)
Z_RPARA = Z(MS["REAR_PARA_TOP"])                    # 9.29 rear parapet top (lidar)

OFF, GW = 0.12, 0.04                   # skin plane / glass plane (w, metres outward of the massing wall)

MASON, NAVY, MEMB, METAL = "MAT_PaintedMasonry", "MAT_PaintNavy", "MAT_RoofMembraneLight", "MAT_MetalGrey"
GLASS, DARK, WHITE, GOLD, AWN = "MAT_GlassDark", "MAT_MullionDark", "MAT_TrimWhite", "MAT_SignGold", "MAT_AwningBlack"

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark glazing (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # black frames, lamps, handles (shared)
mat(WHITE, (0.86, 0.85, 0.81), 0.6)                      # white piping / light post (shared)
mat(GOLD, (0.78, 0.62, 0.30), 0.35, 0.6)                 # gold sign line (the letters are SIGN_1 text)
mat(AWN, (0.05, 0.05, 0.06), 0.85, cull=False)           # black awning fabric (seen from above and below)
for n in (MASON, NAVY, MEMB, METAL):
    assert n in bpy.data.materials, n                    # from massing.py


def drop(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ terrain sampler (REF_terrain, what the sim walks on)
from mathutils.bvhtree import BVHTree

_TER = bpy.data.objects["REF_terrain"]
_TB = BVHTree.FromPolygons([_TER.matrix_world @ v.co for v in _TER.data.vertices],
                           [tuple(p.vertices) for p in _TER.data.polygons])


def ter_xy(x, y):
    h = _TB.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else dem_at(x, y)


def ter_g(u, v):
    return ter_xy(*G(u, v))


# ------------------------------------------------------------------ 1. M_Canopy_E -> M_Cabinet_E (free-standing box)
cu0, cu1, cv0, cv1, _cb, ctop = MS["CANOPY"]
drop("M_Canopy_E")
MS["prism"]("M_Cabinet_E", MS["rect"](cu0, cu1, cv0, cv1), hb, ctop, [METAL])

# ------------------------------------------------------------------ 2. clean the previous facade pass
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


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

    def frustum(s, mb, sc, wc, z0, z1, r0, r1, m, n=8):
        """vertical n-sided frustum (radius r0 at z0, r1 at z1), open top, closed bottom"""
        ring = lambda r, z: [(sc + r * math.cos(2 * math.pi * k / n), wc + r * math.sin(2 * math.pi * k / n), z)
                             for k in range(n)]
        A, B = ring(r0, z0), ring(r1, z1)
        for k in range(n):
            j = (k + 1) % n
            cx = (A[k][0] + A[j][0]) / 2 - sc
            cw = (A[k][1] + A[j][1]) / 2 - wc
            s.quad(mb, [A[k], A[j], B[j], B[k]], (cx, cw, (r0 - r1) * 0.5), m)
        s.quad(mb, A, (0, 0, -1), m)
        s.quad(mb, B, (0, 0, 1), m)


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


def frame(W, a, b, za, zt, m=DARK, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=()):
    """window frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    W.box(W.db, a, b, w, w + d, za, za + fw, m, "FT")
    W.box(W.db, a, a + fw, w, w + d, za, zt, m, "FR")
    W.box(W.db, b - fw, b, w, w + d, za, zt, m, "FL")
    W.box(W.db, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        W.box(W.db, a + fw, b - fw, w, w + d * 0.8, z - 0.035, z + 0.035, m, "FTD")
    for x in bars_s:
        W.box(W.db, x - 0.035, x + 0.035, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def sign(W, name, a, b, z0, z1, text, m, w0, d=0.03):
    sg = MB()
    W.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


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


ZR = lambda u, v: Z(roof_h(u, v))                       # world Z of the roof plane

# ================================================================== WEST: the S Craig St front
NV_F = north_v(FRONT)
W = Wall("W", (FRONT, NV_F), (FRONT, SOUTH), "W")       # s from the N corner, outward = west
L = W.L                                                 # 8.17
vs_ = lambda s: NV_F - s                                # s -> v on the front


def front_ground(a, b, w=0.35):
    """highest REF_terrain across s a..b, w out from the massing wall"""
    return max(ter_xy(*W.P(a + (b - a) * k / 6, w, 0.0).xy) for k in range(7))


Z_HEAD = 7.75                                           # storefront head (under the awning, photo estimate)
Z_AWN_TOP, AWN_P, Z_AWN_FR, Z_VAL = 8.68, 1.55, 7.72, 7.42   # awning head (lidar ledge), projection, front, valance
Z_BAND0 = 8.70                                          # sign-band foot (white line)
# storefront openings (s ranges from the heading-95 pano, see header)
BAR_A, BAR_B = 0.45, 3.62                               # wide bar front
POST_A, POST_B = 3.62, 3.74                             # light grey post
DR_A, DR_B = 3.78, 4.56                                 # entrance door
DW_A, DW_B = 4.62, 5.40                                 # display window (logo + poster)
SW_A, SW_B = 5.62, 7.85                                 # south window (behind the umbrella: low confidence)

Z_SILL_DOOR = round(front_ground(DR_A, DR_B, 0.30) + 0.02, 3)
print("FRONT DOOR SILL", Z_SILL_DOOR, "sidewalk N/S", round(front_ground(0, 0.3), 3), round(front_ground(7.9, 8.1), 3))
Z_BAR_SILL = round(front_ground(BAR_A, BAR_B) + 0.45, 2)  # low bulkhead under the folding windows
Z_WIN_SILL = round(front_ground(DW_A, SW_B) + 0.55, 2)    # display / south window bulkhead

# --- bar front: four dark lights (closed folding windows) over a navy bulkhead
hole(W, BAR_A, BAR_B, Z_BAR_SILL, Z_HEAD, rev=NAVY)
W.rect_w(W.mb, BAR_A, BAR_B, Z_BAR_SILL, Z_HEAD, GW, GLASS)
_bw = (BAR_B - BAR_A) / 4
frame(W, BAR_A, BAR_B, Z_BAR_SILL, Z_HEAD, fw=0.07, bars_s=[BAR_A + _bw * k for k in (1, 2, 3)])
W.box(W.mb, BAR_A - 0.02, BAR_B + 0.02, OFF, OFF + 0.06, Z_BAR_SILL - 0.06, Z_BAR_SILL, NAVY, "FTDLR")   # sill
# --- slim light grey post between the bar front and the door
W.box(W.mb, POST_A + 0.01, POST_B - 0.01, OFF, OFF + 0.04, Z_BASE, Z_HEAD + 0.05, WHITE, "FTLR")

# --- entrance: navy panelled door with an octagonal lite, transom over, threshold on the sidewalk
Z_DT = Z_SILL_DOOR + 2.25                               # door head; transom above to Z_HEAD
hole(W, DR_A, DR_B, Z_SILL_DOOR, Z_HEAD, nobot=True, rev=NAVY)
W.rect_w(W.mb, DR_A, DR_B, Z_SILL_DOOR, Z_DT, GW, NAVY)                 # door leaf (collides)
W.rect_w(W.mb, DR_A, DR_B, Z_DT, Z_HEAD, GW, GLASS)                     # transom glass
frame(W, DR_A, DR_B, Z_SILL_DOOR, Z_HEAD, m=NAVY, fw=0.07, bars_z=[Z_DT])
_dc = (DR_A + DR_B) / 2
W.ngon(W.db, _dc, Z_SILL_DOOR + 1.55, 0.21, GW + 0.03, NAVY)          # octagonal lite surround
W.ngon(W.db, _dc, Z_SILL_DOOR + 1.55, 0.16, GW + 0.035, GLASS)        # octagonal lite
for z0, z1 in ((Z_SILL_DOOR + 0.20, Z_SILL_DOOR + 0.95),):            # raised bottom panel
    W.box(W.db, DR_A + 0.15, DR_B - 0.15, GW, GW + 0.025, z0, z1, NAVY, "FTDLR")
W.box(W.db, DR_B - 0.17, DR_B - 0.13, GW + 0.03, GW + 0.09, Z_SILL_DOOR + 0.95, Z_SILL_DOOR + 1.20, GOLD, "FTDLR")
W.box(W.db, DR_B - 0.17, DR_B - 0.13, GW, GW + 0.06, Z_SILL_DOOR + 0.96, Z_SILL_DOOR + 1.00, GOLD, "FTDLR")
W.box(W.db, DR_B - 0.17, DR_B - 0.13, GW, GW + 0.06, Z_SILL_DOOR + 1.15, Z_SILL_DOOR + 1.19, GOLD, "FTDLR")
_dlo = min(ter_xy(*W.P(x, 0.25, 0.0).xy) for x in (DR_A, DR_B))
W.box(W.mb, DR_A - 0.04, DR_B + 0.04, 0.0, 0.26, _dlo - 0.05, Z_SILL_DOOR, METAL, "FTLR")              # threshold

# --- display window (logo etched high, happy-hour poster) and the south window
for a, b in ((DW_A, DW_B), (SW_A, SW_B)):
    hole(W, a, b, Z_WIN_SILL, Z_HEAD, rev=NAVY)
    W.rect_w(W.mb, a, b, Z_WIN_SILL, Z_HEAD, GW, GLASS)
    frame(W, a, b, Z_WIN_SILL, Z_HEAD, fw=0.07)
    W.box(W.mb, a - 0.02, b + 0.02, OFF, OFF + 0.06, Z_WIN_SILL - 0.06, Z_WIN_SILL, NAVY, "FTDLR")      # sill
sign(W, "SIGN_2", DW_A + 0.10, DW_B - 0.10, Z_WIN_SILL + 0.45, Z_WIN_SILL + 1.45,
     "LATE NIGHT\nHAPPY HOUR\n^HALF PRICE", NAVY, GW + 0.005, 0.01)
sign(W, "SIGN_3", DW_A + 0.12, DW_B - 0.12, Z_HEAD - 0.70, Z_HEAD - 0.20, "UNION\nGRILL", GLASS, GW + 0.005, 0.005)

# --- sign band: white foot line, gold top line, SIGN_1 letters, coping cap
W.box(W.db, 0.0, L, OFF, OFF + 0.03, Z_BAND0, Z_BAND0 + 0.05, WHITE, "FTD")
W.box(W.db, 0.0, L, OFF, OFF + 0.015, Z_BAND - 0.07, Z_BAND - 0.03, GOLD, "FTD")
sign(W, "SIGN_1", 0.30, L - 0.30, 8.82, 9.40, "\u2605 UNION \u2605 GRILL \u2605", NAVY, OFF, 0.02)

# --- skin (navy, base .. band top) and the end returns
skin(W, Z_BASE, Z_BAND, NAVY)
# N end: a navy closer 1.5 cm into the 2 cm slot against craig_411's south wall (v -8.61), 0.30 m deep, so no grey
#   M_Main masonry shows in the slot (review defect 5); stops 5 mm short of 411's plane.
W.box(W.mb, -0.015, 0.0, -0.30, OFF, Z_BASE, Z_BAND, NAVY, "FLT")
# S end: the navy return runs back to u 1.42, past craig_417's front (u 1.40), 5 mm south of M_Main's south face so the
#   two never share a plane (review defect 2: the Street View pano heading 118 shows a navy return here).
W.box(W.mb, L, L + 0.005, -0.42, OFF, Z_BASE, Z_BAND, NAVY, "FRT")
emit_wall(W)

# coping cap on the band (massing band u 1.01..1.95)
cp = MB()
gbox(cp, FRONT - OFF - 0.03, FRONT + MS["SIGN_D"] + 0.03, SOUTH_IN, north_v(FRONT) - 0.01, Z_BAND, Z_BAND + 0.05,
     NAVY)
emit(cp, "F_W_coping", "FACADE_W")

# --- awning (black fabric, white piping on the valance), roller box, folding arms: no collision
AW = Wall("W_awning", (FRONT, NV_F), (FRONT, SOUTH), "W")
a0, a1 = 0.04, L - 0.04
wf = OFF + AWN_P
T = 0.03
for zt, sg in ((0.0 + T, 1), (0.0, -1)):                                # top / underside of the sloped fabric
    AW.quad(AW.db, [(a0, OFF + 0.05, Z_AWN_TOP + zt), (a1, OFF + 0.05, Z_AWN_TOP + zt),
                    (a1, wf, Z_AWN_FR + zt), (a0, wf, Z_AWN_FR + zt)],
            (0, sg * (Z_AWN_TOP - Z_AWN_FR), sg * AWN_P), AWN)
for sc, sg in ((a0, -1), (a1, 1)):                                      # fabric edges
    AW.quad(AW.db, [(sc, OFF + 0.05, Z_AWN_TOP), (sc, wf, Z_AWN_FR), (sc, wf, Z_AWN_FR + T),
                    (sc, OFF + 0.05, Z_AWN_TOP + T)], (sg, 0, 0), AWN)
AW.box(AW.db, a0, a1, wf - 0.02, wf + 0.01, Z_VAL, Z_AWN_FR + T, AWN, "FBDLR")             # valance
AW.box(AW.db, a0, a1, wf + 0.01, wf + 0.03, Z_AWN_FR - 0.04, Z_AWN_FR + 0.02, WHITE, "FTDLR")   # piping
AW.box(AW.db, a0, a1, OFF, OFF + 0.16, Z_AWN_TOP - 0.10, Z_AWN_TOP + 0.04, AWN, "FTDLR")        # roller box
for sc in (0.45, L / 2, L - 0.45):                                      # folding arms (wall bracket -> front bar)
    zw = Z_HEAD + 0.08
    AW.quad(AW.db, [(sc - 0.025, OFF, zw), (sc + 0.025, OFF, zw), (sc + 0.025, wf - 0.03, Z_AWN_FR - 0.02),
                    (sc - 0.025, wf - 0.03, Z_AWN_FR - 0.02)], (0, Z_AWN_FR - zw, -AWN_P), DARK)
    AW.box(AW.db, sc - 0.06, sc + 0.06, OFF, OFF + 0.05, zw - 0.10, zw + 0.06, DARK, "FTDLR")
emit(AW.db, "F_W_awning", DETAIL, collide=False)

# --- five black gooseneck lamps over the letters (on the band face near its top)
LP = Wall("W_lamps", (FRONT, NV_F), (FRONT, SOUTH), "W")
for sc in (1.40, 2.85, 4.25, 5.70, 7.15):              # s from the heading-95 pano
    LP.box(LP.db, sc - 0.06, sc + 0.06, OFF, OFF + 0.03, 9.56, 9.70, DARK, "FTDLR")             # wall plate
    LP.box(LP.db, sc - 0.015, sc + 0.015, OFF + 0.03, OFF + 0.42, 9.66, 9.69, DARK, "FTDLR")    # arm
    LP.box(LP.db, sc - 0.015, sc + 0.015, OFF + 0.40, OFF + 0.43, 9.62, 9.69, DARK, "FTDLR")    # neck
    LP.frustum(LP.db, sc, OFF + 0.43, 9.50, 9.62, 0.14, 0.05, DARK)                           # shade
emit(LP.db, "F_W_lamps", DETAIL, collide=False)

# ================================================================== EAST: rear on the Zebina Way yard
E = Wall("E", (REAR, SOUTH), (REAR, north_v(REAR)), "E")            # s from the S corner, outward = east
sE = lambda v: v - SOUTH
DE0, DE1 = sE(-9.60), sE(-8.70)                                     # service door north of the cabinet (estimate)
Z_YARD = round(max(ter_xy(*E.P(x, OFF + 0.10, 0.0).xy) for x in (DE0, (DE0 + DE1) / 2, DE1)) + 0.01, 3)
print("REAR DOOR SILL", Z_YARD)
hole(E, DE0, DE1, Z_YARD, Z_YARD + 2.15, nobot=True, rev=MASON)
E.rect_w(E.mb, DE0, DE1, Z_YARD, Z_YARD + 2.15, 0.04, METAL)
frame(E, DE0, DE1, Z_YARD, Z_YARD + 2.15, m=DARK, w=0.04, fw=0.05, d=0.03)
E.box(E.mb, DE0 - 0.05, DE1 + 0.05, 0.0, OFF + 0.10, Z_YARD - 0.08, Z_YARD, METAL, "FTLR")       # threshold
E.box(E.db, DE1 - 0.20, DE1 - 0.12, 0.04, 0.09, Z_YARD + 0.95, Z_YARD + 1.05, DARK, "FTDLR")     # handle
E.box(E.db, (DE0 + DE1) / 2 - 0.10, (DE0 + DE1) / 2 + 0.10, OFF, OFF + 0.15, Z_YARD + 2.35, Z_YARD + 2.55, DARK,
      "FTDLR")                                                                                    # lamp
skin(E, Z_BASE, Z_RPARA, MASON)
E.rect_s(E.mb, 0.0, 0.0, OFF, Z_BASE, Z_RPARA, -1, MASON)
E.rect_s(E.mb, E.L, 0.0, OFF, Z_BASE, Z_RPARA, 1, MASON)
emit_wall(E)

# ================================================================== ROOFS: copings, party-wall flashing
RM = MB()
r0 = REAR - MS["REAR_PARA_D"]
gbox(RM, r0 - 0.03, REAR + OFF + 0.04, SOUTH_IN, north_v(REAR) - 0.01, Z_RPARA, Z_RPARA + 0.05, METAL)  # rear coping
uF = FRONT + MS["SIGN_D"]
FL_W, FL_H = 0.20, 0.30                                 # base flashing turned up the neighbours' walls
gprism(RM, [(uF, north_v(uF) - FL_W), (r0, north_v(r0) - FL_W), (r0, north_v(r0) - 0.01), (uF, north_v(uF) - 0.01)],
       lambda u, v: ZR(u, v) - 0.03, lambda u, v: ZR(u, v) + FL_H, METAL)
cu0_ = MS["CURB"][0]
gprism(RM, [(uF, SOUTH_IN), (cu0_, SOUTH_IN), (cu0_, SOUTH + FL_W), (uF, SOUTH + FL_W)],
       lambda u, v: ZR(u, v) - 0.03, lambda u, v: ZR(u, v) + FL_H, METAL)
emit(RM, "F_Roofs", "ROOFS")

# ------------------------------------------------------------------ roof detail: unit louvres, fan grilles, pipe
RD = MB()
UNITS = {n: (u0, u1, v0, v1, ht) for n, u0, u1, v0, v1, ht in MS["RTUS"]}
WEST = Vector((*G(-1, 0), 0)) - Vector((*G(0, 0), 0))
for n in ("M_RTU_1", "M_RTU_2", "M_RTU_3", "M_RTU_4", "M_RTU_5", "M_RTU_6"):
    u0, u1, v0, v1, ht = UNITS[n]
    zt = Z(ht)
    zb = ZR(u0, (v0 + v1) / 2)
    P0, P1 = Vector((*G(u0 - 0.012, v0 + 0.15), 0)), Vector((*G(u0 - 0.012, v1 - 0.15), 0))
    if zt - zb > 0.6:                                   # louvre panel on the W face
        RD.face([P0 + Vector((0, 0, zb + 0.20)), P1 + Vector((0, 0, zb + 0.20)), P1 + Vector((0, 0, zt - 0.20)),
                 P0 + Vector((0, 0, zt - 0.20))], WEST, DARK)
    fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
    rr = min(u1 - u0, v1 - v0) * 0.28
    if n == "M_RTU_1":                                  # two units side by side (top-down): two fans + a seam
        for vv in (v0 + (v1 - v0) * 0.27, v0 + (v1 - v0) * 0.73):
            gbox(RD, fu - 0.45, fu + 0.45, vv - 0.45, vv + 0.45, zt, zt + 0.04, DARK)
        gbox(RD, u0 - 0.01, u1 + 0.01, fv - 0.03, fv + 0.03, zb + 0.05, zt + 0.01, METAL)
    else:
        gbox(RD, fu - rr, fu + rr, fv - rr, fv + rr, zt, zt + 0.04, DARK)
# one black cable lying on the membrane (top-down view): from the east side of M_RTU_2 curving south-east to the south
#   party wall (review defect 4)
CABLE = [(16.9, -13.0), (18.8, -14.4), (20.6, -15.8), (21.8, -16.55)]
CR = 0.035
for (ua, va), (ub, vb) in zip(CABLE, CABLE[1:]):
    dl = math.hypot(ub - ua, vb - va)
    nu, nv = -(vb - va) / dl * CR, (ub - ua) / dl * CR
    eu, ev = (ub - ua) / dl * CR, (vb - va) / dl * CR             # overlap the joints by one radius
    gprism(RD, [(ua - eu - nu, va - ev - nv), (ub + eu - nu, vb + ev - nv), (ub + eu + nu, vb + ev + nv),
                (ua - eu + nu, va - ev + nv)], lambda u, v: ZR(u, v) + 0.02, lambda u, v: ZR(u, v) + 0.08, DARK,
           bottom=False)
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
