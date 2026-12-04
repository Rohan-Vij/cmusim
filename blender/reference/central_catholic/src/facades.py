"""Central Catholic High School (main building, 1927) PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/central_catholic.blend \
        --python blender/reference/central_catholic/src/facades.py

1. re-runs massing.py in-process (no save), so the massing is always fresh,
2. insets the skinned massing faces by the reveal depth (D = 0.30 m; the portal front 0.6 m, porch fronts 0.4 m)
   so every opening gets real reveals, with each eave vertex lifted back onto its lidar roof plane,
3. rebuilds CENTRAL_CATHOLIC_FACADE_<SIDE>, _ROOFS, _WINDOW_DETAIL and _TRIM_DETAIL, 4. box UVs, saves.

Frame: plan frame G of massing.py (TH = 5.1 deg; u ENE along Fifth Ave, v NNW, +v = the Fifth Ave front). Each wall
is a local frame (u along the wall, w outward, z up), w = 0 on the lidar wall line.

Imagery (reference only, nothing saved or traced): Street View Sep 2026 on Fifth Ave at the portal (h 175 / 235),
Street View Nov 2020 at the W end (h 85), a Dec 2016 photosphere at Fifth / the E lot (h 215), and the massing pass's
Google 3D obliques (NOTES.md). Heights are scaled from the head-on Fifth Ave view between the coping (lidar 23.0-23.1)
and the front lawn (DEM 4.0-5.5), 0.066 m/px; pier lines are lidar returns proud of the N wall (src: NOTES "Facades").
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/central_catholic/src"
PARENT = "CENTRAL_CATHOLIC"
PFX = PARENT + "_"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
MAIN, TOWER, TROOF, WING = NS["MAIN"], NS["TOWER"], NS["TROOF"], NS["WING"]
TURRETS, TUR_R, TUR_TOP, TUR_APEX = NS["TURRETS"], NS["TUR_R"], NS["TUR_TOP"], NS["TUR_APEX"]
AXIS_U, AXIS_V = NS["AXIS_U"], NS["AXIS_V"]
GABLE_T, GABLE_APEX = NS["GABLE_T"], NS["GABLE_APEX"]
WING_UC = NS["WING_UC"]
DZ, X0, Y0, CELL, NXD, NYD = NS["DZ"], NS["X0"], NS["Y0"], NS["CELL"], NS["NX"], NS["NY"]

D = 0.30                                   # masonry reveal depth (skin thickness) of the skinned walls
SLOPE_MAIN = (MAIN["ridge"] - MAIN["eave"]) / (MAIN["vr"] - MAIN["v0"])          # 0.495
SLOPE_WING = (WING["ridge"] - WING["eave"]) / (WING_UC - WING["u0"])            # 0.507
EAVE_MAIN = MAIN["eave"] + SLOPE_MAIN * D                                         # skin top on the long walls
EAVE_WING = WING["eave"] + SLOPE_WING * D
Z_GABLE_FOOT = MAIN["eave"] - 1.0                                                 # M_GableW/E bottom
Z_WGABLE_FOOT = WING["eave"] - 1.0                                                # M_WingGableS bottom


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


def gz(x, y):
    i = min(max(int(round((x - X0) / CELL)), 0), NXD - 1)
    j = min(max(int(round((y - Y0) / CELL)), 0), NYD - 1)
    return float(DZ[j, i])


# ------------------------------------------------------------------ materials (8 = the pack's mesh budget)
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


BRICK, SLATE, LIME, DARK = "MAT_BrickRed", "MAT_Slate", "MAT_Limestone", "MAT_MetalGrey"
GLASS, WHITE, BLUE, COPPER = "MAT_Glass", "MAT_WhiteMetal", "MAT_SpandrelGlassBlue", "MAT_CopperRoof"
mat(DARK, (0.17, 0.18, 0.19), 0.5, 0.4)                       # lantern / spire sheet metal, doors, louvres (dark)
mat(GLASS, (0.10, 0.14, 0.18), 0.06, 0.25, cull=False)        # punched windows (shared values)
mat(WHITE, (0.88, 0.88, 0.86), 0.45, 0.3)                     # white sash / frames (Street View)
mat(BLUE, (0.13, 0.22, 0.46), 0.35, 0.1)                      # blue diaper spandrel panels between floors (opaque)
mat(COPPER, (0.08, 0.30, 0.22), 0.55, 0.3)                    # green copper ridge / hip caps (shared values)


# ------------------------------------------------------------------ mesh builder (wall-local (u, w, z))
def V(u, w, z):
    return Vector((u, -w, z))


class MB:
    def __init__(s, mapf=V):
        s.v, s.f, s.m, s.mats = [], [], [], []
        s.mapf = mapf

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [s.mapf(*p) for p in pts]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        N = s.mapf(c[0] + 0.01 * nrm[0], c[1] + 0.01 * nrm[1], c[2] + 0.01 * nrm[2]) - s.mapf(*c)
        cr = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            cr += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if cr.length < 1e-10:
            return
        if cr.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and abs(w1 - w0) > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def prism(s, ring, z0, z1, m, top=True, bottom=False, m_top=None):
        """Vertical prism over a CCW (u, w) ring (local), outward side faces."""
        n = len(ring)
        cu = sum(p[0] for p in ring) / n
        cw = sum(p[1] for p in ring) / n
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            mu, mw = (a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cw
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mu, mw, 0), m)
        if top:
            s.face([(p[0], p[1], z1) for p in ring], (0, 0, 1), m_top or m)
        if bottom:
            s.face([(p[0], p[1], z0) for p in ring], (0, 0, -1), m)

    def cone(s, ring, z0, apex, m):
        n = len(ring)
        cu = sum(p[0] for p in ring) / n
        cw = sum(p[1] for p in ring) / n
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            mu, mw = (a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cw
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (cu, cw, apex)], (mu, mw, 0.3), m)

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
        box_uv(me)
        return me


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (object space)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def ngon_l(cu, cw, r, n, rot=0.0):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cw + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


# ------------------------------------------------------------------ arch heads
ARCN = 12


def head_rise(a, b, head):
    if head is None:
        return 0.0
    s = b - a
    if head[0] == "round":
        return s / 2
    if head[0] == "pointed":
        R = head[1] * s
        return R * math.sin(math.acos((s / 2 - R) / R))
    return head[1]                                          # tudor: given rise


def prof(a, b, zsp, head, n=ARCN):
    """Head outline from the left springer (a, zsp) over the crown to the right springer (b, zsp)."""
    if head is None:
        return [(a, zsp), (b, zsp)]
    s, m = b - a, (a + b) / 2
    kind = head[0]
    if kind == "round":
        r = s / 2
        return [(m + r * math.cos(math.pi - math.pi * i / n), zsp + r * math.sin(math.pi - math.pi * i / n))
                for i in range(n + 1)]
    h = n // 2
    if kind == "pointed":                                   # two-centred: R = k * span, centres on the springline
        R = head[1] * s
        tc = math.acos((s / 2 - R) / R)
        left = [(a + R + R * math.cos(math.pi - (math.pi - tc) * i / h), zsp + R * math.sin(math.pi - (math.pi - tc) * i / h))
                for i in range(h + 1)]
    else:                                                   # tudor (four-centred look): haunch quarter-ellipse + straight
        rise = head[1]
        ax, bz = s * 0.22, rise * 0.62
        k = h - 1
        left = [(a + ax * (1 - math.cos(1.2 * i / k)), zsp + bz * math.sin(1.2 * i / k)) for i in range(k + 1)]
        left.append((m, zsp + rise))
    right = [(2 * m - x, z) for x, z in reversed(left[:-1])]
    return left + right


def head_z(P, x):
    """z of a head outline P at x (P runs left to right)."""
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        if min(x0, x1) - 1e-6 <= x <= max(x0, x1) + 1e-6 and abs(x1 - x0) > 1e-9:
            return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return P[0][1]


def fans(mb, a, b, P, crown, w, m):
    """Masonry between a head outline P and its bounding rectangle top (crown), as fans from the two top corners."""
    if crown - P[0][1] < 1e-4:
        return
    ic = max(range(len(P)), key=lambda i: P[i][1])
    for i in range(ic):
        mb.face([(a, w, crown), (P[i][0], w, P[i][1]), (P[i + 1][0], w, P[i + 1][1])], (0, 1, 0), m)
    for i in range(ic, len(P) - 1):
        mb.face([(b, w, crown), (P[i][0], w, P[i][1]), (P[i + 1][0], w, P[i + 1][1])], (0, 1, 0), m)


def intrados(mb, P, um, zc, w0, w1, m):
    for p, q in zip(P, P[1:]):
        mu, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        mb.face([(p[0], w0, p[1]), (q[0], w0, q[1]), (q[0], w1, q[1]), (p[0], w1, p[1])], (um - mu, 0, zc - mz), m)


# ------------------------------------------------------------------ masonry skin with headed openings
def hole(a, b, za, zsp, head=None, **o):
    return dict(a=a, b=b, za=za, zsp=zsp, head=head, crown=zsp + head_rise(a, b, head), **o)


def skin(mb, ua, ub, z0, z1, holes, d=D, m=BRICK, jamb=LIME, sill=LIME, top_cap=None, end_caps=(False, False)):
    H = [h for h in holes if h["a"] >= ua - 1e-4 and h["b"] <= ub + 1e-4 and h["crown"] > z0 and h["za"] < z1]
    zs = sorted({z0, z1} | {max(h["za"], z0) for h in H} | {min(h["crown"], z1) for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h["a"], h["b"]) for h in H if h["za"] <= zm <= h["crown"])
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
    for h in H:
        a, b, za, zsp = h["a"], h["b"], h["za"], h["zsp"]
        jm = h.get("jamb", jamb)
        mb.face([(a, 0, za), (a, -d, za), (a, -d, zsp), (a, 0, zsp)], (1, 0, 0), jm)
        mb.face([(b, 0, za), (b, -d, za), (b, -d, zsp), (b, 0, zsp)], (-1, 0, 0), jm)
        mb.rect_z(a, b, 0, -d, za, 1, h.get("sill", sill))
        P = prof(a, b, zsp, h["head"])
        if h["head"] is None:
            mb.rect_z(a, b, 0, -d, zsp, -1, jm)
        else:
            fans(mb, a, b, P, h["crown"], 0.0, h.get("tymp", m))
            intrados(mb, P, (a + b) / 2, zsp, 0.0, -d, jm)
    mb.rect_z(ua, ub, 0, -d, z1, 1, top_cap or m)
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -d, z0), (ua, -d, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -d, z0), (ub, -d, z1), (ub, 0, z1)], (1, 0, 0), m)


def surround(mb, h, e, t, m, za=None):
    """Stone surround proud of the wall (to w = t): jamb strips e wide and a ring of the same head offset by e."""
    a, b, zsp, head = h["a"], h["b"], h["zsp"], h["head"]
    za = h["za"] if za is None else za
    mb.box(a - e, a, 0, t, za, zsp, m, "FTDLR")
    mb.box(b, b + e, 0, t, za, zsp, m, "FTDLR")
    if head is None:
        mb.box(a - e, b + e, 0, t, zsp, zsp + e, m, "FTDLR")
        return
    s = b - a
    if head[0] == "pointed":
        h2 = ("pointed", (head[1] * s + e) / (s + 2 * e))
    elif head[0] == "tudor":
        h2 = ("tudor", head[1] + e)
    else:
        h2 = head
    P1, P2 = prof(a, b, zsp, head), prof(a - e, b + e, zsp, h2)
    for i in range(len(P1) - 1):
        p, q, p2, q2 = P1[i], P1[i + 1], P2[i], P2[i + 1]
        mb.face([(p[0], t, p[1]), (q[0], t, q[1]), (q2[0], t, q2[1]), (p2[0], t, p2[1])], (0, 1, 0), m)
        mu, mz = (p2[0] + q2[0]) / 2, (p2[1] + q2[1]) / 2
        mb.face([(p2[0], 0, p2[1]), (q2[0], 0, q2[1]), (q2[0], t, q2[1]), (p2[0], t, p2[1])],
                (mu - (a + b) / 2, 0, mz - zsp), m)


# ------------------------------------------------------------------ walls (G-frame rectangle faces)
class Wall:
    def __init__(s, name, rect, side):
        u0, u1, v0, v1 = rect
        s.name, s.side, s.rect = name, side, rect
        p0, p1 = {"N": ((u1, v1), (u0, v1)), "S": ((u0, v0), (u1, v0)),
                  "E": ((u1, v0), (u1, v1)), "W": ((u0, v1), (u0, v0))}[side]
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.trim = MB(), MB()
        s.zz = []
        for k in range(int(s.L) + 2):
            p = s.M @ V(min(k + 0.5, s.L), 1.5, 0)
            s.zz.append(gz(p.x, p.y))
        s.zmin = min(s.zz)
        s.zbot = s.zmin - 1.0

    def u(s, g):
        u0, u1, v0, v1 = s.rect
        return {"N": u1 - g, "S": g - u0, "E": g - v0, "W": v1 - g}[s.side]

    def grade_at(s, u, half=0.0):
        ks = range(max(int(u - half), 0), min(int(u + half), len(s.zz) - 1) + 1)
        return max(s.zz[k] for k in ks)


COLLS = {}


def coll(key):
    name = PFX + key
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        COLLS[name] = c
    return COLLS[name]


def clear_colls():
    keep = {PFX + "MASSING"}
    for c in list(bpy.data.collections):
        if c.name.startswith(PFX) and c.name not in keep:
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
    for o in list(bpy.data.objects):
        if o.name.startswith(("SIGN_", "F_")) and not o.users_collection:
            bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, M, key, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


def finish(w, key):
    emit(f"F_{w.name}_Skin", w.mb, w.M, key)
    emit(f"F_{w.name}_Trim", w.trim, w.M, "TRIM_DETAIL", collide=False)


MODS = {}


def place(name, me, M, u, z, key="WINDOW_DETAIL"):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = M @ Matrix.Translation(V(u, 0, z))
    ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ window modules (hole-local: u 0..Wd, z 0 = sill)
GW = -0.22          # glass plane (inside the 0.30 reveal)


def gothic_module(Wd, H, head, lights=1, mw=0.0, mmat=LIME, zones=(), bars=(), glass=GLASS, frame=WHITE, gw=GW,
                  nose=True):
    """Window/door in a headed hole: one glass (or door) face over the opening, mullions run up into the head,
    opaque spandrel zones, horizontal bars, white frame strips at the jambs and sill, stone sill nose."""
    key = f"GOT_{Wd:.2f}_{H:.2f}_{head}_{lights}_{mw:.2f}_{mmat}_{zones}_{bars}_{glass}_{frame}_{gw}_{nose}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    P = prof(0, Wd, H, head)
    mb.face([(0, gw, 0), (Wd, gw, 0)] + [(x, gw, z) for x, z in reversed(P)], (0, 1, 0), glass)
    for z0, z1 in zones:
        z1 = min(z1, H)
        mb.box(0.0, Wd, gw, gw + 0.04, z0, z1, BLUE, "FTD")
    fw = 0.06
    mb.box(0, fw, gw, gw + 0.07, 0, H, frame, "FR")
    mb.box(Wd - fw, Wd, gw, gw + 0.07, 0, H, frame, "FL")
    mb.box(0, Wd, gw, gw + 0.07, 0, fw, frame, "FT")
    for zb in bars:
        mb.box(fw, Wd - fw, gw, gw + 0.06, zb - 0.035, zb + 0.035, frame, "FTD")
    for i in range(1, lights):
        x = Wd * i / lights
        ztop = head_z(P, x) if head else H
        mb.box(x - mw / 2, x + mw / 2, gw - 0.02, -0.05, 0, ztop - 0.01, mmat, "FLR")
    if head is not None:                                     # frame ring under the head
        Pi = [(x, z) for x, z in P]
        for p, q in zip(Pi, Pi[1:]):
            mb.face([(p[0], gw + 0.05, p[1]), (q[0], gw + 0.05, q[1]), (q[0], gw + 0.05, q[1] - fw),
                     (p[0], gw + 0.05, p[1] - fw)], (0, 1, 0), frame)
    if nose:
        mb.box(-0.06, Wd + 0.06, 0.0, 0.06, -0.10, 0.02, LIME, "FTDLR")
    me = mb.mesh(key[:60] + str(len(MODS)))
    MODS[key] = me
    return me


def paired_module(Wd, H, nl, mw, zones, bars, gw=GW):
    """Fifth Ave / Quad window strip: nl lites with round heads under a flat stone head, stone mullions, blue
    spandrel panels at the floor lines, white sash bars."""
    key = f"PAIR_{Wd:.2f}_{H:.2f}_{nl}_{mw}_{zones}_{bars}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    lw = (Wd - (nl - 1) * mw) / nl
    r = lw / 2
    zl = H - r
    wf = -0.08                                               # stone face of the heads / mullions
    for i in range(nl):
        x0 = i * (lw + mw)
        x1 = x0 + lw
        P = prof(x0, x1, zl, ("round",))
        mb.face([(x0, gw, 0), (x1, gw, 0)] + [(x, gw, z) for x, z in reversed(P)], (0, 1, 0), GLASS)
        fans(mb, x0, x1, P, H, wf, LIME)
        intrados(mb, P, (x0 + x1) / 2, zl, wf, gw, LIME)
        for z0, z1 in zones:
            mb.box(x0, x1, gw, gw + 0.04, z0, z1, BLUE, "FTD")
        mb.box(x0, x0 + 0.05, gw, gw + 0.07, 0, zl, WHITE, "FR")
        mb.box(x1 - 0.05, x1, gw, gw + 0.07, 0, zl, WHITE, "FL")
        mb.box(x0, x1, gw, gw + 0.07, 0, 0.06, WHITE, "FT")
        for zb in bars:
            mb.box(x0 + 0.05, x1 - 0.05, gw, gw + 0.06, zb - 0.035, zb + 0.035, WHITE, "FTD")
        mb.box((x0 + x1) / 2 - 0.025, (x0 + x1) / 2 + 0.025, gw, gw + 0.05, 0, zl, WHITE, "F")
        if i < nl - 1:
            mb.box(x1, x1 + mw, gw, wf, 0, H, LIME, "FLR")
    mb.box(-0.06, Wd + 0.06, 0.0, 0.07, -0.12, 0.02, LIME, "FTDLR")
    me = mb.mesh(f"PAIR_{len(MODS)}")
    MODS[key] = me
    return me


def door_module(Wd, H, head, leaves=2, gw=-0.26):
    """Dark panelled door leaves in a headed opening; the head (tympanum) is stone."""
    key = f"DOOR_{Wd:.2f}_{H:.2f}_{head}_{leaves}_{gw}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    P = prof(0, Wd, H, head)
    if head is not None:
        mb.face([(x, gw, z) for x, z in P], (0, 1, 0), LIME)
        mb.box(0, Wd, gw, gw + 0.06, H - 0.10, H, LIME, "FD")
    mb.rect_w(0, Wd, 0, H, gw, 1, DARK)
    lw = Wd / leaves
    for i in range(leaves):                                 # stiles / rails of each leaf
        x0, x1 = i * lw, (i + 1) * lw
        mb.box(x0 + 0.02, x0 + 0.10, gw, gw + 0.04, 0, H - 0.1, DARK, "FLR")
        mb.box(x1 - 0.10, x1 - 0.02, gw, gw + 0.04, 0, H - 0.1, DARK, "FLR")
        mb.box(x0 + 0.10, x1 - 0.10, gw, gw + 0.04, H * 0.48, H * 0.52, DARK, "FTD")
        mb.box(x0 + 0.18, x1 - 0.18, gw, gw + 0.03, H * 0.58, H * 0.80, GLASS, "F")   # door lights
    me = mb.mesh(f"DOOR_{len(MODS)}")
    MODS[key] = me
    return me


def win_in(w, h, me, tag):
    place(f"F_{w.name}_{tag}", me, w.M, h["a"], h["za"])


# ------------------------------------------------------------------ massing edits
def inset(name, rect, sides, d=D, eave=None, slope=0.0, eave_sides=""):
    """Push the given G-plane faces of a massing object in by d; eave vertices on eave_sides go back up onto their
    roof plane (z = eave + slope * d)."""
    o = bpy.data.objects.get(name)
    u0, u1, v0, v1 = rect
    for vx in o.data.vertices:
        gu, gv = G(vx.co.x, vx.co.y)
        nu, nv, lift = gu, gv, False
        if "N" in sides and abs(gv - v1) < 0.05:
            nv -= d
            lift |= "N" in eave_sides
        if "S" in sides and abs(gv - v0) < 0.05:
            nv += d
            lift |= "S" in eave_sides
        if "E" in sides and abs(gu - u1) < 0.05:
            nu -= d
            lift |= "E" in eave_sides
        if "W" in sides and abs(gu - u0) < 0.05:
            nu += d
            lift |= "W" in eave_sides
        vx.co.x, vx.co.y = W(nu, nv)
        if lift and eave is not None and abs(vx.co.z - eave) < 0.01:
            vx.co.z = eave + slope * d
    o.data.update()


MAINr = (MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"])
TOWr = (TOWER["u0"], TOWER["u1"], TOWER["v0"], TOWER["v1"])
WINGr = (WING["u0"], WING["u1"], WING["v0"], WING["v1"])
PORTr = (-11.30, -4.40, 220.40, 221.75)
VWr = (-46.10, MAIN["u0"] + 0.2, 207.00, 211.90)
VEr = (MAIN["u1"] - 0.2, 30.40, 207.30, 212.30)
PORT_D, PORCH_D = 0.60, 0.40

clear_colls()
inset("M_Main", MAINr, "NSWE", eave=MAIN["eave"], slope=SLOPE_MAIN, eave_sides="NS")
inset("M_Tower", TOWr, "NS")
inset("M_Wing", WINGr, "EWS", eave=WING["eave"], slope=SLOPE_WING, eave_sides="EW")
inset("M_Portal", PORTr, "N", d=PORT_D)
inset("M_VestW", VWr, "W", d=PORCH_D)
inset("M_VestE", VEr, "E", d=PORCH_D)

# ================================================================== levels (NOTES.md "Facades")
Z_STRIP0, Z_STRIP1 = 9.10, 20.50          # Fifth / Quad window strips: sill .. top of the round lite heads
SPAN_ZONES = ((12.00, 13.30), (16.30, 17.50))   # blue spandrels at the 2nd and 3rd floor lines
STRIP_W = 2.90
BASE_TOP = 7.60                            # raised-basement windows: round heads, crown 7.6
# window-strip centres (u): mid-points of the lidar pier returns (W half mirrored from the E half within 0.2 m)
BAYS_W = [-39.55, -35.15, -30.80, -26.35, -22.00, -17.65]
BAYS_E = [1.83, 6.20, 10.52, 14.97, 19.43, 23.80]
DOOR_Z = 7.10                              # portal threshold (top of the Fifth Ave steps)


def strip_holes(w, centres, base_sill):
    holes = []
    zones = tuple((round(a - Z_STRIP0, 3), round(b - Z_STRIP0, 3)) for a, b in SPAN_ZONES)
    H = Z_STRIP1 - Z_STRIP0
    lw = (STRIP_W - 0.30) / 2
    zl = H - lw / 2
    bars = (round(zones[0][0] / 2, 3), round((zones[0][1] + zones[1][0]) / 2, 3), round((zones[1][1] + zl) / 2, 3))
    me = paired_module(STRIP_W, H, 2, 0.30, zones, bars)
    for k, c in enumerate(centres):
        uc = w.u(c)
        h = hole(uc - STRIP_W / 2, uc + STRIP_W / 2, Z_STRIP0, Z_STRIP1)
        holes.append(h)
        win_in(w, h, me, f"Strip{k}")
        for j, du in enumerate((-0.75, 0.75)):                 # two raised-basement windows under each strip
            g = w.grade_at(uc + du, 0.5)
            sill = max(base_sill, g + 0.45)
            zsp = BASE_TOP - 0.45
            if zsp - sill < 0.8:
                continue
            hb = hole(uc + du - 0.45, uc + du + 0.45, sill, zsp, ("round",))
            holes.append(hb)
            win_in(w, hb, gothic_module(0.9, zsp - sill, ("round",), bars=(round((zsp - sill) / 2, 3),)),
                   f"Base{k}_{j}")
    return holes


def pier_caps(w, holes, ua, ub):
    """Stone weathering caps on the brick piers between the strips, a string course and the parapet coping."""
    strips = sorted((h["a"], h["b"]) for h in holes if h["za"] == Z_STRIP0)
    edges = [ua] + [x for s in strips for x in s] + [ub]
    for a, b in zip(edges[0::2], edges[1::2]):
        if b - a > 0.3:
            w.trim.box(a + 0.05, b - 0.05, 0, 0.14, Z_STRIP1 + 0.05, Z_STRIP1 + 0.60, LIME, "FTDLR")
    w.trim.box(ua, ub, 0, 0.06, Z_STRIP1 + 0.60, Z_STRIP1 + 0.75, LIME, "FTDLR")


def coping(w, ua, ub, z, back=0.45):
    w.trim.box(ua, ub, -back, 0.08, z - 0.03, z + 0.15, LIME, "FTDLR")


# ================================================================== N: Fifth Ave front
w = Wall("Main_N", MAINr, "N")
hs = strip_holes(w, BAYS_E + BAYS_W, 5.40)
segs = [(0.0, w.u(TOWER["u1"])), (w.u(TOWER["u0"]), w.L)]
for ua, ub in segs:
    skin(w.mb, ua, ub, w.zbot, EAVE_MAIN, hs, m=BRICK)
    pier_caps(w, [h for h in hs if ua <= h["a"] <= ub], ua, ub)
    coping(w, ua, ub, EAVE_MAIN)
finish(w, "FACADE_N")

# ================================================================== S: the Quad side (same 6 + 6 rhythm, NOTES)
w = Wall("Main_S", MAINr, "S")
hs = strip_holes(w, BAYS_W + BAYS_E, 4.00)                   # grade 2.5-2.8: taller basement windows
segs = [(0.0, w.u(TOWER["u0"])), (w.u(TOWER["u1"]), w.L)]
for ua, ub in segs:
    skin(w.mb, ua, ub, w.zbot, EAVE_MAIN, hs, m=BRICK)
    pier_caps(w, [h for h in hs if ua <= h["a"] <= ub], ua, ub)
    coping(w, ua, ub, EAVE_MAIN)
finish(w, "FACADE_S")


# ================================================================== tower fronts (N over the portal, S on the Quad)
def turret_gap(w, vface, vc):
    """wall-u range of a tower face left open between its two turrets."""
    dv = abs(vface - vc)
    du = math.sqrt(TUR_R ** 2 - dv ** 2)
    a, b = w.u(TURRETS["NW"][0] + du), w.u(TURRETS["NE"][0] - du)
    return min(a, b) - 0.02, max(a, b) + 0.02


def tower_face(side):
    w = Wall(f"Tower_{side}", TOWr, side)
    vface = TOWER["v1"] if side == "N" else TOWER["v0"]
    vc = TURRETS["NW"][1] if side == "N" else TURRETS["SW"][1]
    ua, ub = turret_gap(w, vface, vc)
    uc = w.u(AXIS_U)
    hw = 2.30                                                   # 4.6 m three-light window, drop-pointed head
    head = ("pointed", 0.75)
    crown = 22.20
    zsp = crown - head_rise(uc - hw, uc + hw, head)
    hw_ = hole(uc - hw, uc + hw, 12.00, zsp, head)
    holes = [hw_]
    zones = ((0.80, 1.60), (4.20, 5.00))
    win_in(w, hw_, gothic_module(2 * hw, zsp - 12.0, head, lights=3, mw=0.22, zones=zones,
                                 bars=(0.4, 2.9, 5.6), nose=False), "Window")
    surround(w.trim, hw_, 0.22, 0.10, LIME)
    if side == "S":                                             # Quad entrance under the window (assumed, NOTES)
        g = w.grade_at(uc, 1.2)
        hd = hole(uc - 1.1, uc + 1.1, g + 0.05, g + 2.65, ("pointed", 0.75))
        holes.append(hd)
        win_in(w, hd, door_module(2.2, 2.6, ("pointed", 0.75)), "Door")
        surround(w.trim, hd, 0.25, 0.10, LIME)
        w.mb.box(uc - 1.6, uc + 1.6, 0.0, 1.2, w.zbot, g + 0.05, LIME, "FTLR")      # threshold slab
    skin(w.mb, ua, ub, w.zbot, TOWER["top"], holes, m=BRICK)
    w.trim.box(ua, ub, -0.25, 0.10, TOWER["top"] - 0.25, TOWER["top"] + 0.08, LIME, "FTDLR")   # parapet coping
    w.trim.box(uc - 0.80, uc + 0.80, 0, 0.16, crown + 0.6, 26.55, LIME, "FTDLR")                 # shield panel
    w.trim.prism([(uc - 0.80, 0.0), (uc + 0.80, 0.0), (uc + 0.80, 0.16), (uc - 0.80, 0.16)], 26.55, 26.62, LIME)
    w.trim.box(uc - 0.35, uc + 0.35, 0.16, 0.24, crown + 1.1, crown + 1.9, LIME, "FTDLR")        # the shield
    w.trim.box(ua, ub, 0, 0.06, 23.00, 23.15, LIME, "FTDLR")                                      # string course
    finish(w, f"FACADE_{side}")
    return w


tower_face("N")
tower_face("S")

# ================================================================== the Fifth Ave portal (stone, recessed doors)
w = Wall("Portal", PORTr, "N")
uc = w.u(AXIS_U)
L = w.L
pd = hole(uc - 2.10, uc + 2.10, DOOR_Z, DOOR_Z + 3.00, ("tudor", 0.90))
skin(w.mb, 0, L, w.zbot, 12.20, [pd], d=PORT_D, m=LIME, jamb=LIME, sill=LIME, end_caps=(True, True))
# gable front 12.2 -> 14.6 with its raking tops back to the recessed massing gable
ap = 14.60
w.mb.face([(0, 0, 12.2), (L, 0, 12.2), (uc, 0, ap)], (0, 1, 0), LIME)
for (xa, za), (xb, zb) in (((0, 12.2), (uc, ap)), ((uc, ap), (L, 12.2))):
    w.mb.face([(xa, 0, za), (xb, 0, zb), (xb, -PORT_D, zb), (xa, -PORT_D, za)], (-(zb - za), 0, xb - xa), LIME)
# raking copings (slightly proud), pinnacled side buttresses, apex finial
for xa, za, xb, zb in ((-0.05, 12.15, uc, ap + 0.12), (uc, ap + 0.12, L + 0.05, 12.15)):
    t0, t1 = -0.05, 0.12
    w.trim.face([(xa, t1, za), (xb, t1, zb), (xb, t1, zb - 0.22), (xa, t1, za - 0.22)], (0, 1, 0), LIME)
    w.trim.face([(xa, t0, za), (xb, t0, zb), (xb, t1, zb), (xa, t1, za)], (-(zb - za), 0, xb - xa), LIME)
for pu in (0.38, L - 0.38):
    ring = ngon_l(pu, -0.05, 0.38, 8, math.pi / 8)
    w.trim.prism(ring, DOOR_Z, 13.30, LIME, top=False)
    w.trim.cone(ngon_l(pu, -0.05, 0.44, 8, math.pi / 8), 13.30, 14.20, LIME)
w.trim.cone(ngon_l(uc, -0.05, 0.22, 8, math.pi / 8), ap, ap + 0.75, LIME)
surround(w.trim, pd, 0.30, 0.08, LIME)
# doors: two pairs either side of a stone trumeau, tympanum above; the "A" label plate (Street View)
pm = MB()
gwd = -PORT_D + 0.04
x0, x1 = pd["a"], pd["b"]
P = prof(x0, x1, pd["zsp"], pd["head"])
pm.face([(x0, gwd, pd["zsp"] - 0.3)] + [(x, gwd, z) for x, z in P] + [(x1, gwd, pd["zsp"] - 0.3)],
        (0, 1, 0), LIME)
pm.box(x0, x1, gwd, gwd + 0.1, pd["zsp"] - 0.42, pd["zsp"] - 0.3, LIME, "FTD")
for a, b in ((x0 + 0.05, uc - 0.22), (uc + 0.22, x1 - 0.05)):
    pm.rect_w(a, b, DOOR_Z, pd["zsp"] - 0.42, gwd, 1, DARK)
    mid = (a + b) / 2
    pm.box(mid - 0.03, mid + 0.03, gwd, gwd + 0.05, DOOR_Z, pd["zsp"] - 0.42, DARK, "FLR")
    for xx in (a + 0.12, mid + 0.12):
        pm.box(xx, xx + (b - a) / 2 - 0.24, gwd, gwd + 0.03, DOOR_Z + 1.55, DOOR_Z + 2.35, GLASS, "F")
pm.box(uc - 0.22, uc + 0.22, gwd, gwd + 0.25, DOOR_Z, pd["zsp"] - 0.3, LIME, "FLR")
emit("F_Portal_Doors", pm, w.M, "WINDOW_DETAIL", collide=False)
sg = MB()
sg.box(uc - 0.16, uc + 0.16, gwd + 0.25, gwd + 0.28, DOOR_Z + 2.05, DOOR_Z + 2.45, WHITE, "FTDLR")
ob = emit("SIGN_1", sg, w.M, "FACADE_N", collide=False)
ob["text"] = "A"
# landing and the top flight of the Fifth Ave steps (the lower flight, cheek walls and garden wall: landscaping)
st = MB()
st.box(-0.4, L + 0.4, 0.0, 1.45, w.zbot, DOOR_Z, LIME, "FTLR")
nr, rh, tr = 9, (DOOR_Z - 5.60) / 9, 0.37
for k in range(1, nr + 1):
    st.box(-0.4, L + 0.4, 1.45 + tr * (k - 1), 1.45 + tr * k, w.zbot, DOOR_Z - rh * k, LIME, "FTLR")
emit("F_Portal_Steps", st, w.M, "FACADE_N")
finish(w, "FACADE_N")


# ================================================================== gable ends W (S Neville St side) and E (lot)
def gable_buttress(mb, u0, u1, zb, d0=0.75, zs=10.80, d1=0.50, zw=11.10, zt=16.40, ztop=17.10):
    """Brick buttress proud of a wall (w 0..d0), set-off to d1 at zs with a sloped stone weathering (zs..zw), and a
    stone weathering from zt back to the wall face at ztop. Side faces split into two convex polygons."""
    lower = [(0.0, zb), (d0, zb), (d0, zs), (d1, zw), (0.0, zw)]
    upper = [(0.0, zw), (d1, zw), (d1, zt), (0.0, ztop)]
    for poly in (lower, upper):
        mb.face([(u0, ww, z) for ww, z in poly], (-1, 0, 0), BRICK)
        mb.face([(u1, ww, z) for ww, z in poly], (1, 0, 0), BRICK)
    edges = [((d0, zb), (d0, zs)), ((d0, zs), (d1, zw)), ((d1, zw), (d1, zt)), ((d1, zt), (0.0, ztop))]
    for (wa, za), (wb, zb_) in edges:
        m = LIME if abs(wb - wa) > 1e-6 else BRICK
        mb.face([(u0, wa, za), (u1, wa, za), (u1, wb, zb_), (u0, wb, zb_)], (0, zb_ - za, -(wb - wa)), m)


def gable_end(side):
    w = Wall(f"Main_{side}", MAINr, side)
    uc = w.u(MAIN["vr"])
    holes = []
    head = ("pointed", 1.0)
    lan = hole(uc - 0.65, uc + 0.65, 10.80, 20.75 - head_rise(0, 1.3, head), head)
    holes.append(lan)
    zones = tuple((a - 10.8, b - 10.8) for a, b in SPAN_ZONES)
    win_in(w, lan, gothic_module(1.3, lan["zsp"] - lan["za"], head, zones=zones, bars=(0.6, 3.4, 5.9, 7.9)), "Lancet")
    surround(w.trim, lan, 0.18, 0.08, LIME)
    for k, du in enumerate((-0.7, 0.7)):                       # the small pair over the porch roof (W photo)
        hp = hole(uc + du - 0.22, uc + du + 0.22, 9.30, 10.0, head)
        holes.append(hp)
        win_in(w, hp, gothic_module(0.44, 0.7, head), f"Small{k}")
    # review defect 1: a pair of tall brick buttresses flanking the lancet (Dec 2016 photo E, Google 3D W), 1.10 m wide,
    # 0.75 m deep to a set-off at 10.8, 0.50 m above it, stone weatherings at 10.8-11.1 and 16.4-17.1 (collidable).
    # They run up through the W porch / E vestibule roofs, as on the building. The old floating corner ledges are gone.
    for du in (-2.6, 2.6):
        gable_buttress(w.mb, uc + du - 0.55, uc + du + 0.55, w.zbot)
    skin(w.mb, 0, w.L, w.zbot, Z_GABLE_FOOT, holes, m=BRICK)
    # review defect 5: a 0.30 m limestone coping band 0.05 m proud along both rakes of the gable face
    ge = GABLE_APEX - NS["GABLE_SLOPE"] * (MAIN["vr"] - MAIN["v0"])
    for (xa, za), (xb, zb) in (((0.0, ge), (uc, GABLE_APEX)), ((uc, GABLE_APEX), (w.L, ge))):
        w.trim.face([(xa, 0.05, za), (xb, 0.05, zb), (xb, 0.05, zb - 0.30), (xa, 0.05, za - 0.30)], (0, 1, 0), LIME)
        w.trim.face([(xa, 0.0, za), (xb, 0.0, zb), (xb, 0.05, zb), (xa, 0.05, za)], (-(zb - za), 0, xb - xa), LIME)
        w.trim.face([(xa, 0.0, za - 0.30), (xb, 0.0, zb - 0.30), (xb, 0.05, zb - 0.30), (xa, 0.05, za - 0.30)],
                    ((zb - za), 0, -(xb - xa)), LIME)
    finish(w, f"FACADE_{side}")
    if side == "E":
        # review defect 4: the E apex is plain; a slim dark cross sits on the gable face below it (Dec 2016 photo)
        cx = MB()
        cx.box(uc - 0.07, uc + 0.07, 0.0, 0.05, 26.80, 28.40, DARK, "FTDLR")
        cx.box(uc - 0.45, uc - 0.07, 0.0, 0.05, 27.78, 27.92, DARK, "FTDL")
        cx.box(uc + 0.07, uc + 0.45, 0.0, 0.05, 27.78, 27.92, DARK, "FTDR")
        emit("F_Cross_E", cx, w.M, "TRIM_DETAIL", collide=False)
        return w
    # cross on the W gable apex (Nov 2020 W Street View, facade pass)
    uu = MAIN["u0"] + GABLE_T / 2 if side == "W" else MAIN["u1"] - GABLE_T / 2
    cr = MB(mapf=lambda x, y, z: Vector((x, y, z)))
    gx, gy = W(uu, MAIN["vr"])
    cr.box(gx - 0.1, gx + 0.1, gy - 0.1, gy + 0.1, GABLE_APEX - 0.05, GABLE_APEX + 0.75, LIME)
    tx, ty = W(0, 0.32)
    p = [(gx - tx, gy - ty), (gx + tx, gy + ty)]
    cmb = MB(mapf=lambda x, y, z: Vector((x, y, z)))
    nxv, nyv = W(0.08, 0)
    q = [(p[0][0] - nxv, p[0][1] - nyv), (p[1][0] - nxv, p[1][1] - nyv), (p[1][0] + nxv, p[1][1] + nyv),
         (p[0][0] + nxv, p[0][1] + nyv)]
    cmb.prism(q, GABLE_APEX + 0.38, GABLE_APEX + 0.52, LIME, bottom=True)
    emit(f"F_Cross_{side}", cr, Matrix.Identity(4), "TRIM_DETAIL", collide=False)
    emit(f"F_CrossArm_{side}", cmb, Matrix.Identity(4), "TRIM_DETAIL", collide=False)
    return w


gable_end("W")
gable_end("E")


# ================================================================== end porches (W porch on the path, E vestibule)
def porch(name, rect, side, eave, ridge, za, key, m=BRICK):
    w = Wall(name, rect, side)
    uc = w.L / 2
    head = ("pointed", 1.0)
    hd = hole(uc - 0.65, uc + 0.65, za, za + 2.05, head)
    skin(w.mb, 0, w.L, w.zbot, eave, [hd], d=PORCH_D, m=m, end_caps=(True, True))
    win_in(w, hd, door_module(1.3, 2.05, head, leaves=2, gw=-0.36), "Door")
    surround(w.trim, hd, 0.25, 0.08, LIME)
    w.mb.face([(0, 0, eave), (w.L, 0, eave), (uc, 0, ridge)], (0, 1, 0), m)
    for (xa, za_), (xb, zb_) in (((0, eave), (uc, ridge)), ((uc, ridge), (w.L, eave))):
        sgn = 1 if xb > xa else -1
        w.mb.face([(xa, 0, za_), (xb, 0, zb_), (xb, -PORCH_D, zb_), (xa, -PORCH_D, za_)],
                  (-(zb_ - za_) * sgn, 0, abs(xb - xa)), LIME)
        w.trim.face([(xa - 0.05 * sgn, 0.06, za_ + 0.12), (xb, 0.06, zb_ + 0.12), (xb, 0.06, zb_ - 0.10),
                     (xa - 0.05 * sgn, 0.06, za_ - 0.10)], (0, 1, 0), LIME)
    finish(w, key)
    return w, uc


porch("VestW", VWr, "W", 7.70, 9.10, 3.95, "FACADE_W")
# review defect 6: the E vestibule is a limestone gabled frontispiece with small corner pinnacles (Dec 2016 photo)
w, uc = porch("VestE", VEr, "E", 6.60, 9.20, 2.50, "FACADE_E", m=LIME)
pn = MB()
for pu in (0.22, w.L - 0.22):
    pn.prism(ngon_l(pu, 0.10, 0.25, 8, math.pi / 8), w.zbot, 9.00, LIME, top=False)
    pn.cone(ngon_l(pu, 0.10, 0.27, 8, math.pi / 8), 9.00, 9.60, LIME)
emit("F_VestE_Pinnacles", pn, w.M, "TRIM_DETAIL", collide=False)
st = MB()                                                       # landing and steps down to the E lot (2016 photo)
st.box(uc - 0.9, uc + 0.9, 0.0, 1.6, w.zbot, 2.50, LIME, "FTLR")
for k in range(1, 6):
    st.box(uc - 0.9 - 0.35 * k, uc - 0.9 - 0.35 * (k - 1), 0.0, 1.6, w.zbot, 2.50 - 0.17 * k, LIME, "FTLR")
emit("F_VestE_Steps", st, w.M, "FACADE_E")


# ================================================================== south wing
PITCH_W, V_BAY0 = 4.675, 156.0


def wing_side(side, nbays):
    w = Wall(f"Wing_{side}", WINGr, side)
    holes = []
    head = ("pointed", 1.0)
    big = gothic_module(1.9, 5.3, head, lights=2, mw=0.16, bars=(2.65,), nose=True)
    for k in range(nbays):
        vc = V_BAY0 + PITCH_W * (k + 0.5)
        uc = w.u(vc)
        h = hole(uc - 0.95, uc + 0.95, 6.0, 11.3, head)
        holes.append(h)
        win_in(w, h, big, f"Tall{k}")
        for j, du in enumerate((-0.5, 0.5)):                    # small lower windows (not behind the SE annex)
            if side == "E" and 157.5 < vc < 165.6:
                continue
            g = w.grade_at(uc + du, 0.5)
            sill = max(2.3, g + 0.6)
            if 3.9 - sill < 0.8:
                continue
            hl = hole(uc + du - 0.35, uc + du + 0.35, sill, 3.9)
            holes.append(hl)
            win_in(w, hl, gothic_module(0.7, 3.9 - sill, None, bars=(round((3.9 - sill) / 2, 3),)), f"Low{k}_{j}")
    for k in range(1, nbays):                                   # buttresses between the bays
        ub = w.u(V_BAY0 + PITCH_W * k)
        w.mb.box(ub - 0.35, ub + 0.35, 0.0, 0.45, w.zbot, 11.6, BRICK, "FTLR")
        w.mb.box(ub - 0.40, ub + 0.40, -0.02, 0.52, 11.6, 11.85, LIME, "FTDLR")
        w.mb.box(ub - 0.38, ub + 0.38, 0.0, 0.50, 5.6, 5.8, LIME, "FTDLR")
    skin(w.mb, 0, w.L, w.zbot, EAVE_WING, holes, m=BRICK)
    w.trim.box(0, w.L, -0.10, 0.22, EAVE_WING - 0.16, EAVE_WING + 0.04, COPPER, "FTDLR")   # copper eave gutter
    finish(w, f"FACADE_WING_{side}")


wing_side("E", 6)
wing_side("W", 8)

# review defect 2 (Google 3D low oblique from the lower lot, scaled on the 17.75 m gable and grade -1.9 .. eave 14.2):
# a stone tabernacle niche high on the centre line, two short buttresses with stone caps flanking a stone-framed
# entrance with a small pointed window over it, and a group of three small square-headed windows (stone lintel)
# outside each buttress, with a taller single window over the W group.
w = Wall("Wing_S", WINGr, "S")
uc = w.u(WING_UC)
holes = []
# niche: 1.0 m pointed opening z 7.4 .. 12.3, dark recess, pinnacled limestone frame 2.8 m wide
nh = ("pointed", 1.0)
ni = hole(uc - 0.5, uc + 0.5, 7.40, 12.30 - head_rise(0, 1.0, nh), nh)
holes.append(ni)
win_in(w, ni, gothic_module(1.0, ni["zsp"] - ni["za"], nh, glass=DARK, frame=LIME, gw=-0.28, nose=False), "Niche")
surround(w.trim, ni, 0.22, 0.10, LIME)
w.trim.box(uc - 0.95, uc + 0.95, 0.0, 0.22, 7.05, 7.40, LIME, "FTDLR")             # corbelled base / sill
for pu in (uc - 1.20, uc + 1.20):                                                 # side pinnacles of the frame
    w.trim.prism(ngon_l(pu, 0.10, 0.17, 8, math.pi / 8), 7.05, 12.10, LIME, top=False)
    w.trim.cone(ngon_l(pu, 0.10, 0.20, 8, math.pi / 8), 12.10, 12.85, LIME)
w.trim.cone(ngon_l(uc, 0.10, 0.16, 8, math.pi / 8), 12.30, 12.95, LIME)            # crown finial over the niche
# central entrance: door at grade, a 0.9 x 1.6 m pointed window over it, in a limestone frame to z 4.3
g = w.grade_at(uc, 0.8)
dh = hole(uc - 0.6, uc + 0.6, g + 0.05, g + 2.15, ("pointed", 1.0))
holes.append(dh)
win_in(w, dh, door_module(1.2, 2.1, ("pointed", 1.0), leaves=1), "Door")
surround(w.trim, dh, 0.2, 0.08, LIME)
ow = hole(uc - 0.45, uc + 0.45, 2.30, 3.90 - head_rise(0, 0.9, nh), nh)
holes.append(ow)
win_in(w, ow, gothic_module(0.9, ow["zsp"] - ow["za"], nh, bars=(0.6,)), "DoorWindow")
surround(w.trim, ow, 0.15, 0.08, LIME)
FR = 1.20                                                                          # half-width of the stone frame
w.trim.box(uc - FR - 0.1, uc + FR + 0.1, 0.0, 0.16, 4.30, 4.55, LIME, "FTDLR")     # hood mould over the frame
# two short buttresses with stone caps (G u 15.4-17.0 / 21.1-22.6), to z 4.4
for bc in (uc - 2.85, uc + 2.85):
    w.mb.box(bc - 0.70, bc + 0.70, 0.0, 0.60, w.zbot, 4.10, BRICK, "FTLR")
    w.mb.face([(bc - 0.70, 0.60, 4.10), (bc + 0.70, 0.60, 4.10), (bc + 0.70, 0.0, 4.55), (bc - 0.70, 0.0, 4.55)],
              (0, 0.45, 0.6), LIME)
    for sx in (bc - 0.70, bc + 0.70):
        w.mb.face([(sx, 0.0, 4.10), (sx, 0.60, 4.10), (sx, 0.0, 4.55)], (1 if sx > bc else -1, 0, 0), LIME)
    w.mb.box(bc - 0.72, bc + 0.72, 0.0, 0.62, 3.80, 4.10, LIME, "FTDLR")
# 3 + 3 small square-headed windows outside the buttresses, a stone lintel over each group
small = []
for grp in ((2.30, 3.20, 4.10), tuple(2 * uc - x for x in (4.10, 3.20, 2.30))):
    for k, cx in enumerate(grp):
        sill = max(-0.50, w.grade_at(cx, 0.4) + 0.6)
        if 0.90 - sill < 0.6:
            continue
        hs_ = hole(cx - 0.35, cx + 0.35, sill, 0.90)
        holes.append(hs_)
        small.append(hs_)
        win_in(w, hs_, gothic_module(0.7, 0.90 - sill, None, bars=(round((0.90 - sill) / 2, 3),)),
               f"Small{len(small)}")
    w.trim.box(min(grp) - 0.50, max(grp) + 0.50, 0.0, 0.10, 0.90, 1.15, LIME, "FTDLR")
# the taller single window over the W group
tw = hole(3.20 - 0.40, 3.20 + 0.40, 2.00, 4.20)
holes.append(tw)
win_in(w, tw, gothic_module(0.8, 2.2, None, bars=(1.1,)), "Tall")
w.trim.box(3.20 - 0.55, 3.20 + 0.55, 0.0, 0.10, 4.20, 4.42, LIME, "FTDLR")
# brick skin, with the frame zone round the entrance in limestone
skin(w.mb, 0, uc - FR, w.zbot, Z_WGABLE_FOOT, holes, m=BRICK)
skin(w.mb, uc + FR, w.L, w.zbot, Z_WGABLE_FOOT, holes, m=BRICK)
skin(w.mb, uc - FR, uc + FR, w.zbot, 4.30, holes, m=LIME)
skin(w.mb, uc - FR, uc + FR, 4.30, Z_WGABLE_FOOT, holes, m=BRICK)
finish(w, "FACADE_WING_S")


# ================================================================== small parts in world / G frame
def gframe(cu, cv, ang_deg):
    """Local frame at (cu, cv) in G: u along angle+90 (tangent), w outward along ang (outward normal)."""
    a = math.radians(ang_deg)
    nu, nv = math.cos(a), math.sin(a)
    tu, tv = -nv, nu                     # tangent: CCW
    o = Vector((*W(cu, cv), 0))
    t = Vector((*W(tu, tv), 0))
    n = Vector((*W(nu, nv), 0))
    # local (x=u, y=-w): world = o + t*u + n*w
    return Matrix(((t.x, -n.x, 0, o.x), (t.y, -n.y, 0, o.y), (0, 0, 1, 0), (0, 0, 0, 1)))


def slit(mb, z0, z1, wd=0.5, head=("pointed", 1.0)):
    """Narrow slit window proud of a curved wall: glass + stone surround (local u centred on 0)."""
    zsp = z1 - head_rise(-wd / 2, wd / 2, head)
    P = prof(-wd / 2, wd / 2, zsp, head)
    mb.face([(-wd / 2, 0.03, z0), (wd / 2, 0.03, z0)] + [(x, 0.03, z) for x, z in reversed(P)], (0, 1, 0), GLASS)
    h = dict(a=-wd / 2, b=wd / 2, za=z0, zsp=zsp, head=head)
    surround(mb, h, 0.14, 0.09, LIME)
    mb.box(-wd / 2 - 0.14, wd / 2 + 0.14, 0, 0.12, z0 - 0.12, z0, LIME, "FTDLR")


ap16 = 2 * math.pi / 16
for nm, (cu, cv) in TURRETS.items():
    apo = TUR_R * math.cos(ap16 / 2)
    if nm[0] == "N":
        ang = 101.25 if nm[1] == "W" else 78.75
    else:
        ang = 258.75 if nm[1] == "W" else 281.25
    mb = MB()
    for z0, z1 in ((9.5, 11.6), (14.2, 17.0), (19.6, 21.6)):
        slit(mb, z0, z1, 0.55)
    M = gframe(cu, cv, ang) @ Matrix.Translation(V(0, apo, 0))
    emit(f"F_Turret_{nm}_Slits", mb, M, "TRIM_DETAIL", collide=False)
    # string course and the corbelled top ring (stone), finial on the cone
    rg = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
    for z0, z1, dr in ((24.20, 24.45, 0.07), (TUR_TOP - 0.30, TUR_TOP, 0.14)):
        rg.prism(ngon_l(cu, cv, TUR_R + dr, 16), z0, z1, LIME, top=False, bottom=True)
    rg.prism(ngon_l(cu, cv, 0.06, 6), TUR_APEX - 0.2, TUR_APEX + 0.55, DARK)
    emit(f"F_Turret_{nm}_Rings", rg, Matrix.Identity(4), "TRIM_DETAIL", collide=False)

# stair turret: three tiers of slits facing the lot, finial; door into the shed-roofed entry (N face)
SC_U, SC_V, SC_R = 32.30, 186.40, 2.60
apo = SC_R * math.cos(ap16 / 2)
for ang in (-33.75, 11.25, 56.25):
    mb = MB()
    for z0, z1 in ((2.4, 3.6), (6.0, 7.2), (9.4, 10.6)):
        slit(mb, z0, z1, 0.45)
    emit(f"F_StairTurret_Slits_{int(ang * 100)}", mb, gframe(SC_U, SC_V, ang) @ Matrix.Translation(V(0, apo, 0)),
         "TRIM_DETAIL", collide=False)
rg = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
rg.prism(ngon_l(SC_U, SC_V, SC_R + 0.12, 16), 12.6, 12.9, LIME, top=False, bottom=True)
rg.prism(ngon_l(SC_U, SC_V, 0.06, 6), 20.2, 20.9, DARK)
emit("F_StairTurret_Ring", rg, Matrix.Identity(4), "TRIM_DETAIL", collide=False)
w = Wall("StairVest_N", (WING["u1"] - 0.3, 32.60, 189.20, 192.80), "N")
uc = w.L / 2
g = w.grade_at(uc, 0.6)
dm = MB()
hd = dict(a=uc - 0.6, b=uc + 0.6, za=g + 0.05, zsp=g + 2.15, head=("pointed", 1.0))
dm.rect_w(hd["a"], hd["b"], hd["za"], hd["zsp"], 0.03, 1, DARK)
Pd = prof(hd["a"], hd["b"], hd["zsp"], hd["head"])
dm.face([(x, 0.03, z) for x, z in Pd], (0, 1, 0), LIME)
surround(dm, hd, 0.2, 0.10, LIME)
emit("F_StairVest_Door", dm, w.M, "TRIM_DETAIL", collide=False)

# ================================================================== roofs: copper ridge / hip caps, tower dormers
rf = MB(mapf=lambda x, y, z: Vector((x, y, z)))


def beam(mb, p0, p1, wd, ht, m):
    """Square-ish cap along a 3D segment (world), sitting proud on the line."""
    a, b = Vector(p0), Vector(p1)
    t = (b - a).normalized()
    s = t.cross(Vector((0, 0, 1)))
    if s.length < 1e-6:
        s = Vector((1, 0, 0))
    s.normalize()
    up = s.cross(t).normalized()
    if up.z < 0:
        up = -up
    c = [(-wd / 2, -ht), (wd / 2, -ht), (wd / 2, 0.0), (-wd / 2, 0.0)]   # top flush with the lidar ridge line
    P0 = [a + s * x + up * y for x, y in c]
    P1 = [b + s * x + up * y for x, y in c]
    for i in range(4):
        j = (i + 1) % 4
        q = [P0[i], P0[j], P1[j], P1[i]]
        nrm = (s * (c[i][0] + c[j][0]) + up * (c[i][1] + c[j][1]))
        mb.face([tuple(v) for v in q], tuple(nrm), m)
    mb.face([tuple(v) for v in P0], tuple(-t), m)
    mb.face([tuple(v) for v in P1], tuple(t), m)


def gp(u, v, z):
    return (*W(u, v), z)


ZR = MAIN["ridge"]
for ua, ub in ((MAIN["u0"] + GABLE_T, TOWER["u0"]), (TOWER["u1"], MAIN["u1"] - GABLE_T)):
    beam(rf, gp(ua, MAIN["vr"], ZR), gp(ub, MAIN["vr"], ZR), 0.36, 0.20, COPPER)
beam(rf, gp(WING_UC, WING["v0"] + 0.8, WING["ridge"]), gp(WING_UC, WING["v1"], WING["ridge"]), 0.34, 0.20, COPPER)
r = TROOF
hu = 0.5 * (r["u1"] - r["u0"])
ucq = 0.5 * (r["u0"] + r["u1"])
ra, rb = gp(ucq, r["v0"] + hu, r["ridge"]), gp(ucq, r["v1"] - hu, r["ridge"])
beam(rf, ra, rb, 0.36, 0.20, COPPER)
for (cu_, cv_), e in (((r["u0"], r["v0"]), ra), ((r["u1"], r["v0"]), ra), ((r["u0"], r["v1"]), rb), ((r["u1"], r["v1"]), rb)):
    beam(rf, gp(cu_, cv_, r["base"]), e, 0.32, 0.20, COPPER)
emit("F_Roof_Caps", rf, Matrix.Identity(4), "ROOFS", collide=False)

# small louvred dormers low on the four faces of the tower roof (3D obliques): front 1.2 m tall, slate cheeks
SL = 2.45
dm = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
ZD0, ZD1, ZDA, DW = 28.0, 29.2, 29.6, 0.60


def dormer(axis, c, front, inward):
    """axis 'v': dormer faces +-v at plan v = front, centred on u = c; 'u': faces +-u."""
    back = front + inward * 1.6
    if axis == "v":
        f = lambda s, t, z: (c + s, front + inward * t, z)
    else:
        f = lambda s, t, z: (front + inward * t, c + s, z)
    out = -inward
    nrm = (0, out, 0) if axis == "v" else (out, 0, 0)
    side = lambda sg: (sg, 0, 0) if axis == "v" else (0, sg, 0)
    # front (louvre) and its gable
    dm.face([f(-DW, 0, ZD0), f(DW, 0, ZD0), f(DW, 0, ZD1), f(-DW, 0, ZD1)], nrm, DARK)
    dm.face([f(-DW, 0, ZD1), f(DW, 0, ZD1), f(0, 0, ZDA)], nrm, SLATE)
    for sg in (-1, 1):
        dm.face([f(sg * DW, 0, ZD0), f(sg * DW, 1.6, ZD0), f(sg * DW, 1.6, ZD1), f(sg * DW, 0, ZD1)],
                side(sg), SLATE)
        dm.face([f(sg * DW, 0, ZD1), f(0, 0, ZDA), f(0, 1.6, ZDA), f(sg * DW, 1.6, ZD1)],
                (side(sg)[0] * 0.5, side(sg)[1] * 0.5, 1) if axis == "v" else (side(sg)[0] * 0.5, side(sg)[1] * 0.5, 1),
                SLATE)
    for k in range(4):                                         # louvre blades
        z = ZD0 + 0.15 + 0.25 * k
        if True:
            dm.face([f(-DW + 0.1, -0.02, z), f(DW - 0.1, -0.02, z), f(DW - 0.1, -0.02, z + 0.06),
                     f(-DW + 0.1, -0.02, z + 0.06)], nrm, WHITE)


fN = r["v1"] - (ZD0 - r["base"]) / SL
fS = r["v0"] + (ZD0 - r["base"]) / SL
fE = r["u1"] - (ZD0 - r["base"]) / SL
fW = r["u0"] + (ZD0 - r["base"]) / SL
dormer("v", AXIS_U, fN, -1)
dormer("v", AXIS_U, fS, 1)
dormer("u", AXIS_V, fE, -1)
dormer("u", AXIS_V, fW, 1)
emit("F_Tower_Dormers", dm, Matrix.Identity(4), "ROOFS")

# review defect 3: the lantern is an open octagonal lantern, not a solid prism. On each of its 8 faces: a tall pointed
# opening z 42.5 .. 48.5 with white louvre blades and a white frame, over the dark shaft; a stone band at 49.6-50.0.
L_R = 1.15
L_APO = L_R * math.cos(math.pi / 8)
lv = MB()
lh = ("pointed", 1.0)
LW = 0.56
for k in range(8):
    M = gframe(AXIS_U, AXIS_V, 45.0 * k) @ Matrix.Translation(V(0, L_APO, 0))
    mb = MB()
    zsp = 48.5 - head_rise(-LW / 2, LW / 2, lh)
    h = dict(a=-LW / 2, b=LW / 2, za=42.5, zsp=zsp, head=lh)
    surround(mb, h, 0.07, 0.06, WHITE)
    mb.box(-LW / 2 - 0.07, LW / 2 + 0.07, 0.0, 0.08, 42.38, 42.50, WHITE, "FTDLR")
    for j in range(11):
        z = 42.75 + 0.45 * j
        if z + 0.06 > zsp + 0.15:
            break
        mb.box(-LW / 2, LW / 2, 0.0, 0.03, z, z + 0.06, WHITE, "FTD")
    emit(f"F_Lantern_Louvre{k}", mb, M, "ROOFS", collide=False)
bd = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
bd.prism(ngon_l(AXIS_U, AXIS_V, L_R + 0.06, 8, math.pi / 8), 49.60, 50.00, LIME, top=False, bottom=True)
emit("F_Lantern_Band", bd, Matrix.Identity(4), "ROOFS", collide=False)


# ------------------------------------------------------------------ UVs on the massing, report, save
def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


for o in bpy.data.collections[PFX + "MASSING"].objects:
    if o.type == "MESH":
        box_uv(o.data)

top = bpy.data.collections[PARENT]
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
mats = sorted({s.material.name for o in all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), mats)
bpy.ops.wm.save_mainfile()
