"""Frick Fine Arts Building (University of Pittsburgh, 1962-65) PASS 2: facades + roofs.  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/frick_fine_arts.blend \
        --python blender/reference/frick_fine_arts/src/facades.py

1. re-runs massing.py in-process (no save) with every outer wall, the pavilion faces into the entrance recess and the
   court walls moved D = 0.30 m inward, so a 0.30 m limestone skin with real recessed openings stands on the lidar
   wall line,
2. rebuilds the cloister lean-tos: the walk is closed at a glazed round-arched arcade 0.45 m inside the court eave
   (5 arches on the long sides, 4 on the short ones), the eave overhangs the arcade, and the court floor is 2.75,
3. skins: two storeys of tall lower windows and square upper windows (2 bays per pavilion front, 9 per wing side), the
   three panelled wooden entrance doors with cornice hoods, the Frick portrait roundel, SIGN_1 (the carved inscription),
   plinth, string course, frieze, dentil cornice,
4. the entrance terrace (2.45) with its balustrade and the two curved stair arms of the horseshoe down to the plaza,
5. cupola: arched windows on the rotunda block, oculi on the drum, cornices, hip caps; roof ridge/hip caps, the rear
   wing's flat ridge deck as membrane with its two rooftop units; annex copings; the SW service door,
6. box UVs, report, save.

Plan frame of massing.py (TH = 59.4 deg; u runs NE, v runs NW, +v = the front on Schenley Plaza).  Each wall is a local
frame (s along the wall, w outward, z up) from plan point p0 to p1, outside on the right.

Imagery (reference only, nothing saved or traced): Google 3D from NW (front), top-down, SE (rear), S, NE; Street View
user panoramas at the Mary Schenley fountain (May 2014, Nov 2016).  See NOTES.md "Facades".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/frick_fine_arts/src"
PARENT = "FRICK_FINE_ARTS"
PFX = PARENT + "_"
D = 0.30            # skin depth: openings are recessed this far behind the wall line
GL = -D + 0.15      # glass plane: 0.15 m reveal, 0.15 m clear of the massing behind (no z-fight at range)
DR = -D + 0.10      # door leaf plane

# ------------------------------------------------------------------ fresh massing (in-process, no save), walls set back D
_ms = (SRC / "massing.py").read_text(encoding="utf-8")
_rep = [("bpy.ops.wm.save_mainfile()", "pass"),
        ("o = OVH\n", f"o = OVH + {D}\n"),
        ("U_CRT_W - OVH_CRT, U_CRT_E + OVH_CRT, V_CRT_S - OVH_CRT, V_CRT_N + OVH_CRT",
         f"U_CRT_W - OVH_CRT - {D}, U_CRT_E + OVH_CRT + {D}, V_CRT_S - OVH_CRT - {D}, V_CRT_N + OVH_CRT + {D}"),
        # export pass: the rotunda block's SE wall moves D back behind a skin with real arch / slit openings
        ('box("M_CupolaBase", b["u0"] + bo, b["u1"] - bo, b["v0"] + bo,',
         f'box("M_CupolaBase", b["u0"] + bo, b["u1"] - bo, b["v0"] + bo + {D},'),
        # export pass: the SW annex deck sits 0.02 under its flush 1.95 coping (no coplanar overlap)
        ('gz(r_), s_["top"], "MAT_Limestone", "MAT_RoofMembraneLight")',
         'gz(r_), s_["top"] - 0.02, "MAT_Limestone", "MAT_RoofMembraneLight")')]
for a, b in _rep:
    assert a in _ms, a
    _ms = _ms.replace(a, b)
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
DZ, X0, Y0, CELL, NXD, NYD = NS["DZ"], NS["X0"], NS["Y0"], NS["CELL"], NS["NX"], NS["NY"]
MCOLL = NS["coll"]
OVH, OVH_CRT = NS["OVH"], NS["OVH_CRT"]
COURT, LEAN, CUP, DRUM = NS["COURT"], NS["LEAN"], NS["CUP_BASE"], NS["DRUM"]
REAR_ANNEX, SW_ANNEX, NE_ANNEX = NS["REAR_ANNEX"], NS["SW_ANNEX"], NS["NE_ANNEX"]

# wall lines (the lidar facade, as massing.py had them before the set-back)
U_SW = NS["U_SW"] + OVH            # -586.55
U_SWR = NS["U_SW_REAR"] + OVH      # -588.10
U_NE = NS["U_NE"] - OVH            # -542.40
U_NEX = NS["U_NE_EXT"] - OVH       # -531.20
V_R = NS["V_REAR"] + OVH           # 190.27
V_NEX = NS["V_NE_EXT"] - OVH       # 205.35
V_FSW = NS["V_FRONT_SW"] - OVH     # 244.25
V_FNE = NS["V_FRONT_NE"] - OVH     # 244.05
V_REC = NS["V_RECESS"] - OVH       # 240.45
U_CW = NS["U_CRT_W"] - OVH_CRT     # -574.35
U_CE = NS["U_CRT_E"] + OVH_CRT     # -555.15
V_CS = NS["V_CRT_S"] - OVH_CRT     # 209.35
V_CN = NS["V_CRT_N"] + OVH_CRT     # 230.50


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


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


LIME, TILE, MEMB = "MAT_Limestone", "MAT_RoofTileRed", "MAT_RoofMembraneLight"   # massing.py materials
GLASS, DARK, WOOD, PAVE = "MAT_GlassDark", "MAT_DarkBronze", "MAT_DoorWood", "MAT_Concrete"
mat(GLASS, (0.08, 0.10, 0.12), 0.06, 0.3, cull=False)    # shared
mat(DARK, (0.12, 0.10, 0.08), 0.5, 0.4)                   # shared: window frames, lanterns, service door
mat(WOOD, (0.30, 0.18, 0.10), 0.6, 0.0)                   # the panelled oak entrance doors (Street View)
mat(PAVE, (0.66, 0.64, 0.60), 0.9, 0.0)                   # shared: terrace / court / stair paving


# ------------------------------------------------------------------ mesh builder (wall-local (s, w, z))
def V(u, w, z):
    return Vector((u, -w, z))


def PV(u, v, z):
    """plan frame -> world"""
    return Vector((*W(u, v), z))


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
        for i in range(len(P)):
            cr += P[i].cross(P[(i + 1) % len(P)])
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
        area = sum(ring[i][0] * ring[(i + 1) % n][1] - ring[(i + 1) % n][0] * ring[i][1] for i in range(n))
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            # outward normal of a CCW (area > 0) ring is (dy, -dx)
            dx, dy = b[0] - a[0], b[1] - a[1]
            nrm = (dy, -dx, 0) if area > 0 else (-dy, dx, 0)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], nrm, m)
        if top:
            s.face([(p[0], p[1], z1) for p in ring], (0, 0, 1), m_top or m)
        if bottom:
            s.face([(p[0], p[1], z0) for p in ring], (0, 0, -1), m)

    def obox(s, a, b, hw, z0, z1, m, ends=True):
        """box along the plan chord a -> b (half width hw), z0..z1 (plan-frame builder only)"""
        du, dv = b[0] - a[0], b[1] - a[1]
        L = math.hypot(du, dv)
        if L < 1e-4 or z1 - z0 < 1e-4:
            return
        nu, nv = -dv / L * hw, du / L * hw
        ring = [(a[0] - nu, a[1] - nv), (b[0] - nu, b[1] - nv), (b[0] + nu, b[1] + nv), (a[0] + nu, a[1] + nv)]
        for i in range(4):
            if not ends and i in (1, 3):
                continue
            p, q = ring[i], ring[(i + 1) % 4]
            mu, mv = (p[0] + q[0]) / 2 - (a[0] + b[0]) / 2, (p[1] + q[1]) / 2 - (a[1] + b[1]) / 2
            s.face([(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)], (mu, mv, 0), m)
        s.face([(p[0], p[1], z1) for p in ring], (0, 0, 1), m)
        s.face([(p[0], p[1], z0) for p in ring], (0, 0, -1), m)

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
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
        ng = [f for f in bm.faces if len(f.verts) > 4]
        if ng:
            bmesh.ops.triangulate(bm, faces=ng, quad_method="BEAUTY", ngon_method="EAR_CLIP")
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


# ------------------------------------------------------------------ round heads
ARCN = 10


def head_rise(a, b, head):
    return 0.0 if head is None else (b - a) / 2


def prof(a, b, zsp, head, n=ARCN):
    if head is None:
        return [(a, zsp), (b, zsp)]
    r, m = (b - a) / 2, (a + b) / 2
    return [(m + r * math.cos(math.pi - math.pi * i / n), zsp + r * math.sin(math.pi - math.pi * i / n)) for i in range(n + 1)]


def head_z(P, x):
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        if min(x0, x1) - 1e-6 <= x <= max(x0, x1) + 1e-6 and abs(x1 - x0) > 1e-9:
            return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return P[0][1]


def hole(a, b, za, zsp, head=None, **o):
    return dict(a=a, b=b, za=za, zsp=zsp, head=head, crown=zsp + head_rise(a, b, head), **o)


def skin(mb, ua, ub, z0, z1, holes, d, m=LIME):
    """Masonry slab from w = 0 back to w = -d with headed holes through it (reveals d deep)."""
    H = [h for h in holes if h["a"] >= ua - 1e-4 and h["b"] <= ub + 1e-4 and h["crown"] > z0 and h["za"] < z1]
    zs = sorted({z0, z1} | {max(h["za"], z0) for h in H} | {min(h["crown"], z1) for h in H}
                | {min(max(h["zsp"], z0), z1) for h in H})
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
        mb.face([(a, 0, za), (a, -d, za), (a, -d, zsp), (a, 0, zsp)], (1, 0, 0), m)
        mb.face([(b, 0, za), (b, -d, za), (b, -d, zsp), (b, 0, zsp)], (-1, 0, 0), m)
        mb.rect_z(a, b, 0, -d, za, 1, m)
        if h["head"] is None:
            mb.rect_z(a, b, 0, -d, zsp, -1, m)
        else:
            P = prof(a, b, zsp, h["head"])
            ic = len(P) // 2
            for i in range(ic):                                   # spandrel fans up to the crown line
                mb.face([(a, 0, h["crown"]), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
            for i in range(ic, len(P) - 1):
                mb.face([(b, 0, h["crown"]), (P[i][0], 0, P[i][1]), (P[i + 1][0], 0, P[i + 1][1])], (0, 1, 0), m)
            for p, q in zip(P, P[1:]):                            # intrados
                mu, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                mb.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], -d, q[1]), (p[0], -d, p[1])],
                        ((a + b) / 2 - mu, 0, zsp - mz), m)
    mb.rect_z(ua, ub, 0, -d, z1, 1, m)


def surround(mb, h, e, t, m=LIME, w0=0.0):
    """Moulded architrave proud of the wall (w0 .. w0 + t): jamb strips e wide, a lintel or an archivolt."""
    a, b, za, zsp, head = h["a"], h["b"], h["za"], h["zsp"], h["head"]
    t1 = w0 + t
    mb.box(a - e, a, w0, t1, za, zsp, m, "FTDLR")
    mb.box(b, b + e, w0, t1, za, zsp, m, "FTDLR")
    if head is None:
        mb.box(a - e, b + e, w0, t1, zsp, zsp + e, m, "FTDLR")
        return
    P1, P2 = prof(a, b, zsp, head), prof(a - e, b + e, zsp, head)
    for i in range(len(P1) - 1):
        p, q, p2, q2 = P1[i], P1[i + 1], P2[i], P2[i + 1]
        mb.face([(p[0], t1, p[1]), (q[0], t1, q[1]), (q2[0], t1, q2[1]), (p2[0], t1, p2[1])], (0, 1, 0), m)
        mu, mz = (p2[0] + q2[0]) / 2, (p2[1] + q2[1]) / 2
        mb.face([(p2[0], w0, p2[1]), (q2[0], w0, q2[1]), (q2[0], t1, q2[1]), (p2[0], t1, p2[1])],
                (mu - (a + b) / 2, 0, mz - zsp), m)


def disc(mb, cs, cz, r, w, m, n=20, sign=1):
    mb.face([(cs + r * math.cos(2 * math.pi * k / n), w, cz + r * math.sin(2 * math.pi * k / n)) for k in range(n)],
            (0, sign, 0), m)


def ring(mb, cs, cz, ro, ri, w0, w1, m, n=20):
    """annulus ro..ri standing out of the wall from w0 to w1 (front face + outer rim)"""
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        po = [(cs + ro * math.cos(a), cz + ro * math.sin(a)) for a in (a0, a1)]
        pi_ = [(cs + ri * math.cos(a), cz + ri * math.sin(a)) for a in (a0, a1)]
        mb.face([(po[0][0], w1, po[0][1]), (po[1][0], w1, po[1][1]), (pi_[1][0], w1, pi_[1][1]),
                 (pi_[0][0], w1, pi_[0][1])], (0, 1, 0), m)
        am = (a0 + a1) / 2
        mb.face([(po[0][0], w0, po[0][1]), (po[1][0], w0, po[1][1]), (po[1][0], w1, po[1][1]),
                 (po[0][0], w1, po[0][1])], (math.cos(am), 0, math.sin(am)), m)
        mb.face([(pi_[0][0], w0, pi_[0][1]), (pi_[1][0], w0, pi_[1][1]), (pi_[1][0], w1, pi_[1][1]),
                 (pi_[0][0], w1, pi_[0][1])], (-math.cos(am), 0, -math.sin(am)), m)


# ------------------------------------------------------------------ walls (plan edge p0 -> p1, outside on the right)
class Wall:
    def __init__(s, name, p0, p1, side):
        s.name, s.p0, s.p1, s.side = name, p0, p1, side
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.trim, s.dent = MB(), MB(), MB()
        s.zz = []
        for k in range(int(s.L) + 2):
            p = s.M @ V(min(k + 0.5, s.L), 1.2, 0)
            s.zz.append(gz(p.x, p.y))
        s.zbot = min(s.zz) - 1.0
        s.holes = []

    def grade(s, u):
        p = s.M @ V(min(max(u, 0.0), s.L), 1.0, 0)
        return gz(p.x, p.y)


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


MODS = {}


def place(name, me, M, u, z, w=0.0, key="WINDOW_DETAIL"):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = M @ Matrix.Translation(V(u, w, z))
    ob["cm_collide"] = 0
    return ob


clear_colls()

# ------------------------------------------------------------------ window / door modules (hole-local: s 0..Wd, z 0 = sill)
FR = 0.07   # frame bar width


def window_module(Wd, H, head=None, transom=None, mullion=True):
    """Dark metal casement in a recessed opening: glass, perimeter frame, centre mullion, optional transom; for a round
    head the glass follows the arch and the transom sits at the springing."""
    key = f"WIN_{Wd:.2f}_{H:.2f}_{head}_{transom}_{mullion}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    if head is None:
        mb.rect_w(0, Wd, 0, H, 0.0, 1, GLASS)
        top = H
        mb.box(0, Wd, 0, 0.05, H - FR, H, DARK, "FTD")
    else:
        P = prof(0, Wd, H, head)
        mb.face([(0, 0.0, 0), (Wd, 0.0, 0)] + [(x, 0.0, z) for x, z in reversed(P)], (0, 1, 0), GLASS)
        top = H + Wd / 2
        for p, q in zip(P, P[1:]):
            mb.face([(p[0], 0.05, p[1]), (q[0], 0.05, q[1]), (q[0] + (Wd / 2 - q[0]) * 0.12, 0.05, q[1] - (q[1] - H) * 0.12),
                     (p[0] + (Wd / 2 - p[0]) * 0.12, 0.05, p[1] - (p[1] - H) * 0.12)], (0, 1, 0), DARK)
        transom = H
    mb.box(0, FR, 0, 0.05, 0, H, DARK, "FLR")
    mb.box(Wd - FR, Wd, 0, 0.05, 0, H, DARK, "FLR")
    mb.box(0, Wd, 0, 0.05, 0, FR, DARK, "FT")
    if mullion:
        x = Wd / 2
        mb.box(x - FR / 2, x + FR / 2, 0, 0.05, FR, top - (0 if head else FR), DARK, "FLR")
    if transom is not None:
        mb.box(FR, Wd - FR, 0, 0.05, transom - FR / 2, transom + FR / 2, DARK, "FTD")
    me = mb.mesh(f"WIN_{len(MODS)}")
    MODS[key] = me
    return me


def door_module(Wd, H, leaves=2, m=WOOD):
    """Panelled double door: leaves with stiles, rails and three raised panels each, bronze pulls."""
    key = f"DOOR_{Wd:.2f}_{H:.2f}_{leaves}_{m}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    mb.rect_w(0, Wd, 0, H, 0.0, 1, m)
    lw = Wd / leaves
    for i in range(leaves):
        x0, x1 = i * lw, (i + 1) * lw
        mb.box(x0 + 0.01, x0 + 0.13, 0, 0.05, 0, H, m, "FLRT")
        mb.box(x1 - 0.13, x1 - 0.01, 0, 0.05, 0, H, m, "FLRT")
        rails = [0.0, H * 0.30, H * 0.62, H - 0.16]
        for zr in rails:
            mb.box(x0 + 0.13, x1 - 0.13, 0, 0.05, zr, zr + 0.16, m, "FTD")
        for za, zb in zip(rails, rails[1:]):                     # raised fields
            mb.box(x0 + 0.24, x1 - 0.24, 0, 0.035, za + 0.27, zb - 0.11, m, "FTDLR")
        xk = x1 - 0.22 if i == 0 else x0 + 0.16
        mb.box(xk, xk + 0.06, 0.05, 0.10, H * 0.42, H * 0.52, DARK, "FTDLR")
    me = mb.mesh(f"DOOR_{len(MODS)}")
    MODS[key] = me
    return me


def steel_door_module(Wd, H):
    key = f"SDOOR_{Wd:.2f}_{H:.2f}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    mb.rect_w(0, Wd, 0, H, 0.0, 1, DARK)
    mb.box(Wd / 2 - 0.02, Wd / 2 + 0.02, 0, 0.02, 0, H, DARK, "FLR")
    for x in (Wd / 2 - 0.25, Wd / 2 + 0.17):
        mb.box(x, x + 0.08, 0.02, 0.07, 1.0, 1.08, DARK, "FTDLR")
    me = mb.mesh(f"SDOOR_{len(MODS)}")
    MODS[key] = me
    return me


# ------------------------------------------------------------------ elevation vocabulary
LOW = dict(width=1.45, za=3.15, zb=5.75)    # main-floor windows (floor 2.45-2.75): sill 3.15, head 5.75
UP = dict(width=1.45, za=7.95, zb=9.35)     # square upper windows just under the frieze
SILL_COURSE = 6.75                          # string course between the storeys


def window(w, c, spec, transom=True):
    a, b = c - spec["width"] / 2, c + spec["width"] / 2
    h = hole(a, b, spec["za"], spec["zb"])
    w.holes.append(h)
    H = spec["zb"] - spec["za"]
    tr = H * 0.68 if (transom and H > 2.0) else None
    place(f"F_{w.name}_Win", window_module(spec["width"], H, None, tr), w.M, a, spec["za"], GL)
    surround(w.trim, h, 0.18, 0.10)
    w.trim.box(a - 0.26, b + 0.26, 0, 0.17, spec["za"] - 0.14, spec["za"], LIME, "FTDLR")     # projecting sill
    return h


def bays(s0, s1, n):
    return [s0 + (s1 - s0) * (k + 0.5) / n for k in range(n)]


def course(w, ua, ub, z0, z1, proud, gaps=(), key="trim"):
    mb = getattr(w, key)
    cuts = sorted(gaps) + [(ub, ub)]
    u = ua
    for a, b in cuts:
        if a - u > 1e-3:
            mb.box(u, a, 0, proud, z0, z1, LIME, "FTDLR")
        u = max(u, b)


def cornice(w, ua, ub, top=10.15, dent=True):
    """frieze band, dentil course and bed moulding under the roof soffit (the massing eave overhangs 0.65)"""
    w.trim.box(ua, ub, 0, 0.05, top - 0.60, top - 0.40, LIME, "FTD")
    if dent:
        n = int((ub - ua) / 0.30)
        for k in range(n):
            x = ua + (ub - ua) * (k + 0.5) / n
            w.dent.box(x - 0.07, x + 0.07, 0, 0.16, top - 0.30, top - 0.12, LIME, "FDLR")
        w.trim.box(ua, ub, 0, 0.08, top - 0.32, top - 0.12, LIME, "FD")
    w.trim.box(ua, ub, 0, 0.42, top - 0.12, top, LIME, "FD")


def finish_wall(w, key, ua=0.0, ub=None, z0=None, z1=10.25):
    ub = w.L if ub is None else ub
    skin(w.mb, ua, ub, w.zbot if z0 is None else z0, z1, w.holes, D)
    emit(f"F_{w.name}_Stone", w.mb, w.M, key)
    emit(f"F_{w.name}_Trim", w.trim, w.M, "TRIM_DETAIL", collide=False)
    emit(f"F_{w.name}_Dentils", w.dent, w.M, "DENTIL_DETAIL", collide=False)


def plain_wall(w, key, ext0, ext1, door_gaps=(), course_on=True, plinth=True, dent=True):
    """plinth to the main floor, string course, cornice on the full wall line; the skin runs D past concave ends"""
    if plinth:
        course(w, 0.0, w.L, w.zbot + 0.5, 2.60, 0.08, door_gaps)
        course(w, 0.0, w.L, 2.60, 2.72, 0.13, door_gaps)
    if course_on:
        course(w, 0.0, w.L, SILL_COURSE, SILL_COURSE + 0.20, 0.07)
    cornice(w, 0.0, w.L, dent=dent)
    finish_wall(w, key, -ext0, w.L + ext1)


# ------------------------------------------------------------------ outer walls (CCW ring of the wall lines)
RING = [("Rear", (U_SWR, V_R), (U_NEX, V_R), "SE"),
        ("NExtE", (U_NEX, V_R), (U_NEX, V_NEX), "NE"),
        ("NExtN", (U_NEX, V_NEX), (U_NE, V_NEX), "NW"),
        ("NE", (U_NE, V_NEX), (U_NE, V_FNE), "NE"),
        ("PavNE_F", (U_NE, V_FNE), (U_CE, V_FNE), "NW"),
        ("PavNE_I", (U_CE, V_FNE), (U_CE, V_REC), "NW"),
        ("Recess", (U_CE, V_REC), (U_CW, V_REC), "NW"),
        ("PavSW_I", (U_CW, V_REC), (U_CW, V_FSW), "NW"),
        ("PavSW_F", (U_CW, V_FSW), (U_SW, V_FSW), "NW"),
        ("SW", (U_SW, V_FSW), (U_SW, V_NEX), "SW"),
        ("Step", (U_SW, V_NEX), (U_SWR, V_NEX), "SW"),
        ("SWRear", (U_SWR, V_NEX), (U_SWR, V_R), "SW")]
WALLS = {n: Wall(n, p0, p1, side) for n, p0, p1, side in RING}


def concave(i):
    """True if the corner at the start of RING[i] turns right (re-entrant)"""
    _, a0, a1, _ = RING[i - 1]
    _, b0, b1, _ = RING[i]
    t1 = (a1[0] - a0[0], a1[1] - a0[1])
    t2 = (b1[0] - b0[0], b1[1] - b0[1])
    return t1[0] * t2[1] - t1[1] * t2[0] < 0


EXT = {}
for i, (n, *_r) in enumerate(RING):
    EXT[n] = [D if concave(i) else 0.0, D if concave((i + 1) % len(RING)) else 0.0]

w = WALLS["Rear"]                     # SE: rear wing either side of the rotunda block (s 14.8 .. 32.0): plain ashlar
plain_wall(w, "FACADE_SE", *EXT["Rear"])

w = WALLS["NExtE"]
for c in bays(0.0, w.L, 3):
    window(w, c, LOW)
    window(w, c, UP)
plain_wall(w, "FACADE_NE", *EXT["NExtE"])

w = WALLS["NExtN"]                     # the NE annex (top 6.65) stands against s 4.6 .. 10.15
for k, c in enumerate(bays(0.0, w.L, 2)):
    if k == 0:
        window(w, c, LOW)
    window(w, c, UP)
plain_wall(w, "FACADE_NE", *EXT["NExtN"])

NB_SIDE, FRONT_AX = 7, 2.2     # SW: s runs front -> rear; NE: rear -> front
REAR_AX = {"SW": 5.2, "NE": 6.0}  # NE: the mirror, moved 0.8 m so the first surround clears the NE annex (v 209.8)


def side_bays(L, rear_first):
    r = REAR_AX["NE" if rear_first else "SW"]
    p = (L - r - FRONT_AX) / (NB_SIDE - 1)
    cs = [r + k * p for k in range(NB_SIDE)]
    return cs if rear_first else [L - c for c in cs]


for nm, key in (("NE", "FACADE_NE"), ("SW", "FACADE_SW")):
    w = WALLS[nm]
    for c in side_bays(w.L, nm == "NE"):
        window(w, c, LOW)
        window(w, c, UP)
    plain_wall(w, key, *EXT[nm])

for nm in ("PavNE_F", "PavSW_F"):     # pavilion fronts on the plaza: 2 bays
    w = WALLS[nm]
    for c in bays(0.0, w.L, 2):
        window(w, c, LOW)
        window(w, c, UP)
    plain_wall(w, "FACADE_NW", *EXT[nm])

for nm in ("PavNE_I", "PavSW_I"):     # pavilion faces into the entrance recess: 1 bay
    w = WALLS[nm]
    window(w, w.L / 2, LOW)
    window(w, w.L / 2, UP)
    # the terrace (2.45) covers the plinth here
    course(w, 0.0, w.L, SILL_COURSE, SILL_COURSE + 0.20, 0.07)
    cornice(w, 0.0, w.L)
    finish_wall(w, "FACADE_NW", -EXT[nm][0], w.L + EXT[nm][1])

w = WALLS["Step"]
plain_wall(w, "FACADE_SW", *EXT["Step"])

# SW end of the rear wing: three upper windows (Google 3D) and the lower-level service door at grade
w = WALLS["SWRear"]
for c in bays(0.0, w.L, 3):
    window(w, c, UP)
sd_c, sd_w, sd_h = w.L - 2.7, 1.9, 2.55
sd_z = w.grade(sd_c)
h = hole(sd_c - sd_w / 2, sd_c + sd_w / 2, sd_z, sd_z + sd_h)
w.holes.append(h)
place("F_SWRear_ServiceDoor", steel_door_module(sd_w, sd_h), w.M, h["a"], sd_z, DR)
surround(w.trim, h, 0.16, 0.08)
SERVICE_DOOR = (w.M @ V(sd_c, 0, sd_z), sd_z)
plain_wall(w, "FACADE_SW", *EXT["SWRear"], door_gaps=[(h["a"] - 0.16, h["b"] + 0.16)])

# ------------------------------------------------------------------ the entrance recess (main entrance)
ZT = 2.45                                      # terrace / threshold (lidar 2.4-2.5)
w = WALLS["Recess"]                            # s runs from the NE pavilion (u -555.15) to the SW one (u -574.35)
UC = -564.75                                   # entrance axis (the fountain axis)
sc = U_CE - UC                                 # 9.6
DOORS = []
for k, ds in enumerate((sc - 3.9, sc, sc + 3.9)):
    hd = 3.30 if k == 1 else 3.10              # the centre door and its hood sit a little higher
    a, b = ds - 0.95, ds + 0.95
    h = hole(a, b, ZT, ZT + hd)
    w.holes.append(h)
    place(f"F_Recess_Door{k + 1}", door_module(1.9, hd), w.M, a, ZT, DR)
    surround(w.trim, h, 0.24, 0.12)
    zt = ZT + hd + 0.24
    w.trim.box(a - 0.30, b + 0.30, 0, 0.16, zt, zt + 0.34, LIME, "FTDLR")          # frieze of the hood
    w.trim.box(a - 0.46, b + 0.46, 0, 0.36, zt + 0.34, zt + 0.46, LIME, "FTDLR")    # cornice of the hood
    w.trim.box(a - 0.40, b + 0.40, 0, 0.30, zt + 0.46, zt + 0.54, LIME, "FTDLR")
    for sgn in (-1, 1):                                                              # console brackets
        x = a - 0.33 if sgn < 0 else b + 0.15
        w.trim.box(x, x + 0.18, 0, 0.30, zt - 0.40, zt + 0.34, LIME, "FTDLR")
    DOORS.append((w.M @ V(ds, 0, ZT), ZT))
# small square windows high in the recess wall near the pavilion corners
for c in (1.6, w.L - 1.6):
    h = hole(c - 0.45, c + 0.45, 8.35, 9.25)
    w.holes.append(h)
    place("F_Recess_Win", window_module(0.9, 0.9, None, None, mullion=False), w.M, h["a"], 8.35, GL)
    surround(w.trim, h, 0.14, 0.08)
# Frick portrait roundel (Malvina Hoffman, 1965): moulded frame, raised disc
ring(w.trim, sc, 7.25, 0.92, 0.74, 0.0, 0.14, LIME, 24)
disc(w.trim, sc, 7.25, 0.74, 0.06, LIME, 24)
ring(w.trim, sc, 7.25, 0.50, 0.49, 0.06, 0.11, LIME, 16)
disc(w.trim, sc, 7.25, 0.50, 0.11, LIME, 16)
# carved inscription: a flat sign panel just proud of the ashlar (src/render/text.ts draws the wording)
sg = MB()
sg.box(sc - 4.3, sc + 4.3, 0.0, 0.03, 8.45, 9.40, LIME)
sign = emit("SIGN_1", sg, w.M, "FACADE_NW", collide=False)
sign["text"] = "HENRY CLAY FRICK\nFINE ARTS BUILDING"
cornice(w, -EXT["Recess"][0], w.L + EXT["Recess"][1])
finish_wall(w, "FACADE_NW", -EXT["Recess"][0], w.L + EXT["Recess"][1], z0=w.zbot)

# ------------------------------------------------------------------ court walls above the cloister lean-tos (plain skins)
CRT = [("CourtW", (U_CW, V_CS), (U_CW, V_CN)), ("CourtN", (U_CW, V_CN), (U_CE, V_CN)),
       ("CourtE", (U_CE, V_CN), (U_CE, V_CS)), ("CourtS", (U_CE, V_CS), (U_CW, V_CS))]
for nm, p0, p1 in CRT:
    w = Wall(nm, p0, p1, "COURT")
    cornice(w, -D, w.L + D)
    finish_wall(w, "FACADE_COURT", -D, w.L + D, z0=8.0)

# ------------------------------------------------------------------ cloister: rebuild the lean-tos with a glazed arcade
for n in ("M_Cloister_W", "M_Cloister_E", "M_Cloister_S", "M_Cloister_N"):
    o = bpy.data.objects.get(n)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
cu0, cu1, cv0, cv1 = COURT["u0"], COURT["u1"], COURT["v0"], COURT["v1"]
INS = 0.45                                                     # arcade line inside the court eave
au0, au1, av0, av1 = cu0 - INS, cu1 + INS, cv0 - INS, cv1 + INS   # -569.75, -559.35, 213.82, 225.99
bu0, bu1, bv0, bv1 = au0 - D, au1 + D, av0 - D, av1 + D       # the walk block stops D behind the arcade face
lean = NS["lean"]
prism = NS["prism"]
g_c = NS["gz"](NS["rect"](U_CW, U_CE, V_CS, V_CN))
prism("M_Cloister_W", [(U_CW, V_CS), (bu0, bv0), (bu0, bv1), (U_CW, V_CN)], g_c, lean("W"), LIME, TILE)
prism("M_Cloister_E", [(bu1, bv0), (U_CE, V_CS), (U_CE, V_CN), (bu1, bv1)], g_c, lean("E"), LIME, TILE)
prism("M_Cloister_S", [(U_CW, V_CS), (U_CE, V_CS), (bu1, bv0), (bu0, bv0)], g_c, lean("S"), LIME, TILE)
prism("M_Cloister_N", [(bu0, bv1), (bu1, bv1), (U_CE, V_CN), (U_CW, V_CN)], g_c, lean("N"), LIME, TILE)
ZE = 7.62                                                       # soffit of the eave over the arcade
prism("M_CloisterEave_W", [(bu0, bv0), (cu0, cv0), (cu0, cv1), (bu0, bv1)], ZE, lean("W"), LIME, TILE)
prism("M_CloisterEave_E", [(cu1, cv0), (bu1, bv0), (bu1, bv1), (cu1, cv1)], ZE, lean("E"), LIME, TILE)
prism("M_CloisterEave_S", [(bu0, bv0), (bu1, bv0), (cu1, cv0), (cu0, cv0)], ZE, lean("S"), LIME, TILE)
prism("M_CloisterEave_N", [(cu0, cv1), (cu1, cv1), (bu1, bv1), (bu0, bv1)], ZE, lean("N"), LIME, TILE)
for o in MCOLL.objects:                      # the eave soffits are stone, not tile (massing colours by normal)
    if o.name.startswith("M_CloisterEave"):
        for p in o.data.polygons:
            if p.normal.z < -0.5:
                p.material_index = 0

ZC = 2.75                                                       # court floor (lidar 2.7-2.8)
ARC = [("ArcW", (au0, av0), (au0, av1), 5), ("ArcN", (au0, av1), (au1, av1), 4),
       ("ArcE", (au1, av1), (au1, av0), 5), ("ArcS", (au1, av0), (au0, av0), 4)]
for nm, p0, p1, n in ARC:
    w = Wall(nm, (p0[0], p0[1]), (p1[0], p1[1]), "COURT")
    # wall-right normal of these runs points into the court (the arcade faces the court)
    pitch = w.L / n
    for c in bays(0.0, w.L, n):
        op = pitch - 0.52
        a, b = c - op / 2, c + op / 2
        zsp = 5.95
        h = hole(a, b, ZC, zsp, ("round",))
        w.holes.append(h)
        place(f"F_{nm}_Arch", window_module(op, zsp - ZC, ("round",), None), w.M, a, ZC, GL)
        surround(w.trim, h, 0.16, 0.08)
    for k in range(n + 1):                                    # pier imposts and bases
        x = k * pitch
        w.trim.box(x - 0.36, x + 0.36, 0, 0.10, zsp - 0.22, zsp, LIME, "FTDLR")
        w.trim.box(x - 0.34, x + 0.34, 0, 0.08, ZC, ZC + 0.28, LIME, "FTDLR")
    w.trim.box(-D, w.L + D, 0, 0.06, 7.28, 7.48, LIME, "FTD")   # frieze under the eave
    finish_wall(w, "FACADE_COURT", -D, w.L + D, z0=ZC - 0.25, z1=7.75)

court = MB(lambda u, v, z: PV(u, v, z))
court.prism([(au0 - 0.01, av0 - 0.01), (au1 + 0.01, av0 - 0.01), (au1 + 0.01, av1 + 0.01), (au0 - 0.01, av1 + 0.01)],
            g_c, ZC, LIME, m_top=PAVE)
emit("F_Court_Floor", court, Matrix.Identity(4), "FACADE_COURT")

# ------------------------------------------------------------------ rotunda block (cupola base) and drum
b = CUP
bo = b["ovh"]
cw = Wall("Rotunda_SE", (b["u0"] + bo, b["v0"] + bo), (b["u1"] - bo, b["v0"] + bo), "SE")
cmid = cw.L / 2
for pc in (cmid - 5.2, cmid, cmid + 5.2):
    for dx in (-0.85, 0.85):
        c = pc + dx
        h = hole(c - 0.55, c + 0.55, 10.9, 12.55, ("round",))
        cw.holes.append(h)
        place("F_Rotunda_Arch", window_module(1.1, 12.55 - 10.9, ("round",), None), cw.M, h["a"], 10.9, GL)
        surround(cw.trim, h, 0.15, 0.10)
        cw.trim.box(h["a"] - 0.22, h["b"] + 0.22, 0, 0.16, 10.76, 10.9, LIME, "FTDLR")
for pc in (cmid - 5.2, cmid + 5.2):          # narrow slits over the annex terrace, under the outer pairs (Google 3D SE)
    h = hole(pc - 0.25, pc + 0.25, 7.95, 9.45)
    cw.holes.append(h)
    place("F_Rotunda_Slit", window_module(0.5, 1.5, None, None, mullion=False), cw.M, h["a"], 7.95, GL)
    surround(cw.trim, h, 0.12, 0.08)
ZRS = CUP["eave"] - 0.2
skin(cw.mb, 0.0, cw.L, cw.zbot, ZRS, cw.holes, D)
for s0, sg in ((0.0, -1), (cw.L, 1)):        # close the skin's ends against the rotunda's side walls
    cw.mb.face([(s0, 0, cw.zbot), (s0, -D, cw.zbot), (s0, -D, ZRS), (s0, 0, ZRS)], (sg, 0, 0), LIME)
emit("F_Rotunda_SE_Stone", cw.mb, cw.M, "FACADE_SE")
emit("F_Rotunda_SE_Trim", cw.trim, cw.M, "TRIM_DETAIL", collide=False)
RB = [("Rotunda_SE", (b["u0"] + bo, b["v0"] + bo), (b["u1"] - bo, b["v0"] + bo)),
      ("Rotunda_NE", (b["u1"] - bo, b["v0"] + bo), (b["u1"] - bo, b["v1"] - bo)),
      ("Rotunda_NW", (b["u1"] - bo, b["v1"] - bo), (b["u0"] + bo, b["v1"] - bo)),
      ("Rotunda_SW", (b["u0"] + bo, b["v1"] - bo), (b["u0"] + bo, b["v0"] + bo))]
for nm, p0, p1 in RB:
    w = Wall(nm + "C", p0, p1, "SE")
    w.trim.box(0, w.L, 0, 0.05, 13.95, 14.15, LIME, "FTD")
    n = int(w.L / 0.30)
    for k in range(n):
        x = w.L * (k + 0.5) / n
        w.dent.box(x - 0.07, x + 0.07, 0, 0.15, 14.25, 14.42, LIME, "FDLR")
    w.trim.box(0, w.L, 0, 0.36, 14.42, 14.52, LIME, "FD")
    if nm == "Rotunda_SE":           # parapet course over the rear terrace (the annex roof)
        w.trim.box(0, w.L, 0, 0.08, 9.55, 9.75, LIME, "FTD")
    emit(f"F_{nm}_Cornice", w.trim, w.M, "TRIM_DETAIL", collide=False)
    emit(f"F_{nm}_Dentils", w.dent, w.M, "DENTIL_DETAIL", collide=False)

d = DRUM
half = d["a_wall"] * math.tan(math.pi / 8)
for k in range(8):
    ph = k * math.pi / 4
    nu, nv = math.cos(ph), math.sin(ph)
    tu, tv = -nv, nu
    cu_, cv_ = d["u"] + d["a_wall"] * nu, d["v"] + d["a_wall"] * nv
    w = Wall(f"Drum{k}", (cu_ - half * tu, cv_ - half * tv), (cu_ + half * tu, cv_ + half * tv), "CUPOLA")
    disc(w.trim, half, 17.85, 0.52, 0.12, GLASS, 20)
    ring(w.trim, half, 17.85, 0.70, 0.50, 0.0, 0.22, LIME, 20)
    w.trim.box(0, w.L, 0, 0.06, 18.85, 19.05, LIME, "FTD")         # frieze
    w.trim.box(0, w.L, 0, 0.22, 19.15, 19.35, LIME, "FD")          # bed moulding under the drum eave
    w.trim.box(0, w.L, 0, 0.08, 16.05, 16.35, LIME, "FTD")         # base band where the drum clears the rotunda roof
    emit(f"F_Drum{k}_Trim", w.trim, w.M, "TRIM_DETAIL", collide=False)

# ------------------------------------------------------------------ roofs: caps on ridges and hips, ridge deck, rooftop units
caps = MB(lambda x, y, z: Vector((x, y, z)))


def cap_edges(o, wd=0.13, ht=0.10):
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        f1, f2 = e.link_faces
        if f1.normal.z < 0.3 or f2.normal.z < 0.3 or f1.normal.dot(f2.normal) > 0.995:
            continue
        c2 = f2.calc_center_median()
        if (c2 - f1.calc_center_median()).dot(f1.normal) > 0:     # a valley: skip
            continue
        a, b_ = e.verts[0].co.copy(), e.verts[1].co.copy()
        if (b_ - a).length < 0.3:
            continue
        nrm = (f1.normal + f2.normal).normalized()
        t = (b_ - a).normalized()
        side = t.cross(nrm).normalized() * wd
        up = nrm * ht
        q = [a - side, b_ - side, b_ + up, a + up, a + side, b_ + side]
        for tri in ((0, 1, 2, 3), (3, 2, 5, 4)):
            P = [q[i] for i in tri]
            N = (P[1] - P[0]).cross(P[2] - P[0])
            if N.dot(nrm) < 0:
                P = P[::-1]
            caps.face([tuple(p) for p in P], tuple(nrm), TILE)
    bm.free()


for o in list(MCOLL.objects):
    if o.name.startswith(("M_Roof_", "M_CupolaBaseRoof", "M_DrumRoof")):
        cap_edges(o)
emit("F_Roof_Caps", caps, Matrix.Identity(4), "ROOF_DETAIL", collide=False)

o = bpy.data.objects["M_Roof_Rear"]                 # flat ridge deck (lead / membrane in Google 3D)
if MEMB not in [m.name for m in o.data.materials]:
    o.data.materials.append(bpy.data.materials[MEMB])
mi = [m.name for m in o.data.materials].index(MEMB)
for p in o.data.polygons:
    if p.normal.z > 0.99 and p.center.z > 13.2:
        p.material_index = mi

roof = MB(lambda u, v, z: PV(u, v, z))
# one rooftop unit on the north edge of the deck, SW of the rotunda (lidar 14.4-14.5 over u -581..-578, v 199-201)
roof.box(-580.1, -577.0, 199.3, 201.8, 12.6, 14.15, MEMB)       # raw points > 14 m: u -580..-577, v 199..202
roof.box(-579.8, -577.3, 199.6, 201.5, 14.15, 14.45, DARK)
emit("F_Roof_Units", roof, Matrix.Identity(4), "ROOFS")

# ------------------------------------------------------------------ annexes: copings, bases
cop = MB(lambda u, v, z: PV(u, v, z))


def coping_rect(u0, u1, v0, v1, z, wd=0.45, ovh=0.05, ht=0.12, sides="SNWE", sink=0.0):
    z -= sink
    if "S" in sides: cop.box(u0 - ovh, u1 + ovh, v0 - ovh, v0 - ovh + wd, z, z + ht, LIME)
    if "N" in sides: cop.box(u0 - ovh, u1 + ovh, v1 + ovh - wd, v1 + ovh, z, z + ht, LIME)
    if "W" in sides: cop.box(u0 - ovh, u0 - ovh + wd, v0 - ovh, v1 + ovh, z, z + ht, LIME)
    if "E" in sides: cop.box(u1 + ovh - wd, u1 + ovh, v0 - ovh, v1 + ovh, z, z + ht, LIME)


a = REAR_ANNEX
coping_rect(a["u0"], a["u1"], a["v0"], CUP["v0"] + CUP["ovh"], a["par"], wd=0.75, sides="SWE")
cop.box(a["u0"] - 0.08, a["u1"] + 0.08, a["v0"] - 0.08, a["v0"] + 0.02, 5.55, 5.85, LIME)       # deck-level band
s_ = SW_ANNEX
coping_rect(s_["u0"], s_["u1"] + 0.3, s_["v0"], s_["v1"], s_["top"], sides="SNW", sink=0.12)   # flush: top = DSM 1.95
n_ = NE_ANNEX
coping_rect(n_["u0"] - 0.3, n_["u1"], n_["v0"] - 0.3, n_["v1"], n_["top"], sides="NEW")
emit("F_Annex_Copings", cop, Matrix.Identity(4), "TRIM_DETAIL", collide=False)

# ------------------------------------------------------------------ entrance terrace and the horseshoe stair arms
CLc, CRc = (UC - 5.25, 253.0), (UC + 5.25, 253.0)       # centres of the two curved arms (lidar balustrade arcs)
R_IN, R_OUT = 4.7, 7.7
R_MID = (R_IN + R_OUT) / 2
th_cut = -math.pi + math.acos((CLc[0] - U_CW) / R_OUT)  # the SW arm's outer arc passes the pavilion face: -124.4 deg


def arc_pt(c, r, th):
    return (c[0] + r * math.cos(th), c[1] + r * math.sin(th))


def mirror(p):
    return (2 * UC - p[0], p[1])


terr = MB(lambda u, v, z: PV(u, v, z))
ZB = min(guv(UC + du, 240.5 + dv) for du in range(-14, 15, 2) for dv in range(0, 19, 2)) - 0.6
# the platform: recess + the straight front + both landings, one polygon (CCW)
NA = 8
poly = [(U_CW, V_REC - 0.1), (U_CE, V_REC - 0.1), mirror(arc_pt(CLc, R_OUT, th_cut))]
poly += [mirror(arc_pt(CLc, R_IN, th_cut + (-math.pi / 2 - th_cut) * k / NA)) for k in range(NA + 1)]
poly += [arc_pt(CLc, R_IN, -math.pi / 2 + (th_cut + math.pi / 2) * k / NA) for k in range(NA + 1)]
poly.append(arc_pt(CLc, R_OUT, th_cut))
poly = [p for i, p in enumerate(poly) if i == 0 or math.dist(p, poly[i - 1]) > 1e-3]
terr.prism(poly, ZB, ZT, LIME, m_top=PAVE)

# stair arms: from the cut down the rest of the arc and the straight run to v 257.8 (the SW arm; the NE one mirrored)
V_END = 257.8
arc_len = (math.pi + th_cut) * R_MID
run = arc_len + (V_END - CLc[1])
z_end = min(guv(CLc[0] - R_MID, V_END + 0.3), guv(CRc[0] + R_MID, V_END + 0.3))
NST = max(1, round((ZT - z_end) / 0.165))
RIS = (ZT - z_end) / NST
tread = run / NST


def arm_path(t0, t1, r):
    """plan polyline of the SW arm at radius r between path distances t0 < t1 (measured on the mid line)"""
    ts = [t0] + ([arc_len] if t0 < arc_len < t1 else []) + [t1]
    pts = []
    for ta, tb in zip(ts, ts[1:]):
        nseg = max(1, int(math.ceil((tb - ta) / 0.7))) if ta < arc_len - 1e-9 else 1
        for k in range(0 if not pts else 1, nseg + 1):
            t = ta + (tb - ta) * k / nseg
            if t <= arc_len + 1e-9:
                pts.append(arc_pt(CLc, r, th_cut - t / R_MID))
            else:
                pts.append((CLc[0] - r, CLc[1] + (t - arc_len)))
    return pts


rails = MB(lambda u, v, z: PV(u, v, z))
bal = MB(lambda u, v, z: PV(u, v, z))


def balustrade(path, z, hw=0.17, height=0.86):
    """stone balustrade along a plan polyline at walk level z: plinth, balusters, handrail"""
    for p, q in zip(path, path[1:]):
        L = math.dist(p, q)
        if L < 1e-3:
            continue
        rails.obox(p, q, hw + 0.02, z, z + 0.20, LIME)
        rails.obox(p, q, hw + 0.04, z + height - 0.12, z + height, LIME)
        n = max(1, int(L / 0.26))
        du, dv = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        for k in range(n):
            f = (k + 0.5) / n
            c = (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
            bal.obox((c[0] - 0.05 * du, c[1] - 0.05 * dv), (c[0] + 0.05 * du, c[1] + 0.05 * dv), 0.05,
                     z + 0.20, z + height - 0.12, LIME)


def pedestal(c, z, hgt=1.0):
    rails.box(c[0] - 0.25, c[0] + 0.25, c[1] - 0.25, c[1] + 0.25, z, z + hgt, LIME)
    rails.box(c[0] - 0.30, c[0] + 0.30, c[1] - 0.30, c[1] + 0.30, z + hgt, z + hgt + 0.10, LIME)


RB_IN, RB_OUT = R_IN + 0.19, R_OUT - 0.19                # balustrade centre lines, just inside the platform edges
front = [mirror(arc_pt(CLc, RB_IN, th_cut + (-math.pi / 2 - th_cut) * k / NA)) for k in range(NA + 1)]
front += [arc_pt(CLc, RB_IN, -math.pi / 2 + (th_cut + math.pi / 2) * k / NA) for k in range(NA + 1)]
front = [p for i, p in enumerate(front) if i == 0 or math.dist(p, front[i - 1]) > 1e-3]
balustrade(front, ZT)
for p in (front[0], front[-1], arc_pt(CLc, RB_IN, -math.pi / 2), mirror(arc_pt(CLc, RB_IN, -math.pi / 2))):
    pedestal(p, ZT)
for mir in (False, True):
    f = mirror if mir else (lambda p: p)
    pedestal(f(arc_pt(CLc, RB_OUT, th_cut)), ZT)
    for k in range(NST):
        t0, t1 = k * tread, (k + 1) * tread
        zt = ZT - RIS * (k + 1)
        pg = arm_path(t0, t1, R_IN) + arm_path(t0, t1, R_OUT)[::-1]
        terr.prism([f(p) for p in pg], ZB, zt, LIME, m_top=PAVE)
        balustrade([f(p) for p in arm_path(t0, t1, RB_IN)], zt)
        balustrade([f(p) for p in arm_path(t0, t1, RB_OUT)], zt)
    for r in (RB_IN, RB_OUT):                            # end pedestals at the foot of each arm
        pedestal(f((CLc[0] - r, V_END - 0.3)), z_end, 0.9)

emit("F_Entrance_Terrace", terr, Matrix.Identity(4), "ENTRANCE")
emit("F_Entrance_Balustrade", rails, Matrix.Identity(4), "ENTRANCE")
emit("F_Entrance_Balusters", bal, Matrix.Identity(4), "RAIL_DETAIL", collide=False)

# lanterns on posts by the pavilion corners (Street View: one each side of the doors)
lan = MB(lambda u, v, z: PV(u, v, z))
for uu in (U_CW + 0.9, U_CE - 0.9):
    vv = V_REC + 1.0
    lan.box(uu - 0.15, uu + 0.15, vv - 0.15, vv + 0.15, ZT, ZT + 0.35, DARK)
    lan.box(uu - 0.05, uu + 0.05, vv - 0.05, vv + 0.05, ZT + 0.35, ZT + 2.3, DARK, "FBLR")
    lan.box(uu - 0.17, uu + 0.17, vv - 0.17, vv + 0.17, ZT + 2.3, ZT + 2.8, GLASS, "FBLRD")
    lan.box(uu - 0.24, uu + 0.24, vv - 0.24, vv + 0.24, ZT + 2.8, ZT + 2.9, DARK)
emit("F_Entrance_Lanterns", lan, Matrix.Identity(4), "LIGHT_DETAIL", collide=False)

# ------------------------------------------------------------------ UVs on the massing, detail collections, report, save
for o in MCOLL.objects:
    if o.type == "MESH":
        box_uv(o.data)
for cname, c in COLLS.items():
    if cname.endswith("_DETAIL"):
        c["cm_collide"] = 0


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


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
print("STAIRS", NST, "risers of", round(RIS, 3), "tread", round(tread, 2), "foot", round(z_end, 2))
for i, (p, z) in enumerate(DOORS):
    print("DOOR", i + 1, "xy", round(p.x, 2), round(p.y, 2), "sill", z)
print("SERVICE_DOOR xy", round(SERVICE_DOOR[0].x, 2), round(SERVICE_DOOR[0].y, 2), "sill", round(SERVICE_DOOR[1], 2))
bpy.ops.wm.save_mainfile()
