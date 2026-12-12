# Langley Hall (University of Pittsburgh, OSM way/154400674; cmu:false): facades and roofs (PASS 2). Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/langley_hall.blend \
#       --python blender/reference/langley_hall/src/facades.py
# 1. re-execs massing.py in-process (rebuilds LANGLEY_HALL_MASSING, no save, no verify), 2. rebuilds every other child
# collection of LANGLEY_HALL, 3. box UVs, 4. lidar check, save.
#
# Method: every wall is a line a->b in the building grid G (u, v) with outward = right of a->b. Along each wall the
# exposed z intervals are sampled every 0.5 m against all massing volumes and the attached procedural neighbours
# (Life Science Annex, Clapp, Crawford from ref.json), so the skin stops where another volume covers the wall. Each
# exposed band gets a skin OFF proud of the massing with recessed openings (glass at G_W); the massing stays the
# shadow / collider source and the roof fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Aug 2021, 165 Ruskin Ave (pano ilbSL81yFixTedIyxfi4mQ, heading 227) and 199 Ruskin Ave (pano
#     sWSOVRQ0FzzAyhyOHk6zkQ): NE face = limestone panels, narrow window strips (dark spandrel + vision pane per
#     storey, 5 storeys) in groups of 2-3 between projecting ribbed-aluminium shafts (dark grey lower segment), a dark
#     overhanging roof fascia, a louvre band with concrete piers over a pink exposed-aggregate plinth; at the N end a
#     grey curtain-wall stair bay against Crawford.
#   Street View Nov 2020 / Aug 2021 at the bridge (panos 4by49rT3ZAoSHQ4qzxKK4A, koJ20tHyok20vjKFVOgg9Q): the bridge is
#     a light-grey metal-panel box, 3 rows of square windows, 2 blank panel rows, a glass greenhouse on top; open
#     service drive below (light soffit); pink aggregate base at Langley's SE corner.
#   Street View Sep 2022, 142 / 148 / 179 Tennyson Ave: wing A = blank limestone walls on a pink granite base with small
#     vents at the base, an entrance in the W bump (lantern), a side door at the W end of the N face; the court N of
#     the wing leads to a white-columned entrance canopy.
#   Google 3D (2026-12-12): the court canopy (teal curved roof on white columns) in front of the wing B vault, the white
#     ribbed metal box on wing B, the SW face of the bar above the wings (uniform window strips, no shafts).
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "langley_hall", "LANGLEY_HALL"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}                          # "__v__": massing.py skips its own verify + save
exec(open(SRC + "massing.py").read(), MS)
G = MS["G"]
VOLS = MS["V"]
B_W, B_E, B_S, B_N = MS["B_W"], MS["B_E"], MS["B_S"], MS["B_N"]
B_WALL_E, Z_FASCIA, Z_DECK, Z_BAND = MS["B_WALL_E"], MS["Z_FASCIA"], MS["Z_DECK"], MS["Z_BAND"]
SHAFTS, SHAFT_W = MS["SHAFTS"], MS["SHAFT_W"]
SHAFT_U1, SHAFT_Z0, SHAFT_TOP = MS["SHAFT_U1"], MS["SHAFT_Z0"], MS["SHAFT_TOP"]
BR_W, BR_E, BR_S, BR_N = MS["BR_W"], MS["BR_E"], MS["BR_S"], MS["BR_N"]
BR_SOFFIT, BR_EAVE, BR_RIDGE, BR_RIDGE_U = MS["BR_SOFFIT"], MS["BR_EAVE"], MS["BR_RIDGE"], MS["BR_RIDGE_U"]
a_west = MS["a_west"]
A_E, A_S, A_N, X_W, X_S, X_N, Z_A = MS["A_E"], MS["A_S"], MS["A_N"], MS["X_W"], MS["X_S"], MS["X_N"], MS["Z_A"]

OFF, G_W = 0.10, 0.05                               # skin plane / glass plane, outward of the massing wall
# (export pass: glass 0.05 m off the massing, not 0.015, so panes never z-fight the massing faces at distance)
LEAF = 0.04                                         # door leaf plane
LIME, MEMB = "MAT_Limestone", "MAT_RoofMembraneDark"
AGG = GRAN = "MAT_ExposedAggregate"            # pink aggregate plinth / pink granite base: one material
GLASS, SPAN, VISION = "MAT_GlassDark", "MAT_SpandrelGlassNavy", "MAT_GlassGrey"
MULL, LOUV, DARK = "MAT_MullionSilver", "MAT_Louvre", "MAT_MetalPanelDark"
ALU = PANEL = "MAT_MetalPanel"
WHITE = "MAT_WhitePanel"
GH, BRONZE = "MAT_GreenhouseGlass", "MAT_DarkBronze"
RAIL, JOINT = BRONZE, "MAT_MullionGrey"

# storeys of the bar (lidar: bridge glazing returns 15.0 / 18.5 / 22.0 / 25.5 / 27.5; court grade 15.0 = floor 1).
# Export pass (review defect 1, Street View 165 Ruskin Ave): each strip has 9 alternating panes, 4 storeys of navy
# spandrel + vision pane plus a top navy spandrel (floors 2-5 above the plinth floor; the 6th is the penthouse)
F1 = 15.00
FLOORS = [F1 + 3.45 * k for k in range(4)]          # 15.0 / 18.45 / 21.9 / 25.35
TOP_SPAN = 28.80                                    # top spandrel 28.8 -> 29.5
STRIP_TOP = 29.50
SPAN_H = 1.45                                       # dark spandrel at the foot of each storey, 2.0 m vision pane above
LOUV_Z = (13.95, 14.85)                             # basement louvre band along Ruskin Ave (over the aggregate plinth)

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)      # shared: vision panes read dark
mat(SPAN, (0.10, 0.11, 0.16), 0.25, 0.4)                   # opaque navy spandrel glass in the window strips
mat(VISION, (0.36, 0.40, 0.43), 0.06, 0.4, cull=False)     # strip vision panes read light grey (sky reflection)
mat(MULL, (0.62, 0.64, 0.66), 0.35, 0.7)                   # shared: aluminium strip frames, transoms
mat(LOUV, (0.30, 0.31, 0.31), 0.6, 0.3)                    # shared: basement louvres, penthouse louvres
mat(AGG, (0.55, 0.42, 0.38), 0.9)                          # pink exposed-aggregate plinth (Ruskin Ave, SE end)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                  # shared: doors, lanterns
mat(JOINT, (0.45, 0.47, 0.49), 0.4, 0.5)                   # curtain-wall grid, panel joints
mat(PANEL, (0.70, 0.71, 0.72), 0.4, 0.6)
mat("MAT_WhitePanel", (0.86, 0.85, 0.81), 0.6)             # shared: white ribbed metal box on wing B
mat(GH, (0.80, 0.83, 0.82), 0.2, 0.0)
assert all(n in bpy.data.materials for n in (LIME, MEMB, DARK, "MAT_MetalRoof"))


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def poly(s, P, N, m):
        P = [Vector(p) for p in P]
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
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


def put(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ cover test (massing volumes + neighbours)
def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def _interp(prof, t):
    for (t0, z0), (t1, z1) in zip(prof, prof[1:]):
        if t0 - 1e-6 <= t <= t1 + 1e-6:
            return z0 + (z1 - z0) * (t - t0) / max(t1 - t0, 1e-9)
    return None


def cover(u, v):
    """z intervals of everything standing at plan point (u, v): massing volumes and the attached neighbours"""
    out = []
    x, y = G(u, v)
    for vol in VOLS:
        base = -100.0 if vol["base"] == "ground" else float(vol["base"])
        if vol["kind"] == "prism":
            if pip(x, y, vol["poly"]):
                out.append((base, vol["top"]))
        else:
            prof, a0, a1 = vol["prof"], vol["a0"], vol["a1"]
            t, a = (u, v) if vol["axis"] == "v" else (v, u)
            if a0 <= a <= a1 and prof[0][0] <= t <= prof[-1][0]:
                out.append((base, _interp(prof, t)))
    for nb in ref["neighbors"]:
        if nb["name"] in ("Life Science Annex", "Clapp Hall", "Crawford Hall") and pip(x, y, nb["outer"]):
            out.append((-100.0, nb["top"]))
    return out


def subtract(z0, z1, covers):
    segs = [(z0, z1)]
    for c0, c1 in covers:
        nxt = []
        for a, b in segs:
            if c1 <= a or c0 >= b:
                nxt.append((a, b))
                continue
            if c0 > a:
                nxt.append((a, c0))
            if c1 < b:
                nxt.append((c1, b))
        segs = nxt
    return [(round(a, 3), round(b, 3)) for a, b in segs if b - a > 0.05]


class Wall:
    def __init__(s, name, a, b, ztop, ground_pad=0.30, zbot=None):
        s.name, s.a, s.b, s.ztop = name, a, b, ztop
        du, dv = b[0] - a[0], b[1] - a[1]
        s.L = math.hypot(du, dv)
        s.du, s.dv = du / s.L, dv / s.L
        s.nu, s.nv = s.dv, -s.du
        p0, p1 = Vector((*G(*a), 0)), Vector((*G(*b), 0))
        s.p0 = p0
        s.t = (p1 - p0).normalized()
        s.n = Vector((s.t.y, -s.t.x, 0))
        s.mb, s.db = MB(), MB()
        s.holes = []
        s.zbot = zbot
        s.pad = ground_pad
        s.segs = s._segments()

    def uv(s, sv, w=0.0):
        return s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w

    def s_of(s, u, v):
        return (u - s.a[0]) * s.du + (v - s.a[1]) * s.dv

    def P(s, sv, w, z):
        q = s.p0 + s.t * sv + s.n * w
        return (q.x, q.y, z)

    def ground(s, sv, w=1.0):
        return gz_uv(*s.uv(sv, w))

    def _segments(s):
        n = max(2, int(math.ceil(s.L / 0.5)))
        cuts = [s.L * k / n for k in range(n + 1)]
        out = []
        for c0, c1 in zip(cuts, cuts[1:]):
            m = (c0 + c1) / 2
            zb = s.zbot if s.zbot is not None else min(s.ground(c0, 0.6), s.ground(c1, 0.6), s.ground(m, 0.6)) - s.pad
            ex = subtract(zb, s.ztop, cover(*s.uv(m, 0.15)))
            if out and out[-1][2] == ex:
                out[-1][1] = c1
            else:
                out.append([c0, c1, ex])
        return [sg for sg in out if sg[2]]

    def exposed(s, sv):
        for a, b, ex in s.segs:
            if a - 1e-6 <= sv <= b + 1e-6:
                return ex
        return []

    def fits(s, a, b, z0, z1):
        """True when [a, b] x [z0, z1] lies inside one exposed interval along its whole width"""
        n = max(2, int((b - a) / 0.25) + 1)
        for k in range(n):
            ex = s.exposed(a + (b - a) * k / (n - 1))
            if not any(e0 <= z0 + 1e-6 and z1 <= e1 + 1e-6 for e0, e1 in ex):
                return False
        return True

    # wall-local primitives
    def quad(s, mb, s0, s1, z0, z1, w, m, sign=1):
        if s1 - s0 > 1e-4 and z1 - z0 > 1e-4:
            mb.poly([s.P(s0, w, z0), s.P(s1, w, z0), s.P(s1, w, z1), s.P(s0, w, z1)], tuple(s.n * sign), m)

    def side(s, mb, sv, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            mb.poly([s.P(sv, w0, z0), s.P(sv, w1, z0), s.P(sv, w1, z1), s.P(sv, w0, z1)], tuple(s.t * sign), m)

    def flat(s, mb, s0, s1, w0, w1, z, sign, m):
        if s1 - s0 > 1e-4 and w1 - w0 > 1e-4:
            mb.poly([s.P(s0, w0, z), s.P(s1, w0, z), s.P(s1, w1, z), s.P(s0, w1, z)], (0, 0, sign), m)

    def box(s, mb, s0, s1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if s1 - s0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.quad(mb, s0, s1, z0, z1, w1, m, 1)
        if "B" in sides: s.quad(mb, s0, s1, z0, z1, w0, m, -1)
        if "T" in sides: s.flat(mb, s0, s1, w0, w1, z1, 1, m)
        if "D" in sides: s.flat(mb, s0, s1, w0, w1, z0, -1, m)
        if "L" in sides: s.side(mb, s0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.side(mb, s1, w0, w1, z0, z1, 1, m)

    def hole(s, a, b, z0, z1, reveal=LIME, glass=None):
        """recessed opening: cut from the skin, reveal faces back to the glass plane, optional pane"""
        s.holes.append((a, b, z0, z1, reveal))
        if glass:
            s.quad(s.mb, a, b, z0, z1, G_W, glass)


def build_skin(W, m_of, zcuts=()):
    """skin at OFF over every exposed band, with W.holes cut out; material per cell from m_of(W, s, z)"""
    cuts = set()
    for a, b, ex in W.segs:
        cuts |= {a, b}
    for h in W.holes:
        cuts |= {h[0], h[1]}
    cuts = sorted(c for c in cuts if -1e-6 <= c <= W.L + 1e-6)
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-4:
            continue
        mid = (a + b) / 2
        hs = sorted((h for h in W.holes if h[0] <= mid <= h[1]), key=lambda h: h[2])
        for e0, e1 in W.exposed(mid):
            solids, z = [], e0
            for h in hs:
                if h[3] <= e0 or h[2] >= e1:
                    continue
                if h[2] > z:
                    solids.append((z, h[2]))
                z = max(z, h[3])
            if e1 > z:
                solids.append((z, e1))
            for z0, z1 in solids:
                zs = [z0] + sorted(c for c in zcuts if z0 < c < z1) + [z1]
                for za, zb in zip(zs, zs[1:]):
                    W.quad(W.mb, a, b, za, zb, OFF, m_of(W, mid, (za + zb) / 2))
    for (a, b, za, zb, rv) in W.holes:
        W.side(W.mb, a, G_W, OFF, za, zb, 1, rv)
        W.side(W.mb, b, G_W, OFF, za, zb, -1, rv)
        W.flat(W.mb, a, b, G_W, OFF, za, 1, rv)
        W.flat(W.mb, a, b, G_W, OFF, zb, -1, rv)


def finish(W, cname, detail_cname=None):
    put(W.mb, "F_" + W.name, cname)
    put(W.db, "D_" + W.name, detail_cname or cname.replace("FACADE_", "") + "_DETAIL", collide=False)


ENTRANCES = []


# ------------------------------------------------------------------ elements
def strip(W, sc, width, zb, zt, floors=FLOORS + [TOP_SPAN]):
    """narrow full-height window strip: per storey a navy spandrel at the foot, vision pane above, aluminium frame"""
    a, b = sc - width / 2, sc + width / 2
    W.hole(a, b, zb, zt, reveal=LIME)
    edges = [zb]
    for f in floors:
        if zb - 1e-6 <= f < zt:
            for z in (f, f + SPAN_H):
                if zb < z < zt:
                    edges.append(z)
    edges = sorted(set(edges + [zt]))
    for z0, z1 in zip(edges, edges[1:]):
        is_span = any(abs(z0 - f) < 1e-6 for f in floors) and z1 - z0 <= SPAN_H + 1e-6
        W.quad(W.mb, a, b, z0, z1, G_W, SPAN if is_span else VISION)
    d = W.db
    fw = 0.05
    for x0, x1 in ((a, a + fw), (b - fw, b)):
        W.box(d, x0, x1, G_W, G_W + 0.05, zb, zt, MULL, "FLR")
    for z in edges:
        z0, z1 = max(zb, z - 0.03), min(zt, z + 0.03)
        W.box(d, a + fw, b - fw, G_W, G_W + 0.045, z0, z1, MULL, "FTD")


def louvre(W, a, b, z0, z1):
    W.hole(a, b, z0, z1, reveal="MAT_Concrete")
    W.quad(W.mb, a, b, z0, z1, G_W - 0.01, LOUV)    # 0.04 off the massing (was 5 mm: z-fight)
    n = max(2, int((z1 - z0) / 0.15))
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        W.box(W.db, a, b, G_W, G_W + 0.045, z - 0.025, z + 0.025, LOUV, "FTD")


def basement_window(W, a, b, z0, z1, panes=2):
    """dark basement window group in the louvre band, silver frame and mullions (Street View 165 Ruskin Ave)"""
    W.hole(a, b, z0, z1, reveal="MAT_Concrete", glass=GLASS)
    for k in range(panes + 1):
        x = a + (b - a) * k / panes
        W.box(W.db, max(a, x - 0.04), min(b, x + 0.04), G_W, G_W + 0.04, z0, z1, MULL, "FLR")
    for z in (z0, z1):
        W.box(W.db, a, b, G_W, G_W + 0.04, max(z0, z - 0.04), min(z1, z + 0.04), MULL, "FTD")


def door(W, sc, width, zs, h, leaves=2, glass=False, transom=0.0, label="", lamp=False):
    a, b = sc - width / 2, sc + width / 2
    zt = zs + h
    W.hole(a, b, zs, zt + transom, reveal=LIME)
    W.quad(W.mb, a, b, zs, zt, LEAF, GLASS if glass else BRONZE)
    W.flat(W.mb, a, b, LEAF, OFF, zs, 1, "MAT_Concrete")
    if transom:
        W.quad(W.mb, a, b, zt, zt + transom, G_W, GLASS)
    d = W.db
    fw = 0.06
    wf = LEAF
    for x0, x1 in ((a, a + fw), (b - fw, b)):
        W.box(d, x0, x1, wf, wf + 0.05, zs, zt + transom, BRONZE if glass else RAIL, "FLR")
    W.box(d, a, b, wf, wf + 0.05, zt - 0.04, zt + 0.04, BRONZE if glass else RAIL, "FTD")
    if leaves == 2:
        W.box(d, (a + b) / 2 - 0.03, (a + b) / 2 + 0.03, wf, wf + 0.05, zs, zt, BRONZE if glass else RAIL, "FLR")
    for k in range(leaves):                          # pull handles
        x = a + width * (k + 0.5) / leaves + (0.25 if k == 0 and leaves == 2 else -0.25 if leaves == 2 else 0.3)
        W.box(d, x - 0.015, x + 0.015, wf + 0.05, wf + 0.10, zs + 0.9, zs + 1.3, MULL, "FLR")
    if lamp:
        for x in (a - 0.45, b + 0.45):
            W.box(d, x - 0.10, x + 0.10, OFF, OFF + 0.22, zs + 2.2, zs + 2.6, BRONZE, "FTDLR")
            W.quad(d, x - 0.07, x + 0.07, zs + 2.25, zs + 2.55, OFF + 0.225, "MAT_WhitePanel")
    u, v = W.uv(sc, 0.0)
    ENTRANCES.append((W.name, label, (u, v), zs, W.ground(sc, 1.5)))
    return a, b


def steps_to(W, a, b, zs, zg, depth_landing=1.4, tread=0.32, cname="FACADE_STEPS"):
    """landing at the sill + straight run of risers (<= 0.30) down to the lawn, built outward from the skin"""
    mb = MB()
    rise = zs - zg
    n = max(1, int(math.ceil(rise / 0.30 - 1e-6))) if rise > 0.05 else 0
    w0 = OFF
    W.box(mb, a - 0.3, b + 0.3, w0, w0 + depth_landing, zg - 0.4, zs, "MAT_Concrete", "FTLR")
    for k in range(n):
        z = zs - rise * (k + 1) / n
        if k == n - 1:
            break
        wk0 = w0 + depth_landing + k * tread
        W.box(mb, a - 0.3, b + 0.3, wk0, wk0 + tread, zg - 0.4, z, "MAT_Concrete", "FTLR")
    put(mb, f"STEPS_{W.name}_{len(ENTRANCES)}", cname)
    # handrails at both ends of the run (no collide)
    d = MB()
    run = depth_landing + max(0, n - 1) * tread
    for x in (a - 0.25, b + 0.25):
        W.box(d, x - 0.025, x + 0.025, w0 + 0.2, w0 + run + 0.05, zs + 0.86, zs + 0.92, RAIL, "FTDLR")
        for wp in (w0 + 0.25, w0 + run):
            zz = zs if wp < w0 + depth_landing else zg
            W.box(d, x - 0.025, x + 0.025, wp - 0.025, wp + 0.025, zz, zs + 0.9, RAIL, "FBLR")
    put(d, f"RAIL_{W.name}_{len(ENTRANCES)}", "RAILS_DETAIL", collide=False)
    return n


# ================================================================== the bar: NE face (Ruskin Ave)
def m_ne(W, sv, z):
    if z < LOUV_Z[0]:
        return AGG
    if z < LOUV_Z[1]:
        return "MAT_Concrete"
    return LIME


mat("MAT_Concrete", (0.62, 0.60, 0.56), 0.9)
NE = Wall("Bar_NE", (B_WALL_E, B_S), (B_WALL_E, B_N), Z_FASCIA)
CW = (644.00, B_N)                                  # curtain-wall stair bay at the Crawford end
sh_edges = [(vc - SHAFT_W / 2, vc + SHAFT_W / 2) for vc in SHAFTS]
sections = []
prev = B_S + 1.0                                    # corner pier at the SE end
for s0, s1 in sh_edges:
    sections.append((prev, s0))
    prev = s1
sections = [sc for sc in sections if sc[1] - sc[0] > 2.5]
STRIPS_NE = []
for v0, v1 in sections:
    n = max(1, round((v1 - v0) / 3.6))
    for k in range(n):
        STRIPS_NE.append(v0 + (v1 - v0) * (k + 0.5) / n)
for vc in STRIPS_NE:
    sc = NE.s_of(B_WALL_E, vc)
    if NE.fits(sc - 0.5, sc + 0.5, F1, STRIP_TOP):
        strip(NE, sc, 1.00, F1, STRIP_TOP)
# curtain wall (grey grid, 4 x 10 panes) on the stair bay
s0, s1 = NE.s_of(B_WALL_E, CW[0]), NE.s_of(B_WALL_E, CW[1])
NE.hole(s0, s1, F1, STRIP_TOP, reveal=MULL)
NE.quad(NE.mb, s0, s1, F1, STRIP_TOP, G_W, GLASS)
for k in range(5):
    x = s0 + (s1 - s0) * k / 4
    NE.box(NE.db, x - 0.04, x + 0.04, G_W, G_W + 0.10, F1, STRIP_TOP, "MAT_MullionGrey", "FLR")
for k in range(11):
    z = F1 + (STRIP_TOP - F1) * k / 10
    NE.box(NE.db, s0, s1, G_W, G_W + 0.08, z - 0.04, z + 0.04, "MAT_MullionGrey", "FTD")
# louvre band: panels between concrete piers on a 3.0 m module, where the plinth is high enough
pitch = 3.0
k = 0
while True:
    a = 1.6 + k * pitch
    b = a + pitch - 0.45
    if b > NE.L - 0.5:
        break
    z0 = max(LOUV_Z[0], max(NE.ground(a, 1.0), NE.ground(b, 1.0)) + 0.15)
    if LOUV_Z[1] - z0 > 0.30 and NE.fits(a, b, z0, LOUV_Z[1]):
        vmid = NE.uv((a + b) / 2)[1]
        if 594.5 <= vmid <= 603.5:                  # group of dark basement windows (4 panes, v ~596-602)
            basement_window(NE, a, b, z0, LOUV_Z[1] - 0.05)
        else:
            louvre(NE, a, b, z0, LOUV_Z[1] - 0.05)
    k += 1
build_skin(NE, m_ne, zcuts=LOUV_Z)
# limestone panel joints (horizontal, every storey) are left to the material; a projecting sill course at 14.85
for a, b, ex in NE.segs:
    for e0, e1 in ex:
        if e0 < LOUV_Z[1] < e1:
            NE.box(NE.db, a, b, OFF, OFF + 0.08, LOUV_Z[1] - 0.02, LOUV_Z[1] + 0.12, LIME, "FTD")
finish(NE, "FACADE_NE")

# shafts: dark grey lower segment, ribbed aluminium above, joints every second storey
shm, shd = MB(), MB()
# export pass (review defect 2): the shafts stand on the louvre band (14.85) and rise through the fascia to the coping
# top; the dark section is the first storey above the band (14.85 -> 18.45)
Z_SH_DARK = FLOORS[1]
for vc in SHAFTS:
    v0, v1 = vc - SHAFT_W / 2, vc + SHAFT_W / 2
    u1 = SHAFT_U1
    faces = [Wall(f"Shaft{vc}_F", (u1, v0), (u1, v1), SHAFT_TOP, zbot=0.0),
             Wall(f"Shaft{vc}_S", (B_WALL_E + OFF, v0), (u1, v0), SHAFT_TOP, zbot=0.0),
             Wall(f"Shaft{vc}_N", (u1, v1), (B_WALL_E + OFF, v1), SHAFT_TOP, zbot=0.0)]
    for Wf in faces:
        L = Wf.L
        Wf.box(shm, 0, L, 0.0, 0.03, SHAFT_Z0, Z_SH_DARK, DARK, "F")
        if Wf.name.endswith("_F"):
            for r in range(1, 6):                    # vertical ribs
                x = L * r / 6
                Wf.box(shd, x - 0.04, x + 0.04, 0.0, 0.05, Z_SH_DARK, SHAFT_TOP - 0.02, ALU, "FLR")
        for z in (FLOORS[2] - 0.05, TOP_SPAN - 0.05):
            Wf.box(shd, 0, L, 0.0, 0.012, z - 0.02, z + 0.02, JOINT, "F")
    # dark underside on the louvre band
    q = [G(B_WALL_E + OFF, v0), G(u1 + 0.03, v0), G(u1 + 0.03, v1), G(B_WALL_E + OFF, v1)]
    shm.poly([(x, y, SHAFT_Z0 - 0.01) for x, y in q], (0, 0, -1), DARK)
put(shm, "F_Shafts_Base", "FACADE_NE")
put(shd, "D_Shafts", "NE_DETAIL", collide=False)

# fascia: dark panel over the whole NE edge of the roof band (29.8 -> 32.7) with a light coping
fa = Wall("Fascia_NE", (B_E, B_S - 0.10), (B_E, B_N), Z_BAND, zbot=Z_FASCIA)
fm = MB()
_runs, _p = [], 0.0                                  # fascia / coping runs between the shafts (they rise through it)
for vc in SHAFTS:
    s0_, s1_ = fa.s_of(B_E, vc - SHAFT_W / 2), fa.s_of(B_E, vc + SHAFT_W / 2)
    _runs.append((_p, s0_))
    _p = s1_
_runs.append((_p, fa.L))
for k, (r0, r1) in enumerate(_runs):
    fa.box(fm, r0, r1, 0.0, 0.03, Z_FASCIA, Z_BAND, DARK, "F")
    fa.box(fm, r0 - (0.03 if k == 0 else 0.0), r1, -3.45, 0.05, Z_BAND, Z_BAND + 0.06, PANEL,
           "TF" + ("L" if k == 0 else "LR"))
for vc in SHAFTS:                                    # coping continues behind each shaft (shaft back face u -363.0)
    s0_, s1_ = fa.s_of(B_E, vc - SHAFT_W / 2), fa.s_of(B_E, vc + SHAFT_W / 2)
    fa.box(fm, s0_, s1_, -3.45, B_WALL_E - B_E, Z_BAND, Z_BAND + 0.06, PANEL, "T")
put(fm, "F_Fascia", "ROOFS")

# ================================================================== the bar: SW face (above the wings, the court)
SW = Wall("Bar_SW", (B_W, B_N), (B_W, B_S), MS["Z_WPAR"])
for k in range(14):
    vc = 599.0 + 3.5 * k
    sc = SW.s_of(B_W, vc)
    ex = SW.exposed(sc)
    if not ex:
        continue
    e0 = min(e[0] for e in ex)
    zb = next((f for f in FLOORS if f >= e0 + 0.30), None)
    if zb is None:
        continue
    if SW.fits(sc - 0.5, sc + 0.5, zb, STRIP_TOP):
        strip(SW, sc, 1.00, zb, STRIP_TOP)
build_skin(SW, lambda W, s, z: GRAN if z < F1 + 0.40 else LIME, zcuts=(F1 + 0.40,))
finish(SW, "FACADE_SW")

# ================================================================== the bar: SE end (bridge / service drive)
SE = Wall("Bar_SE", (B_W, B_S), (B_WALL_E, B_S), Z_DECK)
sd = SE.s_of(-371.2, B_S)
zg_sd = SE.ground(sd, 1.0)
door(SE, sd, 1.0, round(zg_sd + 0.15, 2), 2.20, leaves=1, label="service door under the bridge (service drive off Ruskin Ave)")
build_skin(SE, lambda W, s, z: AGG if z < LOUV_Z[1] else LIME, zcuts=(LOUV_Z[1],))
finish(SE, "FACADE_SE")

# ================================================================== the bridge to Clapp (both long faces)
# export pass (review defect 7, Street View 137 Ruskin Ave): 12 near-square windows per row at ~1.46 m pitch with
# narrow panel mullions; the lowest sills one panel row (~1.4 m) above the soffit
BRIDGE_ROWS = [(16.40, 17.80), (19.90, 21.30), (23.40, 24.80)]
Z_BR_BOX = 30.40                                    # top of the metal-panel box; greenhouse glass above


def bridge_face(W):
    n = 12
    pitch = W.L / n
    for r0, r1 in BRIDGE_ROWS:
        for k in range(n):
            sc = pitch * (k + 0.5)
            a, b = sc - 0.64, sc + 0.64
            if W.fits(a, b, r0, r1):
                W.hole(a, b, r0, r1, reveal=PANEL, glass=GLASS)
                W.box(W.db, a, b, G_W, G_W + 0.05, (r0 + r1) / 2 - 0.02, (r0 + r1) / 2 + 0.02, MULL, "FTD")
    build_skin(W, lambda W_, s, z: GH if z > Z_BR_BOX else PANEL, zcuts=(Z_BR_BOX,))
    # panel joints on the solid bands (vertical every window pitch, horizontal at band edges)
    bands = [(BR_SOFFIT, BRIDGE_ROWS[0][0])] + [(BRIDGE_ROWS[i][1], BRIDGE_ROWS[i + 1][0]) for i in range(2)] + \
            [(BRIDGE_ROWS[2][1], Z_BR_BOX)]
    for z0, z1 in bands:
        for k in range(n + 1):
            x = pitch * k
            W.box(W.db, x - 0.015, x + 0.015, OFF, OFF + 0.012, z0, z1, JOINT, "F")
    for z in (27.35, Z_BR_BOX):
        W.box(W.db, 0, W.L, OFF, OFF + 0.012, z - 0.015, z + 0.015, JOINT, "F")
    # greenhouse wall posts (white) every pitch / 2 and a white eave beam
    for k in range(2 * n + 1):
        x = pitch * k / 2
        W.box(W.db, x - 0.03, x + 0.03, OFF, OFF + 0.06, Z_BR_BOX, BR_EAVE, "MAT_WhitePanel", "FLR")
    W.box(W.db, 0, W.L, OFF, OFF + 0.10, Z_BR_BOX - 0.05, Z_BR_BOX + 0.10, "MAT_WhitePanel", "FTD")
    W.box(W.db, 0, W.L, OFF, OFF + 0.10, BR_EAVE - 0.12, BR_EAVE, "MAT_WhitePanel", "FTD")


BNE = Wall("Bridge_NE", (BR_E, BR_S), (BR_E, B_S), BR_EAVE, zbot=BR_SOFFIT)
BSW = Wall("Bridge_SW", (BR_W, B_S), (BR_W, BR_S), BR_EAVE, zbot=BR_SOFFIT)
for W in (BNE, BSW):
    bridge_face(W)
    finish(W, "FACADE_BRIDGE")
# soffit over the service drive: light metal panel
sm = MB()
pts = [G(BR_W - OFF, BR_S), G(BR_E + OFF, BR_S), G(BR_E + OFF, B_S), G(BR_W - OFF, B_S)]
sm.poly([(x, y, BR_SOFFIT - 0.02) for x, y in pts], (0, 0, -1), "MAT_WhitePanel")
put(sm, "F_BridgeSoffit", "FACADE_BRIDGE")


# ================================================================== greenhouse frames (original 4-bay + bridge)
def gable_frames(name, uw, ue, v0, v1, zb, zeave, uridge, zridge, n_v, bays, walls=True):
    d = MB()
    Wl = Wall(name + "_L", (uw, v1), (uw, v0), zeave, zbot=zb)     # W wall, outward -u
    Wr = Wall(name + "_R", (ue, v0), (ue, v1), zeave, zbot=zb)     # E wall, outward +u
    L = v1 - v0
    for k in range(n_v + 1):
        sv = L * k / n_v
        heavy = k % max(1, n_v // bays) == 0
        hw = 0.06 if heavy else 0.03
        for Wx in ((Wl, Wr) if walls else ()):
            Wx.box(d, sv - hw, sv + hw, 0.0, 0.06, zb, zeave, "MAT_WhitePanel", "FLR")
        # rafters on both slopes (world coords)
        v = v0 + sv
        for (ua, za), (ub, zbb) in (((uw, zeave), (uridge, zridge)), ((ue, zeave), (uridge, zridge))):
            p = [G(ua, v - hw), G(ub, v - hw), G(ub, v + hw), G(ua, v + hw)]
            d.poly([(p[0][0], p[0][1], za + 0.04), (p[1][0], p[1][1], zbb + 0.04), (p[2][0], p[2][1], zbb + 0.04),
                    (p[3][0], p[3][1], za + 0.04)], (0, 0, 1), "MAT_WhitePanel")
    for Wx in ((Wl, Wr) if walls else ()):
        Wx.box(d, 0, L, 0.0, 0.10, zeave - 0.10, zeave + 0.02, "MAT_WhitePanel", "FTD")
        Wx.box(d, 0, L, 0.0, 0.10, zb, zb + 0.25, "MAT_WhitePanel", "FTD")
    q = [G(uridge - 0.12, v0), G(uridge + 0.12, v0), G(uridge + 0.12, v1), G(uridge - 0.12, v1)]
    d.poly([(x, y, zridge + 0.08) for x, y in q], (0, 0, 1), "MAT_WhitePanel")
    return d


put(gable_frames("GH_Orig", -378.70, -370.00, 591.30, 622.60, Z_DECK, 33.20, -374.35, 35.30, 24, 4),
    "D_Greenhouse", "GREENHOUSE_DETAIL", collide=False)
put(gable_frames("GH_Bridge", BR_W, BR_E, BR_S, BR_N, Z_BR_BOX, BR_EAVE, BR_RIDGE_U, BR_RIDGE, 14, 2, walls=False),
    "D_BridgeGreenhouse", "GREENHOUSE_DETAIL", collide=False)

# ================================================================== SW wing, block A
RA = [(a_west(A_S), A_S), (A_E, A_S), (A_E, A_N), (a_west(A_N), A_N), (a_west(X_N), X_N), (X_W, X_N), (X_W, X_S),
      (a_west(X_S), X_S)]
BASE_TOP = 15.35                                    # pink granite base band (Street View, Tennyson Ave)


def m_wing(W, sv, z):
    return GRAN if z < BASE_TOP else LIME


WA = []
for k in range(len(RA)):
    a, b = RA[k], RA[(k + 1) % len(RA)]
    W = Wall(f"WingA_{k}", a, b, MS["Z_APAR"])
    WA.append(W)
# k: 0 S (annex), 1 E (on wing B), 2 N (court), 3 W north part, 4 bump N, 5 bump W, 6 bump S, 7 W south part
WN, WBW = WA[2], WA[5]
# W bump: entrance (pair of dark doors, lanterns), sill = floor 1; landing + steps down to the lawn
sc = WBW.L / 2
zs = F1
a, b = door(WBW, sc, 1.90, zs, 2.40, leaves=2, glass=False, transom=0.6, lamp=True,
            label="W entrance from the Tennyson Ave lawn (wing A bump)")
steps_to(WBW, a, b, zs, WBW.ground(sc, 3.0))
# N face: side door near the W end (one step) and one upper window near the E end
sdn = WN.s_of(-403.8, A_N)
a, b = door(WN, sdn, 1.00, F1, 2.20, leaves=1, label="side door, N face of wing A (court)")
steps_to(WN, a, b, F1, WN.ground(sdn, 2.0), depth_landing=1.2)
sw = WN.s_of(-392.6, A_N)
WN.hole(sw - 0.6, sw + 0.6, 19.40, 20.80, reveal=LIME, glass=GLASS)
# W faces: small dark vents at the base (Street View heading 120 from 179 Tennyson Ave)
for W in (WA[3], WA[7]):
    n = int(W.L // 6)
    for k in range(n):
        x = W.L * (k + 0.5) / n
        zg = W.ground(x, 0.6)
        if W.fits(x - 0.35, x + 0.35, zg + 0.30, zg + 0.70):
            W.hole(x - 0.35, x + 0.35, zg + 0.30, zg + 0.70, reveal=GRAN)
            W.quad(W.mb, x - 0.35, x + 0.35, zg + 0.30, zg + 0.70, G_W, LOUV)
for W in WA:
    if W.segs:
        build_skin(W, m_wing, zcuts=(BASE_TOP,))
        finish(W, "FACADE_WING")

# W / bump parapet (the massing has the E and N ones) + light copings on all wing A parapets
pm, cm = MB(), MB()
for W in (WA[3], WA[4], WA[5], WA[6], WA[7]):
    W.box(pm, 0, W.L, -0.40, OFF, Z_A, MS["Z_APAR"], LIME, "FBLR")
for W in WA[1:]:
    W.box(cm, -0.05, W.L + 0.05, -0.45, OFF + 0.05, MS["Z_APAR"], MS["Z_APAR"] + 0.06, "MAT_WhitePanel", "FTDLR")
put(pm, "F_WingA_ParapetW", "ROOFS")
put(cm, "D_WingA_Coping", "ROOFS_DETAIL", collide=False)

# ================================================================== SW wing, block B: the white ribbed box
BX = [(-389.70, 613.30), (-383.60, 613.30), (-383.60, 623.80), (-389.70, 623.80)]
for k in range(4):
    W = Wall(f"WingB_Box_{k}", BX[k], BX[(k + 1) % 4], 24.15)
    build_skin(W, lambda W_, s, z: "MAT_WhitePanel")
    for sg in W.segs:
        for e0, e1 in sg[2]:
            n = int((sg[1] - sg[0]) / 0.6)
            for r in range(1, n):
                x = sg[0] + (sg[1] - sg[0]) * r / n
                W.box(W.db, x - 0.03, x + 0.03, OFF, OFF + 0.05, e0, e1, "MAT_WhitePanel", "FLR")
    finish(W, "FACADE_WING")

# ================================================================== court entrance under the canopy (wing B vault N face)
VN = Wall("WingB_VaultN", (-380.85, 633.40), (-391.00, 633.40), 21.30)      # outward +v
c0, c1 = VN.s_of(-383.30, 633.4), VN.s_of(-389.60, 633.4)
zst = round(max(F1, VN.ground((c0 + c1) / 2, 1.0) + 0.02), 2)
# aluminium storefront across the canopy bay: glazing 15.0 -> 18.6, transom at 17.6, a pair of glass doors in the middle
VN.hole(c0 + 0.25, c1 - 0.25, zst, 18.60, reveal=MULL)
VN.quad(VN.mb, c0 + 0.25, c1 - 0.25, zst + 2.6, 18.60, G_W, GLASS)
mid = (c0 + c1) / 2
for x0, x1 in ((c0 + 0.25, mid - 0.95), (mid + 0.95, c1 - 0.25)):
    VN.quad(VN.mb, x0, x1, zst, zst + 2.6, G_W, GLASS)
nmul = 6
for k in range(nmul + 1):
    x = c0 + 0.25 + (c1 - c0 - 0.5) * k / nmul
    VN.box(VN.db, x - 0.04, x + 0.04, G_W, G_W + 0.10, zst, 18.60, MULL, "FLR")
VN.box(VN.db, c0 + 0.25, c1 - 0.25, G_W, G_W + 0.10, zst + 2.58, zst + 2.66, MULL, "FTD")
ENTRANCES.append(("WingB_VaultN", "main court entrance under the canopy (glass doors, from Tennyson Ave)",
                  VN.uv(mid, 0.0), zst, VN.ground(mid, 1.5)))
VN.quad(VN.mb, mid - 0.95, mid + 0.95, zst, zst + 2.6, LEAF, GLASS)
for x in (mid - 0.95, mid, mid + 0.95):
    VN.box(VN.db, x - 0.05, x + 0.05, LEAF, G_W + 0.03, zst, zst + 2.6, BRONZE, "FLR")
VN.box(VN.db, mid - 0.95, mid + 0.95, LEAF, G_W + 0.03, zst, zst + 0.12, BRONZE, "FT")
for x in (mid - 0.25, mid + 0.25):
    VN.box(VN.db, x - 0.015, x + 0.015, G_W + 0.02, G_W + 0.07, zst + 0.9, zst + 1.5, MULL, "FLR")
build_skin(VN, lambda W_, s, z: GRAN if z < F1 + 0.40 else LIME, zcuts=(F1 + 0.40,))
finish(VN, "FACADE_WING")
# canopy columns (white, square 0.30) on the outer edge, floor slab flush with the court
colm = MB()
for u in (-389.15, -383.75):                        # export pass (review defect 3): the door axis -386.45 stays clear
    Wc = Wall("col", (u - 0.15, 638.40), (u + 0.15, 638.40), 19.35, zbot=0.0)
    for (s0_, s1_, w0, w1) in ((0, 0.3, 0.0, 0.3),):
        Wc.box(colm, 0, 0.3, -0.3, 0.0, Wc.ground(0.15, 0.0) - 0.2, 19.35, WHITE, "FBLR")
put(colm, "F_CanopyColumns", "FACADE_WING")

# ================================================================== penthouses / rooftop: louvres + roof doors
PH = {"M_Penthouse_N": (35.30, [(-374.6, 627.8), (-368.0, 627.8), (-368.0, 640.4), (-374.6, 640.4)]),
      "M_Penthouse_S_Upper": (36.80, [(-377.3, 581.0), (-372.8, 581.0), (-372.8, 585.6), (-377.3, 585.6)])}
P1 = [(-378.80, 577.90), (-365.30, 577.90), (-365.30, 588.30), (-369.30, 588.30), (-369.30, 591.30),
      (-378.80, 591.30)]
PH["M_Penthouse_S"] = (33.80, P1)
for nm, (ztp, ring) in PH.items():
    for k in range(len(ring)):
        W = Wall(f"{nm[2:]}_{k}", ring[k], ring[(k + 1) % len(ring)], ztp, zbot=Z_DECK if nm != "M_Penthouse_S_Upper" else 33.80)
        if not W.segs or W.L < 2.5:
            continue
        x = W.L / 2
        e = W.exposed(x)
        if not e:
            continue
        e0, e1 = e[0]
        if e1 - e0 > 2.6 and W.fits(x - 0.9, x + 0.9, e0 + 0.5, e0 + 1.7):
            louvre(W, x - 0.9, x + 0.9, e0 + 0.5, e0 + 1.7)
        if k == 3 and nm == "M_Penthouse_N" and W.fits(W.L - 2.5, W.L - 1.5, Z_DECK + 0.15, Z_DECK + 2.25):
            door(W, W.L - 2.0, 0.95, Z_DECK + 0.15, 2.10, leaves=1, label="roof door, north penthouse (not public)")
        if k == 5 and nm == "M_Penthouse_S" and W.fits(1.0, 2.0, Z_DECK + 0.15, Z_DECK + 2.25):
            door(W, 1.5, 0.95, Z_DECK + 0.15, 2.10, leaves=1, label="roof door, greenhouse headhouse (not public)")
        build_skin(W, lambda W_, s, z: LIME)
        finish(W, "ROOFS", "ROOFS_DETAIL")

# W parapet coping of the bar
cp = MB()
SWc = Wall("Bar_SW_coping", (B_W, 644.50), (B_W, B_S), MS["Z_WPAR"])
SWc.box(cp, -0.03, SWc.L, -0.50, OFF + 0.06, MS["Z_WPAR"], MS["Z_WPAR"] + 0.08, LIME, "FTDLR")
put(cp, "F_Bar_Coping", "ROOFS")

# exhaust stacks: a quarter-round hood on each (export pass, review defect 8: Google 3D 225h / 315h show big curved
# hoods on the stacks beside the NE band). The hood rises vertically at the stack's W side to 36.3 (lidar top) and
# curves down to the band side.
fm = MB()
HOOD_SEG = 7
for vol in VOLS:
    if vol["name"].startswith("M_ExhaustFan"):
        # stack extent in G from its ring (rectG corners)
        uv_ = [(x * math.cos(math.radians(42.9)) + y * math.sin(math.radians(42.9)),
                -x * math.sin(math.radians(42.9)) + y * math.cos(math.radians(42.9))) for x, y in vol["poly"]]
        u0, u1 = min(p[0] for p in uv_), max(p[0] for p in uv_)
        v0, v1 = min(p[1] for p in uv_) + 0.05, max(p[1] for p in uv_) - 0.05
        z0, zt = vol["top"], 36.30
        ru, rz = (u1 - u0) - 0.05, zt - z0
        sec = [(u0, z0)] + [(u0 + ru * math.sin(math.pi / 2 * k / HOOD_SEG), z0 + rz * math.cos(math.pi / 2 * k / HOOD_SEG))
                            for k in range(HOOD_SEG + 1)]
        A = [(*G(u, v0), z) for u, z in sec]
        B = [(*G(u, v1), z) for u, z in sec]
        nv = Vector((*G(0, -1), 0)) - Vector((*G(0, 0), 0))
        A.reverse()
        fm.poly(A, tuple(nv), WHITE)
        fm.poly(B, tuple(-nv), WHITE)
        for i in range(len(sec) - 1):
            pa, pb = sec[i], sec[i + 1]
            q = [(*G(pa[0], v0), pa[1]), (*G(pb[0], v0), pb[1]), (*G(pb[0], v1), pb[1]), (*G(pa[0], v1), pa[1])]
            # outward normal of this segment in the (u, z) section
            du, dz = pb[0] - pa[0], pb[1] - pa[1]
            nu, nz = (-dz, du) if i else (-1.0, 0.0)
            if i and (nu * (pa[0] - u0) + nz * (pa[1] - z0)) < 0:
                nu, nz = -nu, -nz
            nw = Vector((*G(nu, 0), 0)) - Vector((*G(0, 0), 0))
            fm.poly(q, (nw.x, nw.y, nz), WHITE)
put(fm, "F_ExhaustFans", "ROOFS")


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
        for p in me.polygons:
            n = o.matrix_world.to_3x3() @ p.normal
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


for c in list(top.children):
    if c.name.endswith("_DETAIL"):
        c["cm_collide"] = 0
        for o in c.objects:
            o["cm_collide"] = 0
print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
for e in ENTRANCES:
    (u, v), zs, zg_ = e[2], e[3], e[4]
    x, y = G(u, v)
    print("ENTRANCE", e[0], "|", e[1], f"| uv ({u:.2f}, {v:.2f}) xy ({x:.2f}, {y:.2f}) sill {zs:.2f} grade {zg_:.2f}")
print("STRIPS_NE", [round(v, 2) for v in STRIPS_NE])
for W in (NE, SW, SE, BNE, BSW, VN) + tuple(WA):
    print("FACE", W.name, "L", round(W.L, 2), "holes", len(W.holes),
          [(round(a, 1), round(b, 1), ex) for a, b, ex in W.segs][:6])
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
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
