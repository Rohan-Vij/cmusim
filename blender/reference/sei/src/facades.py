# Software Engineering Institute (4500 Fifth Ave / OSM way/44150733) facades, roofs and signs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/sei.blend \
#       --python blender/reference/sei/src/facades.py
# 1. re-execs massing.py (fresh SEI_MASSING, no verify / save), 2. massing edits (main block inset by the skin depth D
# and split over the Dithridge St drive-through passage; east wing rebuilt with its recessed glazed slots),
# 3. rebuilds every other child collection of SEI, 4. box UVs, 5. lidar check, save.
#
# Imagery (reference only, nothing saved; NOTES.md "Facades"):
#   Street View Fifth Ave Dec 2024 (in front of the exedra, headings 135 / 200; from RAND, heading 215):
#     Fifth Ave face = a light precast base (granite plinth, one row of tall narrow slot windows) under a full-width
#     blue reflective curtain wall. Light metal pilasters project from the glass; every second one runs down into the
#     base and stops above the slot windows. Bays about 3.3 m, two lights each, square-ish lights in rows.
#     NE corner: faceted glass bays with tall projecting blade frames that rise past the roof, over the curved precast
#     exedra wall carved "SOFTWARE ENGINEERING INSTITUTE". East of it the precast entrance tower (east wing) with a
#     deep recessed glazed slot and the glazed doors at the top of the broad steps.
#   Street View S Dithridge St Nov 2024 (NW corner heading 140; frontal views at 246 S Dithridge, pitch 5 and 35;
#     211 S Dithridge heading 45): the W face repeats the Fifth Ave scheme; the chamfer is one 3-light glass bay.
#     Proportions from the frontal views (camera ~8.9 m from the wall): glass bottom ~17.3, slot windows ~12.5-14.6,
#     major pilasters end ~14.9. A segmental-arched DRIVE-THROUGH PASSAGE runs under the SEI's S wing from Dithridge
#     to the service court (the arch is also seen end-on from Utica Way in a Mar 2024 photo sphere). South of it the
#     Dithridge Street Garage wears the same curtain wall with DARK panels, over a precast base with the entrance /
#     exit lanes (louvres above), the CMU pylon sign, and a solid precast SW corner.
#   Street View Winthrop St Nov 2024 (heading 10): the garage S face is blank precast (panel grid) with a row of
#     shallow blind niches and a coping band.
#   Photo sphere Utica Way, Apr 2024: the court faces are curtain wall over the precast base; the plaza E entrance
#     (glazed, precast surround, up steps) sits under an open steel pergola.
# Frame G (massing.py): u east, v north, grid rotated +5.70 deg from world.
import json
import math

import bpy

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "sei", "SEI"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
RING = MS["MAIN_RING"]
ZG = MS["z_ground"]
Z_MAIN, Z_BAND = MS["Z_MAIN"], MS["Z_BAND"]
_d = MS["dem"]

D = 0.35                      # skin depth = main-block inset; pilaster outer faces sit on the lidar wall line
Z_GT = Z_MAIN - 0.10          # glass top (the edge band / coping starts here)
Z_BASE = 17.30                # precast base top = curtain-wall bottom (frontal Street View + lidar wall returns)
Z_PIL_LO = 14.90              # major pilasters run down into the base to here
SLOT_Z = (12.50, 14.60)       # slot windows in the base
SLOT_W = 0.45
ROW_H = 1.79                  # curtain-wall rows (8 between 17.3 and 31.53)
BAY = 3.25
Z_EX = 13.20                  # exedra wall top under the faceted NE corner
# drive-through passage under the S wing (Dithridge St -> service court)
PV0, PV1 = 177.00, 184.00
Z_SPRING, Z_CROWN, Z_PASS = 13.40, 14.80, 14.85
GAR_W, GAR_S, GAR_E = MS["GAR_W"], MS["GAR_S"], MS["GAR_E"]
Z_GAR_TOP = 30.33             # garage screen-wall coping (parapet tops 30.33 / 30.34)


def W(u, v, z):
    x, y = G(u, v)
    return (x, y, z)


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzG(u, v):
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


def coll(name, collide=True):
    c = bpy.data.collections.new(f"{TOP}_{name}")
    top.children.link(c)
    if not collide:
        c["cm_collide"] = 0
    return c


# ------------------------------------------------------------------ materials (shared names / values)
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


PRE, ROOF, METAL = "MAT_Concrete", "MAT_RoofMembrane", "MAT_MetalPanel"   # massing.py values
GLASS = "MAT_GlassReflective"     # blue-silver reflective curtain wall (Street View Dec 2024 / Nov 2024)
GLASSD = "MAT_GlassDark"          # slot windows, entrance glazing (shared value)
SCREEN = "MAT_DarkPanel"          # dark garage screen panels in the curtain-wall grid (shared value)
SILVER = "MAT_MullionSilver"      # pilasters, mullions, blade frames, pergola steel (shared value)
DARK = "MAT_MullionDark"          # door frames, gates, rails (shared value)
GRANITE = "MAT_Granite"           # speckled grey granite plinth
JOINT = "MAT_PrecastJointGrey"    # shadowed joints of the precast panel grid
LOUVRE = "MAT_Louvre"             # garage louvres, penthouse louvres, unit grilles (shared value)
VOID = "MAT_Void"                 # garage lane openings, fan throats (shared value)
PAINT = "MAT_LinePaint"           # parking stall lines on the top deck
SIGNR = "MAT_SignBanner"          # CMU red pylon panel (shared value)
mat(GLASS, (0.27, 0.39, 0.52), 0.05, 0.45, cull=False)
mat(GLASSD, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)
mat(SCREEN, (0.22, 0.23, 0.24), 0.5, 0.3)
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)
mat(GRANITE, (0.47, 0.46, 0.45), 0.6)
mat(JOINT, (0.52, 0.50, 0.47), 0.9)
mat(LOUVRE, (0.30, 0.31, 0.31), 0.6, 0.3)
mat(VOID, (0.035, 0.035, 0.04), 0.9)
mat(PAINT, (0.86, 0.86, 0.82), 0.7)
mat(SIGNR, (0.78, 0.16, 0.17), 0.8)


# ------------------------------------------------------------------ mesh builder (world space, explicit winding)
class MB:
    def __init__(s, name, c, collide=True):
        s.name, s.c, s.collide = name, c, collide
        s.v, s.f, s.fm, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def poly(s, pts, m):
        i = len(s.v)
        s.v += [tuple(p) for p in pts]
        s.f.append(tuple(range(i, i + len(pts))))
        s.fm.append(s._mi(m))

    def hexa(s, P, m, skip=()):
        """8 corners: bottom ring CCW from above (0-3), top ring above it (4-7)."""
        i = len(s.v)
        s.v += [tuple(p) for p in P]
        faces = {"D": (3, 2, 1, 0), "T": (4, 5, 6, 7), "0": (0, 1, 5, 4), "1": (1, 2, 6, 5), "2": (2, 3, 7, 6),
                 "3": (3, 0, 4, 7)}
        mi = s._mi(m)
        for k, f in faces.items():
            if k not in skip:
                s.f.append(tuple(i + j for j in f))
                s.fm.append(mi)

    def prism(s, ring_uv, z0, z1, m, skip_bottom=True):
        """closed vertical prism over a CCW (u, v) ring."""
        n = len(ring_uv)
        i = len(s.v)
        s.v += [W(u, v, z0) for u, v in ring_uv] + [W(u, v, z1) for u, v in ring_uv]
        mi = s._mi(m)
        if not skip_bottom:
            s.f.append(tuple(i + k for k in range(n - 1, -1, -1)))
            s.fm.append(mi)
        s.f.append(tuple(i + n + k for k in range(n)))
        s.fm.append(mi)
        for k in range(n):
            j = (k + 1) % n
            s.f.append((i + k, i + j, i + n + j, i + n + k))
            s.fm.append(mi)

    def build(s):
        if not s.f:
            return None
        me = bpy.data.meshes.new(s.name)
        me.from_pydata(s.v, [], s.f)
        for m in s.mats:
            me.materials.append(bpy.data.materials[m])
        for p, k in zip(me.polygons, s.fm):
            p.material_index = k
        me.update()
        ob = bpy.data.objects.new(s.name, me)
        if not s.collide:
            ob["cm_collide"] = 0
        s.c.objects.link(ob)
        return ob


class Edge:
    """A wall line p0 -> p1 in grid G with the interior on its left. s runs along it (0..L), t outward (+) from the
    line, z up. q0/q1: inset-ring corners for mitred skin ends (main-ring edges only)."""

    def __init__(s, p0, p1, q0=None, q1=None):
        s.p0, s.p1 = p0, p1
        du, dv = p1[0] - p0[0], p1[1] - p0[1]
        s.L = math.hypot(du, dv)
        s.d = (du / s.L, dv / s.L)
        s.e = (s.d[1], -s.d[0])
        s.q0, s.q1 = q0, q1

    def uv(s, sa, t):
        return (s.p0[0] + s.d[0] * sa + s.e[0] * t, s.p0[1] + s.d[1] * sa + s.e[1] * t)

    def P(s, sa, t, z):
        return W(*s.uv(sa, t), z)

    def side(s):
        eu, ev = s.e
        return ("N" if ev > 0 else "S") if abs(ev) > abs(eu) else ("E" if eu > 0 else "W")

    def grade(s, sa, t=1.5):
        return gzG(*s.uv(sa, t))

    def gmin(s, a, b, t=1.0):
        return min(s.grade(a + k * (b - a) / 6, t) for k in range(7))

    def gmax(s, a, b, t=1.0):
        return max(s.grade(a + k * (b - a) / 6, t) for k in range(7))

    def piece(s, mb, s0, s1, z0, z1, tin, tout, m=PRE):
        """skin piece between t = tin and tout; mitred onto the inset ring at the edge ends (tin == -D)."""
        o0, o1 = s.uv(s0, tout), s.uv(s1, tout)
        i0 = s.q0 if (s0 <= 1e-6 and s.q0 and abs(tin + D) < 1e-6) else s.uv(s0, tin)
        i1 = s.q1 if (s1 >= s.L - 1e-6 and s.q1 and abs(tin + D) < 1e-6) else s.uv(s1, tin)
        ring = [o0, o1, i1, i0]
        mb.hexa([W(*p, z0) for p in ring] + [W(*p, z1) for p in ring], m)

    def box(s, mb, s0, s1, t0, t1, z0, z1, m, skip=()):
        ring = [s.uv(s0, t1), s.uv(s1, t1), s.uv(s1, t0), s.uv(s0, t0)]
        mb.hexa([W(*p, z0) for p in ring] + [W(*p, z1) for p in ring], m, skip)

    def quad(s, mb, s0, s1, z0, z1, t, m):
        mb.poly([s.P(s0, t, z0), s.P(s1, t, z0), s.P(s1, t, z1), s.P(s0, t, z1)], m)

    def slab(s, mb, pts_sz, tin, tout, m):
        """prism of a (s, z) polygon (CCW seen from outside) between t = tin and tout."""
        n = len(pts_sz)
        i = len(mb.v)
        mb.v += [s.P(a, tout, z) for a, z in pts_sz] + [s.P(a, tin, z) for a, z in pts_sz]
        mi = mb._mi(m)
        mb.f.append(tuple(i + k for k in range(n)))
        mb.fm.append(mi)
        mb.f.append(tuple(i + n + k for k in range(n - 1, -1, -1)))
        mb.fm.append(mi)
        for k in range(n):
            j = (k + 1) % n
            mb.f.append((i + j, i + k, i + n + k, i + n + j))
            mb.fm.append(mi)


def _cut(lo, hi, holes):
    """[lo, hi] minus the hole intervals."""
    out = [(lo, hi)]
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
    return [(a, b) for a, b in out if b - a > 0.05]


# ------------------------------------------------------------------ polygon helpers
def inset(ring, d):
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        lines.append(((x1 - (y2 - y1) / L * d, y1 + (x2 - x1) / L * d), ((x2 - x1) / L, (y2 - y1) / L)))
    out = []
    for i in range(n):
        (p, r), (q, t) = lines[i - 1], lines[i]
        den = r[0] * t[1] - r[1] * t[0]
        if abs(den) < 1e-9:
            out.append(q)
            continue
        k = ((q[0] - p[0]) * t[1] - (q[1] - p[1]) * t[0]) / den
        out.append((p[0] + k * r[0], p[1] + k * r[1]))
    return out


def clip_v(ring, v, keep_below):
    """Sutherland-Hodgman clip of a ring against the half-plane v <= value (keep_below) or v >= value."""
    inside = (lambda p: p[1] <= v + 1e-9) if keep_below else (lambda p: p[1] >= v - 1e-9)
    out = []
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        ia, ib = inside(a), inside(b)
        if ia:
            out.append(a)
        if ia != ib:
            k = (v - a[1]) / (b[1] - a[1])
            out.append((a[0] + k * (b[0] - a[0]), v))
    return out


def area(r):
    return 0.5 * sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))


def rm(name):
    o = bpy.data.objects.get(name)
    if o:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ massing edits
N = len(RING)
INS = inset(RING, D)
EDGES = [Edge(RING[i], RING[(i + 1) % N], INS[i], INS[(i + 1) % N]) for i in range(N)]
# 1. main block inset by D (the skins restore the lidar line; the edge bands stay on it) and split over the passage
rm("M_Main")
ring_s = clip_v(INS, PV0, True)
ring_n = clip_v(INS, PV1, False)
ring_p = clip_v(clip_v(INS, PV0, False), PV1, True)
for nm, r, z0 in (("M_Main", ring_n, ZG), ("M_MainS", ring_s, ZG), ("M_PassageRoof", ring_p, Z_PASS)):
    assert area(r) > 0, nm
    MS["prism"](nm, r, z0, Z_MAIN, PRE, ROOF)

# 2. east wing: recessed glazed slots in its N face (entrance tower, Street View Dec 2024) and E face (from RAND)
U_E2, V_E_STEP, V_WING_N, U_WE = MS["U_E2"], MS["V_E_STEP"], MS["V_WING_N"], -334.20
WN_SLOT = (-339.45, -337.15, 214.60)          # u0, u1, back wall v
WE_SLOT = (206.85, 209.15, -335.00)           # v0, v1, back wall u
Z_WING, Z_WING_N = MS["WING"][4], MS["WING_N"][4]
rm("M_EastWing")
rm("M_EastWingN")
MS["prism"]("M_EastWing", [(U_E2, V_E_STEP), (U_WE, V_E_STEP), (U_WE, WE_SLOT[0]), (WE_SLOT[2], WE_SLOT[0]),
                           (WE_SLOT[2], WE_SLOT[1]), (U_WE, WE_SLOT[1]), (U_WE, 212.60), (U_E2, 212.60)],
            ZG, Z_WING, PRE, ROOF)
MS["prism"]("M_EastWingN", [(U_E2, 212.60), (U_WE, 212.60), (U_WE, V_WING_N), (WN_SLOT[1], V_WING_N),
                            (WN_SLOT[1], WN_SLOT[2]), (WN_SLOT[0], WN_SLOT[2]), (WN_SLOT[0], V_WING_N),
                            (U_E2, V_WING_N)], ZG, Z_WING_N, PRE, ROOF)
Z_LAND_N = 10.80              # entrance landing on Fifth Ave (DSM 10.7-10.9)
Z_LAND_E = 10.75              # plaza entrance landing (DSM 10.6-10.9)
MS["box"]("M_WingSlotNFill", WN_SLOT[0], WN_SLOT[1], WN_SLOT[2], V_WING_N, ZG, Z_LAND_N, PRE, PRE)
MS["box"]("M_WingSlotNCap", WN_SLOT[0], WN_SLOT[1], WN_SLOT[2], V_WING_N, 30.80, Z_WING_N, PRE, ROOF)
MS["box"]("M_WingSlotEFill", WE_SLOT[2], U_WE, WE_SLOT[0], WE_SLOT[1], ZG, 12.40, PRE, PRE)
MS["box"]("M_WingSlotECap", WE_SLOT[2], U_WE, WE_SLOT[0], WE_SLOT[1], 30.60, Z_WING, PRE, ROOF)

# ------------------------------------------------------------------ collections
C_N, C_S, C_E, C_W = coll("FACADE_N"), coll("FACADE_S"), coll("FACADE_E"), coll("FACADE_W")
C_ROOF = coll("ROOFS")
C_ENTRY = coll("ENTRANCES")
C_WIN = coll("WINDOW_DETAIL", collide=False)
C_JOINT = coll("JOINT_DETAIL", collide=False)
C_PERG = coll("PERGOLA_DETAIL", collide=False)
C_SIGN = coll("SIGN_DETAIL", collide=False)
SIDE_C = {"N": C_N, "S": C_S, "E": C_E, "W": C_W}
SKIN = {k: MB(f"F_Skin{k}", c) for k, c in SIDE_C.items()}
GLZ = {k: MB(f"F_Glass{k}", c) for k, c in SIDE_C.items()}
FRAME = MB("D_Frames", C_WIN, collide=False)
JOINTS = MB("D_Joints", C_JOINT, collide=False)
ROOFD = MB("R_RoofDetail", C_ROOF)
ROOFX = MB("R_RoofFittings", C_ROOF, collide=False)
ENTRY = MB("E_Entrances", C_ENTRY)
DECK = MB("R_DeckMarkings", C_ROOF, collide=False)
PERG = MB("P_PergolaBeams", C_PERG, collide=False)
PCOL = MB("P_PergolaColumns", C_ENTRY)


# ------------------------------------------------------------------ joints (precast panel grid)
def joints(e, s_a, s_b, z0, ztop, t, pitch=1.5, vstep=None, holes=(), stagger=False):
    """3 cm joint strips 8 mm proud of the face at offset t: horizontals every `pitch` down from ztop, verticals every
    vstep (default 1.6 m) between them. holes: (s0, s1, z0, z1) openings the joints stop at."""
    vstep = vstep or 1.6
    tt = t + 0.008
    levels = [ztop]
    while levels[-1] - pitch > z0 + 0.4:
        levels.append(levels[-1] - pitch)
    for zh in levels[1:]:
        hs = [(h[0] - 0.08, h[1] + 0.08) for h in holes if h[2] - 0.1 < zh < h[3] + 0.1]
        for a, b in _cut(s_a, s_b, hs):
            e.quad(JOINTS, a, b, zh - 0.015, zh + 0.015, tt, JOINT)
    levels.append(z0)
    for k in range(len(levels) - 1):
        zt, zb = levels[k] - (0.015 if k else 0.0), levels[k + 1] + 0.015
        if zt - zb < 0.3:
            continue
        sa = s_a + vstep - (vstep / 2 if (stagger and k % 2) else 0.0)
        while sa < s_b - 0.3:
            hs = [(h[2] - 0.08, h[3] + 0.08) for h in holes if h[0] - 0.1 < sa < h[1] + 0.1]
            for za, zb2 in _cut(zb, zt, hs):
                e.quad(JOINTS, sa - 0.015, sa + 0.015, za, zb2, tt, JOINT)
            sa += vstep


# ------------------------------------------------------------------ curtain wall over a precast base
def skin_with_holes(e, mb, s0, s1, z0, z1, holes, tin, tout, m=PRE):
    zs = sorted({z0, z1} | {min(max(h[2], z0), z1) for h in holes} | {min(max(h[3], z0), z1) for h in holes})
    for za, zb in zip(zs, zs[1:]):
        if zb - za < 1e-4:
            continue
        hs = [(h[0], h[1]) for h in holes if h[2] <= za + 1e-6 and zb <= h[3] + 1e-6]
        for a, b in _cut(s0, s1, hs):
            e.piece(mb, a, b, za, zb, tin, tout, m)


def curtain(e, s0, s1, *, tin=-D, tout=0.0, glass=GLASS, zb=Z_BASE, zt=Z_GT, holes=(), slots=True, plinth=None,
            lights=2, bay=BAY, major=2, band=True, ztop_skin=None, pil_top=None, coping=None, rows=None, skip_first_pil=False):
    """Precast base (z ground .. zb) with slot windows and holes; glass / screen zone zb .. zt with pilasters,
    centre mullions and row mullions. Returns the bay boundaries."""
    side = e.side()
    sk, gl = SKIN[side], GLZ[side]
    n = max(1, round((s1 - s0) / bay))
    w = (s1 - s0) / n
    bnd = [s0 + k * w for k in range(n + 1)]
    holes = list(holes)
    g_lo = e.gmin(s0, s1)
    # slot windows: one per bay, centred, where the grade and the other openings allow
    slot_holes = []
    if slots:
        for k in range(n):
            c = (bnd[k] + bnd[k + 1]) / 2
            h = (c - SLOT_W / 2, c + SLOT_W / 2, SLOT_Z[0], SLOT_Z[1])
            if e.gmax(h[0], h[1]) + 1.6 > SLOT_Z[0]:
                continue
            if any(not (h[1] <= o[0] - 0.4 or h[0] >= o[1] + 0.4) and o[3] > SLOT_Z[0] - 0.5 for o in holes):
                continue
            slot_holes.append(h)
    # base skin up to zb, then the (hidden) skin behind the glass zone is not needed: the inset massing is there
    skin_with_holes(e, sk, s0, s1, ZG, zb, holes + slot_holes, tin, tout)
    for h in slot_holes:
        e.quad(GLZ[side], h[0], h[1], h[2], h[3], tin + 0.10, GLASSD)
        e.box(FRAME, h[0], h[1], tin + 0.10, tout + 0.03, h[2] - 0.06, h[2], PRE)       # sill
    if ztop_skin:                                                                       # solid precast above glass
        e.piece(sk, s0, s1, zt, ztop_skin, tin, tout)
    # granite plinth (stops at openings)
    if plinth:
        hs = [(h[0], h[1]) for h in holes if h[2] < plinth]
        for a, b in _cut(s0, s1, hs):
            e.box(sk, a, b, tout, tout + 0.10, e.gmin(a, b) - 0.3, plinth, GRANITE, skip=("D",))
    # glass / screen zone
    tg = tin + 0.13
    e.quad(gl, s0, s1, zb, zt, tg, glass)
    nr = rows or max(1, round((zt - zb) / ROW_H))
    rh = (zt - zb) / nr
    transom = glass == GLASS and nr >= 4          # review fix 4: heavier transom under the top two rows
    zt2 = zt - 2 * rh
    for k in range(nr + 1):
        zz = zb + k * rh
        if transom and k == nr - 2:
            e.box(FRAME, s0, s1, tg, tg + 0.10, zz - 0.075, zz + 0.075, SILVER)
            continue
        e.box(FRAME, s0, s1, tg, tg + 0.08, max(zb, zz - 0.04), min(zt, zz + 0.04), SILVER)
    for k in range(n):
        for li in range(1, lights):
            sc = bnd[k] + w * li / lights
            e.box(FRAME, sc - 0.035, sc + 0.035, tg, tg + 0.08, zb, zt, SILVER)
        if transom:                                # narrower lights in the top band: mullions doubled above it
            for li in range(1, 2 * lights, 2):
                sc = bnd[k] + w * li / (2 * lights)
                e.box(FRAME, sc - 0.03, sc + 0.03, tg, tg + 0.08, zt2 + 0.075, zt, SILVER)
    # review fix 10: pilaster tops 3 cm above the edge band (no coplanar tops)
    ptop = pil_top or (Z_BAND + 0.03 if band else Z_MAIN + 0.30)
    for k in range(n + 1):
        if k == 0 and skip_first_pil:
            continue
        big = k % major == 0
        pw = 0.45 if big else 0.30
        a = bnd[k] - pw / 2
        a = min(max(a, s0), s1 - pw)
        if big:
            e.box(sk, a, a + pw, tin, tout + 0.12, Z_PIL_LO, ptop, PRE)
        else:
            e.box(sk, a, a + pw, tin, tout, zb, ptop, PRE)
    if coping:
        e.box(sk, s0, s1, tin, tout + 0.05, coping[0], coping[1], PRE)
    # base panel joints
    jz0 = (plinth or g_lo) + 0.02
    joints(e, s0, s1, jz0, zb, tout, pitch=1.5, vstep=w / 2, holes=holes + slot_holes)
    return bnd


def arch_filler(e, a, b, tin, tout, side):
    """segmental arch spandrels of the passage portal between spring and Z_PASS."""
    c = b - a
    r = Z_CROWN - Z_SPRING
    R = (c * c / 4 + r * r) / (2 * r)
    zc = Z_CROWN - R
    mid = (a + b) / 2
    pts = []
    for k in range(13):
        x = a + c * k / 12
        pts.append((x, zc + math.sqrt(max(R * R - (x - mid) ** 2, 0.0))))
    poly = pts + [(b, Z_PASS), (a, Z_PASS)]
    # seen from outside s runs to the viewer's right: arch left -> right, then back along the top is CCW
    e.slab(SKIN[side], poly, tin, tout, PRE)
    # keystone-like precast band around the arch (6 cm proud)
    for k in range(12):
        (x0, z0), (x1, z1) = pts[k], pts[k + 1]
        e.slab(FRAME, [(x0, z0), (x0, z0 + 0.35), (x1, z1 + 0.35), (x1, z1)][::-1], tout, tout + 0.06, PRE)


n_win = 0
info = {}
# ---- the main ring
E = EDGES
TOUCH_GARAGE = {0, 1, 2, 3, 4}
for i, e in enumerate(E):
    side = e.side()
    sk = SKIN[side]
    band = i in (7, 11, 12, 13, 14, 15, 16, 17)
    z_sk = Z_GT if band else Z_MAIN
    if i in TOUCH_GARAGE or i in (8, 9, 10):
        # precast: above the garage deck (0-4), the wing junction (8-10); hidden parts close the inset gap
        e.piece(sk, 0.0, e.L, ZG, z_sk, -D, 0.0)
        if i in (0, 2, 4):
            joints(e, 0.0, e.L, 27.10 if i < 4 else 28.05, z_sk, 0.0, stagger=True)
        if i == 10:
            joints(e, 0.0, e.L, Z_LAND_N, z_sk, 0.0)
        continue
    if i == 5:          # court W wall: behind the bridge strip for v < 174.3, curtain wall beyond, passage portal
        s_b = MS["V_BRIDGE_N"] - MS["V_BRIDGE_S"]
        e.piece(sk, 0.0, s_b, ZG, Z_MAIN, -D, 0.0)
        pa, pb = PV0 - MS["V_BRIDGE_S"], PV1 - MS["V_BRIDGE_S"]
        curtain(e, s_b, e.L, holes=[(pa, pb, ZG - 1, Z_PASS)], plinth=e.gmax(s_b, e.L) + 0.9, band=False,
                coping=(Z_MAIN - 0.10, Z_MAIN + 0.20))
        arch_filler(e, pa, pb, -D, 0.0, side)
        continue
    if i == 6:          # court N side (S face of the N block)
        curtain(e, 0.0, e.L, plinth=e.gmax(0, e.L) + 0.9, band=False, coping=(Z_MAIN - 0.10, Z_MAIN + 0.20))
        continue
    if i == 7:          # E face onto the plaza: curtain wall, glazed entrance up steps under the pergola
        ea, eb = 191.50 - 186.05, 196.50 - 186.05
        curtain(e, 0.0, e.L, holes=[(ea, eb, ZG - 1, 15.20)], plinth=e.gmax(0, e.L) + 0.9, bay=3.6)
        info["E_ENT"] = (e, ea, eb)
        continue
    if 11 <= i <= 14:   # faceted glass NE corner over the exedra wall
        e.piece(sk, 0.0, e.L, ZG, Z_EX, -D, 0.0)
        e.box(sk, 0.0, e.L, 0.0, 0.10, e.gmin(0, e.L) - 0.3, 10.40, GRANITE, skip=("D",))
        e.box(sk, 0.0, e.L, -D, 0.08, Z_EX - 0.25, Z_EX, PRE)                            # coping of the wall
        tg = -D + 0.13
        e.quad(GLZ[side], 0.0, e.L, Z_EX, Z_GT, tg, GLASS)
        nr = round((Z_GT - Z_EX) / 1.83)
        for k in range(nr + 1):
            zz = Z_EX + k * (Z_GT - Z_EX) / nr
            e.box(FRAME, 0.0, e.L, tg, tg + 0.08, max(Z_EX, zz - 0.04), min(Z_GT, zz + 0.04), SILVER)
        e.box(FRAME, e.L / 2 - 0.035, e.L / 2 + 0.035, tg, tg + 0.08, Z_EX, Z_GT, SILVER)
        # projecting blade frame at the facet's start (and at the arc's W end), rising past the roof
        for sb in ([0.0, e.L] if i == 14 else [0.0]):
            a = min(max(sb - 0.05, 0.0), e.L - 0.10)
            e.box(sk, a, a + 0.10, -D, 0.85, Z_EX + 0.3, 32.90, PRE)
            e.box(FRAME, a - 0.02, a + 0.12, 0.55, 0.95, 32.20, 33.05, PRE)
        joints(e, 0.0, e.L, 10.42, Z_EX - 0.25, 0.0, pitch=1.4, vstep=e.L / 2)
        continue
    if i == 15:         # Fifth Ave face
        bnd = curtain(e, 0.0, e.L, plinth=min(e.gmax(0, e.L) + 1.8, SLOT_Z[0] - 0.12))
        info["N_BAYS"] = len(bnd) - 1
        continue
    if i == 16:         # NW chamfer: one 3-light bay
        curtain(e, 0.0, e.L, plinth=min(e.gmax(0, e.L) + 1.8, SLOT_Z[0] - 0.12), lights=3, bay=e.L, major=1)
        continue
    if i == 17:         # W face on S Dithridge St, passage portal at v 177-184
        pa, pb = MS["NW_CHAMFER"][1][1] - PV1, MS["NW_CHAMFER"][1][1] - PV0
        bnd = curtain(e, 0.0, e.L, holes=[(pa, pb, ZG - 1, Z_PASS)], plinth=11.60)
        arch_filler(e, pa, pb, -D, 0.0, side)
        info["W_BAYS"] = len(bnd) - 1
        continue

# ---- passage soffit trim / passage lights: a precast reveal at each portal is enough (inside = massing faces)

# ---- Dithridge Street Garage
gW = Edge((GAR_W, MS["V_S_W"]), (GAR_W, GAR_S))            # W face, facing Dithridge (t out = -u)
gS = Edge((GAR_W, GAR_S), (GAR_E, GAR_S))                  # S face, Winthrop St courtyard
gE = Edge((GAR_E, GAR_S), (GAR_E, MS["V_BRIDGE_S"]))       # E face, Utica Way
TG = 0.20                                                  # base / pilaster line 0.2 m outside the screen line
# W (review fixes 1, 3, 11; Street View Nov 2024, square-on at 252 S Dithridge): three lanes, N to S Exit,
# Entrance, (CMU pylon), Entrance, each ~2.6 m with a lintel and louvres above; the last bay before the SW corner
# is blue reflective glass (stair), then a ~2.3 m solid precast pier; plain precast base (no granite plinth).
g_w = gW.gmin(0, gW.L)
LANES = [("Exit", 148.2, 150.8), ("Entrance", 144.3, 146.9), ("Entrance", 140.2, 142.8)]
LANE_S = [(MS["V_S_W"] - v1, MS["V_S_W"] - v0) for _, v0, v1 in LANES]
s_scr = MS["V_S_W"] - 137.30                 # end of the dark-screen bays
s_pier = MS["V_S_W"] - 135.00                # glass bay v 135.0-137.3, solid pier v 132.55-135.0
holes_w = []
for a, b in LANE_S:
    gl = gW.gmin(a, b, 0.5)
    holes_w += [(a, b, ZG - 1, gl + 3.0), (a - 0.2, b + 0.2, gl + 3.4, gl + 5.2)]
curtain(gW, 0.0, s_scr, tin=0.0, tout=TG, glass=SCREEN, zt=Z_GAR_TOP - 0.40, holes=holes_w,
        pil_top=Z_GAR_TOP + 0.12, coping=(Z_GAR_TOP - 0.40, Z_GAR_TOP + 0.05), band=False)
curtain(gW, s_scr, s_pier, tin=0.0, tout=TG, glass=GLASS, zt=Z_GAR_TOP - 0.40, bay=s_pier - s_scr, major=1,
        pil_top=Z_GAR_TOP + 0.12, coping=(Z_GAR_TOP - 0.40, Z_GAR_TOP + 0.05), band=False, skip_first_pil=True)
gW.piece(SKIN["W"], s_pier, gW.L, ZG, Z_GAR_TOP + 0.05, 0.0, TG)                  # solid SW corner pier
joints(gW, s_pier, gW.L, gW.gmin(s_pier, gW.L) + 0.02, Z_GAR_TOP - 0.4, TG, stagger=True)
for a, b in LANE_S:
    gl = gW.gmin(a, b, 0.5)
    gW.quad(SKIN["W"], a, b, gl - 0.3, gl + 3.0, 0.02, VOID)                               # lane opening
    gW.box(FRAME, a, b, 0.02, TG + 0.08, gl + 3.0, gl + 3.4, PRE)                         # lintel
    gW.box(FRAME, a, b, TG - 0.04, TG, gl + 0.95, gl + 1.05, PAINT)                                # gate arm
    gW.quad(SKIN["W"], a - 0.2, b + 0.2, gl + 3.4, gl + 5.2, 0.04, LOUVRE)                # louvre panel
    for k in range(1, 9):
        zz = gl + 3.4 + k * 0.2
        gW.box(FRAME, a - 0.18, b + 0.18, 0.04, 0.10, zz - 0.03, zz, DARK)
EXIT = LANE_S[0]
info["EXIT"] = EXIT
# S: blank precast with blind niches and a coping band
gS.box(SKIN["S"], 0.0, gS.L, 0.0, 0.18, 28.90, 29.40, PRE)                                  # coping band
joints(gS, 0.0, gS.L, gS.gmin(0, gS.L) + 0.02, 28.90, 0.0, stagger=True)
k = 0
sn = 2.4
while sn < gS.L - 2.0:
    gS.quad(JOINTS, sn - 0.3, sn + 0.3, 11.9, 15.2, 0.012, JOINT)     # blind niche at the slot-window level
    sn += 3.3
    k += 1
# E: SE stair tower corner solid; screens above the base; a barred gate near the N end (photo sphere Apr 2024)
s_st = 135.85 - GAR_S
GATE = (160.5 - GAR_S, 166.0 - GAR_S)
gg = gE.gmin(*GATE, 0.5)
gE.piece(SKIN["E"], 0.0, s_st, ZG, 31.63, 0.0, 0.12)
joints(gE, 0.0, s_st, gE.gmin(0, s_st) + 0.02, 31.5, 0.12)
curtain(gE, s_st, gE.L, tin=0.0, tout=TG, glass=SCREEN, zt=Z_GAR_TOP - 0.40, holes=[(GATE[0], GATE[1], ZG - 1, gg + 3.4)],
        plinth=gE.gmax(s_st, gE.L) + 0.9, pil_top=Z_GAR_TOP + 0.12, coping=(Z_GAR_TOP - 0.40, Z_GAR_TOP + 0.05),
        band=False)
gE.quad(SKIN["E"], GATE[0], GATE[1], gg - 0.3, gg + 3.4, 0.02, VOID)
for k in range(int((GATE[1] - GATE[0]) / 0.15)):
    sb = GATE[0] + 0.1 + k * 0.15
    gE.box(FRAME, sb, sb + 0.03, TG - 0.06, TG - 0.03, gg - 0.1, gg + 3.3, DARK)                 # gate bars
gE.box(FRAME, GATE[0], GATE[1], TG - 0.08, TG - 0.02, gg + 3.25, gg + 3.35, DARK)
# bridge strip over the service court: N face precast with joints
bN = Edge((-358.80, MS["V_BRIDGE_N"]), (MS["U_NOTCH_W"], MS["V_BRIDGE_N"]))
joints(bN, 0.0, bN.L, bN.gmin(0, bN.L) + 0.02, 32.30, 0.0)
bN.box(SKIN["N"], 0.0, bN.L, 0.0, 0.10, bN.gmin(0, bN.L) - 0.3, bN.gmax(0, bN.L) + 0.9, GRANITE, skip=("D",))

# ------------------------------------------------------------------ east wing (entrance tower)
wN = Edge((U_WE, V_WING_N), (U_E2, V_WING_N))        # N face (s runs W)
wE = Edge((U_WE, V_E_STEP), (U_WE, V_WING_N))        # E face (s runs N)
wS = Edge((U_E2, V_E_STEP), (U_WE, V_E_STEP))        # S face
sN0, sN1 = U_WE - WN_SLOT[1], U_WE - WN_SLOT[0]      # slot in s along wN
for a, b in ((0.0, sN0), (sN1, wN.L)):
    joints(wN, a, b, Z_LAND_N + 0.02, Z_WING_N - 0.3, 0.0, pitch=1.5, vstep=(b - a) / 2)
sE0, sE1 = WE_SLOT[0] - V_E_STEP, WE_SLOT[1] - V_E_STEP
for a, b in ((0.0, sE0), (sE1, wE.L)):
    joints(wE, a, b, wE.gmin(a, b) + 0.02, Z_WING - 0.3, 0.0, pitch=1.5, vstep=(b - a) / 2)
joints(wS, 0.0, wS.L, wS.gmin(0, wS.L) + 0.02, Z_WING - 0.3, 0.0, pitch=1.5, vstep=wS.L / 4)
for ee, zt in ((wN, Z_WING_N), (wE, Z_WING), (wS, Z_WING)):
    ee.box(SKIN[ee.side()], 0.0, ee.L, 0.0, 0.06, zt - 0.30, zt + 0.03, PRE, skip=("D",))      # coping band
    ee.box(SKIN[ee.side()], 0.0, ee.L, 0.0, 0.10, ee.gmin(0, ee.L) - 0.3, ee.gmin(0, ee.L) + 0.9, GRANITE, skip=("D",))
# E-face ledge / hood (review fix 8): lidar returns at z 28.5-28.7 from u -334.0 to -333.3 along v 202-215
wE.box(SKIN["E"], 201.0 - V_E_STEP, wE.L, 0.0, 0.90, 28.30, 28.65, PRE)
# N slot: glazed back wall from the landing to the cap, doors at the bottom, a small balcony rail (Street View)
sl = Edge((WN_SLOT[1], WN_SLOT[2]), (WN_SLOT[0], WN_SLOT[2]))
sl.quad(GLZ["N"], 0.0, sl.L, Z_LAND_N, 30.80, 0.01, GLASSD)
for zz in [Z_LAND_N + 2.6] + [Z_LAND_N + 2.6 + k * 1.8 for k in range(1, 11)]:
    if zz < 30.6:
        sl.box(FRAME, 0.0, sl.L, 0.01, 0.08, zz - 0.04, zz + 0.04, SILVER)
for sb in (0.0, sl.L / 2 - 0.035, sl.L - 0.07):
    sl.box(FRAME, sb, sb + 0.07, 0.01, 0.08, Z_LAND_N, 30.80, SILVER)
sl.box(FRAME, 0.15, sl.L - 0.15, 0.02, 0.10, Z_LAND_N, Z_LAND_N + 2.35, DARK, skip=("T",))   # door frame (open)
sl.quad(GLZ["N"], 0.2, sl.L - 0.2, Z_LAND_N, Z_LAND_N + 2.3, 0.11, GLASSD)
Z_BAL = 15.30
sl.box(SKIN["N"], 0.0, sl.L, 0.01, 0.60, Z_BAL - 0.20, Z_BAL, PRE)                          # balcony slab
sl.box(FRAME, 0.05, sl.L - 0.05, 0.50, 0.56, Z_BAL + 1.00, Z_BAL + 1.06, DARK)              # rail
for sb in (0.08, sl.L / 2, sl.L - 0.12):
    sl.box(FRAME, sb, sb + 0.04, 0.50, 0.54, Z_BAL, Z_BAL + 1.0, DARK)
# E slot: glazing at the back from 12.4 to 30.6
se = Edge((WE_SLOT[2], WE_SLOT[0]), (WE_SLOT[2], WE_SLOT[1]))
se.quad(GLZ["E"], 0.0, se.L, 12.40, 30.60, 0.01, GLASSD)
for k in range(11):
    zz = 12.40 + k * 1.82
    se.box(FRAME, 0.0, se.L, 0.01, 0.08, zz - 0.04, zz + 0.04, SILVER)
se.box(FRAME, se.L / 2 - 0.035, se.L / 2 + 0.035, 0.01, 0.08, 12.40, 30.60, SILVER)

# ------------------------------------------------------------------ entrances: landings and steps (DSM 10.7-10.9)
def steps_v(u0, u1, v_top, v_bot, z_top, z_bot, mb, m=GRANITE):
    """steps descending from v_top to v_bot (either direction), u0..u1."""
    n = max(1, round((z_top - z_bot) / 0.18))
    rise, run = (z_top - z_bot) / n, (v_bot - v_top) / n
    for k in range(n):
        va, vb = v_top + k * run, v_top + (k + 1) * run
        zt = z_top - (k + 1) * rise
        mb.prism(MS["rect"](u0, u1, min(va, vb), max(va, vb)), ZG, zt, m)


def steps_u(v0, v1, u_top, u_bot, z_top, z_bot, mb, m=GRANITE):
    n = max(1, round((z_top - z_bot) / 0.18))
    rise, run = (z_top - z_bot) / n, (u_bot - u_top) / n
    for k in range(n):
        ua, ub = u_top + k * run, u_top + (k + 1) * run
        zt = z_top - (k + 1) * rise
        mb.prism(MS["rect"](min(ua, ub), max(ua, ub), v0, v1), ZG, zt, m)


# Fifth Ave entrance landing: from the wing's N face and the arc to v 222.6, broad steps down to the sidewalk
ARC = MS["NE_ARC"]
land_n = [(ARC[0][0], V_WING_N), (-333.50, V_WING_N), (-333.50, 222.60), (-349.90, 222.60), ARC[2], ARC[1]]
if area(land_n) < 0:
    land_n = land_n[::-1]
ENTRY.prism(land_n, ZG, Z_LAND_N, GRANITE)
steps_v(-348.8, -333.5, 222.60, 226.40, Z_LAND_N, gzG(-341, 227.0), ENTRY)
# plaza entrance (E face, v 191.5-196.5): landing and steps down E to the plaza walk
ee, ea, eb = info["E_ENT"]
land_e = MS["rect"](MS["U_E"], -337.60, 189.80, 198.20)
ENTRY.prism(land_e, ZG, Z_LAND_E, GRANITE)
steps_u(189.80, 198.20, -337.60, -334.80, Z_LAND_E, gzG(-334.0, 194.0), ENTRY)
# entrance glazing in the hole (doors + transom), a projecting precast surround
ee.quad(GLZ["E"], ea, eb, Z_LAND_E, 14.60, -0.30, GLASSD)
for sb in (ea, ea + 1.25, (ea + eb) / 2 - 0.04, eb - 1.33, eb - 0.08):
    ee.box(FRAME, sb, sb + 0.08, -0.30, -0.20, Z_LAND_E, 14.60, DARK)
ee.box(FRAME, ea, eb, -0.30, -0.20, Z_LAND_E + 2.40, Z_LAND_E + 2.50, DARK)
ee.piece(SKIN["E"], ea, eb, 14.60, 15.20, -D, 0.0)
ee.box(SKIN["E"], ea - 0.45, ea, 0.0, 0.45, Z_LAND_E, 15.70, PRE)
ee.box(SKIN["E"], eb, eb + 0.45, 0.0, 0.45, Z_LAND_E, 15.70, PRE)
ee.box(SKIN["E"], ea - 0.45, eb + 0.45, 0.0, 0.45, 14.60, 15.70, PRE)

# ------------------------------------------------------------------ open steel pergola on the E plaza (lidar z 15-16)
# beams (lidar max-z grid, G): along v 185.8 and 189.0 (u -343.5 .. -331.5), along u -341.0 (v 185.6 .. 197.0) and
# u -335.0 (v 185.6 .. 199.5), the long beam along u -332.0 (v 185.6 .. 226.0) E of the wing to the Fifth Ave
# sidewalk, and one along v 216.2 N of the wing. Column positions are not in the lidar: placed at the beam ends
# and about every 8 m (uncertain).
ZB0, ZB1 = 15.35, 15.85
BEAMS = [(-343.5, -331.5, 185.65, 185.95), (-343.5, -331.5, 188.85, 189.15), (-341.15, -340.85, 185.6, 197.0),
         (-335.15, -334.85, 185.6, 199.5), (-332.2, -331.8, 185.6, 226.0), (-342.4, -331.5, 216.05, 216.35)]
for u0, u1, v0, v1 in BEAMS:
    PERG.prism(MS["rect"](u0, u1, v0, v1), ZB0, ZB1, SILVER, skip_bottom=False)
for cu, cv in ((-332.0, 185.8), (-332.0, 192.5), (-332.0, 199.5), (-332.0, 207.8), (-332.0, 216.2), (-332.0, 225.8),
               (-341.0, 196.8), (-335.0, 199.3)):
    PCOL.prism(MS["rect"](cu - 0.13, cu + 0.13, cv - 0.13, cv + 0.13), gzG(cu, cv) - 0.2, ZB0, SILVER)

# ------------------------------------------------------------------ roofs
RB = {nm: (u0, u1, v0, v1, zt) for nm, u0, u1, v0, v1, zt, zb in MS["ROOF_BOXES"]}
RB.update({nm: (u0, u1, v0, v1, zt) for nm, u0, u1, v0, v1, zt in MS["GAR_BOXES"]})


def rect_edges(u0, u1, v0, v1):
    return {"S": Edge((u0, v0), (u1, v0)), "E": Edge((u1, v0), (u1, v1)), "N": Edge((u1, v1), (u0, v1)),
            "W": Edge((u0, v1), (u0, v0))}


# penthouse: louvred walls (aerial) and a coping band
PH = MS["PH_RING"]
for k in range(len(PH)):
    pe = Edge(PH[k], PH[(k + 1) % len(PH)])
    if pe.L > 1.6:
        pe.quad(ROOFX, 0.5, pe.L - 0.5, Z_MAIN + 1.00, MS["Z_PH"] - 0.65, 0.01, LOUVRE)
        for zz in [Z_MAIN + 1.0 + j * 0.25 for j in range(1, 10)]:
            if zz < MS["Z_PH"] - 0.7:
                pe.box(ROOFX, 0.5, pe.L - 0.5, 0.01, 0.06, zz - 0.03, zz, DARK)
    pe.box(ROOFD, 0.0, pe.L, 0.0, 0.05, MS["Z_PH"] - 0.35, MS["Z_PH"] + 0.03, PRE, skip=("D",))
# cooling-unit row (review fix 6, satellite / obliques): six separate N-S modules, 2 x 2 fans each, dark gaps between
u0, u1, v0, v1, zt = RB["M_CoolingUnits"]
MW = (u1 - u0) / 6
for k in range(6):
    mu0 = u0 + k * MW
    if k:
        ROOFX.poly([W(mu0 - 0.08, v0, zt + 0.012), W(mu0 + 0.08, v0, zt + 0.012), W(mu0 + 0.08, v1, zt + 0.012),
                    W(mu0 - 0.08, v1, zt + 0.012)], VOID)                                     # gap between modules
        rect_edges(u0, u1, v0, v1)["S"].quad(ROOFX, mu0 - u0 - 0.08, mu0 - u0 + 0.08, zt - 1.4, zt, 0.03, VOID)
        rect_edges(u0, u1, v0, v1)["N"].quad(ROOFX, u1 - mu0 - 0.08, u1 - mu0 + 0.08, zt - 1.4, zt, 0.03, VOID)
    for fu in (0.27, 0.73):
        for fv in (0.27, 0.73):
            cu, cv = mu0 + MW * fu, v0 + (v1 - v0) * fv
            oct_ = [(cu + 0.58 * math.cos(math.pi / 8 + j * math.pi / 4), cv + 0.58 * math.sin(math.pi / 8 + j * math.pi / 4))
                    for j in range(8)]
            ROOFX.prism(oct_, zt - 0.05, zt + 0.10, METAL)        # fan shroud (lidar unit top 37.5), no collide
            inner = [(cu + 0.47 * math.cos(math.pi / 8 + j * math.pi / 4), cv + 0.47 * math.sin(math.pi / 8 + j * math.pi / 4))
                     for j in range(8)]
            ROOFX.poly([W(a, b, zt + 0.11) for a, b in inner], VOID)
for ee in rect_edges(u0, u1, v0, v1).values():
    ee.quad(ROOFX, 0.2, ee.L - 0.2, zt - 1.35, zt - 0.25, 0.012, LOUVRE)
# rooftop units: intake grille bands and curbs
for nm in ("M_UnitPH_S", "M_UnitRoofE", "M_JunctionUnit"):
    u0, u1, v0, v1, zt = RB[nm]
    for ee in rect_edges(u0, u1, v0, v1).values():
        ee.quad(ROOFX, 0.25, ee.L - 0.25, zt - 1.0, zt - 0.25, 0.01, LOUVRE)
# SW stair head: steel door on its N face at roof level; garage stair / lift doors at deck level
u0, u1, v0, v1, zt = RB["M_StairHeadSW"]
rect_edges(u0, u1, v0, v1)["N"].box(ROOFD, 2.0, 3.0, 0.0, 0.05, Z_MAIN, Z_MAIN + 2.2, DARK, skip=("D",))
u0, u1, v0, v1, zt = RB["M_GarageStairSE"]
se_ = rect_edges(u0, u1, v0, v1)
se_["N"].box(ROOFD, 2.6, 3.6, 0.0, 0.05, MS["Z_GAR_E"], MS["Z_GAR_E"] + 2.2, DARK, skip=("D",))
se_["W"].quad(ROOFX, 0.8, 2.6, MS["Z_GAR_E"] + 0.9, zt - 0.6, 0.01, GLASSD)
joints(se_["S"], 0.0, se_["S"].L, MS["Z_GAR_WS"], zt - 0.2, 0.0)
u0, u1, v0, v1, zt = RB["M_GarageLift"]
le = rect_edges(u0, u1, v0, v1)["S"]
for sc in (1.6, 4.4):
    le.box(ROOFD, sc, sc + 1.1, 0.0, 0.05, MS["Z_GAR_E"], MS["Z_GAR_E"] + 2.2, SILVER, skip=("D",))
# garage top deck: stall lines along the parapets and a double row in the E half; two light poles (lidar bumps)
ZW_S, ZW_N, ZE = MS["Z_GAR_WS"], MS["Z_GAR_WN"], MS["Z_GAR_E"]


def stall_lines(u0, u1, v0, v1, z):
    v = v0
    while v <= v1 + 1e-6:
        DECK.poly([W(u0, v - 0.05, z), W(u1, v - 0.05, z), W(u1, v + 0.05, z), W(u0, v + 0.05, z)], PAINT)
        v += 2.75


stall_lines(GAR_W + 0.6, GAR_W + 5.6, 134.0, 141.0, ZW_S + 0.015)
stall_lines(GAR_W + 0.6, GAR_W + 5.6, 145.0, 165.0, ZW_N + 0.015)
stall_lines(GAR_E - 5.6, GAR_E - 0.6, 137.0, 164.0, ZE + 0.015)
stall_lines(-376.5, -371.5, 137.0, 164.0, ZE + 0.015)
stall_lines(-371.5, -366.5, 137.0, 164.0, ZE + 0.015)
for pu, pv, z0 in ((-379.6, 148.0, ZE), (GAR_W + 0.9, 148.0, ZW_N)):
    ROOFD.prism(MS["rect"](pu - 0.09, pu + 0.09, pv - 0.09, pv + 0.09), z0, z0 + 6.0, DARK)
    ROOFD.prism(MS["rect"](pu - 0.35, pu + 0.35, pv - 0.2, pv + 0.2), z0 + 6.0, z0 + 6.25, DARK)

# ------------------------------------------------------------------ signs
# 1-3: the carved name on the exedra wall under the faceted corner, one word per facet, read E -> W along the curve
# (Street View Dec 2024, headings 135 / 200: incised serif capitals in the precast, unpainted).
SIGNS = []
for k, word in enumerate(("SOFTWARE", "ENGINEERING", "INSTITUTE")):
    e = E[11 + k]
    SIGNS.append((e, 0.25, e.L - 0.25, 0.0, 0.015, 12.05, 12.55, PRE, word,
                  "Street View Fifth Ave Dec 2024: incised capitals in the curved precast exedra wall"))
# 4: Dithridge Street Garage pylon between the lanes (Street View 211 S Dithridge, Nov 2024)
PY_V = 143.40
py = Edge((GAR_W - 1.30, PY_V + 0.60), (GAR_W - 1.30, PY_V - 0.60))   # pylon W face (s runs S)
gpy = py.grade(0.6, 0.5)
PYB = MB("E_PylonGarage", C_ENTRY)
py.box(PYB, 0.0, py.L, -0.40, 0.0, gpy - 0.2, gpy + 3.30, SCREEN)
SIGNS.append((py, 0.05, py.L - 0.05, 0.0, 0.03, gpy + 2.25, gpy + 3.05, SIGNR, "Carnegie Mellon\nUniversity",
              "Street View 211 S Dithridge Nov 2024: CMU wordmark in white on the red band at the top of the pylon"))
SIGNS.append((py, 0.05, py.L - 0.05, 0.0, 0.03, gpy + 1.05, gpy + 2.15, SCREEN, "DITHRIDGE\nSTREET\nGARAGE",
              "Street View 211 S Dithridge Nov 2024: garage name in white on the dark pylon under the red band"))
# 6-8: the lane names on the lintels, N to S Exit, Entrance, Entrance (Street View 252 S Dithridge Nov 2024)
for (word, _, _), (a, b) in zip(LANES, LANE_S):
    gl = gW.gmin(a, b, 0.5)
    SIGNS.append((gW, a + 0.5, b - 0.5, TG + 0.08, TG + 0.10, gl + 3.05, gl + 3.35, PRE, word,
                  "Street View 252 S Dithridge Nov 2024: raised letters on the lane lintel"))
n_sign = 0
for e, a, b, t0, t1, z0, z1, m, text, src in SIGNS:
    n_sign += 1
    mb = MB(f"SIGN_{n_sign}", C_SIGN, collide=False)
    e.box(mb, a, b, t0, t1, z0, z1, m)
    ob = mb.build()
    ob["text"] = text
    ob["source"] = src

for mb in list(SKIN.values()) + list(GLZ.values()) + [FRAME, JOINTS, ROOFD, ROOFX, ENTRY, DECK, PERG, PCOL, PYB]:
    mb.build()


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


print("UVS", box_uvs(), "SIGNS", n_sign, "INFO", {k: v for k, v in info.items() if k != "E_ENT"})

# ------------------------------------------------------------------ report, verify, save
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        ev.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
r.pop("model_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
