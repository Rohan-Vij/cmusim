# University Technology Development Center (UTDC), 4516 Henry St (OSM way/29094259): facades and roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/utdc.blend \
#       --python blender/reference/utdc/src/facades.py
# 1. re-execs massing.py (rebuilds UTDC_MASSING; no verify / save), 2. rebuilds every other child collection of UTDC
# (facades, roofs, trim detail, sign), 3. box UVs, 4. lidar check, save.
#
# Method (as fifth_4721): every wall gets a painted skin OFF proud of the massing wall (the massing walls sit on the
# lidar roof-edge lines; 0.18 m is well inside the verify edge tolerance) with punched openings and reveals back to the
# glass at G_W. The massing stays the shadow / collider source; its roof fit is unchanged.
#
# Evidence (Google Maps 3D mesh, Dec 2026, reference only; nothing saved or traced; NOTES.md "Facades"):
#   S (Winthrop St), square-on from heading 358 and from the SE (318): THREE pilaster bays (not four as the massing
#     notes guessed), a pair of punched windows centred in each bay -> 6 per floor; five window rows, the top row
#     short (about 1.1 m vs 1.85 m); sill courses running across each bay; a plain white cornice / coping. Ground
#     storey (a half storey below Henry St): two blue doors under the W bay's windows (a narrow one, then a wider
#     double one), a dark door under the middle bay's E window and a low wide dark louvre band in the E bay.
#     Measured on the heading-358 view (scale 21-22 px/m, foreshortening < 8 deg): windows (from the SW corner)
#     1.9 4.2 | 7.4 9.3 | 12.5 14.6 (all ~0.35 E of the symmetric 1.59 3.69 | 6.87 8.97 | 12.15 14.25 used, the edge
#     detection bias), sills 2.7 6.1 9.3 12.8 16.1 m over Winthrop St (7.2) -> 9.9 13.3 16.5 20.0 23.3; a 3.35 m
#     storey rhythm. Floor 1 at ~9.15 is ~0.5 m over Henry St (8.4-8.9), which explains Henry St as the address.
#   E (3 m gap to Craig Hall), from 268 / 275 / 318: a blank stretch of ~6.5 m at the S end (stair), then pairs of
#     windows about every 8.3 m (pairs measured at 8.6, 16.8, 25.3 m from the SE corner, 2.5-2.8 m apart) and a single
#     column near the N end; the lower storeys hidden behind Craig Hall's roof and penthouse.
#   N (Henry St), from 178 and 205: no pilasters, 7 evenly spaced window columns; a round-arched entrance near the NE
#     corner, a wide dark ground-level opening (loading door) in the middle with a dark panel over it where the
#     floor-1 windows would be, and floor-1 windows only in the two W columns.
#   W (Utica Way), from 85: blank, painted dark charcoal over all but the S ~6.3 m, which is white like the S face;
#     a white coping on the edge. Roof: rust-brown membrane, white copings, two small dark hatches in the S half.
# Export pass (review fixes; Street View Nov 2024 pano tY6oKs02jD4d7P-8bgMm5A on Henry St + a Winthrop St photo
#   sphere): the N "arch entrance" is a keyhole relief (oculus, panel, round-headed window, no door) and the "loading
#   door" the recessed main portal (notch in M_Body, massing.py PORTAL) with the name over it; blue sashes everywhere;
#   a grey stone base; E piers, segmental heads and the NE-end window pattern; S basement window; roof fans 2x2.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +5.49 deg.
# Wall frame: s along a->b (ring points, CCW), w outward (right of a->b seen from above), z = world Z;
# w = 0 is the massing wall, w = OFF the painted skin.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "utdc", "UTDC"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
U_W, U_E, V_S, V_N = MS["U_W"], MS["U_E"], MS["V_S"], MS["V_N"]
Z_ROOF, Z_ROOF_W = MS["Z_ROOF"], MS["Z_ROOF_W"]
Z_COPE_S, Z_PAR_N = MS["S_COPE"][2], MS["N_PAR"][2]

OFF, G_W = 0.18, 0.03           # painted skin / glass plane, w outward of the massing wall (0.15 reveal)
# 7 materials (one primitive each after pack, budget 8): the massing's three + glass, dark sash metal, dark paint, blue
PAINT, ROOFM, METAL = "MAT_PaintedMasonry", "MAT_RoofMembrane", "MAT_MetalPanel"
GLASS, DARK = "MAT_GlassDark", "MAT_DarkBronze"
DPAINT, BLUE = "MAT_PaintedMasonryDark", "MAT_DoorBlue"
STONE = "MAT_StonePanelGrey"    # export pass: grey rock-faced stone base (shared name / colour, as the grey base courses)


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # shared: dark window glass
mat(DARK, (0.12, 0.10, 0.08), 0.5, 0.4)                  # shared: black / dark sashes, doors, louvres, hatches
mat(DPAINT, (0.13, 0.14, 0.16), 0.9)                     # dark charcoal paint on the Utica Way (W) wall
mat(BLUE, (0.16, 0.36, 0.62), 0.6)                       # cobalt-blue paint: doors and every window sash / frame
mat(STONE, (0.66, 0.64, 0.60), 0.85)                     # grey rock-faced stone base (S, E, N faces)
assert all(n in bpy.data.materials for n in (PAINT, ROOFM, METAL))   # from massing.py

# ---- levels (Google 3D, see header): floor 1 ~9.15, 3.35 m storeys; top row short
ROWS = [(9.95, 11.80), (13.30, 15.15), (16.65, 18.50), (20.00, 21.85)]   # floors 1-4 (sill, head)
TOPROW = (23.35, 24.45)                                                   # floor 5: short windows
WW = 0.95                       # window opening width
# S face: three bays, a pair centred in each
S_BAY = (U_E - U_W) / 3.0
S_PIL = [U_W + S_BAY, U_W + 2 * S_BAY]                     # bay-dividing pilasters (grid u)
S_WIN = [U_W + S_BAY * (k + 0.5) + d for k in range(3) for d in (-1.05, 1.05)]
# E face: pairs every 8.3 m from 8.6 m N of the SE corner, a single column 2.5 m short of the NE corner
E_WIN = [V_S + 8.6 + 8.3 * k + d for k in range(5) for d in (-1.3, 1.3)] + [V_N - 2.5]
# N face: 7 columns 2.2 m apart, symmetric; s from the NE corner
N_COL = [U_E - (1.325 + 2.2 * k) for k in range(7)]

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
    """box a0..a1 along ex, b0..b1 along ey, c0..c1 along ez from origin P; sides: x/X = -ex/+ex faces, y/Y, z/Z"""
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


O3 = Vector((0, 0, 0))
EU = Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0))
EV = Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0))
EZ = Vector((0, 0, 1))


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="xXyYzZ"):
    """axis box in grid G: x/X = W/E faces, y/Y = S/N faces, z/Z = bottom/top"""
    frame_box(mb, O3, EU, EV, EZ, u0, u1, v0, v1, z0, z1, m, sides)


def cyl(mb, u, v, r, z0, z1, m, n=10, caps="Z"):
    C = Vector((*G(u, v), 0))
    ring = lambda z: [Vector((*G(u + r * math.cos(2 * math.pi * (k + 0.5) / n),
                                   v + r * math.sin(2 * math.pi * (k + 0.5) / n)), z)) for k in range(n)]
    A, B = ring(z0), ring(z1)
    for k in range(n):
        j = (k + 1) % n
        nrm = (A[k] + A[j]) / 2 - Vector((C.x, C.y, z0))
        nrm.z = 0
        mb.face([A[k], A[j], B[j], B[k]], nrm, m)
    if "Z" in caps:
        mb.face(B, EZ, m)


# ------------------------------------------------------------------ walls
class Wall:
    """A facade plane between grid points a and b (CCW); outward = right of a->b."""

    def __init__(s, name, a, b, side, ext0, ext1, z1a, z1b, m=PAINT):
        s.name, s.side, s.a, s.b, s.m = name, side, a, b, m
        s.p0 = Vector((*G(*a), 0.0))
        p1 = Vector((*G(*b), 0.0))
        d = p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.s0, s.s1 = -ext0, s.L + ext1
        s.mb, s.db = MB(), MB()
        s.holes = []                              # (s0, s1, z0, z1)
        s.z1a, s.z1b = z1a, z1b                   # skin top at s0 / s1 (the W wall follows the roof wedge)

    def sc(s, k):
        """s of a grid coordinate along the wall (u for E-W walls, v for N-S walls)"""
        (ua, va), (ub, vb) = s.a, s.b
        if abs(ub - ua) > abs(vb - va):
            return (k - ua) / (ub - ua) * s.L
        return (k - va) / (vb - va) * s.L

    def P(s, sv, w, z):
        return s.p0 + s.t * sv + s.n * w + EZ * z

    def box(s, mb, a0, a1, w0, w1, z0, z1, m, sides="xXyYzZ"):
        frame_box(mb, s.p0, s.t, s.n, EZ, a0, a1, w0, w1, z0, z1, m, sides)

    def rect_w(s, mb, a0, a1, z0, z1, w, m):
        if a1 - a0 > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(a0, w, z0), s.P(a1, w, z0), s.P(a1, w, z1), s.P(a0, w, z1)], s.n, m)

    def ground(s, sv, w=1.2):
        return gz(*(s.p0 + s.t * sv + s.n * w).xy)

    def gmin(s):
        return min(s.ground(sv) for sv in (0.3, s.L * 0.25, s.L / 2, s.L * 0.75, s.L - 0.3))


def skin(W, z0, w=OFF):
    """skin plane at w from W.s0..W.s1, z0 .. top (top may slope linearly from z1a to z1b), with W.holes cut out and
    reveals back to the glass. Holes never reach the top band, so the band above the highest hole is one face."""
    m = W.m
    H = [(max(h[0], W.s0), min(h[1], W.s1), h[2], h[3], h[4] if len(h) > 4 else G_W) for h in W.holes]
    H = [h for h in H if h[1] - h[0] > 1e-3]
    zmax = max([h[3] for h in H] + [z0])
    zs = sorted({z0, zmax} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = W.s0
        for a, b in cut + [(W.s1, W.s1)]:
            if a - u > 1e-4:
                W.rect_w(W.mb, u, a, za, zb, w, m)
            u = max(u, b)
    # top band zmax .. sloped top
    W.mb.face([W.P(W.s0, w, zmax), W.P(W.s1, w, zmax), W.P(W.s1, w, W.z1b), W.P(W.s0, w, W.z1a)], W.n, m)
    for a, b, za, zb, gw in H:
        mb = W.mb
        mb.face([W.P(a, gw, za), W.P(a, w, za), W.P(a, w, zb), W.P(a, gw, zb)], W.t, m)
        mb.face([W.P(b, gw, za), W.P(b, w, za), W.P(b, w, zb), W.P(b, gw, zb)], -W.t, m)
        mb.face([W.P(a, gw, zb), W.P(b, gw, zb), W.P(b, w, zb), W.P(a, w, zb)], -EZ, m)
        mb.face([W.P(a, gw, za), W.P(b, gw, za), W.P(b, w, za), W.P(a, w, za)], EZ, m)


def window(W, sc, z0, z1, width=WW, sill=True, rail=True, rise=0.0):
    """punched window centred at s = sc: hole, dark glass, cobalt-blue frame (review defect 3: every sash on every
    face is painted blue), a meeting rail (double-hung), painted sill. rise > 0: segmental-arched head springing at
    z1 (E face, review defect 5): the spandrels above the arc are filled back on the skin plane, with a curved reveal,
    a glass segment and a blue frame band following the arc."""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1 + rise))
    W.rect_w(W.mb, a, b, z0, z1, G_W, GLASS)
    fw, d, w0 = 0.06, 0.05, G_W
    db = W.db
    if rise <= 0:
        W.box(db, a, b, w0, w0 + d, z1 - fw, z1, BLUE, "Yz")
    W.box(db, a, b, w0, w0 + d, z0, z0 + fw, BLUE, "YZ")
    W.box(db, a, a + fw, w0, w0 + d, z0 + fw, z1 - (0 if rise > 0 else fw), BLUE, "YX")
    W.box(db, b - fw, b, w0, w0 + d, z0 + fw, z1 - (0 if rise > 0 else fw), BLUE, "Yx")
    if rail:
        zm = z0 + (z1 - z0) * 0.5
        W.box(db, a + fw, b - fw, w0, w0 + d + 0.02, zm - 0.03, zm + 0.03, BLUE, "YzZ")
    if sill:
        W.box(W.mb, a - 0.08, b + 0.08, OFF, OFF + 0.07, z0 - 0.10, z0, PAINT, "YZzxX")
    if rise > 0:
        r = width / 2
        R = (r * r + rise * rise) / (2 * rise)
        crown, n = z1 + rise, 4
        arc = []
        for k in range(n + 1):
            s = a + width * k / n
            arc.append((s, z1 + math.sqrt(max(R * R - (s - sc) ** 2, 0.0)) - (R - rise)))
        zc = z1 + rise - R                                   # circle centre (below the spring)
        for k in range(n):
            (s1, q1), (s2, q2) = arc[k], arc[k + 1]
            cs = a if k < n / 2 else b
            W.mb.face([W.P(cs, OFF, crown), W.P(s1, OFF, q1), W.P(s2, OFF, q2)], W.n, PAINT)       # spandrel
            nrm = -(W.t * ((s1 + s2) / 2 - sc) + EZ * ((q1 + q2) / 2 - zc))
            W.mb.face([W.P(s1, G_W, q1), W.P(s2, G_W, q2), W.P(s2, OFF, q2), W.P(s1, OFF, q1)], nrm, PAINT)
            W.mb.face([W.P(s1, G_W, z1), W.P(s1, G_W, q1), W.P(s2, G_W, q2), W.P(s2, G_W, z1)], W.n, GLASS)
            db.face([W.P(s1, w0 + d, q1 - fw), W.P(s2, w0 + d, q2 - fw), W.P(s2, w0 + d, q2),
                     W.P(s1, w0 + d, q1)], W.n, BLUE)                                         # frame on the arc


def louvre(W, sc, z0, z1, width):
    """opening filled with a dark louvre / grille"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1))
    W.rect_w(W.mb, a, b, z0, z1, G_W, DARK)
    n = max(3, int((z1 - z0) / 0.16))
    for k in range(n):
        z = z0 + 0.08 + (z1 - z0 - 0.16) * k / (n - 1)
        W.box(W.db, a + 0.03, b - 0.03, G_W, G_W + 0.06, z - 0.025, z + 0.025, DARK, "YZ")


def solid_door(W, sc, z0, width, height, m, leaves=1, transom=0.0):
    """painted / metal door: hole, door leaves (panel m) in a dark frame, optional glazed transom"""
    a, b = sc - width / 2, sc + width / 2
    zt = z0 + height + transom
    W.holes.append((a, b, z0, zt))
    W.rect_w(W.mb, a, b, z0, z0 + height, G_W, m)
    if transom:
        W.rect_w(W.mb, a, b, z0 + height, zt, G_W, GLASS)
        W.box(W.db, a, b, G_W, G_W + 0.05, z0 + height - 0.04, z0 + height + 0.04, DARK, "YzZ")
    db, fw, d = W.db, 0.07, 0.05
    W.box(db, a, b, G_W, G_W + d, zt - fw, zt, DARK, "Yz")
    W.box(db, a, a + fw, G_W, G_W + d, z0, zt - fw, DARK, "YX")
    W.box(db, b - fw, b, G_W, G_W + d, z0, zt - fw, DARK, "Yx")
    for k in range(1, leaves):
        s = a + width * k / leaves
        W.box(db, s - 0.02, s + 0.02, G_W, G_W + 0.03, z0, z0 + height, DARK, "YxX")
    for k in range(leaves):                       # a raised panel moulding per leaf
        s0, s1 = a + width * k / leaves + 0.15, a + width * (k + 1) / leaves - 0.15
        for za, zb in ((z0 + 0.25, z0 + height * 0.45), (z0 + height * 0.52, z0 + height - 0.20)):
            W.box(db, s0, s1, G_W, G_W + 0.02, za, zb, m, "YxXzZ")
    # one step / threshold
    W.box(W.mb, a - 0.10, b + 0.10, OFF - 0.02, OFF + 0.35, W.ground(sc) - 0.20, z0, PAINT, "YZxX")


def arch_window(W, sc, z0, width, crown):
    """tall round-headed window (Henry St keyhole, review defect 1): rectangular hole up to the crown; the spandrels
    are filled back on the skin plane, a curved reveal, a fanlight in the semicircle, glass below the spring, blue
    frame / transom / centre mullion / fanlight muntins, a painted archivolt band and a painted sill. No door."""
    r = width / 2
    a, b, zs = sc - r, sc + r, crown - r
    W.holes.append((a, b, z0, crown))
    n = 10
    arc = [(sc - r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    mb = W.mb
    for k in range(n):                             # spandrel fill: fan from the nearer upper corner
        (s1, z1), (s2, z2) = arc[k], arc[k + 1]
        cs = a if k < n / 2 else b
        mb.face([W.P(cs, OFF, crown), W.P(s1, OFF, z1), W.P(s2, OFF, z2)], W.n, PAINT)
        nrm = Vector((0, 0, 0)) - (W.t * ((s1 + s2) / 2 - sc) + EZ * ((z1 + z2) / 2 - zs))
        mb.face([W.P(s1, G_W, z1), W.P(s2, G_W, z2), W.P(s2, OFF, z2), W.P(s1, OFF, z1)], nrm, PAINT)
        mb.face([W.P(sc, G_W, zs), W.P(s1, G_W, z1), W.P(s2, G_W, z2)], W.n, GLASS)       # fanlight
    W.rect_w(W.mb, a, b, z0, zs, G_W, GLASS)
    db = W.db
    W.box(db, a, b, G_W, G_W + 0.05, zs - 0.05, zs + 0.05, BLUE, "YzZ")                  # transom bar
    W.box(db, a, b, G_W, G_W + 0.05, z0, z0 + 0.07, BLUE, "YZ")                          # bottom rail
    for s in (a, sc, b):
        W.box(db, s - 0.05 if s > a else s, s + 0.05 if s < b else s, G_W, G_W + 0.06, z0 + 0.07, zs - 0.05, BLUE,
              "YxX")
    W.box(db, a + 0.05, b - 0.05, G_W, G_W + 0.04, z0 + (zs - z0) * 0.5 - 0.03, z0 + (zs - z0) * 0.5 + 0.03, BLUE,
          "YzZ")                                                                            # meeting rails
    for s in (sc - r / 2, sc, sc + r / 2):                                                # fanlight muntins
        W.box(db, s - 0.02, s + 0.02, G_W, G_W + 0.03, zs + 0.05,
              zs + r * math.sin(math.acos((s - sc) / r)) - 0.02, BLUE, "YxX")
    for k in range(n):                             # painted archivolt band round the arch (proud 0.05)
        (s1, z1), (s2, z2) = arc[k], arc[k + 1]
        o = 0.22
        q1 = (sc + (s1 - sc) * (r + o) / r, zs + (z1 - zs) * (r + o) / r)
        q2 = (sc + (s2 - sc) * (r + o) / r, zs + (z2 - zs) * (r + o) / r)
        db.face([W.P(s1, OFF + 0.05, z1), W.P(s2, OFF + 0.05, z2), W.P(q2[0], OFF + 0.05, q2[1]),
                 W.P(q1[0], OFF + 0.05, q1[1])], W.n, PAINT)
        db.face([W.P(q1[0], OFF, q1[1]), W.P(q2[0], OFF, q2[1]), W.P(q2[0], OFF + 0.05, q2[1]),
                 W.P(q1[0], OFF + 0.05, q1[1])],
                W.t * ((q1[0] + q2[0]) / 2 - sc) + EZ * ((q1[1] + q2[1]) / 2 - zs), PAINT)
    W.box(W.mb, a - 0.10, b + 0.10, OFF, OFF + 0.08, z0 - 0.12, z0, PAINT, "YZzxX")        # sill


def oculus(W, sc, zc, r, n=12):
    """round window (Henry St keyhole, review defect 1): square hole, the corners filled back on the skin plane,
    a round reveal, an n-gon of glass with a blue frame ring, and a painted surround ring 0.08 proud."""
    a, b = sc - r, sc + r
    W.holes.append((a, b, zc - r, zc + r))
    pt = [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
    for k in range(n):
        (s1, z1), (s2, z2) = pt[k], pt[k + 1]
        ang = 2 * math.pi * (k + 0.5) / n
        cs = b if math.cos(ang) > 0 else a
        cz = zc + r if math.sin(ang) > 0 else zc - r
        W.mb.face([W.P(cs, OFF, cz), W.P(s1, OFF, z1), W.P(s2, OFF, z2)], W.n, PAINT)       # corner fill
        nrm = -(W.t * ((s1 + s2) / 2 - sc) + EZ * ((z1 + z2) / 2 - zc))
        W.mb.face([W.P(s1, G_W, z1), W.P(s2, G_W, z2), W.P(s2, OFF + 0.08, z2), W.P(s1, OFF + 0.08, z1)], nrm,
                  PAINT)                                                                     # round reveal
        ri, ro = (r - 0.08) / r, (r + 0.16) / r
        i1 = (sc + (s1 - sc) * ri, zc + (z1 - zc) * ri)
        i2 = (sc + (s2 - sc) * ri, zc + (z2 - zc) * ri)
        o1 = (sc + (s1 - sc) * ro, zc + (z1 - zc) * ro)
        o2 = (sc + (s2 - sc) * ro, zc + (z2 - zc) * ro)
        W.db.face([W.P(s1, G_W + 0.04, z1), W.P(s2, G_W + 0.04, z2), W.P(i2[0], G_W + 0.04, i2[1]),
                   W.P(i1[0], G_W + 0.04, i1[1])], W.n, BLUE)                                # blue frame ring
        W.mb.face([W.P(s1, OFF + 0.08, z1), W.P(s2, OFF + 0.08, z2), W.P(o2[0], OFF + 0.08, o2[1]),
                   W.P(o1[0], OFF + 0.08, o1[1])], W.n, PAINT)                               # surround ring
        W.mb.face([W.P(o1[0], OFF, o1[1]), W.P(o2[0], OFF, o2[1]), W.P(o2[0], OFF + 0.08, o2[1]),
                   W.P(o1[0], OFF + 0.08, o1[1])], -nrm, PAINT)
    W.mb.face([W.P(s, G_W, z) for s, z in pt[:-1]], W.n, GLASS)


def basement_window(W, sc, z0, z1, width, lights=4):
    """low wide basement window in the stone base (S face E bay, review defect 6): glass, blue frame, mullions"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1))
    W.rect_w(W.mb, a, b, z0, z1, G_W, GLASS)
    db, fw, d = W.db, 0.07, 0.05
    W.box(db, a, b, G_W, G_W + d, z1 - fw, z1, BLUE, "Yz")
    W.box(db, a, b, G_W, G_W + d, z0, z0 + fw, BLUE, "YZ")
    W.box(db, a, a + fw, G_W, G_W + d, z0 + fw, z1 - fw, BLUE, "YX")
    W.box(db, b - fw, b, G_W, G_W + d, z0 + fw, z1 - fw, BLUE, "Yx")
    for k in range(1, lights):
        s = a + width * k / lights
        W.box(db, s - 0.04, s + 0.04, G_W, G_W + d, z0 + fw, z1 - fw, BLUE, "YxX")


BP = 0.12                         # stone base projection over the painted skin (covers the 0.10 piers / pilasters)


def stone_base(W, excl, ext0=0.0, ext1=0.0, cap=99.0, run=3.0):
    """grey rock-faced stone base (review defect 4): from below grade to grade + 1.0, stepped with grade in <= run m
    lengths, cut round the openings in excl [(s0, s1)], top capped at cap."""
    zb = W.gmin() - 0.40
    lo, hi = W.s0 - ext0, W.s1 + ext1
    free, u = [], lo
    for a, b in sorted(excl) + [(hi, hi)]:
        if a - u > 0.05:
            free.append((u, a))
        u = max(u, b)
    for a, b in free:
        k = max(1, int(math.ceil((b - a) / run)))
        for i in range(k):
            r0, r1 = a + (b - a) * i / k, a + (b - a) * (i + 1) / k
            top = min(W.ground(min(max((r0 + r1) / 2, 0.3), W.L - 0.3)) + 1.0, cap)
            W.box(W.mb, r0, r1, OFF, OFF + BP, zb, top, STONE, "YZxX")


# ---- walls (CCW grid points). Skin tops: S coping 27.00, N parapet 27.40, W follows the roof wedge, E the roof.
P_SW, P_SE, P_NE, P_NW = (U_W, V_S), (U_E, V_S), (U_E, V_N), (U_W, V_N)
V_WPAINT = V_S + 6.30            # W wall: white over its S 6.3 m, dark charcoal N of that (Google 3D heading 85)
WALLS = {
    "S": Wall("S", P_SW, P_SE, "S", OFF, OFF, Z_COPE_S, Z_COPE_S),
    "E": Wall("E", P_SE, P_NE, "E", OFF, OFF, Z_ROOF, Z_ROOF),
    "N": Wall("N", P_NE, P_NW, "N", OFF, OFF, Z_PAR_N, Z_PAR_N),
    "W_DARK": Wall("W_DARK", P_NW, (U_W, V_WPAINT), "W", OFF, 0.0, Z_ROOF_W, Z_ROOF_W, DPAINT),
    "W_WHITE": Wall("W_WHITE", (U_W, V_WPAINT), P_SW, "W", 0.0, OFF, Z_ROOF_W, Z_ROOF_W),
}
WS, WE, WN = WALLS["S"], WALLS["E"], WALLS["N"]

# ---- S face (Winthrop St): 3 bays x 2 windows on floors 1-5; ground storey doors and louvre
for u in S_WIN:
    for z0, z1 in ROWS:
        window(WS, WS.sc(u), z0, z1, sill=False)
    window(WS, WS.sc(u), TOPROW[0], TOPROW[1], sill=False, rail=False)
gs = WS.gmin()
solid_door(WS, WS.sc(S_WIN[0]), WS.ground(WS.sc(S_WIN[0])) + 0.12, 1.00, 2.10, BLUE)
solid_door(WS, WS.sc(S_WIN[1]), WS.ground(WS.sc(S_WIN[1])) + 0.12, 1.80, 2.30, BLUE, leaves=2)
solid_door(WS, WS.sc(S_WIN[3]), WS.ground(WS.sc(S_WIN[3])) + 0.12, 1.00, 2.10, DARK, transom=0.0)
_ul = U_W + S_BAY * 2.5
# E bay ground storey (Winthrop St photo sphere, review defect 6): a wide low blue-framed basement window in the stone
# base and a flush lighter infill panel (an old opening, filled in) over it, below the floor-1 sill course
_gu = WS.ground(WS.sc(_ul))
basement_window(WS, WS.sc(_ul), _gu + 0.20, _gu + 1.30, 3.90)
WS.box(WS.db, WS.sc(_ul) - 1.75, WS.sc(_ul) + 1.75, OFF, OFF + 0.02, _gu + 1.45, min(_gu + 3.25, ROWS[0][0] - 0.25),
       PAINT, "YZzxX")
S_EXCL = [(WS.sc(S_WIN[0]) - 0.62, WS.sc(S_WIN[0]) + 0.62), (WS.sc(S_WIN[1]) - 1.02, WS.sc(S_WIN[1]) + 1.02),
          (WS.sc(S_WIN[3]) - 0.62, WS.sc(S_WIN[3]) + 0.62), (WS.sc(_ul) - 1.95, WS.sc(_ul) + 1.95)]
# ---- E face (walkway E of the building): blank S 6.5 m (stair), pairs every 8.3 m, a single near the N end.
# Review defect 5 (Street View Nov 2024 pano tY6oKs02jD4d7P-8bgMm5A): segmental-arched heads and projecting sills;
# the NE-end single column (v 170.55) has windows on floors 1 and 4 only; the N window of the last pair (v 166.8)
# only on floors 4-5; full-height piers between the pairs and at the corners.
E_ROWS = ROWS + [TOPROW]
E_KEEP = {len(E_WIN) - 1: (0, 3), 9: (3, 4)}          # column index -> rows kept (0-3 floors 1-4, 4 floor 5)
for ci, v in enumerate(E_WIN):
    for ri, (z0, z1) in enumerate(E_ROWS):
        if ci in E_KEEP and ri not in E_KEEP[ci]:
            continue
        window(WE, WE.sc(v), z0, z1, rail=ri < 4, rise=0.15)
E_PIER = [V_S + 12.75 + 8.3 * k for k in range(4)] + [V_S + 45.0]
for v in E_PIER:
    s = WE.sc(v)
    WE.box(WE.mb, s - 0.35, s + 0.35, OFF, OFF + 0.10, WE.gmin() - 0.40, Z_ROOF, PAINT, "YxXZ")
for a, b in ((WE.s0, 0.80), (WE.L - 0.80, WE.s1)):
    WE.box(WE.mb, a, b, OFF, OFF + 0.10, WE.gmin() - 0.40, Z_ROOF, PAINT, "YxXZ")
_sp = WE.sc(165.5)                                    # downpipe beside the last pair (pano)
WE.box(WE.db, _sp - 0.06, _sp + 0.06, OFF + 0.05, OFF + 0.17, WE.ground(_sp) - 0.05, Z_ROOF - 0.10, DARK, "YxXZ")
# ---- N face (Henry St): 7 columns on floors 2-5; floor 1 only in the two W columns.
# Review defect 1 (pano tY6oKs02jD4d7P-8bgMm5A): near the NE corner a vertical "keyhole" relief (a round window near
# grade, a projecting panel, a tall round-headed window) with no door; the main entrance is the deep square recessed
# portal at u -334.5..-330.3 (cut into M_Body by massing.py), with the building name in blue letters over it.
U_KEY = -328.0
for k, u in enumerate(N_COL):
    for ri, (z0, z1) in enumerate(ROWS[1:], start=1):
        if k <= 1 and ri in (1, 2):                   # floors 2-3 of the two E columns: the keyhole stands there
            continue
        window(WN, WN.sc(u), z0, z1)
    window(WN, WN.sc(u), TOPROW[0], TOPROW[1], rail=False)
    if k >= 5:
        window(WN, WN.sc(u), ROWS[0][0], ROWS[0][1])
_sk = WN.sc(U_KEY)
oculus(WN, _sk, 9.85, 0.70)
WN.box(WN.mb, _sk - 1.15, _sk + 1.15, OFF, OFF + 0.08, 10.70, 12.50, PAINT, "YZzxX")      # projecting panel
arch_window(WN, _sk, 13.00, 2.20, 16.50)
PU0, PU1, PV_BACK, PZH = MS["PORTAL"]
PZF = MS["PORTAL_ZF"]
_pa, _pb = WN.sc(PU1), WN.sc(PU0)                     # N wall runs E -> W, so u1 (E jamb) has the smaller s
_sd = 0.5 * (_pa + _pb)
_gd = PZF
WN.holes.append((_pa, _pb, PZF, PZH, 0.0))            # reveals back to the massing notch (w = 0)
_wb = PV_BACK - V_N + 0.02                            # back wall of the portal (w < 0)
WN.rect_w(WN.mb, _sd - 1.50, _sd + 1.50, PZF, PZF + 2.70, _wb, GLASS)                     # glazed entry wall
for s in (_sd - 1.50, _sd - 0.95, _sd, _sd + 0.95, _sd + 1.50):                           # door pair + side lites
    WN.box(WN.db, s - 0.05, s + 0.05, _wb, _wb + 0.06, PZF, PZF + 2.70, DARK, "YxX")
for z in (PZF + 0.03, PZF + 2.20, PZF + 2.67):
    WN.box(WN.db, _sd - 1.50, _sd + 1.50, _wb, _wb + 0.06, z - 0.03, z + 0.03, DARK, "YzZ")
N_EXCL = [(_pa, _pb), (_sk - 0.90, _sk + 0.90)]

# ---- skins, copings, cornice, pilasters, sill courses
for nm, W in WALLS.items():
    zb = W.gmin() - 0.40
    skin(W, zb)
    # coping cap on the skin top (white), following the slope; runs back over the massing edge
    e0 = 0.06 if W.s0 < 0 else 0.0
    e1 = 0.06 if W.s1 > W.L else 0.0
    zt = max(W.z1a, W.z1b)
    W.box(W.mb, W.s0 - e0, W.s1 + e1, -0.30, OFF + 0.06, zt, zt + 0.08, PAINT, "yYZzxX")
# stone base on S, E, N (the S and N bases wrap the E corners; the hidden W side has none)
stone_base(WS, S_EXCL, ext1=BP)
stone_base(WE, [], cap=ROWS[0][0] - 0.25)
stone_base(WN, N_EXCL, ext0=BP, cap=ROWS[0][0] - 0.25)
# S cornice: plain projecting band under the coping (Google 3D: a white projecting coping band)
WS.box(WS.mb, WS.s0 - 0.12, WS.s1 + 0.12, OFF, OFF + 0.24, Z_COPE_S - 0.42, Z_COPE_S - 0.02, PAINT, "yYzZxX")
WN.box(WN.mb, WN.s0 - 0.08, WN.s1 + 0.08, OFF, OFF + 0.14, Z_PAR_N - 0.30, Z_PAR_N - 0.02, PAINT, "YzZxX")
# S pilasters: corner piers 0.60 and two bay pilasters 0.50, 0.10 proud, from below grade to the cornice
zpb, zpt = WS.gmin() - 0.40, Z_COPE_S - 0.42
for a, b in ((WS.s0, 0.60), (WS.L - 0.60, WS.s1)):
    WS.box(WS.mb, a, b, OFF, OFF + 0.10, zpb, zpt, PAINT, "YxX")
for u in S_PIL:
    s = WS.sc(u)
    WS.box(WS.mb, s - 0.25, s + 0.25, OFF, OFF + 0.10, zpb, zpt, PAINT, "YxX")
# S sill courses across each bay between the pilasters (Google 3D close views: continuous sills)
_edges = [0.60] + [WS.sc(u) + d for u in S_PIL for d in (-0.25, 0.25)] + [WS.L - 0.60]
for z0, _ in ROWS + [TOPROW]:
    for k in range(3):
        WS.box(WS.mb, _edges[2 * k], _edges[2 * k + 1], OFF, OFF + 0.07, z0 - 0.12, z0, PAINT, "YZz")
# close the skin thickness (w 0..OFF) where a wall's top stands above its neighbour's (S / N over E and W)
def end_fill(W, sv, z0, z1, nrm):
    W.mb.face([W.P(sv, 0, z0), W.P(sv, OFF, z0), W.P(sv, OFF, z1), W.P(sv, 0, z1)], nrm, PAINT)


end_fill(WS, WS.s1, Z_ROOF, Z_COPE_S, WS.t)
end_fill(WN, WN.s0, Z_ROOF, Z_PAR_N, -WN.t)
end_fill(WN, WN.s1, Z_ROOF_W, Z_PAR_N, WN.t)
for nm, W in WALLS.items():
    W.mb.obj(f"F_{nm}_skin", f"FACADE_{W.side}")
    W.db.obj(f"F_{nm}_detail", "TRIM_DETAIL", collide=False)

# ================================================================== roofs: unit louvres / fans, ducts, hatches
rf, rf_d = MB(), MB()
UNITS = {r[0]: r[1:] for r in MS["UNITS"]}
u0, u1, v0, v1, zt = UNITS["M_RoofUnit"]
for k in range(4):                                    # louvre slats on the main unit's long (E / W) sides
    z = Z_ROOF + 0.45 + k * 0.30
    gbox(rf_d, u0 - 0.04, u0, v0 + 0.4, v1 - 0.4, z, z + 0.10, DARK, "xZz")
    gbox(rf_d, u1, u1 + 0.04, v0 + 0.4, v1 - 0.4, z, z + 0.10, DARK, "XZz")
for uf in (-333.4, -331.4):                           # condenser fans: a 2x2 cluster at the N end (top-down, review 8)
    for vf in (158.6, 160.0):
        cyl(rf_d, uf, vf, 0.55, zt, zt + 0.12, DARK, 12)
gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, zt - 0.06, zt, METAL, "xXyYz")    # lid lip (no top: review 9)
# duct seams (flanges every 1.5 m)
for nm in ("M_DuctS", "M_DuctN"):
    u0, u1, v0, v1, zt = UNITS[nm]
    for k in range(1, int((u1 - u0) / 1.5) + 1):
        u = u0 + k * 1.5
        if u < u1 - 0.2:
            gbox(rf_d, u - 0.03, u + 0.03, v0 - 0.03, v1 + 0.03, Z_ROOF, zt + 0.03, METAL, "xXyYZ")
for nm in ("M_DuctW",):
    u0, u1, v0, v1, zt = UNITS[nm]
    for k in range(1, int((v1 - v0) / 1.5) + 1):
        v = v0 + k * 1.5
        if v < v1 - 0.2:
            gbox(rf_d, u0 - 0.03, u1 + 0.03, v - 0.03, v + 0.03, Z_ROOF, zt + 0.03, METAL, "xXyYZ")
# pipe sleepers under the pipe run
u0, u1, v0, v1, zt = UNITS["M_RoofPipe"]
for k in range(4):
    u = u0 + 0.3 + (u1 - u0 - 0.6) * k / 3
    gbox(rf_d, u - 0.10, u + 0.10, v0 - 0.15, v1 + 0.15, Z_ROOF - 0.02, Z_ROOF + 0.20, DARK, "xXyYZ")


def roof_z(u):
    return Z_ROOF if u >= MS["U_WEDGE"] else Z_ROOF_W + (Z_ROOF - Z_ROOF_W) * (u - U_W) / (MS["U_WEDGE"] - U_W)


# two small dark hatches in the S half (Google 3D top-down / obliques; under the lidar's 0.3 m)
for uc, vc in ((-337.0, 135.0), (-330.0, 129.0)):
    zr = roof_z(uc)
    gbox(rf, uc - 0.45, uc + 0.45, vc - 0.45, vc + 0.45, zr - 0.05, zr + 0.25, DARK, "xXyYZ")
# roof drains / scuppers on the low E side (the roof falls W -> E): small dark boxes on the E rim
for vc in (130.0, 148.0, 166.0):
    gbox(rf_d, U_E - 0.05, U_E + OFF + 0.12, vc - 0.15, vc + 0.15, Z_ROOF - 0.30, Z_ROOF - 0.10, DARK, "xXyYzZ")
# two light conduit runs on sleepers (top-down / E oblique, review 8): unit S end -> S coping along u -329.5, and an
# E-W run at v 145 from that conduit (u -329.3 clears the hatch at u -330) to the E edge
for u0, u1, v0, v1 in ((-329.375, -329.225, V_S + 0.45, 150.6), (-329.225, U_E - 0.10, 144.925, 145.075)):
    gbox(rf_d, u0, u1, v0, v1, Z_ROOF + 0.10, Z_ROOF + 0.25, METAL, "xXyYZ")
    L = max(u1 - u0, v1 - v0)
    for k in range(int(L / 3.0) + 1):
        t = 0.3 + (L - 0.6) * k / max(1, int(L / 3.0))
        if u1 - u0 > v1 - v0:
            gbox(rf_d, u0 + t - 0.08, u0 + t + 0.08, v0 - 0.10, v1 + 0.10, Z_ROOF - 0.02, Z_ROOF + 0.10, DARK, "xXyYZ")
        else:
            gbox(rf_d, u0 - 0.10, u1 + 0.10, v0 + t - 0.08, v0 + t + 0.08, Z_ROOF - 0.02, Z_ROOF + 0.10, DARK, "xXyYZ")
rf.obj("F_Roof", "ROOFS")
rf_d.obj("F_Roof_detail", "TRIM_DETAIL", collide=False)

# ---- signs (review defect 2; Street View Nov 2024 pano tY6oKs02jD4d7P-8bgMm5A). Plain box panels; the runtime draws
# the wording (style in data/signs.json at the integrate step: SIGN_1 blue raised letters on the wall colour, SIGN_2
# white on red, SIGN_3 blue numerals). Letters are never modelled.
sb = MB()
_s1 = WN.sc(-332.75)
WN.box(sb, _s1 - 1.25, _s1 + 1.25, OFF, OFF + 0.02, 11.40, 13.20, PAINT)
sign = sb.obj("SIGN_1", "SIGNS", collide=False)
sign["text"] = "UNIVERSITY\nTECHNOLOGY\nDEVELOPMENT\nCENTER"
sb = MB()
_s2 = WN.sc(-326.0)                                   # red CMU banner, flush on the wall W of the NE corner
WN.box(sb, _s2 - 0.55, _s2 + 0.55, OFF, OFF + 0.04, 12.70, 14.50, PAINT)
sign = sb.obj("SIGN_2", "SIGNS", collide=False)
sign["text"] = "Carnegie Mellon\nUTDC\n^^University Technology Development Center\n^^4516"
sb = MB()
_s3 = WN.sc(-329.85)                                  # blue house numerals beside the portal's E jamb
WN.box(sb, _s3 - 0.35, _s3 + 0.35, OFF, OFF + 0.02, 10.15, 10.45, PAINT)
sign = sb.obj("SIGN_3", "SIGNS", collide=False)
sign["text"] = "4516"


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
print("GRADES S", round(gs, 2), "portal floor", round(PZF, 2), "N keyhole", round(WN.ground(_sk), 2))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
