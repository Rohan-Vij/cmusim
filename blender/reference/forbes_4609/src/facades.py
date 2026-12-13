# Pepper Space, 4609 Forbes Avenue (OSM way/172658860, amenity=restaurant, NOT CMU): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_4609.blend \
#       --python blender/reference/forbes_4609/src/facades.py
# 1. re-execs massing.py (rebuilds FORBES_4609_MASSING, no verify / save), then pulls the Forbes face of the massing
#    (M_Front, M_Parapet_F) back by FRONT_SHIFT = 0.20 m, from v -0.20 to v 0.00, so that the white panel skin can go on
#    at OFF = 0.20 m: the skin plane is the measured front (v -0.20, front-parapet returns at -0.14..-0.25) and the
#    storefront glass is recessed 0.16 m behind it;
# 2. rebuilds every other child collection of FORBES_4609 (FACADE_S, FACADE_N, ROOFS, TRIM_DETAIL, ROOF_DETAIL,
#    SIGN_DETAIL); 3. box UVs; 4. lidar check; save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Nov 2024, pano mpxxYNBk... on
# the south side of Forbes opposite the building (heading 350 fov 60: the whole front; heading 10 pitch 20: the upper
# block, vent and roof edge). Scale from the 8.14 m front and the 5.04 m sidewalk-to-coping height (about 69 px/m;
# cross-checked on Chipotle's canopy, which reads 6.0-6.2 against its measured 5.86-6.17). Heights +-0.15 m.
#   SOUTH (Forbes Ave), flat white panels from the sidewalk to the coping (8.02), thin dark bronze coping:
#   - storefront u -7.47..-0.62, head 6.03, dark bronze aluminium: a single glass door u -7.47..-6.50 (pull handle on
#     the east stile) with a narrow sidelight to -6.03, both under a transom bar at sill + 2.20 (the white 4609 on the
#     transom over the door); a wide post -6.03..-5.87; five fixed lights to the east, mullions at u -4.69, -3.88,
#     -3.42 (a narrow 0.35 m light between these two) and -2.15, over a low grey concrete curb (0.25 m);
#   - the black sign cabinet u -6.75..-3.05, Z 6.30..7.67, 0.12 m proud; the round red / white pepper logo at its left
#     end (artwork, not traced: a plain white disc, the swirl's colour, SIGN_3 with a note); PEPPER SPACE in white capitals with 川悦喆 in
#     smaller characters under it (SIGN_1);
#   - panel joints continuing the storefront jambs up to the coping, and one east of the sign (u -3.00).
#   UPPER BLOCK front wall (v 3.30, visible over the parapet): white painted, a dark bronze eave fascia along the top
#     (the roof strip's front edge, 0.2 m out), a grey vent pipe on its face.
#   NORTH: the upper block's rear wall above the kitchen roof and the kitchen block's rear wall: plain painted (not seen
#     from any public view; Google 3D shows grey / white paint). No rear door is modelled: the kitchen roof (6.8) is only
#     1.5 m over the rear ground (5.3), so no door can stand there.
#   ROOFS: coping caps on the three parapets, base flashing in the front roof well, unit louvres and fan grilles, duct
#     seams, the brown turbine ventilator by Stern's wall (Street View) and a small black vent stack.
# Frames: G = building grid (massing.py, the forbes_4611_chipotle grid): u east (toward Chipotle), v north (away from
# Forbes), TH 2.5 deg; Z = world. Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_4609", "FORBES_4609"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py", encoding="utf-8").read(), MS)          # fresh massing (no verify / save)
G, rect, dem_at = MS["G"], MS["rect"], MS["dem_at"]
WEST, EAST, FRONT0, REAR = MS["WEST"], MS["EAST"], MS["FRONT"], MS["REAR"]
UP_F, UP_R0, UP_B, SE_U0 = MS["UP_F"], MS["UP_R0"], MS["UP_B"], MS["SE_U0"]
roof_front, roof_slope, roof_main, roof_rear = MS["roof_front"], MS["roof_slope"], MS["roof_main"], MS["roof_rear"]
PF, PARA_F_D = MS["PARA_F_TOP"], MS["PARA_F_D"]                     # 8.02 front parapet top, its depth
UP_B_COPE, REAR_COPE = MS["UP_B_COPE"], MS["REAR_COPE"]             # (v0, top) of the two rear copings
Z_BASE = MS["Z_BASE"]

FRONT_SHIFT = 0.20
FRONT = FRONT0 + FRONT_SHIFT  # 0.00: massing front face after the shift
OFF, GW = 0.20, 0.04          # skin plane (v -0.20, the measured front) / glass plane, metres out of the massing face
PARA_B = FRONT0 + 0.01 + PARA_F_D                                   # back face of the front parapet (v 0.31)

WHITE, PAINT, METAL = "MAT_WhitePanel", "MAT_PaintedMasonry", "MAT_MetalGrey"
GLASS, DARK, SIGNM, LOGO = "MAT_GlassDark", "MAT_DarkBronze", "MAT_SignDark", "MAT_SignWhite"
BUFF = "MAT_BuffBrick"        # export pass: the exposed west return, clad as the Joseph Stern Building's flank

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark storefront glazing (shared)
mat(DARK, (0.12, 0.10, 0.08), 0.5, 0.4)                  # dark bronze frames, coping, fascia, sign cabinet (shared)
mat(SIGNM, (0.07, 0.07, 0.08), 0.5, 0.2)                 # black sign face under the drawn text (sign node only)
mat(LOGO, (0.88, 0.88, 0.86), 0.5)                       # the logo disc: mostly white swirl (sign node only; shared)
mat(BUFF, (0.78, 0.70, 0.55), 0.85)                      # neutral buff masonry (shared name), Stern flank stand-in
for n in (WHITE, PAINT, METAL):
    assert n in bpy.data.materials, n                    # from massing.py


# ------------------------------------------------------------------ 1. pull the massing's Forbes face back
def _v(x, y):
    dx, dy = x - MS["OX"], y - MS["OY"]
    return -dx * MS["_s"] + dy * MS["_c"]


_ns = Vector((-MS["_s"], MS["_c"], 0.0))           # +v in world xy
_moved = 0
for o in mcoll.objects:
    if o.name not in ("M_Front", "M_Parapet_F"):
        continue
    me = o.data
    for vx in me.vertices:
        if abs(_v(vx.co.x, vx.co.y) - FRONT0) < 0.03:
            vx.co += _ns * FRONT_SHIFT
            _moved += 1
    me.update()
print("FRONT_SHIFT moved verts", _moved)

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


def vcyl(mb, u, v, r, z0, z1, m, n=8, top=True, bottom=False, r1=None):
    """vertical cylinder (or frustum, top radius r1) at grid point (u, v), world Z z0..z1"""
    r1 = r if r1 is None else r1
    c = Vector((*G(u, v), 0.0))
    ring = [Vector((math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), 0.0)) for k in range(n)]
    lo = [c + d * r + Vector((0, 0, z0)) for d in ring]
    hi = [c + d * r1 + Vector((0, 0, z1)) for d in ring]
    for k in range(n):
        j = (k + 1) % n
        mb.face([lo[k], lo[j], hi[j], hi[k]], ring[k] + ring[j], m)
    if top and r1 > 1e-4:
        mb.face(hi, (0, 0, 1), m)
    if bottom:
        mb.face(lo[::-1], (0, 0, -1), m)


# ================================================================== SOUTH: the Forbes Ave front
S = Wall("S", (WEST, FRONT), (EAST, FRONT), "S")        # s = u - WEST, outward = south
L = S.L                                                 # 8.14
su = lambda u: u - WEST


def front_ground(a, b, w=0.35):
    """highest REF_terrain across s a..b, w out from the massing wall"""
    return max(ter_xy(*S.P(a + (b - a) * k / 6, w, 0.0).xy) for k in range(7))


SF_A, SF_B = su(-7.47), su(-0.62)                       # storefront opening (outer frame edges)
DR_A, DR_B = su(-7.47), su(-6.50)                       # glass door (with its frame)
SL_B = su(-6.03)                                        # sidelight east edge
POST_A, POST_B = su(-6.03), su(-5.87)                   # wide post east of the sidelight
MULS = [su(u) for u in (-4.69, -3.88, -3.42, -2.15)]    # mullions between the fixed lights
Z_SW = round(front_ground(SF_A, SF_B, OFF + 0.30), 3)   # sidewalk at the storefront
Z_SILL = round(front_ground(DR_A, DR_B, OFF + 0.30) + 0.02, 3)
Z_DH = Z_SILL + 2.20                                    # door head / transom bar (photo 5.19)
Z_SFH = 6.03                                            # storefront head (photo)
Z_CURB = Z_SW + 0.25                                    # grey concrete curb under the fixed lights
SG_A, SG_B, SG_Z0, SG_Z1, SG_D = su(-6.75), su(-3.05), 6.30, 7.67, 0.12   # sign cabinet
print("FRONT DOOR SILL", Z_SILL, "sidewalk", Z_SW, "W/E", round(front_ground(0, 0.4), 3),
      round(front_ground(L - 0.4, L), 3))

# --- storefront: one opening, glass at GW, dark bronze frame members; glass and door leaf collide
hole(S, SF_A, SF_B, Z_SILL - 0.02, Z_SFH, nobot=True, rev=DARK)
S.rect_w(S.mb, SF_A, SF_B, Z_SILL - 0.02, Z_SFH, GW, GLASS)
frame(S, SF_A, SF_B, Z_SILL - 0.02, Z_SFH, fw=0.06, d=0.06)
S.box(S.db, SF_A + 0.06, POST_A, GW, GW + 0.05, Z_DH - 0.04, Z_DH + 0.04, DARK, "FTD")       # transom bar
S.box(S.db, DR_B - 0.03, DR_B + 0.03, GW, GW + 0.06, Z_SILL, Z_SFH - 0.06, DARK, "FLR")      # door / sidelight jamb
S.box(S.db, POST_A, POST_B, GW, GW + 0.07, Z_SILL, Z_SFH, DARK, "FLR")                       # wide post
for x in MULS:
    S.box(S.db, x - 0.035, x + 0.035, GW, GW + 0.06, Z_SILL, Z_SFH - 0.06, DARK, "FLR")
S.box(S.db, DR_B + 0.03, SL_B, GW, GW + 0.05, Z_SILL, Z_SILL + 0.12, DARK, "FT")            # sidelight bottom rail
# grey concrete curb under the fixed lights (collides; 0.25 m, the player steps on it)
S.box(S.mb, POST_A, SF_B, GW, OFF - 0.02, Z_SW - 0.05, Z_CURB, METAL, "FTLR")
# door leaf: dark stiles and rails, a vertical pull handle on the east stile, the threshold on the sidewalk
LA, LB = DR_A + 0.06, DR_B - 0.03
S.box(S.db, LA, LA + 0.09, GW, GW + 0.05, Z_SILL, Z_DH - 0.04, DARK, "FLR")
S.box(S.db, LB - 0.09, LB, GW, GW + 0.05, Z_SILL, Z_DH - 0.04, DARK, "FLR")
S.box(S.db, LA + 0.09, LB - 0.09, GW, GW + 0.05, Z_SILL, Z_SILL + 0.22, DARK, "FTD")
S.box(S.db, LA + 0.09, LB - 0.09, GW, GW + 0.05, Z_DH - 0.13, Z_DH - 0.04, DARK, "FTD")
S.box(S.db, LB - 0.16, LB - 0.13, GW + 0.05, GW + 0.10, Z_SILL + 0.80, Z_SILL + 1.45, METAL, "FTDLR")
_dlo = min(ter_xy(*S.P(x, OFF + 0.25, 0.0).xy) for x in (DR_A, DR_B))
S.box(S.mb, DR_A, DR_B, 0.0, OFF + 0.02, _dlo - 0.05, Z_SILL, METAL, "FTLR")                 # threshold

# --- white panel skin from the base to the parapet top, returns at both ends; joints
skin(S, Z_BASE, PF, WHITE)
# West return (review medium 2): the procedural Joseph Stern Building (way/172661098) stops at its OSM front, v 0.77,
#   about 1 m behind our front skin (v -0.20); in reality Stern's front is flush with ours. The exposed return
#   (v -0.20..0.80, from the base to the coping top) is clad 2 cm out of our west line in neutral buff masonry so it
#   reads as Stern's flank rather than as a white notch. It replaces the white skin return and hides the M_Front /
#   M_Parapet_F side faces and the coping end behind it; it runs 3 cm into the procedural Stern box at v 0.77.
_SW = Wall("SW", (WEST - 0.02, 0.80), (WEST - 0.02, FRONT - OFF), "S")   # a->b runs south, so outward = west
_SW.rect_w(_SW.mb, 0.0, _SW.L, Z_BASE, PF + 0.05, 0.0, BUFF)
emit(_SW.mb, "F_SW_return", "FACADE_S")
S.rect_s(S.mb, L, 0.0, OFF, Z_BASE, PF, 1, WHITE)                # east return (0.12 m proud of Chipotle's skin)
# panel joints (review low 3): the storefront jambs, plus the regular ~1.3 m joints across the sign band (u -6.64,
#   -5.32, -4.00, broken by the sign cabinet) and the stronger joint just east of the sign at u -2.70 (was -3.00)
_J = [("v", SF_A, Z_SFH, PF - 0.02), ("v", SF_B, Z_SFH, PF - 0.02), ("v", su(-2.70), Z_SFH, PF - 0.02)]
for _u in (-6.64, -5.32, -4.00):
    _J += [("v", su(_u), Z_SFH, SG_Z0), ("v", su(_u), SG_Z1, PF - 0.02)]
joints(S, _J, OFF)

# --- sign cabinet (black box), the logo disc (SIGN_3) and the lettering face (SIGN_1)
SC = MB()
S.box(SC, SG_A, SG_B, OFF, OFF + SG_D, SG_Z0, SG_Z1, DARK, "FTDLR")
emit(SC, "F_S_sign_cabinet", "SIGN_DETAIL", collide=False)
LG = MB()
S.ngon(LG, su(-6.12), (SG_Z0 + SG_Z1) / 2, 0.58, OFF + SG_D + 0.004, LOGO, n=16, rot=0.0)
ob = emit(LG, "SIGN_3", "SIGN_DETAIL", collide=False)
ob["text"] = "(Pepper Space logo: a red and white pepper in a white swirl; artwork, not traced)"
SG = MB()
S.quad(SG, [(su(-5.45), OFF + SG_D + 0.004, SG_Z0 + 0.06), (SG_B - 0.08, OFF + SG_D + 0.004, SG_Z0 + 0.06),
            (SG_B - 0.08, OFF + SG_D + 0.004, SG_Z1 - 0.06), (su(-5.45), OFF + SG_D + 0.004, SG_Z1 - 0.06)],
       (0, 1, 0), SIGNM)
ob = emit(SG, "SIGN_1", "SIGN_DETAIL", collide=False)
ob["text"] = "PEPPER SPACE\n^川悦喆"
# --- the white 4609 on the transom over the door (SIGN_2)
NB = MB()
_NW = GW + 0.010                                        # 1 cm proud of the transom glass (review low 6; was 4 mm)
S.quad(NB, [(su(-7.30), _NW, 5.48), (su(-6.86), _NW, 5.48), (su(-6.86), _NW, 5.72),
            (su(-7.30), _NW, 5.72)], (0, 1, 0), GLASS)
ob = emit(NB, "SIGN_2", "SIGN_DETAIL", collide=False)
ob["text"] = "4609"

emit_wall(S)

# ================================================================== UPPER BLOCK front wall (over the front roof)
UF = Wall("UF", (WEST, UP_F), (EAST, UP_F), "S")        # s = u - WEST, outward = south (the massing face is the wall)
Z_UF = roof_slope(0, UP_F)                              # 9.90 wall top / roof strip edge
UD = MB()
UF.box(UD, -0.0, UF.L, 0.0, 0.20, Z_UF - 0.26, Z_UF + 0.06, DARK, "FTDLR")      # dark bronze eave fascia
pu = -2.60                                                                       # grey vent pipe on the wall
_pz0 = roof_front(pu, UP_F) + 1.25
UF.box(UD, su(pu) - 0.05, su(pu) + 0.05, 0.0, 0.16, _pz0 - 0.05, _pz0 + 0.05, METAL, "FTDLR")
vcyl(UD, pu, UP_F - 0.13, 0.05, _pz0 - 0.05, Z_UF - 0.26, METAL)
emit(UD, "F_UF_detail", DETAIL, collide=False)

# ================================================================== ROOFS: copings, flashing
RM = MB()
CO = 0.03
# front parapet: dark bronze cap from the skin face to the parapet back
gbox(RM, WEST, EAST, FRONT - OFF - CO, PARA_B + CO, PF, PF + 0.05, DARK)
# upper block rear coping (u WEST..SE_U0) and the kitchen block's rear coping: grey metal caps
gbox(RM, WEST + 0.01, SE_U0 + CO, UP_B_COPE[0] - CO, UP_B + CO, UP_B_COPE[1], UP_B_COPE[1] + 0.05, METAL)
gbox(RM, WEST + 0.01, EAST - 0.01, REAR_COPE[0] - CO, REAR - 0.005, REAR_COPE[1] - 0.04, REAR_COPE[1] + 0.01,
     METAL)
# ^ flush with the rear wall and sunk over the massing coping (top 7.31): the rear line is the least certain one, and
#   the kitchen roof stands only ~2.0 m over the yard, right at the verify coverage threshold (a 7.35 cap made one
#   rear cell count as model-only)
# base flashing turned up the walls round the front roof well and the kitchen roof (0.25 m)
FL = 0.25
for rf, u0, u1, v0, v1, sides in ((roof_front, WEST, EAST, PARA_B, UP_F, "WENS"),
                                  (roof_rear, WEST, EAST, UP_B, REAR_COPE[0], "WENS")):
    zf0 = lambda u, v, rf=rf: rf(u, v) - 0.02
    zf1 = lambda u, v, rf=rf: rf(u, v) + FL
    gprism(RM, rect(u0, u0 + 0.04, v0, v1), zf0, zf1, METAL, bottom=False)
    gprism(RM, rect(u1 - 0.04, u1, v0, v1), zf0, zf1, METAL, bottom=False)
    gprism(RM, rect(u0, u1, v1 - 0.04, v1), zf0, zf1, METAL, bottom=False)
    gprism(RM, rect(u0, u1, v0, v0 + 0.04), zf0, zf1, METAL, bottom=False)
emit(RM, "F_Roofs", "ROOFS")

# ------------------------------------------------------------------ roof detail: louvres, fan grilles, duct seams, vents
RD = MB()
UNITS = {n: (u0, u1, v0, v1, zt, rf) for n, u0, u1, v0, v1, zt, rf in MS["RTUS"]}
for n, face in (("M_RTU_1", "W"), ("M_RTU_F", "W"), ("M_RTU_R1", "E"), ("M_RTU_R2", "W")):
    u0, u1, v0, v1, zt, rf = UNITS[n]
    zb = rf((u0 + u1) / 2, (v0 + v1) / 2)
    uu = u0 - 0.012 if face == "W" else u1 + 0.012
    nrm = Vector((*G(-1, 0), 0)) - Vector((*G(0, 0), 0))
    if face == "E":
        nrm = -nrm
    if zt - zb > 0.45:                                  # louvre panel on one side
        P0, P1 = Vector((*G(uu, v0 + 0.10), 0)), Vector((*G(uu, v1 - 0.10), 0))
        RD.face([P0 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zt - 0.10)),
                 P0 + Vector((0, 0, zt - 0.10))], nrm, DARK)
    fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
    rr = min(u1 - u0, v1 - v0) * 0.30
    gbox(RD, fu - rr, fu + rr, fv - rr, fv + rr, zt, zt + 0.04, DARK)          # fan grille / exhaust cap
# duct box on the kitchen roof: raised seams every 1.3 m
du0, du1, dv0, dv1, dzt, _ = UNITS["M_Duct_R"]
k = 1
while du0 + 1.3 * k < du1 - 0.2:
    x = du0 + 1.3 * k
    gbox(RD, x - 0.03, x + 0.03, dv0 - 0.02, dv1 + 0.02, roof_rear(x, dv0), dzt + 0.02, METAL)
    k += 1
# brown turbine ventilator by Stern's wall: the massing box is cut down to a square curb, then a round stack, the
# turbine head and its cap keep the measured top (11.10)
vu0, vu1, vv0, vv1, vzt, _ = UNITS["M_Vent_1"]
VCURB = 10.40
_vb = bpy.data.objects["M_Vent_1"]
for vx in _vb.data.vertices:
    if vx.co.z > vzt - 0.01:
        vx.co.z = VCURB
_vb.data.update()
vc_u, vc_v = (vu0 + vu1) / 2, (vv0 + vv1) / 2
vcyl(RD, vc_u, vc_v, 0.17, VCURB, 10.64, DARK, n=10)
vcyl(RD, vc_u, vc_v, 0.27, 10.64, 10.98, DARK, n=12, top=False, bottom=True)
vcyl(RD, vc_u, vc_v, 0.27, 10.98, vzt, DARK, n=12, r1=0.06)
# small black vent stack on the main roof near the front (Street View, heading 10)
vcyl(RD, -5.00, 6.10, 0.06, roof_main(-5.0, 6.1) - 0.02, 10.80, DARK, n=8)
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
