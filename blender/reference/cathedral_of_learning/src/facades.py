"""Cathedral of Learning (Charles Z. Klauder, 1926-37), University of Pittsburgh: PASS 2, facades and roofs.
Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/cathedral_of_learning.blend \
        --python blender/reference/cathedral_of_learning/src/facades.py

1. re-execs massing.py in-process (no save), so the massing is always fresh;
2. TOWER: rebuilds every tower volume with its outer walls set back D = 0.8 m (the dark window recess plane,
   MAT_LimestoneDark) and puts the continuous limestone piers back on the lidar wall line, ~2.7 m on centre, from
   the roof they rise out of to a pinnacle above the setback parapet. Windows (one per storey per bay, pointed head
   on the top storey of each run) sit on the recess plane. The upper shaft carries the big pointed-arch bays on its
   four faces, the arm ends their great windows under the gables;
3. BASE (Commons Room block): buttresses 0.45 m proud of the lidar wall line, a ground-storey window, a tall
   pointed window and an attic window per bay, stone hoods, parapets; the Fifth Ave and Forbes Ave portals are real
   1.2 m deep pointed-arch recesses with bronze double doors at grade; the Bigelow doorway stands on the raised
   west terrace with its double stair (lidar) down to Bigelow grade; the east doorway faces the Heinz Chapel lawn;
4. box UVs (1 unit = 1 m), report, save.

Plan frame (massing.py): TH = 43.5 deg, u NE (Bigelow -> Heinz Chapel), v NW (Forbes -> Fifth).
Edge-local frame for every wall: s along the edge (CCW ring order), w outward (w = 0 on the lidar wall), z up.
Imagery (reference only, nothing saved or traced): Google Maps 3D obliques of the Fifth Ave face, the upper shaft
and crown, the Fifth Ave base and the east end (Dec 2026). Numbers: NOTES.md "Facades".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "cathedral_of_learning", "CATHEDRAL_OF_LEARNING"
SRC = ROOT / f"blender/reference/{SLUG}/src"

_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
W, prism_m, BOT = NS["W"], NS["prism"], NS["BOT"]
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
MASS = bpy.data.collections[TOP + "_MASSING"]


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


ref = json.load(open(ROOT / f"blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(u, v):
    x, y = W(u, v)
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


# ------------------------------------------------------------------------------------------------ materials (<= 8)
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


LIME, DARK, GLASS = "MAT_Limestone", "MAT_LimestoneDark", "MAT_GlassDark"
BRONZE, ROOF = "MAT_DarkBronze", "MAT_RoofMembrane"
mat(LIME, (0.76, 0.72, 0.63), 0.8)                      # Indiana limestone, pier faces (massing value)
mat(DARK, (0.33, 0.31, 0.28), 0.85)                     # the soot-streaked stone of the window recesses and spandrels:
                                                        # dark, so the shaft reads as pale piers over dark strips (review 4)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3)               # shared: small-paned steel casements read dark
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)               # shared: bronze / oak entrance doors, lanterns

# ------------------------------------------------------------------------------------------------ clean previous pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(top.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

COLLS = {}


def coll(key):
    name = f"{TOP}_{key}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------------------------------------ mesh builder
class MB:
    """Faces in a local frame mapped to world by mapf(a, b, c) -> Vector."""

    def __init__(s, mapf):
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

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR", m_top=None):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m_top or m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def pyramid(s, u0, u1, w0, w1, z0, apex, m):
        """4-sided pyramid (pinnacle / spirelet) over the rectangle, apex above its centre."""
        cu, cw = (u0 + u1) / 2, (w0 + w1) / 2
        ring = [(u0, w0), (u1, w0), (u1, w1), (u0, w1)]
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (cu, cw, apex)],
                   ((a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cw, 0.3), m)

    def prism(s, ring, z0, z1, m, top=True, bottom=False, m_top=None):
        n = len(ring)
        cu = sum(p[0] for p in ring) / n
        cw = sum(p[1] for p in ring) / n
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
                   ((a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cw, 0), m)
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
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (cu, cw, apex)],
                   ((a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cw, 0.3), m)


def box_uv(me):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def emit(name, mb, key, collide=True):
    if not mb.f:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in mb.v], [], mb.f)
    for mt in mb.mats:
        me.materials.append(bpy.data.materials[mt])
    for p, mi in zip(me.polygons, mb.m):
        p.material_index = mi
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me)
    bm.free()
    me.update()
    box_uv(me)
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


def plan_map(x, y, z):
    """plan (u, v, z) -> world"""
    return Vector((*W(x, y), z))


# ------------------------------------------------------------------------------------------------ arch heads
ARCN = 10


def head_rise(a, b, head):
    if head is None:
        return 0.0
    s = b - a
    R = head[1] * s
    return R * math.sin(math.acos((s / 2 - R) / R))


def prof(a, b, zsp, head, n=ARCN):
    """Pointed (two-centred, R = k * span) head outline from the left springer over the crown to the right one."""
    if head is None:
        return [(a, zsp), (b, zsp)]
    s, m = b - a, (a + b) / 2
    h = n // 2
    R = head[1] * s
    tc = math.acos((s / 2 - R) / R)
    left = [(a + R + R * math.cos(math.pi - (math.pi - tc) * i / h), zsp + R * math.sin(math.pi - (math.pi - tc) * i / h))
            for i in range(h + 1)]
    right = [(2 * m - x, z) for x, z in reversed(left[:-1])]
    return left + right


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


def glass_pane(mb, a, b, za, zsp, head, w, m=GLASS):
    """One window light on the plane w: rectangle, or a pointed-head polygon."""
    if head is None:
        mb.rect_w(a, b, za, zsp, w, 1, m)
        return
    P = prof(a, b, zsp, head, ARCN)
    mb.face([(a, w, za), (b, w, za)] + [(x, w, z) for x, z in reversed(P)], (0, 1, 0), m)


# ------------------------------------------------------------------------------------------------ openings (export pass)
# Review defect 1: no pane is ever laid over a face. Every opening on a massing wall plane is registered here, and
# the final pass (tile_massing) rebuilds that wall as non-overlapping coplanar tiles: glass (or a bronze door) in the
# opening, stone around it. Glass that is not on a massing plane sits at the back of a real reveal (skin holes).
HOLES = []
HN = 6             # segments of a pointed head in a tiled opening


def reg_hole(e, w, a, b, za, zsp, head=None, m=GLASS):
    """Opening [a, b] x [za, zsp (+ head)] on the plane w of edge e (edge-local s), filled with m."""
    HOLES.append(dict(o=e.a + e.n * w, t=e.t.copy(), n=e.n.copy(), a=a, b=b, za=za, zsp=zsp, head=head, m=m))


def head_top(a, b, zsp, head):
    return zsp + head_rise(a, b, head)


def hood(mb, a, b, zsp, head, e, t, m=LIME):
    """Stone hood mould proud of the wall (to w = t) following a pointed head, e wide."""
    s = b - a
    h2 = ("pointed", (head[1] * s + e) / (s + 2 * e))
    P1, P2 = prof(a, b, zsp, head, 8), prof(a - e, b + e, zsp, h2, 8)
    for i in range(len(P1) - 1):
        p, q, p2, q2 = P1[i], P1[i + 1], P2[i], P2[i + 1]
        mb.face([(p[0], t, p[1]), (q[0], t, q[1]), (q2[0], t, q2[1]), (p2[0], t, p2[1])], (0, 1, 0), m)
        mu, mz = (p2[0] + q2[0]) / 2, (p2[1] + q2[1]) / 2
        mb.face([(p2[0], 0, p2[1]), (q2[0], 0, q2[1]), (q2[0], t, q2[1]), (p2[0], t, p2[1])],
                (mu - (a + b) / 2, 0, mz - zsp), m)


def arch_frame(mb, a, b, zsp, head, e, t, m=LIME):
    """Arched head of a window surround: a band e wide and t proud following the pointed head, with its soffit
    (HN segments, the same chords as the tiled glass head). The upper outer face is left off: it faces up and away
    and is never seen from the ground, and it keeps ~2k triangles out of the collider."""
    s = b - a
    h2 = ("pointed", (head[1] * s + e) / (s + 2 * e))
    P1, P2 = prof(a, b, zsp, head, HN), prof(a - e, b + e, zsp, h2, HN)
    for i in range(len(P1) - 1):
        p, q, p2, q2 = P1[i], P1[i + 1], P2[i], P2[i + 1]
        mb.face([(p[0], t, p[1]), (q[0], t, q[1]), (q2[0], t, q2[1]), (p2[0], t, p2[1])], (0, 1, 0), m)
        mu, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        mb.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], t, q[1]), (p[0], t, p[1])],
                ((a + b) / 2 - mu, 0, zsp - mz), m)


def skin(mb, ua, ub, z0, z1, holes, d, m=LIME, jamb=LIME):
    """Masonry face at w = 0 over [ua, ub] x [z0, z1] with headed openings cut d deep (reveals to w = -d)."""
    for h in holes:
        h["crown"] = h["zsp"] + head_rise(h["a"], h["b"], h["head"])
    zs = sorted({z0, z1} | {max(h["za"], z0) for h in holes} | {min(h["crown"], z1) for h in holes})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h["a"], h["b"]) for h in holes if h["za"] <= zm <= h["crown"])
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
    for h in holes:
        a, b, za, zsp = h["a"], h["b"], h["za"], h["zsp"]
        dd = h.get("d", d)
        mb.face([(a, 0, za), (a, -dd, za), (a, -dd, zsp), (a, 0, zsp)], (1, 0, 0), jamb)
        mb.face([(b, 0, za), (b, -dd, za), (b, -dd, zsp), (b, 0, zsp)], (-1, 0, 0), jamb)
        if h.get("sill"):
            mb.face([(a, 0, za), (b, 0, za), (b, -dd, za), (a, -dd, za)], (0, 0, 1), jamb)
        P = prof(a, b, zsp, h["head"])
        fans(mb, a, b, P, h["crown"], 0.0, m)
        intrados(mb, P, (a + b) / 2, zsp, 0.0, -dd, jamb)


# ------------------------------------------------------------------------------------------------ rings and covers
def ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def inside(p, ring):
    x, y = p
    c = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            c = not c
    return c


def offset_ring(ring, ds):
    """Move edge i of a CCW ring inward by ds[i] (negative = outward); vertices = intersections of the lines."""
    n = len(ring)
    lines = []
    for i in range(n):
        a, b = Vector(ring[i]), Vector(ring[(i + 1) % n])
        t = (b - a).normalized()
        nrm = Vector((t.y, -t.x))
        lines.append((a - nrm * ds[i], t))
    out = []
    for i in range(n):
        p0, t0 = lines[i - 1]
        p1, t1 = lines[i]
        den = t0.x * t1.y - t0.y * t1.x
        if abs(den) < 1e-9:
            out.append(tuple(p1))
            continue
        k = ((p1.x - p0.x) * t1.y - (p1.y - p0.y) * t1.x) / den
        q = p0 + t0 * k
        out.append((q.x, q.y))
    return out


def obj_z(o):
    zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
    return min(zs), max(zs)


def ring_uv(name):
    return ccw([G(x, y) for x, y in NS["PLAN"][name]])


# covers: every massing volume (uv ring, z0, z1) as built by massing.py, before any change
COVERS = {}
for o in MASS.objects:
    if o.name in NS["PLAN"]:
        COVERS[o.name] = (ring_uv(o.name), *obj_z(o))


def cover_z(p, z, skip=()):
    """Top of the highest other volume that contains plan point p at height z (or the lowest top above z)."""
    best = None
    for nm, (rg, z0, z1) in COVERS.items():
        if nm in skip or z1 <= z or z0 > z:
            continue
        if inside(p, rg):
            best = z1 if best is None else max(best, z1)
    return best


def top_cover(p, skip=()):
    """Highest top of the other volumes over plan point p (BOT when none)."""
    best = None
    for nm, (rg, z0, z1) in COVERS.items():
        if nm in skip:
            continue
        if inside(p, rg):
            best = z1 if best is None else max(best, z1)
    return best


def side_of(nrm):
    """N (Fifth, +v), S (Forbes, -v), E (Heinz Chapel, +u), W (Bigelow, -u)."""
    if abs(nrm.y) >= abs(nrm.x):
        return "N" if nrm.y > 0 else "S"
    return "E" if nrm.x > 0 else "W"


class Edge:
    def __init__(s, a, b):
        s.a, s.b = Vector(a), Vector(b)
        s.L = (s.b - s.a).length
        s.t = (s.b - s.a) / s.L
        s.n = Vector((s.t.y, -s.t.x))
        s.side = side_of(s.n)

    def p(s, sv, w):
        q = s.a + s.t * sv + s.n * w
        return (q.x, q.y)

    def mapf(s, sv, w, z):
        q = s.a + s.t * sv + s.n * w
        return Vector((*W(q.x, q.y), z))


# ------------------------------------------------------------------------------------------------ tower
D = 0.8            # window recess: pier face (lidar wall line) to the recessed wall
PW = 1.0           # pier width on the face
SP = 2.75          # pier spacing on centre (wall-point slices: 2.5-3 m)
FL0, FH = 25.4, 3.62   # storey grid of the tower (42 storeys to the crown)
WIN_LO, WIN_HI = 0.45, 3.35   # window sill / head above each storey line (tall lights, short dark spandrels: review 4)
WM = 0.15          # recess stone between a pier and its window strip
PIN = 1.9          # pinnacle height above the pier cap

SU0, SU1, SV0, SV1 = NS["SU0"], NS["SU1"], NS["SV0"], NS["SV1"]
AU0, AU1, CR = NS["AU0"], NS["AU1"], NS["CR"]
UB0, UB1, UV0, UV1 = NS["UB0"], NS["UB1"], NS["UV0"], NS["UV1"]
E_ = D + 0.3       # how far interior edges are pushed into the inset neighbour


def boxring(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]        # edges: S, E, N, W


def chamf(u0, u1, v0, v1, ch):
    return [(u0 + ch, v0), (u1 - ch, v0), (u1, v0 + ch), (u1, v1 - ch),
            (u1 - ch, v1), (u0 + ch, v1), (u0, v1 - ch), (u0, v0 + ch)]


cross = [(SU0 + CR, SV0), (SU1 - CR, SV0), (SU1 - CR, SV0 + CR), (SU1, SV0 + CR), (SU1, SV1 - CR),
         (SU1 - CR, SV1 - CR), (SU1 - CR, SV1), (SU0 + CR, SV1), (SU0 + CR, SV1 - CR), (SU0, SV1 - CR),
         (SU0, SV0 + CR), (SU0 + CR, SV0 + CR)]

# name: (massing objects, ring (interior edges pre-extended), insets per edge (0 = no piers), z0, z1,
#        parapet height, gable ends {edge index: apex height above z1})
TOWER = {
    "Arm_S": (["M_Arm_S"], boxring(AU0, AU1, 367.9, SV0 + E_), [D, D, -0.0, D], 21.35, 67.0, 1.2, {0: 2.4}),
    "Arm_N": (["M_Arm_N"], boxring(AU0, AU1, SV1 - E_, 417.6), [-0.0, D, D, D], 21.35, 67.05, 1.2, {2: 2.35}),
    "Wing_W": (["M_Wing_W"], boxring(-540.6, SU0 + E_, 383.8, 401.8), [D, 0, D, D], 21.35, 101.0, 1.8, {}),
    "WingLow_W": (["M_WingLow_W"], boxring(-551.5, -540.6 + E_, 383.8, 401.8), [D, 0, D, D], 21.35, 43.8, 1.6, {3: 2.1}),
    "Wing_E": (["M_Wing_E"], boxring(SU1 - E_, -492.1, 383.8, 401.3), [D, D, D, 0], 21.35, 52.0, 1.2, {1: 1.8}),
    "Shaft": (["M_Shaft"], chamf(SU0, SU1, SV0, SV1, 1.2), [D, 0, D, 0, D, 0, D, 0], 21.35, 120.9, 0.0, {}),
    "ShaftCross": (["M_ShaftCross"], cross, [D] * 12, 120.9, 128.8, 1.2, {}),
    "UpperCrown": (["M_Upper", "M_Crown"], boxring(UB0, UB1, UV0, UV1), [D, D, D, D], 128.8, 158.2, 1.0, {}),
    "Flank_W": (["M_UpperFlank_W"], boxring(-529.3, UB0 + E_, 388.3, 396.8), [D, 0, D, D], 128.8, 151.1, 1.6, {3: 2.2}),
    "Flank_E": (["M_UpperFlank_E"], boxring(UB1 - E_, -503.6, 388.3, 396.8), [D, D, D, 0], 128.8, 151.1, 1.6, {1: 2.2}),
}
TOWER_OBJS = {n for v in TOWER.values() for n in v[0]}

# rebuild the tower massing with the recessed walls (the lidar roofs are unchanged; the piers carry the wall line)
for key, (objs, ring, ds, z0, z1, ph, gab) in TOWER.items():
    inset = offset_ring(ring, [max(d, 0.0) for d in ds])
    for nm in objs:
        o = bpy.data.objects.get(nm)
        oz0, oz1 = obj_z(o)
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
        prism_m(nm, inset, oz0, oz1, wall=DARK)

# the base's own deck under the arms: the arms were 21.35 -> 67 boxes; keep that.

def pier_layout(L, conv_start, custom=None):
    if custom is not None:
        cs = [c if c >= 0 else L + c for c in custom]
    elif L < 2.5:
        return [(D if conv_start else 0.0, L)]
    else:
        nb = max(1, round((L - PW) / SP))
        cs = [PW / 2 + (L - PW) * k / nb for k in range(nb + 1)]
    s_start = D if conv_start else 0.0
    piers = [(c - PW / 2, c + PW / 2) for c in cs]
    piers[0] = (max(piers[0][0], s_start), piers[0][1])
    if piers[0][1] - piers[0][0] < 0.15:
        piers[0] = (s_start, s_start + 0.3)
    return piers


ARMS = ("Arm_S", "Arm_N")


def tower_edge(key, ei, e, d, z1, ph, gable_apex, conv_start, own_skip, above=(), custom=None, skipbays=(),
               nopiers=False):
    """Piers, pinnacles, windows and the parapet of one exterior tower edge. `above`: volumes stacked on the same
    wall plane (their z1 / parapet take over where they cover the pier); `custom`: pier centres (negative = from
    the far end); `skipbays`: bay indices left for a great window."""
    pm = MB(e.mapf)
    gm = MB(e.mapf)
    L = e.L
    piers = pier_layout(L, conv_start, custom)

    def top_at(sm):
        for rg, az1, aph in above:
            if inside(e.p(sm, -d - 0.3), rg):
                return az1, aph
        return z1, ph

    if not nopiers:
        for k, (sa, sb) in enumerate(piers):
            if gable_apex and key in ARMS and 0 < k < len(piers) - 1:
                continue                    # gable end: between the corner piers is the great window bay
            sm = (sa + sb) / 2
            zz1, zph = top_at(sm)
            zb = max(top_cover(e.p(sm, 0.05), skip=own_skip) or 0.0, 21.35)
            if zb >= zz1 - 0.5:
                continue
            cap = zz1 + zph + 0.35
            faces = "FTR" if (k == 0 and conv_start) else "FTLR"
            pm.box(sa, sb, -d, 0.0, zb - 0.05, cap, LIME, faces)
            pm.pyramid(sa, sb, -d, 0.0, cap, cap + (PIN if sb - sa > 0.6 else 1.0), LIME)
    if not (gable_apex and key in ARMS) and not nopiers:
        bays = [(piers[k][1], piers[k + 1][0]) for k in range(len(piers) - 1)]
        for bi, (ba, bb) in enumerate(bays):
            if bb - ba < 0.9 or bi in skipbays:
                continue
            a, b = ba + WM, bb - WM
            sm = (ba + bb) / 2
            zz1, _ = top_at(sm)
            zb = max(top_cover(e.p(sm, 0.05), skip=own_skip) or 0.0, 21.35)
            ks = [k for k in range(60) if FL0 + FH * k + WIN_LO >= zb + 0.4 and FL0 + FH * k + WIN_HI <= zz1 - 0.5]
            for i, k in enumerate(ks):
                za, zh = FL0 + FH * k + WIN_LO, FL0 + FH * k + WIN_HI
                if i == len(ks) - 1:            # the top light of each strip has a pointed head (crown at zh)
                    hd = ("pointed", 0.9)
                    reg_hole(e, -d, a, b, za, zh - head_rise(a, b, hd), hd)
                else:
                    reg_hole(e, -d, a, b, za, zh)
    if ph > 0:
        rm = MB(e.mapf)
        if gable_apex:
            m_ = L / 2
            za = z1 + gable_apex
            pr = [(0.0, z1 + ph), (m_, za), (L, z1 + ph)]
            for w, sg in ((-d, 1), (-d - 0.4, -1)):
                rm.face([(0.0, w, z1), (L, w, z1)] + [(x, w, z) for x, z in reversed(pr)], (0, sg, 0), LIME)
            for (x0, zz0), (x1_, zz1_) in zip(pr, pr[1:]):
                rm.face([(x0, -d, zz0), (x1_, -d, zz1_), (x1_, -d - 0.4, zz1_), (x0, -d - 0.4, zz0)], (0, 0, 1), LIME)
            rm.box(m_ - 0.25, m_ + 0.25, -d - 0.4, -d, za - 0.3, za + 1.1, LIME, "FBLRT")      # apex finial
        else:
            rm.box(0.0, L, -d - 0.4, -d, z1, z1 + ph, LIME, "FBT")
        emit(f"F_{key}_Parapet_{ei}", rm, "ROOFS")
    return pm, gm


def is_convex(ring, i):
    """corner at ring[i] (between edge i-1 and edge i) turns left (convex for a CCW ring)."""
    n = len(ring)
    a, b, c = Vector(ring[i - 1]), Vector(ring[i]), Vector(ring[(i + 1) % n])
    t0, t1 = b - a, c - b
    return t0.x * t1.y - t0.y * t1.x > 0


ABOVE = {"Shaft": [(cross, 128.8, 1.2)]}
UPPER_PIERS = [PW / 2, 3.0, 5.6, -5.6, -3.0, -PW / 2]
CUSTOM = {("UpperCrown", 0): (UPPER_PIERS, (2,)), ("UpperCrown", 2): (UPPER_PIERS, (2,))}
NOPIERS = {("ShaftCross", 0), ("ShaftCross", 3), ("ShaftCross", 6), ("ShaftCross", 9)}

for key, (objs, ring, ds, z0, z1, ph, gab) in TOWER.items():
    n = len(ring)
    for i in range(n):
        d = ds[i]
        if d <= 0:
            continue
        e = Edge(ring[i], ring[(i + 1) % n])
        cs = is_convex(ring, i) and ds[i - 1] > 0
        cust, sk = CUSTOM.get((key, i), (None, ()))
        pm, gm = tower_edge(key, i, e, d, z1, ph, gab.get(i), cs, set(objs), ABOVE.get(key, ()), cust, sk,
                            (key, i) in NOPIERS)
        emit(f"F_{key}_Piers_{i}", pm, f"FACADE_{e.side}")
        emit(f"F_{key}_Windows_{i}", gm, "WINDOW_DETAIL", collide=False)

# shaft corner piers (the chamfers): pinnacles at 120.9 (to ~124, lidar)
sh = TOWER["Shaft"][1]
for i in (1, 3, 5, 7):
    e = Edge(sh[i], sh[(i + 1) % len(sh)])
    m = MB(e.mapf)
    m.box(0.15, e.L - 0.15, -1.0, 0.0, 120.85, 121.6, LIME, "FBLRT")
    m.pyramid(0.15, e.L - 0.15, -1.0, 0.0, 121.6, 124.2, LIME)
    emit(f"F_Shaft_CornerPinnacle_{i}", m, "ROOFS")


# ------------------------------------------------------------------------------------------------ great arched bays
def great_bay(e, sa, sb, za, zsp, k, d, name, lights=3, transoms=()):
    """A tall pointed-arch window bay on the recess plane between piers sa..sb: stone mullions, transoms, glass."""
    g = MB(e.mapf)
    st = MB(e.mapf)
    head = ("pointed", k)
    a, b = sa, sb
    reg_hole(e, -d, a, b, za, zsp, head)
    span = b - a
    crown = zsp + head_rise(a, b, head)
    for j in range(1, lights):
        x = a + span * j / lights
        st.box(x - 0.14, x + 0.14, -d, -d + 0.25, za, crown - 0.4, LIME, "FLRT")
    for zt in transoms:
        st.box(a, b, -d, -d + 0.22, zt, zt + 0.25, LIME, "FTD")
    st.box(a - 0.05, b + 0.05, -d, -d + 0.3, za - 0.4, za, LIME, "FTLR")
    emit(f"F_{name}_Glass", g, "WINDOW_DETAIL", collide=False)
    emit(f"F_{name}_Tracery", st, "TRACERY_DETAIL", collide=False)


# arm ends (Forbes / Fifth): the great window high under the gable (3D obliques), 4-light storeys below it between
# three stone mullion piers, solid stone beside the arch
for key, i in (("Arm_S", 0), ("Arm_N", 2)):
    ring = TOWER[key][1]
    e = Edge(ring[i], ring[(i + 1) % 4])
    cm = e.L / 2
    great_bay(e, cm - 4.5, cm + 4.5, 49.4, 59.1, 0.75, D, f"{key}_GreatWindow", lights=4,
              transoms=(52.6, 55.8))
    g = MB(e.mapf)
    a0, a1 = PW + 0.6, e.L - PW - 0.6
    for kk in range(0, 60):
        zs = FL0 + FH * kk
        if zs + WIN_LO < 27.0 or zs + WIN_HI > 48.0:
            continue
        for j in range(4):
            la = a0 + (a1 - a0) * j / 4 + 0.35
            lb = a0 + (a1 - a0) * (j + 1) / 4 - 0.35
            reg_hole(e, -D, la, lb, zs + WIN_LO, zs + WIN_HI)
    emit(f"F_{key}_EndWindows", g, "WINDOW_DETAIL", collide=False)
    st = MB(e.mapf)
    for j in range(1, 4):
        x = a0 + (a1 - a0) * j / 4
        st.box(x - 0.3, x + 0.3, -D, -D + 0.45, 26.2, 48.3, LIME, "FLRT")
    st.box(a0, a1, -D, -D + 0.45, 48.3, 48.9, LIME, "FTD")                # string course under the great window
    emit(f"F_{key}_EndMullions", st, f"FACADE_{e.side}")

# upper shaft (128.8 -> 151.1): one great pointed bay in the middle of the S and N faces, rising into the crown
for i in (0, 2):
    ring = TOWER["UpperCrown"][1]
    e = Edge(ring[i], ring[(i + 1) % 4])
    great_bay(e, 6.1, e.L - 6.1, 131.0, 146.5, 0.8, D, f"Upper_Bay{i}", lights=2, transoms=(134.6, 138.2, 141.8))
# the E / W faces of the crown above the flanks (151.1 -> 158.2): their pointed lights are the top lights of the
# regular strips (tower_edge), so no separate crown lights overlap them

# ------------------------------------------------------------------------------------------------ crown
cr = MB(plan_map)
TUR = [("SW", -522.1, 387.0), ("SE", -510.6, 387.0), ("NW", -522.1, 398.6), ("NE", -510.6, 398.6)]


def ngon(cu, cv, r, n, rot):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


TZ = 162.4         # turret body top (massing; lidar 162-163)


def spike(mb, pu, pv, hw, z0, zs, apex):
    """A slim pinnacle: a square shaft hw*2 wide from z0 to zs and a pyramid to apex."""
    if zs > z0:
        mb.box(pu - hw, pu + hw, pv - hw, pv + hw, z0, zs, LIME, "FBLR")
    mb.pyramid(pu - hw, pu + hw, pv - hw, pv + hw, zs, apex, LIME)


for nm, cu, cv in TUR:
    # turret (review 3): a crown band and corbelled cap, then a cluster of slim pinnacles instead of one fat
    # octagonal spirelet: a central one to 165.0 (lidar pinnacle points 163.3-165), four on the diagonals to 164.5
    # and four on the axes to 164.0
    cr.prism(ngon(cu, cv, 3.15, 8, math.pi / 8), TZ, TZ + 0.6, LIME, top=True, bottom=True)
    spike(cr, cu, cv, 0.45, TZ + 0.6, TZ + 1.2, 165.0)
    for k in range(8):
        a = math.pi / 4 + 2 * math.pi * k / 8
        r, hw, ap = (2.15, 0.3, 164.5) if k % 2 == 0 else (2.55, 0.22, 164.0)
        spike(cr, cu + r * math.cos(a), cv + r * math.sin(a), hw, TZ + 0.6, TZ + 1.0, ap)
# the crown ring (review 3): lidar shows a continuous 163-164 m screen wall joining the four turrets along
# u -522..-521 / -512..-511 (v 389-396) and v 386.5-388 / 397-398.5 (u -520..-514), over the lantern's edges.
RING_TOP = 163.5
# each wall runs between the turret bands (octagon apothem 2.9), so walls and turrets never share a face
# (lidar z > 162.6: W u -522.5..-521.5, E u -511.5..-510.5, S v 386.5..387.5, N v 397.5..398.5; each wall also
# covers the lantern's edge, so no lantern face stands in a slot behind it)
for (u0, u1, v0, v1) in ((-522.4, -520.95, 389.7, 395.9), (-511.65, -510.6, 389.7, 395.9),
                         (-519.4, -513.3, 386.6, 388.05), (-519.4, -513.3, 397.35, 398.5)):
    cr.box(u0, u1, v0, v1, 158.2, RING_TOP, LIME, "FBLRT")
    long_u = (u1 - u0) > (v1 - v0)
    a0, a1 = (u0, u1) if long_u else (v0, v1)
    # small pinnacles along the free part of the wall (between the turret bodies)
    lo, hi = (a0 + 0.35, a1 - 0.35)
    n = max(1, round((hi - lo) / 1.4))
    for k in range(n + 1):
        t = lo + (hi - lo) * k / n
        pu, pv = (t, (v0 + v1) / 2) if long_u else ((u0 + u1) / 2, t)
        spike(cr, pu, pv, 0.22, RING_TOP, RING_TOP, 164.3)
# crown parapet pinnacles between the turrets (mid-side bays at 158.2)
for (u0, v0, u1, v1) in ((-519.0, UV0 + 0.5, -513.8, UV0 + 0.5), (-519.0, UV1 - 0.5, -513.8, UV1 - 0.5),
                         (UB0 + 0.5, 392.0, UB0 + 0.5, 393.6), (UB1 - 0.5, 392.0, UB1 - 0.5, 393.6)):
    for t in (0.0, 0.5, 1.0):
        pu, pv = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
        cr.box(pu - 0.3, pu + 0.3, pv - 0.3, pv + 0.3, 159.2, 159.9, LIME, "FBLRT")
        cr.pyramid(pu - 0.3, pu + 0.3, pv - 0.3, pv + 0.3, 159.9, 161.4, LIME)
# lantern: pinnacles at the corners of the upper step (the lower step's edges are inside the ring wall) and the finial
for (u0, u1, v0, v1, z) in ((-518.6, -514.1, 388.9, 395.6, 161.2),):
    for pu in (u0 + 0.3, u1 - 0.3):
        for pv in (v0 + 0.3, v1 - 0.3):
            cr.pyramid(pu - 0.3, pu + 0.3, pv - 0.3, pv + 0.3, z, z + 1.4, LIME)
cr.pyramid(-517.8, -515.2, 389.4, 394.5, 162.9, 164.2, LIME)
emit("F_Crown_Pinnacles", cr, "ROOFS")

# ------------------------------------------------------------------------------------------------ base
BP = 0.45          # buttress projection beyond the lidar wall line
BW = 0.95          # buttress width
BSP = 4.3          # buttress spacing on centre (3D obliques: a pair of lights per bay)
ENTRY_N = {"face": 428.3, "u0": -520.7, "u1": -512.2, "sill": 8.1, "depth": 1.2}
ENTRY_S = {"face": 357.0, "u0": -520.7, "u1": -512.2, "sill": 4.72, "depth": 1.2}

BASE = ["M_Base", "M_BaseW_S", "M_BaseW_N", "M_BaseW_Hump", "M_Annex_S", "M_Annex_N",
        "M_Bay_SW", "M_Bay_SE", "M_Bay_NW", "M_Bay_NE", "M_Entry_W", "M_Terr_W"]
PARAPET = {"M_Base": 1.25, "M_BaseW_S": 1.0, "M_BaseW_N": 1.0, "M_Annex_S": 1.0, "M_Annex_N": 1.0,
           "M_Bay_SW": 1.25, "M_Bay_SE": 1.25, "M_Bay_NW": 1.25, "M_Bay_NE": 1.25, "M_Entry_W": 1.0,
           "M_Deck": 1.0, "M_Entry_S": 1.2, "M_Entry_N": 1.2}


TERRACE_Z = 8.1    # the wall behind the raised west terrace (M_Base's west face over M_Terr_W) starts at the terrace
FR, FT = 0.16, 0.18   # window surround: width on the face, depth proud of the wall (the glass reads 0.18 m back)
KEEPOUT = [(-562.1, 393.05, 3.2, 14.6), (-488.5, 392.8, 3.0, 13.8),    # (u, v, radius, z top): doorways
           (-562.1, 358.5, 0.8, 99.0)]       # the SW corner of the Forbes front: no lidar return past the wall line


def kept_out(p, za):
    return any(math.hypot(p[0] - u, p[1] - v) < r and za < zt for u, v, r, zt in KEEPOUT)


def parapet_box(pm, sa, sb, L, z1, ph, cs, ce):
    """Base parapet piece (0.4 m deep, front flush with the wall). At a convex corner the end cap would lie in the
    next edge's front plane (a same-facing coplanar strip), so the edge that ends there runs to the corner without
    a cap and the edge that starts there begins 0.4 m in, behind it."""
    if sa < 1e-6 and cs:
        sa = 0.4
    faces = "FBTL" + ("" if (sb > L - 1e-6 and ce) else "R")
    pm.box(sa, sb, -0.4, 0.0, z1, z1 + ph, LIME, faces)


def base_edge(nm, e, z0, z1, cs=False, ce=False):
    """Buttresses, three tiers of windows, parapet of one base wall edge (features hidden by other volumes skipped)."""
    pm = MB(e.mapf)
    gm = MB(e.mapf)
    L = e.L
    if L < 1.0:
        return pm, gm
    nb = max(1, round(L / BSP))
    cs = [L * k / nb for k in range(nb + 1)]
    skip = {nm}
    for k, c in enumerate(cs):
        sa, sb = max(0.0, c - BW / 2), min(L, c + BW / 2)
        sm = (sa + sb) / 2
        g = gz(*e.p(sm, 0.6))
        zt = z1 - 1.6 if z1 - g > 8 else z1 - 0.6
        if cover_z(e.p(sm, 0.1), (g + zt) / 2, skip) is not None or kept_out(e.p(sm, 0), -99):
            continue
        pm.box(sa, sb, 0.0, BP, BOT, zt, LIME, "FTLR")
        # weathered top: a sloped cap back to the wall
        pm.face([(sa, BP, zt), (sb, BP, zt), (sb, 0.0, zt + 0.9), (sa, 0.0, zt + 0.9)], (0, 1, 1), LIME)
        pm.face([(sa, 0.0, zt), (sa, BP, zt), (sa, 0.0, zt + 0.9)], (-1, 0, 0), LIME)
        pm.face([(sb, 0.0, zt), (sb, BP, zt), (sb, 0.0, zt + 0.9)], (1, 0, 0), LIME)
    for k in range(nb):
        ba, bb = cs[k] + BW / 2, cs[k + 1] - BW / 2
        if bb - ba < 1.2:
            continue
        sm = (ba + bb) / 2
        g = gz(*e.p(sm, 1.0))
        g = max(g, z0)
        if inside(e.p(sm, 1.0), COVERS["M_Terr_W"][0]):
            g = max(g, TERRACE_Z)
        H = z1 - g
        tiers = []
        if H > 11:
            tiers.append((g + 1.2, g + 3.6, None, 2))                    # ground storey: two square-headed lights
            hz0 = max(g + 5.0, 11.0)
            if z1 - 3.0 - hz0 > 3.0:
                tiers.append((hz0, z1 - 4.2, ("pointed", 0.8), 2))       # tall pointed lights (Commons Room level)
            tiers.append((z1 - 2.5, z1 - 1.3, None, 1))                   # attic storey: one small light
        elif H > 5:
            tiers.append((g + 1.2, g + 3.6, None, 2))
            if H > 8:
                tiers.append((g + 5.0, z1 - 1.6, ("pointed", 0.8), 2))
        else:
            continue
        for (za, zh, head, nl) in tiers:
            if za < z0 + 0.3 or cover_z(e.p(sm, 0.1), (za + zh) / 2, skip) is not None or kept_out(e.p(sm, 0), za):
                continue
            span = bb - ba
            if nl == 1:
                lights = [(sm - 0.5, sm + 0.5)]
            else:
                wl = min(1.3, (span - 0.9) / 2)
                lights = [(sm - 0.2 - wl, sm - 0.2), (sm + 0.2, sm + 0.2 + wl)]
            for (la, lb) in lights:
                zsp = zh - head_rise(la, lb, head) if head else zh
                # the opening is a tile of the massing wall (review 1/5): glass flush in the wall plane, framed by
                # a stone surround FT proud (jambs, sill, lintel or arched hood), so the light sits in a reveal.
                # Pieces are 2 cm apart, so the collider drops them as facade relief.
                reg_hole(e, 0.0, la, lb, za, zsp, head)
                pm.box(la - FR, lb + FR, 0.0, FT, za - 0.16, za, LIME, "FTD")                       # sill
                pm.box(la - FR, la, 0.0, FT, za + 0.02, zsp - 0.02, LIME, "FLR")                    # jambs
                pm.box(lb, lb + FR, 0.0, FT, za + 0.02, zsp - 0.02, LIME, "FLR")
                cm_ = (la + lb) / 2
                if head:
                    arch_frame(pm, la, lb, zsp, head, FR, FT)
                    # a stone mullion to the springing and a transom at mid height (tall Commons Room lights)
                    pm.box(cm_ - 0.06, cm_ + 0.06, 0.0, 0.11, za + 0.02, zsp + 0.35, LIME, "FLRT")
                    zt_ = za + (zsp - za) * 0.55
                    pm.box(la + 0.02, cm_ - 0.08, 0.0, 0.1, zt_, zt_ + 0.14, LIME, "FTD")
                    pm.box(cm_ + 0.08, lb - 0.02, 0.0, 0.1, zt_, zt_ + 0.14, LIME, "FTD")
                else:
                    pm.box(la - FR, lb + FR, 0.0, FT, zsp + 0.02, zsp + 0.2, LIME, "FTDLR")         # lintel
                    if lb - la > 0.9:
                        pm.box(cm_ - 0.06, cm_ + 0.06, 0.0, 0.11, za + 0.02, zsp - 0.02, LIME, "FLR")  # mullion
    # parapet (front flush with the wall) on the roof edge
    ph = PARAPET.get(nm, 0.0)
    if ph > 0:
        segs = []
        nseg = max(1, int(L / 2.0))
        for k in range(nseg):
            sa, sb = L * k / nseg, L * (k + 1) / nseg
            hidden = cover_z(e.p((sa + sb) / 2, 0.1), z1 + 0.3, skip) is not None or \
                cover_z(e.p((sa + sb) / 2, -0.2), z1 + 0.3, skip) is not None
            if not hidden:
                if segs and abs(segs[-1][1] - sa) < 1e-6:
                    segs[-1] = (segs[-1][0], sb)
                else:
                    segs.append((sa, sb))
        for sa, sb in segs:
            parapet_box(pm, sa, sb, L, z1, ph, cs, ce)
    return pm, gm


for nm in BASE + ["M_Deck", "M_Entry_S", "M_Entry_N"]:
    ring, z0, z1 = COVERS[nm]
    for i in range(len(ring)):
        e = Edge(ring[i], ring[(i + 1) % len(ring)])
        if nm in ("M_Entry_S", "M_Entry_N") and e.side in ("N", "S"):
            continue                    # the portal fronts are built below
        cs, ce = is_convex(ring, i), is_convex(ring, (i + 1) % len(ring))
        if nm == "M_Terr_W" or nm == "M_Deck":
            pm = MB(e.mapf)
            gm = MB(e.mapf)
            if nm == "M_Deck":
                ph = PARAPET["M_Deck"]
                nseg = max(1, int(e.L / 2.0))
                for k in range(nseg):
                    sa, sb = e.L * k / nseg, e.L * (k + 1) / nseg
                    if cover_z(e.p((sa + sb) / 2, 0.1), z1 + 0.3, {nm}) is None and \
                            cover_z(e.p((sa + sb) / 2, -0.2), z1 + 0.3, {nm}) is None:
                        parapet_box(pm, sa, sb, e.L, z1, ph, cs, ce)
        else:
            pm, gm = base_edge(nm, e, z0, z1, cs, ce)
        emit(f"F_{nm}_Wall_{i}", pm, f"FACADE_{e.side}")
        emit(f"F_{nm}_Windows_{i}", gm, "WINDOW_DETAIL", collide=False)


# ------------------------------------------------------------------------------------------------ portals
def portal(entry, outward, name):
    """Fifth (+v) / Forbes (-v) pavilion front: a 1.2 m deep pointed-arch recess, bronze double doors at grade, a
    tall window over it, corner buttresses, pierced parapet; the pavilion massing is cut back by the recess."""
    face, u0, u1, sill, dep = entry["face"], entry["u0"], entry["u1"], entry["sill"], entry["depth"]
    mname = "M_Entry_N" if outward > 0 else "M_Entry_S"
    o = bpy.data.objects[mname]
    oz0, oz1 = obj_z(o)
    rg = COVERS[mname][0]
    vs = [p[1] for p in rg]
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(me)
    if outward > 0:
        NS["box"](mname, u0, u1, min(vs), face - dep, oz0, oz1)
        e = Edge((u1, face), (u0, face))
    else:
        NS["box"](mname, u0, u1, face + dep, max(vs), oz0, oz1)
        e = Edge((u0, face), (u1, face))
    L = e.L
    pm = MB(e.mapf)
    gm = MB(e.mapf)
    dm = MB(e.mapf)
    c = L / 2
    hw = 1.75                           # portal half width (3.5 m opening)
    zsp = sill + 4.2
    head = ("pointed", 0.8)
    crown = head_top(c - hw, c + hw, zsp, head)
    # the tall window over the portal, three lights, glass at the back of a 0.3 m reveal (review 1: no overlay)
    wa, wb = c - 2.4, c + 2.4
    za, wz = max(crown + 1.4, sill + 7.0), oz1 - 3.2
    wh = ("pointed", 0.75)
    wsp = wz - head_rise(wa, wb, wh)
    WR = 0.3
    holes = [dict(a=c - hw, b=c + hw, za=sill, zsp=zsp, head=head),
             dict(a=wa, b=wb, za=za, zsp=wsp, head=wh, d=WR, sill=True)]
    skin(pm, 0.0, L, BOT, oz1, holes, dep)
    pm.box(0.0, L, -dep, 0.0, oz1 - 0.01, oz1, LIME, "T")
    pm.face([(0.0, 0.0, BOT), (0.0, -dep, BOT), (0.0, -dep, oz1), (0.0, 0.0, oz1)], (-1, 0, 0), LIME)
    pm.face([(L, 0.0, BOT), (L, -dep, BOT), (L, -dep, oz1), (L, 0.0, oz1)], (1, 0, 0), LIME)
    # recess floor / threshold landing (walkable to the doors). The doors and the traceried tympanum are tiles of
    # the cut-back pavilion wall at the back of the recess (bronze and glass, coplanar with the stone, no overlay)
    pm.box(c - hw, c + hw, -dep, 0.0, BOT, sill, LIME, "T")
    reg_hole(e, -dep, c - hw, c + hw, sill, zsp - 0.25, None, BRONZE)
    reg_hole(e, -dep, c - hw, c + hw, zsp, zsp, head)
    dm.box(c - 0.04, c + 0.04, -dep, -dep + 0.06, sill, zsp - 0.25, BRONZE, "FLR")     # meeting stile
    dm.box(c - hw, c + hw, -dep, -dep + 0.14, zsp - 0.25, zsp, LIME, "FTD")         # transom bar
    dm.box(c - 0.08, c + 0.08, -dep, -dep + 0.12, zsp, crown - 0.3, LIME, "FLR")
    # lanterns either side of the portal
    for x in (c - hw - 0.9, c + hw + 0.9):
        dm.box(x - 0.2, x + 0.2, 0.0, 0.45, sill + 2.7, sill + 3.4, BRONZE, "FTDLR")
    # moulded portal surround: two orders of arch rings proud of the face
    hood(pm, c - hw, c + hw, zsp, head, 0.45, 0.25, LIME)
    pm.box(c - hw - 0.45, c - hw, 0.0, 0.25, sill, zsp, LIME, "FLR")
    pm.box(c + hw, c + hw + 0.45, 0.0, 0.25, sill, zsp, LIME, "FLR")
    great_win = MB(e.mapf)
    glass_pane(great_win, wa, wb, za, wsp, wh, -WR)
    for j in (1, 2):
        x = wa + (wb - wa) * j / 3
        pm.box(x - 0.12, x + 0.12, -WR, 0.1, za, wz - 0.6, LIME, "FLRT")
    pm.box(wa, wb, -WR, 0.1, za + (wsp - za) * 0.5, za + (wsp - za) * 0.5 + 0.22, LIME, "FTD")
    hood(pm, wa, wb, wsp, wh, 0.2, 0.15, LIME)
    pm.box(wa - 0.15, wb + 0.15, 0.0, 0.18, za - 0.2, za, LIME, "FTDLR")
    for (sa, sb) in ((0.0, 1.1), (L - 1.1, L)):
        pm.box(sa, sb, 0.0, 0.5, BOT, oz1 + 1.2, LIME, "FTLR")
        pm.pyramid(sa, sb, 0.0, 0.5, oz1 + 1.2, oz1 + 2.8, LIME)
    pm.box(1.1, L - 1.1, -0.4, 0.0, oz1 - 0.01, oz1 + 1.2, LIME, "FBT")
    emit(f"F_{name}_Portal", pm, f"FACADE_{e.side}")
    emit(f"F_{name}_PortalGlass", gm, "WINDOW_DETAIL", collide=False)
    emit(f"F_{name}_GreatWindow", great_win, "WINDOW_DETAIL", collide=False)
    emit(f"F_{name}_Doors", dm, "DOOR_DETAIL")
    return e


EN = portal(ENTRY_N, +1, "FifthEntrance")
ES = portal(ENTRY_S, -1, "ForbesEntrance")


def door_bay(e, c, sill, name, hw=1.3, depth=0.7, key="DOOR_DETAIL"):
    """A pointed doorway framed by a proud stone surround (to w = depth), bronze doors on the wall, steps none."""
    pm = MB(e.mapf)
    dm = MB(e.mapf)
    head = ("pointed", 0.8)
    zsp = sill + 3.2
    crown = zsp + head_rise(c - hw, c + hw, head)
    pm.box(c - hw - 0.6, c - hw, 0.0, depth, sill, zsp, LIME, "FLRT")
    pm.box(c + hw, c + hw + 0.6, 0.0, depth, sill, zsp, LIME, "FLRT")
    # arch head block over the opening (spandrels) with the intrados
    P = prof(c - hw, c + hw, zsp, head)
    fans(pm, c - hw, c + hw, P, crown, depth, LIME)
    intrados(pm, P, c, zsp, 0.0, depth, LIME)
    pm.box(c - hw - 0.6, c + hw + 0.6, 0.0, depth, crown, crown + 0.6, LIME, "FTLR")
    pm.face([(c - hw - 0.6, depth, zsp), (c - hw, depth, zsp), (c - hw, depth, crown),
             (c - hw - 0.6, depth, crown)], (0, 1, 0), LIME)
    pm.face([(c + hw, depth, zsp), (c + hw + 0.6, depth, zsp), (c + hw + 0.6, depth, crown),
             (c + hw, depth, crown)], (0, 1, 0), LIME)
    for sg in (-1, 1):
        x0 = c + sg * (hw + 0.6)
        pm.face([(x0, 0.0, zsp), (x0, depth, zsp), (x0, depth, crown + 0.6), (x0, 0.0, crown + 0.6)], (sg, 0, 0), LIME)
    # doors and tympanum glass are tiles of the massing wall (review 1: no overlay), a bronze meeting stile proud
    reg_hole(e, 0.0, c - hw, c + hw, sill, zsp, None, BRONZE)
    reg_hole(e, 0.0, c - hw, c + hw, zsp, zsp, head)
    dm.box(c - 0.04, c + 0.04, 0.0, 0.06, sill, zsp, BRONZE, "FLR")
    dm.box(c - hw, c + hw, 0.0, 0.1, zsp - 0.12, zsp, LIME, "FTD")                  # transom bar
    gm = MB(e.mapf)
    if gz(*e.p(c, depth + 0.5)) < sill - 0.05 and not inside(e.p(c, depth + 0.5), COVERS["M_Terr_W"][0]):
        pm.box(c - hw, c + hw, 0.0, depth, sill - 0.15, sill, LIME, "FTLR")         # threshold step (not on the terrace)
    emit(f"F_{name}_Surround", pm, f"FACADE_{e.side}")
    emit(f"F_{name}_Doors", dm, key)
    emit(f"F_{name}_Glass", gm, "WINDOW_DETAIL", collide=False)


# Bigelow doorway: on the wall face u -562.1 behind the raised terrace, on the tower axis (v 393.05), sill 8.1
door_bay(Edge((-562.1, 412.3), (-562.1, 375.0)), 412.3 - 393.05, 8.1, "BigelowEntrance", hw=1.4)
# east doorway (Heinz Chapel lawn): the east-end projection u -488.5, v 389.8..395.8, sill at the lawn (8.1)
door_bay(Edge((-488.5, 389.8), (-488.5, 395.8)), 3.0, gz(-487.5, 392.8) + 0.05, "EastEntrance", hw=1.1, depth=0.5)

# ------------------------------------------------------------------------------------------------ Bigelow terrace stair
# lidar (raw points, u -573.2..-570): a top landing at 8.1 on the doorway axis (v 389.5..395.5), flights down
# both ways along the terrace wall to landings at ~6.0 (v 383.5 / 401.5), then steps west to Bigelow grade (4.5).
o = bpy.data.objects.get("M_Stair_W")
if o is not None:
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(me)
st = MB(plan_map)
U0S, U1S = -573.2, -570.0
ZT, ZL = 8.1, 6.0
n1 = 12
r1 = (ZT - ZL) / n1
st.box(U0S, U1S, 389.5, 396.5, BOT, ZT, LIME, "FBTL")                      # top landing
for sgn, v_top in ((-1, 389.5), (1, 396.5)):
    riser = "B" if sgn < 0 else "F"
    for k in range(n1 - 1):
        z = ZT - r1 * (k + 1)
        va = v_top + sgn * 0.5 * k
        vb = va + sgn * 0.5
        st.box(U0S, U1S, min(va, vb), max(va, vb), BOT, z, LIME, "TL" + riser)
    vL = v_top + sgn * 0.5 * (n1 - 1)              # lower landing (the 12th riser lands on it), 3.1 m long
    va, vb = vL, vL + sgn * 3.1
    st.box(U0S, U1S, min(va, vb), max(va, vb), BOT, ZL, LIME, "TL" + riser + ("R" if sgn > 0 else ""))
    # the last flight west to Bigelow grade: risers of ~0.17 m on 0.36 m treads
    g = gz(-577.0, (va + vb) / 2)
    n2 = max(1, round((ZL - g) / 0.17))
    r2 = (ZL - g) / n2
    for k in range(n2 - 1):
        z = ZL - r2 * (k + 1)
        ua = U0S - 0.36 * (k + 1)
        st.box(ua, ua + 0.36, min(va, vb), max(va, vb), BOT, z, LIME, "TLFB")
emit("F_Bigelow_Stair", st, "FACADE_W")
# balustrade along the terrace edge (lidar 9.0), open onto the top landing; sloped cheek walls on the flights
bl = MB(plan_map)
# follow-up: the balustrade sits on the terrace wall (M_Terr_W's face u -570.0), flush with it. It was at
# u -570.3..-569.95, 0.3 m out over the upper flights, and its underside (8.05) caught the head of a player hugging
# the wall two risers up from the lower landings (z 6.35).
for (va, vb) in ((375.0, 389.5), (396.5, 411.8)):
    bl.box(-570.0, -569.65, va, vb, 8.05, 9.0, LIME, "FBTLR")
for sgn, v_top in ((-1, 389.5), (1, 396.5)):
    va, vb = v_top, v_top + sgn * 0.5 * (n1 - 1)
    zv = (ZT, ZL + r1)
    for k, uu in enumerate((U0S - 0.3, U0S)):
        bl.face([(uu, va, BOT if k == 0 else zv[0]), (uu, vb, BOT if k == 0 else zv[1]), (uu, vb, zv[1] + 0.9),
                 (uu, va, zv[0] + 0.9)], (-1 if k == 0 else 1, 0, 0), LIME)
    bl.face([(U0S - 0.3, va, zv[0] + 0.9), (U0S - 0.3, vb, zv[1] + 0.9), (U0S, vb, zv[1] + 0.9),
             (U0S, va, zv[0] + 0.9)], (0, 0, 1), LIME)
emit("F_Bigelow_Cheeks", bl, "FACADE_W")


# ------------------------------------------------------------------------------------------------ tiled massing walls
# (export pass, review defects 1 and 4) Every massing wall that carries an opening is rebuilt as non-overlapping
# coplanar tiles: per column between opening edges, stone up to each opening, the opening (glass / bronze door, with
# its pointed head clipped to the column), stone above it. Nothing is ever laid over a face, so there is no depth
# fighting at any distance. The tiles stay in the massing objects, so the shadow and collider see one welded plane.
# SKIPW: edges with no wall (a coplanar wall of the volume below carries the tiles); ZTOP: edges whose tiles rise
# above the volume's own top (the shaft faces under the cross, the upper shaft under the crown block).


def _interp(P, x):
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        if x0 - 1e-9 <= x <= x1 + 1e-9:
            return z0 if x1 - x0 < 1e-9 else z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return P[0][1] if x < P[0][0] else P[-1][1]


def hole_top(h):
    return h["zsp"] if h["head"] is None else head_top(h["a"], h["b"], h["zsp"], h["head"])


def plane_holes(e, z0, z1):
    out = []
    for h in HOLES:
        if (h["n"] - e.n).length > 1e-4 or abs((h["o"] - e.a).dot(e.n)) > 2e-3:
            continue
        s0, sg = (h["o"] - e.a).dot(e.t), h["t"].dot(e.t)
        a, b = sorted((s0 + sg * h["a"], s0 + sg * h["b"]))
        if a < -1e-3 or b > e.L + 1e-3 or h["za"] < z0 - 1e-3 or hole_top(h) > z1 + 1e-3:
            continue
        h["used"] = h.get("used", 0) + 1
        out.append(dict(h, a=a, b=b))
    return out


def tile_wall(mb, L, z0, ztop, holes, wall, extra=()):
    xs = sorted({0.0, L} | {h["a"] for h in holes} | {h["b"] for h in holes} |
                {(h["a"] + h["b"]) / 2 for h in holes if h["head"]} | {x for x in extra if 0 < x < L})
    cols = []
    for x in xs:
        if not cols or x - cols[-1] > 1e-4:
            cols.append(x)
    n_glass = 0
    for ca, cb in zip(cols, cols[1:]):
        cm = (ca + cb) / 2
        zt = ztop(cm)
        hs = sorted((h for h in holes if h["a"] - 1e-6 <= cm <= h["b"] + 1e-6 and hole_top(h) <= zt + 1e-3),
                    key=lambda h: h["za"])
        z = z0
        for h in hs:
            if h["za"] < z - 1e-3:
                continue                                  # overlaps the opening below: never happens by layout
            if h["za"] > z + 1e-4:
                mb.rect_w(ca, cb, z, h["za"], 0.0, 1, wall)
            if h["head"] is None:
                mb.rect_w(ca, cb, h["za"], h["zsp"], 0.0, 1, h["m"])
                z = h["zsp"]
            else:
                P = prof(h["a"], h["b"], h["zsp"], h["head"], HN)
                inner = [(x, zz) for x, zz in P if ca + 1e-6 < x < cb - 1e-6]
                za_, zb_ = _interp(P, ca), _interp(P, cb)
                poly = [(ca, h["za"]), (cb, h["za"]), (cb, zb_)] + inner[::-1] + [(ca, za_)]
                mb.face([(x, 0.0, zz) for x, zz in poly], (0, 1, 0), h["m"])
                zm = max([za_, zb_] + [zz for _, zz in inner])
                top = [(ca, za_)] + inner + [(cb, zb_)]
                if zm - zb_ > 1e-5:
                    top.append((cb, zm))
                if zm - za_ > 1e-5:
                    top.append((ca, zm))
                if len(top) >= 3:
                    mb.face([(x, 0.0, zz) for x, zz in top], (0, 1, 0), wall)
                z = zm
            n_glass += 1
        if zt > z + 1e-4:
            mb.rect_w(ca, cb, z, zt, 0.0, 1, wall)
    return n_glass


def _cross_inset():
    return ccw([G(x, y) for x, y in NS["PLAN"]["M_ShaftCross"]])


def _shaft_ztop(e):
    rg = _cross_inset()
    xs = [(Vector(p) - e.a).dot(e.t) for p in rg if abs((Vector(p) - e.a).dot(e.n)) < 1e-3]
    return (lambda sv: 128.8 if inside(e.p(sv, -0.05), rg) else 120.9), xs


SKIPW = {"M_ShaftCross": {0, 3, 6, 9}, "M_Crown": {0, 1, 2, 3}}
ZTOP = {"M_Shaft": {i: _shaft_ztop for i in (0, 2, 4, 6)},
        "M_Upper": {i: (lambda e: ((lambda sv: 158.2), [])) for i in range(4)}}
WALL_MAT = {("M_Shaft", i): LIME for i in (1, 3, 5, 7)}        # the chamfers are the shaft's corner piers

TILE_REPORT = {"objects": 0, "openings": 0}
for o in list(MASS.objects):
    nm = o.name
    if o.type != "MESH" or nm not in NS["PLAN"]:
        continue
    ring = ccw([G(x, y) for x, y in NS["PLAN"][nm]])
    z0, z1 = obj_z(o)
    edges = [Edge(ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]
    tops = {i: f(edges[i]) for i, f in ZTOP.get(nm, {}).items()}
    zmax = {k: max([z1] + ([tops[k][0](e.L * j / 64) for j in range(65)] if k in tops else [])) for k, e in enumerate(edges)}
    hl = [[] if k in SKIPW.get(nm, ()) else plane_holes(e, z0, zmax[k]) for k, e in enumerate(edges)]
    if not any(hl) and nm not in SKIPW and nm not in ZTOP:
        continue
    wall = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else LIME
    roof = o.material_slots[1].material.name if len(o.material_slots) > 1 and o.material_slots[1].material else ROOF
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(me)
    mb = MB(plan_map)
    mb.face([(u, v, z1) for u, v in ring], (0, 0, 1), roof)
    mb.face([(u, v, z0) for u, v in ring], (0, 0, -1), wall)
    for k, e in enumerate(edges):
        if k in SKIPW.get(nm, ()):
            continue
        em = MB(e.mapf)
        fn, xs = tops.get(k, ((lambda sv: z1), []))
        TILE_REPORT["openings"] += tile_wall(em, e.L, z0, fn, hl[k], WALL_MAT.get((nm, k), wall), xs)
        base_i = len(mb.v)
        mb.v += em.v
        mb.f += [tuple(i + base_i for i in f) for f in em.f]
        mb.m += [mb._mi(em.mats[mi]) for mi in em.m]
    emit(nm, mb, "MASSING")
    TILE_REPORT["objects"] += 1
TILE_REPORT["registered"] = len(HOLES)
TILE_REPORT["unplaced"] = [(round(h["o"].x, 2), round(h["o"].y, 2), round(h["za"], 2)) for h in HOLES if not h.get("used")]
TILE_REPORT["placedTwice"] = [(round(h["o"].x, 2), round(h["o"].y, 2), round(h["za"], 2)) for h in HOLES if h.get("used", 0) > 1][:10]
print("TILES", json.dumps(TILE_REPORT))

# ------------------------------------------------------------------------------------------------ UVs, report, save
for o in MASS.objects:
    if o.type == "MESH":
        box_uv(o.data)


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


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
