# Facade pass 1: Forbes (south) + west / field-side elevations of the Tepper Building.
# Run inside Blender:
#   exec(open(r".../blender/reference/tepper/facade_src/south_west.py").read(), {"__name__": "__fsw__"})
# Idempotent: the massing edits are guarded by the custom property "fsw_done" on each edited massing
# object; the facade collection TEPPER_FACADE_SOUTH_WEST is cleared and rebuilt on every run.
#
# Frame: X east, Y north, Z = NAVD88 - 272. Every wall is described in its own (u, w, z) frame:
# u along the wall from p0 to p1, w outward (right of p0->p1 seen from above), z up.
# w = 0 is the lidar-true massing line. Brick walls get a D-thick skin whose outer face is at w = 0;
# the massing face behind it is pushed in by D so window openings have a real reveal.
import bpy, bmesh, math
from mathutils import Vector, Matrix

COLL = "TEPPER_FACADE_SOUTH_WEST"
D = 0.30                                   # skin thickness = massing inset = window reveal depth
FL = dict(G=-1.5, L1=3.6, L2=9.35, L3=13.84, L4=18.33, L5=22.81, R=27.3)
PAR = 27.9                                 # wing parapet top
SILL, WH = 0.45, 1.95                      # sill above floor, window opening height
UW = 1.20                                  # standard window unit (mullion spacing) on Forbes


def sill(f):
    return FL[f] + SILL


# ------------------------------------------------------------------ materials
def mat(name, rgb, rough, metal=0.0, cull=True, update=True):
    m = bpy.data.materials.get(name)
    new = m is None
    if new:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
    if new or update:
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        m.diffuse_color = (*rgb, 1)
        m.roughness = rough
        m.metallic = metal
        m.use_backface_culling = cull
    return m


mat("MAT_Glass", (0.10, 0.14, 0.18), 0.06, 0.25, cull=False)          # dark blue-grey, shared
mat("MAT_CastStone", (0.78, 0.74, 0.64), 0.7)                          # sills, soffit trim
mat("MAT_MullionSilver", (0.56, 0.58, 0.60), 0.35, 0.7)                # clear-anodised frames, shades, rails
mat("MAT_SpandrelGlass", (0.42, 0.55, 0.56), 0.2, 0.1)                 # fritted / spandrel glass bands
mat("MAT_GlassRail", (0.45, 0.56, 0.60), 0.05, 0.2, cull=False)        # glass guardrail infill (double-sided)
_gr = bpy.data.materials["MAT_GlassRail"]
_gr.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.3
_gr.diffuse_color = (0.45, 0.56, 0.60, 0.3)
try:
    _gr.surface_render_method = "BLENDED"
except AttributeError:
    _gr.blend_method = "BLEND"
mat("MAT_WhiteSteel", (0.85, 0.85, 0.83), 0.4, 0.1)                   # Coulter bands, canopy, column
mat("MAT_Void", (0.035, 0.035, 0.04), 0.9)                             # garage vent slots (dark interior)
mat("MAT_FacadePanel", (0.82, 0.80, 0.74), 0.5)                        # smooth light panels, Forbes west block left bay
for n in ("MAT_Brick", "MAT_Concrete", "MAT_MetalPanel", "MAT_RoofMembrane", "MAT_GreenRoof"):
    assert n in bpy.data.materials, n


# ------------------------------------------------------------------ mesh builder (wall-local coords)
def V(u, w, z):
    return Vector((u, -w, z))          # local object axes: x = u, y = -w (inward), z = up (right-handed)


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

    def rect_w(s, u0, u1, z0, z1, w, sign, m):      # plane w = const, facing sign*w
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def cyl(s, u, w, r, z0, z1, m, seg=12):
        pts = [(u + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            a, b = pts[i], pts[(i + 1) % seg]
            mid = ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - w)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)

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

    def at(s, u, w=0.0, z=0.0):
        return s.M @ V(u, w, z)


OBJS = []


def emit(wall, mb, suffix, coll):
    if not mb.f:
        return None
    name = f"FSW_{wall.name}_{suffix}"
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll.objects.link(ob)
    ob.matrix_world = wall.M
    OBJS.append(ob)
    return ob


# ------------------------------------------------------------------ elements
def skin(mb, ua, ub, z0, z1, holes, m="MAT_Brick", roof=None, coping=True, bottom_cap=None,
         end_caps=(False, False)):
    """Masonry skin, outer face at w=0, D thick, with rectangular holes (u0,u1,za,zb[,opts])."""
    H = [(max(h[0], ua), min(h[1], ub), max(h[2], z0), min(h[3], z1), (h[4] if len(h) > 4 else {})) for h in holes]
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
    for (a, b, za, zb, o) in H:
        jm = o.get("jamb", m)
        if a > ua + 1e-4:
            mb.face([(a, 0, za), (a, -D, za), (a, -D, zb), (a, 0, zb)], (1, 0, 0), jm)
        if b < ub - 1e-4:
            mb.face([(b, 0, za), (b, -D, za), (b, -D, zb), (b, 0, zb)], (-1, 0, 0), jm)
        if zb < z1 - 1e-4:
            mb.face([(a, 0, zb), (b, 0, zb), (b, -D, zb), (a, -D, zb)], (0, 0, -1), o.get("head", m))
        if za > z0 + 1e-4:
            mb.face([(a, 0, za), (b, 0, za), (b, -D, za), (a, -D, za)], (0, 0, 1), o.get("sill", m))
    # solid top segments (not interrupted by a hole that reaches z1)
    tops, u = [], ua
    for a, b in sorted((h[0], h[1]) for h in H if h[3] >= z1 - 1e-4) + [(ub, ub)]:
        if a - u > 1e-4:
            tops.append((u, a))
        u = max(u, b)
    for a, b in tops:
        if roof is not None and z1 > roof:
            mb.rect_w(a, b, roof, z1, -D, -1, m)                 # inner face of parapet
        if coping:
            mb.box(a, b, -D - 0.03, 0.04, z1, z1 + 0.07, "MAT_MetalPanel", "FBT")
        else:
            mb.face([(a, 0, z1), (b, 0, z1), (b, -D, z1), (a, -D, z1)], (0, 0, 1), m)
    if bottom_cap is not None:
        mb.face([(ua, 0, z0), (ub, 0, z0), (ub, bottom_cap, z0), (ua, bottom_cap, z0)], (0, 0, -1), "MAT_CastStone")
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -D, z0), (ua, -D, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -D, z0), (ub, -D, z1), (ub, 0, z1)], (1, 0, 0), m)


def cw(mb, u0, u1, z0, z1, g=0.0, glass=True, sp=1.5, mz=None, md=0.10, mw=0.06, transoms=(),
       bands=(), proud=0.04, ends=True, mm="MAT_MullionSilver"):
    """Curtain wall: glass plane at w=g (or none if the massing face is glass), vertical mullions every ~sp,
    transoms, and opaque/spandrel bands (flush in the glass plane, or proud boxes when glass=False)."""
    if glass:
        zs = sorted({z0, z1} | {b[0] for b in bands if z0 < b[0] < z1} | {b[1] for b in bands if z0 < b[1] < z1})
        for za, zb in zip(zs, zs[1:]):
            mid = (za + zb) / 2
            bm_ = [b for b in bands if b[0] <= mid <= b[1]]
            mb.rect_w(u0, u1, za, zb, g, 1, bm_[0][2] if bm_ else "MAT_Glass")
    else:
        for za, zb, m in bands:
            mb.box(u0, u1, g, g + proud, za, zb, m, "FTD")
    n = max(1, round((u1 - u0) / sp))
    xs = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
    if not ends:
        xs = xs[1:-1]
    a0, a1 = mz or (z0, z1)
    for x in xs:
        mb.box(max(u0, x - mw / 2), min(u1, x + mw / 2), g, g + md, a0, a1, mm, "FLR")
    for t in transoms:
        mb.box(u0, u1, g, g + md * 0.8, t - 0.035, t + 0.035, mm, "FTD")


def fascia(mb, u0, u1, z0, z1, back=-0.5, roof=None, m="MAT_MetalPanel", proud=0.08):
    """Roof-edge fascia band in front of a glass face, with a cap back over the roof edge."""
    mb.box(u0, u1, 0.0, proud, z0, z1, m, "FTD")
    mb.face([(u0, back, z1), (u1, back, z1), (u1, 0.0, z1), (u0, 0.0, z1)], (0, 0, 1), m)
    if roof is not None and z1 > roof:
        mb.rect_w(u0, u1, roof, z1, back, -1, m)


def rail(mb, u0, u1, w, zb, h=1.07):
    mb.rect_w(u0, u1, zb + 0.10, zb + h - 0.05, w, 1, "MAT_GlassRail")
    mb.box(u0, u1, w - 0.03, w + 0.03, zb + h - 0.05, zb + h, "MAT_MullionSilver", "FBT")
    mb.box(u0, u1, w - 0.05, w + 0.05, zb, zb + 0.10, "MAT_MullionSilver", "FBT")


def moved_vertex(obj_name, near, maxd=0.6):
    """xy of the massing vertex nearest to `near` after the inset (top ring)."""
    me = M[obj_name].data
    best = min((v.co.xy for v in me.vertices), key=lambda q: (q - Vector(near)).length)
    assert (best - Vector(near)).length < maxd, (obj_name, near)
    return tuple(best)


def filler(name, coll, a, b, z0, z1, m, toward):
    """Vertical quad from world xy a to b closing the notch an inset leaves next to a non-inset face."""
    w = Wall(name, a, b)
    if w.n.dot(Vector((toward[0], toward[1], 0))) < 0:
        w = Wall(name, b, a)
    w.mb.rect_w(0, w.L, z0, z1, 0.0, 1, m)
    emit(w, w.mb, "Filler", coll)


# window module: one unit W wide, opening H tall; instanced per group with an Array modifier
def win_module(W, H, shade):
    key = f"FM_Win_{W:.2f}x{H:.2f}{'_shade' if shade else ''}"
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    mb = MB()
    g, mw, md = -0.18, 0.035, 0.07
    mb.rect_w(0, W, 0, H, g, 1, "MAT_Glass")
    mb.box(0, mw, g, g + md, 0, H, "MAT_MullionSilver", "FR")
    mb.box(W - mw, W, g, g + md, 0, H, "MAT_MullionSilver", "FL")
    mb.box(0, W, g, g + md, H - 0.06, H, "MAT_MullionSilver", "FD")              # head frame
    mb.box(0, W, g, g + md, 0.03, 0.09, "MAT_MullionSilver", "FT")               # bottom frame
    mb.box(0, W, -0.20, 0.05, -0.05, 0.03, "MAT_CastStone", "FT")        # sill
    mb.face([(0, 0, -0.05), (W, 0, -0.05), (W, 0.05, -0.05), (0, 0.05, -0.05)], (0, 0, -1), "MAT_CastStone")
    if shade:                                                              # sunshade blade over the head
        mb.box(0, W, 0.0, 0.45, H + 0.08, H + 0.14, "MAT_MullionSilver", "FTD")
    return mb.mesh(key)


def wins(wall, coll, holes, u0, n, z_sill, W=UW, H=WH, shade=True):
    me = win_module(W, H, shade)
    ob = bpy.data.objects.new(f"FSW_{wall.name}_win_{u0:.1f}_{z_sill:.1f}", me)
    coll.objects.link(ob)
    ob.matrix_world = wall.M @ Matrix.Translation(V(u0, 0, z_sill))
    if n > 1:
        a = ob.modifiers.new("Array", "ARRAY")
        a.count = n
        a.use_relative_offset = False
        a.use_constant_offset = True
        a.constant_offset_displace = (W, 0, 0)
    OBJS.append(ob)
    holes.append((u0, u0 + n * W, z_sill, z_sill + H))


# ------------------------------------------------------------------ massing edits (once)
def _ring(ob):
    me = ob.data
    top = max(me.polygons, key=lambda p: p.normal.z)
    return list(top.vertices)


def inset_prism(ob, offsets):
    """Move selected vertical faces of a prism inward. offsets: [((x, y) of edge start on the top ring, d)]."""
    me = ob.data
    ring = _ring(ob)
    xy = [me.vertices[i].co.xy.copy() for i in ring]
    n = len(ring)
    off = [0.0] * n
    for (sx, sy), d in offsets:
        k = min(range(n), key=lambda i: (xy[i] - Vector((sx, sy))).length)
        assert (xy[k] - Vector((sx, sy))).length < 0.06, (ob.name, sx, sy)
        off[k] = d

    def line(i):
        p, q = xy[i], xy[(i + 1) % n]
        t = (q - p).normalized()
        nn = Vector((t.y, -t.x))
        return nn, nn.dot(p) - off[i]

    new = []
    for k in range(n):
        a = (k - 1) % n
        n1, c1 = line(a)
        n2, c2 = line(k)
        det = n1.x * n2.y - n1.y * n2.x
        if abs(det) < 1e-6:
            new.append(xy[k] - n2 * max(off[a], off[k]))
        else:
            new.append(Vector(((c1 * n2.y - c2 * n1.y) / det, (n1.x * c2 - n2.x * c1) / det)))
    for v in me.vertices:
        k = min(range(n), key=lambda i: (xy[i] - v.co.xy).length)
        if (xy[k] - v.co.xy).length < 1e-4:
            v.co.x, v.co.y = new[k]
    me.update()


def side_face(me, a, b, tol=0.08):
    A, B = Vector(a), Vector(b)
    for p in me.polygons:
        if abs(p.normal.z) > 0.5:
            continue
        pts = [me.vertices[i].co.xy for i in p.vertices]
        if any((q - A).length < tol for q in pts) and any((q - B).length < tol for q in pts):
            return p
    raise RuntimeError(f"no side face {a}->{b}")


def set_face_mat(ob, a, b, mname):
    me = ob.data
    if mname not in [m.name for m in me.materials if m]:
        me.materials.append(bpy.data.materials[mname])
    idx = [m.name if m else None for m in me.materials].index(mname)
    side_face(me, a, b).material_index = idx


def split_side(ob, a, b, xs):
    """Bisect the vertical face lying on line a->b at the given x values (adds vertices to the rings)."""
    me = ob.data
    A, B = Vector(a), Vector(b)
    t = (B - A).normalized()
    nrm = Vector((t.y, -t.x))
    bm = bmesh.new()
    bm.from_mesh(me)
    for xc in xs:
        f = None
        for ff in bm.faces:
            if abs(ff.normal.z) > 0.5:
                continue
            if all(abs((v.co.xy - A).dot(nrm)) < 0.05 for v in ff.verts):
                X = [v.co.x for v in ff.verts]
                if min(X) + 0.05 < xc < max(X) - 0.05:
                    f = ff
                    break
        assert f is not None, xc
        bmesh.ops.bisect_plane(bm, geom=list(f.verts) + list(f.edges) + [f], plane_co=(xc, 0, 0), plane_no=(1, 0, 0))
    bm.to_mesh(me)
    bm.free()
    me.update()


def cutter_box(wall, u0, u1, w0, w1, z0, z1, mats):
    """Solid box in wall frame; mats: dict side->material for the faces that survive the difference."""
    mb = MB()
    mb.box(u0, u1, w0, w1, z0, z1, mats.get("F", "MAT_Brick"), "F")
    mb.box(u0, u1, w0, w1, z0, z1, mats.get("B", "MAT_Glass"), "B")
    mb.box(u0, u1, w0, w1, z0, z1, mats.get("T", "MAT_MetalPanel"), "T")
    mb.box(u0, u1, w0, w1, z0, z1, mats.get("D", "MAT_Concrete"), "D")
    mb.box(u0, u1, w0, w1, z0, z1, mats.get("L", "MAT_Brick"), "L")
    mb.box(u0, u1, w0, w1, z0, z1, mats.get("R", "MAT_Brick"), "R")
    me = mb.mesh("FSW_tmp_cutter")
    ob = bpy.data.objects.new("FSW_tmp_cutter", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = wall.M
    return ob


def bool_apply(target, cutter):
    mod = target.modifiers.new("fsw_cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    mod.material_mode = "TRANSFER"
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(deps)
    new = bpy.data.meshes.new_from_object(ev, depsgraph=deps)
    old = target.data
    target.modifiers.remove(mod)
    name = old.name
    target.data = new
    bpy.data.meshes.remove(old)
    new.name = name
    me_c = cutter.data
    bpy.data.objects.remove(cutter)
    bpy.data.meshes.remove(me_c)


# Wall definitions (lidar-true lines, outside on the right of p0 -> p1)
W_SW = Wall("S_West", (-51.92, -33.74), (-15.96, -32.11))      # Forbes, west block (above glass base)
W_SE = Wall("S_East", (-0.20, -31.39), (38.35, -29.64))        # Forbes, east block
W_WS = Wall("W_South", (-52.16, -28.60), (-51.92, -33.74))     # wing west end, south of stair tower
W_WN = Wall("W_North", (-53.22, -5.12), (-52.62, -18.31))      # wing west face, north of stair tower
W_E19 = Wall("N_West", (-38.89, -4.47), (-53.22, -5.12))       # field-side north face, west part
W_NT = Wall("N_Terrace", (-27.50, -3.95), (-38.89, -4.47))     # field-side north face below the L4 terrace
W_E15 = Wall("N_Mid", (-1.90, -2.787), (-27.50, -3.95))        # field-side north face above the podium
W_E18 = Wall("N_TerrW", (-38.37, -15.96), (-38.89, -4.47))     # L4 terrace notch, west side wall (faces east)
W_E16 = Wall("N_TerrE", (-27.50, -3.95), (-26.98, -15.44))     # L4 terrace notch, east side (glass)
W_E17 = Wall("N_TerrBack", (-26.98, -15.44), (-38.37, -15.96)) # L4 terrace notch, back wall (glass)
W_STS = Wall("Tower_S", (-58.15, -28.87), (-50.76, -28.53))
W_STW = Wall("Tower_W", (-58.62, -18.58), (-58.15, -28.87))
W_STN = Wall("Tower_N", (-51.23, -18.24), (-58.62, -18.58))
W_FTN = Wall("Deck_N", (-18.39, 1.165), (-45.04, -0.04))
W_FTW = Wall("Deck_W", (-2.29, 32.08), (-18.39, 1.17))
W_PL2 = Wall("Podium_L2", (0.56, 24.29), (-13.82, -3.33))
W_PL3 = Wall("Podium_L3", (4.43, 22.27), (-8.77, -3.10))
W_REC = [Wall("Recess_a", (-15.96, -32.11), (-17.20, -30.00)), Wall("Recess_b", (-17.20, -30.00), (-14.30, -23.30)),
         Wall("Recess_back", (-14.30, -23.30), (-0.20, -23.30)), Wall("Recess_c", (-0.20, -23.30), (-0.20, -31.39))]
BASE = [Wall("Base_W", (-51.92, -33.74), (-53.40, -36.00)), Wall("Base_S1", (-53.40, -36.00), (-40.00, -36.80)),
        Wall("Base_S2", (-40.00, -36.80), (-28.00, -37.80)), Wall("Base_S3", (-28.00, -37.80), (-14.50, -38.60)),
        Wall("Base_E", (-14.50, -38.60), (-14.00, -37.00))]
COUL = [Wall("Coulter_1", (-17.40, -32.30), (-16.50, -34.30)), Wall("Coulter_2", (-16.50, -34.30), (-14.50, -36.30)),
        Wall("Coulter_3", (-14.50, -36.30), (-12.00, -37.20)), Wall("Coulter_4", (-12.00, -37.20), (-9.00, -35.90)),
        Wall("Coulter_5", (-9.00, -35.90), (-6.00, -34.60)), Wall("Coulter_6", (-6.00, -34.60), (-3.00, -33.20)),
        Wall("Coulter_7", (-3.00, -33.20), (-0.20, -31.50))]

M = bpy.data.objects
W_LOG = (4.5, 18.6, FL["L3"], 17.95)          # west-block loggia (u0,u1,z0,z1) in W_SW
E_LOG = (19.4, 31.5, FL["L3"], 17.95)         # east-block loggia in W_SE
LOG_DEPTH = 2.4


def massing_edits():
    log = []
    fw = M["M_ForbesWing"]
    if not fw.get("fsw_done"):
        split_side(fw, (12.11, -2.15), (-27.50, -3.95), [-0.9, -1.9])
        for w in W_REC + [W_E16, W_E17]:          # Coulter recess + L4 terrace notch: glass faces (not inset)
            set_face_mat(fw, (w.p0.x, w.p0.y), (w.p1.x, w.p1.y), "MAT_Glass")
        inset_prism(fw, [((-52.16, -28.60), D), ((-51.92, -33.74), D), ((-0.20, -31.39), D),
                         ((-1.90, -2.787), D), ((-38.37, -15.96), D),
                         ((-38.89, -4.47), D), ((-53.22, -5.12), D)])
        bpy.context.view_layer.update()
        for (u0, u1, z0, z1), wall in ((W_LOG, W_SW), (E_LOG, W_SE)):
            c = cutter_box(wall, u0, u1, -LOG_DEPTH, 0.6, z0, z1,
                           {"B": "MAT_Glass", "T": "MAT_MetalPanel", "D": "MAT_Concrete"})
            bool_apply(fw, c)
        fw["fsw_done"] = True
        log.append("M_ForbesWing: split north face at x=-0.9/-1.9, inset 0.3 m, recess+notch faces -> glass, 2 loggia cuts")
    for name, offs in (("M_WestStairTower", [((-58.15, -28.87), D), ((-51.23, -18.24), D), ((-58.62, -18.58), D)]),
                       ("M_ForbesWing_NorthTerrace", [((-27.50, -3.95), D)]),
                       ("M_FieldTerrace_North", [((-17.57, 1.20), D)]),
                       ("M_FieldTerrace_West", [((-2.29, 32.08), D)])):
        o = M[name]
        if not o.get("fsw_done"):
            inset_prism(o, offs)
            o["fsw_done"] = True
            log.append(f"{name}: inset {D} m")
    for name, a, b in (("M_WestPodium_L2", (0.56, 24.29), (-13.82, -3.33)),
                       ("M_WestPodium_L3", (4.43, 22.27), (-8.77, -3.10))):
        o = M[name]
        if not o.get("fsw_done"):
            set_face_mat(o, a, b, "MAT_Glass")
            o["fsw_done"] = True
            log.append(f"{name}: NW face -> MAT_Glass")
    return log


# ------------------------------------------------------------------ build
def build():
    tep = bpy.data.collections["TEPPER"]
    coll = bpy.data.collections.get(COLL)
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        tep.children.link(coll)
    for o in list(coll.objects):
        me = o.data
        bpy.data.objects.remove(o)
        if me and me.users == 0 and not me.name.startswith("FM_"):
            bpy.data.meshes.remove(me)
    for me in [m for m in bpy.data.meshes if m.name.startswith("FM_") and m.users == 0]:
        bpy.data.meshes.remove(me)
    OBJS.clear()

    # ---------------- Forbes west block (brick above the glass base)
    w = W_SW
    h = []
    for f, groups in (("L5", [(0.5, 5), (8.0, 10), (21.5, 2), (24.9, 2), (28.8, 4)]),
                      ("L4", [(0.5, 8), (12.0, 6), (21.5, 2), (24.9, 2), (28.8, 4)]),
                      ("L3", [(28.8, 4)]),
                      ("L2", [(10.0, 3), (17.5, 2), (23.0, 2), (28.8, 4)])):
        for u0, n in groups:
            wins(w, coll, h, u0, n, sill(f))
    h.append((*W_LOG, {"head": "MAT_MetalPanel", "sill": "MAT_Concrete"}))
    PB = 20.5                                         # left bay (u < PB) is clad in smooth light panels
    LAT = (20.7, 22.2, FL["L3"] + 0.15, 17.95)        # perforated brick screen beside the loggia
    h.append(LAT)
    skin(w.mb, 0, PB, FL["L2"], PAR, h, m="MAT_FacadePanel", roof=FL["R"])
    skin(w.mb, PB, w.L, FL["L2"], PAR, h, roof=FL["R"], end_caps=(False, True))
    lu0, lu1, lz0, lz1 = W_LOG
    GBX = 13.2                                        # glass box inside the loggia: u lu0..GBX
    cw(w.mb, lu0, GBX, lz0, lz1, g=-0.6, sp=1.45, transoms=(16.1,), bands=((lz1 - 0.35, lz1, "MAT_SpandrelGlass"),))
    w.mb.box(lu0, GBX, -0.6, 0.15, lz0 - 0.25, lz0, "MAT_WhiteSteel", "FTD")        # projecting slab edge under the box
    cw(w.mb, GBX, lu1, lz0, lz1, g=-LOG_DEPTH, glass=False, sp=1.5, md=0.08)
    w.mb.cyl(13.75, -0.55, 0.3, lz0, lz1, "MAT_WhiteSteel")
    rail(w.mb, 14.1, lu1, -0.25, lz0)
    a0, a1, b0, b1 = LAT
    w.mb.rect_w(a0, a1, b0, b1, -D + 0.02, 1, "MAT_Void")
    zz = b0 + 0.12
    while zz + 0.1 < b1:
        w.mb.box(a0, a1, -0.22, -0.02, zz, zz + 0.12, "MAT_Brick", "FTD")
        zz += 0.27
    emit(w, w.mb, "Skin", coll)
    ret = Wall("S_West_LoggiaReturn", tuple(w.at(GBX, -0.6).xy), tuple(w.at(GBX, -LOG_DEPTH).xy))
    cw(ret.mb, 0, ret.L, lz0, lz1, g=0.0, sp=0.7, transoms=(16.1,))
    emit(ret, ret.mb, "CW", coll)

    # ---------------- Forbes east block
    w = W_SE
    h = []
    for f, groups in (("L5", [(1.0, 6), (9.7, 4), (16.4, 7)]),
                      ("L4", [(0.8, 4), (6.6, 1), (9.8, 7), (20.2, 4)]),
                      ("L3", [(1.0, 6), (9.7, 4), (34.3, 2)])):
        for u0, n in groups:
            wins(w, coll, h, u0, n, sill(f))
    GB = 28.0                                        # SE glass box starts (lantern starts at 25.7; brick fin between)
    EB = 12.4                                        # east block masonry bottom (glass base below)
    h.append((0.0, 0.8, EB, FL["R"]))                 # vertical glass slot at the Coulter edge
    h.append((*E_LOG, {"head": "MAT_MetalPanel", "sill": "MAT_Concrete"}))
    h.append((GB, w.L, FL["L4"], PAR))
    # Light panels run right up to a narrow brick pier at the SE glass box (Street View 4818 Forbes, Nov 2024);
    # the pier is the projecting brick fin at GB-1.9 .. GB-0.3 (review defect 5: was brick from u 19.0).
    PE = GB - 1.9
    skin(w.mb, 0, PE, EB, PAR, h, m="MAT_FacadePanel", roof=FL["R"], bottom_cap=-0.15, end_caps=(True, False))
    skin(w.mb, PE, w.L, EB, PAR, h, roof=FL["R"], bottom_cap=-0.15)
    cw(w.mb, 0.0, 0.8, EB, FL["R"], g=-0.12, sp=0.8, transoms=(FL["L3"], FL["L4"], FL["L5"]))
    w.mb.box(GB - 1.9, GB - 0.3, 0.0, 0.25, EB, PAR, "MAT_Brick", "FLR")       # projecting brick fin
    w.mb.box(GB - 1.9, GB - 0.3, -0.3, 0.25, PAR, PAR + 0.07, "MAT_MetalPanel", "FTLR")
    eu0, eu1, ez0, ez1 = E_LOG
    cw(w.mb, eu0, eu1, ez0, ez1, g=-LOG_DEPTH, glass=False, sp=1.5, md=0.08)
    rail(w.mb, eu0 + 0.1, eu1 - 0.1, -0.25, ez0)
    cw(w.mb, GB, w.L, FL["L4"], FL["R"], g=0.0, sp=1.6, transoms=(20.6, 25.0),
       bands=((FL["L5"] - 0.35, FL["L5"] + 0.35, "MAT_SpandrelGlass"),))
    w.mb.box(GB, w.L, -0.3, 0.1, FL["L4"] - 0.05, FL["L4"] + 0.05, "MAT_MetalPanel", "FD")   # glass box soffit edge
    # two-storey glass base under the brick (set back 0.15)
    cw(w.mb, 0.0, w.L, 3.0, EB, g=-0.15, sp=1.5, transoms=(6.9,),
       bands=((8.8, 9.7, "MAT_SpandrelGlass"), (EB - 0.5, EB, "MAT_SpandrelGlass")))
    emit(w, w.mb, "Skin", coll)

    # ---------------- Coulter recess above the pavilion (massing faces are glass): mullions + roof fascia
    for w in W_REC:
        cw(w.mb, 0, w.L, 18.65, FL["R"] - 0.4, glass=False, sp=1.5, transoms=(FL["L5"],))
        fascia(w.mb, 0, w.L, FL["R"] - 0.4, PAR, back=-0.5, roof=FL["R"])
        emit(w, w.mb, "CW", coll)

    # ---------------- wing west end, south of the stair tower
    w = W_WS
    h = []
    for f in ("L2", "L3", "L4", "L5"):
        wins(w, coll, h, 1.4, 2, sill(f))
    skin(w.mb, 0, w.L, FL["L2"], PAR, h, roof=FL["R"])
    emit(w, w.mb, "Skin", coll)

    # ---------------- wing west face, north of the stair tower (faces the driveway / field)
    w = W_WN
    h = []
    for u0 in (2.0, 8.6):
        wins(w, coll, h, u0, 1, sill("L1"), H=1.5)
    for f, groups in (("L2", [(1.0, 1), (5.0, 1), (10.5, 1)]), ("L3", [(3.4, 2), (10.5, 1)]),
                      ("L4", [(10.5, 1)]), ("L5", [(1.0, 1), (3.8, 1), (7.0, 2), (10.5, 1)])):
        for u0, n in groups:
            wins(w, coll, h, u0, n, sill(f))
    BX = (3.5, 8.6, FL["L4"] + 0.2, FL["L4"] + 3.3)                          # cantilevered glass box
    h.append(BX)
    skin(w.mb, 0, w.L, -1.0, PAR, h, roof=FL["R"])
    bu0, bu1, bz0, bz1 = BX
    cw(w.mb, bu0, bu1, bz0, bz1, g=0.6, sp=1.3, transoms=(bz0 + 2.3,))
    for uu, sgn in ((bu0, -1), (bu1, 1)):
        w.mb.face([(uu, -0.2, bz0), (uu, 0.6, bz0), (uu, 0.6, bz1), (uu, -0.2, bz1)], (sgn, 0, 0), "MAT_Glass")
    w.mb.box(bu0, bu1, -0.2, 0.68, bz1, bz1 + 0.25, "MAT_MetalPanel", "FTDLR")
    w.mb.box(bu0, bu1, -0.2, 0.68, bz0 - 0.25, bz0, "MAT_MetalPanel", "FTDLR")
    emit(w, w.mb, "Skin", coll)

    # ---------------- field side: north face west part
    w = W_E19
    h = []
    wins(w, coll, h, 2.0, 2, sill("L5"), W=0.9, shade=False)
    wins(w, coll, h, 12.5, 2, sill("L5"), W=0.8, shade=False)
    h.append((6.4, 10.0, sill("L5") - 0.2, sill("L5") + 2.75))
    cw(w.mb, 6.4, 10.0, sill("L5") - 0.2, sill("L5") + 2.75, g=-0.18, sp=1.2)
    wins(w, coll, h, 1.9, 7, sill("L4"), shade=False)
    wins(w, coll, h, 11.5, 2, sill("L4"), W=0.9, shade=False)
    h.append((0.0, 12.8, FL["L3"] + 0.3, FL["L3"] + 3.0))                       # L3 ribbon (continues on N_Terrace)
    cw(w.mb, 0.0, 12.8, FL["L3"] + 0.3, FL["L3"] + 3.0, g=-0.18, sp=1.5, transoms=(FL["L3"] + 2.3,))
    wins(w, coll, h, 0.0, 1, sill("L2"), W=0.9, shade=False)
    wins(w, coll, h, 11.3, 2, sill("L2"), W=0.9, shade=False)
    h.append((0.0, 0.9, 3.3, 7.0))                                              # L1 storefront (continues)
    cw(w.mb, 0.0, 0.9, 3.3, 7.0, g=-0.18, sp=0.9, ends=False)
    wins(w, coll, h, 11.4, 1, sill("L1"), W=1.0, H=1.5, shade=False)
    skin(w.mb, 0, w.L, -1.0, PAR, h, roof=FL["R"])
    emit(w, w.mb, "Skin", coll)

    # ---------------- field side: below the L4 green-roof terrace
    w = W_NT
    h = []
    TT = 18.95                                        # terrace curb (green roof at 18.64)
    h.append((3.2, w.L, FL["L3"] + 0.3, FL["L3"] + 3.0))
    cw(w.mb, 3.2, w.L, FL["L3"] + 0.3, FL["L3"] + 3.0, g=-0.18, sp=1.5, transoms=(FL["L3"] + 2.3,))
    wins(w, coll, h, 5.4, 5, sill("L2"), shade=False)
    h.append((6.9, w.L, 3.3, 7.0))
    cw(w.mb, 6.9, w.L, 3.3, 7.0, g=-0.18, sp=1.5, transoms=(6.2,))
    skin(w.mb, 0, w.L, -1.0, TT, h, roof=18.64)
    rail(w.mb, 0.3, w.L - 0.3, -0.2, TT + 0.07)
    emit(w, w.mb, "Skin", coll)

    # ---------------- field side: above the podium, up to the atrium glass
    w = W_E15
    h = []
    for f in ("L4", "L5"):
        for u0 in (0.33, 3.53, 6.73, 9.93, 13.13, 16.33, 19.53, 22.73):
            wins(w, coll, h, u0, 2, sill(f), W=0.9, shade=False)
    wins(w, coll, h, 6.23, 4, sill("L3"), W=0.95, shade=False)
    wins(w, coll, h, 1.83, 2, sill("L3"), W=0.95, shade=False)
    h.append((15.03, 18.83, sill("L2"), sill("L3") + WH))
    cw(w.mb, 15.03, 18.83, sill("L2"), sill("L3") + WH, g=-0.18, sp=0.95,
       bands=((FL["L3"] - 0.35, FL["L3"] + 0.35, "MAT_SpandrelGlass"),))
    wins(w, coll, h, 20.33, 2, sill("L1"), H=1.5, shade=False)
    skin(w.mb, 0, w.L, 3.0, PAR, h, roof=FL["R"])
    emit(w, w.mb, "Skin", coll)

    # ---------------- L4 terrace notch: west side wall (brick), east side + back wall (glass)
    w = W_E18
    skin(w.mb, 0, w.L, 18.5, PAR, [], roof=FL["R"])
    emit(w, w.mb, "Skin", coll)
    for w in (W_E16, W_E17):
        cw(w.mb, 0, w.L, 18.64, FL["R"] - 0.4, glass=False, sp=1.5, transoms=(FL["L5"],))
        fascia(w.mb, 0, w.L, FL["R"] - 0.4, PAR, back=-0.5, roof=FL["R"])
        emit(w, w.mb, "CW", coll)

    # ---------------- west stair tower: brick with stacked glass bays at the SW corner and glass slots
    TP = 30.75                                         # tower parapet top (roof 30.42, lidar max 30.7-30.8)
    bays = [(1.2, 6.4), (7.2, 12.8), (14.2, 21.9), (22.9, TP)]
    btr = [(4.3,), (FL["L2"],), (FL["L3"] + 2.2, FL["L4"]), (FL["L5"] + 2.2, FL["R"])]
    for w, ua, ub, bay_u, slot in ((W_STS, 0.0, 6.05, (0.0, 3.5), None),
                                   (W_STW, 0.0, W_STW.L, (W_STW.L - 2.0, W_STW.L), (0.4, 1.8)),
                                   (W_STN, 1.3, W_STN.L, None, (3.6, 5.0))):
        h = []
        if bay_u:
            for (za, zb), tr in zip(bays, btr):
                h.append((bay_u[0], bay_u[1], za, zb))
                cw(w.mb, bay_u[0], bay_u[1], za, min(zb, 30.42 + 0.45), g=-0.12, sp=1.2, transoms=tr)
                for zz in (za, zb):                                          # white bay frame edges
                    if zz < TP - 0.01:
                        w.mb.box(bay_u[0], bay_u[1], -0.1, 0.35, zz - 0.12, zz + 0.12, "MAT_MetalPanel", "FTD")
        if slot:
            h.append((slot[0], slot[1], 2.0, 27.0))
            cw(w.mb, slot[0], slot[1], 2.0, 27.0, g=-0.12, sp=1.4,
               transoms=(FL["L1"], FL["L2"], FL["L3"], FL["L4"], FL["L5"]))
        top_u = (bay_u[1] if (bay_u and bay_u[0] < 0.1) else ua, bay_u[0] if (bay_u and bay_u[0] > 0.1) else ub)
        h.append((top_u[0], top_u[1], 27.0, TP))                       # glazed top storey, full width
        cw(w.mb, top_u[0], top_u[1], 27.0, TP, g=-0.12, sp=1.3, transoms=(FL["R"],),
           bands=((FL["R"] - 0.2, FL["R"] + 0.4, "MAT_SpandrelGlass"),))
        skin(w.mb, ua, ub, -1.0 if w is not W_STS else 1.0, TP, h, roof=30.42)
        emit(w, w.mb, "Skin", coll)
    # tower entrance door frame in the ground bay (south face)
    w = Wall("Tower_S_Door", tuple(W_STS.p0.xy), tuple(W_STS.p1.xy))
    for a, b in ((1.0, 1.08), (1.92, 1.98), (2.82, 2.9)):
        w.mb.box(a, b, -0.12, 0.0, 1.5, 4.2, "MAT_MullionSilver", "FLR")
    w.mb.box(1.0, 2.9, -0.12, 0.0, 4.12, 4.2, "MAT_MullionSilver", "FD")
    emit(w, w.mb, "Door", coll)

    # ---------------- Forbes glass base (massing faces are glass): mullions, frit band, fascia, terrace rail
    for w in BASE:
        cw(w.mb, 0, w.L, 1.0, 9.10, glass=False, sp=1.5, transoms=(8.0,),
           bands=((8.0, 9.10, "MAT_SpandrelGlass"),), proud=0.03)
        fascia(w.mb, 0, w.L, 9.10, 9.50, back=-0.5, roof=FL["L2"])
        rail(w.mb, 0, w.L, -0.3, 9.50)
        if w.name.startswith("Base_S"):                 # planted strip behind the terrace rail
            w.mb.box(0.3 if w.name == "Base_S1" else 0.0, w.L, -2.0, -0.5, FL["L2"], 9.75, "MAT_CastStone", "FBLR")
            w.mb.face([(0, -2.0, 9.75), (w.L, -2.0, 9.75), (w.L, -0.5, 9.75), (0, -0.5, 9.75)], (0, 0, 1), "MAT_GreenRoof")
        emit(w, w.mb, "CW", coll)

    # base west-end entrance doors (diagonal face toward the stair tower)
    w = Wall("Base_W_Doors", tuple(BASE[0].p0.xy), tuple(BASE[0].p1.xy))
    BD = 2.0                                           # sill at the sidewalk outside (DEM 1.98-2.04; was 1.5)
    for a in (0.6, 1.5, 2.4):
        w.mb.box(a, a + 0.08, 0.0, 0.14, BD, 4.6, "MAT_MullionSilver", "FLR")
    w.mb.box(0.6, 2.48, 0.0, 0.14, 4.52, 4.6, "MAT_MullionSilver", "FD")
    w.mb.box(0.6, 2.48, 0.0, 0.14, BD, BD + 0.06, "MAT_MullionSilver", "FT")     # threshold
    emit(w, w.mb, "Doors", coll)

    # ---------------- Coulter Welcome Center pavilion
    for i, w in enumerate(COUL):
        z0 = FL["L2"] if i < 2 else 3.0
        bands = [] if i < 2 else [(6.45, 7.15, "MAT_WhiteSteel")]
        cw(w.mb, 0, w.L, z0, 18.0, glass=False, sp=1.5, transoms=(FL["L2"], FL["L3"], 11.6, 16.1), bands=bands, proud=0.06)
        fascia(w.mb, 0, w.L, 18.0, 18.95, back=-0.5, roof=18.65, m="MAT_WhiteSteel")
        emit(w, w.mb, "CW", coll)
    # entrance doors on the SSW facet under the canopy
    w = Wall("Coulter_Doors", tuple(COUL[2].p0.xy), tuple(COUL[2].p1.xy))
    CD = 3.45                                          # sill at the sidewalk outside (DEM 3.42-3.51; was 3.0)
    for a in (0.25, 1.15, 2.05):
        w.mb.box(a, a + 0.08, 0.0, 0.14, CD, 6.3, "MAT_MullionSilver", "FLR")
    w.mb.box(0.25, 2.13, 0.0, 0.14, 6.22, 6.3, "MAT_MullionSilver", "FD")
    w.mb.box(0.25, 2.13, 0.0, 0.14, CD, CD + 0.06, "MAT_MullionSilver", "FT")     # threshold
    w.mb.rect_w(0.33, 2.05, CD + 0.06, 6.22, 0.03, 1, "MAT_Glass")
    emit(w, w.mb, "Doors", coll)

    # ---------------- Forbes entrance canopy: glass on a white steel frame, one round column, blank sign
    # (glass, so the lidar sees only its frame: returns at z 6.2-6.8 around x -14, y -39.5)
    w = Wall("Canopy", (-21.0, -38.15), (-12.5, -38.15 + 0.0454 * 8.5))
    zc0, zc1, wf = 6.55, 6.80, 2.0
    w.mb.face([(0, -0.6, zc1 - 0.05), (w.L, -0.6, zc1 - 0.05), (w.L, wf, zc1 - 0.05), (0, wf, zc1 - 0.05)], (0, 0, 1),
              "MAT_GlassRail")
    w.mb.box(0, w.L, wf - 0.15, wf, zc0, zc1, "MAT_WhiteSteel", "FBTD")          # front edge beam
    for a in (0.0, w.L / 2 - 0.075, w.L - 0.15):                                    # cross beams
        w.mb.box(a, a + 0.15, -0.6, wf - 0.15, zc0 + 0.05, zc1, "MAT_WhiteSteel", "TDLR")
    w.mb.box(1.0, 7.0, wf - 0.12, wf - 0.04, zc1, zc1 + 0.85, "MAT_WhiteSteel", "FBTLR")   # sign (left blank)
    w.mb.cyl(7.3, wf - 0.3, 0.18, 3.0, zc0, "MAT_WhiteSteel")
    emit(w, w.mb, "Canopy", coll)

    # ---------------- podium terraces (field side): glass walls, fascias, rails
    for w, z0, zt in ((W_PL2, 3.86, FL["L2"]), (W_PL3, FL["L2"], 14.22)):
        cw(w.mb, 0, w.L, z0, zt - 0.5, glass=False, sp=1.5, transoms=(z0 + 2.7,))
        fascia(w.mb, 0, w.L, zt - 0.5, zt + 0.2, back=-0.5, roof=zt)
        rail(w.mb, 0, w.L, -0.3, zt + 0.2)
        emit(w, w.mb, "CW", coll)

    # ---------------- field-side decks: walls with garage vent slots, curbs, rails, ramp rail
    for w, top, slots in ((W_FTN, 3.08, [(7.0, 14.0), (15.8, 23.4)]),
                          (W_FTW, 3.86, [(1.5, 3.9), (5.8, 12.0), (13.9, 21.3), (23.3, 30.2), (31.8, 33.7)])):
        h = [(a, b, 0.6, 1.8) for a, b in slots]
        skin(w.mb, 0, w.L, -3.0, top + 0.15, h, m="MAT_CastStone", roof=top)
        for a, b in slots:
            w.mb.rect_w(a, b, 0.6, 1.8, -D + 0.02, 1, "MAT_Void")
        rail(w.mb, 0.1, w.L - 0.1, -0.2, top + 0.22)
        emit(w, w.mb, "Skin", coll)
    w = Wall("Deck_Ramp", (-45.04, -0.04), (-52.54, -0.38))
    z = lambda u: 3.0 - 3.0 * u / w.L
    w.mb.face([(0, -0.2, z(0) + 0.1), (w.L, -0.2, z(w.L) + 0.1), (w.L, -0.2, z(w.L) + 1.02), (0, -0.2, z(0) + 1.02)],
              (0, 1, 0), "MAT_GlassRail")
    for side, ww in (("F", -0.17), ("B", -0.23)):
        w.mb.face([(0, ww, z(0) + 1.02), (w.L, ww, z(w.L) + 1.02), (w.L, ww, z(w.L) + 1.07), (0, ww, z(0) + 1.07)],
                  (0, 1 if side == "F" else -1, 0), "MAT_MullionSilver")
    w.mb.face([(0, -0.23, z(0) + 1.07), (w.L, -0.23, z(w.L) + 1.07), (w.L, -0.17, z(w.L) + 1.07), (0, -0.17, z(0) + 1.07)],
              (0, 0, 1), "MAT_MullionSilver")
    emit(w, w.mb, "Rail", coll)

    # ---------------- corner fillers where an inset face meets a face that was not inset
    c = (38.35, -29.64)                                                  # SE corner (east agent's diagonal face)
    if not M["M_ForbesWing"].get("fne_done"):            # pass 2 (north_east.py) insets + skins the diagonal itself
        v = moved_vertex("M_ForbesWing", c)
        filler("Corner_SE_glass", coll, c, v, FL["L4"], FL["R"], "MAT_Glass", (0.89, -0.46))
        filler("Corner_SE_brick", coll, c, v, EB, FL["L4"], "MAT_Brick", (0.89, -0.46))
        filler("Corner_SE_base", coll, c, v, 3.0, EB, "MAT_Glass", (0.89, -0.46))
    c = (-15.96, -32.11)                                                 # west block / Coulter recess return
    filler("Corner_RecessW", coll, c, moved_vertex("M_ForbesWing", c), 18.6, PAR, "MAT_Brick", (0.86, 0.51))
    c = (-38.37, -15.96)                                                 # L4 terrace notch, back-wall corner
    filler("Corner_NotchW", coll, c, moved_vertex("M_ForbesWing", c), 18.6, FL["R"], "MAT_Glass", (-0.05, 1.0))
    c = (-27.50, -3.95)                                                  # L4 terrace notch, east corner
    filler("Corner_NotchE", coll, c, moved_vertex("M_ForbesWing", c), 18.6, FL["R"], "MAT_Glass", (-1.0, -0.05))

    for o in OBJS:
        if o.type == "MESH":
            for p in o.data.polygons:
                p.use_smooth = False
    return coll


LOG = massing_edits()
COLL_OBJ = build()
deps = bpy.context.evaluated_depsgraph_get()
tris = 0
for o in COLL_OBJ.objects:
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    ev.to_mesh_clear()
RESULT = {"objects": len(COLL_OBJ.objects), "triangles": tris, "massing_log": LOG}
