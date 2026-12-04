# Carnegie Museum of Art, Sarah Scaife Galleries (Edward Larrabee Barnes, 1974; OSM way/31899525): facades and
# roofs for CMU Sim. Not a CMU building. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/carnegie_museum_of_art.blend \
#       --python blender/reference/carnegie_museum_of_art/src/facades.py
# 1. re-execs massing.py (rebuilds CARNEGIE_MUSEUM_OF_ART_MASSING, no save), 2. rebuilds every other child collection
# of CARNEGIE_MUSEUM_OF_ART, 3. box UVs, 4. lidar check, save.
#
# Method: the Larvikite massing walls ARE the stone (the panels are thin and flush); this pass adds the panel joint grid
# as thin dark strips 0.01 proud of every exposed stone wall (each strip piece is dropped where it falls inside another
# massing volume), the glazed recessed ground storeys under the cantilevered stone mass (Forbes, east, copper gallery
# south), the south ribbon window and lower windows, the east-facing windows in the sawtooth steps, the sloped glazing
# at the foot of each tooth, a stone parapet upstand (lidar edge 16.8-16.9 vs roof 16.55), solar-panel frames on the
# seven A-frame monitors, standing seams on the copper gallery roof, entrance doors, and one sign note.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026, Forbes Ave (u -320, v +25, heading 175): main block = a stone mass of small flush panels
#     (about 1.6 x 1.1 m) cantilevered over a fully glazed recessed ground storey (exhibition graphics behind the
#     glass, the cafe); Serra's "Carnegie" at the wing / main-block joint; the wing's upper floor is the sawtooth with
#     a dark window in each east-facing step face; the wing ground storey is plain stone.
#   Street View Sep 2026, Forbes Ave at the wing (u -370, v +20, heading 190): teeth set back over the straight ground
#     storey, a sloped dark glazing strip at the foot of each tooth, panel courses about 1.2 m.
#   Threshold 360 interior pano (Sep 2019, cafe): frameless full-height glass on Forbes under a stone soffit.
#   Street View Apr 2024 (user pano), SE lot: the east face is the same cantilevered mass over a dark recessed glass
#     ground storey; low stone blocks at the corners.
#   Street View Apr 2024 (user pano), south lot (u -330, v -95): main block south face = stone with deep vertical
#     reveals about 10 m apart, a continuous dark ribbon window (z ~5.5-7.8) tucked under the upper mass, square windows
#     low in the wall; the copper gallery block is lifted over a glazed recessed ground storey along its whole length
#     (south entrance with museum lettering on the glass near its east end); the S glass joint reads as a low stone block.
import json
import math

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "carnegie_museum_of_art", "CARNEGIE_MUSEUM_OF_ART"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__", "__file__": SRC + "massing.py"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no save)
W = MS["W"]
ROOF, SOFFIT, REC_N, REC_E = MS["ROOF"], MS["SOFFIT"], MS["REC_N"], MS["REC_E"]
WING_W, WING_S, MAIN_W, MAIN_E, MAIN_N, MAIN_S = (MS[k] for k in ("WING_W", "WING_S", "MAIN_W", "MAIN_E", "MAIN_N", "MAIN_S"))
TOOTH_STEPS, TOOTH_LO, TOOTH_HI, STUB_V, BASE_TOP = (MS[k] for k in ("TOOTH_STEPS", "TOOTH_LO", "TOOTH_HI", "STUB_V", "BASE_TOP"))
BU0, BU1 = MS["BAY_U"]
EU0, EU1 = MS["EBAY_U"]
BAY_N_IN, BAY_S_IN, EBAY_N_IN, EBAY_S_IN = MS["BAY_N_IN"], MS["BAY_S_IN"], MS["EBAY_N_IN"], MS["EBAY_S_IN"]
GAL, GAL_SOFFIT, GAL_REC = MS["GAL"], MS["GAL_SOFFIT"], MS["GAL_REC"]
GAL_SLOPE_S, GAL_SLOPE_N = MS["GAL_SLOPE_S"], MS["GAL_SLOPE_N"]
SKY_U, SKYLIGHTS = MS["SKY_U"], MS["SKYLIGHTS"]
GV0 = GAL["v0"] + GAL_REC
MASS = bpy.data.collections[TOP + "_MASSING"]

STONE, GLASS, BRONZE, METAL, COPPER = "MAT_Larvikite", "MAT_Glass", "MAT_DarkBronze", "MAT_MetalGrey", "MAT_CopperRoof"
m = bpy.data.materials.get(BRONZE) or bpy.data.materials.new(BRONZE)   # shared: dark bronze frames, joints, sign
m.use_nodes = True
b = m.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.12, 0.10, 0.08, 1)
b.inputs["Roughness"].default_value = 0.5
b.inputs["Metallic"].default_value = 0.4
m.diffuse_color = (0.12, 0.10, 0.08, 1)
m.use_backface_culling = True
assert all(n in bpy.data.materials for n in (STONE, GLASS, METAL, COPPER))

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzu(u, v):
    return gz(*W(u, v))


# ------------------------------------------------------------------ clean the previous facade pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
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


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [Vector(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def obj(s, name, cname, collide=True):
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
        coll(cname).objects.link(ob)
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
O2 = Vector((*W(0, 0), 0))


def wv(u, v, z=0.0):
    return Vector((*W(u, v), z))


def dirv(du, dv):
    d = wv(du, dv) - O2
    return d.normalized()


class Face:
    """A vertical facade plane from grid point a to b; n = outward (grid direction nuv)."""

    def __init__(s, a, b, nuv):
        s.p0 = wv(*a)
        d = wv(*b) - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = dirv(*nuv)

    def P(s, sv, w, z):
        return s.p0 + s.t * sv + s.n * w + EZ * z

    def box(s, mb, a0, a1, w0, w1, z0, z1, m, sides="xXyYzZ"):
        frame_box(mb, s.p0, s.t, s.n, EZ, a0, a1, w0, w1, z0, z1, m, sides)

    def rect(s, mb, a0, a1, z0, z1, w, m):
        if a1 - a0 > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(a0, w, z0), s.P(a1, w, z0), s.P(a1, w, z1), s.P(a0, w, z1)], s.n, m)

    def ground(s, sv, w=1.0):
        return gz(*(s.p0 + s.t * sv + s.n * w).xy)


G_W = 0.012          # glass plane, outward of the massing wall
fa, fd = MB(), MB()   # facade glazing (collides) / frames + joints detail (no collision)
HOLES = []           # (axis 'u'|'v', const, r0, r1, z0, z1): no joint strips here


def curtain(f, s0, s1, ztop, module, mb, db, doors=(), zfloor=None):
    """frameless-looking glass wall at w = G_W from s0..s1 up to ztop; thin bronze joints at each panel edge, head and
    base rails; doors = [(s centre, width, height)] get bronze stiles and a transom bar"""
    n = max(1, round((s1 - s0) / module))
    wd = (s1 - s0) / n
    for k in range(n):
        a, b = s0 + k * wd, s0 + (k + 1) * wd
        g = zfloor if zfloor is not None else min(f.ground(sv, w) for sv in (a, (a + b) / 2, b) for w in (0.3, 1.0, 2.0))
        f.rect(mb, a, b, g - 0.15, ztop, G_W, GLASS)     # export pass: bottom 0.15 under the lowest nearby ground
        f.box(db, a, b, G_W, G_W + 0.06, g - 0.15, g + 0.10, BRONZE, "YZ")
        for sv in ([a] if k else []):
            f.box(db, sv - 0.025, sv + 0.025, G_W, G_W + 0.05, g + 0.10, ztop - 0.10, BRONZE, "YxX")
    f.box(db, s0, s1, G_W, G_W + 0.06, ztop - 0.10, ztop, BRONZE, "Yz")
    for sc, dw, dh in doors:
        g = zfloor if zfloor is not None else f.ground(sc)
        a, b = sc - dw / 2, sc + dw / 2
        f.box(db, a, b, G_W, G_W + 0.07, g + dh, g + dh + 0.10, BRONZE, "YzZ")
        for sv in (a, sc, b):
            f.box(db, sv - 0.045, sv + 0.045, G_W, G_W + 0.07, g, g + dh, BRONZE, "YxX")
        for sv in (sc - 0.25, sc + 0.25):         # pull handles
            f.box(db, sv - 0.02, sv + 0.02, G_W + 0.07, G_W + 0.12, g + 0.8, g + 1.9, BRONZE, "YxXzZ")


# ------------------------------------------------------------------ N: Forbes recess glazing (main block), Bay_N entrance
fN = Face((BU1, MAIN_N - REC_N), (EU0, MAIN_N - REC_N), (0, 1))
curtain(fN, 0, fN.L, SOFFIT, 2.0, fa, fd, doors=[(6.0, 1.9, 2.5)])   # (main doors: assumed at the W end)
HOLES.append(("v", MAIN_N - REC_N, BU1, EU0, -9, SOFFIT))
# the Forbes glass bay between the wing and the main block (behind Serra's "Carnegie"): glass with a door pair
fBN = Face((BU0, MAIN_N), (BU1, MAIN_N), (0, 1))
curtain(fBN, 0, fBN.L, 9.4, 1.75, fa, fd, doors=[(fBN.L / 2, 1.9, 2.5)])
fBNe = Face((BU1, MAIN_N), (BU1, MAIN_N - REC_N), (1, 0))      # its east return into the recess
curtain(fBNe, 0, fBNe.L, 9.4, 2.4, fa, fd)

# ------------------------------------------------------------------ E: east recess glazing
fE = Face((MAIN_E - REC_E, EBAY_S_IN), (MAIN_E - REC_E, EBAY_N_IN), (1, 0))
curtain(fE, 0, fE.L, SOFFIT, 2.0, fa, fd)
HOLES.append(("u", MAIN_E - REC_E, EBAY_S_IN, EBAY_N_IN, -9, SOFFIT))

# ------------------------------------------------------------------ S: copper gallery recess glazing, south entrance
fG = Face((GAL["u0"], GV0), (MAIN_W, GV0), (0, -1))
curtain(fG, 0, fG.L, GAL_SOFFIT, 1.6, fa, fd, doors=[(fG.L - 3.5, 1.9, 2.5)])
HOLES.append(("v", GV0, GAL["u0"], MAIN_W, -9, GAL_SOFFIT))
# museum lettering on the glass beside the south doors: not legible in the imagery, so a note panel
sg = MB()
sc = fG.L - 6.2
fG.box(sg, sc - 0.9, sc + 0.9, G_W + 0.003, G_W + 0.006, 2.2, 2.75, GLASS, "YxXzZ")   # export pass: glass, 3-6 mm proud
ob = sg.obj("SIGN_1", "SIGN_DETAIL", collide=False)
ob["text"] = "(Carnegie Museum of Art lettering on the south entrance glass; too small to read in the Apr 2024 imagery)"

# ------------------------------------------------------------------ S: main block south face (ribbon, reveals, windows)
fS = Face((BU1, MAIN_S), (EU0, MAIN_S), (0, -1))
RIB = (5.5, 7.8)
fS.rect(fa, 0, fS.L, RIB[0], RIB[1], G_W, GLASS)
fS.box(fa, 0, fS.L, 0, 0.30, RIB[1], RIB[1] + 0.22, STONE, "yYzZxX")        # head lip of the upper mass
fS.box(fa, 0, fS.L, 0, 0.12, RIB[0] - 0.12, RIB[0], STONE, "YZxX")          # sill
HOLES.append(("v", MAIN_S, BU1, EU0, RIB[0] - 0.12, RIB[1] + 0.22))
NB = 5
bay_w = fS.L / NB
for k in range(1, NB):          # deep vertical reveals; a stone pier across the ribbon at each
    sv = k * bay_w
    fS.box(fa, sv - 0.35, sv + 0.35, 0, 0.14, RIB[0], RIB[1], STONE, "YxX")
    for z0, z1 in ((fS.ground(sv) - 0.2, RIB[0] - 0.12), (RIB[1] + 0.22, ROOF)):
        fS.rect(fd, sv - 0.06, sv + 0.06, z0, z1, 0.012, BRONZE)
for k in range(NB):             # one square window low in each bay
    scw = (k + 0.5) * bay_w
    a, b, z0, z1 = scw - 1.2, scw + 1.2, 0.6, 2.9
    fS.rect(fa, a, b, z0, z1, G_W, GLASS)
    fS.box(fd, a - 0.08, b + 0.08, G_W, G_W + 0.10, z1, z1 + 0.08, BRONZE, "YzZxX")
    fS.box(fd, a - 0.08, b + 0.08, G_W, G_W + 0.10, z0 - 0.08, z0, BRONZE, "YzZxX")
    fS.box(fd, a - 0.08, a, G_W, G_W + 0.10, z0, z1, BRONZE, "YxX")
    fS.box(fd, b, b + 0.08, G_W, G_W + 0.10, z0, z1, BRONZE, "YxX")
    fS.box(fa, a - 0.1, b + 0.1, 0, 0.22, z1 + 0.08, z1 + 0.24, STONE, "yYzZxX")   # stone head lip
    u0w = BU1 + (a - 0.1) * (EU0 - BU1) / fS.L
    u1w = BU1 + (b + 0.1) * (EU0 - BU1) / fS.L
    HOLES.append(("v", MAIN_S, u0w, u1w, z0 - 0.1, z1 + 0.26))

# ------------------------------------------------------------------ N: sawtooth step-face windows + tooth-foot glazing
rf = MB()
for i, ub in enumerate(TOOTH_STEPS[1:]):
    v_hi = TOOTH_HI if ub != TOOTH_STEPS[-1] else STUB_V
    f = Face((ub, TOOTH_LO), (ub, v_hi), (1, 0))       # faces east
    a, b2, z0, z1 = 0.35, f.L - 0.35, 11.3, 15.5
    f.rect(fa, a, b2, z0, z1, G_W, GLASS)
    f.box(fd, a, b2, G_W, G_W + 0.08, z1 - 0.08, z1, BRONZE, "YzxX")
    f.box(fd, a, b2, G_W, G_W + 0.08, z0, z0 + 0.08, BRONZE, "YZxX")
    f.box(fd, a, a + 0.08, G_W, G_W + 0.08, z0, z1, BRONZE, "YX")
    f.box(fd, b2 - 0.08, b2, G_W, G_W + 0.08, z0, z1, BRONZE, "Yx")
    f.box(fd, (a + b2) / 2 - 0.03, (a + b2) / 2 + 0.03, G_W, G_W + 0.06, z0, z1, BRONZE, "YxX")
    HOLES.append(("u", ub, TOOTH_LO + 0.3, v_hi - 0.3, z0 - 0.05, z1 + 0.05))
for ue, uw in zip(TOOTH_STEPS[:-1], TOOTH_STEPS[1:]):   # sloped glass between the ground-storey edge and the tooth
    A, B, Cc = wv(uw, TOOTH_HI, BASE_TOP + 0.12), wv(ue, TOOTH_HI, BASE_TOP + 0.12), wv(uw, TOOTH_LO, BASE_TOP + 1.35)
    rf.face([A, B, Cc], EZ + dirv(0, 1) * 0.5, GLASS)
    rf.face([A, B, wv(ue, TOOTH_HI, BASE_TOP), wv(uw, TOOTH_HI, BASE_TOP)], dirv(0, 1), BRONZE)

# ------------------------------------------------------------------ roof: parapet upstand on the slab outline
PAR_H, PAR_W = 0.30, 0.35
outline = [(WING_W, WING_S), (MAIN_W, WING_S), (MAIN_W, GAL["v1"]), (MAIN_W, MAIN_S), (BU0, MAIN_S), (BU0, BAY_S_IN), (BU1, BAY_S_IN),
           (BU1, MAIN_S), (EU0, MAIN_S), (EU0, EBAY_S_IN), (MAIN_E, EBAY_S_IN), (MAIN_E, EBAY_N_IN), (EU0, EBAY_N_IN),
           (EU0, MAIN_N), (BU1, MAIN_N), (BU1, BAY_N_IN), (BU0, BAY_N_IN), (BU0, TOOTH_HI)]
for a, b in zip(TOOTH_STEPS[:-1], TOOTH_STEPS[1:]):
    outline += [(b, TOOTH_LO), (b, TOOTH_HI if b != TOOTH_STEPS[-1] else STUB_V)]
outline += [(WING_W, STUB_V)]
outline = MS["ccw"](outline)
for i in range(len(outline)):
    a, b = outline[i], outline[(i + 1) % len(outline)]
    pa, pb = wv(*a), wv(*b)
    d = pb - pa
    L = d.length
    if L < 0.05:
        continue
    t = d / L
    nin = Vector((-t.y, t.x, 0))                   # CCW ring: interior on the left
    if a[0] == MAIN_W and b[0] == MAIN_W and max(a[1], b[1]) <= GAL["v1"] + 1e-6:
        continue                                   # buried in the copper gallery
    frame_box(rf, pa, t, nin, EZ, 0, L, 0, PAR_W, ROOF - 0.05, ROOF + PAR_H, STONE, "yYZ")

# ------------------------------------------------------------------ roof: solar panel frames on the A-frame monitors
for vc, hw, peak in SKYLIGHTS:
    nu = int((SKY_U[1] - SKY_U[0]) / 1.7)
    for k in range(nu + 1):
        u = SKY_U[0] + 0.15 + k * (SKY_U[1] - SKY_U[0] - 0.3) / nu
        for sgn in (-1, 1):
            e = vc + sgn * hw
            ex, ey = wv(u - 0.03, e), wv(u + 0.03, e)
            P = [wv(u - 0.03, e, ROOF + 0.02), wv(u + 0.03, e, ROOF + 0.02), wv(u + 0.03, vc, peak + 0.02),
                 wv(u - 0.03, vc, peak + 0.02)]
            fd.face(P, EZ + dirv(0, sgn) * 0.5, METAL)
    for sgn in (-1, 1):                                    # mid rail along each slope
        e = vc + sgn * hw * 0.5
        zz = ROOF + (peak - ROOF) * 0.5 + 0.02
        fd.face([wv(SKY_U[0], e - 0.03, zz), wv(SKY_U[1], e - 0.03, zz), wv(SKY_U[1], e + 0.03, zz),
                 wv(SKY_U[0], e + 0.03, zz)], EZ, METAL)

# ------------------------------------------------------------------ roof: standing seams on the copper gallery
g = GAL
eave_s0 = g["ridge"] - GAL_SLOPE_S * (g["ridge_v"] - g["v0"])
eave_n = g["ridge"] - GAL_SLOPE_N * (g["v1"] - g["ridge_v"])
ns = int((g["u1"] - g["u0"]) / 0.6)
for k in range(1, ns):
    u = g["u0"] + k * (g["u1"] - g["u0"]) / ns
    for (va, za), (vb, zb) in (((g["v0"], eave_s0), (g["ridge_v"], g["ridge"])),
                                ((g["ridge_v"], g["ridge"]), (g["v1"], eave_n))):
        h = 0.05
        for du, sgn in ((-0.015, -1), (0.015, 1)):
            fd.face([wv(u + du, va, za), wv(u + du, vb, zb), wv(u + du, vb, zb + h), wv(u + du, va, za + h)],
                    dirv(sgn, 0), COPPER)
        fd.face([wv(u - 0.015, va, za + h), wv(u + 0.015, va, za + h), wv(u + 0.015, vb, zb + h),
                 wv(u - 0.015, vb, zb + h)], EZ, COPPER)
# ridge cap
fd.face([wv(g["u0"], g["ridge_v"] - 0.15, g["ridge"] + 0.02), wv(g["u1"], g["ridge_v"] - 0.15, g["ridge"] + 0.02),
         wv(g["u1"], g["ridge_v"] + 0.15, g["ridge"] + 0.02), wv(g["u0"], g["ridge_v"] + 0.15, g["ridge"] + 0.02)],
        EZ, COPPER)

# ------------------------------------------------------------------ stone panel joints on every exposed Larvikite wall
# export pass (review defect 2): long panels in running bond: 1.2 m courses from the roof down, vertical joints every
# 2.4 m on a grid fixed along each wall plane, offset 1.2 m in alternate courses, each one course tall; 2 cm joints
# (MAT_DarkBronze is about 0.75x the new Larvikite value, so they read faint); nothing below the ground.
JH, JV, JW, JOFF = 1.2, 2.4, 0.02, 0.008
mobjs = [o for o in MASS.objects if o.type == "MESH"]
BVH = {}
for o in mobjs:
    me = o.data
    BVH[o.name] = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


def hidden(p, own):
    for name, bv in BVH.items():
        if name == own:
            continue
        loc, nrm, idx, dist = bv.find_nearest(p)
        if loc is not None and (p - loc).dot(nrm) < -1e-4:
            return True
    return False


def uvof(p):
    x, y = p.x, p.y
    C, S = math.cos(math.radians(18.5)), math.sin(math.radians(18.5))
    return x * C + y * S, -x * S + y * C


def strip(base, tdir, nrm, s0, s1, z0, z1, horizontal, own):
    """add the visible pieces of a joint strip from (s0,z0) to (s1,z1)"""
    L = (s1 - s0) if horizontal else (z1 - z0)
    n = max(1, int(L / 1.25) + 1)
    pts = []
    for k in range(n):
        a = k / n
        bb = (k + 1) / n
        mid = (a + bb) / 2
        sm = s0 + (s1 - s0) * mid if horizontal else s0
        zm = z0 + (z1 - z0) * mid if not horizontal else z0
        p = base + tdir * sm + EZ * zm + nrm * 0.05
        q = p + nrm * 0.45
        pts.append((a, bb, zm > gz(q.x, q.y) + 0.02 and not hidden(p, own)))
    runs, cur = [], None
    for a, bb, vis in pts:
        if vis:
            cur = [cur[0], bb] if cur else [a, bb]
        elif cur:
            runs.append(cur)
            cur = None
    if cur:
        runs.append(cur)
    for a, bb in runs:
        if horizontal:
            sa, sb = s0 + (s1 - s0) * a, s0 + (s1 - s0) * bb
            P = [base + tdir * sa + EZ * (z0 - JW / 2), base + tdir * sb + EZ * (z0 - JW / 2),
                 base + tdir * sb + EZ * (z0 + JW / 2), base + tdir * sa + EZ * (z0 + JW / 2)]
        else:
            za, zb = z0 + (z1 - z0) * a, z0 + (z1 - z0) * bb
            P = [base + tdir * (s0 - JW / 2) + EZ * za, base + tdir * (s0 + JW / 2) + EZ * za,
                 base + tdir * (s0 + JW / 2) + EZ * zb, base + tdir * (s0 - JW / 2) + EZ * zb]
        fd.face([q + nrm * JOFF for q in P], nrm, BRONZE)


def cut(iv, holes):
    """subtract intervals from interval iv"""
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
    return [(a, b) for a, b in out if b - a > 0.15]


nj = 0
for o in mobjs:
    me = o.data
    for p in me.polygons:
        if len(p.vertices) != 4 or abs(p.normal.z) > 0.1:
            continue
        if o.material_slots[p.material_index].material.name != STONE:
            continue
        V = [o.matrix_world @ me.vertices[i].co for i in p.vertices]
        nrm = (o.matrix_world.to_3x3() @ p.normal)
        nrm.z = 0
        nrm.normalize()
        tdir = Vector((-nrm.y, nrm.x, 0))
        sv = [v.dot(tdir) for v in V]
        order = sorted(range(4), key=lambda i: sv[i])
        Lp = sorted(order[:2], key=lambda i: V[i].z)
        Rp = sorted(order[2:], key=lambda i: V[i].z)
        sL, sR = sv[order[0]], sv[order[3]]
        if sR - sL < 0.1:
            continue
        base = V[Lp[0]] - tdir * sL
        base.z = 0
        zb = lambda s: V[Lp[0]].z + (V[Rp[0]].z - V[Lp[0]].z) * (s - sL) / (sR - sL)
        zt = lambda s: V[Lp[1]].z + (V[Rp[1]].z - V[Lp[1]].z) * (s - sL) / (sR - sL)
        # holes on this plane (axis-aligned grid planes only)
        uvs = [uvof(v) for v in V]
        hs = []
        for ax, const, r0, r1, hz0, hz1 in HOLES:
            k = 0 if ax == "u" else 1
            if all(abs(q[k] - const) < 0.05 for q in uvs):
                ends = [((const, r) if ax == "u" else (r, const)) for r in (r0, r1)]
                ss = sorted(wv(*e).dot(tdir) for e in ends)
                hs.append((ss[0], ss[1], hz0, hz1))
        # horizontal joints (courses from the roof down)
        zmin = min(v.z for v in V)
        z = ROOF - JH
        while z > zmin + 0.2:
            lo, hi = sL + 0.005, sR - 0.005
            # clip to zb(s) < z < zt(s) (both linear)
            ok = True
            for fz, above in ((zt, True), (zb, False)):
                f0, f1 = fz(sL), fz(sR)
                c0 = (z < f0 - 0.1) if above else (z > f0 + 0.1)
                c1 = (z < f1 - 0.1) if above else (z > f1 + 0.1)
                if not c0 and not c1:
                    ok = False
                    break
                if c0 != c1:
                    tcross = sL + (sR - sL) * ((z + (0.1 if above else -0.1)) - f0) / (f1 - f0)
                    if c0:
                        hi = min(hi, tcross)
                    else:
                        lo = max(lo, tcross)
            if ok and hi - lo > 0.05:
                for a, b in cut((lo, hi), [(h0, h1) for h0, h1, hz0, hz1 in hs if hz0 <= z <= hz1]):
                    strip(base, tdir, nrm, a, b, z, z, True, o.name)
                    nj += 1
            z -= JH
        # vertical joints, one course tall, staggered by JV / 2 in alternate courses
        k = 0
        while ROOF - k * JH > zmin:
            ct, cb = ROOF - k * JH, ROOF - (k + 1) * JH
            off = (k % 2) * JV / 2
            s = off + math.ceil((sL + 0.3 - off) / JV) * JV
            while s < sR - 0.3:
                q = base + tdir * s + nrm * 0.5
                z0 = max(cb, zb(s) + 0.05, gz(q.x, q.y))
                z1 = min(ct, zt(s) - 0.05)
                if z1 - z0 > 0.15:
                    for a, b in cut((z0, z1), [(hz0, hz1) for h0, h1, hz0, hz1 in hs if h0 <= s <= h1]):
                        strip(base, tdir, nrm, s, s, a, b, False, o.name)
                        nj += 1
                s += JV
            k += 1
print("JOINT strips", nj)

fa.obj("F_Facade_glazing", "FACADE")
fd.obj("F_Facade_detail", "JOINT_DETAIL", collide=False)
rf.obj("F_Roof_parapet_glazing", "ROOFS")


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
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
mats = sorted({s.material.name for o in _all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("MATS", len(mats), mats)
print("GRADES forbes", round(fN.ground(fN.L / 2), 2), "east", round(fE.ground(fE.L / 2), 2),
      "gallery", round(fG.ground(fG.L / 2), 2), "south", round(fS.ground(fS.L / 2), 2))
gl = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), gl)
r = dict(gl["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
