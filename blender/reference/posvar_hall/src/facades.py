"""Wesley W. Posvar Hall (University of Pittsburgh), PASS 2: facades, roofs, entrances.  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/posvar_hall.blend \
        --python blender/reference/posvar_hall/src/facades.py

1. re-execs massing.py in-process (no save), so the massing is always fresh;
2. STEPPED BAYS (Street View Nov 2024 Schenley Dr / NE corner / S Bouquet St, Oct 2024 Roberto Clemente Dr): the
   upper two storeys are cantilevered concrete "boxes" on the lidar outline (15.4 .. 24.77); storey 3 steps back
   1.2 m and storey 2 2.4 m (inverted ziggurat), each step with a coffered soffit; the ground storey sits 2.4 m back
   (pilotis).  Wide blank pilasters on the lidar pier grid and blank corner towers run from grade to the boxes, so
   the recess reads bay by bay.  M_Main / M_Ground are rebuilt as M_Main_Box / _S3 / _S2 / M_Ground_* + M_Fill
   (all in POSVAR_HALL_MASSING, so the shadow proxy and the collider follow the steps).  The SW cooling block's
   south face steps the same way for storeys 2-3 (face SW_S) and is blank from 15.4 up; its Bouquet St corner is a
   two-storey open loggia (u -868 .. -862, v -163.3 .. -151.3) with a corner pier; its west face is blank to grade.
3. ribbon windows: one continuous ribbon per storey in every bay (dark glass, dark mullions every 1.5 m, concrete
   sill ledge), one on the top tier; ground-storey storefront glazing on the N / W / wing-E / S / SW_S faces; a low
   concrete block in the first N bay; a two-storey glazed lobby in the NW inner corner (M_Notch);
4. south (Roberto Clemente Dr): no podium (review): the recessed ground storey faces a terrace whose louvred
   street-edge parapet (v ~ -171) belongs to the landscape;
5. entrances: Schenley Dr portico (4 columns, glazed recess 6 m deep, 2 pairs of doors on the Galleria axis), the
   three north pavilions on the Hillman plaza (glazed fronts, a pair of doors each), S Bouquet St (recessed doors in
   the bay north of the glazed stair, v -118.35), and the through-passage under the west wing from
   Bouquet St to the plaza (Sep 2019 photospheres) with glazed doors on its south side;
6. roof: window-washing davit arms on the parapets; box UVs (1 unit = 1 m); report; save.

Plan frame (massing.py): TH = 18.6 deg, u ENE along Forbes Ave, v NNW.  Face-local frame: s along the face, w outward
(w = 0 on the lidar outline), z up.  Materials (6): MAT_Concrete, MAT_RoofMembrane, MAT_GlassAtrium, MAT_MetalGrey
(massing), MAT_GlassDark, MAT_MullionDark.  Imagery is reference only (nothing saved or traced).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "posvar_hall", "POSVAR_HALL"
SRC = ROOT / f"blender/reference/{SLUG}/src"

_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
W, dem_at, gz = NS["W"], NS["dem_at"], NS["gz"]
prism, add_prism, finish, offset_in, rect = NS["prism"], NS["add_prism"], NS["finish"], NS["offset_in"], NS["rect"]
BASE, Z0, Z_G, Z_LOW, Z_UP = NS["BASE"], NS["Z0"], NS["Z_G"], NS["Z_LOW"], NS["Z_UP"]
PAVS, PAV_V, PAV_TOP = NS["PAVS"], NS["PAV_V"], NS["PAV_TOP"]
MASS = bpy.data.collections[TOP + "_MASSING"]

# ------------------------------------------------------------------------------------------------ numbers (facades)
Z_S3 = 11.20          # storey 3 floor line (EST: storeys 2-5 between 7.0 and 24.77, the boxes hold the top two)
Z_BOX = 15.40         # underside of the cantilevered boxes (EST, Street View: soffit at about 3/5 of the height)
D3, D2 = 1.2, 2.4     # step-back of storey 3 and storey 2 / ground storey behind the box face (EST)
PIER_HW = 1.8         # half width of the blank pilasters on the pier grid (EST, ~1/5 of an 18.3 m bay)
ROWS = [              # (face depth w, sill, head): ribbon windows per storey
    (-D2, 8.30, 9.70),
    (-D3, 12.50, 13.90),
    (0.0, 17.00, 18.45),
    (0.0, 21.55, 23.00),
]
TOP_ROW = (26.50, 28.00)       # top-tier ribbon
MUL = 1.5                      # mullion pitch

MATS = {
    "MAT_GlassDark": ((0.09, 0.11, 0.13), 0.06, 0.3),     # shared name: ribbon windows read dark (Street View)
    "MAT_MullionDark": ((0.10, 0.10, 0.10), 0.45, 0.6),   # shared name: dark anodised frames, louvres, davits
}
for n, (rgb, rough, metal) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.use_backface_culling = True
CONC, GLASS, DARK = "MAT_Concrete", "MAT_GlassDark", "MAT_MullionDark"
for k_ in (1, 2, 3):                                  # pavilion roofs read dark in the Google top view (review)
    o_ = bpy.data.objects.get(f"M_Pav_{k_}")
    if o_ is not None and len(o_.data.materials) > 1:
        o_.data.materials[1] = bpy.data.materials[DARK]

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

    def box(s, a0, a1, b0, b1, z0, z1, m, sides="FBTDLR", m_top=None):
        """Box in the local frame; F = +b face, B = -b, T = top, D = bottom, L = -a, R = +a."""
        if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face([(a0, b1, z0), (a1, b1, z0), (a1, b1, z1), (a0, b1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(a0, b0, z0), (a1, b0, z0), (a1, b0, z1), (a0, b0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(a0, b0, z1), (a1, b0, z1), (a1, b1, z1), (a0, b1, z1)], (0, 0, 1), m_top or m)
        if "D" in sides: s.face([(a0, b0, z0), (a1, b0, z0), (a1, b1, z0), (a0, b1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(a0, b0, z0), (a0, b1, z0), (a0, b1, z1), (a0, b0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(a1, b0, z0), (a1, b1, z0), (a1, b1, z1), (a1, b0, z1)], (1, 0, 0), m)

    def beam(s, a, b0, z0, b1, z1, hw, hh, m):
        """Straight beam in the (b, z) plane at a (half width hw across a, half height hh): a davit arm."""
        q = [(a - hw, b0, z0 - hh), (a + hw, b0, z0 - hh), (a + hw, b1, z1 - hh), (a - hw, b1, z1 - hh)]
        t = [(x, y, z + 2 * hh) for x, y, z in q]
        s.face(t, (0, 0, 1), m)
        s.face(q, (0, 0, -1), m)
        s.face([q[0], q[3], t[3], t[0]], (-1, 0, 0), m)
        s.face([q[1], q[2], t[2], t[1]], (1, 0, 0), m)
        s.face([q[2], q[3], t[3], t[2]], (0, 1, 0), m)


def box_uv(me):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def emit(name, mb, key, collide=True, props=None):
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
    (MASS if key == "MASSING" else coll(key)).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


def plan_map(u, v, z):
    return Vector((*W(u, v), z))


class Edge:
    """Face-local frame: s along the face from P0 in direction t, w outward along n."""

    def __init__(s, p0, t, n, L):
        s.p0, s.t, s.n, s.L = p0, t, n, L

    def uv(s, a, w):
        return (s.p0[0] + a * s.t[0] + w * s.n[0], s.p0[1] + a * s.t[1] + w * s.n[1])

    def mapf(s, a, w, z):
        return plan_map(*s.uv(a, w), z)

    def grade(s, a, w=1.0):
        return dem_at(*s.uv(a, w))


def remove_obj(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


def pad(mb, a0, a1, w1, sill, ground, m, lip=0.5):
    """Door landing in a face frame: level top at `sill` from the wall (w 0) out to w1 - lip, then a `lip` wide edge
    sloping down to the ground on the front and both sides (no curb).  ground(a, w) -> grade z."""
    zb = min(ground(a, w) for a in (a0, a1) for w in (0.0, w1)) - 0.4
    ai0, ai1, wi = a0 + lip, a1 - lip, w1 - lip
    g = lambda a, w: min(ground(a, w) + 0.01, sill)
    mb.face([(ai0, 0, sill), (ai1, 0, sill), (ai1, wi, sill), (ai0, wi, sill)], (0, 0, 1), m)
    mb.face([(ai0, wi, sill), (ai1, wi, sill), (ai1, w1, g(ai1, w1)), (ai0, w1, g(ai0, w1))], (0, 0, 1), m)
    mb.face([(a0, 0, g(a0, 0)), (ai0, 0, sill), (ai0, wi, sill), (a0, wi, g(a0, wi))], (0, 0, 1), m)
    mb.face([(ai1, 0, sill), (a1, 0, g(a1, 0)), (a1, wi, g(a1, wi)), (ai1, wi, sill)], (0, 0, 1), m)
    mb.face([(a0, wi, g(a0, wi)), (ai0, wi, sill), (ai0, w1, g(ai0, w1)), (a0, w1, g(a0, w1))], (0, 0, 1), m)
    mb.face([(ai1, wi, sill), (a1, wi, g(a1, wi)), (a1, w1, g(a1, w1)), (ai1, w1, g(ai1, w1))], (0, 0, 1), m)
    for pts, nn in (([(a0, w1), (ai0, w1), (ai1, w1), (a1, w1)], (0, 1, 0)), ([(a0, 0), (a0, wi), (a0, w1)], (-1, 0, 0)),
                    ([(a1, 0), (a1, wi), (a1, w1)], (1, 0, 0))):
        for p0, p1 in zip(pts, pts[1:]):
            mb.face([(p0[0], p0[1], zb), (p1[0], p1[1], zb), (p1[0], p1[1], g(*p1)), (p0[0], p0[1], g(*p0))], nn, m)


def glass_doors(dm, dg, c, sill, pairs, w0, head=2.45, leaf=0.9):
    """`pairs` pairs of glass leaves centred on c, dark stiles and rails, push bars; on the plane w0."""
    span = pairs * 2 * leaf + (pairs - 1) * 0.25
    hd = sill + head
    a = c - span / 2
    for p in range(pairs):
        for l in range(2):
            l0, l1 = a, a + leaf
            dg.box(l0 + 0.06, l1 - 0.06, w0, w0 + 0.03, sill + 0.14, hd - 0.08, GLASS, "F")
            dm.box(l0, l0 + 0.06, w0, w0 + 0.07, sill, hd, DARK, "FLR")
            dm.box(l1 - 0.06, l1, w0, w0 + 0.07, sill, hd, DARK, "FLR")
            dm.box(l0 + 0.06, l1 - 0.06, w0, w0 + 0.07, sill, sill + 0.14, DARK, "FT")
            dm.box(l0 + 0.06, l1 - 0.06, w0, w0 + 0.07, hd - 0.08, hd, DARK, "FD")
            dm.box(l0 + 0.15, l1 - 0.15, w0 + 0.07, w0 + 0.11, sill + 0.98, sill + 1.04, DARK, "FTD")
            a += leaf
        a += 0.25
    return span


def storefront(gm, a0, a1, w0, z0, z1, transom=None, skip=()):
    """Glazed wall on the plane w0 from a0..a1, z0..z1: glass + dark mullions every MUL, head, sill, transom."""
    for g0, g1 in minus([(a0, a1)], skip) if skip else [(a0, a1)]:
        gm.box(g0, g1, w0, w0 + 0.02, z0, z1, GLASS, "F")
    for s0, s1 in skip:                                   # over the doors: transom glass only
        gm.box(s0, s1, w0, w0 + 0.02, (transom or z0 + 2.5) + 0.05, z1, GLASS, "F")
    n = max(1, int(round((a1 - a0) / MUL)))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        if any(s0 - 0.05 < a < s1 + 0.05 for s0, s1 in skip):
            continue
        gm.box(a - 0.04, a + 0.04, w0, w0 + 0.10, z0, z1, DARK, "FLR")
    gm.box(a0 - 0.04, a1 + 0.04, w0, w0 + 0.10, z1 - 0.10, z1, DARK, "FD")
    gm.box(a0 - 0.04, a1 + 0.04, w0, w0 + 0.10, z0, z0 + 0.10, DARK, "FT")
    if transom is not None:
        gm.box(a0, a1, w0, w0 + 0.10, transom - 0.05, transom + 0.05, DARK, "FTD")


def ribbon(gm, a0, a1, w0, za, zb):
    """Ribbon window on the face plane w0: dark glass, mullions every MUL, dark head/sill frame, concrete ledge."""
    gm.box(a0, a1, w0, w0 + 0.02, za, zb, GLASS, "F")
    n = max(1, int(round((a1 - a0) / MUL)))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        gm.box(a - 0.035, a + 0.035, w0, w0 + 0.08, za, zb, DARK, "FLR")
    gm.box(a0, a1, w0, w0 + 0.08, zb - 0.07, zb, DARK, "FD")
    gm.box(a0 - 0.05, a1 + 0.05, w0, w0 + 0.16, za - 0.14, za, CONC, "FTLR")      # precast sill ledge


def minus(spans, cuts):
    """1-D span difference: spans minus cuts (both lists of (a0, a1))."""
    out = list(spans)
    for c0, c1 in cuts:
        nxt = []
        for a0, a1 in out:
            if c1 <= a0 or c0 >= a1:
                nxt.append((a0, a1))
                continue
            if c0 > a0:
                nxt.append((a0, c0))
            if c1 < a1:
                nxt.append((c1, a1))
        out = nxt
    return [(a0, a1) for a0, a1 in out if a1 - a0 > 0.8]


# ================================================================================================ 1. stepped massing
# Faces of the lidar outline that carry the stepped bays.  Each: Edge, list of pilaster / tower fills (s0, s1, z0, z1),
# the passage span (open at grade), the ground-glazing cuts.  Fills are blank precast from w -D2 to the outline.
P = (-1.0, None)       # marker: z0 = grade (Z0)
FACES = {
    "N": dict(e=Edge((-834.3, -99.2), (1, 0), (0, 1), 101.8),
              fills=[(0.0, 6.5)] + [(s - PIER_HW, s + PIER_HW) for s in (23.1, 41.2, 59.6, 77.9)] + [(94.3, 101.8)]),
    "E": dict(e=Edge((-732.5, -150.2), (0, 1), (1, 0), 51.0),
              fills=[(2.4, 3.6), (43.0, 48.6)], cuts=[(0.0, 3.6), (43.0, 51.0)]),
    "S": dict(e=Edge((-732.5, -150.2), (-1, 0), (0, -1), 75.5),
              fills=[(0.0, 7.2)] + [(s - PIER_HW, s + PIER_HW) for s in (23.5, 41.9, 59.8)]),
    # SW block south face (review): stepped ribbon bays for storeys 2-3 between the 4 lidar piers (u -811.3, -829.4,
    # -848.0, -865.8 -> s 3.3, 21.4, 40.0, 57.8), pilotis at grade, blank box from 15.4 up; the SW corner loggia
    # (s 54 .. 60, grade .. 11.2) is open, with the corner pier at s 58.5 .. 60.
    "SW_S": dict(e=Edge((-808.0, -163.3), (-1, 0), (0, -1), 60.0),
                 fills=[(0.0, 5.1), (21.4 - PIER_HW, 21.4 + PIER_HW), (40.0 - PIER_HW, 40.0 + PIER_HW), (58.5, 60.0)],
                 rows=(0, 1), clip2=54.0),
    "W": dict(e=Edge((-871.3, -45.5), (0, -1), (-1, 0), 81.5),
              fills=[(0.0, 20.3), (55.6 - PIER_HW, 55.6 + PIER_HW), (68.4 - PIER_HW, 68.4 + PIER_HW), (75.5, 81.5)],
              upper_fills=[(32.7, 36.3)], passage=(22.5, 46.5)),
    "WE": dict(e=Edge((-842.0, -109.5), (0, 1), (1, 0), 64.0),
               fills=[(-2.4, 8.5), (60.0, 64.0)], upper_fills=[(28.0, 31.6)], passage=(17.5, 41.5)),
}
STAIR_W = (75.5, 81.5)                      # glazed stair on the W face (v -121 .. -127)
PORTICO = (-136.0, -116.0, -738.5)          # Schenley Dr portico: v span, recessed glazing line u
PASS_V = (-92.0, -68.0)                     # through-passage under the west wing (EST width, Sep 2019 photospheres)
LOGGIA = (-862.0, -151.3)                   # SW corner loggia on Bouquet St (review): back wall u, north wall v
WDOOR = 72.85                               # S Bouquet St doors: W face bay s 70.2 .. 75.5 (v -118.35), review
N_BLOCK = (6.5, 19.3, 6.5)                  # N face first bay: low concrete block s 6.5 .. 19.3, top 6.5 (review)


def notch_loggia(ring):
    """Cut the SW corner loggia out of a ring inset by D2: replace the corner (-865.6, -160.9) by the notch."""
    k = min(range(len(ring)), key=lambda i: (ring[i][0] + 868.0 - D2) ** 2 + (ring[i][1] + 163.3 - D2) ** 2)
    uc, vc = ring[k]
    assert abs(uc + 868.0 - D2) < 0.05 and abs(vc + 163.3 - D2) < 0.05, ring[k]
    return ring[:k] + [(uc, LOGGIA[1]), (LOGGIA[0], LOGGIA[1]), (LOGGIA[0], vc)] + ring[k + 1:]


for nm in ("M_Main", "M_Ground"):
    remove_obj(nm)
prism("M_Main_Box", BASE, Z_BOX, Z_LOW)
prism("M_Main_S3", offset_in(BASE, D3), Z_S3, Z_BOX)
prism("M_Main_S2", notch_loggia(offset_in(BASE, D2)), Z_G, Z_S3)

# ground storey: 2.4 m back (pilotis), cut by the passage under the wing; portico notch on Schenley Dr
BASE_A = BASE[:8] + [(-842.0, PASS_V[0]), (-871.3, PASS_V[0])] + BASE[10:]
ring = offset_in(BASE_A, D2)
k = next(i for i in range(len(ring)) if abs(ring[i][0] + 732.5 + D2) < 0.05 and abs(ring[(i + 1) % len(ring)][0] + 732.5 + D2) < 0.05)
u_e = ring[k][0]
ring = ring[:k + 1] + [(u_e, PORTICO[0]), (PORTICO[2], PORTICO[0]), (PORTICO[2], PORTICO[1]), (u_e, PORTICO[1])] + ring[k + 1:]
prism("M_Ground_A", notch_loggia(ring), Z0, Z_G)
prism("M_Ground_B", offset_in(rect(-871.3, -842.0, PASS_V[1], -45.5), D2), Z0, Z_G)

# pilasters, corner towers, the sheer SW block (storeys 2-3) and the wing's north face (abuts David Lawrence Hall)
fm = MB(plan_map)
for side, f in FACES.items():
    e = f["e"]
    for s0, s1 in f["fills"]:
        zb = f.get("fill_z0", Z0)
        ps = f.get("passage")
        if ps and s0 < ps[1] and s1 > ps[0]:
            zb = Z_G
        u0, v0 = e.uv(s0, -D2 - 0.05)
        u1, v1 = e.uv(s1, 0.0)
        fm.box(min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1), zb, Z_BOX, CONC, "FBLRD")
    for s0, s1 in f.get("upper_fills", ()):
        u0, v0 = e.uv(s0, -D2 - 0.05)
        u1, v1 = e.uv(s1, 0.0)
        fm.box(min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1), Z_G, Z_BOX, CONC, "FBLRD")
# SW block (review): the west face on Bouquet St is blank to grade north of the corner loggia; the south face steps
# like the other faces (SW_S); the short east face stays flush above the ground storey.  The south frontage has no
# podium: the louvred wall in the Oct 2024 views is the terrace-edge parapet ~20 m out (landscape hand-off).
fm.box(-868.0, -865.55, LOGGIA[1], -127.0, Z0, Z_BOX, CONC, "FBLRD")
fm.box(-810.45, -808.0, -160.9, -150.2, Z_G, Z_BOX, CONC, "FBLRD")
fm.box(-868.85, -844.45, -47.9, -45.5, Z0, Z_BOX, CONC, "FBLRD")             # wing north face (DLH side)
e_n = FACES["N"]["e"]                                                         # N face first bay: low concrete block
u0_, v0_ = e_n.uv(N_BLOCK[0], -D2 - 0.05)
u1_, v1_ = e_n.uv(N_BLOCK[1], 0.0)
fm.box(min(u0_, u1_), max(u0_, u1_), min(v0_, v1_), max(v0_, v1_), Z0, N_BLOCK[2], CONC, "FBLRTD")
fm.box(-834.3, -830.5, -111.9, -101.65, Z0, Z_BOX, CONC, "FBLRD")             # re-entrant corner by M_Notch
fm.box(-842.0, -834.3, -111.9, -109.5, Z0, Z_BOX, CONC, "FBLRD")
for u0, u1 in PAVS:                                                           # pavilions meet the recessed ground wall
    fm.box(u0, u1, -99.2 - D2, PAV_V[0], Z0, PAV_TOP, CONC, "LRDT")
# passage pilotis (under the wing's storey-2 slab) and the Schenley Dr portico columns
for (uc, vc) in ((-869.6, -80.0), (-843.7, -80.0), (-856.6, -86.0), (-856.6, -74.0)):     # 1.6 m square (review)
    fm.box(uc - 0.8, uc + 0.8, vc - 0.8, vc + 0.8, Z0, Z_G + 0.02, CONC, "FBLR")
for vc in (-136.0, -129.3, -122.7, -116.0):                                   # 1.6 m square piers (review)
    fm.box(-734.1 - 0.8, -734.1 + 0.8, vc - 0.8, vc + 0.8, Z0, Z_S3 + 0.02, CONC, "FBLR")
emit("M_Fill", fm, "MASSING")

# ================================================================================================ 2. ribbons, soffits
GROUND_GLAZE = {"N": True, "W": True, "WE": True, "S": True, "SW_S": True}
for side, f in FACES.items():
    e = f["e"]
    allfills = list(f["fills"]) + list(f.get("upper_fills", ())) + list(f.get("cuts", ()))
    bays = minus([(0.0, e.L)], allfills)
    gm, sm = MB(e.mapf), MB(e.mapf)
    rows = [ROWS[i] for i in f.get("rows", range(len(ROWS)))]
    clip2 = f.get("clip2", 1e9)          # storey 2 / ground storey stop here (SW corner loggia)
    for a0, a1 in bays:
        a1c = min(a1, clip2)
        for w0, za, zb in rows:
            ribbon(gm, a0 + 0.6, (a1c if w0 <= -D2 else a1) - 0.6, w0, za, zb)
        # coffered soffits: under the box (w -D3..0 at Z_BOX) and under storey 3 (w -D2..-D3 at Z_S3)
        n = max(1, int(round((a1 - a0) / MUL)))
        for i in range(1, n):
            a = a0 + (a1 - a0) * i / n
            sm.box(a - 0.10, a + 0.10, -D3, -0.02, Z_BOX - 0.40, Z_BOX, CONC, "DLR")
            if a < a1c:
                sm.box(a - 0.10, a + 0.10, -D2, -D3, Z_S3 - 0.40, Z_S3, CONC, "DLR")
        sm.box(a0, a1, -0.30, -0.02, Z_BOX - 0.55, Z_BOX, CONC, "DB")                 # box edge beam (fascia)
        sm.box(a0, a1c, -D3 - 0.30, -D3, Z_S3 - 0.55, Z_S3, CONC, "DB")
        sm.box(a0, a1, -D3 + 0.02, -D3 + 0.20, Z_BOX - 0.40, Z_BOX, CONC, "DF")       # back beam on the S3 wall
        if GROUND_GLAZE.get(side):
            spans = [(a0, a1c)]
            if side == "N":
                spans = minus(spans, [(u0 + 834.3 - 0.2, u1 + 834.3 + 0.2) for u0, u1 in PAVS] + [N_BLOCK[:2]])
            ps = f.get("passage")
            if ps:
                spans = minus(spans, [(ps[0] - D2, ps[1] + D2)])
            for g0, g1 in spans:
                # bottom at the lower end grade so the sill never floats (review)
                zg = min(e.grade(g0 + 0.3, -D2 + 1.0), e.grade(g1 - 0.3, -D2 + 1.0))
                skip = []
                if side == "W" and g0 < WDOOR < g1:                                    # S Bouquet St doors
                    skip = [(WDOOR - 0.95, WDOOR + 0.95)]
                storefront(gm, g0 + 0.3, g1 - 0.3, -D2, zg - 0.05, 4.9 if side == "N" else zg + 3.4,
                           transom=zg + 2.6, skip=skip)
    emit(f"F_Ribbons_{side}", gm, f"FACADE_{'S' if side == 'SW_S' else side}", collide=False)
    emit(f"F_Soffits_{side}", sm, "SOFFIT_DETAIL", collide=False)

# SW corner loggia (review): open two storeys on Bouquet St; storey-3 ribbon on the recessed west face (w -1.2) above
# it, dark storefront and a storey-2 ribbon on its back wall (u -862)
e = Edge((-868.0 + D3, -151.3), (0, -1), (-1, 0), 162.1 - 151.3)                # storey-3 face above the loggia
lg = MB(e.mapf)
ribbon(lg, 0.6, e.L - 1.3, 0.0, *ROWS[1][1:])
e = Edge((LOGGIA[0], -151.3), (0, -1), (-1, 0), 160.9 - 151.3)                  # back wall, facing west
zg = min(e.grade(0.5, 1.0), e.grade(e.L - 0.5, 1.0))
lb = MB(e.mapf)
storefront(lb, 0.3, e.L - 0.3, 0.0, zg - 0.05, zg + 3.4, transom=zg + 2.6)
ribbon(lb, 0.6, e.L - 0.6, 0.0, *ROWS[0][1:])
emit("F_Loggia_SW_S3", lg, "FACADE_W", collide=False)
emit("F_Loggia_SW_Back", lb, "FACADE_W", collide=False)

# NW inner corner on the plaza (review, 2019 photosphere): two-storey glazed lobby (M_Notch north face and the corner
# of the main block), grade .. 10.9, mullions every 1.5 m, transom at 7.0; concrete above 11.2
lob = MB(plan_map)
for nm, ed in (("a", Edge((-842.0, -101.5), (1, 0), (0, 1), 7.7)),
               ("b", Edge((-834.3, -101.5), (0, 1), (-1, 0), 2.3)),
               ("c", Edge((-834.3, -99.2), (1, 0), (0, 1), N_BLOCK[0]))):
    zg = min(ed.grade(0.2, 1.0), ed.grade(ed.L - 0.2, 1.0))
    g = MB(ed.mapf)
    storefront(g, 0.05, ed.L - 0.05, 0.01, zg - 0.05, 10.9, transom=7.0)
    g.box(0.0, ed.L, 0.01, 0.12, 10.9, 11.2, CONC, "FTD")
    emit(f"F_Lobby_NW_{nm}", g, "FACADE_N", collide=False)
ed = FACES["N"]["e"]                                  # service door in the low block (u -818, 2019 photosphere)
g = MB(ed.mapf)
zd = ed.grade(16.3, 1.0)
g.box(15.4, 17.2, 0.0, 0.04, zd - 0.05, zd + 2.4, DARK, "FLRT")
emit("F_Block_N_Door", g, "DOOR_DETAIL", collide=False)

# glazed stair on S Bouquet St (W face s 75.5 .. 81.5): dark curtain wall from storey 2 up over a solid concrete base
# (review: Street View Nov 2024, the entrance is in the next bay north)
e = FACES["W"]["e"]
st = MB(e.mapf)
s0, s1 = STAIR_W
st.box(s0 + 0.4, s1 - 0.4, 0.0, 0.03, Z_G, Z_LOW - 0.5, GLASS, "F")
nv = 4
for i in range(nv + 1):
    a = s0 + 0.4 + (s1 - s0 - 0.8) * i / nv
    st.box(a - 0.05, a + 0.05, 0.0, 0.12, Z_G, Z_LOW - 0.5, DARK, "FLR")
for zf in (Z_G, 9.1, 11.2, 13.3, 15.4, 17.75, 20.1, 22.4, Z_LOW - 0.5):
    st.box(s0 + 0.4, s1 - 0.4, 0.0, 0.12, zf - 0.08, zf + 0.08, DARK, "FTD")
emit("F_StairW_Glazing", st, "FACADE_W", collide=False)

# top tier ribbons (24.77 .. 30.07), skipping the blank SW cooling block
TT = [
    ("TN", Edge((-832.0, -102.0), (1, 0), (0, 1), 96.5)),
    ("TE1", Edge((-735.5, -147.0), (0, 1), (1, 0), 13.7)),
    ("TE2", Edge((-735.5, -116.0), (0, 1), (1, 0), 14.0)),
    ("TS", Edge((-735.5, -147.0), (-1, 0), (0, -1), 72.5)),
    ("TW", Edge((-850.5, -102.5), (0, -1), (-1, 0), 30.8)),
]
tg = MB(plan_map)
for nm, e in TT:
    g = MB(e.mapf)
    ribbon(g, 1.2, e.L - 1.2, 0.0, *TOP_ROW)
    emit(f"F_TopTier_Ribbon_{nm}", g, "FACADE_TOP", collide=False)

# ================================================================================================ 4. entrances
ENTR = {}
# 4a. Schenley Dr portico: glazed back wall at u -738.5 between v -136 and -116, 2 pairs of doors on v -126
e = Edge((PORTICO[2], -150.2), (0, 1), (1, 0), 51.0)
a_c = -126.0 + 150.2
sill_e = round(e.grade(a_c, 2.0) + 0.04, 2)
dm, dg, pt = MB(e.mapf), MB(e.mapf), MB(e.mapf)
span = glass_doors(dm, dg, a_c, sill_e, 2, 0.03)
hd = sill_e + 2.45
storefront(dg, PORTICO[0] + 150.2 + 0.05, PORTICO[1] + 150.2 - 0.05, 0.0, sill_e, Z_G - 0.05, transom=hd + 0.05,
           skip=[(a_c - span / 2, a_c + span / 2)])
dm.box(a_c - span / 2 - 0.1, a_c + span / 2 + 0.1, 0.0, 0.12, hd, hd + 0.10, DARK, "FTD")
for v in (-131.0, -126.0, -121.0):                                                     # downlights in the slab
    dm.box(v + 150.2 - 0.15, v + 150.2 + 0.15, 1.2, 1.5, Z_G - 0.04, Z_G, "MAT_MullionDark", "D")
pad(pt, PORTICO[0] + 150.2 + 0.6, PORTICO[1] + 150.2 - 0.6, PORTICO[2] * -1 - 732.5 + 1.0, sill_e,
    lambda a, w, e=e: e.grade(a, w), CONC)
emit("F_East_Portico", pt, "ENTRANCE")
emit("F_East_Doors", dm, "DOOR_DETAIL")
emit("F_East_Glazing", dg, "DOOR_DETAIL", collide=False)
ENTR["east_schenley"] = dict(u=PORTICO[2], v=-126.0, sill=sill_e, grade=round(e.grade(a_c, 6.5), 2))

# 4b. north pavilions on the Hillman plaza: glazed fronts (v -93.0) with a pair of doors each
for k, (u0, u1) in enumerate(PAVS, 1):
    e = Edge((u0, PAV_V[1]), (1, 0), (0, 1), u1 - u0)
    c = (u1 - u0) / 2
    sill = round(e.grade(c, 1.0) + 0.04, 2)
    dm, dg, pt = MB(e.mapf), MB(e.mapf), MB(e.mapf)
    span = glass_doors(dm, dg, c, sill, 1, 0.03)
    zl = min(e.grade(0.6, 0.5), e.grade(e.L - 0.6, 0.5))
    storefront(dg, 0.5, e.L - 0.5, 0.0, min(sill, zl) - 0.05, PAV_TOP - 0.55, transom=sill + 2.50,
               skip=[(c - span / 2, c + span / 2)])
    dm.box(c - span / 2 - 0.1, c + span / 2 + 0.1, 0.0, 0.12, sill + 2.45, sill + 2.55, DARK, "FTD")
    dm.box(0.0, e.L, 0.0, 0.25, PAV_TOP - 0.55, PAV_TOP + 0.02, DARK, "FDT")           # dark bronze fascia (review)
    pad(pt, c - span / 2 - 1.0, c + span / 2 + 1.0, 2.0, sill, lambda a, w, e=e: e.grade(a, w), CONC)
    emit(f"F_Pav_{k}_Landing", pt, "ENTRANCE")
    emit(f"F_Pav_{k}_Doors", dm, "DOOR_DETAIL")
    emit(f"F_Pav_{k}_Glazing", dg, "DOOR_DETAIL", collide=False)
    ENTR[f"north_pavilion_{k}"] = dict(u=round((u0 + u1) / 2, 1), v=PAV_V[1], sill=sill, grade=round(e.grade(c, 2.5), 2))

# 4c. S Bouquet St (review, Street View Nov 2024): a recessed glazed portal in the bay north of the glazed stair
# (W face s 70.2 .. 75.5, centre v -118.35), doors on the ground-storey glazing line (w -2.4), landing to the sidewalk
e = FACES["W"]["e"]
e2 = Edge(e.uv(0.0, -D2), e.t, e.n, e.L)                                        # frame on the recessed wall
c = WDOOR
sill_w = round(e2.grade(c, 1.0) + 0.04, 2)
dm, dg, pt = MB(e2.mapf), MB(e2.mapf), MB(e2.mapf)
span = glass_doors(dm, dg, c, sill_w, 1, 0.03)
dm.box(c - span / 2 - 0.1, c + span / 2 + 0.1, 0.0, 0.12, sill_w + 2.45, sill_w + 2.55, DARK, "FTD")
pad(pt, c - span / 2 - 1.0, c + span / 2 + 1.0, D2 + 2.0, sill_w, lambda a, w, e=e2: e.grade(a, w), CONC)
emit("F_West_Entrance", pt, "ENTRANCE")
emit("F_West_Doors", dm, "DOOR_DETAIL")
emit("F_West_Glazing", dg, "DOOR_DETAIL", collide=False)
uW, vW = e2.uv(c, 0.0)
ENTR["west_bouquet"] = dict(u=round(uW, 2), v=round(vW, 2), sill=sill_w, grade=round(e.grade(c, 3.0), 2))

# 4d. through-passage under the west wing: glazed south wall (v -94.4) with a pair of doors in the middle
e = Edge((-868.9, PASS_V[0] - D2), (1, 0), (0, 1), 24.5)
c = e.L / 2
sill_p = round(e.grade(c, 1.0) + 0.04, 2)
dm, dg, pt = MB(e.mapf), MB(e.mapf), MB(e.mapf)
span = glass_doors(dm, dg, c, sill_p, 1, 0.03)
zl = min(e.grade(0.5, 0.5), e.grade(e.L - 0.5, 0.5))
storefront(dg, 0.4, e.L - 0.4, 0.0, min(sill_p, zl) - 0.05, Z_G - 0.6, transom=sill_p + 2.55,
           skip=[(c - span / 2, c + span / 2)])
pad(pt, c - span / 2 - 1.0, c + span / 2 + 1.0, 1.8, sill_p, lambda a, w, e=e: e.grade(a, w), CONC)
emit("F_Passage_Landing", pt, "ENTRANCE")
emit("F_Passage_Doors", dm, "DOOR_DETAIL")
emit("F_Passage_Glazing", dg, "DOOR_DETAIL", collide=False)
ENTR["passage_south"] = dict(u=-856.6, v=PASS_V[0] - D2, sill=sill_p, grade=round(e.grade(c, 3.0), 2))

# ================================================================================================ 5. roof: davits
dv = MB(plan_map)
for side in ("N", "E", "S", "W", "WE"):
    f = FACES[side]
    e = f["e"]
    bays = minus([(0.0, e.L)], list(f["fills"]) + list(f.get("upper_fills", ())) + list(f.get("cuts", ())))
    m = MB(e.mapf)
    for a0, a1 in bays:
        for t in (0.25, 0.75) if a1 - a0 > 12 else (0.5,):
            a = a0 + (a1 - a0) * t
            m.beam(a, -1.0, Z_LOW + 0.80, 0.85, Z_LOW + 1.70, 0.07, 0.12, DARK)
            m.box(a - 0.12, a + 0.12, -1.2, -0.8, Z_LOW, Z_LOW + 0.95, DARK, "FBLRT")   # post
    emit(f"F_Davits_{side}", m, "ROOF_DETAIL", collide=False)

# ------------------------------------------------------------------------------------------------ UVs, report, save
for o in MASS.objects:
    if o.type == "MESH":
        box_uv(o.data)


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


dg_ = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c_ in [top] + list(top.children):
    t = 0
    for o in c_.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg_)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        ev.to_mesh_clear()
    tris[c_.name] = t
    total += t
mats = sorted({s.material.name for o in all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("ENTRANCES", json.dumps(ENTR))
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), mats)
bpy.ops.wm.save_mainfile()
