# TCS Hall facades + roofs (CMU Sim). Re-runnable:
#   blender -b blender/tcs_hall.blend --python blender/reference/tcs_hall/src/facades.py
# 1. re-execs massing.py (rebuilds TCS_HALL_MASSING from the lidar lines), 2. applies the massing edits
# (0.30 m inset of the skinned faces, canopy split into slab + set-back L5 storey), 3. rebuilds the facade
# child collections, 4. runs the lidar check and saves.
#
# Imagery (Street View Nov 2024: 4648 Forbes h0/h20, 4650 Forbes bridge h320, 4621 Forbes h60, 4634 Filmore h180):
#   Forbes:  SW glass box (dark-framed curtain wall, L2-L4) over a recessed storefront with round concrete columns,
#            a grey stone-tile pier carrying the "Carnegie Mellon University / TCS HALL" sign, a glass stack at the SE.
#   East:    white panels with narrow dark-framed windows staggered half a bay per floor ("checkerboard"),
#            glass bays with floor slabs, glass base, white canopy fascia above a set-back glass L5.
#   West:    white-framed module strip with a regular grid of deep slot windows over a dark glass L1;
#            dark-brick piers with glass slots; dark glass top-storey box; flat cantilevered entrance canopy.
#   North:   buff brick with staggered punched windows, dark brick NW/NE piers, corrugated light/dark roof screen
#            under a white cap; low dark-brick garage block with an open garage, louvre and ribbon windows.
# Pass 4 (review fixes, see REVIEW.md "Fixes after review"): SE corner re-surveyed (4650 Forbes h310 pitch 15,
#   Nov 2024: grey pier runs to the corner, notch E face = white panels with tall staggered windows over an L1
#   storefront, notch S face = recessed glass bay with flush slab lines between white fins, no balconies);
#   porch sills raised to the plaza; warm brown brick on the north side; tapered canopy fascia with a low upturn
#   at the SW prow; text sign; NW retaining wall + planter + rail to Filmore; box-projected UVs (1 unit = 1 m).
# Wall frame (as Tepper): u along p0->p1, w outward (right of p0->p1 seen from above), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "tcs_hall", "TCS_HALL"
SRC = ROOT + "/blender/reference/tcs_hall/src/"

exec(open(SRC + "massing.py").read(), {"__name__": "__v__"})          # fresh massing (no verify / save)

D = 0.30                                   # skin depth = massing inset = window reveal
FL = dict(L1=2.2, L2=6.2, L3=10.1, L4=14.1, L5=18.05)
PAR = 18.45                                # parapet top over the 18.05 roofs (coping included)
Z_LOW, Z_LOWPAR = 6.45, 7.12
Z_SLAB = 22.30                             # underside of the roof canopy (fascia 22.30-23.22)

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


# ------------------------------------------------------------------ materials
def mat(name, rgb, rough, metal=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, alpha)
    m.roughness, m.metallic = rough, metal
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except AttributeError:
            m.blend_method = "BLEND"
    return m


mat("MAT_Glass", (0.08, 0.10, 0.13), 0.06, 0.3)                 # dark punched-window / L1 glass
mat("MAT_GlassLight", (0.36, 0.47, 0.50), 0.05, 0.35)           # reflective blue-green curtain-wall glass
mat("MAT_SpandrelGlass", (0.17, 0.19, 0.21), 0.2, 0.2)          # opaque dark spandrels in the curtain walls
mat("MAT_GlassRail", (0.45, 0.56, 0.60), 0.05, 0.2, alpha=0.3)
mat("MAT_WhitePanel", (0.86, 0.85, 0.81), 0.55)                 # east / west-strip light terracotta panels
mat("MAT_BuffBrick", (0.74, 0.65, 0.50), 0.85)                  # north face buff brick
mat("MAT_DarkBrick", (0.17, 0.15, 0.15), 0.85)                  # charcoal brick: SW diagonal pier + porch faces
mat("MAT_BrownBrick", (0.20, 0.10, 0.07), 0.85)                 # warm chocolate brick: low block + N/NW piers (4634 Filmore)
mat("MAT_SiteConcrete", (0.58, 0.57, 0.54), 0.9)                # board-formed retaining wall / planter (Filmore)
mat("MAT_Planting", (0.22, 0.20, 0.12), 0.95)                   # planter soil + shrubs
mat("MAT_GreyTile", (0.40, 0.41, 0.39), 0.7)                    # grey stone-tile pier on Forbes / SE
mat("MAT_MullionDark", (0.15, 0.16, 0.17), 0.35, 0.6)           # dark anodised frames, soffit bands
mat("MAT_DarkPanel", (0.22, 0.23, 0.24), 0.5, 0.3)              # metal panels above/below punched windows
mat("MAT_WhiteMetal", (0.88, 0.88, 0.86), 0.35, 0.2)            # canopy fascia + soffit, roof-screen cap
mat("MAT_ScreenLight", (0.72, 0.74, 0.75), 0.4, 0.5)            # corrugated roof screen, light panels
mat("MAT_ScreenDark", (0.38, 0.40, 0.42), 0.4, 0.5)             # corrugated roof screen, dark panels
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.85)                   # columns, base walls, balcony slabs
mat("MAT_Void", (0.035, 0.035, 0.04), 0.9)                      # garage opening interior
mat("MAT_Louvre", (0.30, 0.31, 0.32), 0.5, 0.5)
mat("MAT_SignLetters", (0.85, 0.86, 0.87), 0.3, 0.8)
for n in ("MAT_MetalPanel", "MAT_RoofMembrane", "MAT_Terracotta"):
    assert n in bpy.data.materials, n


# ------------------------------------------------------------------ mesh builder (wall-local coords)
def V(u, w, z):
    return Vector((u, -w, z))


class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [V(*p) for p in pts]
        N = V(*nrm)
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def cyl(s, u, w, r, z0, z1, m, seg=12, cap=False, capm=None):
        pts = [(u + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            a, b = pts[i], pts[(i + 1) % seg]
            mid = ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - w)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        if cap:
            s.face([(p[0], p[1], z1) for p in pts], (0, 0, 1), capm or m)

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
        return me


class Wall:
    def __init__(s, name, p0, p1):
        s.name = name
        s.p0 = Vector((p0[0], p0[1], 0.0))
        s.p1 = Vector((p1[0], p1[1], 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb = MB()
        s.holes = []

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def ground(s, u0=0.0, u1=None, w=1.2, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int((u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))


COLLS = {}


def coll(name):
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[TOP].children.link(c)
        COLLS[name] = c
    return COLLS[name]


def emit(wall, mb, suffix, cname):
    if not mb.f:
        return None
    name = f"F_{wall.name}_{suffix}"
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    ob.matrix_world = wall.M
    return ob


# ------------------------------------------------------------------ elements
def skin(mb, ua, ub, z0, z1, holes, m, roof=None, coping="MAT_MetalPanel", end_caps=(False, False)):
    """Masonry / panel skin, outer face at w=0, D thick, rectangular holes (u0,u1,za,zb) with D-deep reveals."""
    H = [(max(h[0], ua), min(h[1], ub), max(h[2], z0), min(h[3], z1)) for h in holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
    for (a, b, za, zb) in H:
        if a > ua + 1e-4:
            mb.face([(a, 0, za), (a, -D, za), (a, -D, zb), (a, 0, zb)], (1, 0, 0), m)
        if b < ub - 1e-4:
            mb.face([(b, 0, za), (b, -D, za), (b, -D, zb), (b, 0, zb)], (-1, 0, 0), m)
        if zb < z1 - 1e-4:
            mb.face([(a, 0, zb), (b, 0, zb), (b, -D, zb), (a, -D, zb)], (0, 0, -1), m)
        if za > z0 + 1e-4:
            mb.face([(a, 0, za), (b, 0, za), (b, -D, za), (a, -D, za)], (0, 0, 1), m)
    if roof is not None and z1 > roof:
        mb.rect_w(ua, ub, roof, z1, -D, -1, m)
    if coping:
        mb.box(ua, ub, -D - 0.03, 0.04, z1, z1 + 0.06, coping, "FBT")
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -D, z0), (ua, -D, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -D, z0), (ub, -D, z1), (ub, 0, z1)], (1, 0, 0), m)


def cw(mb, u0, u1, z0, z1, g=-0.15, sp=1.5, trans=(), spand=(), gm="MAT_GlassLight", mm="MAT_MullionDark",
       md=0.15, mw=0.07, glass=True, frame=0.0):
    """Curtain wall: glass plane at w=g, vertical mullions about every sp, transoms, proud spandrel bands
    (za, zb, material) and an optional frame border `frame` wide standing out to w=0."""
    if glass:
        mb.rect_w(u0, u1, z0, z1, g, 1, gm)
    n = max(1, round((u1 - u0) / sp))
    for i in range(n + 1):
        x = u0 + (u1 - u0) * i / n
        mb.box(max(u0, x - mw / 2), min(u1, x + mw / 2), g, g + md, z0, z1, mm, "FLR")
    for t in trans:
        mb.box(u0, u1, g, g + md * 0.8, t - 0.04, t + 0.04, mm, "FTD")
    for za, zb, m in spand:
        mb.box(u0, u1, g, 0.04, za, zb, m, "FTD")
    if frame:
        mb.box(u0, u0 + frame, g, 0.04, z0, z1, mm, "FLR")
        mb.box(u1 - frame, u1, g, 0.04, z0, z1, mm, "FLR")


def rail(mb, u0, u1, w, zb, h=1.07):
    mb.rect_w(u0, u1, zb + 0.10, zb + h - 0.05, w, 1, "MAT_GlassRail")
    mb.box(u0, u1, w - 0.03, w + 0.03, zb + h - 0.05, zb + h, "MAT_MullionDark", "FBT")


def door(mb, u0, u1, zb, h=2.75):
    """Glass door pair in a dark frame, standing just proud of a storefront at w=g."""
    mb.box(u0, u1, -0.15, 0.02, zb + h, zb + h + 0.12, "MAT_MullionDark", "FTD")
    for x in (u0, (u0 + u1) / 2, u1):
        mb.box(x - 0.06, x + 0.06, -0.15, 0.02, zb, zb + h, "MAT_MullionDark", "FLR")
    mb.box(u0, u1, -0.15, -0.05, zb + 1.0, zb + 1.06, "MAT_MullionDark", "FTD")      # push bars


# --- window module: opening W x H, dark panel head + sill bands, glass between; arrayed per row
def win_module(W, H, band=0.35):
    key = f"FM_Win_{W:.2f}x{H:.2f}_{band:.2f}"
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    mb = MB()
    g = -0.18
    if band:
        mb.rect_w(0, W, 0, band, g + 0.02, 1, "MAT_DarkPanel")
        mb.rect_w(0, W, H - band, H, g + 0.02, 1, "MAT_DarkPanel")
    mb.rect_w(0, W, band, H - band, g, 1, "MAT_Glass")
    mw, md = 0.05, 0.08
    mb.box(0, mw, g, g + md, 0, H, "MAT_MullionDark", "FR")
    mb.box(W - mw, W, g, g + md, 0, H, "MAT_MullionDark", "FL")
    if W > 1.3:
        mb.box(W / 2 - mw / 2, W / 2 + mw / 2, g, g + md, band, H - band, "MAT_MullionDark", "FLR")
    mb.box(0, W, g, g + md, band - 0.03, band + 0.03, "MAT_MullionDark", "FTD")
    mb.box(0, W, g, g + md, H - band - 0.03, H - band + 0.03, "MAT_MullionDark", "FTD")
    mb.box(0, W, -0.22, 0.04, -0.04, 0.02, "MAT_MullionDark", "FT")                 # metal sill
    return mb.mesh(key)


def win_row(wall, cname, u0, n, step, zs, W, H, band=0.35):
    """n windows from u0 every `step` (Array modifier on shared module data); returns their holes."""
    me = win_module(W, H, band)
    ob = bpy.data.objects.new(f"F_{wall.name}_win_{u0:.1f}_{zs:.1f}", me)
    coll(cname).objects.link(ob)
    ob.matrix_world = wall.M @ Matrix.Translation(V(u0, 0, zs))
    if n > 1:
        a = ob.modifiers.new("Array", "ARRAY")
        a.count = n
        a.use_relative_offset = False
        a.use_constant_offset = True
        a.constant_offset_displace = (step, 0, 0)
    return [(u0 + k * step, u0 + k * step + W, zs, zs + H) for k in range(n)]


def windows(wall, cname, u0, u1, floors, bay, W, H, sill=0.35, stagger=True, phase=0.0, band=0.35):
    """Punched windows: one per bay; with stagger, alternate floors shift half a bay (the checkerboard)."""
    holes = []
    for i, f in enumerate(floors):
        off = phase + ((i % 2) * bay / 2 if stagger else 0.0)
        first = u0 + off + (bay - W) / 2
        while first - bay >= u0 - 1e-6:
            first -= bay
        while first < u0 + 0.25:
            first += bay
        n = int((u1 - 0.25 - W - first) / bay + 1e-6) + 1
        if n > 0:
            holes += win_row(wall, cname, first, n, bay, FL[f] + sill if isinstance(f, str) else f + sill, W, H, band)
    return holes


# ------------------------------------------------------------------ massing edits
MC = bpy.data.collections["TCS_HALL_MASSING"]
M = {o.name: o for o in MC.objects}


def top_ring(ob):
    me = ob.data
    top = max(me.polygons, key=lambda p: (p.normal.z, p.center.z))
    return [me.vertices[i].co.xy.copy() for i in top.vertices]


def offset_ring(xy, offs):
    """CCW ring, edge i = xy[i]->xy[i+1] moved inward by offs[i]."""
    n = len(xy)

    def line(i):
        p, q = xy[i], xy[(i + 1) % n]
        t = (q - p).normalized()
        nn = Vector((t.y, -t.x))
        return nn, nn.dot(p) - offs[i]

    out = []
    for k in range(n):
        n1, c1 = line((k - 1) % n)
        n2, c2 = line(k)
        det = n1.x * n2.y - n1.y * n2.x
        if abs(det) < 1e-6:
            out.append(xy[k] - n2 * offs[k])
        else:
            out.append(Vector(((c1 * n2.y - c2 * n1.y) / det, (n1.x * c2 - n2.x * c1) / det)))
    return out


def ccw(xy):
    a = sum(xy[i - 1].x * xy[i].y - xy[i].x * xy[i - 1].y for i in range(len(xy)))
    return xy if a > 0 else xy[::-1]


def inset_object(ob, offs_by_start):
    """offs_by_start: {(x, y) of edge start: d}; others 0."""
    xy = ccw(top_ring(ob))
    offs = [0.0] * len(xy)
    for (sx, sy), d in offs_by_start.items():
        k = min(range(len(xy)), key=lambda i: (xy[i] - Vector((sx, sy))).length)
        assert (xy[k] - Vector((sx, sy))).length < 0.08, (ob.name, sx, sy)
        offs[k] = d
    new = offset_ring(xy, offs)
    for v in ob.data.vertices:
        k = min(range(len(xy)), key=lambda i: (xy[i] - v.co.xy).length)
        v.co.x, v.co.y = new[k].x, new[k].y
    ob.data.update()
    return xy, new


def prism(name, ring, z0, z1, side, top="MAT_RoofMembrane", cname="TCS_HALL_MASSING"):
    bm = bmesh.new()
    b = [bm.verts.new((p[0], p[1], z0)) for p in ring]
    t = [bm.verts.new((p[0], p[1], z1)) for p in ring]
    fb = bm.faces.new(b[::-1])
    ft = bm.faces.new(t)
    n = len(ring)
    for i in range(n):
        bm.faces.new((b[i], b[(i + 1) % n], t[(i + 1) % n], t[i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[side])
    me.materials.append(bpy.data.materials[top])
    for p in me.polygons:
        p.material_index = 1 if p.normal.z > 0.9 else 0
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = z0, z1
    bpy.data.collections[cname].objects.link(ob)
    return ob


# body: every vertical face gets a skin or curtain wall, so the whole ring moves in by D
BODY = [tuple(p) for p in ccw(top_ring(M["M_Body_L1_L4"]))]
inset_object(M["M_Body_L1_L4"], {p: D for p in BODY})
M["M_Body_L1_L4"].data.materials[0] = bpy.data.materials["MAT_DarkBrick"]     # (hidden behind the skins)

# recessed storefront (imagery): under the SW glass box + Forbes face the ground floor sits ~2 m behind the
# column line / dark soffit band. Boolean-cut L1 (2.2 -> 5.7) out of the body along Forbes and the south part
# of the SW diagonal. Roof and plan outline are untouched.
REC, REC_Z = 2.0, (FL["L1"], 5.7)


def _isect(p, d, q, e):
    den = d.x * e.y - d.y * e.x
    t = ((q.x - p.x) * e.y - (q.y - p.y) * e.x) / den
    return p + d * t


def _recess_cutter():
    a0, c, b1 = Vector((-150.14, -29.16)), Vector((-146.77, -43.85)), Vector((-132.13, -43.85))
    td, tf = (c - a0).normalized(), (b1 - c).normalized()
    nd, nf = Vector((td.y, -td.x)), Vector((tf.y, -tf.x))
    ring = []
    for wv in (1.0, -REC):
        pd = a0 + nd * wv
        pf = c + nf * wv
        ring.append((a0 + td * 4.6 + nd * wv, _isect(pd, td, pf, tf), c + tf * 14.2 + nf * wv))
    outer, inner = ring
    pts = [outer[0], outer[1], outer[2], inner[2], inner[1], inner[0]]
    ob = prism("CUT_Recess", [tuple(p) for p in pts], REC_Z[0], REC_Z[1], "MAT_Concrete", top="MAT_Concrete")
    return ob


cut = _recess_cutter()
body = M["M_Body_L1_L4"]
mod = body.modifiers.new("Recess", "BOOLEAN")
mod.operation, mod.object, mod.solver = "DIFFERENCE", cut, "EXACT"
try:
    mod.material_mode = "TRANSFER"
except AttributeError:
    pass
_dg = bpy.context.evaluated_depsgraph_get()
_new = bpy.data.meshes.new_from_object(body.evaluated_get(_dg))
body.modifiers.clear()
_old = body.data
body.data = _new
_old_name = _old.name
bpy.data.meshes.remove(_old)
_new.name = _old_name
bpy.data.objects.remove(cut, do_unlink=True)

# low block: N, W, E faces skinned (S face is inside the body)
LB = [tuple(p) for p in ccw(top_ring(M["M_LowBlock_North"]))]
lb_n = min(LB, key=lambda p: (p[0] - -130.87) ** 2 + (p[1] - 27.64) ** 2)
lb_w = min(LB, key=lambda p: (p[0] - -159.45) ** 2 + (p[1] - 26.45) ** 2)
lb_e = min(LB, key=lambda p: (p[0] - -130.03) ** 2 + (p[1] - 7.56) ** 2)
inset_object(M["M_LowBlock_North"], {lb_n: D, lb_w: D, lb_e: D})
M["M_LowBlock_North"].data.materials[0] = bpy.data.materials["MAT_BrownBrick"]

# roof canopy: the lidar outline becomes a 0.92 m slab (white fascia + soffit); the L5 storey under it is set back
can = M["M_Top_Canopy"]
CAN = [tuple(p) for p in ccw(top_ring(can))]
for v in can.data.vertices:
    if v.co.z < Z_SLAB:
        v.co.z = Z_SLAB
can.data.materials[0] = bpy.data.materials["MAT_WhiteMetal"]
can["z_base"] = Z_SLAB
# setbacks from the canopy edge (imagery: deepest on the S / SW, about 1 m on the east; W and N edges are internal)
SETBACK = {(-150.21, -31.47): 2.0, (-147.73, -41.97): 2.5, (-132.63, -36.16): 1.6, (-130.99, -15.0): 1.0,
           (-131.65, 0.79): 0.0, (-151.53, -0.05): 0.0}
offs = []
for p in CAN:
    k = min(SETBACK, key=lambda s: (s[0] - p[0]) ** 2 + (s[1] - p[1]) ** 2)
    offs.append(SETBACK[k])
L5 = offset_ring([Vector(p) for p in CAN], offs)
prism("M_Top_L5", [tuple(p) for p in L5], FL["L5"], Z_SLAB - 0.01, "MAT_GlassLight")


def taper_canopy():
    """Review defect 8: thin white fascia (0.30 m) on the outer (set-back) edges with a soffit sloping up from the
    L5 head (22.30); a knife-edge prow at the SW corner, top lifted 0.15 m (DSM 23.33-23.37 there, so not the 0.6 m
    the review guessed). The 23.22 roof plane and the internal W / N edges (full 0.92 m) are unchanged."""
    n = len(CAN)
    Z_TOP, Z_EDGE = 23.22, 22.92
    sw = min(range(n), key=lambda k: (CAN[k][0] + 147.73) ** 2 + (CAN[k][1] + 41.97) ** 2)
    zt, zb = [], []
    for k in range(n):
        ext = offs[k] > 0 and offs[k - 1] > 0
        zt.append(Z_TOP + (0.15 if k == sw else 0.0))
        zb.append((Z_TOP if k == sw else Z_EDGE) if ext else Z_SLAB)
    vs = ([(CAN[k][0], CAN[k][1], zt[k]) for k in range(n)] + [(CAN[k][0], CAN[k][1], zb[k]) for k in range(n)]
          + [(L5[k].x, L5[k].y, Z_SLAB) for k in range(n)])
    T, B, I = list(range(n)), list(range(n, 2 * n)), list(range(2 * n, 3 * n))
    fs, ms = [tuple(T)], [1]
    for i in range(n):
        j = (i + 1) % n
        fs.append((B[i], B[j], T[j], T[i]))
        ms.append(0)
        if offs[i] > 0:
            fs.append((I[i], I[j], B[j], B[i]))
            ms.append(0)
    fs.append(tuple(I[::-1]))
    ms.append(0)
    me = bpy.data.meshes.new("M_Top_Canopy_taper")
    me.from_pydata(vs, [], fs)
    me.materials.append(bpy.data.materials["MAT_WhiteMetal"])
    me.materials.append(bpy.data.materials["MAT_RoofMembrane"])
    for p, mi in zip(me.polygons, ms):
        p.material_index = mi
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    old = can.data
    can.data = me
    bpy.data.meshes.remove(old)
    me.name = "M_Top_Canopy"
    return [(round(CAN[k][0], 2), round(CAN[k][1], 2), round(zt[k], 2), round(zb[k], 2)) for k in range(n)]


print("CANOPY", taper_canopy())

M["M_EntryCanopy_SW"].data.materials[0] = bpy.data.materials["MAT_WhiteMetal"]
M["M_Top_North"].data.materials[0] = bpy.data.materials["MAT_GlassLight"]

# ------------------------------------------------------------------ clear facade collections
FC = ["TCS_HALL_FACADE_SOUTH", "TCS_HALL_FACADE_EAST", "TCS_HALL_FACADE_WEST", "TCS_HALL_FACADE_NORTH",
      "TCS_HALL_ROOF", "TCS_HALL_SIGNS"]
for cn in FC:
    c = coll(cn)
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

# ------------------------------------------------------------------ body walls (ring order, CCW)
P = {round(p[0], 1): p for p in BODY}


def bp(x, y):
    return min(BODY, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)


def W_(name, a, b):
    return Wall(name, bp(*a), bp(*b))


S, E, Wc, N, R = FC[:5]

# ---- Forbes (south): glass box | grey tile pier + sign | glass stack ------------------------------
w = W_("S_Forbes", (-146.77, -43.85), (-132.13, -43.85))
L = w.L
base = min(w.ground(), FL["L1"] - 0.3) - 1.0
U_BOX, U_PIER = 8.8, L          # grey pier runs from the glass box to the SE corner (4650 Forbes h310, Nov 2024)
skin(w.mb, 0, L, base, FL["L1"], [], "MAT_Concrete", coping=None)                          # base below the sidewalk
cw(w.mb, 0, 14.2, FL["L1"], 5.7, g=-REC + 0.02, sp=1.42, trans=(4.9,), gm="MAT_Glass", md=0.12)  # recessed storefront
cw(w.mb, 14.2, L, FL["L1"], 5.7, g=-0.25, sp=1.5, trans=(4.9,), gm="MAT_Glass")
w.mb.box(4.1, 5.9, -REC, -REC + 0.2, FL["L1"] + 2.75, FL["L1"] + 2.87, "MAT_MullionDark", "FTD")
for x in (4.1, 5.0, 5.9):
    w.mb.box(x - 0.06, x + 0.06, -REC, -REC + 0.2, FL["L1"], FL["L1"] + 2.75, "MAT_MullionDark", "FLR")  # door pair
w.mb.box(0, L, -D, 0.35, 5.7, 6.45, "MAT_MullionDark")                                     # dark soffit band
for u in (1.6, 7.2, 13.2):
    w.mb.cyl(u, 0.0, 0.33, FL["L1"], 5.7, "MAT_Concrete", seg=14)                         # round concrete columns
SP_BOX = [(f - 0.25, f + 0.25, "MAT_SpandrelGlass") for f in (FL["L3"], FL["L4"])]
cw(w.mb, 0, U_BOX, 6.45, FL["L5"], sp=1.47, trans=(8.4, 12.3, 16.3), spand=SP_BOX, frame=0.18)
w.mb.box(0, U_BOX, -D, 0.06, FL["L5"], PAR, "MAT_MullionDark", "FTD")                      # box head fascia
skin(w.mb, U_BOX, U_PIER, 6.45, PAR + 0.15, [], "MAT_GreyTile", roof=FL["L5"], coping="MAT_MullionDark",
     end_caps=(True, False))
w.mb.box(U_BOX, U_PIER, -D, 0.0, 6.45, 6.45, "MAT_GreyTile", "D")
rail(w.mb, 0.3, L - 0.3, -0.55, FL["L5"])                                                  # Forbes terrace rail
emit(w, w.mb, "wall", S)


def text_mesh(wall, name, body, u, z, size, w_out=0.0, depth=0.012):
    """Flat filled letters `depth` proud of the wall face (text XY -> wall u / z), converted to a mesh."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = 0.0
    cu.resolution_u = 1
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    coll("TCS_HALL_SIGNS").objects.link(tmp)
    tmp.matrix_world = wall.M @ Matrix.Translation(V(u, w_out + depth, z)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    dg_ = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg_))
    mw = tmp.matrix_world.copy()
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(cu)
    me.name = name
    me.materials.clear()
    me.materials.append(bpy.data.materials["MAT_SignLetters"])
    ob = bpy.data.objects.new(name, me)
    coll("TCS_HALL_SIGNS").objects.link(ob)
    ob.matrix_world = mw
    return ob


ob = text_mesh(w, "SIGN_1", "Carnegie Mellon University", U_BOX + 0.3, 7.32, 0.19)
ob["text"] = "Carnegie Mellon University"
ob = text_mesh(w, "SIGN_2", "TCS HALL", U_BOX + 0.3, 6.80, 0.42)
ob["text"] = "TCS HALL"

# ---- SW diagonal: dark-brick pier with glass slot (north), glass box wraps (south) -----------------
w = W_("SW_Diag", (-150.14, -29.16), (-146.77, -43.85))
L = w.L
U_B = 4.6
base = min(w.ground(), FL["L1"] - 0.3) - 1.0
skin(w.mb, 0, L, base, FL["L1"], [], "MAT_Concrete", coping=None)
cw(w.mb, 0, 4.6, FL["L1"], 5.7, g=-0.25, sp=1.5, trans=(4.9,), gm="MAT_Glass")
cw(w.mb, 4.6, L, FL["L1"], 5.7, g=-REC + 0.02, sp=1.5, trans=(4.9,), gm="MAT_Glass", md=0.12)
door(w.mb, 1.4, 3.2, FL["L1"])
w.mb.box(0, L, -D, 0.35, 5.7, 6.45, "MAT_MullionDark")
w.mb.cyl(L - 4.2, 0.0, 0.33, FL["L1"], 5.7, "MAT_Concrete", seg=14)
cw(w.mb, U_B, L, 6.45, FL["L5"], sp=1.5, trans=(8.4, 12.3, 16.3), spand=SP_BOX, frame=0.18)
w.mb.box(U_B, L, -D, 0.06, FL["L5"], PAR, "MAT_MullionDark", "FTD")
slot = (1.2, 2.6, 6.45, FL["L5"] - 0.3)
cw(w.mb, slot[0], slot[1], slot[2], slot[3], g=-0.2, sp=0.7, trans=(10.1, 14.1), gm="MAT_GlassLight")
skin(w.mb, 0, U_B, 6.45, PAR, [slot], "MAT_DarkBrick", roof=FL["L5"], end_caps=(False, True))
rail(w.mb, 0.3, L - 0.3, -0.55, FL["L5"])
emit(w, w.mb, "wall", S)

# ---- SE notch, east-facing: white panels, tall staggered windows over an L1 storefront ----------
# (4650 Forbes h310 pitch 15, Nov 2024: no projecting balcony slabs at the SE corner)
w = W_("SE_Notch_E", (-132.13, -43.85), (-132.43, -36.58))
L = w.L
base = min(w.ground(), FL["L1"] - 0.3) - 1.0
skin(w.mb, 0, L, base, FL["L1"], [], "MAT_Concrete", coping=None)
cw(w.mb, 0, L, FL["L1"], 6.0, g=-0.25, sp=1.45, trans=(4.9,), gm="MAT_Glass")
w.mb.box(0, L, -D, 0.0, 6.0, 6.0, "MAT_WhitePanel", "D")
w.mb.box(0, L, -0.05, 0.10, 5.75, 6.0, "MAT_WhitePanel", "FTD")                           # frame bottom rail
w.mb.cyl(2.2, 0.0, 0.3, FL["L1"], 5.75, "MAT_Concrete", seg=14)                           # round column
holes = windows(w, S, 0, L, ["L2", "L3", "L4"], 3.6, 1.2, 3.2, phase=0.0, band=0.3)
skin(w.mb, 0, L, 6.0, PAR, holes, "MAT_WhitePanel", roof=FL["L5"])
rail(w.mb, 0.3, L - 0.3, -0.55, FL["L5"])
emit(w, w.mb, "wall", S)

# ---- SE notch, south-facing: recessed glass bay with flush slab lines between white fins -------
w = W_("SE_Notch_S", (-132.43, -36.58), (-127.79, -36.38))
L = w.L
base = w.ground() - 1.0
zg0 = max(base, -2.0)
FIN = 0.5
if zg0 > base:
    skin(w.mb, FIN, L - FIN, base, zg0, [], "MAT_Concrete", coping=None)
cw(w.mb, FIN, L - FIN, zg0, 6.0, g=-0.25, sp=1.5, trans=(FL["L1"], 4.9), gm="MAT_Glass")
cw(w.mb, FIN, L - FIN, 6.0, FL["L5"] - 0.35, g=-0.45, sp=1.25, trans=(8.0, 12.0, 16.0), gm="MAT_GlassLight",
   spand=[(f - 0.30, f + 0.12, "MAT_SpandrelGlass") for f in (FL["L3"], FL["L4"])])
skin(w.mb, 0, FIN, base, PAR, [], "MAT_WhitePanel", roof=FL["L5"], end_caps=(False, True))
skin(w.mb, L - FIN, L, base, PAR, [], "MAT_WhitePanel", roof=FL["L5"], end_caps=(True, False))
skin(w.mb, FIN, L - FIN, FL["L5"] - 0.35, PAR, [], "MAT_WhitePanel", roof=FL["L5"])
w.mb.box(FIN, L - FIN, -D, 0.0, FL["L5"] - 0.35, FL["L5"] - 0.35, "MAT_WhitePanel", "D")
w.mb.box(FIN, L - FIN, -0.45, 0.0, 5.8, 6.0, "MAT_WhitePanel", "FTD")                     # L2 floor band
rail(w.mb, 0.3, L - 0.3, -0.55, FL["L5"])
emit(w, w.mb, "wall", S)

# ---- East (Junction Hollow): white panels, staggered windows, glass bays, glazed base -------------
w = W_("E_Main", (-127.79, -36.38), (-130.07, 18.17))
L = w.L
base = w.ground() - 1.0
BAYS = [(8.6, 13.6), (34.4, 40.4)]          # glass bays: imagery (S) and the lidar 1 m recess (N, y -2..+4)
holes = []
segs, u = [], 0.0
for a, b in BAYS:
    segs.append((u, a))
    u = b
segs.append((u, L))
for i, (a, b) in enumerate(segs):
    holes += windows(w, E, a, b, ["L2", "L3", "L4"], 2.9, 1.0, 3.1, phase=0.4 + 0.3 * i)
for a, b in BAYS:
    holes.append((a, b, 6.0, FL["L5"] - 0.2))
    cw(w.mb, a, b, 6.0, FL["L5"] - 0.2, g=-0.25, sp=1.25, trans=(9.4, 13.3), gm="MAT_GlassLight",
       spand=[(f - 0.3, f + 0.1, "MAT_SpandrelGlass") for f in (FL["L3"], FL["L4"])])
    for f in (FL["L3"], FL["L4"]):
        w.mb.box(a, b, -0.25, 0.6, f - 0.22, f, "MAT_Concrete")
        rail(w.mb, a + 0.05, b - 0.05, 0.55, f)
holes.append((0, L, base, 5.8))
skin(w.mb, 0, L, 5.8, PAR, holes, "MAT_WhitePanel", roof=FL["L5"])
w.mb.box(0, L, -D, 0.0, 5.8, 5.8, "MAT_WhitePanel", "D")
skin(w.mb, 0, L, base, -2.0, [], "MAT_Concrete", coping=None)
cw(w.mb, 0, L, -2.0, 5.8, g=-0.25, sp=1.5, trans=(FL["L1"] - 0.3, FL["L1"] + 0.1), gm="MAT_Glass",
   spand=[(FL["L1"] - 0.3, FL["L1"] + 0.3, "MAT_SpandrelGlass")])
for k in range(1, 9):
    w.mb.box(k * L / 9 - 0.2, k * L / 9 + 0.2, -0.05, 0.25, base, 5.8, "MAT_Concrete")    # base piers
rail(w.mb, 0.3, L - 0.3, -0.55, FL["L5"])
emit(w, w.mb, "wall", E)

# ---- North (Filmore): buff brick, staggered windows, dark brick piers --------------------------
w = W_("N_Main", (-130.07, 18.17), (-154.65, 17.14))
L = w.L
U_DK = 19.4
holes = windows(w, N, 1.0, U_DK - 0.3, ["L2", "L3", "L4"], 3.0, 1.45, 3.1, phase=0.2)
slot = (22.4, 23.7, 6.45, FL["L5"] - 0.2)
cw(w.mb, slot[0], slot[1], slot[2], slot[3], g=-0.2, sp=0.65, trans=(10.1, 14.1), gm="MAT_GlassLight")
skin(w.mb, 0, 1.0, Z_LOW, PAR, [], "MAT_BrownBrick", roof=FL["L5"], coping="MAT_MullionDark")
skin(w.mb, 1.0, U_DK, Z_LOW, PAR, holes, "MAT_BuffBrick", roof=FL["L5"], coping="MAT_BuffBrick")
w.mb.box(1.0, U_DK, -0.05, 0.08, PAR - 0.45, PAR - 0.35, "MAT_BuffBrick", "FTD")            # soldier band
skin(w.mb, U_DK, L, Z_LOW, PAR, [slot], "MAT_BrownBrick", roof=FL["L5"], coping="MAT_MullionDark")
emit(w, w.mb, "wall", N)

# ---- NW notch + west face north of the strip: dark brick with a glass slot -----------------------
for nm, a, b, sl in (("NW_Notch_W", (-154.65, 17.14), (-154.49, 13.24), (1.0, 2.6)),
                     ("NW_Notch_N", (-154.49, 13.24), (-158.89, 13.06), None),
                     ("W_North", (-158.89, 13.06), (-158.62, 6.81), (2.2, 3.6))):
    w = W_(nm, a, b)
    hs = []
    if sl:
        hs = [(sl[0], sl[1], Z_LOW + 0.3, FL["L5"] - 0.2)]
        cw(w.mb, sl[0], sl[1], Z_LOW + 0.3, FL["L5"] - 0.2, g=-0.2, sp=0.8, trans=(10.1, 14.1), gm="MAT_GlassLight")
    skin(w.mb, 0, w.L, Z_LOW, PAR, hs, "MAT_BrownBrick", roof=FL["L5"], coping="MAT_MullionDark")
    emit(w, w.mb, "wall", N if "Notch" in nm else Wc)

# ---- West module strip: white frame, regular deep slot windows, dark glass L1 -----------------------
STRIP = [("W_Strip_N", (-158.62, 6.81), (-162.62, 6.65), False),
         ("W_Strip_W", (-162.62, 6.65), (-161.75, -14.1), True),
         ("W_Strip_Slant", (-161.75, -14.1), (-163.13, -24.65), True)]
for nm, a, b, glazed in STRIP:
    w = W_(nm, a, b)
    L = w.L
    if glazed:
        base = min(w.ground(), FL["L1"] - 0.3) - 1.0
        n = max(1, round((L - 0.6) / 1.9))
        step = (L - 0.6) / n
        holes = []
        for f in ("L2", "L3", "L4"):
            holes += win_row(w, Wc, 0.3 + (step - 0.85) / 2, n, step, FL[f] + 0.3, 0.85, 3.0, band=0.25)
        skin(w.mb, 0, L, 6.0, PAR, holes, "MAT_WhitePanel", roof=FL["L5"])
        w.mb.box(0, L, -D, 0.0, 6.0, 6.0, "MAT_WhitePanel", "D")
        w.mb.box(0, L, -0.05, 0.12, 5.75, 6.0, "MAT_WhitePanel", "FTD")                   # frame bottom rail
        skin(w.mb, 0, L, base, FL["L1"] - 0.1, [], "MAT_Concrete", coping=None)
        cw(w.mb, 0, L, FL["L1"] - 0.1, 6.0, g=-0.25, sp=1.6, trans=(4.9,), gm="MAT_Glass")
    else:
        skin(w.mb, 0, L, Z_LOW, PAR, [], "MAT_WhitePanel", roof=FL["L5"])
    emit(w, w.mb, "wall", Wc)

# ---- collaboration porch under the entrance canopy: two-storey glass, dark / white above ---------
PORCH = [("W_Porch_S_Strip", (-163.13, -24.65), (-157.32, -24.41), "MAT_WhitePanel"),
         ("W_Porch_W", (-157.32, -24.41), (-157.1, -29.45), "MAT_DarkBrick"),
         ("W_Porch_S", (-157.1, -29.45), (-150.14, -29.16), "MAT_DarkBrick")]
for nm, a, b, m in PORCH:
    w = W_(nm, a, b)
    L = w.L
    base = min(w.ground(), FL["L1"] - 0.3) - 1.0
    zs = round(max(FL["L1"] - 0.1, w.ground(w=1.5, fn=max) + 0.03), 2)      # sill on the plaza (review defect 2)
    print("PORCH_SILL", nm, zs)
    skin(w.mb, 0, L, base, zs, [], "MAT_Concrete", coping=None)
    cw(w.mb, 0, L, zs, 9.55, g=-0.25, sp=1.45, trans=(4.9, FL["L2"], 8.0), gm="MAT_GlassLight",
       spand=[(FL["L2"] - 0.2, FL["L2"] + 0.25, "MAT_SpandrelGlass")], frame=0.12)
    if nm == "W_Porch_S":
        door(w.mb, 2.6, 4.4, zs)
    if nm == "W_Porch_W":
        door(w.mb, 1.6, 3.4, zs)
    if m == "MAT_WhitePanel":
        holes = windows(w, Wc, 0, L, ["L3", "L4"], 2.9, 0.85, 3.0, stagger=False, phase=0.0, band=0.25)
    else:
        holes = [(0.7, 2.1, 10.0, FL["L5"] - 0.2)] if nm == "W_Porch_S" else []
        for h in holes:
            cw(w.mb, h[0], h[1], h[2], h[3], g=-0.2, sp=0.7, trans=(14.1,), gm="MAT_GlassLight")
    skin(w.mb, 0, L, 9.55, PAR, holes, m, roof=FL["L5"], coping="MAT_MullionDark")
    w.mb.box(0, L, -D, 0.0, 9.55, 9.55, m, "D")
    emit(w, w.mb, "wall", Wc)

# entrance canopy column (one slender steel column at the outer corner)
cm = MB()
cm.cyl(0, 0, 0.14, gz(-163.3, -32.1), 9.55, "MAT_WhiteMetal", seg=10)
ob = bpy.data.objects.new("F_EntryCanopy_Column", cm.mesh("F_EntryCanopy_Column"))
ob.location = (-163.3, -32.1, 0)
coll(Wc).objects.link(ob)

# ---- Low north block (garage / loading): dark brick, open garage, louvre, ribbon windows --------
lbr = ccw(top_ring(M["M_LowBlock_North"]))          # inset ring; walls on the original (lidar) lines
w = Wall("LB_North", (-130.87, 27.64), (-159.45, 26.45))
L = w.L
zg = w.ground(w=1.5)
zgm = w.ground(w=1.5, fn=lambda it: (lambda l: l[len(l) // 2])(sorted(it)))
base = zg - 1.0
g_gar = w.ground(11.1, 18.1, w=1.5, fn=max)
holes = [(11.1, 18.1, g_gar, g_gar + 3.9),             # open garage entrance
         (23.6, 26.9, g_gar + 0.3, g_gar + 3.4),       # louvre
         (11.2, 24.3, g_gar + 5.7, g_gar + 7.9),       # upper ribbon over the garage
         (1.4, 6.3, g_gar + 5.7, g_gar + 7.9)]         # upper window, east end
skin(w.mb, 0, L, base, Z_LOWPAR, holes, "MAT_BrownBrick", roof=Z_LOW, coping="MAT_MullionDark")
w.mb.rect_w(11.1, 18.1, g_gar, g_gar + 3.9, -3.5, 1, "MAT_Void")
w.mb.face([(11.1, -D, g_gar), (11.1, -3.5, g_gar), (11.1, -3.5, g_gar + 3.9), (11.1, -D, g_gar + 3.9)], (1, 0, 0), "MAT_BrownBrick")
w.mb.face([(18.1, -D, g_gar), (18.1, -3.5, g_gar), (18.1, -3.5, g_gar + 3.9), (18.1, -D, g_gar + 3.9)], (-1, 0, 0), "MAT_BrownBrick")
w.mb.face([(11.1, -D, g_gar + 3.9), (18.1, -D, g_gar + 3.9), (18.1, -3.5, g_gar + 3.9), (11.1, -3.5, g_gar + 3.9)], (0, 0, -1), "MAT_Concrete")
w.mb.rect_w(23.6, 26.9, g_gar + 0.3, g_gar + 3.4, -0.25, 1, "MAT_Void")
for k in range(12):
    z = g_gar + 0.45 + k * 0.25
    w.mb.box(23.6, 26.9, -0.25, -0.05, z, z + 0.1, "MAT_Louvre", "FTD")
for a, b in ((11.2, 24.3), (1.4, 6.3)):
    cw(w.mb, a, b, g_gar + 5.7, g_gar + 7.9, g=-0.2, sp=1.3, gm="MAT_Glass", md=0.12)
w.mb.box(24.3, L, -0.02, 0.03, g_gar + 4.6, Z_LOW + 0.2, "MAT_DarkPanel", "FTDLR")         # dark metal panel, NW
for x in (10.6, 18.6):
    w.mb.cyl(x, 0.6, 0.1, zgm, zgm + 1.0, "MAT_Concrete", seg=8)                              # bollards
emit(w, w.mb, "wall", N)
for nm, a, b in (("LB_West", (-159.45, 26.45), (-158.61, 6.36)), ("LB_East", (-130.03, 7.56), (-130.87, 27.64))):
    w = Wall(nm, a, b)
    L = w.L
    base = w.ground(w=1.5) - 1.0
    gd = w.ground(2.0, 4.0, w=1.5, fn=max) if nm == "LB_West" else w.ground(L - 5, L - 3, w=1.5, fn=max)
    du = 2.2 if nm == "LB_West" else L - 4.8
    holes = [(du, du + 1.8, gd, gd + 2.5)]
    if nm == "LB_East":
        holes.append((3.0, L - 7.0, gd + 5.7, gd + 7.9))
        cw(w.mb, 3.0, L - 7.0, gd + 5.7, gd + 7.9, g=-0.2, sp=1.3, gm="MAT_Glass", md=0.12)
    w.mb.rect_w(du, du + 1.8, gd, gd + 2.5, -0.2, 1, "MAT_DarkPanel")                          # service door
    skin(w.mb, 0, L, base, Z_LOWPAR, holes, "MAT_BrownBrick", roof=Z_LOW, coping="MAT_MullionDark")
    emit(w, w.mb, "wall", N)

# ------------------------------------------------------------------ L5 + roof
# set-back L5 storey: mullions on its outer faces (light glass is the massing face)
for i in range(len(L5)):
    a, b = L5[i], L5[(i + 1) % len(L5)]
    if offs[i] == 0:
        continue
    w = Wall(f"L5_{i}", a, b)
    cw(w.mb, 0, w.L, FL["L5"], Z_SLAB, g=0.0, sp=1.5, glass=False, md=0.10, trans=(FL["L5"] + 0.12,))
    emit(w, w.mb, "mullions", R)

# canopy: the tapered fascia / sloped soffit is built into M_Top_Canopy (taper_canopy); no separate lip

# top-storey west box (22.35): dark glass with dark mullions + fascia/parapet to 22.85
TW = ccw(top_ring(M["M_Top_West"]))
for i in range(len(TW)):
    a, b = TW[i], TW[(i + 1) % len(TW)]
    w = Wall(f"TopWest_{i}", a, b)
    if w.n.x > 0.8:          # east edge is internal (canopy / north roof)
        continue
    cw(w.mb, 0, w.L, FL["L5"], 22.35, g=0.0, sp=1.5, glass=False, md=0.12, trans=(FL["L5"] + 0.15, 20.2))
    w.mb.box(0, w.L, -0.3, 0.08, 22.05, 22.85, "MAT_MullionDark", "FBT")
    emit(w, w.mb, "wall", Wc)

# east face of the north L5 (behind the 2 m terrace): mullions on the light glass
w = Wall("TopNorth_E", (-131.65, 0.79), (-132.37, 18.07))
cw(w.mb, 0, w.L, FL["L5"], 22.1, g=0.0, sp=1.5, glass=False, md=0.10)
emit(w, w.mb, "mullions", R)

# roof screen: corrugated light / dark panels under a white cap on the north frame band
for nm, a, b in (("Screen_N", (-132.37, 18.07), (-154.65, 17.14)), ("Screen_W", (-154.65, 17.14), (-154.49, 13.24)),
                 ("Screen_E", (-131.65, 0.79), (-132.27, 15.57))):
    w = Wall(nm, a, b)
    z0 = PAR if nm != "Screen_E" else 22.1
    n = max(1, round(w.L / 2.8))
    for k in range(n):
        m = "MAT_ScreenLight" if k % 2 == 0 else "MAT_ScreenDark"
        u0, u1 = w.L * k / n, w.L * (k + 1) / n
        w.mb.box(u0, u1, 0.0, 0.05, z0, 22.85, m, "FLR")
        for r in range(int((u1 - u0) / 0.35)):
            x = u0 + 0.17 + r * 0.35
            w.mb.box(x, x + 0.08, 0.05, 0.09, z0, 22.85, m, "FLR")                        # corrugation ribs
    w.mb.box(0, w.L, -0.2, 0.2, 22.85, 23.30, "MAT_WhiteMetal", "FTD")
    emit(w, w.mb, "screen", R)

# rooftop mech: chiller fan decks (shared fan mesh), AHU louvres
fan = MB()
fan.cyl(0, 0, 0.62, 0.0, 0.35, "MAT_Louvre", seg=12, cap=True, capm="MAT_Void")
fan_me = fan.mesh("FM_ChillerFan")
for cn in ("M_RoofMech_Chiller1", "M_RoofMech_Chiller2"):
    r = top_ring(M[cn])
    x0, x1 = min(p.x for p in r), max(p.x for p in r)
    y0, y1 = min(p.y for p in r), max(p.y for p in r)
    for i in range(2):
        for j in range(3):
            ob = bpy.data.objects.new(f"F_{cn}_fan{i}{j}", fan_me)
            ob.location = (x0 + (x1 - x0) * (i + 0.5) / 2, y0 + (y1 - y0) * (j + 0.5) / 3, 23.85)
            coll(R).objects.link(ob)
ahu = top_ring(M["M_RoofMech_AHU_S"])
w = Wall("AHU_S", (min(p.x for p in ahu), min(p.y for p in ahu)), (max(p.x for p in ahu), min(p.y for p in ahu)))
w.mb.box(0, w.L, 0.0, 0.05, 22.0 + 0.6, 24.0, "MAT_ScreenDark", "FLR")
emit(w, w.mb, "louvre", R)

# terrace rails along the canopy-side east terrace edge already come from the wall builders;
# low-block roof: rail-free (service roof)

# ------------------------------------------------------------------ NW site: retaining wall, planter, rail (defect 4)
# 4634 Filmore (Nov 2024, h225): a board-formed concrete retaining wall ~3-4 m high stands at the low block's NW
# corner, its face toward the garage apron, and returns west along Filmore with lower steps; a steel picket rail runs
# on top and a low concrete planter with shrubs sits at its foot. Lidar: a 1.9-2.2 surface on x -159.5..-158.5,
# y 28..33 (DEM apron -2.1 .. -2.9, upper lot ~0.8-1.1), lower (0.4-1.7) from y 34.
SITE = "TCS_HALL_FACADE_NORTH"


def site_wall(name, a, b, ztop0, ztop1, steps=1, t=0.40):
    """Wall whose outer face is on a->b (outward = right of a->b), top stepping from ztop0 to ztop1."""
    w = Wall(name, a, b)
    for k in range(steps):
        u0, u1 = w.L * k / steps, w.L * (k + 1) / steps
        zt = ztop0 + (ztop1 - ztop0) * (k / max(1, steps - 1))
        zb = min(w.ground(u0, u1, w=1.0), w.ground(u0, u1, w=-1.5)) - 0.8
        w.mb.box(u0, u1, -t, 0.0, zb, zt, "MAT_SiteConcrete")
        posts = [u0 + 0.05 + 1.8 * i for i in range(int((u1 - u0 - 0.1) / 1.8) + 1)] + [u1 - 0.05]
        for x in posts:
            w.mb.box(x - 0.025, x + 0.025, -t / 2 - 0.025, -t / 2 + 0.025, zt, zt + 1.07, "MAT_MullionDark", "FBLR")
        w.mb.box(u0, u1, -t / 2 - 0.03, -t / 2 + 0.03, zt + 1.02, zt + 1.07, "MAT_MullionDark", "FBTD")
        w.mb.box(u0, u1, -t / 2 - 0.02, -t / 2 + 0.02, zt + 0.10, zt + 0.14, "MAT_MullionDark", "FBTD")
        w.mb.rect_w(u0, u1, zt + 0.14, zt + 1.02, -t / 2, 1, "MAT_GlassRail")             # picket infill (see-through)
        w.mb.rect_w(u0, u1, zt + 0.14, zt + 1.02, -t / 2, -1, "MAT_GlassRail")
    return emit(w, w.mb, "wall", SITE)


site_wall("LB_Site_Wall_E", (-159.0, 26.6), (-158.9, 34.6), 2.05, 2.05)              # faces east, to the apron
site_wall("LB_Site_Wall_N", (-158.9, 34.6), (-164.0, 34.9), 1.6, 1.0, steps=3)      # faces north, to Filmore
pl = Wall("LB_Site_Planter", (-156.9, 32.0), (-158.5, 32.0))                         # faces north
zg = pl.ground(w=1.0)
pl.mb.box(0, pl.L, -4.8, 0.0, zg - 0.5, zg + 0.6, "MAT_SiteConcrete", "FBLR")
pl.mb.box(0.0, pl.L, -4.8, 0.0, zg + 0.6, zg + 0.6, "MAT_SiteConcrete", "T")
pl.mb.box(0.2, pl.L - 0.2, -4.6, -0.2, zg + 0.6, zg + 0.95, "MAT_Planting", "FBTLR")
emit(pl, pl.mb, "planter", SITE)


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m), defect 5
def _all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += _all_objs(ch)
    return out


def box_uvs():
    done = set()
    for o in _all_objs(bpy.data.collections[TOP]):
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


print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
dg = bpy.context.evaluated_depsgraph_get()
tris = {}
total = 0
for c in [bpy.data.collections[TOP]] + list(bpy.data.collections[TOP].children):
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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
