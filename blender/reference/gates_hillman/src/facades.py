"""Pass 2: facades + roofs of the Gates and Hillman Centers. Re-runnable (headless):

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/gates_hillman.blend \
        --python blender/reference/gates_hillman/src/facades.py [-- --verify]

Builds child collections of GATES_HILLMAN from massing_spec.json + ref.json (DEM for the real grade):
  GATES_HILLMAN_FACADE_GATES / _FACADE_HILLMAN   punched windows (linked window-unit meshes, silver zinc surrounds)
  GATES_HILLMAN_FACADE_COURTYARD                 curtain walls (courtyard faces, lightwell, connector, west undercroft)
  GATES_HILLMAN_FACADE_ENTRANCES                 storefronts / doors at the sampled grade, canopies, garage mouth
  GATES_HILLMAN_ROOFS                            copings, green roofs, terrace, rooftop fans
  GATES_HILLMAN_WINDOW_DETAIL / _RAIL_DETAIL     mullions, transoms, railings (cm_collide = 0)
Massing edits (idempotent): the west undercroft under the cantilever is cut out of M_Gates_Main (pristine mesh kept as
fake-user FAC_orig_M_Gates_Main and restored on every run); connector walls get the light curtain glass; the Hillman
skylight monitor gets glass on its high (west) face; penthouse walls get louvres.
Roof tops are never raised (copings stop 6 cm above the lidar roof), so the lidar check does not regress.
"""
import json
import math
import random
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SRC = ROOT + "/blender/reference/gates_hillman/src"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.path.insert(0, SRC)
import p4 as _p4  # noqa: E402  (pass-4 overrides shared with massing.py)

spec = _p4.load_spec()
P4 = spec["p4"]
SOFFIT = P4["tip"]["soffit"]
_ref = json.load(open(ROOT + "/blender/reference/gates_hillman/ref.json"))
DEM = _ref["dem"]
del _ref

# ------------------------------------------------------------------ levels (NOTES section 3; L5 = Pausch bridge 15.0)
LEVELS = [-1.3, 2.8, 6.9, 11.0, 15.0, 19.1, 23.2, 27.2, 31.3]
# Window density: Street View (Pausch bridge pano looking NW at the Gates SE wings; Hillman north walk looking S, both
# Jun 2019) shows about one window per 3.2 m of wall per floor, roughly 2.5x the published "310 windows" figure. Imagery wins:
# the spacing is fixed at WIN_SPACING; the published figure probably counts surround types or one elevation set.
WIN_SPACING = 2.9                # nominal; jitter + the 0.7 m minimum gap thin it to about 3.2 m effective
SEED = 2009

# ------------------------------------------------------------------ materials (names shared with other heroes)
def mat(name, rgb, rough, metal=0.0, cull=True, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*rgb, alpha)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


MAT = {
    "zinc": mat("MAT_ZincDark", (0.17, 0.175, 0.18), 0.55, 0.6),            # black diamond zinc shingles (mid charcoal in sun)
    "silver": mat("MAT_ZincSilver", (0.62, 0.63, 0.63), 0.4, 0.8),          # 310 silver zinc window surrounds
    "glass": mat("MAT_Glass", (0.10, 0.14, 0.18), 0.06, 0.25, cull=False),  # punched windows: dark (shared values)
    "cglass": mat("MAT_GlassCurtain", (0.34, 0.44, 0.48), 0.05, 0.3, cull=False),  # courtyard / connector curtain wall
    "spandrel": mat("MAT_SpandrelGlass", (0.20, 0.25, 0.27), 0.2, 0.1),     # opaque floor-edge bands in curtain walls
    "mullion": mat("MAT_MullionSilver", (0.56, 0.58, 0.60), 0.35, 0.7),
    "panel": mat("MAT_MetalPanel", (0.70, 0.71, 0.71), 0.45, 0.5),          # copings, penthouse panels
    "louvre": mat("MAT_Louvre", (0.16, 0.17, 0.18), 0.5, 0.3),
    "void": mat("MAT_Void", (0.035, 0.035, 0.04), 0.9),
    "green": mat("MAT_GreenRoof", (0.24, 0.34, 0.15), 0.95),
    "membrane": mat("MAT_RoofMembrane", (0.80, 0.79, 0.76), 0.85),
    "skylight": mat("MAT_GlassSkylight", (0.40, 0.50, 0.55), 0.05, 0.2, cull=False),
    "paver": mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.8),
}

# ------------------------------------------------------------------ collections
PARENT = bpy.data.collections["GATES_HILLMAN"]
COLL_NAMES = ["FACADE_GATES", "FACADE_HILLMAN", "FACADE_COURTYARD", "FACADE_ENTRANCES", "FACADE_SOUTH", "ROOFS",
              "WINDOW_DETAIL", "RAIL_DETAIL"]
C = {}
for s in COLL_NAMES:
    n = "GATES_HILLMAN_" + s
    c = bpy.data.collections.get(n)
    if c is None:
        c = bpy.data.collections.new(n)
        PARENT.children.link(c)
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    C[s] = c
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ helpers
def ground(x, y):
    """Bilinear bare-earth DEM (1 m grid, row-major from (x0, y0))."""
    fx, fy = (x - DEM["x0"]) / DEM["cell"] - 0.5, (y - DEM["y0"]) / DEM["cell"] - 0.5
    i, j = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - i, fy - j
    nx, ny, z = DEM["nx"], DEM["ny"], DEM["z"]

    def g(a, b):
        a, b = min(max(a, 0), nx - 1), min(max(b, 0), ny - 1)
        return z[b * nx + a]
    return (g(i, j) * (1 - tx) * (1 - ty) + g(i + 1, j) * tx * (1 - ty) + g(i, j + 1) * (1 - tx) * ty
            + g(i + 1, j + 1) * tx * ty)


def sarea(r):
    return 0.5 * sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))


def pip(p, poly):
    x, y = p
    ins = False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


TIERS = {}
for t in spec["tiers"]:
    rings = [list(map(tuple, r)) for r in t["rings"]]
    if sarea(rings[0]) < 0:
        rings[0].reverse()
    for h in rings[1:]:
        if sarea(h) > 0:
            h.reverse()
    TIERS[t["name"]] = dict(rings=rings, top=t.get("top_max", t["top"]), bottom=t["bottom"], mat=t["mat"],
                            plane=t.get("plane"))


def inside_tier(p, name):
    t = TIERS[name]
    return pip(p, t["rings"][0]) and not any(pip(p, h) for h in t["rings"][1:])


def cover_top(p, skip=None):
    """Top of the tallest OTHER volume whose footprint contains p (-inf if none): walls below it are hidden."""
    best = -1e9
    for n, t in TIERS.items():
        if n != skip and inside_tier(p, n):
            best = max(best, t["top"])
    return best


def walls():
    """(tier, ring index, a, b, L, d, n) for every wall; n points out of the solid (CCW outer / CW holes)."""
    out = []
    for name, t in TIERS.items():
        for ri, r in enumerate(t["rings"]):
            for i in range(len(r)):
                a, b = Vector(r[i]), Vector(r[(i + 1) % len(r)])
                L = (b - a).length
                if L < 1.2:
                    continue
                d = (b - a) / L
                out.append(dict(tier=name, ring=ri, a=a, b=b, L=L, d=d, n=Vector((d.y, -d.x))))
    return out


def near(p, q, tol=0.35):
    return (Vector(p) - Vector(q)).length < tol


def wall_is(w, p, q):
    return (near(w["a"], p) and near(w["b"], q)) or (near(w["a"], q) and near(w["b"], p))


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        nx, ny, nz = (abs(c) for c in poly.normal)
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if nz >= nx and nz >= ny:
                uv.data[li].uv = (co.x, co.y)
            elif nx >= ny:
                uv.data[li].uv = (co.y, co.z)
            else:
                uv.data[li].uv = (co.x, co.z)


def clean_slots(me):
    """Drop empty / unused material slots (an empty slot exports as a default glTF material)."""
    used = {p.material_index for p in me.polygons}
    keep = [i for i, m in enumerate(me.materials) if m is not None and i in used]
    if len(keep) == len(me.materials):
        return
    remap = {old: new for new, old in enumerate(keep)}
    idx = [remap.get(p.material_index, 0) for p in me.polygons]
    mats = [me.materials[i] for i in keep]
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    for p, i in zip(me.polygons, idx):
        p.material_index = i


def tip_ring():
    return [tuple(p) for p in P4["tip"]["ring"]]


TIP = tip_ring()


def in_tip(x, y):
    return pip((x, y), TIP)


class MB:
    """bmesh builder with a material palette; quads / boxes in world space."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def mi(self, key):
        m = MAT[key]
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def face(self, pts, key):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.mi(key)
        return f

    def box(self, c0, u, v, w, key, faces="all"):
        """Box from corner c0 spanned by edge vectors u, v, w (right-handed u x v = w direction)."""
        P = [c0, c0 + u, c0 + u + v, c0 + v]
        Q = [p + w for p in P]
        fs = {"bottom": (P[3], P[2], P[1], P[0]), "top": (Q[0], Q[1], Q[2], Q[3]),
              "s0": (P[0], P[1], Q[1], Q[0]), "s1": (P[1], P[2], Q[2], Q[1]),
              "s2": (P[2], P[3], Q[3], Q[2]), "s3": (P[3], P[0], Q[0], Q[3])}
        for k, f in fs.items():
            if faces == "all" or k in faces:
                self.face(f, key)

    def build(self, name, coll, collide=True):
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        box_uv(me)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        return ob


def wall_box(mb, w, u0, u1, z0, z1, o0, o1, key, faces="all"):
    """Axis-aligned-to-wall box: u along the wall, o outward offset, z world."""
    a, d, n = w["a"], w["d"], w["n"]
    # built from the u1 end backwards so (u x v) points up: s0 = back (wall side), s2 = front, s1 = u0 end, s3 = u1 end
    c0 = Vector((*(a + d * u1 + n * o0), z0))
    names = {"back": "s0", "front": "s2", "end0": "s1", "end1": "s3", "top": "top", "bottom": "bottom"}
    fs = "all" if faces == "all" else tuple(names[f] for f in faces)
    mb.box(c0, Vector((*(-d * (u1 - u0)), 0)), Vector((*(n * (o1 - o0)), 0)), Vector((0, 0, z1 - z0)), key, fs)


def wall_quad(mb, w, u0, u1, z0, z1, o, key):
    a, d, n = w["a"], w["d"], w["n"]
    p0, p1 = a + d * u0 + n * o, a + d * u1 + n * o
    mb.face([(*p0, z0), (*p1, z0), (*p1, z1), (*p0, z1)], key)


def pt(w, u, o=0.0):
    return w["a"] + w["d"] * u + w["n"] * o


# ------------------------------------------------------------------ massing edits
def restore(name):
    ob = bpy.data.objects[name]
    key = "FAC_orig_" + name
    orig = bpy.data.meshes.get(key)
    if orig is None:
        orig = ob.data.copy()
        orig.name = key
        orig.use_fake_user = True
    old = ob.data
    ob.data = orig.copy()
    ob.data.name = name
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


# West cantilever (Architectural Record / Architect: the upper floor plate is larger and cantilevers over the ravine;
# deep shadow under the upper block from the W and SW in Google 3D). Lower two floors (L2, L3) recessed 3.0 m under
# a soffit at 10.6 (L4 slab underside) along the two west faces.
CANT_PTS = [(57.8, -144.3), (52.8, -163.3), (44.9, -184.0)]
CANT_DEPTH, CANT_SOFFIT = 3.0, 10.6


def offset_line(pts, off):
    """Miter offset of an open polyline to its right (off > 0 = right, i.e. outward for the CCW Gates ring)."""
    P = [Vector(p) for p in pts]
    out = []
    for i, p in enumerate(P):
        ns = []
        if i > 0:
            d = (P[i] - P[i - 1]).normalized()
            ns.append(Vector((d.y, -d.x)))
        if i < len(P) - 1:
            d = (P[i + 1] - P[i]).normalized()
            ns.append(Vector((d.y, -d.x)))
        m = sum(ns, Vector((0, 0)))
        m = m / m.length
        k = off / max(m.dot(ns[0]), 0.3)
        out.append(p + m * k)
    return out


def cut(ob, ring, z0c, z1c):
    """EXACT boolean difference of a vertical prism (ring, z0c..z1c) from ob."""
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0c)) for x, y in ring]
    top = [bm.verts.new((x, y, z1c)) for x, y in ring]
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cme = bpy.data.meshes.new("FAC_cutter")
    bm.to_mesh(cme)
    bm.free()
    cutter = bpy.data.objects.new("FAC_cutter", cme)
    bpy.context.scene.collection.objects.link(cutter)
    mod = ob.modifiers.new("cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    dg = bpy.context.evaluated_depsgraph_get()
    newme = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.remove(mod)
    old = ob.data
    ob.data = newme
    newme.name = ob.name
    bpy.data.meshes.remove(old)
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.data.meshes.remove(cme)


def grow_ring(r, d):
    """Outward miter offset of a closed ring (any orientation)."""
    P_ = [Vector(p) for p in r]
    if sarea(r) < 0:
        P_ = P_[::-1]
    out = []
    n = len(P_)
    for i in range(n):
        a_, b_, c_ = P_[i - 1], P_[i], P_[(i + 1) % n]
        d1, d2 = (b_ - a_).normalized(), (c_ - b_).normalized()
        n1, n2 = Vector((d1.y, -d1.x)), Vector((d2.y, -d2.x))
        m = (n1 + n2).normalized()
        out.append(tuple(b_ + m * (d / max(m.dot(n1), 0.35))))
    return out


gm = restore("M_Gates_Main")
outer = offset_line(CANT_PTS, 2.0)
inner = offset_line(CANT_PTS, -CANT_DEPTH)
cut(gm, [tuple(p) for p in outer] + [tuple(p) for p in reversed(inner)], -12.0, CANT_SOFFIT)   # west undercroft
# South tip (review defect 1; Street View (70,-232) Sep 2023): the zinc tower cantilevers over a deep light soffit at
# L4 (SOFFIT); below it a recessed light concrete garage base (FACADE_SOUTH) and slender columns on the free edge.
TIP_CUT = grow_ring(TIP, 0.5)
cut(gm, TIP_CUT, -12.0, SOFFIT)
gs = restore("M_Gates_SWWing")
cut(gs, TIP_CUT, -12.0, SOFFIT)
for ob_ in (gm, gs):
    me_ = ob_.data
    if MAT["panel"] not in list(me_.materials):
        me_.materials.append(MAT["panel"])
    kp = list(me_.materials).index(MAT["panel"])
    for p in me_.polygons:                       # boolean faces: zinc walls; soffits under the cantilevers light panel
        p.material_index = 0
        if p.normal.z > 0.9 and p.center.z > 25.0:
            p.material_index = 1
        elif p.normal.z < -0.9 and p.center.z > 0.0:
            p.material_index = kp
    clean_slots(me_)

# connector glass: light curtain glass (multistorey glass-enclosed lobby/bridge)
for n in ("M_Connector", "M_Connector_EastLow"):
    me = bpy.data.objects[n].data
    me.materials[0] = MAT["cglass"]

# Hillman skylight monitor: glazed high (west) face; Gates penthouses: louvred walls (rooftop mechanical)
for ob in bpy.data.collections["GATES_HILLMAN_MASSING"].objects:
    me = ob.data
    if ob.name == "M_Hillman_Roof_L0_01" or ob.name.startswith("M_Gates_Roof_L2"):
        key = "skylight" if ob.name.startswith("M_Hillman") else "louvre"
        if MAT[key].name not in me.materials:
            me.materials.append(MAT[key])
        k = list(me.materials).index(MAT[key])
        for p in me.polygons:
            if abs(p.normal.z) < 0.2:
                if key == "skylight":
                    p.material_index = k if p.normal.x < -0.6 else 0
                else:
                    p.material_index = k
for ob in bpy.data.collections["GATES_HILLMAN_MASSING"].objects:
    clean_slots(ob.data)
    box_uv(ob.data)

# ------------------------------------------------------------------ classification of walls
W = walls()
CURTAIN = [  # (p, q, top): courtyard faces between the two volumes are conventional curtain wall (published)
    # Gates north wall (91.1,-148.4)->(67.6,-142.1) is zinc with punched windows (2018 corridor pano, review defect 2);
    # only its lobby bay near ENT_Gates_Courtyard is glazed (LOBBY below)
    ((93.9, -149.3), (91.1, -148.4), 27.2),
    ((64.2, -124.6), (83.5, -132.0), None),      # Hillman south, courtyard
    ((83.5, -132.0), (85.5, -132.7), None),
    ((85.5, -132.7), (95.8, -136.6), None),
    ((95.8, -136.6), (101.4, -138.8), None),     # Hillman face at the connector
    ((79.0, -184.3), (85.6, -174.9), None),      # Gates east notch: full-height glazed slot between the two SE wings
    ((78.2, -189.1), (79.0, -184.3), None),      #   (Pausch bridge pano), above the terrace block
]
# East terrace block: a continuous glass storey under the green roof at the Pausch-bridge level (L5 15.0 -> roof);
# zinc with punched windows below the bridge level (Pausch bridge pano).
RIBBON = [((80.0, -191.5), (83.0, -191.5)), ((83.0, -191.5), (86.0, -192.5)), ((86.0, -192.5), (95.0, -192.5)),
          ((95.0, -192.5), (96.5, -188.5)), ((96.5, -188.5), (96.5, -185.5)), ((96.5, -185.5), (98.0, -183.0)),
          ((98.0, -183.0), (98.0, -178.0)), ((79.9, -189.5), (79.0, -191.1))]
RIBBON_Z = 15.0
for w in W:
    t = TIERS[w["tier"]]
    w["kind"], w["ctop"] = "zinc", None
    if w["ring"] > 0:                                    # lightwell hole: hidden behind the collar lip (LIGHTWELL)
        w["kind"] = "hidden"
    elif t["mat"] == "MAT_Concrete":                     # SW podium: plain concrete
        w["kind"] = "plain"
    elif w["tier"].startswith("M_Connector") or t["mat"] == "MAT_GlassCurtain":
        w["kind"], w["ctop"] = "connector", t["top"] - 0.6
    for p, q, top in CURTAIN:
        if wall_is(w, p, q):
            w["kind"], w["ctop"] = "curtain", (top if top else t["top"] - 0.9)
    if any(wall_is(w, p, q) for p, q in RIBBON):
        w["ribbon"], w["zmax_win"] = True, RIBBON_Z - 0.4
    w["cant"] = w["tier"] == "M_Gates_Main" and any(
        wall_is(w, CANT_PTS[i], CANT_PTS[i + 1]) for i in range(len(CANT_PTS) - 1))

# keep-outs for punched windows: (x, y, radius, z0, z1)
KEEP = [
    (46.5, -185.5, 3.8, 11.5, 18.0),    # Gates <-> Newell-Simon covered bridge stub (OSM way/1569849805), deck ~14
    (79.8, -195.4, 3.6, 13.5, 19.5),    # Pausch bridge landing, L5 15.0 (bridge pipeline owns the deck)
    (71.9, -143.1, 4.6, -5.0, 11.2),    # Gates courtyard lobby bay (glazed, LOBBY)
]


def kept_out(x, y, z0, z1):
    for kx, ky, r, a, b in KEEP:
        if math.hypot(x - kx, y - ky) < r and z1 > a and z0 < b:
            return True
    return False


# ------------------------------------------------------------------ entrances (sill = sampled real grade)
ENT = []


def storefront(name, w, u, width, sill, height, canopy=1.6, kind="glass"):
    """Recessed-reading entrance: silver frame tube, glass doors with door mullions, canopy slab."""
    mb = MB()
    u0, u1, z0, z1 = u - width / 2, u + width / 2, sill, sill + height
    if kind == "glass":
        wall_quad(mb, w, u0, u1, z0, z1, 0.07, "cglass")
        nd = max(2, round(width / 1.0))
        for k in range(1, nd):
            uu = u0 + width * k / nd
            wall_box(mb, w, uu - 0.04, uu + 0.04, z0, z1, 0.07, 0.16, "mullion", ("front", "end0", "end1"))
        wall_box(mb, w, u0, u1, z0 + 2.4 - 0.04, z0 + 2.4 + 0.04, 0.07, 0.16, "mullion", ("top", "bottom", "front"))
    elif kind == "rollup":                                   # light ribbed roll-up garage door
        wall_quad(mb, w, u0, u1, z0, z1, 0.06, "panel")
        zz = z0 + 0.35
        while zz < z1 - 0.2:
            wall_box(mb, w, u0, u1, zz, zz + 0.05, 0.06, 0.09, "mullion", ("top", "bottom", "front"))
            zz += 0.45
    else:
        wall_quad(mb, w, u0, u1, z0, z1, 0.07, "void")
    t, dep = 0.25, 0.45
    for (a0, a1, b0, b1) in ((u0 - t, u0, z0, z1 + t), (u1, u1 + t, z0, z1 + t), (u0, u1, z1, z1 + t)):
        wall_box(mb, w, a0, a1, b0, b1, 0.005, dep, "silver", ("top", "bottom", "front", "end0", "end1"))
    if canopy:
        wall_box(mb, w, u0 - 0.6, u1 + 0.6, z1 + t, z1 + t + 0.22, 0.005, canopy, "silver")
    ob = mb.build(name, C["FACADE_ENTRANCES"])
    c = pt(w, u, 0.0)
    KEEP.append((c.x, c.y, width / 2 + 1.2, sill - 0.5, sill + height + 1.0))
    ENT.append((name, round(c.x, 1), round(c.y, 1), round(sill, 2)))
    return ob


def find_wall(p, q):
    for w in W:
        if wall_is(w, p, q):
            return w
    raise KeyError((p, q))


def u_of(w, x, y):
    return (Vector((x, y)) - w["a"]).dot(w["d"])


# 1. Pausch bridge landing at L5 (SE face); the deck is the bridge pipeline's, the doors are ours
w = find_wall((91.2, -203.9), (77.4, -194.2))
storefront("ENT_PauschBridge_L5", w, u_of(w, 79.9, -195.6), 4.4, 14.6, 3.3, canopy=0)   # lidar deck 14.5-14.7
# 2. garage (CMU Gates Parking Garage) at the south tip: the light concrete base on the drive (Street View (70,-232),
#    Sep 2023): roll-up doors in the podium's south face, the garage mouth in the recessed base under the cantilever
pw = max((w for w in walls() if w["tier"] == "M_Gates_Podium"), key=lambda w: -w["n"].y * min(w["L"], 16))
gpod = [ground(*pt(pw, u, 1.5)) for u in (pw["L"] * 0.3, pw["L"] * 0.5, pw["L"] * 0.7)]
for k, f in enumerate((0.3, 0.5, 0.7)):
    storefront(f"ENT_GarageDoor_{k + 1}", pw, pw["L"] * f, 3.4, gpod[k], 3.2, canopy=0, kind="rollup")
BASE_W = []
for r in P4["tip"]["base"]:
    rr = [tuple(p) for p in r]
    if sarea(rr) < 0:
        rr.reverse()
    for i in range(len(rr)):
        a, b = Vector(rr[i]), Vector(rr[(i + 1) % len(rr)])
        L = (b - a).length
        if L < 1.0:
            continue
        d = (b - a) / L
        BASE_W.append(dict(tier="BASE", a=a, b=b, L=L, d=d, n=Vector((d.y, -d.x))))
bw = max(BASE_W, key=lambda w: -w["n"].y * min(w["L"], 12))
ug = min((u for u in [bw["L"] * f / 10 for f in range(3, 8)]), key=lambda u: ground(*pt(bw, u, 2.0)))
storefront("ENT_Garage", bw, ug, 6.6, ground(*pt(bw, ug, 2.0)), 2.9, canopy=0, kind="void")
# 3. Gates courtyard door (north face, low end of the courtyard), at grade
w = find_wall((91.1, -148.4), (67.6, -142.1))
u = u_of(w, 71.5, -143.2)
storefront("ENT_Gates_Courtyard", w, u, 4.0, ground(*pt(w, u, 2.0)), 3.0, canopy=1.4)
# 4. Hillman north door
# (Street View from the north walk: glazed doors at grade west of the facade centre)
w = find_wall((113.1, -108.0), (64.6, -107.0))
u = u_of(w, 79.0, -107.3)
storefront("ENT_Hillman_North", w, u, 4.0, ground(*pt(w, u, 2.0)), 3.0, canopy=1.2)

# ------------------------------------------------------------------ punched windows (linked window units)
rng = random.Random(SEED)
WSIZES = [(1.5, 2.2), (1.8, 2.2), (2.1, 2.2), (1.5, 2.5), (1.8, 2.5), (2.4, 2.5)]   # tall, near storey-high (imagery)
NVAR = 4
UNITS = {}


def window_unit(wi, hi, k):
    """Window in local frame: x along the wall, +y outward, z up, origin = window centre on the wall face.
    Silver zinc surround = a tube from the wall to a skewed, tilted rim (each window's depth and angle differ)."""
    key = (wi, hi, k)
    if key in UNITS:
        return UNITS[key]
    r = random.Random(1000 + wi * 100 + hi * 10 + k)
    w, h = wi, hi
    t = 0.16
    d = r.uniform(0.30, 0.75)
    ax, az = r.uniform(-0.18, 0.18), r.uniform(-0.15, 0.15)   # rim tilt (depth gradient across the window)
    su, sz = r.uniform(-0.15, 0.15), r.uniform(-0.12, 0.08)     # rim shift (angled surround)
    fl = r.uniform(0.0, 0.18)                                   # flare
    mb = MB()

    def rect(hw, hh, y_fn, shift=(0, 0)):
        return [Vector((x + shift[0], y_fn(x, z), z + shift[1])) for x, z in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]

    depth = lambda x, z: max(0.12, d + ax * x + az * z)
    i0 = rect(w / 2, h / 2, lambda x, z: 0.0)
    o0 = rect(w / 2 + t, h / 2 + t, lambda x, z: 0.0)
    i1 = rect(w / 2 + fl, h / 2 + fl, depth, (su, sz))
    o1 = rect(w / 2 + fl + t, h / 2 + fl + t, depth, (su, sz))
    for i in range(4):
        j = (i + 1) % 4
        mb.face((i0[j], i1[j], i1[i], i0[i]), "silver")       # inner reveal (faces into the opening)
        mb.face((o0[i], o1[i], o1[j], o0[j]), "silver")       # outer side
        mb.face((i1[j], o1[j], o1[i], i1[i]), "silver")       # rim (faces out)
    g = 0.02
    mb.face([Vector((-w / 2, g, -h / 2)), Vector((-w / 2, g, h / 2)), Vector((w / 2, g, h / 2)), Vector((w / 2, g, -h / 2))], "glass")
    if w >= 1.8:                                              # one vertical mullion in the wider sizes
        c0 = Vector((-0.03, g, -h / 2))
        mb.box(c0, Vector((0.06, 0, 0)), Vector((0, 0.08, 0)), Vector((0, 0, h)), "silver", ("s1", "s2", "s3"))
    bm = mb.bm
    me = bpy.data.meshes.new(f"WIN_{w:.1f}x{h:.1f}_{k}")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mb.mats:
        me.materials.append(m)
    box_uv(me)
    UNITS[key] = me
    return me


# candidate runs (wall, level): usable length on exposed zinc walls
runs = []
for w in W:
    if w["kind"] != "zinc" or w["L"] < 3.0:
        continue
    t = TIERS[w["tier"]]
    for lv in LEVELS[1:]:                                       # L1 is garage only
        if lv + 0.8 + 2.1 > t["top"] - 0.8:
            continue
        if w["cant"] and lv < CANT_SOFFIT:
            continue
        runs.append((w, lv))
total = sum(w["L"] for w, _ in runs)


def place(S, commit=False):
    """Regular per-floor pitch S, centred on each wall, half-bay offset on alternate floors (Google W/S obliques);
    the window size and the surround variant (depth, tilt) vary per window (seeded)."""
    r = random.Random(SEED)
    n = 0
    for w, lv in runs:
        t = TIERS[w["tier"]]
        odd = LEVELS.index(lv) % 2
        nw = int((w["L"] - 1.0) / S)
        if nw < 1:
            continue
        u_first = (w["L"] - (nw - 1) * S) / 2 + (S / 2 if odd else 0.0)
        last_end = -1e9
        for kk in range(nw):
            uu = u_first + kk * S
            wi, hi = WSIZES[r.randrange(len(WSIZES))]
            k = r.randrange(NVAR)
            if uu - wi / 2 - 0.5 < 0 or uu + wi / 2 + 0.5 > w["L"] or uu - wi / 2 < last_end + 0.7:
                continue
            sill = lv + 0.7
            if sill + hi > w.get("zmax_win", 1e9):
                continue
            zc = sill + hi / 2
            if sill + hi > t["top"] - 0.8:
                continue
            c = pt(w, uu, 0.6)
            ok = True
            for du in (-wi / 2, 0.0, wi / 2):
                cc, cf, ci = pt(w, uu + du, 0.6), pt(w, uu + du, 2.0), pt(w, uu + du, -0.6)
                if (sill < max(ground(cc.x, cc.y), ground(cf.x, cf.y)) + 0.5 or sill < cover_top(cc, w["tier"]) + 0.3
                        or (in_tip(ci.x, ci.y) and sill < SOFFIT + 0.4)):
                    ok = False
            if not ok or kept_out(c.x, c.y, sill, sill + hi):
                continue
            n += 1
            last_end = uu + wi / 2
            if commit:
                me = window_unit(wi, hi, k)
                ob = bpy.data.objects.new(f"W_{w['tier'][2:]}_{n:03d}", me)
                p = pt(w, uu, 0.005)
                ob.location = (p.x, p.y, zc)
                ob.rotation_euler = (0, 0, math.atan2(-w["n"].x, w["n"].y))
                ob["cm_collide"] = 0
                coll = C["FACADE_HILLMAN"] if "Hillman" in w["tier"] else C["FACADE_GATES"]
                coll.objects.link(ob)
    return n


S = WIN_SPACING
n_win = place(S, commit=True)
print(f"windows: {n_win} (spacing {S:.2f} m over {total:.0f} m of zinc wall-floors)")

# ------------------------------------------------------------------ curtain walls
BAY = 1.5


def curtain(mb, mbd, w, ctop, zb_fn, off=0.04, levels=LEVELS, skin="cglass"):
    """Light glass skin + spandrel bands at each floor edge + mullion/transom grid, split into bays."""
    nb = max(1, round(w["L"] / BAY))
    bw = w["L"] / nb
    for k in range(nb):
        u0, u1 = k * bw, (k + 1) * bw
        zb = zb_fn(u0 + bw / 2)
        if zb >= ctop - 0.5:
            continue
        wall_quad(mb, w, u0, u1, zb, ctop, off, skin)
        for lv in levels:
            if zb + 0.3 < lv - 0.5 and lv + 0.5 < ctop:
                wall_quad(mb, w, u0, u1, lv - 0.45, lv + 0.45, off + 0.015, "spandrel")
                wall_box(mbd, w, u0, u1, lv + 0.45, lv + 0.52, off, off + 0.14, "mullion", ("top", "bottom", "front"))
        # vertical mullion at the bay start (and the last end)
        for uu in ([u0] + ([u1] if k == nb - 1 else [])):
            wall_box(mbd, w, uu - 0.035, uu + 0.035, zb, ctop, off, off + 0.16, "mullion", ("front", "end0", "end1"))
    # head + sill
    wall_box(mbd, w, 0, w["L"], ctop - 0.08, ctop, off, off + 0.18, "mullion", ("top", "bottom", "front"))


mb_c, mb_cd = MB(), MB()
for w in W:
    if w["kind"] not in ("curtain", "connector"):
        continue

    def zb_fn(u, w=w):
        p = pt(w, u, 0.6)
        return max(ground(p.x, p.y) - 0.3, cover_top(p, w["tier"]), TIERS[w["tier"]]["bottom"])
    curtain(mb_c, mb_cd, w, w["ctop"], zb_fn)

for w in W:
    if not w.get("ribbon"):
        continue

    def zb_r(u, w=w):
        return RIBBON_Z
    curtain(mb_c, mb_cd, w, TIERS[w["tier"]]["top"] - 0.5, zb_r, levels=[RIBBON_Z])

# Hillman: light concrete plinth along the foot of the zinc walls (Hillman north Street View)
for w in W:
    if w["tier"] != "M_Hillman_Main" or w["kind"] != "zinc":
        continue
    nb = max(1, round(w["L"] / 3.0))
    for k in range(nb):
        u0, u1 = w["L"] * k / nb, w["L"] * (k + 1) / nb
        p = pt(w, (u0 + u1) / 2, 0.6)
        g = ground(p.x, p.y)
        if g + 0.9 > cover_top(p, w["tier"]):
            wall_box(mb_c, w, u0, u1, g - 0.4, g + 0.9, -0.01, 0.06, "paver", ("front", "top"))

# west undercroft: recessed glazed wall under the cantilever soffit (3.0 m behind the upper face)
inner = offset_line(CANT_PTS, -CANT_DEPTH)
for i in range(len(inner) - 1):
    a, b = inner[i], inner[i + 1]
    L = (b - a).length
    d = (b - a) / L
    wv = dict(tier="M_Gates_Main", a=a, b=b, L=L, d=d, n=Vector((d.y, -d.x)))

    def zb_u(u, wv=wv):
        p = pt(wv, u, 3.5)
        return ground(p.x, p.y) - 0.3
    curtain(mb_c, mb_cd, wv, CANT_SOFFIT - 0.05, zb_u, levels=[l for l in LEVELS if l < CANT_SOFFIT])
# Gates courtyard lobby bay: glazed from grade to the L4 line around ENT_Gates_Courtyard (x 68-76); zinc above
wn = find_wall((91.1, -148.4), (67.6, -142.1))
ua, ub = sorted((u_of(wn, 67.9, -142.2), u_of(wn, 76.0, -144.4)))
lobby = dict(tier="M_Gates_Main", a=pt(wn, ua), b=pt(wn, ub), L=ub - ua, d=wn["d"], n=wn["n"])


def zb_l(u, w=lobby):
    p = pt(w, u, 0.6)
    return max(ground(p.x, p.y) - 0.3, cover_top(p, "M_Gates_Main"))


curtain(mb_c, mb_cd, lobby, LEVELS[3] - 0.1, zb_l)

# south tip base under the cantilever: light concrete to the podium deck level, a glazed storey above it to the soffit
PODIUM_TOP = TIERS["M_Gates_Podium"]["top"]
for wv in BASE_W:
    probe = pt(wv, wv["L"] / 2, 0.6)
    if not in_tip(probe.x, probe.y):
        continue                                       # face along the cut line: inside the building

    def zb_b(u, wv=wv):
        p = pt(wv, u, 0.6)
        return max(PODIUM_TOP, ground(p.x, p.y) + 2.8)
    curtain(mb_c, mb_cd, wv, SOFFIT - 0.05, zb_b, levels=[l for l in LEVELS if l < SOFFIT])

# lightwell shaft below the collar lip: glazed on all four sides from the floor to the lip
LW = P4["lightwell"]
LIP = [Vector(p) for p in LW["lip"]]
lc = sum(LIP, Vector((0, 0))) / 4
for i in range(4):
    a, b = LIP[i], LIP[(i + 1) % 4]
    L = (b - a).length
    d = (b - a) / L
    nrm = Vector((d.y, -d.x))
    if nrm.dot(lc - (a + b) / 2) < 0:
        nrm = -nrm                                     # face into the shaft
    sw_ = dict(tier="LW", a=a, b=b, L=L, d=d, n=nrm)
    curtain(mb_c, mb_cd, sw_, LW["lip_z"] - 0.4, lambda u: LW["floor"], off=0.04)
mb_c.build("CW_Glazing", C["FACADE_COURTYARD"])
mb_cd.build("CW_Mullions", C["WINDOW_DETAIL"], collide=False)

# soffit edge fascia along the cantilever (silver band at the L4 slab edge)
mb = MB()
for i in range(len(CANT_PTS) - 1):
    w = find_wall(CANT_PTS[i], CANT_PTS[i + 1])
    wall_box(mb, w, 0, w["L"], CANT_SOFFIT - 0.05, CANT_SOFFIT + 0.45, -0.02, 0.06, "silver", ("front", "bottom"))
mb.build("CANT_SoffitFascia", C["FACADE_GATES"])

# ------------------------------------------------------------------ roofs: copings, green roofs, terrace, fans
mb = MB()
for w in W:
    t = TIERS[w["tier"]]
    top = t["top"]
    m = pt(w, w["L"] / 2, 0.4)
    if w["kind"] == "hidden" or t["plane"] or cover_top(m, w["tier"]) >= top - 0.05:
        continue
    wall_box(mb, w, 0, w["L"], top - 0.35, top + 0.06, -0.30, 0.05, "panel", ("top", "front", "bottom"))
mb.build("ROOF_Copings", C["ROOFS"])


def inset_ring(r, d):
    P = [Vector(p) for p in r]
    n = len(P)
    out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        d1, d2 = (b - a).normalized(), (c - b).normalized()
        n1, n2 = Vector((-d1.y, d1.x)), Vector((-d2.y, d2.x))      # left normals = inward for CCW
        m = (n1 + n2)
        if m.length < 1e-6:
            m = n1
        m.normalize()
        out.append(b + m * (d / max(m.dot(n1), 0.35)))
    return out


def flat_poly(mb, ring, z, key):
    tris = tessellate_polygon([[Vector((p.x, p.y, 0)) for p in ring]])
    vs = [mb.bm.verts.new((p.x, p.y, z)) for p in ring]
    for a, b, c in tris:
        tri = (vs[a], vs[b], vs[c])
        nrm = (tri[1].co - tri[0].co).cross(tri[2].co - tri[0].co)
        if nrm.z < 0:
            tri = tri[::-1]
        try:
            f = mb.bm.faces.new(tri)
            f.material_index = mb.mi(key)
        except ValueError:
            pass


mb = MB()
# green roofs (five published; the two clearly seen in imagery: SW wing over the garage tip, the east L6 terrace)
flat_poly(mb, inset_ring(TIERS["M_Gates_SWWing"]["rings"][0], 0.9), TIERS["M_Gates_SWWing"]["top"] + 0.06, "green")
et = TIERS["M_Gates_EastTerraceBlock"]
flat_poly(mb, inset_ring(et["rings"][0], 1.0), et["top"] + 0.06, "green")
nlt = TIERS["M_Gates_NorthLow"]                        # planted low roof against the Gates north wall (review defect 4)
flat_poly(mb, inset_ring(nlt["rings"][0], 0.5), nlt["top"] + 0.06, "green")
mb.build("ROOF_GreenRoofs", C["ROOFS"], collide=False)

# east terrace guard rail on its open edges (south and east), and on the SW wing roof edge (maintenance)
mbr = MB()
for w in W:
    if w["tier"] not in ("M_Gates_EastTerraceBlock",):
        continue
    t = TIERS[w["tier"]]
    m = pt(w, w["L"] / 2, 0.4)
    if cover_top(m, w["tier"]) >= t["top"]:
        continue
    top = t["top"] + 0.06
    wall_box(mbr, w, 0.1, w["L"] - 0.1, top + 1.0, top + 1.07, -0.25, -0.17, "mullion", ("top", "bottom", "front", "back"))
    wall_box(mbr, w, 0.1, w["L"] - 0.1, top + 0.45, top + 0.49, -0.24, -0.20, "mullion", ("top", "bottom", "front", "back"))
    npost = max(1, round(w["L"] / 1.5))
    for k in range(npost + 1):
        uu = 0.15 + (w["L"] - 0.3) * k / npost
        wall_box(mbr, w, uu - 0.025, uu + 0.025, top, top + 1.0, -0.235, -0.185, "mullion", ("front", "back", "end0", "end1"))
mbr.build("RAIL_Terrace", C["RAIL_DETAIL"], collide=False)

# rooftop exhaust fans (linked mesh) on the Gates penthouse roofs, kept within the lidar max (39.98)
fan = bmesh.new()
bmesh.ops.create_cone(fan, cap_ends=True, segments=8, radius1=0.55, radius2=0.45, depth=0.3)
bmesh.ops.translate(fan, verts=fan.verts, vec=(0, 0, 0.15))
fme = bpy.data.meshes.new("MECH_Fan")
fan.to_mesh(fme)
fan.free()
fme.materials.append(MAT["panel"])
box_uv(fme)
FANS = [(72.0, -165.0), (78.0, -160.0), (92.0, -162.0), (98.0, -160.0), (84.0, -153.5)]
for i, (x, y) in enumerate(FANS):
    zr = None
    for ob in bpy.data.collections["GATES_HILLMAN_MASSING"].objects:
        if not ob.name.startswith("M_Gates_Roof_L2"):
            continue
        for p in ob.data.polygons:
            if p.normal.z > 0.9:
                vs = [ob.data.vertices[v].co for v in p.vertices]
                if pip((x, y), [(v.x, v.y) for v in vs]):
                    zr = max(zr or -1e9, p.center.z)
    if zr is None or zr > 39.7:
        continue
    o = bpy.data.objects.new(f"MECH_Fan_{i + 1}", fme)
    o.location = (x, y, zr)
    o["cm_collide"] = 0
    C["ROOFS"].objects.link(o)

# ------------------------------------------------------------------ south tip base + columns (review defect 1)
mb = MB()
for r in P4["tip"]["base"]:
    rr = [tuple(p) for p in r]
    if sarea(rr) < 0:
        rr.reverse()
    zb0 = min(ground(x, y) for x, y in rr) - 1.0
    tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in rr]])
    vb = [mb.bm.verts.new((x, y, zb0)) for x, y in rr]
    vt = [mb.bm.verts.new((x, y, SOFFIT + 0.02)) for x, y in rr]
    for i in range(len(rr)):
        j = (i + 1) % len(rr)
        f = mb.bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
        f.material_index = mb.mi("paver")
    for a_, b_, c_ in tris:
        for vs, up in ((vt, True), (vb, False)):
            tri = [vs[a_], vs[b_], vs[c_]]
            nz = (tri[1].co - tri[0].co).cross(tri[2].co - tri[0].co).z
            if (nz < 0) == up:
                tri.reverse()
            f = mb.bm.faces.new(tri)
            f.material_index = mb.mi("paver")
mb.build("M_Gates_SouthBase", C["FACADE_SOUTH"])
mb = MB()
kcol = mb.mi("paver")
for i, (x, y) in enumerate(P4["tip"]["columns"]):
    bmc = bmesh.new()
    z0 = ground(x, y) - 0.3
    bmesh.ops.create_cone(bmc, cap_ends=True, segments=10, radius1=0.35, radius2=0.35, depth=SOFFIT - z0)
    bmesh.ops.translate(bmc, verts=bmc.verts, vec=(x, y, (SOFFIT + z0) / 2))
    me_t = bpy.data.meshes.new("tmp")
    bmc.to_mesh(me_t)
    bmc.free()
    mb.bm.from_mesh(me_t)
    bpy.data.meshes.remove(me_t)
for f in mb.bm.faces:
    f.material_index = kcol
mb.build("COL_SouthTip", C["FACADE_SOUTH"])


def offset_rect(ring, dd):
    P_ = [Vector(p) for p in ring]
    c = sum(P_, Vector((0, 0))) / len(P_)
    e1 = (P_[1] - P_[0]).normalized()
    e2 = (P_[3] - P_[0]).normalized()
    out = []
    for q in P_:
        s1 = 1 if (q - c).dot(e1) > 0 else -1
        s2 = 1 if (q - c).dot(e2) > 0 else -1
        out.append(q + (e1 * s1 + e2 * s2) * dd)
    return out


# lightwell collar lip (review defect 3): light metal funnel from the 31.0 lip up to the 37.35 collar, closed solid
mb = MB()
zlo = LW["floor"] - 1.0
outer_r = offset_rect(LW["lip"], LW["lip_w"] + 0.35)
rings_ = [(LIP, zlo), (LIP, LW["lip_z"]), (offset_rect(LW["lip"], LW["lip_w"]), LW["collar_z"]),
          (outer_r, LW["collar_z"]), (outer_r, zlo)]
VV = [[mb.bm.verts.new((p.x, p.y, z)) for p in rg] for rg, z in rings_]
keys = ["zinc", "panel", "panel", "zinc", "zinc"]
for ri in range(len(VV)):
    A_, B_ = VV[ri], VV[(ri + 1) % len(VV)]
    for i in range(4):
        j = (i + 1) % 4
        f = mb.bm.faces.new((A_[i], A_[j], B_[j], B_[i]))
        f.material_index = mb.mi(keys[ri])
bmesh.ops.recalc_face_normals(mb.bm, faces=mb.bm.faces)
mb.build("LW_CollarLip", C["ROOFS"])
mb = MB()
for ld in LW["landings"]:
    rr = offset_rect(ld["ring"], -0.03)
    c0 = Vector((*rr[0], ld["top"] - 0.45))
    mb.box(c0, Vector((*(rr[1] - rr[0]), 0)), Vector((*(rr[3] - rr[0]), 0)), Vector((0, 0, 0.45)), "paver")
rr = offset_rect(LW["lip"], -0.03)
mb.box(Vector((*rr[0], LW["floor"] - 0.3)), Vector((*(rr[1] - rr[0]), 0)), Vector((*(rr[3] - rr[0]), 0)),
       Vector((0, 0, 0.3)), "paver")
bmesh.ops.recalc_face_normals(mb.bm, faces=mb.bm.faces)
mb.build("LW_Landings", C["ROOFS"])

# ------------------------------------------------------------------ merge the window instances (draw calls, review low 12)
for cn, nm in (("FACADE_GATES", "W_Gates_Windows"), ("FACADE_HILLMAN", "W_Hillman_Windows")):
    obs = [o for o in C[cn].objects if o.name.startswith("W_")]
    if not obs:
        continue
    bmw = bmesh.new()
    mats = [MAT["silver"], MAT["glass"]]
    for o in obs:
        tmp = o.data.copy()
        tmp.transform(o.matrix_basis)
        remap = [mats.index(m) for m in tmp.materials]
        n0 = len(bmw.faces)
        bmw.from_mesh(tmp)
        bmw.faces.ensure_lookup_table()
        for f in bmw.faces[n0:]:
            f.material_index = remap[f.material_index]
        bpy.data.meshes.remove(tmp)
        bpy.data.objects.remove(o, do_unlink=True)
    me = bpy.data.meshes.new(nm)
    bmw.normal_update()
    bmw.to_mesh(me)
    bmw.free()
    for m in mats:
        me.materials.append(m)
    box_uv(me)
    ob = bpy.data.objects.new(nm, me)
    ob["cm_collide"] = 0
    ob["window_count"] = len(obs)
    C[cn].objects.link(ob)
for me in list(bpy.data.meshes):
    if me.users == 0 and not me.use_fake_user:
        bpy.data.meshes.remove(me)
for c in C.values():
    for o in c.objects:
        if o.type == "MESH":
            clean_slots(o.data)

# ------------------------------------------------------------------ report + save
tris = 0
for c in C.values():
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"FACADES: {sum(len(c.objects) for c in C.values())} objects, {tris} tris; entrances {ENT}")
bpy.ops.wm.save_mainfile()

if "--verify" in argv:
    g = {"REF_JSON": ROOT + "/blender/reference/gates_hillman/ref.json", "MODEL_COLLECTION": "GATES_HILLMAN",
         "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    print("VERIFY", json.dumps(g["result"]))
    json.dump(g["result"], open(SRC + "/verify_facades.json", "w"), indent=1)
