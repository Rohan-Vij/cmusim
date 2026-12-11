"""Stephen Foster Memorial (University of Pittsburgh, 4301 Forbes Ave) PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/stephen_foster_memorial.blend \
        --python blender/reference/stephen_foster_memorial/src/facades.py

1. re-runs massing.py in-process (no save), so the massing is always fresh,
2. cuts the Forbes entrance bay back to the door plane (the massing front moves from v 0.30 to v 1.65) and rebuilds it as
   a 1.35 m deep limestone front with the two pointed doorways,
3. everywhere else the stone details sit proud of the lidar wall line (w = 0 on the massing face): moulded window and
   blind-arch surrounds, lancets with stone mullions, chamfer buttresses with niches and pinnacles, plinths, string
   courses, parapets with copings that follow every roof edge,
4. roofs: copper standing seams, ridge / valley / hip caps, the shrine finial,
5. the Forbes entrance stairs (landing, 6 + 4 risers, cheek walls, handrails), the east stage door and the north porch door,
6. box UVs, saves.

Plan frame of massing.py (TH = 14 deg; u ENE along Forbes Ave, v NNW, +v = towards the Cathedral). Each wall is a local
frame (u along the wall, w outward, z up) from plan point p0 to p1, taken counter-clockwise so the outside is on the right.

Imagery (reference only, nothing saved or traced): Street View Sep 2026 on Forbes Ave in front of the entrance (h 346),
Google 3D obliques from S (h 346), SW (h 45), SE (h 300) and W (h 70, low). Door and gablet heights are scaled from the
head-on Forbes view with the lidar gablet tips (10.3) as the reference; see NOTES.md "Facades".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/stephen_foster_memorial/src"
PARENT = "STEPHEN_FOSTER_MEMORIAL"
PFX = PARENT + "_"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
AUD, AUD_H, AUD_UC, AUD_VC = NS["AUD"], NS["AUD_H"], NS["AUD_UC"], NS["AUD_VC"]
GABLE_V, GABLE_U, NB_PLANES = NS["gable_v"], NS["gable_u"], NS["nb_planes"]
NB_POLY, NB_UC, NB_H, NB_EAVE = NS["NB_POLY"], NS["NB_UC"], NS["NB_H"], NS["NB_EAVE"]
SH_C, SH_AP, SH_EAVE, SH_TOP = NS["SH_C"], NS["SH_AP"], NS["SH_EAVE"], NS["SH_TOP"]
SH_POLY = NS["sh_poly"]
OCT = NS["oct_poly"]
LINK, LOBBY, ANNEX, EPORCH, PORCH = NS["LINK"], NS["LOBBY"], NS["ANNEX"], NS["EPORCH"], NS["PORCH"]
LOB = {n: dict(u0=u0, u1=u1, v0=v0, v1=v1, top=top) for n, u0, u1, v0, v1, top in LOBBY}
DZ, X0, Y0, CELL, NXD, NYD = NS["DZ"], NS["X0"], NS["Y0"], NS["CELL"], NS["NX"], NS["NY"]


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


def gz(x, y):
    """bilinear REF_terrain (DEM) height at world x, y"""
    fx, fy = (x - X0) / CELL, (y - Y0) / CELL
    i = min(max(int(math.floor(fx)), 0), NXD - 2)
    j = min(max(int(math.floor(fy)), 0), NYD - 2)
    tx, ty = min(max(fx - i, 0.0), 1.0), min(max(fy - j, 0.0), 1.0)
    return float(DZ[j, i] * (1 - tx) * (1 - ty) + DZ[j, i + 1] * tx * (1 - ty) + DZ[j + 1, i] * (1 - tx) * ty
                 + DZ[j + 1, i + 1] * tx * ty)


def guv(u, v):
    return gz(*W(u, v))


# ------------------------------------------------------------------ roof functions (the massing's planes)
def aud_roof(u, v):
    za = min(a + b * u + c * v for a, b, c in GABLE_V)
    zb = min(a + b * u + c * v for a, b, c in GABLE_U)
    return max(za, zb)


def nb_roof(u, v):
    return min(a + b * u + c * v for a, b, c in NB_PLANES)


def flat(z):
    return lambda u, v: z


# ------------------------------------------------------------------ materials (<= 8 = the pack's mesh budget)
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


LIME, COPPER, MEMB = "MAT_Limestone", "MAT_CopperRoof", "MAT_RoofMembrane"   # massing materials (massing.py)
GLASS, DARK, RED = "MAT_GlassDark", "MAT_DarkBronze", "MAT_DoorRed"
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # shared: Connick stained glass reads dark from outside
mat(DARK, (0.12, 0.10, 0.08), 0.5, 0.4)                   # shared: leading / ferramenta, handrails, stage doors
mat(RED, (0.42, 0.03, 0.03), 0.45, 0.0)                   # the red double doors on Forbes (Street View Sep 2026)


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
    R = head[1] * s
    return R * math.sin(math.acos((s / 2 - R) / R))


def prof(a, b, zsp, head, n=ARCN):
    """Head outline from the left springer (a, zsp) over the crown to the right springer (b, zsp)."""
    if head is None:
        return [(a, zsp), (b, zsp)]
    s, m = b - a, (a + b) / 2
    if head[0] == "round":
        r = s / 2
        return [(m + r * math.cos(math.pi - math.pi * i / n), zsp + r * math.sin(math.pi - math.pi * i / n))
                for i in range(n + 1)]
    h = n // 2
    R = head[1] * s                                          # two-centred pointed arch, centres on the springline
    tc = math.acos((s / 2 - R) / R)
    left = [(a + R + R * math.cos(math.pi - (math.pi - tc) * i / h), zsp + R * math.sin(math.pi - (math.pi - tc) * i / h))
            for i in range(h + 1)]
    right = [(2 * m - x, z) for x, z in reversed(left[:-1])]
    return left + right


def head_z(P, x):
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        if min(x0, x1) - 1e-6 <= x <= max(x0, x1) + 1e-6 and abs(x1 - x0) > 1e-9:
            return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return P[0][1]


def fans(mb, a, b, P, crown, w, m):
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


def hole(a, b, za, zsp, head=None, **o):
    return dict(a=a, b=b, za=za, zsp=zsp, head=head, crown=zsp + head_rise(a, b, head), **o)


def hole_c(c, width, za, crown, head=("pointed", 1.0)):
    """hole centred at c, width wide, sill za, crown (apex) height"""
    a, b = c - width / 2, c + width / 2
    return hole(a, b, za, crown - head_rise(a, b, head), head)


def skin(mb, ua, ub, z0, z1, holes, d, m=LIME, jamb=LIME, sill=LIME, end_caps=(False, False)):
    """Masonry slab from w = 0 back to w = -d with headed holes through it (deep reveals)."""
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
        mb.face([(a, 0, za), (a, -d, za), (a, -d, zsp), (a, 0, zsp)], (1, 0, 0), jamb)
        mb.face([(b, 0, za), (b, -d, za), (b, -d, zsp), (b, 0, zsp)], (-1, 0, 0), jamb)
        mb.rect_z(a, b, 0, -d, za, 1, sill)
        P = prof(a, b, zsp, h["head"])
        if h["head"] is None:
            mb.rect_z(a, b, 0, -d, zsp, -1, jamb)
        else:
            fans(mb, a, b, P, h["crown"], 0.0, m)
            intrados(mb, P, (a + b) / 2, zsp, 0.0, -d, jamb)
    mb.rect_z(ua, ub, 0, -d, z1, 1, m)
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -d, z0), (ua, -d, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -d, z0), (ub, -d, z1), (ub, 0, z1)], (1, 0, 0), m)


def surround(mb, h, e, t, m, za=None, w0=0.0):
    """Moulded stone surround proud of the wall (w0 .. w0 + t): jamb strips e wide and a ring of the same head offset
    by e."""
    a, b, zsp, head = h["a"], h["b"], h["zsp"], h["head"]
    za = h["za"] if za is None else za
    t1 = w0 + t
    mb.box(a - e, a, w0, t1, za, zsp, m, "FTDLR")
    mb.box(b, b + e, w0, t1, za, zsp, m, "FTDLR")
    if head is None:
        mb.box(a - e, b + e, w0, t1, zsp, zsp + e, m, "FTDLR")
        return
    s = b - a
    h2 = ("pointed", (head[1] * s + e) / (s + 2 * e)) if head[0] == "pointed" else head
    P1, P2 = prof(a, b, zsp, head), prof(a - e, b + e, zsp, h2)
    for i in range(len(P1) - 1):
        p, q, p2, q2 = P1[i], P1[i + 1], P2[i], P2[i + 1]
        mb.face([(p[0], t1, p[1]), (q[0], t1, q[1]), (q2[0], t1, q2[1]), (p2[0], t1, p2[1])], (0, 1, 0), m)
        mu, mz = (p2[0] + q2[0]) / 2, (p2[1] + q2[1]) / 2
        mb.face([(p2[0], w0, p2[1]), (q2[0], w0, q2[1]), (q2[0], t1, q2[1]), (p2[0], t1, p2[1])],
                (mu - (a + b) / 2, 0, mz - zsp), m)
        mu, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        mb.face([(p[0], w0, p[1]), (q[0], w0, q[1]), (q[0], t1, q[1]), (p[0], t1, p[1])],
                ((a + b) / 2 - mu, 0, zsp - mz), m)


# ------------------------------------------------------------------ walls (plan edge p0 -> p1, outside on the right)
class Wall:
    def __init__(s, name, p0, p1):
        s.name, s.p0, s.p1 = name, p0, p1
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

    def plan(s, u):
        f = u / s.L
        return (s.p0[0] + (s.p1[0] - s.p0[0]) * f, s.p0[1] + (s.p1[1] - s.p0[1]) * f)

    def at(s, uu, vv):
        """local u of the plan point (uu, vv) projected on the wall"""
        du, dv = s.p1[0] - s.p0[0], s.p1[1] - s.p0[1]
        return ((uu - s.p0[0]) * du + (vv - s.p0[1]) * dv) / s.L

    def grade_at(s, u, half=0.0):
        ks = range(max(int(u - half), 0), min(int(u + half), len(s.zz) - 1) + 1)
        return max(s.zz[k] for k in ks)

    def profile(s, fn, ua=0.0, ub=None, step=0.5):
        ub = s.L if ub is None else ub
        n = max(1, int(math.ceil((ub - ua) / step)))
        pts = [(ua + (ub - ua) * i / n, fn(*s.plan(ua + (ub - ua) * i / n))) for i in range(n + 1)]
        out = [pts[0]]
        for i in range(1, len(pts) - 1):
            (u0, z0), (u1, z1), (u2, z2) = out[-1], pts[i], pts[i + 1]
            if abs(z0 + (z2 - z0) * (u1 - u0) / (u2 - u0) - z1) > 0.004:
                out.append(pts[i])
        out.append(pts[-1])
        return out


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
    emit(f"F_{w.name}_Stone", w.mb, w.M, key)
    emit(f"F_{w.name}_Trim", w.trim, w.M, "TRIM_DETAIL", collide=False)


MODS = {}


def place(name, me, M, u, z, w=0.0, key="WINDOW_DETAIL"):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = M @ Matrix.Translation(V(u, w, z))
    ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ window / door modules (hole-local: u 0..Wd, z 0 = sill)
def lancet_module(Wd, H, head, lights=1, mw=0.14, bars=(), gw=0.02, glass=GLASS):
    """Leaded lancet set just proud of the massing face: glass to the head, stone mullions running up into the head,
    dark ferramenta bars."""
    key = f"LAN_{Wd:.2f}_{H:.2f}_{head}_{lights}_{mw:.2f}_{bars}_{gw}_{glass}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    P = prof(0, Wd, H, head)
    mb.face([(0, gw, 0), (Wd, gw, 0)] + [(x, gw, z) for x, z in reversed(P)], (0, 1, 0), glass)
    for zb in bars:
        mb.box(0.02, Wd - 0.02, gw, gw + 0.025, zb - 0.02, zb + 0.02, DARK, "FTD")
    for i in range(1, lights):
        x = Wd * i / lights
        ztop = head_z(P, x) if head else H
        mb.box(x - mw / 2, x + mw / 2, gw - 0.02, gw + 0.12, 0, ztop - 0.01, LIME, "FLR")
    me = mb.mesh(f"LAN_{len(MODS)}")
    MODS[key] = me
    return me


def door_module(Wd, H, head, leaves=2, gw=0.02, m=RED, tymp=True):
    """Door leaves (panelled, with iron strap hinges) in a headed opening; the head is a stone tympanum with a small
    moulded pointed tracery panel (carved stone in Street View, not glass)."""
    key = f"DOOR_{Wd:.2f}_{H:.2f}_{head}_{leaves}_{gw}_{m}_{tymp}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    if head is not None:
        P = prof(0, Wd, H, head)
        mb.face([(x, gw, z) for x, z in P], (0, 1, 0), LIME)
        mb.box(0, Wd, gw, gw + 0.10, H - 0.14, H, LIME, "FTD")                     # lintel / transom stone
        if tymp:
            ap = max(z for _, z in P)
            hh = hole_c(Wd / 2, Wd * 0.34, H + 0.12, ap - 0.14)
            if hh["zsp"] > hh["za"] + 0.05:
                surround(mb, hh, 0.06, 0.05, LIME, w0=gw)
                Pt = prof(hh["a"], hh["b"], hh["zsp"], hh["head"])
                mb.face([(hh["a"], gw + 0.01, hh["za"]), (hh["b"], gw + 0.01, hh["za"])]
                        + [(x, gw + 0.01, z) for x, z in reversed(Pt)], (0, 1, 0), LIME)   # carved stone panel
                xm = Wd / 2                                                               # its central mullion
                mb.box(xm - 0.04, xm + 0.04, gw, gw + 0.06, hh["za"], head_z(Pt, xm) - 0.02, LIME, "FLR")
    mb.rect_w(0, Wd, 0, H - 0.14, gw, 1, m)
    lw = Wd / leaves
    for i in range(leaves):
        x0, x1 = i * lw, (i + 1) * lw
        mb.box(x0 + 0.02, x0 + 0.09, gw, gw + 0.04, 0, H - 0.16, m, "FLR")        # stiles
        mb.box(x1 - 0.09, x1 - 0.02, gw, gw + 0.04, 0, H - 0.16, m, "FLR")
        for zr in (0.12, H * 0.45, H - 0.30):                                     # rails
            mb.box(x0 + 0.09, x1 - 0.09, gw, gw + 0.035, zr, zr + 0.10, m, "FTD")
        for zh in (0.45, H * 0.72):                                               # iron strap hinges
            xa, xb = (x0 + 0.03, x0 + lw * 0.55) if i == 0 else (x1 - lw * 0.55, x1 - 0.03)
            mb.box(xa, xb, gw + 0.04, gw + 0.06, zh, zh + 0.06, DARK, "FTD")
        xk = x1 - 0.16 if i == 0 else x0 + 0.10                                   # ring pull
        mb.box(xk, xk + 0.06, gw + 0.04, gw + 0.08, H * 0.42, H * 0.48, DARK, "FTDLR")
    me = mb.mesh(f"DOOR_{len(MODS)}")
    MODS[key] = me
    return me


def lancet(w, c, za, width, crown, lights=1, head=("pointed", 1.0), e=0.18, t=0.16, bars=None, tag="Lancet",
           sill=True):
    """Proud-surround lancet window (the stone surround forms the reveal), centred at wall u = c."""
    h = hole_c(c, width, za, crown, head)
    H = h["zsp"] - za
    if bars is None:
        bars = tuple(round(H * k / 4, 3) for k in (1, 2, 3)) if H > 1.6 else (round(H / 2, 3),)
    place(f"F_{w.name}_{tag}", lancet_module(width, H, head, lights, bars=bars), w.M, h["a"], za)
    surround(w.trim, h, e, t, LIME)
    if sill:
        w.trim.box(h["a"] - e - 0.06, h["b"] + e + 0.06, 0, t + 0.07, za - 0.16, za, LIME, "FTDLR")
    return h


def blind_arch(w, c, za, width, crown, mullions=2, e=0.42, t=0.16):
    """The big blind pointed arch high on the auditorium faces: a moulded ring on jamb strips, blind tracery mullions."""
    h = hole_c(c, width, za, crown, ("pointed", 0.8))
    surround(w.trim, h, e, t, LIME)
    w.trim.box(h["a"] - e - 0.10, h["b"] + e + 0.10, 0, t + 0.08, za - 0.22, za, LIME, "FTDLR")   # sill course
    P = prof(h["a"], h["b"], h["zsp"], h["head"])
    for i in range(1, mullions + 1):
        x = h["a"] + width * i / (mullions + 1)
        w.trim.box(x - 0.11, x + 0.11, 0, 0.09, za, head_z(P, x) - 0.02, LIME, "FLR")
    return h


# ------------------------------------------------------------------ trims along a wall
def parapet(w, fn, h, t=0.30, ua=0.0, ub=None, caps=(True, True)):
    """Parapet + coping riding the roof edge z = fn(plan) from ua to ub: body w -t..0 from the roof edge to z + h - 0.12,
    coping w -t-0.03..+0.06 from z + h - 0.14 to z + h."""
    ub = w.L if ub is None else ub
    pr = w.profile(fn, ua, ub)
    mb = w.mb
    hc, co, ci = 0.14, 0.06, t + 0.03
    for (ua_, za), (ub_, zb) in zip(pr, pr[1:]):
        nz = (-(zb - za), 0, ub_ - ua_)
        mb.face([(ua_, 0, za), (ub_, 0, zb), (ub_, 0, zb + h - hc), (ua_, 0, za + h - hc)], (0, 1, 0), LIME)
        mb.face([(ua_, -t, za - 0.05), (ub_, -t, zb - 0.05), (ub_, -t, zb + h - hc), (ua_, -t, za + h - hc)],
                (0, -1, 0), LIME)
        mb.face([(ua_, -ci, za + h), (ub_, -ci, zb + h), (ub_, co, zb + h), (ua_, co, za + h)], nz, LIME)
        mb.face([(ua_, co, za + h - hc), (ub_, co, zb + h - hc), (ub_, co, zb + h), (ua_, co, za + h)], (0, 1, 0), LIME)
        mb.face([(ua_, -ci, za + h - hc), (ub_, -ci, zb + h - hc), (ub_, -ci, zb + h), (ua_, -ci, za + h)],
                (0, -1, 0), LIME)
        mb.face([(ua_, 0, za + h - hc), (ub_, 0, zb + h - hc), (ub_, co, zb + h - hc), (ua_, co, za + h - hc)],
                (0, 0, -1), LIME)
        mb.face([(ua_, -t, za + h - hc), (ub_, -t, zb + h - hc), (ub_, -ci, zb + h - hc), (ua_, -ci, za + h - hc)],
                (0, 0, -1), LIME)
    for (u_, z_), sgn, on in ((pr[0], -1, caps[0]), (pr[-1], 1, caps[1])):
        if on:
            mb.face([(u_, 0, z_), (u_, -t, z_ - 0.05), (u_, -t, z_ + h - hc), (u_, 0, z_ + h - hc)], (sgn, 0, 0), LIME)
            mb.face([(u_, -ci, z_ + h - hc), (u_, co, z_ + h - hc), (u_, co, z_ + h), (u_, -ci, z_ + h)],
                    (sgn, 0, 0), LIME)
    return pr


def plinth(w, ua, ub, ht=0.70, proud=0.10, seg=2.0):
    """Water table: a plinth proud of the wall from below grade to (local grade + ht), stepping with the grade."""
    n = max(1, int(round((ub - ua) / seg)))
    for i in range(n):
        a, b = ua + (ub - ua) * i / n, ua + (ub - ua) * (i + 1) / n
        top = max(w.grade_at(a), w.grade_at(b), w.grade_at((a + b) / 2)) + ht
        w.mb.box(a, b, 0, proud, w.zbot, top, LIME, "FTLR")
        w.trim.box(a - 0.01, b + 0.01, 0, proud + 0.05, top, top + 0.08, LIME, "FTDLR")


def course(w, ua, ub, z, ht=0.22, proud=0.08):
    w.trim.box(ua, ub, 0, proud, z, z + ht, LIME, "FTDLR")


def wedge(mb, u0, u1, w_out, z_lo, z_hi, m=LIME):
    """sloped weathering from (w_out, z_lo) back to (0, z_hi) across u0..u1, with its two side triangles"""
    mb.face([(u0, w_out, z_lo), (u1, w_out, z_lo), (u1, 0, z_hi), (u0, 0, z_hi)], (0, z_hi - z_lo, w_out), m)
    mb.face([(u0, 0, z_lo), (u0, w_out, z_lo), (u0, 0, z_hi)], (-1, 0, 0), m)
    mb.face([(u1, 0, z_lo), (u1, w_out, z_lo), (u1, 0, z_hi)], (1, 0, 0), m)


def pinnacle(mb, cu, cw, z0, z1, r=0.30, spire=1.25):
    """octagonal shaft with a moulded band and a crocket-less spire (cone)"""
    mb.prism(ngon_l(cu, cw, r, 8, math.pi / 8), z0, z1, LIME, top=False)
    mb.prism(ngon_l(cu, cw, r + 0.07, 8, math.pi / 8), z1 - 0.18, z1, LIME, top=False, bottom=True)
    mb.cone(ngon_l(cu, cw, r + 0.02, 8, math.pi / 8), z1, z1 + spire, LIME)
    mb.prism(ngon_l(cu, cw, 0.06, 6), z1 + spire - 0.05, z1 + spire + 0.18, LIME, top=True)


def stone_ring(mb, cu, cz, ro, ri, w0, w1, m, n=16):
    """flat stone ring (front face at w1) with its outer edge band back to w0"""
    po, pi_ = ngon_l(cu, cz, ro, n), ngon_l(cu, cz, ri, n)
    for i in range(n):
        j = (i + 1) % n
        mb.face([(po[i][0], w1, po[i][1]), (po[j][0], w1, po[j][1]), (pi_[j][0], w1, pi_[j][1]),
                 (pi_[i][0], w1, pi_[i][1])], (0, 1, 0), m)
        mb.face([(po[i][0], w0, po[i][1]), (po[j][0], w0, po[j][1]), (po[j][0], w1, po[j][1]),
                 (po[i][0], w1, po[i][1])], (po[i][0] + po[j][0] - 2 * cu, 0, po[i][1] + po[j][1] - 2 * cz), m)


def gablet(mb, c, half, z0, apex, w0, depth, m=LIME, crockets=5, tracery=False):
    """Crocketed gablet proud of the wall: back triangle at w0, raking copings to w0 + depth, finial, and either a
    tracery roundel or (tracery=True) blind tracery: a central mullion with a quatrefoil each side and one over it."""
    wf = w0 + depth
    mb.face([(c - half, w0, z0), (c + half, w0, z0), (c, w0, apex)], (0, 1, 0), m)                     # tympanum
    for sgn in (-1, 1):
        xa, xb = c + sgn * half, c
        L = math.hypot(half, apex - z0)
        dz = 0.26 * L / half                                                     # coping 0.26 m measured square
        for wv, nn in ((wf, (0, 1, 0)),):
            mb.face([(xa, wv, z0), (xb, wv, apex), (xb, wv, apex - dz), (xa, wv, z0 - dz)], nn, m)
        mb.face([(xa, w0, z0), (xb, w0, apex), (xb, wf, apex), (xa, wf, z0)], (sgn * (apex - z0), 0, half), m)
        mb.face([(xa, w0, z0 - dz), (xb, w0, apex - dz), (xb, wf, apex - dz), (xa, wf, z0 - dz)],
                (-sgn * (apex - z0), 0, -half), m)
        mb.face([(xa, w0, z0 - dz), (xa, wf, z0 - dz), (xa, wf, z0), (xa, w0, z0)], (sgn, 0, 0), m)
        for k in range(1, crockets + 1):                                          # crockets on the rake
            f = k / (crockets + 1)
            xu, zu = xa + (xb - xa) * f, z0 + (apex - z0) * f
            mb.box(xu - 0.08, xu + 0.08, wf - 0.18, wf + 0.04, zu - 0.02, zu + 0.14, m, "FTLR")
    mb.prism(ngon_l(c, w0 + depth / 2, 0.12, 6), apex - 0.1, apex + 0.25, m, top=False)                 # finial
    mb.cone(ngon_l(c, w0 + depth / 2, 0.18, 6), apex + 0.25, apex + 0.55, m)
    if tracery:
        # blind tracery (review: Street View shows trefoil/quatrefoil panels either side of a central mullion)
        zt = z0 + (apex - z0) * 0.72
        mb.box(c - 0.05, c + 0.05, w0, w0 + 0.08, z0 + 0.05, zt, m, "FLR")              # central mullion
        r4 = min(0.30, half * 0.17)
        for cu, cz in ((c - half * 0.42, z0 + (apex - z0) * 0.30), (c + half * 0.42, z0 + (apex - z0) * 0.30),
                       (c, zt + r4 * 1.3)):
            for k in range(4):                                                   # four lobes = quatrefoil
                a = math.pi / 4 + k * math.pi / 2
                stone_ring(mb, cu + r4 * 0.55 * math.cos(a), cz + r4 * 0.55 * math.sin(a), r4 * 0.55, r4 * 0.40,
                     w0, w0 + 0.07, m, n=12)
        return
    rc = z0 + (apex - z0) * 0.36                                                  # tracery roundel (quatrefoil ring)
    ring_o = ngon_l(c, rc, min(0.46, half * 0.36), 16)
    ring_i = ngon_l(c, rc, min(0.46, half * 0.36) - 0.09, 16)
    for i in range(16):
        j = (i + 1) % 16
        mb.face([(ring_o[i][0], w0 + 0.10, ring_o[i][1]), (ring_o[j][0], w0 + 0.10, ring_o[j][1]),
                 (ring_i[j][0], w0 + 0.10, ring_i[j][1]), (ring_i[i][0], w0 + 0.10, ring_i[i][1])], (0, 1, 0), m)
        mb.face([(ring_o[i][0], w0, ring_o[i][1]), (ring_o[j][0], w0, ring_o[j][1]),
                 (ring_o[j][0], w0 + 0.10, ring_o[j][1]), (ring_o[i][0], w0 + 0.10, ring_o[i][1])],
                (ring_o[i][0] + ring_o[j][0] - 2 * c, 0, ring_o[i][1] + ring_o[j][1] - 2 * rc), m)


# ================================================================== massing edit: the Forbes entrance bay
BAY = LOB["M_LobbyEntrance"]
BAY_D = 1.35                                            # front slab depth = doorway reveal (lidar door plane v 1.6-1.9)
o = bpy.data.objects["M_LobbyEntrance"]
for vx in o.data.vertices:
    gu, gv = G(vx.co.x, vx.co.y)
    if abs(gv - BAY["v0"]) < 0.05:
        vx.co.x, vx.co.y = W(gu, BAY["v0"] + BAY_D)
o.data.update()

clear_colls()

# ================================================================== levels (NOTES.md "Facades")
Z_DOOR = 3.35        # Forbes door threshold: scaled from the head-on Street View (gablet tips = lidar 10.3)
Z_SIDEWALK = 1.82    # DEM at the foot of the Forbes steps (v -7.7)
Z_MIDLAND = 2.45     # landing between the two flights
# parapet / coping heights over the roof edge: the auditorium edge points sit 0-0.4 m over the roof planes
PAR_AUD, PAR_NB, PAR_SH, PAR_LOW = 0.35, 0.45, 0.45, 0.35
Z_COURSE = 11.2      # string course round the auditorium (above the lobby / link / annex roofs)

# ================================================================== auditorium (octagon)
AUD_EDGES = {}
names = ["S", "SE", "E", "NE", "N", "NW", "W", "SW"]
for i, nm in enumerate(names):
    AUD_EDGES[nm] = (OCT[i], OCT[(i + 1) % 8])


def aud_wall(nm):
    return Wall(f"Aud_{nm}", *AUD_EDGES[nm])


# S face: above the lobby roof. The big blind pointed arch (all four main faces, 3D obliques), string course, parapet.
w = aud_wall("S")
blind_arch(w, w.at(AUD_UC, 0), 12.20, 7.20, 22.00)
course(w, 0, w.L, Z_COURSE)
parapet(w, aud_roof, PAR_AUD)
finish(w, "FACADE_S")

# E face (service yard): annex below v 18.5, east door at v 24-27.2; blind arch centred on the gable (v 19.9)
w = aud_wall("E")
blind_arch(w, w.at(-615.05, AUD_VC), 11.60, 6.60, 21.90)
course(w, 0, w.L, Z_COURSE)
plinth(w, w.at(-615.05, ANNEX["v1"]), w.at(-615.05, EPORCH["v0"]))
for k, vc in enumerate((20.2, 22.6)):                       # two small lancets lighting the side aisle under the arch
    lancet(w, w.at(-615.05, vc), 3.2, 0.80, 5.6, tag=f"Low{k}")
parapet(w, aud_roof, PAR_AUD)
finish(w, "FACADE_E")

# W face (west lawn, over the link): blind arch, course, parapet
w = aud_wall("W")
blind_arch(w, w.at(-635.9, AUD_VC), 11.60, 6.60, 21.90)
course(w, 0, w.L, Z_COURSE)
parapet(w, aud_roof, PAR_AUD)
finish(w, "FACADE_W")

# N face: only its gable shows over the north block roof (ridge 20.85); pointed window in it (Google 3D N oblique)
w = aud_wall("N")
lancet(w, w.at(AUD_UC, 0), 21.10, 0.75, 23.20, tag="Gable")
parapet(w, aud_roof, PAR_AUD)
finish(w, "FACADE_N")


# chamfers: south pair carry the tall buttresses with canopied niches and pinnacles (Street View + lidar 15-21 just
# outside the chamfer line); north pair only show above the north block, with a pinnacle on the parapet.
def chamfer_buttress(nm, key):
    w = aud_wall(nm)
    c = w.L / 2
    bw, d0, d1, zs, zt = 1.70, 1.00, 0.70, 11.40, 18.30   # lidar: buttress tops 18.6-18.9
    u0, u1 = c - bw / 2, c + bw / 2
    w.mb.box(u0, u1, 0, d0, w.zbot, zs, LIME, "FLR")
    wedge(w.mb, u0, u1, d0, zs, zs + 0.30)                                   # weathering at the set-off
    w.mb.box(u0 + 0.10, u1 - 0.10, 0, d1, zs, zt, LIME, "FLR")
    wedge(w.mb, u0 + 0.10, u1 - 0.10, d1, zt, zt + 0.80)                     # top weathering back into the wall
    plinth(w, 0, u0)
    plinth(w, u1, w.L)
    w.trim.box(u0 - 0.04, u1 + 0.04, 0, d0 + 0.07, w.grade_at(c, 1) + 0.70, w.grade_at(c, 1) + 0.80, LIME, "FTDLR")
    # canopied niche on the buttress face
    nh = hole_c(c, 0.80, 13.0, 16.9)
    nm_ = MB()
    Pn = prof(nh["a"], nh["b"], nh["zsp"], nh["head"])
    nm_.face([(nh["a"], d1 + 0.01, nh["za"]), (nh["b"], d1 + 0.01, nh["za"])]
             + [(x, d1 + 0.01, z) for x, z in reversed(Pn)], (0, 1, 0), DARK)
    surround(nm_, nh, 0.12, 0.10, LIME, w0=d1)
    nm_.box(nh["a"] - 0.20, nh["b"] + 0.20, d1, d1 + 0.22, 12.70, 13.00, LIME, "FTDLR")             # corbel
    gablet(nm_, c, 0.62, 17.00, 18.00, d1 + 0.01, 0.16, crockets=3)   # 1 cm proud: no coplanar faces
    emit(f"F_{w.name}_Niche", nm_, w.M, "TRIM_DETAIL", collide=False)
    # pinnacle cluster: centre pinnacle off the top weathering, two smaller ones on the parapet corners
    pn = MB()
    pinnacle(pn, c, d1 * 0.5, zt + 0.3, 20.00, r=0.32, spire=1.00)
    emit(f"F_{w.name}_Pinnacle", pn, w.M, "TRIM_DETAIL", collide=False)
    course(w, 0, u0, Z_COURSE)
    course(w, u1, w.L, Z_COURSE)
    parapet(w, aud_roof, PAR_AUD)
    finish(w, key)


chamfer_buttress("SE", "FACADE_E")
chamfer_buttress("SW", "FACADE_W")
for nm in ("NE", "NW"):
    w = aud_wall(nm)
    pr = parapet(w, aud_roof, PAR_AUD)
    c = w.L / 2
    zc = aud_roof(*w.plan(c)) + PAR_AUD
    pn = MB()
    pinnacle(pn, c, -0.15, zc - 0.05, zc + 0.60, r=0.26, spire=0.70)
    emit(f"F_{w.name}_Pinnacle", pn, w.M, "TRIM_DETAIL", collide=False)
    if nm == "NE":
        ue = w.at(-617.49, 27.74)
        plinth(w, 0, ue)
        course(w, 0, ue, Z_COURSE)
    finish(w, "FACADE_N")


# ================================================================== north block (stage house, towards the Cathedral)
NB_EDGES = [(NB_POLY[i], NB_POLY[(i + 1) % len(NB_POLY)]) for i in range(len(NB_POLY))]
NB_NAMES = ["S", "E", "NE", "NNE", "N", "NNW", "NW", "W"]
for nm, (p0, p1) in zip(NB_NAMES, NB_EDGES):
    if nm == "S":
        continue                                            # inside the auditorium
    w = Wall(f"NB_{nm}", p0, p1)
    ua = w.at(-617.49, 27.9) if nm == "E" else 0.0
    ub = w.at(-635.75, 26.0) if nm == "W" else w.L
    if nm == "W":
        ua = 0.0
    c = (ua + ub) / 2
    if nm == "N":                                           # tall two-light window over the north porch
        lancet(w, c, 9.6, 1.70, 16.2, lights=2, tag="Great")
    elif nm in ("E", "W"):
        for k, f in enumerate((0.30, 0.72)):
            uu = ua + (ub - ua) * f
            lancet(w, uu, 8.6, 0.85, 11.3, tag=f"L1_{k}")
            lancet(w, uu, 13.0, 0.85, 15.8, tag=f"L2_{k}")
    else:
        lancet(w, c, 8.6, 0.85, 11.3, tag="L1")
        lancet(w, c, 13.0, 0.85, 15.8, tag="L2")
        if nm in ("NE", "NNE", "NNW", "NW"):                # low row near terrace level (review: Google 3D N oblique)
            zl = round(w.grade_at(c, 0.6) + 1.4, 2)
            lancet(w, c, zl, 0.70, zl + 1.10, head=None, e=0.14, tag="L0")
    if nm != "N":
        plinth(w, ua, ub)
    course(w, ua, ub, 7.9)
    parapet(w, nb_roof, PAR_NB, ua=ua, ub=ub)
    finish(w, "FACADE_N")

# corner buttresses of the polygonal north end (plan frame), stone weatherings
bt = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
for i in range(2, 8):
    p = NB_POLY[i]
    a_, b_ = NB_POLY[i - 1], NB_POLY[(i + 1) % len(NB_POLY)]
    d1 = Vector((p[0] - a_[0], p[1] - a_[1])).normalized()
    d2 = Vector((b_[0] - p[0], b_[1] - p[1])).normalized()
    n1, n2 = Vector((d1.y, -d1.x)), Vector((d2.y, -d2.x))
    bis = (n1 + n2).normalized()
    tng = Vector((-bis.y, bis.x))
    g0 = guv(*p) - 1.0
    for (depth, z0, z1) in ((0.95, g0, 9.0), (0.65, 9.0, 15.6)):
        ring = [Vector(p) + tng * s_ + bis * d_ for s_, d_ in ((-0.4, -0.3), (0.4, -0.3), (0.4, depth), (-0.4, depth))]
        bt.prism([(q.x, q.y) for q in ring], z0, z1, LIME, top=True)
    top = [Vector(p) + tng * s_ + bis * d_ for s_, d_ in ((-0.4, -0.3), (0.4, -0.3), (0.4, 0.65), (-0.4, 0.65))]
    apx = [Vector(p) + tng * s_ + bis * d_ for s_, d_ in ((-0.4, -0.3), (0.4, -0.3))]
    bt.face([(top[2].x, top[2].y, 15.6), (top[3].x, top[3].y, 15.6), (apx[0].x, apx[0].y, 16.7),
             (apx[1].x, apx[1].y, 16.7)], (bis.x, bis.y, 1.0), LIME)
    bt.face([(top[1].x, top[1].y, 15.6), (top[2].x, top[2].y, 15.6), (apx[1].x, apx[1].y, 16.7)], (tng.x, tng.y, 0), LIME)
    bt.face([(top[3].x, top[3].y, 15.6), (top[0].x, top[0].y, 15.6), (apx[0].x, apx[0].y, 16.7)], (-tng.x, -tng.y, 0), LIME)
emit("F_NB_Buttresses", bt, Matrix.Identity(4), "FACADE_N")

# ================================================================== the Foster Shrine (12 faces)
for i in range(12):
    p0, p1 = SH_POLY[i], SH_POLY[(i + 1) % 12]
    ang = (30 + 30 * i) % 360                                # face normal angle (0 = +u, towards the theatre)
    if ang == 0:
        w = Wall(f"Shrine_{ang:03d}", p0, p1)                # behind the link up to 7.1: parapet only
        parapet(w, flat(SH_EAVE), PAR_SH)
        finish(w, "FACADE_SHRINE")
        continue
    w = Wall(f"Shrine_{ang:03d}", p0, p1)
    c = w.L / 2
    behind_link = ang in (30, 330)
    za = 7.70 if behind_link else 5.40
    lancet(w, c, za, 1.30, 12.30, lights=2, tag="Lancet")
    if not behind_link:
        plinth(w, 0, w.L)
    course(w, 0, w.L, 4.6 if not behind_link else 7.4)
    parapet(w, flat(SH_EAVE), PAR_SH)
    finish(w, "FACADE_SHRINE")
# buttresses at the 12 angles (not the two inside the link), stepped, with weathered tops
sb = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
for i in range(12):
    vang = 15 + 30 * i
    if vang in (345, 15):
        continue
    p = Vector(SH_POLY[i])
    r_ = Vector((math.cos(math.radians(vang)), math.sin(math.radians(vang))))
    t_ = Vector((-r_.y, r_.x))
    g0 = guv(p.x, p.y) - 1.0
    for depth, hw, z0, z1 in ((0.75, 0.30, g0, 8.2), (0.50, 0.26, 8.2, 12.6)):
        ring = [p + t_ * s_ + r_ * d_ for s_, d_ in ((-hw, -0.2), (hw, -0.2), (hw, depth), (-hw, depth))]
        sb.prism([(q.x, q.y) for q in ring], z0, z1, LIME, top=(z1 < 9))
    ring = [p + t_ * s_ + r_ * d_ for s_, d_ in ((-0.26, -0.2), (0.26, -0.2), (0.26, 0.5), (-0.26, 0.5))]
    back = [p + t_ * s_ + r_ * (-0.2) for s_ in (-0.26, 0.26)]
    sb.face([(ring[2].x, ring[2].y, 12.6), (ring[3].x, ring[3].y, 12.6), (back[0].x, back[0].y, 13.6),
             (back[1].x, back[1].y, 13.6)], (r_.x, r_.y, 0.7), LIME)
    sb.face([(ring[1].x, ring[1].y, 12.6), (ring[2].x, ring[2].y, 12.6), (back[1].x, back[1].y, 13.6)], (t_.x, t_.y, 0), LIME)
    sb.face([(ring[3].x, ring[3].y, 12.6), (ring[0].x, ring[0].y, 12.6), (back[0].x, back[0].y, 13.6)], (-t_.x, -t_.y, 0), LIME)
emit("F_Shrine_Buttresses", sb, Matrix.Identity(4), "FACADE_SHRINE")

# ================================================================== the link (shrine corridor, five small casements)
L_ = LINK
w = Wall("Link_S", (L_["u0"], L_["v0"]), (AUD["u0"], L_["v0"]))
for k, uu in enumerate((-640.0, -637.4)):
    lancet(w, w.at(uu, L_["v0"]), 3.9, 0.70, 5.9, tag=f"Casement{k}")
plinth(w, 0, w.L)
parapet(w, flat(L_["top"]), PAR_LOW)
finish(w, "FACADE_W")
w = Wall("Link_W", (L_["u0"], L_["v1"]), (L_["u0"], L_["v0"]))
for k, vv in enumerate((13.5, 23.0, 25.0)):
    lancet(w, w.at(L_["u0"], vv), 3.9, 0.70, 5.9, tag=f"Casement{k + 2}")
plinth(w, 0, w.at(L_["u0"], 21.9))
plinth(w, w.at(L_["u0"], 14.6), w.L)
parapet(w, flat(L_["top"]), PAR_LOW)
finish(w, "FACADE_W")
w = Wall("Link_N", (NB_POLY[0][0], L_["v1"]), (L_["u0"], L_["v1"]))
plinth(w, 0, w.L)
parapet(w, flat(L_["top"]), PAR_LOW)
finish(w, "FACADE_W")

# ================================================================== the Forbes front (Fred Kelly lobby)
SW_, SE_, LM, LE = LOB["M_Lobby_SW"], LOB["M_Lobby_SE"], LOB["M_Lobby"], LOB["M_Lobby_E"]
# SW piece
w = Wall("LobbySW_S", (SW_["u0"], SW_["v0"]), (SW_["u1"], SW_["v0"]))
# plain ashlar up to the cornice (review: Street View Sep 2026 h 330/350 shows no window on either flanking piece)
plinth(w, 0, w.L)
parapet(w, flat(SW_["top"]), PAR_LOW, caps=(True, False))
finish(w, "FACADE_S")
w = Wall("LobbySW_W", (SW_["u0"], SW_["v1"]), (SW_["u0"], SW_["v0"]))
plinth(w, 0, w.L)
parapet(w, flat(SW_["top"]), PAR_LOW, caps=(False, True))
finish(w, "FACADE_W")
# main lobby: W face (two Connick-glass lancets), the strip over the SW piece
w = Wall("Lobby_W", (LM["u0"], LM["v1"]), (LM["u0"], LM["v0"]))
for k, vv in enumerate((7.30, 4.40)):
    lancet(w, w.at(LM["u0"], vv), 4.10, 1.00, 7.60, lights=2, tag=f"Lancet{k}")
plinth(w, 0, w.L)
parapet(w, flat(LM["top"]), PAR_LOW, caps=(True, False))
finish(w, "FACADE_W")
w = Wall("Lobby_S", (LM["u0"], LM["v0"]), (BAY["u0"], LM["v0"]))
parapet(w, flat(LM["top"]), PAR_LOW, caps=(False, True))
finish(w, "FACADE_S")
# east lobby: E face (two lancets), the strip over the SE piece
w = Wall("LobbyE_E", (LE["u1"], LE["v0"]), (LE["u1"], LE["v1"]))
for k, vv in enumerate((5.30, 8.00)):
    lancet(w, w.at(LE["u1"], vv), 4.10, 1.00, 7.60, lights=2, tag=f"Lancet{k}")
plinth(w, 0, w.L)
parapet(w, flat(LE["top"]), PAR_LOW, caps=(True, False))
finish(w, "FACADE_E")
w = Wall("LobbyE_S", (LE["u0"], LE["v0"]), (LE["u1"], LE["v0"]))
parapet(w, flat(LE["top"]), PAR_LOW, caps=(True, False))
finish(w, "FACADE_S")
# SE piece
w = Wall("LobbySE_S", (SE_["u0"], SE_["v0"]), (SE_["u1"], SE_["v0"]))
# plain ashlar (see the SW piece)
plinth(w, 0, w.L)
parapet(w, flat(SE_["top"]), PAR_LOW, caps=(False, True))
finish(w, "FACADE_S")
w = Wall("LobbySE_E", (SE_["u1"], SE_["v0"]), (SE_["u1"], SE_["v1"]))
plinth(w, 0, w.L)
parapet(w, flat(SE_["top"]), PAR_LOW, caps=(True, False))
finish(w, "FACADE_E")

# ---- the entrance bay: 1.35 m deep limestone front, two pointed doorways with red double doors
w = Wall("Entrance", (BAY["u0"], BAY["v0"]), (BAY["u1"], BAY["v0"]))
DOORS_U = [w.at(BAY["u0"] + (BAY["u1"] - BAY["u0"]) / 2 + du, 0) for du in (-2.15, 2.15)]   # gablet tips u -626.6/-622.3
DH = ("pointed", 0.90)
holes = [hole_c(c, 2.20, Z_DOOR, Z_DOOR + 4.60, DH) for c in DOORS_U]
skin(w.mb, 0, w.L, w.zbot, BAY["top"], holes, BAY_D, end_caps=(True, True))
for k, h in enumerate(holes):
    me = door_module(2.20, h["zsp"] - Z_DOOR, DH, leaves=2, gw=-BAY_D + 0.04, m=RED)
    place(f"F_Entrance_Door{k}", me, w.M, h["a"], Z_DOOR)
    surround(w.trim, h, 0.34, 0.12, LIME, za=Z_DOOR)                  # outer moulded order
    # inner order set back in the reveal (same crown radius, narrower span)
    surround(w.trim, dict(h, a=h["a"] + 0.16, b=h["b"] - 0.16,
                          head=("pointed", (0.9 * 2.2 - 0.16) / (2.2 - 0.32))), 0.16, 0.10, LIME, za=Z_DOOR,
             w0=-0.70)
    c = (h["a"] + h["b"]) / 2
    gablet(w.trim, c, 1.72, 8.20, 10.30, 0.03, 0.30, crockets=5, tracery=True)
    # pendant lantern hanging in the doorway arch (review: Street View), bronze frame, glazed body
    lt = MB()
    lw_ = -0.55
    lt.box(c - 0.012, c + 0.012, lw_ - 0.012, lw_ + 0.012, 6.70, h["crown"] - 0.02, DARK, "FBLR")   # rod
    lt.prism(ngon_l(c, lw_, 0.17, 6), 6.12, 6.18, DARK, top=False, bottom=True)                       # base
    lt.prism(ngon_l(c, lw_, 0.15, 6), 6.18, 6.55, GLASS, top=False)                                  # glazed body
    lt.prism(ngon_l(c, lw_, 0.19, 6), 6.55, 6.60, DARK, top=False, bottom=True)                       # cap
    lt.cone(ngon_l(c, lw_, 0.19, 6), 6.60, 6.72, DARK)
    place(f"F_Entrance_Lantern{k}", lt.mesh(f"LANTERN_{k}"), w.M, 0.0, 0.0)
# bay pinnacles: the two corners and the pier between the doorways, shafts from the landing
pn = MB()
for cu in (0.26, w.L / 2, w.L - 0.26):
    pn.box(cu - 0.26, cu + 0.26, 0, 0.46, Z_DOOR, 9.45, LIME, "FLR")
    pn.box(cu - 0.30, cu + 0.30, 0, 0.52, 9.30, 9.45, LIME, "FTDLR")
    pinnacle(pn, cu, 0.24, 9.45, 9.95, r=0.22, spire=0.55)
emit("F_Entrance_Pinnacles", pn, w.M, "FACADE_S")
w.trim.box(-0.05, w.L + 0.05, -BAY_D - 0.02, 0.08, BAY["top"] - 0.02, BAY["top"] + 0.12, LIME, "FTDLR")   # coping
course(w, 0, w.L, Z_DOOR + 4.85, ht=0.18)                                # hood course under the gablets
# plaque between the doors (blue Pitt plaque, wording not legible)
sg = MB()
sg.box(w.L / 2 - 0.17, w.L / 2 + 0.17, 0.46, 0.49, Z_DOOR + 1.55, Z_DOOR + 2.00, LIME, "FTDLR")
ob = emit("SIGN_1", sg, w.M, "FACADE_S", collide=False)
ob["text"] = "(blue University of Pittsburgh plaque on the pier between the doors; wording not legible in Street View)"
# the Forbes steps: door landing, 6 risers, a deep landing, 4 risers to the sidewalk; cheek walls; handrails
st = MB()
W_LAND, TR_UP, TR_LO = 1.90, 0.33, 0.35
st.box(0, w.L, 0, W_LAND, w.zbot, Z_DOOR, LIME, "FTLR")
rh = (Z_DOOR - Z_MIDLAND) / 6
wf = W_LAND
for k in range(1, 6):
    st.box(0, w.L, wf, wf + TR_UP, w.zbot, Z_DOOR - rh * k, LIME, "FTLR")
    wf += TR_UP
W_MID0, W_MID1 = wf, 6.90 + 0.30
st.box(0, w.L, W_MID0, W_MID1, w.zbot, Z_MIDLAND, LIME, "FTLR")
rl = (Z_MIDLAND - Z_SIDEWALK) / 4
wf = W_MID1
for k in range(1, 4):
    st.box(0, w.L, wf, wf + TR_LO, w.zbot, Z_MIDLAND - rl * k, LIME, "FTLR")
    wf += TR_LO
W_FOOT = wf
for u0, u1 in ((-0.45, 0.0), (w.L, w.L + 0.45)):                       # cheek walls (lidar: E cheek top 3.45-3.6)
    st.box(u0, u1, 0, W_MID1, w.zbot, 3.55, LIME, "FTLR")
    st.box(u0, u1, W_MID1, W_FOOT, w.zbot, 2.80, LIME, "FTLR")
    st.box(u0 - 0.04, u1 + 0.04, W_MID1 - 0.04, W_MID1 + 0.04, 3.55, 3.62, LIME, "FTDLR")
emit("F_Entrance_Steps", st, w.M, "FACADE_S")
rl_ = MB()
for uu in (0.22, w.L - 0.22):
    for (wa, za), (wb, zb) in (((W_LAND - 0.1, Z_DOOR), (W_MID0 + 0.1, Z_MIDLAND)),
                               ((W_MID1 - 0.1, Z_MIDLAND), (W_FOOT + 0.1, Z_SIDEWALK))):
        ra, rb = za + 0.90, zb + 0.90
        n = 6
        for i in range(n):
            x0, x1 = wa + (wb - wa) * i / n, wa + (wb - wa) * (i + 1) / n
            z0, z1 = ra + (rb - ra) * i / n, ra + (rb - ra) * (i + 1) / n
            rl_.face([(uu - 0.025, x0, z0), (uu - 0.025, x1, z1), (uu - 0.025, x1, z1 + 0.05),
                      (uu - 0.025, x0, z0 + 0.05)], (-1, 0, 0), DARK)
            rl_.face([(uu + 0.025, x0, z0), (uu + 0.025, x1, z1), (uu + 0.025, x1, z1 + 0.05),
                      (uu + 0.025, x0, z0 + 0.05)], (1, 0, 0), DARK)
            rl_.face([(uu - 0.025, x0, z0 + 0.05), (uu + 0.025, x0, z0 + 0.05), (uu + 0.025, x1, z1 + 0.05),
                      (uu - 0.025, x1, z1 + 0.05)], (0, 0, 1), DARK)
        for f in (0.0, 0.5, 1.0):
            x, zt_, zg = wa + (wb - wa) * f, ra + (rb - ra) * f, za + (zb - za) * f
            rl_.box(uu - 0.025, uu + 0.025, x - 0.025, x + 0.025, zg - 0.02, zt_, DARK, "FBLR")         # posts
emit("F_Entrance_Rails", rl_, w.M, "RAIL_DETAIL", collide=False)
finish(w, "FACADE_S")
# the bay's two side returns above the flanking pieces
for nm, p0, p1, z0 in (("EntranceW", (BAY["u0"], BAY["v1"]), (BAY["u0"], BAY["v0"] + BAY_D), SW_["top"]),
                       ("EntranceE", (BAY["u1"], BAY["v0"] + BAY_D), (BAY["u1"], BAY["v1"]), SE_["top"])):
    w = Wall(nm, p0, p1)
    w.trim.box(0, w.L, -0.02, 0.08, BAY["top"] - 0.02, BAY["top"] + 0.12, LIME, "FTDLR")
    finish(w, "FACADE_S")

# ================================================================== east annex, east stage door, north porch
X = ANNEX
w = Wall("Annex_E", (X["u1"], X["v0"]), (X["u1"], X["v1"]))
for k, vv in enumerate((14.4, 16.8)):
    lancet(w, w.at(X["u1"], vv), 2.9, 0.80, 4.9, head=None, tag=f"W1_{k}")
    lancet(w, w.at(X["u1"], vv), 5.9, 0.80, 7.7, head=None, tag=f"W2_{k}")
plinth(w, 0, w.L)
course(w, 0, w.L, 5.35, ht=0.18)
finish(w, "FACADE_E")
w = Wall("Annex_S", (X["u0"], X["v0"]), (X["u1"], X["v0"]))
# review (Forbes pano h 350): a band of three narrow lights under the coping, a recessed blind panel lower down
for k, du in enumerate((-0.75, 0.0, 0.75)):
    lancet(w, w.L / 2 + du, 5.9, 0.45, 7.7, head=None, e=0.10, tag=f"W2_{k}")
pnl = hole_c(w.L / 2, 1.50, 2.9, 4.9, None)
surround(w.trim, pnl, 0.12, 0.10, LIME)                                   # raised frame: the panel reads sunk 0.10
w.trim.box(pnl["a"] - 0.18, pnl["b"] + 0.18, 0, 0.17, 2.74, 2.9, LIME, "FTDLR")
plinth(w, 0, w.L)
course(w, 0, w.L, 5.35, ht=0.18)
finish(w, "FACADE_E")
w = Wall("Annex_N", (X["u1"], X["v1"]), (X["u0"], X["v1"]))
lancet(w, w.L / 2, 5.9, 0.80, 7.7, head=None, tag="W2")
plinth(w, 0, w.L)
course(w, 0, w.L, 5.35, ht=0.18)
finish(w, "FACADE_E")
cp = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))                     # coping round the annex parapet ring
ring = [(X["u0"], X["v0"]), (X["u1"], X["v0"]), (X["u1"], X["v1"]), (X["u0"], X["v1"])]
for (ua_, va_), (ub_, vb_) in zip(ring, ring[1:] + ring[:1]):
    du, dv = ub_ - ua_, vb_ - va_
    L = math.hypot(du, dv)
    nu, nv = dv / L, -du / L
    q = [(ua_ + nu * 0.06, va_ + nv * 0.06), (ub_ + nu * 0.06, vb_ + nv * 0.06),
         (ub_ - nu * 0.35, vb_ - nv * 0.35), (ua_ - nu * 0.35, va_ - nv * 0.35)]
    cp.prism(q, X["top"] - 0.02, X["top"] + 0.12, LIME, bottom=True)
emit("F_Annex_Coping", cp, Matrix.Identity(4), "TRIM_DETAIL", collide=False)

# east stage door (theatre's east door, from the service yard; ground 1.25): pointed door, step, coping
X = EPORCH
w = Wall("EastDoor_E", (X["u1"], X["v0"]), (X["u1"], X["v1"]))
c = w.L / 2
g = w.grade_at(c, 1.0)
zd = round(g + 0.10, 2)
hd = hole_c(c, 1.60, zd, zd + 2.95)
place("F_EastDoor_Door", door_module(1.60, hd["zsp"] - zd, hd["head"], leaves=2, m=DARK, tymp=False), w.M, hd["a"], zd)
surround(w.trim, hd, 0.25, 0.16, LIME)
w.mb.box(c - 1.3, c + 1.3, 0, 1.10, w.zbot, zd, LIME, "FTLR")           # threshold slab, one 0.10 step to the yard
plinth(w, 0, c - 1.3)
plinth(w, c + 1.3, w.L)
parapet(w, flat(X["top"]), PAR_LOW)
finish(w, "FACADE_E")
w = Wall("EastDoor_S", (X["u0"], X["v0"]), (X["u1"], X["v0"]))
parapet(w, flat(X["top"]), PAR_LOW)
plinth(w, 0, w.L)
finish(w, "FACADE_E")
w = Wall("EastDoor_N", (X["u1"], X["v1"]), (X["u0"], X["v1"]))
parapet(w, flat(X["top"]), PAR_LOW)
plinth(w, 0, w.L)
finish(w, "FACADE_E")

# north porch (towards the Cathedral terrace, ground 4.7): pointed door, landing, parapet
X = PORCH
w = Wall("Porch_N", (X["u1"], X["v1"]), (X["u0"], X["v1"]))
c = w.L / 2
g = w.grade_at(c, 1.0)
zd = round(g + 0.12, 2)
hd = hole_c(c, 1.80, zd, zd + 3.10)
place("F_Porch_Door", door_module(1.80, hd["zsp"] - zd, hd["head"], leaves=2, m=DARK), w.M, hd["a"], zd)
surround(w.trim, hd, 0.28, 0.16, LIME)
w.mb.box(c - 1.4, c + 1.4, 0, 1.20, w.zbot, zd, LIME, "FTLR")
plinth(w, 0, c - 1.4)
plinth(w, c + 1.4, w.L)
parapet(w, flat(X["top"]), PAR_LOW)
finish(w, "FACADE_N")
for nm, p0, p1 in (("Porch_E", (X["u1"], 41.75), (X["u1"], X["v1"])),          # NB N face at v 41.75
                   ("Porch_W", (X["u0"], X["v1"]), (X["u0"], 41.40))):         # NB NNW face at u -630.1
    w = Wall(nm, p0, p1)
    plinth(w, 0, w.L)
    parapet(w, flat(X["top"]), PAR_LOW)
    finish(w, "FACADE_N")


# ================================================================== roofs: copper standing seams, ridge / valley / hip caps
def beam(mb, p0, p1, wd, ht, m):
    a, b = Vector(p0), Vector(p1)
    t = (b - a).normalized()
    s = t.cross(Vector((0, 0, 1)))
    if s.length < 1e-6:
        s = Vector((1, 0, 0))
    s.normalize()
    up = s.cross(t).normalized()
    if up.z < 0:
        up = -up
    c = [(-wd / 2, 0.0), (wd / 2, 0.0), (wd / 2, ht), (-wd / 2, ht)]
    P0 = [a + s * x + up * y for x, y in c]
    P1 = [b + s * x + up * y for x, y in c]
    for i in (1, 2, 3):                                     # no underside: it sits on the roof
        j = (i + 1) % 4
        nrm = (s * (c[i][0] + c[j][0]) + up * (c[i][1] + c[j][1] - ht))
        mb.face([tuple(v) for v in (P0[i], P0[j], P1[j], P1[i])], tuple(nrm), m)
    mb.face([tuple(v) for v in P0], tuple(-t), m)
    mb.face([tuple(v) for v in P1], tuple(t), m)


def gp(u, v, z):
    return (*W(u, v), z)


A = AUD
cs, cn = A["chS"], A["chN"]


def oct_u(v):
    lo = A["u0"] + max(0.0, cs - (v - A["v0"]), (v - (A["v1"] - cn)))
    hi = A["u1"] - max(0.0, cs - (v - A["v0"]), (v - (A["v1"] - cn)))
    return lo, hi


def oct_v(u):
    lo = A["v0"] + max(0.0, cs - (u - A["u0"]), cs - (A["u1"] - u))
    hi = A["v1"] - max(0.0, cn - (u - A["u0"]), cn - (A["u1"] - u))
    return lo, hi


kw, ke = GABLE_V[0][1], -GABLE_V[1][1]
ks, kn = GABLE_U[0][2], -GABLE_U[1][2]
seams = MB(mapf=lambda x, y, z: Vector((x, y, z)))
caps = MB(mapf=lambda x, y, z: Vector((x, y, z)))
SP, SW_W, SH_ = 0.60, 0.05, 0.05
# auditorium: the E/W-sloping gable (ridge along v at AUD_UC) is the top near the S and N faces; seams along u
v = A["v0"] + 0.30
while v < A["v1"] - 0.25:
    k_ns = ks if v < AUD_VC else kn
    reach = k_ns * abs(v - AUD_VC)
    lo, hi = oct_u(v)
    for sgn, kk in ((-1, kw), (1, ke)):
        dmax = min(reach / kk, (AUD_UC - lo) if sgn < 0 else (hi - AUD_UC)) - 0.30
        if dmax > 0.4:
            ua, ub = AUD_UC + sgn * 0.12, AUD_UC + sgn * dmax
            beam(seams, gp(ua, v, aud_roof(ua, v) + 0.005), gp(ub, v, aud_roof(ub, v) + 0.005), SW_W, SH_, COPPER)
    v += SP
# the N/S-sloping gable (ridge along u at AUD_VC) is the top near the E and W faces; seams along v
u = A["u0"] + 0.30
while u < A["u1"] - 0.25:
    k_ew = kw if u < AUD_UC else ke
    reach = k_ew * abs(u - AUD_UC)
    lo, hi = oct_v(u)
    for sgn, kk in ((-1, ks), (1, kn)):
        dmax = min(reach / kk, (AUD_VC - lo) if sgn < 0 else (hi - AUD_VC)) - 0.30
        if dmax > 0.4:
            va, vb = AUD_VC + sgn * 0.12, AUD_VC + sgn * dmax
            beam(seams, gp(u, va, aud_roof(u, va) + 0.005), gp(u, vb, aud_roof(u, vb) + 0.005), SW_W, SH_, COPPER)
    u += SP
# ridge caps (both ridges at the full height) and the four valley flashings down to the chamfers
beam(caps, gp(A["u0"] + 0.25, AUD_VC, AUD_H), gp(A["u1"] - 0.25, AUD_VC, AUD_H), 0.30, 0.12, COPPER)
beam(caps, gp(AUD_UC, A["v0"] + 0.25, AUD_H), gp(AUD_UC, A["v1"] - 0.25, AUD_H), 0.30, 0.12, COPPER)
for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    k_u = kw if su < 0 else ke
    k_v = ks if sv < 0 else kn
    # valley: k_u * du = k_v * dv; march out until it leaves the octagon
    du_dir, dv_dir = 1.0 / k_u, 1.0 / k_v
    nrm_ = math.hypot(du_dir, dv_dir)
    du_dir, dv_dir = du_dir / nrm_, dv_dir / nrm_
    s = 0.0
    while True:
        uu, vv = AUD_UC + su * du_dir * (s + 0.1), AUD_VC + sv * dv_dir * (s + 0.1)
        lo, hi = oct_u(vv)
        if not (lo + 0.35 < uu < hi - 0.35 and A["v0"] + 0.35 < vv < A["v1"] - 0.35):
            break
        s += 0.1
    ua, va = AUD_UC + su * du_dir * 0.2, AUD_VC + sv * dv_dir * 0.2
    ub, vb = AUD_UC + su * du_dir * s, AUD_VC + sv * dv_dir * s
    beam(caps, gp(ua, va, aud_roof(ua, va)), gp(ub, vb, aud_roof(ub, vb)), 0.36, 0.03, COPPER)
# north block: seams along u on the gable slopes (pure gable for v 30.6 .. 35.6), ridge cap to the hip
for k in range(9):
    v = 30.9 + 0.6 * k
    for u_end in (NB_POLY[0][0] + 0.35, NB_POLY[1][0] - 0.35):
        sgn = 1 if u_end > NB_UC else -1
        ua = NB_UC + sgn * 0.12
        beam(seams, gp(ua, v, nb_roof(ua, v) + 0.005), gp(u_end, v, nb_roof(u_end, v) + 0.005), SW_W, SH_, COPPER)
v_r = 30.6
while nb_roof(NB_UC, v_r + 0.1) > NB_H - 0.01:
    v_r += 0.1
beam(caps, gp(NB_UC, 30.6, NB_H), gp(NB_UC, v_r, NB_H), 0.30, 0.12, COPPER)
# shrine: 12 hip caps, 5 seams per face, finial
Rv = SH_AP / math.cos(math.radians(15))
apex = Vector((*W(*SH_C), SH_TOP))
for i in range(12):
    p = SH_POLY[i]
    beam(caps, gp(p[0], p[1], SH_EAVE + 0.02), tuple(apex), 0.22, 0.08, COPPER)
    q = SH_POLY[(i + 1) % 12]
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    half = math.hypot(q[0] - p[0], q[1] - p[1]) / 2
    tu, tv = (q[0] - p[0]) / (2 * half), (q[1] - p[1]) / (2 * half)
    for s_ in (-1.15, -0.58, 0.0, 0.58, 1.15):
        e0 = (mid[0] + tu * s_, mid[1] + tv * s_)
        fmax = 1.0 - abs(s_) / half - 0.08
        e1 = (e0[0] + (SH_C[0] - mid[0]) * fmax, e0[1] + (SH_C[1] - mid[1]) * fmax)
        z1 = SH_EAVE + (SH_TOP - SH_EAVE) * fmax
        beam(seams, gp(e0[0], e0[1], SH_EAVE + 0.005), gp(e1[0], e1[1], z1 + 0.005), SW_W, SH_, COPPER)
fn = MB(mapf=lambda x, y, z: Vector((*W(x, y), z)))
fn.prism(ngon_l(SH_C[0], SH_C[1], 0.30, 12), SH_TOP - 0.15, SH_TOP + 0.05, COPPER, top=True)
fn.prism(ngon_l(SH_C[0], SH_C[1], 0.07, 6), SH_TOP + 0.05, SH_TOP + 0.45, DARK, top=False)
fn.cone(ngon_l(SH_C[0], SH_C[1], 0.12, 6), SH_TOP + 0.45, SH_TOP + 0.70, DARK)
emit("F_Shrine_Finial", fn, Matrix.Identity(4), "ROOFS", collide=False)
emit("F_Roof_Seams", seams, Matrix.Identity(4), "ROOF_DETAIL", collide=False)
emit("F_Roof_Caps", caps, Matrix.Identity(4), "ROOFS", collide=False)


# ------------------------------------------------------------------ UVs on the massing, detail collections, report, save
def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


for o in bpy.data.collections[PFX + "MASSING"].objects:
    if o.type == "MESH":
        box_uv(o.data)
for cname, c in COLLS.items():
    if cname.endswith("_DETAIL"):
        c["cm_collide"] = 0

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
