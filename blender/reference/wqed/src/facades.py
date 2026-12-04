# WQED (4802 Fifth Ave / OSM way/544174673) facades, roofs and signs for CMU Sim. Not CMU (cmu:false).
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/wqed.blend \
#       --python blender/reference/wqed/src/facades.py
# 1. re-execs massing.py (fresh WQED_MASSING, no verify / save), 2. massing edits (main block inset by the skin
# depth D, Fifth Ave entrance slot recessed under a canopy, paraboloid dishes), 3. rebuilds every other child
# collection of WQED, 4. box UVs, 5. lidar check, save.
#
# Imagery (reference only, nothing saved; NOTES.md "Facades"):
#   Street View Fifth Ave, Sep 2026 (heading ~190, in front of the entrance walk): the studio box (N face u 64.5-89.8)
#     is blank tan precast in a staggered grid of panels about 1.5 m wide x 2.2 m tall, with the blue "Q" roundel over
#     the "WQED" wordmark high near its E end. The entrance slot (u 60.5-64.5) is recessed: dark glazed doors at grade,
#     a balcony with a pipe rail in front of dark glazing on the next storey, a precast fascia at the slot roof. The
#     stair tower rises blank behind it. The NW pavilion's N face has 4 recessed windows per storey on 3 storeys
#     (about 2.3 m x 1.7 m, dark frames, white blinds) between full-width precast spandrel bands.
#   Photo sphere Dec 2016 (Fifth Ave / W lot corner) and Street View Sep 2022 (Clyde St): the pavilions' W faces are
#     BLANK precast (panel grid); their windows are on the faces inside the notches (N1-N3) and on the Fifth Ave face.
#     The NW pavilion's W face carries a second Q / WQED logo near its N corner (still there in Sep 2022).
#   Street View E drive / Fifth Ave, Nov 2020 (two panos NE of the NE corner): the studio box E face is blank precast
#     (no logo; the logo seen there is the N-face one near the NE corner); the lower E blocks are blank with a dark
#     loading opening under a precast lintel on the E13 block.
# Frame G (massing.py): u east, v north (toward Fifth Ave), grid rotated +1.30 deg from world.
import json
import math

import bpy

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "wqed", "WQED"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
RING = MS["MAIN_RING"]
ZG = MS["z_ground"]
Z_ROOF, Z_PAR = MS["Z_ROOF"], MS["Z_PARAPET"]
Z_E11, Z_E13, Z_SLOT = MS["Z_E11"], MS["Z_E13"], MS["Z_SLOT"]
MC = bpy.data.collections[TOP + "_MASSING"]
_d = MS["dem"]

D = 0.30                      # skin depth = massing inset = window reveal (outer face of spandrels on the lidar line)
Z_SKIN = Z_ROOF - 0.10        # skins run up to the parapet ring's base
FLOORS = [0.30, 3.80, 7.30, 10.80]
SILL, HEAD = 0.75, 2.80       # window sill / head above floor (review: Street View Sep 2026 ~2.05 m windows over
END_PIER, PIER = 0.75, 0.40   # ~1.45 m spandrel bands per 3.5 m floor, piers ~0.35-0.4 m)


def W(u, v, z):
    x, y = G(u, v)
    return (x, y, z)


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzG(u, v):
    return gz(*G(u, v))


def gz_bl(x, y):
    """bilinear DEM (cell centres at x0 + i * cell)."""
    fx, fy = (x - _d["x0"]) / _d["cell"], (y - _d["y0"]) / _d["cell"]
    i = min(max(int(math.floor(fx)), 0), _d["nx"] - 2)
    j = min(max(int(math.floor(fy)), 0), _d["ny"] - 2)
    a, b = min(max(fx - i, 0.0), 1.0), min(max(fy - j, 0.0), 1.0)
    z = _d["z"]
    nx = _d["nx"]
    return ((1 - a) * (1 - b) * z[j * nx + i] + a * (1 - b) * z[j * nx + i + 1] + (1 - a) * b * z[(j + 1) * nx + i]
            + a * b * z[(j + 1) * nx + i + 1])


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


TAN, ROOF, METAL, WHITE = "MAT_PrecastTan", "MAT_RoofMembraneDark", "MAT_MetalPanel", "MAT_WhiteMetal"
GLASS, DARK, JOINT = "MAT_GlassDark", "MAT_MullionDark", "MAT_PrecastJoint"
mat(TAN, (0.74, 0.66, 0.50), 0.85)                     # tan precast panels (massing.py value)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)  # dark vision glass (shared value)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)               # dark window frames, doors, rails, louvres (shared value)
mat(JOINT, (0.50, 0.44, 0.33), 0.9)                    # shadowed panel joints of the precast grid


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
    line, z up. Q0/Q1: the inset-ring corners for mitred skin ends (only for main-ring edges)."""

    def __init__(s, p0, p1, q0=None, q1=None):
        s.p0, s.p1 = p0, p1
        du, dv = p1[0] - p0[0], p1[1] - p0[1]
        s.L = math.hypot(du, dv)
        s.d = (du / s.L, dv / s.L)
        s.e = (s.d[1], -s.d[0])                 # outward = right of travel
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

    def seg(s, mb, s0, s1, z0, z1, m=TAN):
        """solid skin piece from the outer line to the inset line, mitred at the edge ends."""
        o0, o1 = s.uv(s0, 0), s.uv(s1, 0)
        i0 = s.q0 if (s0 <= 1e-6 and s.q0) else s.uv(s0, -D)
        i1 = s.q1 if (s1 >= s.L - 1e-6 and s.q1) else s.uv(s1, -D)
        ring = [o0, o1, i1, i0]
        mb.hexa([W(*p, z0) for p in ring] + [W(*p, z1) for p in ring], m)

    def box(s, mb, s0, s1, t0, t1, z0, z1, m, skip=()):
        ring = [s.uv(s0, t1), s.uv(s1, t1), s.uv(s1, t0), s.uv(s0, t0)]
        mb.hexa([W(*p, z0) for p in ring] + [W(*p, z1) for p in ring], m, skip)

    def quad(s, mb, s0, s1, z0, z1, t, m):
        """single quad facing outward at offset t."""
        mb.poly([s.P(s0, t, z0), s.P(s1, t, z0), s.P(s1, t, z1), s.P(s0, t, z1)], m)


N = len(RING)
INS = MS["inset"](RING, D)
EDGES = [Edge(RING[i], RING[(i + 1) % N], INS[i], INS[(i + 1) % N]) for i in range(N)]

# ------------------------------------------------------------------ massing edits
# 1. main block inset by D (the skins below restore the lidar line; the parapet ring stays on it)
old = bpy.data.objects["M_Main"]
_me = old.data
bpy.data.objects.remove(old, do_unlink=True)
bpy.data.meshes.remove(_me)
MS["prism"]("M_Main", INS, ZG, Z_ROOF, TAN, ROOF)

# 2. Fifth Ave entrance slot: the doors and the balcony glazing sit 1.3 m back under a precast canopy (Street View)
V_REC, Z_CAN = 223.90, 9.60
old = bpy.data.objects["M_EntrySlotN"]
_me = old.data
bpy.data.objects.remove(old, do_unlink=True)
bpy.data.meshes.remove(_me)
u0s, u1s, v0s, uns, vns = MS["SLOT"]
MS["prism"]("M_EntrySlotN", [(u0s, vns), (uns, vns), (uns, v0s), (u1s, v0s), (u1s, V_REC), (u0s, V_REC)],
            ZG, Z_SLOT, TAN, ROOF)
MS["prism"]("M_EntryCanopyN", MS["rect"](u0s, u1s, V_REC, MS["V_N"]), Z_CAN, Z_SLOT, TAN, ROOF)


# 3. dishes: the flat discs become shallow paraboloid shells (same centre, normal and radius; lidar fit in massing.py)
def paraboloid(name, centre, normal, r, seg=16, rings=(0.38, 0.72, 1.0), depth_k=0.17, thick=0.08):
    cu, cv, cz = centre
    nu, nv, nz = normal
    L = math.sqrt(nu * nu + nv * nv + nz * nz)
    nu, nv, nz = nu / L, nv / L, nz / L
    au, av = -nv, nu
    la = math.hypot(au, av)
    au, av, az = au / la, av / la, 0.0
    bu, bv, bz = nv * az - nz * av, nz * au - nu * az, nu * av - nv * au
    depth = r * depth_k

    def pt(rho, th, off):
        h = depth * (rho / r) ** 2 - depth / 2 + off
        return (cu + rho * (math.cos(th) * au + math.sin(th) * bu) + h * nu,
                cv + rho * (math.cos(th) * av + math.sin(th) * bv) + h * nv,
                cz + rho * (math.cos(th) * az + math.sin(th) * bz) + h * nz)

    V, F = [], []
    for off in (0.0, -thick):
        base = len(V)
        V.append(pt(0, 0, off))
        for k in rings:
            for j in range(seg):
                V.append(pt(r * k, 2 * math.pi * j / seg, off))
        for j in range(seg):
            jn = (j + 1) % seg
            F.append([base, base + 1 + j, base + 1 + jn])
        for ri in range(len(rings) - 1):
            a0, a1 = base + 1 + ri * seg, base + 1 + (ri + 1) * seg
            for j in range(seg):
                jn = (j + 1) % seg
                F.append([a0 + j, a1 + j, a1 + jn, a0 + jn])
    half = len(V) // 2
    rim0, rim1 = 1 + (len(rings) - 1) * seg, half + 1 + (len(rings) - 1) * seg
    for j in range(seg):
        jn = (j + 1) % seg
        F.append([rim0 + j, rim1 + j, rim1 + jn, rim0 + jn])
    ob = MS["add_mesh"](name, [W(*p) for p in V], F, [WHITE])
    # feed: three struts from the rim to a feed horn on the dish axis
    feed = (cu + nu * r * 0.62, cv + nv * r * 0.62, cz + nz * r * 0.62)
    return ob, feed, [pt(r * 0.97, th, -0.02) for th in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]


DISH_FEEDS = []
for nm, cen, nrm, r in MS["DISHES"]:
    old = bpy.data.objects[nm]
    _me = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    bpy.data.meshes.remove(_me)
    DISH_FEEDS.append(paraboloid(nm, cen, nrm, r)[1:])

# 4. the long N-S penthouse M_PenthouseMidE reads light grey metal from above (review defect 7)
_pm = bpy.data.objects["M_PenthouseMidE"].data
for _k in range(len(_pm.materials)):
    _pm.materials[_k] = bpy.data.materials["MAT_MetalPanel"]

# ------------------------------------------------------------------ collections
C_N, C_S, C_E, C_W = coll("FACADE_N"), coll("FACADE_S"), coll("FACADE_E"), coll("FACADE_W")
C_ROOF = coll("ROOFS")
C_WIN = coll("WINDOW_DETAIL", collide=False)
C_JOINT = coll("JOINT_DETAIL", collide=False)
C_SIGN = coll("SIGN_DETAIL", collide=False)
SIDE_C = {"N": C_N, "S": C_S, "E": C_E, "W": C_W}
SKIN = {k: MB(f"F_Skin{k}", c) for k, c in SIDE_C.items()}
GLZ = {k: MB(f"F_Glass{k}", c) for k, c in SIDE_C.items()}
FRAME = MB("D_Frames", C_WIN, collide=False)
JOINTS = MB("D_Joints", C_JOINT, collide=False)
ROOFD = MB("R_RoofDetail", C_ROOF)
ROOFX = MB("R_RoofFittings", C_ROOF)          # louvres, grilles, dish feeds (collide: they sit on the roof)

# ------------------------------------------------------------------ main-ring facades
# windowed faces (Street View 2016/2022/2026: the Fifth Ave face of the NW pavilion and every face inside the notches;
# W faces of the pavilions are blank). Edge 4 (S face of the SE block) is blank tan precast (review: Google 3D from
# the S) except two small stacked windows near its E end (SMALL_WIN; size low-confidence).
WIN_EDGES = {0: None, 22: None, 24: None, 25: None, 26: None, 28: None, 29: None, 30: None,
             32: None, 33: None, 34: None}
# skin bases above the lower blocks / the slot (pieces: (s0, s1, z0)); default from ZG
Z0 = {10: [(0.0, 4.54, ZG), (4.54, None, Z_E11)], 11: Z_E11, 12: Z_E13, 13: Z_E13,
      14: [(0.0, 18.07, Z_E13), (18.07, None, ZG)], 18: Z_SLOT, 19: Z_SLOT, 20: Z_SLOT}
VEST = MS["VESTIBULE"]   # u0, u1, v0, v1, ztop
# small punched windows on otherwise blank faces: edge -> [(s0, s1, sill, head)] (edge 4 starts at u 64.6)
SMALL_WIN = {4: [(90.5 - 64.6, 91.7 - 64.6, 8.30, 9.50), (90.5 - 64.6, 91.7 - 64.6, 11.80, 13.00)]}


def in_vestibule(u, v, z):
    return VEST[0] - 0.05 <= u <= VEST[1] + 0.05 and VEST[2] - 0.05 <= v <= VEST[3] + 0.05 and z < VEST[4] + 0.3


def window_layout(L):
    n = max(1, round(L / 3.1))
    w = (L - 2 * END_PIER - (n - 1) * PIER) / n
    return [(END_PIER + k * (w + PIER), END_PIER + k * (w + PIER) + w) for k in range(n)]


def window(e, side, a, b, z0, z1):
    """glass 0.22 m behind the outer face, dark frame and a centre mullion (Street View: single wide lights)."""
    tg = -D + 0.08
    e.quad(GLZ[side], a, b, z0, z1, tg, GLASS)
    fw, t0, t1 = 0.06, tg - 0.03, tg + 0.05
    e.box(FRAME, a, b, t0, t1, z0, z0 + fw, DARK)
    e.box(FRAME, a, b, t0, t1, z1 - fw, z1, DARK)
    e.box(FRAME, a, a + fw, t0, t1, z0 + fw, z1 - fw, DARK)
    e.box(FRAME, b - fw, b, t0, t1, z0 + fw, z1 - fw, DARK)
    if b - a > 1.6:
        m = (a + b) / 2
        e.box(FRAME, m - 0.03, m + 0.03, t0, t1, z0 + fw, z1 - fw, DARK)
    # sill: precast ledge flush with the spandrel, sloped top not modelled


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


def joints(e, s_a, s_b, z0, ztop, stagger=0.0, holes=()):
    """panel grid on a blank face: horizontal joints every 2.2 m down from ztop, staggered verticals every 1.5 m.
    holes: (s0, s1, z0, z1) openings the joints stop at."""
    glo = min(e.grade(sa, 0.8) for sa in [s_a + k * (s_b - s_a) / 8 for k in range(9)])
    zlo = max(z0, glo - 0.15)
    t = 0.008
    levels = [ztop]
    while levels[-1] - 2.2 > zlo + 0.4:
        levels.append(levels[-1] - 2.2)
    for zh in levels[1:]:
        hs = [(h[0] - 0.08, h[1] + 0.08) for h in holes if h[2] - 0.1 < zh < h[3] + 0.1]
        for a, b in _cut(s_a, s_b, hs):
            e.quad(JOINTS, a, b, zh - 0.015, zh + 0.015, t, JOINT)
    levels.append(zlo)
    for k in range(len(levels) - 1):
        zt, zb = levels[k] - (0.015 if k else 0.0), levels[k + 1] + 0.015
        if zt - zb < 0.3:
            continue
        sa = s_a + 1.5 - (0.75 if (k + stagger) % 2 else 0.0)
        while sa < s_b - 0.3:
            hs = [(h[2] - 0.08, h[3] + 0.08) for h in holes if h[0] - 0.1 < sa < h[1] + 0.1]
            for za, zb2 in _cut(zb, zt, hs):
                e.quad(JOINTS, sa - 0.015, sa + 0.015, za, zb2, t, JOINT)
            sa += 1.5


n_win = 0
for i, e in enumerate(EDGES):
    side = e.side()
    sk = SKIN[side]
    z0spec = Z0.get(i, ZG)
    pieces = [(a, e.L if b is None else b, z) for a, b, z in z0spec] if isinstance(z0spec, list) else [(0.0, e.L, z0spec)]
    if i not in WIN_EDGES:
        holes = SMALL_WIN.get(i, [])
        for a, b, z0 in pieces:
            if not holes:
                e.seg(sk, a, b, z0, Z_SKIN)
            else:                                        # horizontal bands, cut around each small window
                zs = sorted({z0, Z_SKIN} | {h[2] for h in holes} | {h[3] for h in holes})
                for za, zb in zip(zs, zs[1:]):
                    hs = [(h[0], h[1]) for h in holes if h[2] <= za and zb <= h[3]]
                    for sa0, sa1 in _cut(a, b, hs):
                        e.seg(sk, sa0, sa1, za, zb)
            joints(e, a, b, z0, Z_SKIN, stagger=i, holes=holes)
        for h in holes:
            window(e, side, h[0], h[1], h[2], h[3])
            n_win += 1
        continue
    # windowed: rows per floor; a window is dropped where the grade or the notch vestibule is in the way
    span = WIN_EDGES[i] or (0.0, e.L)
    lay = [(span[0] + a, span[0] + b) for a, b in window_layout(span[1] - span[0])]
    rows = []
    for F in FLOORS:
        zs, zh = F + SILL, F + HEAD
        opens = []
        for a, b in lay:
            m = (a + b) / 2
            g = max(e.grade(a), e.grade(m), e.grade(b))
            g = max([g] + [gz_bl(*G(*e.uv(sa, tt))) for sa in (a, b) for tt in (0.0, 0.5)])
            u, v = e.uv(m, 0.5)
            if zs < g + 0.25 or in_vestibule(u, v, zs):
                continue
            opens.append((a, b))
        rows.append((zs, zh, opens))
    z0 = pieces[0][2]
    zc = z0
    for zs, zh, opens in rows:
        if not opens:
            continue
        e.seg(sk, 0.0, e.L, zc, zs)                       # spandrel / base below the band
        cur = 0.0
        for a, b in opens:
            e.seg(sk, cur, a, zs, zh)                      # pier
            window(e, side, a, b, zs, zh)
            n_win += 1
            cur = b
        e.seg(sk, cur, e.L, zs, zh)
        zc = zh
    e.seg(sk, 0.0, e.L, zc, Z_SKIN)                      # top spandrel up to the parapet
    if span != (0.0, e.L):                               # the blank rest of a partly windowed face
        joints(e, span[1] + 0.3, e.L, z0, Z_SKIN, stagger=i)

# ------------------------------------------------------------------ Fifth Ave entrance (slot u 60.5-64.5)
sl = Edge((u1s, V_REC), (u0s, V_REC))                  # recessed glazing line, facing N
gS = sl.grade(2.0, 2.0)                                # walk grade ~4.0
Z_BAL = 7.30
# ground storey: glazed entrance (pair of doors in the middle, sidelights), dark frames
sl.quad(GLZ["N"], 0.0, sl.L, gS - 0.2, Z_BAL - 0.25, 0.02, GLASS)
for sa in (0.0, 1.0, 1.55, 2.45, 3.0, sl.L - 0.08):
    sl.box(FRAME, sa, sa + 0.08, 0.0, 0.10, gS, Z_BAL - 0.25, DARK)
sl.box(FRAME, 0.0, sl.L, 0.0, 0.10, gS + 2.35, gS + 2.45, DARK)      # door head / transom bar
sl.box(FRAME, 0.0, sl.L, 0.0, 0.10, Z_BAL - 0.33, Z_BAL - 0.25, DARK)
sl.box(SKIN["N"], 0.0, sl.L, 0.0, 1.30, Z_BAL - 0.25, Z_BAL, TAN)     # balcony slab out to the face
# upper storey: glazing behind the balcony; light solid balustrade panel under a top rail (Street View Sep 2026)
sl.quad(GLZ["N"], 0.0, sl.L, Z_BAL, Z_CAN, 0.02, GLASS)
for sa in (0.0, 1.32, 2.64, sl.L - 0.08):
    sl.box(FRAME, sa, sa + 0.08, 0.0, 0.10, Z_BAL, Z_CAN, DARK)
sl.box(FRAME, 0.05, sl.L - 0.05, 1.16, 1.25, Z_BAL + 1.02, Z_BAL + 1.08, DARK)
sl.box(FRAME, 0.06, sl.L - 0.06, 1.195, 1.215, Z_BAL + 0.10, Z_BAL + 1.00, TAN)

# ------------------------------------------------------------------ notch N3 vestibule (W lot entrance, top 3.85)
for ve in (Edge((VEST[0], VEST[3]), (VEST[0], VEST[2])), Edge((VEST[1], VEST[3]), (VEST[0], VEST[3]))):
    gv = ve.grade(ve.L / 2, 1.0)
    zt = VEST[4] - 0.65
    side = ve.side()
    ve.quad(GLZ[side], 0.25, ve.L - 0.25, gv, zt, 0.02, GLASS)
    nb = max(2, round((ve.L - 0.5) / 1.2))
    for k in range(nb + 1):
        sa = 0.25 + k * (ve.L - 0.5) / nb
        ve.box(FRAME, sa - 0.04, sa + 0.04, 0.0, 0.10, gv, zt, DARK)
    ve.box(FRAME, 0.25, ve.L - 0.25, 0.0, 0.10, zt - 0.08, zt, DARK)
    ve.box(FRAME, 0.25, ve.L - 0.25, 0.0, 0.10, gv + 2.2, gv + 2.28, DARK)
    joints(ve, 0.0, ve.L, zt, VEST[4])

# ------------------------------------------------------------------ lower E blocks, shaft: doors and the panel grid
e11 = Edge((MS["U_E11_E"], MS["V_E_3"]), (MS["U_E11_E"], MS["V_E11_N"]))              # E11 E face (u 85.35)
e13 = Edge((MS["U_E13_E"], MS["V_E11_N"]), (MS["U_E13_E"], MS["V_E13_N"]))            # E13 E face (u 87.57)
e13s = Edge((MS["U_E11_E"], MS["V_E11_N"]), (MS["U_E13_E"], MS["V_E11_N"]))           # E13 S face beside E11
e13s_hi = Edge((MS["U_E11_W"], MS["V_E11_N"]), (MS["U_E11_E"], MS["V_E11_N"]))        # E13 S face above E11
for ee, z0, ztop, st in ((e11, ZG, Z_E11, 0), (e13, ZG, Z_E13, 1), (e13s, ZG, Z_E13, 0), (e13s_hi, Z_E11, Z_E13, 0)):
    joints(ee, 0.0, ee.L, z0, ztop - 0.3, stagger=st)
    ee.box(SKIN[ee.side()], 0.0, ee.L, 0.0, 0.04, ztop - 0.3, ztop + 0.05, TAN, skip=("D",))   # coping band
# E13: loading opening under a precast lintel (Street View Nov 2020), v 194.1-199.1
g13 = e13.grade(8.5, 2.0)
e13.box(SKIN["E"], 6.0, 11.0, 0.0, 0.03, g13 - 0.2, g13 + 3.4, DARK)
for k in range(1, 12):
    zz = g13 + k * 0.28
    e13.box(FRAME, 6.05, 10.95, 0.03, 0.05, zz - 0.02, zz, DARK)              # roll-door slats
e13.box(SKIN["E"], 5.6, 11.4, 0.0, 0.75, g13 + 3.4, g13 + 4.0, TAN)          # lintel / canopy beam
# E11: steel personnel door at the E drive
g11 = e11.grade(4.5, 1.5)
e11.box(SKIN["E"], 4.0, 5.0, 0.0, 0.04, g11 - 0.1, g11 + 2.2, DARK)
e11.box(FRAME, 3.92, 5.08, 0.0, 0.06, g11 + 2.2, g11 + 2.3, DARK)
# S court (open-sky recess in the S face): steel door in its back wall (ring edge 2)
er = EDGES[2]
gr = er.grade(1.8, 1.0)
er.box(SKIN["S"], 1.3, 2.3, 0.0, 0.04, gr - 0.1, gr + 2.2, DARK)

# ------------------------------------------------------------------ roofs: penthouse louvres, unit grilles, dish feeds
RB = {nm: (u0, u1, v0, v1, zt) for nm, u0, u1, v0, v1, zt in MS["ROOF_BOXES"]}


def rect_edges(u0, u1, v0, v1):
    return {"S": Edge((u0, v0), (u1, v0)), "E": Edge((u1, v0), (u1, v1)), "N": Edge((u1, v1), (u0, v1)),
            "W": Edge((u0, v1), (u0, v0))}


for nm, face in (("M_PenthouseS", "W"), ("M_PenthouseMid", "W"), ("M_PenthouseMidE", "E"), ("M_StairTowerN", "W")):
    u0, u1, v0, v1, zt = RB[nm]
    ee = rect_edges(u0, u1, v0, v1)[face]
    m = ee.L / 2
    ee.box(ROOFX, m - 0.9, m + 0.9, 0.0, 0.06, Z_ROOF + 1.2, Z_ROOF + 2.4, DARK)          # louvre
    for k in range(1, 6):
        zz = Z_ROOF + 1.2 + k * 0.2
        ee.box(ROOFX, m - 0.85, m + 0.85, 0.06, 0.10, zz - 0.03, zz, DARK)
    ee.box(SKIN[face], 0.0, ee.L, 0.0, 0.03, zt - 0.35, zt + 0.03, METAL if nm == "M_PenthouseMidE" else TAN,
           skip=("D",))                                                                     # coping band
    if nm != "M_StairTowerN":
        de = rect_edges(u0, u1, v0, v1)["N" if nm == "M_PenthouseS" else "S"]
        de.box(ROOFX, de.L / 2 - 0.45, de.L / 2 + 0.45, 0.0, 0.04, Z_ROOF, Z_ROOF + 2.1, DARK)   # roof door
for nm in ("M_UnitP5", "M_UnitP6", "M_UnitB7", "M_UnitB8"):
    u0, u1, v0, v1, zt = RB[nm]
    for ee in rect_edges(u0, u1, v0, v1).values():
        ee.quad(ROOFX, 0.15, ee.L - 0.15, zt - 0.75, zt - 0.2, 0.01, DARK)                  # intake grille band
        ee.box(ROOFD, 0.0, ee.L, 0.0, 0.04, Z_ROOF - 0.05, Z_ROOF + 0.25, METAL, skip=("D",))  # curb
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    ROOFD.hexa([W(cu - 0.6, cv - 0.6, zt), W(cu + 0.6, cv - 0.6, zt), W(cu + 0.6, cv + 0.6, zt),
                W(cu - 0.6, cv + 0.6, zt)] + [W(cu - 0.6, cv - 0.6, zt + 0.35), W(cu + 0.6, cv - 0.6, zt + 0.35),
                                              W(cu + 0.6, cv + 0.6, zt + 0.35), W(cu - 0.6, cv + 0.6, zt + 0.35)],
               METAL, skip=("D",))                                                         # fan housing


def strut(mb, a, b, w, m):
    """square bar from a to b (grid uvz), w wide."""
    ax = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    L = math.sqrt(sum(c * c for c in ax))
    ax = tuple(c / L for c in ax)
    ref = (0, 0, 1) if abs(ax[2]) < 0.9 else (1, 0, 0)
    p = (ax[1] * ref[2] - ax[2] * ref[1], ax[2] * ref[0] - ax[0] * ref[2], ax[0] * ref[1] - ax[1] * ref[0])
    lp = math.sqrt(sum(c * c for c in p))
    p = tuple(c / lp * w / 2 for c in p)
    q = (ax[1] * p[2] - ax[2] * p[1], ax[2] * p[0] - ax[0] * p[2], ax[0] * p[1] - ax[1] * p[0])
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    P = [(o[0] + i * p[0] + j * q[0], o[1] + i * p[1] + j * q[1], o[2] + i * p[2] + j * q[2])
         for o in (a, b) for i, j in corners]
    mb.hexa([W(*c) for c in P], m)


for feed, rims in DISH_FEEDS:
    for rp in rims:
        strut(ROOFX, rp, feed, 0.07, METAL)
    f2 = (feed[0], feed[1], feed[2])
    strut(ROOFX, (f2[0], f2[1], f2[2] - 0.25), (f2[0], f2[1], f2[2] + 0.25), 0.32, WHITE)       # feed horn

# skylights (satellite top-down): two clusters of 2 x 4 on the S roof, ~1 m curbs, glazed tops ~14.8
for v0c in (160.0, 172.0):
    for vc in (v0c + 0.5, v0c + 2.0):
        for uc in (72.5, 75.8, 79.2, 82.5):
            u0, u1, v0, v1 = uc - 0.5, uc + 0.5, vc - 0.5, vc + 0.5
            ROOFD.hexa([W(u0, v0, Z_ROOF - 0.05), W(u1, v0, Z_ROOF - 0.05), W(u1, v1, Z_ROOF - 0.05),
                        W(u0, v1, Z_ROOF - 0.05), W(u0, v0, 14.62), W(u1, v0, 14.62), W(u1, v1, 14.62),
                        W(u0, v1, 14.62)], METAL, skip=("D",))                             # curb
            a0, a1, b0, b1 = u0 + 0.06, u1 - 0.06, v0 + 0.06, v1 - 0.06
            ROOFD.hexa([W(a0, b0, 14.60), W(a1, b0, 14.60), W(a1, b1, 14.60), W(a0, b1, 14.60),
                        W(a0, b0, 14.80), W(a1, b0, 14.80), W(a1, b1, 14.80), W(a0, b1, 14.80)],
                       GLASS, skip=("D",))                                                 # glazed top
# rooftop unit on the P-W3 pavilion (DSM top ~15.2)
rect_edges(51.0, 54.0, 201.0, 204.0)["S"].box(ROOFD, 0.0, 3.0, -3.0, 0.0, Z_ROOF - 0.05, 15.2, METAL, skip=("D",))
# internal parapet on the SE roof (u ~90, top 14.55) and the box E of it (top 14.9)
rect_edges(89.85, 90.15, 155.0, 173.55)["S"].box(ROOFD, 0.0, 0.30, -18.55, 0.0, Z_ROOF - 0.05, 14.55, TAN,
                                                 skip=("D",))
rect_edges(94.0, 95.79, 161.0, 169.0)["S"].box(ROOFD, 0.0, 1.79, -8.0, 0.0, Z_ROOF - 0.05, 14.90, METAL, skip=("D",))
# two small dishes (~1.5 m) near the S parapet, facing the geostationary arc like the big ones
for k, (du, dv) in enumerate(((72.0, 158.0), (86.5, 159.0))):
    nrm = (-0.45, -0.65, 0.62)
    cen = (du, dv, Z_ROOF + 1.05)
    _, feed, rims = paraboloid(f"M_DishSmall{k + 1}", cen, nrm, 0.75, seg=12, rings=(0.5, 1.0), thick=0.04)
    strut(ROOFX, (du + 0.13, dv + 0.19, Z_ROOF - 0.05), (du + 0.13, dv + 0.19, cen[2] - 0.05), 0.12, METAL)   # post
    strut(ROOFX, rims[0], feed, 0.04, METAL)
    strut(ROOFX, (feed[0], feed[1], feed[2] - 0.08), (feed[0], feed[1], feed[2] + 0.08), 0.12, WHITE)

# ------------------------------------------------------------------ signs: blue Q roundel over the WQED wordmark
# Panels in the wall colour, 1-6 cm proud (clear of the 8 mm joints); the runtime draws the wording (style for data/signs.json in NOTES.md).
SIGNS = [
    (EDGES[16], 4.70, "Studio box N face, near its E end (Street View Fifth Ave Sep 2026; E drive Nov 2020)"),
    (EDGES[23], 2.60, "NW pavilion W face, near its N corner (photo sphere Dec 2016, Street View Sep 2022)"),
]
n_sign = 0
for e, sc, src in SIGNS:
    for text, w, z0, z1 in (("Q", 2.3, 11.75, 14.05), ("WQED", 3.0, 10.80, 11.65)):
        n_sign += 1
        mb = MB(f"SIGN_{n_sign}", C_SIGN, collide=False)
        e.box(mb, sc - w / 2, sc + w / 2, 0.01, 0.06, z0, z1, TAN)
        ob = mb.build()
        ob["text"] = text
        ob["source"] = src

for mb in list(SKIN.values()) + list(GLZ.values()) + [FRAME, JOINTS, ROOFD, ROOFX]:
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


print("UVS", box_uvs(), "WINDOWS", n_win, "SIGNS", n_sign)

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
