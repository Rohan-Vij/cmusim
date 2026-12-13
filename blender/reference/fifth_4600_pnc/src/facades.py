# PNC Bank, 4600 Fifth Avenue (OSM way/34264357, amenity=bank, NOT CMU): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_4600_pnc.blend \
#       --python blender/reference/fifth_4600_pnc/src/facades.py
# 1. re-execs massing.py (rebuilds FIFTH_4600_PNC_MASSING, no verify / save), then opens the rib zone: the roof ring's
#    underside goes up from the girder top (12.97) to the slab soffit SLAB_BOT, and the glass hall goes up to it as well, so
#    the transverse ribs (built here) read as the pier / void band on the long elevations and as the coffered white soffit
#    over the undercroft and the walks;
# 2. rebuilds every other child collection of FIFTH_4600_PNC (STRUCTURE, FACADE_N/E/S/W, ROOFS, TRIM_DETAIL, ROOF_DETAIL,
#    SIGN_DETAIL); 3. box UVs; 4. lidar check; save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View
#   - Nov 2024 pano o4szDmrf... on the NW corner of Fifth / S Craig (heading 128-140, fov 40-90): the whole west
#     elevation, the girder band and pier band, the two blue walk-up ATMs in the hall's west glazing near the north end
#     ("PNC BANK" on their headers), the NW girder end with its anchor-plate grid;
#   - Sep 2026 pano OPNf9Dbq... head-on from the S Craig St sidewalk (u -6.1, v 19.6, heading 85, 90 deg vertical fov,
#     f = 347.5 px on the 1536 x 695 screenshot): pier pitch (piers at v 17.4, 19.3, 21.2, 23.2, 25.2, 27.1, 29.05 ->
#     1.95-2.0 m), pier width about 0.4 m, the SW column at v about 10.2, the glass hall's south end at v 19.4, its
#     frameless-looking tall glazing with a dark base course, the accessible ramp and bollards at the south end;
#   - Nov 2024 pano 3iSTYAGs... from Henry St (heading 355): the white coffered soffit (transverse ribs at about 2 m on top
#     of the two girders), both south columns, 2 x 5 round anchor plates on each girder end face, the hall's south glass
#     wall with a central door, the low buff wall along the east edge of the lot;
#   - Sep 2026 pano 9fhoiEGP... head-on from Fifth Ave (heading 175): the north glass front in 11 bays with a transom,
#     the centred glass entrance door with "4600" above it, a dark solid end bay with an ATM at the NE corner, the thin
#     north slab edge, the PNC pylon in the plaza (landscape);
#   - Nov 2024 pano MDfVyIS5... from the SW corner (heading 45): the blue box sign with an orange base on the west girder
#     face above the SW column.
# Frames: G = building grid (massing.py): u east (toward Fairfax), v north (toward Fifth Ave), TH 5.5 deg; Z = world.
# Wall frame (hall walls): s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing face.
import json
import math

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "fifth_4600_pnc", "FIFTH_4600_PNC"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, rect, dem_at = MS["G"], MS["rect"], MS["dem_at"]
WEST, EAST, SOUTH, NORTH = MS["WEST"], MS["EAST"], MS["SOUTH"], MS["NORTH"]
ROOF_TOP, GIRDER_BOT, GIRDER_TOP, GIRDER_W = MS["ROOF_TOP"], MS["GIRDER_BOT"], MS["GIRDER_TOP"], MS["GIRDER_W"]
HALL, WELL, WELL_FLOOR, PENT, PENT_HI = MS["HALL"], MS["WELL"], MS["WELL_FLOOR"], MS["PENT"], MS["PENT_HI"]
COL, COL_V, Z_BASE = MS["COL"], MS["COL_V"], MS["Z_BASE"]
_c, _s = MS["_c"], MS["_s"]

# ---- the rib zone (Street View): the slab soffit, ribs, edge beams
SLAB_BOT = 13.55            # slab soffit (the voids between the piers run 12.97..13.55; slab edge / coping 13.55..13.80)
RIB_W = 0.42                # pier / rib width (head-on S Craig St view: 0.40-0.45)
RIB_PITCH = 1.965           # 1.95-2.0 measured; 23 ribs over the 45.2 m slab
RIB_V0 = 17.35              # a measured pier (head-on view v 17.4)
EDGE_D = 0.35               # N / S edge beams (v depth), bottom 12.90 (about 0.9 m slab edge in the Fifth / Henry views)
EDGE_BOT = 12.90
HALL_TOP = SLAB_BOT         # the glass hall closes up to the slab soffit between the ribs

CONC, MEMB, GLASS, METAL = "MAT_Concrete", "MAT_RoofMembraneDark", "MAT_GlassDark", "MAT_MetalGrey"
DARK, WHITE, BLUE, ORANGE = "MAT_MullionDark", "MAT_TrimWhite", "MAT_SignBlue", "MAT_SignOrange"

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark banking-hall glazing (shared name / colour)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # black / dark bronze curtain-wall frames, base course, doors
mat(WHITE, (0.86, 0.86, 0.83), 0.7)                      # painted white ribbed soffit (shared name / colour)
mat(BLUE, (0.02, 0.17, 0.42), 0.4)                       # PNC blue: box sign, ATM surrounds
mat(ORANGE, (0.92, 0.36, 0.06), 0.4)                     # PNC orange: the box sign's base strip
for n in (CONC, MEMB, METAL):
    assert n in bpy.data.materials, n                    # from massing.py


# ------------------------------------------------------------------ 1. open the rib zone in the massing
def _uv(x, y):
    dx, dy = x - MS["OX"], y - MS["OY"]
    return dx * _c + dy * _s, -dx * _s + dy * _c


_moved = 0
for nm in ("M_Roof_S", "M_Roof_N", "M_Roof_W", "M_Roof_E"):
    me = bpy.data.objects[nm].data
    if WHITE not in [m.name for m in me.materials]:
        me.materials.append(bpy.data.materials[WHITE])
    wi = [m.name for m in me.materials].index(WHITE)
    for vx in me.vertices:
        if abs(vx.co.z - GIRDER_TOP) < 0.02:
            vx.co.z = SLAB_BOT
            _moved += 1
    for p in me.polygons:
        if p.normal.z < -0.9:
            p.material_index = wi                            # slab soffit: painted white
    me.update()
for nm in ("M_Hall_N", "M_Hall_W", "M_Hall_E", "M_Hall_S"):
    me = bpy.data.objects[nm].data
    for vx in me.vertices:
        if abs(vx.co.z - (GIRDER_TOP + 0.01)) < 0.02:
            vx.co.z = HALL_TOP
            _moved += 1
    me.update()
print("RIB ZONE moved verts", _moved)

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


def ter_g(u, v):
    return ter_xy(*G(u, v))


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


# grid-aligned boxes: faces W (u0), E (u1), S (v0), N (v1), T (z1), D (z0); fm = per-face material overrides
_EU = Vector((_c, _s, 0.0))
_EV = Vector((-_s, _c, 0.0))


def gp(u, v, z):
    return Vector((*G(u, v), z))


def gbox(mb, u0, u1, v0, v1, z0, z1, m, faces="WESNTD", fm=None):
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    fm = fm or {}
    F = {
        "W": ([gp(u0, v0, z0), gp(u0, v1, z0), gp(u0, v1, z1), gp(u0, v0, z1)], -_EU),
        "E": ([gp(u1, v0, z0), gp(u1, v1, z0), gp(u1, v1, z1), gp(u1, v0, z1)], _EU),
        "S": ([gp(u0, v0, z0), gp(u1, v0, z0), gp(u1, v0, z1), gp(u0, v0, z1)], -_EV),
        "N": ([gp(u0, v1, z0), gp(u1, v1, z0), gp(u1, v1, z1), gp(u0, v1, z1)], _EV),
        "T": ([gp(u0, v0, z1), gp(u1, v0, z1), gp(u1, v1, z1), gp(u0, v1, z1)], Vector((0, 0, 1))),
        "D": ([gp(u0, v0, z0), gp(u1, v0, z0), gp(u1, v1, z0), gp(u0, v1, z0)], Vector((0, 0, -1))),
    }
    for k in faces:
        P, N = F[k]
        mb.face(P, N, fm.get(k, m))


def gdisc_v(mb, u, v, z, r, nv, m, n=8, depth=0.03):
    """round plate on a face of constant v (normal nv = +1 / -1 in v), depth proud of it"""
    ring = [(u + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    vf = v + nv * depth
    mb.face([gp(a, vf, b) for a, b in ring], _EV * nv, m)
    for k in range(n):
        (a0, b0), (a1, b1) = ring[k], ring[(k + 1) % n]
        nrm = _EU * ((a0 + a1) / 2 - u) + Vector((0, 0, (b0 + b1) / 2 - z))
        mb.face([gp(a0, v, b0), gp(a1, v, b1), gp(a1, vf, b1), gp(a0, vf, b0)], nrm, m)


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above.
    Local coordinates (s, w, z): s along a->b, w outward, z world Z."""

    def __init__(s, name, a, b, side):
        s.name, s.side = name, side
        s.a, s.b = a, b
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def quad(s, mb, pts, nrm, m):
        mb.face([s.P(*p) for p in pts], s.N(*nrm), m)

    def box(s, mb, a, b, w0, w1, z0, z1, m, sides="FBTDLR"):
        if b - a < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.quad(mb, [(a, w1, z0), (b, w1, z0), (b, w1, z1), (a, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.quad(mb, [(a, w0, z0), (b, w0, z0), (b, w0, z1), (a, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.quad(mb, [(a, w0, z1), (b, w0, z1), (b, w1, z1), (a, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.quad(mb, [(a, w0, z0), (b, w0, z0), (b, w1, z0), (a, w1, z0)], (0, 0, -1), m)
        if "L" in sides: s.quad(mb, [(a, w0, z0), (a, w1, z0), (a, w1, z1), (a, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.quad(mb, [(b, w0, z0), (b, w1, z0), (b, w1, z1), (b, w0, z1)], (1, 0, 0), m)

    def ground(s, sc, w=0.4):
        return ter_xy(*s.P(sc, w, 0.0).xy)

    def uv(s, sc):
        """grid (u, v) of a point at s on the wall line"""
        return _uv(*s.P(sc, 0.0, 0.0).xy)


DETAIL = "TRIM_DETAIL"

# ================================================================== STRUCTURE: ribs, edge beams, anchor plates, well lining
wu0, wu1, wv0, wv1 = WELL
LIN = 0.12                                               # well lining wall thickness (inside the hole)
ST = MB()
RIBS = []
k = -20
while True:
    vc = RIB_V0 + k * RIB_PITCH
    k += 1
    if vc - RIB_W / 2 < SOUTH + EDGE_D + 0.2:
        continue
    if vc + RIB_W / 2 > NORTH - EDGE_D - 0.2:
        break
    RIBS.append(vc)
for vc in RIBS:
    r0, r1 = vc - RIB_W / 2, vc + RIB_W / 2
    # ends over the girders: concrete (the piers of the long elevations); the span between: painted white
    gbox(ST, WEST, WEST + GIRDER_W, r0, r1, GIRDER_TOP, SLAB_BOT, CONC, "WSN")
    gbox(ST, EAST - GIRDER_W, EAST, r0, r1, GIRDER_TOP, SLAB_BOT, CONC, "ESN")
    spans = [(WEST + GIRDER_W, EAST - GIRDER_W)]
    if r1 > wv0 and r0 < wv1:                            # cut at the mechanical well (its lining closes the ends)
        spans = [(WEST + GIRDER_W, wu0 + LIN), (wu1 - LIN, EAST - GIRDER_W)]
    for a, b in spans:
        gbox(ST, a, b, r0, r1, GIRDER_TOP, SLAB_BOT, WHITE, "SND")
# N / S edge beams between the girders (outer face concrete, inside and underside white)
for v0, v1, out in ((SOUTH, SOUTH + EDGE_D, "S"), (NORTH - EDGE_D, NORTH, "N")):
    gbox(ST, WEST + GIRDER_W, EAST - GIRDER_W, v0, v1, EDGE_BOT, SLAB_BOT, WHITE, "SNDWE",
         fm={out: CONC})
# (review fix 1) solid concrete over each girder end, from the end face back to the first / last rib, girder top to the
# slab soffit: the four roof corners read solid in every corner pano (fLDdWgq, o4szDmr, 0bbbyNV); inner face painted white
for u0, u1, inner in ((WEST, WEST + GIRDER_W, "E"), (EAST - GIRDER_W, EAST, "W")):
    for v0, v1 in ((SOUTH, RIBS[0] - RIB_W / 2), (RIBS[-1] + RIB_W / 2, NORTH)):
        gbox(ST, u0, u1, v0, v1, GIRDER_TOP + 0.01, SLAB_BOT, CONC, "WESN", fm={inner: WHITE})
# the slab edge above the girder ends / edge beams carries straight on (massing roof faces, concrete)
# well lining: concrete walls inside the hole from the well floor to the roof, a coping on top
for u0, u1, v0, v1 in ((wu0, wu0 + LIN, wv0, wv1), (wu1 - LIN, wu1, wv0, wv1),
                       (wu0 + LIN, wu1 - LIN, wv0, wv0 + LIN), (wu0 + LIN, wu1 - LIN, wv1 - LIN, wv1)):
    gbox(ST, u0, u1, v0, v1, WELL_FLOOR - 0.02, ROOF_TOP, CONC, "WESNT")
emit(ST, "S_Ribs_EdgeBeams", "STRUCTURE")

# girder-end anchor plates: 2 x 5 round plates on each of the four end faces (Henry St / Fifth Ave views)
AP = MB()
for uc in (WEST + GIRDER_W / 2, EAST - GIRDER_W / 2):
    for v, nv in ((SOUTH, -1), (NORTH, 1)):
        for du in (-0.18, 0.18):
            for kz in range(5):
                gdisc_v(AP, uc + du, v, 11.78 + kz * 0.27, 0.085, nv, METAL)
emit(AP, "S_AnchorPlates", DETAIL, collide=False)

# ================================================================== the glass banking hall
hu0, hu1, hv0, hv1 = HALL
N_DOOR_U = (hu0 + hu1) / 2                               # centred glass entrance on Fifth Ave
_fl = max(ter_g(N_DOOR_U + d, hv1 + 0.6) for d in (-0.8, 0.0, 0.8))
Z_FLOOR = round(_fl + 0.02, 3)                           # the plaza at the main door (+2 cm threshold); sets the transom
Z_TRANS = Z_FLOOR + 2.80                                 # transom line (Fifth Ave view: about 2.8 m)
Z_HEAD = GIRDER_TOP - 0.12                               # dark head closure from here up to the slab soffit
MW, MD = 0.07, 0.10                                      # mullion width / depth
print("HALL FLOOR", Z_FLOOR)

WALLS = {
    "S": Wall("S", (hu0, hv0), (hu1, hv0), "S"),
    "E": Wall("E", (hu1, hv0), (hu1, hv1), "E"),
    "N": Wall("N", (hu1, hv1), (hu0, hv1), "N"),
    "W": Wall("W", (hu0, hv1), (hu0, hv0), "W"),
}
BAYS = {"S": 11, "E": 13, "N": 11, "W": 13}


def bay(W, i):
    q = W.L / BAYS[W.side]
    return i * q, (i + 1) * q


def door(W, a, b, z_sill, glass=True, leaves=2, sign=None):
    """door leaves in an opening a..b of the curtain wall: frame, stiles / rails, pull bars, threshold"""
    zt = z_sill + 2.30                                                             # door head
    W.box(W.db, a, b, 0.0, 0.12, zt - 0.10, zt, DARK, "FTDLR")                     # door head
    for x in (a, b - 0.08):
        W.box(W.db, x, x + 0.08, 0.0, 0.12, z_sill, zt, DARK, "FLR")              # jambs
    lw = (b - a - 0.16) / leaves
    for j in range(leaves):
        la, lb = a + 0.08 + j * lw, a + 0.08 + (j + 1) * lw
        if glass:
            W.box(W.db, la, la + 0.10, 0.02, 0.07, z_sill, zt - 0.10, DARK, "FLR")
            W.box(W.db, lb - 0.10, lb, 0.02, 0.07, z_sill, zt - 0.10, DARK, "FLR")
            W.box(W.db, la + 0.10, lb - 0.10, 0.02, 0.07, z_sill, z_sill + 0.22, DARK, "FTD")
            W.box(W.db, la + 0.10, lb - 0.10, 0.02, 0.07, zt - 0.20, zt - 0.10, DARK, "FD")
        else:
            W.box(W.mb, la + 0.005, lb - 0.005, 0.0, 0.05, z_sill, zt - 0.10, DARK, "FLR")
        xb = lb - 0.16 if j % 2 == 0 else la + 0.12                                # vertical pull bar
        W.box(W.db, xb, xb + 0.04, 0.07, 0.13, z_sill + 0.85, z_sill + 1.55, METAL, "FTDLR")
    # threshold plate from the leaf line out over the paving (the door never floats / never is buried)
    _lo = min(W.ground(x, 0.3) for x in (a, b))
    W.box(W.mb, a, b, 0.0, 0.30, min(_lo, z_sill) - 0.05, z_sill, METAL, "FTLR")
    if sign:
        SG = MB()
        W.quad(SG, [(a + 0.25, 0.015, zt + 0.12), (b - 0.25, 0.015, zt + 0.12), (b - 0.25, 0.015, zt + 0.40),
                    (a + 0.25, 0.015, zt + 0.40)], (0, 1, 0), GLASS)
        ob = emit(SG, sign[0], "SIGN_DETAIL", collide=False)
        ob["text"] = sign[1]


SILLS = {}


def curtain_wall(W, doors=(), solid=(), atms=(), band=False):
    """mullions at the bay lines, corner posts, transom, head closure and base course; doors / solid bays / ATMs by bay"""
    nb = BAYS[W.side]
    q = W.L / nb
    skip = set(doors)
    gz = [W.ground(i * q) for i in range(nb + 1)]
    # base course: dark, from below grade to 0.22 m over the paving, stepped per bay (it follows the grade: the S Craig St
    # walk rises 0.4 m along the hall, head-on view shows an even ~0.25 m dark base)
    for i in range(nb):
        if i in skip:
            continue
        a, b = i * q, (i + 1) * q
        za = max(gz[i], gz[i + 1]) + 0.22
        W.box(W.mb, a, b, 0.0, 0.06, Z_BASE, za, DARK, "FTLR")
    # mullions (bay lines) and corner posts
    for i in range(nb + 1):
        x = i * q
        if i in (0, nb):
            x0, x1 = (x, x + 0.12) if i == 0 else (x - 0.12, x)
            W.box(W.db, x0, x1, 0.0, 0.14, gz[i] - 0.05, HALL_TOP, DARK, "FLR")
        else:
            W.box(W.db, x - MW / 2, x + MW / 2, 0.0, MD, gz[i], Z_HEAD, DARK, "FLR")
    # transom (broken at doors, whose own head sits under it) and the head closure up to the slab soffit
    W.box(W.db, 0.0, W.L, 0.0, MD * 0.8, Z_TRANS - 0.04, Z_TRANS + 0.04, DARK, "FTD")
    W.box(W.mb, 0.0, W.L, 0.0, 0.05, Z_HEAD, HALL_TOP, DARK, "FD")
    for i in doors:
        a, b = bay(W, i)
        z_sill = round(max(W.ground(x, 0.4) for x in (a, (a + b) / 2, b)) + 0.02, 3)
        SILLS[W.side] = z_sill
        door(W, a + MW / 2, b - MW / 2, z_sill, *doors[i])
    for i in solid:                                     # opaque dark panel on the glass, floor to transom
        a, b = bay(W, i)
        W.box(W.mb, a + MW / 2, b - MW / 2, 0.0, 0.03, min(gz[i], gz[i + 1]), Z_TRANS - 0.04, DARK, "F")
    if band:                                            # (review fix 5) light lower panels / counters behind the glass
        busy = set(doors) | set(solid) | {i for i, _ in atms}
        for i in range(nb):
            if i in busy:
                continue
            a, b = i * q, (i + 1) * q
            za = max(gz[i], gz[i + 1]) + 0.22                # base-course top
            zb = min(gz[i], gz[i + 1]) + 1.15
            if zb - za < 0.3:
                continue
            W.box(W.db, a + MW / 2, b - MW / 2, 0.0, 0.005, za, zb, WHITE, "F")
            W.box(W.db, a + MW / 2, b - MW / 2, 0.0, 0.03, zb, zb + 0.04, DARK, "FTD")
    for i, sname in atms:                               # walk-up ATM: blue surround standing proud of the glass
        a, b = bay(W, i)
        m = (a + b) / 2
        ga = W.ground(m, 0.6)
        A0, A1 = m - 0.62, m + 0.62
        W.box(W.mb, A0, A1, 0.0, 0.32, Z_BASE + 0.5, ga + 2.45, BLUE, "FTLR")
        W.box(W.db, m - 0.30, m + 0.30, 0.32, 0.325, ga + 1.15, ga + 1.55, GLASS, "F")      # screen
        W.box(W.db, m - 0.34, m + 0.34, 0.32, 0.50, ga + 0.98, ga + 1.03, METAL, "FTDLR")   # keypad shelf
        W.box(W.db, m - 0.12, m + 0.12, 0.32, 0.326, ga + 0.70, ga + 0.82, DARK, "F")       # cash slot
        SG = MB()
        W.quad(SG, [(A0 + 0.06, 0.335, ga + 2.02), (A1 - 0.06, 0.335, ga + 2.02), (A1 - 0.06, 0.335, ga + 2.38),
                    (A0 + 0.06, 0.335, ga + 2.38)], (0, 1, 0), BLUE)
        ob = emit(SG, sname, "SIGN_DETAIL", collide=False)
        ob["text"] = "PNC BANK"


# NORTH (Fifth Ave): 11 bays, the entrance in the centre bay (5), the NW end bay (10; the wall runs E -> W) dark with an
# ATM (review fix 3: panos 9fhoiEG Sep 2026 and 0bbbyNV Nov 2020 put it at the NW end, glass at the NE end)
WN = WALLS["N"]
curtain_wall(WN, doors={5: (True, 2, ("SIGN_4", "4600"))}, solid=(10,), band=True)
_a, _b = bay(WN, 10)
_m = (_a + _b) / 2
WN.box(WN.db, _m - 0.28, _m + 0.28, 0.03, 0.06, Z_FLOOR + 1.10, Z_FLOOR + 1.48, GLASS, "FTDLR")   # ATM screen
WN.box(WN.db, _m - 0.32, _m + 0.32, 0.03, 0.20, Z_FLOOR + 0.95, Z_FLOOR + 1.00, METAL, "FTDLR")
# WEST (S Craig St): 13 bays from the north end; the two walk-up ATMs in bays 1 and 2 (v about 39.0 / 37.3)
curtain_wall(WALLS["W"], atms=((1, "SIGN_2"), (2, "SIGN_3")), band=True)
# EAST (gap to Fairfax): 13 bays of glass (not seen well; as the west)
curtain_wall(WALLS["E"])
# SOUTH (the undercroft): 11 bays, a pair of dark doors in the centre bay (Henry St view)
curtain_wall(WALLS["S"], doors={5: (False, 2, None)})

for W in WALLS.values():
    emit(W.mb, f"F_Hall_{W.name}", f"FACADE_{W.side}")
    emit(W.db, f"F_Hall_{W.name}_detail", DETAIL, collide=False)
print("DOOR SILLS", SILLS)

# ================================================================== SIGN_1: PNC box sign on the west girder face
# Blue face with a thin orange base line, standing 0.15 m proud of the girder face, centred on the SW column (v 10.5).
# (review fix 2) Sep 2026 pano cNJwnGx head-on reads "PNC BANK" in white on blue: about 3.4 m x 1.12 m, its bottom about
# 0.4 m over the girder soffit, its top level with the girder top.
SB = MB()
SV0, SV1, SZ0, SZ1 = 8.80, 12.20, 11.85, 12.97                  # v range, Z range
SZO = SZ0 + 0.07                                                # top of the orange base line
SU = WEST - 0.15
gbox(SB, SU, WEST, SV0, SV1, SZ0, SZ1, BLUE, "WSNTD", fm={})
gbox(SB, SU - 0.012, SU, SV0 + 0.01, SV1 - 0.01, SZ0 + 0.01, SZO, ORANGE, "WSNTD")
emit(SB, "F_W_boxsign", "SIGN_DETAIL", collide=False)
SG = MB()
gbox(SG, SU - 0.012, SU, SV0 + 0.04, SV1 - 0.04, SZO + 0.02, SZ1 - 0.04, BLUE, "W")
ob = emit(SG, "SIGN_1", "SIGN_DETAIL", collide=False)
ob["text"] = "PNC BANK"

# ================================================================== soffit downlights (Henry St view: round fixtures on the ribs)
LT = MB()
for vc in RIBS:
    if vc > MS["HALL"][2] - 0.5 and vc < MS["HALL"][3] + 0.5:
        us = (WEST + GIRDER_W + 0.9, EAST - GIRDER_W - 0.9)  # over the covered walks beside the hall
    else:
        us = (7.0, 13.2, 19.4)                               # over the undercroft / plaza
    for uu in us:
        gbox(LT, uu - 0.12, uu + 0.12, vc - 0.12, vc + 0.12, GIRDER_TOP - 0.05, GIRDER_TOP, METAL, "WESND")
emit(LT, "S_Downlights", DETAIL, collide=False)

# ================================================================== ROOFS: perimeter coping, penthouse coping, unit detail
RM = MB()
CW, CH, CO = 0.30, 0.04, 0.03                            # coping width / height / overhang
gbox(RM, WEST - CO, EAST + CO, SOUTH - CO, SOUTH + CW, ROOF_TOP, ROOF_TOP + CH, METAL)
gbox(RM, WEST - CO, EAST + CO, NORTH - CW, NORTH + CO, ROOF_TOP, ROOF_TOP + CH, METAL)
gbox(RM, WEST - CO, WEST + CW, SOUTH + CW, NORTH - CW, ROOF_TOP, ROOF_TOP + CH, METAL)
gbox(RM, EAST - CW, EAST + CO, SOUTH + CW, NORTH - CW, ROOF_TOP, ROOF_TOP + CH, METAL)
pu0, pu1, pv0, pv1, pt = PENT
for u0, u1, v0, v1 in ((pu0 - 0.03, pu1 + 0.03, pv0 - 0.03, pv0 + 0.2), (pu0 - 0.03, pu1 + 0.03, pv1 - 0.2, pv1 + 0.03),
                       (pu0 - 0.03, pu0 + 0.2, pv0 + 0.2, pv1 - 0.2), (pu1 - 0.2, pu1 + 0.03, pv0 + 0.2, pv1 - 0.2)):
    gbox(RM, u0, u1, v0, v1, pt, pt + 0.05, METAL)
emit(RM, "F_Roofs", "ROOFS")

RD = MB()
UNITS = {n: (u0, u1, v0, v1, t) for n, u0, u1, v0, v1, t in MS["WELL_UNITS"]}
u0, u1, v0, v1, t = UNITS["M_Well_Unit_1"]                # tall unit: a fan grille on top, louvres on its faces
fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
gbox(RD, fu - 0.38, fu + 0.38, fv - 0.38, fv + 0.38, t, t + 0.04, DARK)
gbox(RD, u1, u1 + 0.01, v0 + 0.1, v1 - 0.1, WELL_FLOOR + 0.6, t - 0.2, DARK, "E")
gbox(RD, u0 + 0.1, u1 - 0.1, v1, v1 + 0.01, WELL_FLOOR + 0.6, t - 0.2, DARK, "N")
for nm in ("M_Well_Unit_2", "M_Well_Unit_3"):
    u0, u1, v0, v1, t = UNITS[nm]
    gbox(RD, u1, u1 + 0.01, v0 + 0.08, v1 - 0.08, WELL_FLOOR + 0.2, t - 0.12, DARK, "E")
qu0, qu1, qv0, qv1, qt = PENT_HI                         # the higher strip: louvred housing (north face)
gbox(RD, qu0 + 0.2, qu1 - 0.2, qv1, qv1 + 0.01, pt + 0.02, qt - 0.06, DARK, "N")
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
print("RIBS", len(RIBS), [round(v, 2) for v in RIBS[:3]], "...", round(RIBS[-1], 2))
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats_used), sorted(mats_used))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
