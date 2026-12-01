"""Hamburg Hall PASS 4: fixes after the independent review (REVIEW.md, "Fixes after review"). Re-runnable.

Run order:  massing.py -> facades.py -> fixes.py   (each in background Blender, each saves):
    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/fixes.py

facades.py itself carries the pass-4 edits to the generated facades (defect 1 rotunda door sets, defect 4 wider
Forbes / courtyard bar windows and taller L1 row, defect 10 basement-row and entrance-screen nits).
This script adds what is not a facade (collection HAMBURG_HALL_FIXES, cleared and rebuilt each run) and edits
materials / massing slots idempotently:
  [1]  stair from the courtyard (grade ~4.1) up to the auditorium roof plaza (upper deck 7.2) in the NW cut-out
       x -38.2..-36.0 (the lidar shows the rising surface there: 4.4 -> 7.6 southward) + filler under the upper deck
  [2]  1.07 m metal guard on every plaza edge with a drop > 0.75 m, 5 steps between the decks (7.2 -> 6.4),
       a long planter along the SE / E edge of the lower deck (lidar band ~8.3 there = planter + shrubs)
  [3]  auditorium walls -> MAT_ConcretePanel with panel joints (GBBN: textured manufactured concrete panels)
  [5]  SW courtyard structure: concrete box x -36.5..-32.5, y -112.5..-108.5, flat top 6.8 (8 flat lidar cells)
  [7]  MAT_CopperRoof darkened to the imagery patina teal
  [11] M_NorthEntrance duplicate MAT_Stone slots merged
  [12] MAT_Glass roughness 0.08 -> 0.2 (glare)
  [8]  box-projected UVs (1 unit = 1 m) on every mesh in HAMBURG_HALL
Frame: X east, Y north, Z = NAVD88 - 272. All coordinates here are world XY.
"""
import json
import math

import bpy
from mathutils import Matrix, Vector

_FAC = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/hamburg_hall/src/facades.py"
_src = open(_FAC, encoding="utf-8").read()
exec(_src[:_src.index("# ================================================================== build")], globals())

COLL = "HAMBURG_HALL_FIXES"
LOG = []

# ------------------------------------------------------------------ materials
mat("MAT_ConcretePanel", (0.62, 0.60, 0.56), 0.9)          # textured precast panels (GBBN)
mat("MAT_PanelJoint", (0.36, 0.35, 0.33), 0.9)
mat("MAT_MetalRail", (0.17, 0.18, 0.19), 0.45, 0.6)        # dark painted / galvanised guard
mat("MAT_PlanterSoil", (0.16, 0.12, 0.08), 1.0)
mat("MAT_CopperRoof", (0.08, 0.30, 0.22), 0.55, 0.3)       # [7] patina teal (sat. top-down + obliques)
mat("MAT_Glass", (0.11, 0.14, 0.15), 0.20, 0.2, cull=False)  # [12]


def WV(x, y, z):
    return Vector((x, y, z))


class WB(MB):
    """World-coordinate builder (identity map)."""
    def __init__(s):
        super().__init__(WV)

    def prism(s, ring, z0, z1, mside, mtop=None, mbot=None, skip=()):
        ring = list(ring)
        area = sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(len(ring)))
        if area < 0:
            ring = ring[::-1]
            n = len(ring)
            skip = {(n - 2 - i) % n for i in skip}
        n = len(ring)
        for i in range(n):
            if i in skip:
                continue
            (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
            s.face([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], (y1 - y0, -(x1 - x0), 0), mside)
        if mtop:
            s.face([(x, y, z1) for x, y in ring], (0, 0, 1), mtop)
        if mbot:
            s.face([(x, y, z0) for x, y in ring], (0, 0, -1), mbot)

    def beam(s, a, b, w, h, m):
        """Bar from 3D point a to b (centre line), horizontal width w, vertical depth h (vertical offsets constant)."""
        a, b = Vector(a), Vector(b)
        d = Vector((b.x - a.x, b.y - a.y, 0))
        if d.length < 1e-6:
            return
        n = Vector((-d.y, d.x, 0)).normalized() * (w / 2)
        up = Vector((0, 0, h / 2))
        A = [a - n - up, a + n - up, a + n + up, a - n + up]
        B = [b - n - up, b + n - up, b + n + up, b - n + up]
        dirs = [-up, n, up, -n]
        for i in range(4):
            j = (i + 1) % 4
            s.face([A[i], B[i], B[j], A[j]], tuple(dirs[i]), m)
        s.face(A, tuple(a - b), m)
        s.face(B, tuple(b - a), m)

    def post(s, x, y, z0, z1, w, m):
        s.prism([(x - w / 2, y - w / 2), (x + w / 2, y - w / 2), (x + w / 2, y + w / 2), (x - w / 2, y + w / 2)],
                z0, z1, m, m)


def emit_w(name, wb):
    if not wb.f:
        return None
    ob = bpy.data.objects.new(name, wb.mesh(name))
    bpy.data.collections[COLL].objects.link(ob)
    return ob


def lerp(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(len(a)))


def guard(wb, pts, h=1.07, spacing=1.5, m="MAT_MetalRail"):
    """Guard on a polyline of 3D base points (x, y, z_walk): posts + top rail + 2 intermediate rails + kick rail."""
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / spacing)))
        for k in range(n + (1 if b is pts[-1] else 0)):
            p = lerp(a, b, k / n)
            wb.post(p[0], p[1], p[2], p[2] + h, 0.05, m)
        for zz, hh in ((h - 0.025, 0.05), (0.66, 0.03), (0.38, 0.03), (0.10, 0.03)):
            wb.beam((a[0], a[1], a[2] + zz), (b[0], b[1], b[2] + zz), 0.05 if hh > 0.04 else 0.03, hh, m)


def gmin(pts, pad=1.0):
    zs = []
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x, y = min(xs) - pad, min(ys) - pad
    while x <= max(xs) + pad:
        yy = y
        while yy <= max(ys) + pad:
            zs.append(gz(x, yy))
            yy += 1.0
        x += 1.0
    return min(zs)


# ------------------------------------------------------------------ geometry (world XY; from massing.py)
AUD_RING = [(-15.619, -89.856), (-26.317, -90.389), (-36.0, -91.6), (-36.0, -95.5), (-38.2, -95.5), (-38.143, -104.369),
            (-26.877, -104.669), (-11.75, -102.659), (-10.198, -97.74), (-12.302, -96.397), (-14.55, -93.387)]
Z_LO, Z_UP = 6.40, 7.20
SX0, SX1, S_TOP_Y = -38.2, -36.0, -95.5          # stair slot (NW cut-out) and its top (upper-deck strip edge)


def stair(wb):
    """[1] Courtyard -> upper deck. 18 risers, 0.29 treads, rising southward to the deck strip at y -95.5."""
    zg = round(min(gz(-37.1, -90.3), gz(-37.1, -91.0)), 2)
    N = 18
    r = (Z_UP - zg) / N
    t = 0.29
    zb = zg - 0.4
    yf = [None] + [S_TOP_Y + (N - i) * t for i in range(1, N + 1)]    # yf[N] = S_TOP_Y
    zt = [zb] + [zg + i * r for i in range(1, N)]
    for i in range(1, N):
        y0, y1 = yf[i], yf[i + 1]                    # y0 north (front), y1 south
        wb.face([(SX0, y0, zt[i]), (SX1, y0, zt[i]), (SX1, y1, zt[i]), (SX0, y1, zt[i])], (0, 0, 1), "MAT_Concrete")
        wb.face([(SX0, y0, zt[i - 1] if i > 1 else zb), (SX1, y0, zt[i - 1] if i > 1 else zb), (SX1, y0, zt[i]),
                 (SX0, y0, zt[i])], (0, 1, 0), "MAT_Stone")
        wb.face([(SX0, y0, zb), (SX0, y1, zb), (SX0, y1, zt[i]), (SX0, y0, zt[i])], (-1, 0, 0), "MAT_ConcretePanel")
    # handrail / guard on the open west side: sloped rail over the nosings, continuing as the guard round the strip
    p0 = (SX0 + 0.08, yf[1] - 0.15, zt[1])
    p1 = (SX0 + 0.08, S_TOP_Y, Z_UP)
    guard(wb, [p0, p1, (SX0 + 0.08, -96.72, Z_UP)], h=1.0)
    # wall handrail on the east (deck-wall) side
    wb.beam((SX1 - 0.08, yf[1] - 0.15, zt[1] + 0.9), (SX1 - 0.08, S_TOP_Y, Z_UP + 0.9), 0.05, 0.05, "MAT_MetalRail")
    LOG.append(f"[1] stair x {SX0}..{SX1}, foot y {yf[1]:.2f} z {zg} -> deck {Z_UP} at y {S_TOP_Y}, {N} risers of {r:.3f}")
    return zg


def filler(wb):
    """[1] solid under the upper deck between the bar's south skin and the auditorium's north edge (was a void
    under a 1 m slab, visible from the new stair)."""
    v = -87.13
    pnw = W(G(-36.0, -88.4)[0], v)
    pne = W(G(-15.4, -88.0)[0], v)
    ring = [pnw, pne, (-15.4, -89.85), (-26.317, -90.389), (-36.0, -91.6)]
    zb = gmin(ring) - 0.5
    # skip the faces that sit against the bar skin (0), inside the rotunda (1) and against the auditorium (2, 3)
    wb.prism(ring, zb, Z_LO - 0.2, "MAT_ConcretePanel", skip=(0, 1, 2, 3))
    LOG.append(f"[1] filler under upper deck, x -36..-15.4, z {zb:.2f}..{Z_LO - 0.2}")


def deck_steps(wb):
    """[2] 5 risers (0.16) from the upper deck (7.2) down to the lower deck (6.4), x -26..-22, south of y -96.8."""
    for j in range(1, 5):
        y0 = -96.8 - (5 - j) * 0.30
        wb.prism([(-26.0, y0), (-22.0, y0), (-22.0, -96.78), (-26.0, -96.78)], Z_LO - 0.02, Z_LO + j * 0.16,
                 "MAT_Concrete", "MAT_Concrete", skip=(2,))
    guard(wb, [(-26.05, -96.75, Z_UP), (-26.05, -98.3, Z_LO)], h=0.95)   # stair rail on its west cheek
    guard(wb, [(-21.95, -96.75, Z_UP), (-21.95, -98.3, Z_LO)], h=0.95)
    LOG.append("[2] deck steps x -26..-22, 7.2 -> 6.4 (5 x 0.16)")


def deck_guards(wb):
    """[2] guards on every plaza edge with a drop > 0.75 m (inset 0.08 m)."""
    guard(wb, [(-38.08, -96.9, Z_LO), (-38.04, -104.27, Z_LO), (-26.88, -104.57, Z_LO), (-11.84, -102.57, Z_LO),
               (-10.31, -97.75, Z_LO)])                                    # lower deck W / S / SE / E edges
    guard(wb, [(-35.92, -95.45, Z_UP), (-35.92, -88.55, Z_UP)])           # upper deck over the stair slot
    guard(wb, [(-38.12, -96.72, Z_UP), (-26.1, -96.72, Z_UP)])            # upper deck south edge (0.8 m step) W part
    guard(wb, [(-21.9, -96.72, Z_UP), (-12.6, -96.72, Z_UP)])             # ... E part
    LOG.append("[2] guards 1.07 m on lower-deck W/S/SE/E edges, upper-deck stair-slot and south edges")


def planter(wb):
    """[2] long planter along the SE edge + the E edge (rotunda side) of the lower deck: 0.6 m concrete box, soil top."""
    cen = Vector((-25.0, -99.0))
    for (a, b, e0, e1) in (((-26.877, -104.669), (-11.75, -102.659), 1.2, 1.4), ((-11.75, -102.659), (-10.198, -97.74), 1.4, 0.6)):
        A, B = Vector(a), Vector(b)
        d = (B - A).normalized()
        n = Vector((-d.y, d.x))
        if n.dot(cen - A) < 0:
            n = -n
        A2, B2 = A + d * e0, B - d * e1
        ring = [tuple(A2 + n * 0.35), tuple(B2 + n * 0.35), tuple(B2 + n * 1.45), tuple(A2 + n * 1.45)]
        wb.prism(ring, Z_LO - 0.02, Z_LO + 0.6, "MAT_ConcretePanel", "MAT_PlanterSoil")
    LOG.append("[2] planter 1.1 m wide x 0.6 m along the lower deck SE + E edges")


def sw_structure(wb):
    """[5] flat-topped concrete enclosure SW of the auditorium (8 flat lidar cells, top 6.5-6.9)."""
    ring = [(-36.5, -111.6), (-32.5, -111.6), (-32.5, -108.5), (-36.5, -108.5)]
    zb = gmin(ring, 0.0) - 0.4
    wb.prism(ring, zb, 6.8, "MAT_ConcretePanel", "MAT_Concrete")
    wb.prism([(-36.6, -111.7), (-32.4, -111.7), (-32.4, -108.4), (-36.6, -108.4)], 6.8, 6.9, "MAT_Stone", "MAT_Stone")
    LOG.append(f"[5] SW courtyard structure x -36.5..-32.5, y -111.6..-108.5, z {zb:.2f}..6.9")


def panel_joints(wb):
    """[3] panel joints on the exposed auditorium walls (vertical every 2.4 m, one horizontal mid-height)."""
    cen = Vector((-25.0, -98.0))
    edges = [((-38.2, -95.5), (-38.143, -104.369)), ((-38.143, -104.369), (-26.877, -104.669)),
             ((-26.877, -104.669), (-11.75, -102.659)), ((-11.75, -102.659), (-10.198, -97.74))]
    nj = 0
    for a, b in edges:
        A, B = Vector(a), Vector(b)
        L = (B - A).length
        d = (B - A) / L
        n = Vector((-d.y, d.x))
        if n.dot(cen - A) > 0:
            n = -n                                                  # outward
        z0 = min(gz(*a), gz(*b)) - 0.2
        zm = (max(gz(*a), gz(*b)) + Z_LO) / 2
        k = 1
        while k * 2.4 < L - 0.3:
            p = A + d * (k * 2.4)
            c0, c1 = p - d * 0.015 + n * 0.012, p + d * 0.015 + n * 0.012
            wb.face([(c0.x, c0.y, z0), (c1.x, c1.y, z0), (c1.x, c1.y, Z_LO - 0.05), (c0.x, c0.y, Z_LO - 0.05)],
                    (n.x, n.y, 0), "MAT_PanelJoint")
            nj += 1
            k += 1
        a2, b2 = A + n * 0.012, B + n * 0.012
        wb.face([(a2.x, a2.y, zm - 0.015), (b2.x, b2.y, zm - 0.015), (b2.x, b2.y, zm + 0.015), (a2.x, a2.y, zm + 0.015)],
                (n.x, n.y, 0), "MAT_PanelJoint")
    LOG.append(f"[3] {nj} vertical + 4 horizontal panel joints")


# ------------------------------------------------------------------ material / slot edits on massing
def massing_material_edits():
    o = bpy.data.objects["M_Auditorium"]
    me = o.data
    for i, m in enumerate(me.materials):
        if m and m.name == "MAT_BuffBrick":
            me.materials[i] = bpy.data.materials["MAT_ConcretePanel"]
    LOG.append("[3] M_Auditorium walls -> " + ", ".join(m.name for m in me.materials if m))
    ne = bpy.data.objects["M_NorthEntrance"].data
    first = {}
    remap = []
    for i, m in enumerate(ne.materials):
        key = m.name if m else None
        first.setdefault(key, i)
        remap.append(first[key])
    if remap != list(range(len(remap))):
        for p in ne.polygons:
            p.material_index = remap[p.material_index]
        for i in reversed(range(len(remap))):
            if remap[i] != i:
                ne.materials.pop(index=i)
    LOG.append("[11] M_NorthEntrance slots -> " + ", ".join(m.name for m in ne.materials if m))


def hh_objects(c=None):
    c = c or bpy.data.collections["HAMBURG_HALL"]
    out = list(c.objects)
    for ch in c.children:
        out += hh_objects(ch)
    return out


def box_uvs():
    """[8] box-projected UVs, 1 unit = 1 m (object-space coordinates x object scale), as Tepper fixes.py."""
    done = set()
    for o in hh_objects():
        if o.type != "MESH" or o.data.name in done:
            continue
        me = o.data
        done.add(me.name)
        s = o.matrix_world.to_scale()
        uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        uv = uvl.data
        for p in me.polygons:
            nx, ny, nz = p.normal
            ax = max(range(3), key=lambda k: abs(p.normal[k]))
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co
                x, y, z = c.x * s.x, c.y * s.y, c.z * s.z
                if ax == 2:
                    uv[li].uv = (x, y if nz > 0 else -y)
                elif ax == 0:
                    uv[li].uv = (y if nx > 0 else -y, z)
                else:
                    uv[li].uv = (-x if ny > 0 else x, z)
    return len(done)


# ------------------------------------------------------------------ run
def build():
    parent = bpy.data.collections["HAMBURG_HALL"]
    c = bpy.data.collections.get(COLL)
    if c is None:
        c = bpy.data.collections.new(COLL)
        parent.children.link(c)
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    massing_material_edits()
    wb = WB(); stair(wb); filler(wb); emit_w("FIX_PlazaStair", wb)
    wb = WB(); deck_steps(wb); planter(wb); emit_w("FIX_PlazaSteps_Planter", wb)
    wb = WB(); deck_guards(wb); emit_w("FIX_PlazaGuards", wb)
    wb = WB(); panel_joints(wb); emit_w("FIX_AuditoriumJoints", wb)
    wb = WB(); sw_structure(wb); emit_w("FIX_SW_CourtStructure", wb)
    for o in c.objects:
        for p in o.data.polygons:
            p.use_smooth = False
    LOG.append(f"[8] UVs on {box_uvs()} mesh datablocks")
    dg = bpy.context.evaluated_depsgraph_get()
    tot = 0
    for o in hh_objects():
        if o.type == "MESH" and not o.hide_render:
            e = o.evaluated_get(dg)
            tot += sum(len(p.vertices) - 2 for p in e.data.polygons)
    LOG.append(f"TOTAL_TRIS {tot}")


build()
for line in LOG:
    print("FIX", line)
bpy.ops.wm.save_mainfile()
