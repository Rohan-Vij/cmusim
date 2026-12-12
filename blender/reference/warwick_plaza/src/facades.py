# Warwick Plaza (5048 Fifth Ave, OSM way/166507535, cmu:false): facades and roofs (PASS 2).
# Re-runnable (after massing.py, which it edits in place, see below):
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/warwick_plaza.blend \
#       --python blender/reference/warwick_plaza/src/facades.py
#
# What it does to WARWICK_PLAZA_MASSING (massing.py's outline is the ROOF EAVE; the walls sit behind it):
#   M_Main is replaced by M_Upper (floors 2-4, z 19.58-27.29, walls set back OH_F = 0.50 m on Fifth Ave and
#   OH_S = 0.35 m elsewhere, with the end-wall balcony recesses) and M_Base (ground storey, z ground-1 .. 19.58, the
#   Fifth Ave front recessed behind the canopy between the two brick end bays, deeper at the drive-under at the kink).
#   M_Canopy is rebuilt to its lidar extent (W bar u_A 427 .. kink .. E bar u_B 547.6, front edge 1.1 m beyond the
#   eave) and M_CanopyHood is added (the lower porte-cochere hood at the kink, top 18.95, 2.45 m out).
#   M_Eave, the overrun, the penthouse and the units are kept as built by massing.py.
# Every other child collection of WARWICK_PLAZA is rebuilt.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026, Fifth Ave: panos at about world (465, 288) headings 190 / 200, (455, 288) heading 165
#     (the whole front in one view), (475, 289) heading 160, (495, 291) heading 225 and (510, 280) heading 235.
#     Each bar: a solid brick end bay (~5 m) at its outer end and FOUR window stacks toward the kink (stack ~2.2 m,
#     brick piers ~1.9 m, ~1.6 m of brick at the kink). A stack = three windows (one per floor, light frames, a
#     centre mullion, a transom) with sea-green mottled spandrel panels between them, framed by light metal jambs,
#     from the canopy to the eave. Thin white eave slab overhanging the brick.
#     Ground storey: recessed under a long thin canopy (dark soffit) that runs between the two end bays; at the kink
#     the canopy steps down and out (a hood with a yellow clearance sign) over the drive-under, a car parked under it.
#     On the W bar, under the canopy: a brick wall with "WARWICK PLAZA" metal letters near its E end, a panel of
#     projecting header bricks (cross pattern) near its W end, and the dark glazed lobby door right beside the W end
#     bay (which is brick down to the ground). The E bar repeats it: brick wall with a header-pattern panel and a
#     door beside the E end bay.
#     Ends: long stacked balconies on floors 2-4 (white slab edges, dark green glass rails, sliding doors behind),
#     slabs ~0.7 m beyond the eave (lidar: returns at u_B 553.3-554.0 along the whole E end at z ~19.5 / 22.2 / 24.9
#     and at u_A 420.5-421.0 along the W end), a brick pier at the NE corner; a roll-up garage door under the E
#     balconies on the EXIT drive. The rear (S) and the wing are hidden by the hillside woods: window stacks assumed.
#   Floors (lidar balcony slabs + window rows): FFL 19.6 / 22.25 / 24.9, eave soffit 27.29.
import json
import math

import bmesh
import bpy
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "warwick_plaza", "WARWICK_PLAZA"
HERE = ROOT + f"/blender/reference/{SLUG}/"
MCOLL = TOP + "_MASSING"

# ------------------------------------------------------------------ grids and the eave ring (as massing.py)
TH_A, TH_B = -6.0, 17.3


def G(th, u, v):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (u * c - v * s, u * s + v * c)


def UV(th, x, y):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (x * c + y * s, -x * s + y * c)


def u_line(th, u):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (u * c, u * s), (-s, c)


def v_line(th, v):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (-v * s, v * c), (c, s)


def two_pt(p, q):
    return p, (q[0] - p[0], q[1] - p[1])


def X(l1, l2):
    (p, r), (q, s) = l1, l2
    den = r[0] * s[1] - r[1] * s[0]
    t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
    return (p[0] + t * r[0], p[1] + t * r[1])


V_N1, U_W, V_S1 = 315.79, 421.75, 296.72          # grid A: W bar N face, W end, S face
V_N2, U_E, V_S2 = 114.71, 553.25, 95.60           # grid B: E bar N face, E end, S face
L_N1, L_W, L_S1 = v_line(TH_A, V_N1), u_line(TH_A, U_W), v_line(TH_A, V_S1)
L_N2, L_E, L_S2 = v_line(TH_B, V_N2), u_line(TH_B, U_E), v_line(TH_B, V_S2)
X_WN, Y_WSTEP, X_WS = 466.85, 242.35, 465.35
L_WS = two_pt((466.5, 234.33), (480.0, 235.55))
X_WE, Y_ESTEP = 487.5, 244.15
L_WE2 = two_pt((485.05, 244.15), (484.55, 251.05))
RING = [
    X(L_N1, L_W), X(L_W, L_S1), X(L_S1, ((X_WN, 0), (0, 1))), (X_WN, Y_WSTEP), (X_WS, Y_WSTEP),
    X(((X_WS, 0), (0, 1)), L_WS), X(((X_WE, 0), (0, 1)), L_WS), (X_WE, Y_ESTEP), (485.05, Y_ESTEP),
    X(L_WE2, L_S2), X(L_S2, L_E), X(L_E, L_N2), X(L_N2, L_N1),
]

# ------------------------------------------------------------------ numbers
OH_F, OH_S = 0.50, 0.35              # eave overhang beyond the brick: Fifth Ave fronts / everywhere else
Z_ROOF, Z_EAVE_B = 27.74, 27.29
Z_UP0 = 19.58                        # floor-2 slab / canopy top: the upper volume starts here
FFL = (19.60, 22.25, 24.90)          # floors 2-4 (lidar balcony slabs)
WIN = ((20.05, 21.70), (22.70, 24.35), (25.35, 27.00))   # window sill / head per floor
STACK_W, PIER_W = 2.30, 1.85         # window stack and brick pier widths (Street View, frontal pano at x 465)
KINK_GAP = 0.95                      # brick between the kink and the first stack on each bar
BAY_W_W, BAY_W_E = 5.25, 5.65        # end bays, from the eave corner (canopy ends, lidar)
REC, REC_K = 2.60, 4.00              # ground-storey front set back from the eave: lobby walls / drive-under at the kink
UA_K, UB_K = 437.5, 538.0            # drive-under recess limits (grid A / grid B)
CAN_TOP, CAN_T, CAN_OUT = 19.58, 0.30, 1.10
HOOD_UA, HOOD_UB, HOOD_TOP, HOOD_T, HOOD_OUT = 440.0, 534.5, 18.95, 0.40, 2.45
BAL_IN, BAL_OUT = 1.40, 0.70         # balcony recess (from the eave) and slab projection beyond the eave
BW0, BW1 = V_S1 + 1.10, V_N1 - 1.00  # W end balcony span (grid A v)
BE0, BE1 = V_S2 + 1.00, V_N2 - 2.80  # E end balcony span (grid B v); brick pier at the NE corner

BRICK, MEMB, TRIM, CONC, METAL = "MAT_BuffBrick", "MAT_RoofMembraneDark", "MAT_TrimWhite", "MAT_Concrete", "MAT_MetalPanel"
GLASS, SPAND, RAIL = "MAT_GlassDark", "MAT_SpandrelGlassSeaGreen", "MAT_GlassRailTeal"

ref = json.load(open(HERE + "ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


# ------------------------------------------------------------------ materials (8 in all, with the massing's 5)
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


assert all(n in bpy.data.materials for n in (BRICK, MEMB, TRIM, CONC, METAL))     # from massing.py
mat(GLASS, (0.10, 0.12, 0.13), 0.08, 0.3, cull=False)      # dark window / lobby glass
mat(SPAND, (0.36, 0.47, 0.43), 0.35, 0.05)                 # sea-green / grey-green mottled spandrel panels
mat(RAIL, (0.16, 0.33, 0.32), 0.15, 0.1, cull=False)       # dark green glass balcony rails

top = bpy.data.collections[TOP]
mcoll = bpy.data.collections[MCOLL]

# ------------------------------------------------------------------ clean the previous facade pass
for c in list(top.children):
    if c.name != MCOLL:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(mcoll.objects):
    if o.name in ("M_Main", "M_Upper", "M_Base", "M_Canopy", "M_CanopyHood"):
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def poly(s, P, m, N=None, C=None):
        nrm = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            nrm += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if nrm.length < 1e-10:
            return
        if N is not None and nrm.dot(N) < 0:
            P = P[::-1]
        elif C is not None:
            ctr = sum(P, Vector((0, 0, 0))) / len(P)
            if nrm.dot(ctr - C) < 0:
                P = P[::-1]
        i = len(s.v)
        s.v += list(P)
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def hexa(s, c8, m, sides="FBTDLR"):
        C = sum(c8, Vector((0, 0, 0))) / 8
        F = {"D": (0, 1, 2, 3), "T": (4, 5, 6, 7), "B": (0, 1, 5, 4), "R": (1, 2, 6, 5), "F": (2, 3, 7, 6),
             "L": (3, 0, 4, 7)}
        for k, idx in F.items():
            if k in sides:
                s.poly([c8[i] for i in idx], m, C=C)

    def cyl(s, x, y, r, z0, z1, m, n=10, caps=True):
        ring0 = [Vector((x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z0)) for i in range(n)]
        ring1 = [p + Vector((0, 0, z1 - z0)) for p in ring0]
        C = Vector((x, y, (z0 + z1) / 2))
        for i in range(n):
            j = (i + 1) % n
            s.poly([ring0[i], ring0[j], ring1[j], ring1[i]], m, C=C)
        if caps:
            s.poly(ring1, m, N=Vector((0, 0, 1)))
            s.poly(ring0, m, N=Vector((0, 0, -1)))

    def rbox(s, x0, x1, y0, y1, z0, z1, m, sides="FBTDLR"):
        q = [Vector((x0, y0, 0)), Vector((x1, y0, 0)), Vector((x1, y1, 0)), Vector((x0, y1, 0))]
        s.hexa([p + Vector((0, 0, z0)) for p in q] + [p + Vector((0, 0, z1)) for p in q], m, sides)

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


def put(mb, name, cname, collide=True, props=None):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    (mcoll if cname == "MASSING" else coll(cname)).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


class Wall:
    """Wall frame on the world segment a -> b; outward = right of a -> b (a CCW ring's outside)."""

    def __init__(s, a, b):
        s.a = Vector((a[0], a[1], 0))
        d = Vector((b[0] - a[0], b[1] - a[1], 0))
        s.L = d.length
        s.d = d / s.L
        s.n = Vector((s.d.y, -s.d.x, 0))

    def P(s, sv, w, z):
        p = s.a + s.d * sv + s.n * w
        return Vector((p.x, p.y, z))

    def s_of(s, pt):
        return (Vector((pt[0], pt[1], 0)) - s.a).dot(s.d)

    def g(s, sv, w=1.0):
        p = s.P(sv, w, 0)
        return gz(p.x, p.y)

    def gmin(s, s0=0.0, s1=None, w=1.0):
        s1 = s.L if s1 is None else s1
        n = max(2, int((s1 - s0) / 0.8) + 2)
        return min(s.g(s0 + (s1 - s0) * k / (n - 1), w) for k in range(n))

    def gmax(s, s0=0.0, s1=None, ws=(0.3, 0.5, 1.0)):
        s1 = s.L if s1 is None else s1
        n = max(2, int((s1 - s0) / 0.4) + 2)
        return max(s.g(s0 + (s1 - s0) * k / (n - 1), w) for k in range(n) for w in ws)

    def quad(s, mb, s0, s1, z0, z1, w, m):
        if s1 - s0 > 1e-4 and z1 - z0 > 1e-4:
            mb.poly([s.P(s0, w, z0), s.P(s1, w, z0), s.P(s1, w, z1), s.P(s0, w, z1)], m, N=s.n)

    def box(s, mb, s0, s1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if s1 - s0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        c = [s.P(s0, w0, z0), s.P(s1, w0, z0), s.P(s1, w1, z0), s.P(s0, w1, z0),
             s.P(s0, w0, z1), s.P(s1, w0, z1), s.P(s1, w1, z1), s.P(s0, w1, z1)]
        mb.hexa(c, m, sides)


# ------------------------------------------------------------------ prisms (massing replacement)
def prism(mb, ring, z0, z1, wall, topm, bottom):
    n = len(ring)
    area = sum(ring[i][0] * ring[(i + 1) % n][1] - ring[(i + 1) % n][0] * ring[i][1] for i in range(n))
    if area < 0:
        ring = ring[::-1]
    lo = [Vector((x, y, z0)) for x, y in ring]
    hi = [Vector((x, y, z1)) for x, y in ring]
    mb.poly(hi, topm, N=Vector((0, 0, 1)))
    mb.poly(lo, bottom, N=Vector((0, 0, -1)))
    for i in range(n):
        j = (i + 1) % n
        a, b = Vector(ring[i]), Vector(ring[j])
        nrm = Vector((b.y - a.y, a.x - b.x, 0))     # right of a->b = outside for CCW
        mb.poly([lo[i], lo[j], hi[j], hi[i]], wall, N=nrm)


def put_prism(mb, name):
    """like put() into MASSING, but caps are ear-clipped (concave rings), as massing.py does"""
    ob = put(mb, name, "MASSING")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method="BEAUTY",
                          ngon_method="EAR_CLIP")
    bm.to_mesh(ob.data)
    bm.free()
    zs = [v.co.z for v in ob.data.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    return ob


def offset_ring(ring, ds):
    """inward offset of a CCW ring, distance ds[i] for edge i (ring[i] -> ring[i+1])"""
    n = len(ring)
    lines = []
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L
        lines.append(((p[0] + nx * ds[i], p[1] + ny * ds[i]), (dx, dy)))
    return [X(lines[i - 1], lines[i]) for i in range(n)]


DS = [OH_S] * 13
DS[11] = DS[12] = OH_F
OFF = offset_ring(RING, DS)                  # the brick wall line (no balcony recesses)
A = lambda u, v: G(TH_A, u, v)
B = lambda u, v: G(TH_B, u, v)
uW1, uWn = U_W + OH_S, U_W + BAL_IN
uE1, uEn = U_E - OH_S, U_E - BAL_IN
NOTCH_W = [A(uW1, BW1), A(uWn, BW1), A(uWn, BW0), A(uW1, BW0)]
NOTCH_E = [B(uE1, BE0), B(uEn, BE0), B(uEn, BE1), B(uE1, BE1)]
UPPER = [OFF[0]] + NOTCH_W + OFF[1:11] + NOTCH_E + OFF[11:]
vA_f, vB_f = V_N1 - OH_F, V_N2 - OH_F
UA_BAY, UB_BAY = U_W + BAY_W_W, U_E - BAY_W_E
KINK_DEEP = X(v_line(TH_A, V_N1 - REC_K), v_line(TH_B, V_N2 - REC_K))
FRONT_BASE = [B(UB_BAY, vB_f), B(UB_BAY, V_N2 - REC), B(UB_K, V_N2 - REC), B(UB_K, V_N2 - REC_K), KINK_DEEP,
              A(UA_K, V_N1 - REC_K), A(UA_K, V_N1 - REC), A(UA_BAY, V_N1 - REC), A(UA_BAY, vA_f)]
BASE = OFF[0:12] + FRONT_BASE                # OFF[11] = NE corner; the kink vertex OFF[12] is replaced
z_ground = 12.86                             # massing.py: lowest DEM within 1.5 m of the outline (13.86) - 1 m

mb = MB()
prism(mb, UPPER, Z_UP0, Z_EAVE_B, BRICK, MEMB, CONC)
put_prism(mb, "M_Upper")
mb = MB()
prism(mb, BASE, z_ground, Z_UP0, BRICK, CONC, BRICK)
put_prism(mb, "M_Base")

# canopy (lidar: top 19.52-19.58 from u_A 427 to the kink and from the kink to u_B 547.6, front edge 1.0-1.2 m out)
c_in_A, c_in_B = v_line(TH_A, V_N1 - REC_K), v_line(TH_B, V_N2 - REC_K)
c_out_A, c_out_B = v_line(TH_A, V_N1 + CAN_OUT), v_line(TH_B, V_N2 + CAN_OUT)
can = [X(c_in_A, u_line(TH_A, UA_BAY)), X(c_in_A, c_in_B), X(c_in_B, u_line(TH_B, UB_BAY)),
       X(c_out_B, u_line(TH_B, UB_BAY)), X(c_out_A, c_out_B), X(c_out_A, u_line(TH_A, UA_BAY))]
mb = MB()
prism(mb, can, CAN_TOP - CAN_T, CAN_TOP, CONC, CONC, CONC)
put_prism(mb, "M_Canopy")
# porte-cochere hood at the kink (lidar: top 18.86-18.93, 2.0-2.5 m beyond the eave at u_A 440-444 / u_B 529-534)
h_in_A, h_in_B = v_line(TH_A, V_N1 - REC_K), v_line(TH_B, V_N2 - REC_K)
h_out_A, h_out_B = v_line(TH_A, V_N1 + HOOD_OUT), v_line(TH_B, V_N2 + HOOD_OUT)
hood = [X(h_in_A, u_line(TH_A, HOOD_UA)), X(h_in_A, h_in_B), X(h_in_B, u_line(TH_B, HOOD_UB)),
        X(h_out_B, u_line(TH_B, HOOD_UB)), X(h_out_A, h_out_B), X(h_out_A, u_line(TH_A, HOOD_UA))]
mb = MB()
prism(mb, hood, HOOD_TOP - HOOD_T, HOOD_TOP, CONC, CONC, CONC)
# riser between the hood top and the canopy soffit, flush under the canopy's front edge
r_in_A, r_in_B = v_line(TH_A, V_N1 + CAN_OUT - 0.12), v_line(TH_B, V_N2 + CAN_OUT - 0.12)
riser = [X(r_in_A, u_line(TH_A, HOOD_UA)), X(r_in_A, r_in_B), X(r_in_B, u_line(TH_B, HOOD_UB)),
         X(c_out_B, u_line(TH_B, HOOD_UB)), X(c_out_A, c_out_B), X(c_out_A, u_line(TH_A, HOOD_UA))]
prism(mb, riser, HOOD_TOP - 0.01, CAN_TOP - CAN_T + 0.01, CONC, CONC, CONC)
put_prism(mb, "M_CanopyHood")


# ================================================================== window stacks
STATS = {"dropped": 0}


def stack(wall, mb, det, s0, w=STACK_W, z_bot=Z_UP0):
    """one stack proud of the brick: green spandrels, three windows, light jambs, sills, mullions, transoms"""
    s1 = s0 + w
    # review fix 3: where the hillside rises into floor 2 (the wing's S face), drop the floor-2 window (with its sill,
    # mullion, transom and head) and start the spandrel on a brick plinth clear of the grade
    gmx = wall.gmax(s0 - 0.1, s1 + 0.1)
    wins = [wz for wz in WIN if wz[0] > gmx + 0.30]
    z_sp = max(z_bot, gmx + 0.35)
    edges = [z_sp] + [z for win in wins for z in win] + [Z_EAVE_B]
    for i in range(0, len(edges), 2):
        wall.quad(mb, s0, s1, edges[i], edges[i + 1], 0.04, SPAND)
    STATS["dropped"] += len(WIN) - len(wins)
    z_bot = z_sp
    for zb, zt in wins:
        wall.quad(mb, s0, s1, zb, zt, 0.025, GLASS)
        sm = (s0 + s1) / 2
        wall.box(det, sm - 0.03, sm + 0.03, 0.02, 0.07, zb, zt, METAL, sides="FLR")            # centre mullion
        wall.box(det, s0, s1, 0.02, 0.07, zt - 0.47, zt - 0.42, METAL, sides="FTD")            # transom
        wall.box(det, s0, s1, 0.0, 0.10, zb - 0.06, zb, TRIM, sides="FTD")                     # sill
        wall.box(det, s0, s1, 0.02, 0.06, zt, zt + 0.04, METAL, sides="FD")                    # head
    for a, b in ((s0 - 0.09, s0), (s1, s1 + 0.09)):
        wall.box(det, a, b, 0.0, 0.16, z_bot, Z_EAVE_B, METAL, sides="FLR")                    # jambs


def stacks_even(wall, mb, det, s0, s1, end=1.5):
    L = s1 - s0
    n = int((L - 2 * end + PIER_W) // (STACK_W + PIER_W))
    if n < 1:
        return 0
    tot = n * STACK_W + (n - 1) * PIER_W
    a = s0 + (L - tot) / 2
    for k in range(n):
        stack(wall, mb, det, a + k * (STACK_W + PIER_W))
    return n


# ---- Fifth Ave front: each bar = end bay + four stacks toward the kink
fn, fdet = MB(), MB()
W_N1 = Wall(OFF[12], OFF[0])           # W bar front, s = 0 at the kink, runs west
W_N2 = Wall(OFF[11], OFF[12])          # E bar front, s = 0 at the NE corner, runs west
for k in range(4):
    stack(W_N1, fn, fdet, KINK_GAP + k * (STACK_W + PIER_W))
    stack(W_N2, fn, fdet, W_N2.L - KINK_GAP - STACK_W - k * (STACK_W + PIER_W))
bay_w = W_N1.L - KINK_GAP - 4 * STACK_W - 3 * PIER_W     # solid end bays that result (Street View: ~5.5 m)
bay_e = W_N2.L - KINK_GAP - 4 * STACK_W - 3 * PIER_W

# ---- ground storey under the canopy
gw = Wall(A(UA_K, V_N1 - REC), A(UA_BAY, V_N1 - REC))     # W bar lobby wall, s = 0 at the drive-under end
# review fix 1: a narrow dark single-leaf doorway (~1.2 x 2.3 m) right beside the W end bay, not a storefront
sd0, sd1 = gw.L - 1.35, gw.L - 0.15
# review fix 10: sill = the highest DEM across the door width just outside the door plane
g_d = max(gw.g(sd0 + (sd1 - sd0) * k / 4, 0.3) for k in range(5))
gw.box(fn, sd0 - 0.08, sd1 + 0.08, 0.0, 0.10, g_d - 0.2, g_d + 2.40, METAL, sides="FLRT")      # door frame (collides)
gw.quad(fn, sd0, sd1, g_d, g_d + 2.30, 0.11, GLASS)
gw.box(fdet, sd1 - 0.20, sd1 - 0.17, 0.11, 0.20, g_d + 0.85, g_d + 1.25, METAL)               # pull
gw.box(fn, sd0 - 0.15, sd1 + 0.05, 0.0, 0.6, g_d - 0.25, g_d + 0.02, CONC, sides="FTLR")      # door landing
# "WARWICK PLAZA" metal letters near the E end of the wall; header-brick cross pattern near the doors
sg = MB()
gw.box(sg, 0.55, 3.25, 0.0, 0.03, 17.85, 18.46, BRICK, sides="FTDLR")
put(sg, "SIGN_1", "FACADE_N", collide=False, props={"text": "WARWICK PLAZA\n^5048"})


def header_cross(wall, mb, sc, zc):
    """one large cross of projecting header bricks (review fix 6: ~3.5 x 1.7 m): a dashed horizontal run of +/-1.7 m
    at zc, crossed by two vertical runs at +/-0.4 m from 17.0 to 18.4"""
    for dx in (-0.4, 0.4):
        for k in range(9):
            zk = 17.06 + k * 0.17
            wall.box(mb, sc + dx - 0.05, sc + dx + 0.05, 0.0, 0.05, zk - 0.04, zk + 0.04, BRICK, sides="FTDLR")
    for k in range(-7, 8):
        if k in (-2, 2):
            continue
        wall.box(mb, sc + k * 0.22 - 0.09, sc + k * 0.22 + 0.09, 0.0, 0.05, zc - 0.04, zc + 0.04, BRICK, sides="FTDLR")


header_cross(gw, fn, (3.25 + sd0) / 2, 18.2)      # between the letters and the lobby door

ge = Wall(B(UB_BAY, V_N2 - REC), B(UB_K, V_N2 - REC))      # E bar ground wall, s = 0 at the E end bay
e0_, e1_ = 0.15, 1.25
g_e = max(ge.g(e0_ + (e1_ - e0_) * k / 4, 0.3) for k in range(5))
ge.box(fn, e0_ - 0.08, e1_ + 0.08, 0.0, 0.10, g_e - 0.2, g_e + 2.45, METAL, sides="FLRT")
ge.quad(fn, e0_, e1_, g_e, g_e + 2.35, 0.11, GLASS)
ge.box(fdet, e0_ + 0.85, e0_ + 0.88, 0.11, 0.20, g_e + 0.85, g_e + 1.25, METAL)
ge.box(fn, e0_ - 0.15, e1_ + 0.2, 0.0, 1.0, g_e - 0.25, g_e + 0.02, CONC, sides="FTLR")
header_cross(ge, fn, 4.1, 18.2)

# review fix 2: the walls under the canopy are screen walls that stop ~0.7 m under the soffit, a dark recessed band
# above them (dark glass quad on the M_Base faces, so the shadow proxy and the collider do not change) and a coping
Z_SOF = CAN_TOP - CAN_T
BAND0 = 18.58
dk = [Wall(B(UB_K, V_N2 - REC), B(UB_K, V_N2 - REC_K)), Wall(B(UB_K, V_N2 - REC_K), KINK_DEEP),
      Wall(KINK_DEEP, A(UA_K, V_N1 - REC_K)), Wall(A(UA_K, V_N1 - REC_K), A(UA_K, V_N1 - REC))]   # drive-under faces
for wl in [gw, ge] + dk:
    wl.quad(fn, 0.0, wl.L, BAND0, Z_SOF - 0.02, 0.02, GLASS)
    wl.box(fn, 0.0, wl.L, 0.0, 0.06, BAND0 - 0.06, BAND0, CONC, sides="FT")
# review fix 5: the back of the drive-under is grey-green panels (not brick) with a red column (concrete here)
for wl in dk[1:3]:
    kerb = wl.gmax() + 0.35                                                     # concrete kerb, panels above it
    wl.box(fn, 0.0, wl.L, 0.0, 0.03, wl.gmin(w=0.5) - 0.3, kerb, CONC, sides="FT")
    wl.quad(fn, 0.0, wl.L, kerb, BAND0 - 0.06, 0.02, SPAND)
    for k in range(1, int(wl.L / 1.2)):                                         # panel joints
        sx = wl.L * k / int(wl.L / 1.2)
        wl.box(fdet, sx - 0.015, sx + 0.015, 0.02, 0.04, kerb, BAND0 - 0.06, METAL, sides="FLR")
col_w = dk[1]
cs = col_w.s_of((476.8, 264.8))
print("COLUMN s", round(cs, 2), "of", round(col_w.L, 2))
col_w.box(fn, cs - 0.15, cs + 0.15, 0.02, 0.32, col_w.g(cs, 0.5) - 0.3, HOOD_TOP - HOOD_T, CONC, sides="FLR")
# review fix 4: the lowered soffit reads ~10 m wide: drop it under the main canopy (not beyond its front edge) out to
# u_A 438 and u_B 537 on either side of the hood (detail only; the hood nose stays as the lidar sees it)
for th, u0, u1, vin, vout in ((TH_A, 438.0, HOOD_UA, V_N1 - REC_K, V_N1 + CAN_OUT - 0.12),
                              (TH_B, HOOD_UB, 537.0, V_N2 - REC_K, V_N2 + CAN_OUT - 0.12)):
    ring_ = [G(th, u0, vin), G(th, u1, vin), G(th, u1, vout), G(th, u0, vout)]
    prism(fn, ring_, HOOD_TOP - HOOD_T, Z_SOF + 0.005, CONC, CONC, CONC)
# canopy fascia lip (white edge on the dark slab) along the front
lip_a = X(c_out_A, u_line(TH_A, UA_BAY))
lip_k = X(c_out_A, c_out_B)
lip_b = X(c_out_B, u_line(TH_B, UB_BAY))
for p, q in ((lip_k, lip_a), (lip_b, lip_k)):
    wl = Wall(p, q)
    wl.box(fdet, 0.0, wl.L, 0.0, 0.03, CAN_TOP - CAN_T, CAN_TOP + 0.02, TRIM, sides="FT")
put(fn, "N_Front", "FACADE_N")
put(fdet, "N_FrontDetail", "MULLION_DETAIL", collide=False)

# ================================================================== the ends: balconies, garage door
def end_balconies(endwall, back, s_n0, s_n1, mbw, rails, name, cname):
    """endwall: Wall on the brick line (OH_S); back: Wall on the recess back; balcony span s_n0..s_n1 on endwall"""
    w_back = -(BAL_IN - OH_S)
    w_edge = OH_S + BAL_OUT
    for f in FFL:
        endwall.box(mbw, s_n0, s_n1, w_back, w_edge, f - 0.22, f, TRIM)                          # slab
        endwall.quad(rails, s_n0 + 0.05, s_n1 - 0.05, f, f + 1.0, w_edge - 0.06, RAIL)             # glass rail
        endwall.box(rails, s_n0, s_n1, w_edge - 0.10, w_edge - 0.02, f + 1.0, f + 1.06, METAL)     # top rail
        for sx in (s_n0 + 0.05, s_n1 - 0.05):                     # side returns: solid white upstands (review fix 7)
            endwall.box(rails, sx - 0.03, sx + 0.03, 0.0, w_edge - 0.02, f, f + 1.06, TRIM)
        n_post = max(2, int((s_n1 - s_n0) / 2.0) + 1)
        for k in range(n_post):
            sx = s_n0 + 0.05 + (s_n1 - s_n0 - 0.10) * k / (n_post - 1)
            endwall.box(rails, sx - 0.025, sx + 0.025, w_edge - 0.09, w_edge - 0.03, f, f + 1.0, METAL, sides="FLR")
    # sliding doors on the recess back wall
    L = back.L
    n = max(1, int((L - 0.5) // 3.9))
    gwid = 3.0
    gap = (L - n * gwid) / (n + 1)
    for f in FFL:
        for k in range(n):
            a = gap + k * (gwid + gap)
            back.quad(mbw, a, a + gwid, f + 0.02, f + 2.15, 0.03, GLASS)
            back.box(rails, a - 0.05, a + gwid + 0.05, 0.0, 0.07, f + 2.15, f + 2.22, TRIM, sides="FTD")
            for sx in (a, a + gwid / 2, a + gwid):
                back.box(rails, sx - 0.03, sx + 0.03, 0.02, 0.08, f + 0.02, f + 2.15, METAL, sides="FLR")


# W end
ew, ewr = MB(), MB()
W_W = Wall(OFF[0], OFF[1])                     # brick line, s = 0 at the NW corner, runs south
BK_W = Wall(NOTCH_W[1], NOTCH_W[2])
end_balconies(W_W, BK_W, W_W.s_of(NOTCH_W[0]), W_W.s_of(NOTCH_W[3]), ew, ewr, "W", "FACADE_W")
put(ew, "W_End", "FACADE_W")
put(ewr, "W_EndRails", "RAIL_DETAIL", collide=False)
# E end + garage door under the balconies (EXIT drive)
ee, eer = MB(), MB()
W_E = Wall(OFF[10], OFF[11])                   # brick line, s = 0 at the SE corner, runs north
BK_E = Wall(NOTCH_E[1], NOTCH_E[2])
end_balconies(W_E, BK_E, W_E.s_of(NOTCH_E[0]), W_E.s_of(NOTCH_E[3]), ee, eer, "E", "FACADE_E")
gs0, gs1 = W_E.s_of(B(uE1, 101.5)), W_E.s_of(B(uE1, 105.0))
g_g = W_E.gmin(gs0, gs1, w=1.5)
W_E.box(ee, gs0 - 0.12, gs1 + 0.12, 0.0, 0.08, g_g - 0.2, g_g + 2.55, METAL, sides="FLRT")        # frame
W_E.box(ee, gs0, gs1, 0.0, 0.10, g_g, g_g + 2.45, MEMB, sides="F")                                  # door (charcoal)
for k in range(1, 8):
    W_E.box(eer, gs0, gs1, 0.10, 0.13, g_g + k * 0.31 - 0.02, g_g + k * 0.31, MEMB, sides="FTD")   # slats
put(ee, "E_End", "FACADE_E")
put(eer, "E_EndRails", "RAIL_DETAIL", collide=False)

# ================================================================== rear (S) faces and the wing (unseen: assumed stacks)
rs, rdet = MB(), MB()
n_rear = 0
for i in (1, 4, 5, 6, 9):
    wl = Wall(OFF[i], OFF[(i + 1) % len(OFF)])
    n_rear += stacks_even(wl, rs, rdet, 0.0, wl.L)
put(rs, "S_Rear", "FACADE_S")
put(rdet, "S_RearDetail", "MULLION_DETAIL", collide=False)

# ================================================================== roofs
rf, rfd = MB(), MB()
for i in range(len(RING)):                                                       # white coping on the eave edge
    wl = Wall(RING[i], RING[(i + 1) % len(RING)])
    wl.box(rf, -0.02, wl.L + 0.02, -0.30, 0.02, Z_ROOF - 0.04, Z_ROOF + 0.06, TRIM, sides="FTB")
for x0, x1, y0, y1 in ((479.0, 484.6, 252.8, 263.4), (463.0, 467.5, 254.6, 263.0)):  # white membrane outlines
    for a, b, c, d in ((x0, x1, y0, y0 + 0.15), (x0, x1, y1 - 0.15, y1), (x0, x0 + 0.15, y0, y1), (x1 - 0.15, x1, y0, y1)):
        rfd.rbox(a, b, c, d, Z_ROOF, Z_ROOF + 0.015, TRIM, sides="T")
for x, y, zt in ((482.3, 259.4, 28.90), (482.3, 261.3, 28.90), (465.2, 257.2, 28.85), (465.2, 260.3, 28.85),
                 (480.35, 256.0, 29.05)):                                       # condenser fan grilles
    rfd.cyl(x, y, 0.42 if x > 481 or x < 470 else 0.32, zt, zt + 0.03, MEMB, n=12)
for x, y in ((458.45, 262.45), (461.55, 257.45), (470.5, 254.5), (489.5, 266.45), (472.45, 247.5), (495.5, 258.45)):
    rfd.cyl(x, y, 0.08, Z_ROOF, Z_ROOF + 0.55, METAL, n=8)                      # vent stacks (off the 1 m cell centres)
rfd.cyl(477.45, 251.45, 0.05, 32.64, 34.40, METAL, n=8)                           # mast on the overrun
rf.rbox(477.2, 478.3, 260.2, 260.26, Z_ROOF, Z_ROOF + 2.05, METAL, sides="FBTLR")   # penthouse roof door (N face)
put(rf, "Roof_Coping", "ROOFS")
put(rfd, "Roof_Details", "ROOF_DETAIL", collide=False)

# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m) on everything
for c in [top] + list(top.children_recursive):
    for ob in c.objects:
        me = ob.data
        if me is None or not hasattr(me, "uv_layers"):
            continue
        uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        for p in me.polygons:
            n = p.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)

tris = sum(len(p.vertices) - 2 for c in top.children_recursive for o in c.objects for p in o.data.polygons)
print("UPPER", [(round(x, 2), round(y, 2)) for x, y in UPPER])
print("BASE", [(round(x, 2), round(y, 2)) for x, y in BASE])
print("Z_GROUND", round(z_ground, 2), "lobby sill", round(g_d, 2), "E door sill", round(g_e, 2), "garage", round(g_g, 2),
      "rear stacks", n_rear, "floor-2 windows dropped", STATS["dropped"], "bays", round(bay_w, 2), round(bay_e, 2), "front L", round(W_N1.L, 2), round(W_N2.L, 2))
print(f"FACADES {sum(len(c.objects) for c in top.children_recursive)} objects, {tris} tris (incl. massing)")
bpy.ops.wm.save_mainfile()
