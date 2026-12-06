"""Build the freight train's vehicles in headless Blender and export one glb per vehicle type.

    blender -b --factory-startup --python blender/train/build_train.py -- \
        [--only sd70mac,tank] [--out public/models/train] [--render <dir>] [--blend <dir>]

Reads src/train/rollingStock.json (the numbers the runtime pose math uses: length over couplers, truck centres,
axle offsets, wheel diameter). Sources and estimates: blender/train/NOTES.md. Everything is procedural: boxes,
prisms, lathes and lofts with per-face vertex colours (one paint material), plus glass and headlamps on the
locomotive. Lettering is real font glyphs (Liberation Sans Bold) converted to meshes, never line strokes.

Frame: Blender X = the vehicle's right, Y = forward (the F end / cab of the locomotive), Z = up; the origin is at
top-of-rail height, midway between the truck pivots. The glTF export is Y-up, so in three.js the front points
to -Z (like the buggies) and the origin sits on the rail tops.

glb node contract (src/train/model.ts):
  <TYPE>           root empty (SD70MAC, BOXCAR, TANK, HOPPER, GONDOLA)
    BODY           carbody, frame, underframe, details, constant lettering: TrainPaint (vertex colours)
    GLASS          windows (locomotive only): TrainGlass
    LAMPS          headlights and ditch lights (locomotive only): TrainLamp
    MARKS_<k>      road number / reporting marks variant k (TrainPaint; extras {"text"}); show one per vehicle
    TRUCK_F        truck frame at the front pivot (0, +truckCentres/2, 0); +Y toward the vehicle's end
      AXLE_F<i>    wheelset (TrainWheel), origin on the axle centre: spins about local X
    TRUCK_R        the same truck mesh at the rear pivot, turned 180 degrees about Z
      AXLE_R<i>
    COUPLER_F      coupler (TrainPaint), origin on the coupler pivot at coupler height, pulling face +couplerReach
    COUPLER_R      along local +Y; the rear one is turned 180 degrees
Prints one `CMUSIM_RESULT {...}` line per vehicle (triangles per node, glb bytes).
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


SPEC = json.load(open(os.path.join(ROOT, "src", "train", "rollingStock.json"), encoding="utf-8"))
TYPES = {t["id"]: t for t in SPEC["types"]}
ONLY = set(filter(None, (arg("--only") or "").split(",")))
OUT = os.path.join(ROOT, arg("--out", "public/models/train"))
RENDER = arg("--render")
BLEND = arg("--blend")
COUPLER_Z = SPEC["couplerHeight"]
REACH = SPEC["couplerReach"]
RAIL_X = SPEC["gauge"] / 2 + 0.0365          # rail head centre (gauge is measured at the inside of the heads)

# fonts: real glyph outlines. Liberation Sans (SIL OFL) is metric-compatible with Helvetica / Arial, the face of
# most freight-car stencils. Looked up in the usual places; --font overrides.
FONT_CANDIDATES = [arg("--font"), "C:/Windows/Fonts/LiberationSans-Bold.ttf",
                   "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                   "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf",
                   "C:/Windows/Fonts/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
FONT_PATH = next((p for p in FONT_CANDIDATES if p and os.path.exists(p)), None)
CAP = 0.729                                  # cap height / em of Liberation Sans Bold

# ------------------------------------------------------------------------------------------------ colours (sRGB)
CSX_BLUE = "#1d2a47"
CSX_YELLOW = "#f2b419"
BLACK = "#17181a"
DARK = "#26282b"
GRILLE = "#0f1012"
TRUCK = "#232220"
RUST = "#5b3a29"
STEEL = "#8b8a86"
WHITE = "#e8e8e4"
LAMP_HOUSING = "#2a2b2d"
HOPPER_GREY = "#a9abab"
TANK_BLACK = "#1a1b1d"
GON_BROWN = "#58291d"
GON_INSIDE = "#4a2a1f"
BOX_RED = "#6c2a1d"
TREAD = "#6f6c67"
WHEEL_PLATE = "#3b2c24"


def hex_lin(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb) + (1.0,)


# ------------------------------------------------------------------------------------------------ mesh builder
class MB:
    """A bmesh with per-face vertex colours and primitive helpers. Faces always wind outward."""

    def __init__(self, name, grime=True):
        self.name = name
        self.grime = grime
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.float_color.new("Color")   # linear floats (a byte layer would take sRGB)
        self._cache = {}

    def face(self, verts, col, smooth=False, want=None):
        """New face from verts (BMVerts or points). `want` = a direction the normal must agree with."""
        vs = [v if isinstance(v, bmesh.types.BMVert) else self.bm.verts.new(Vector(v)) for v in verts]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.normal_update()
        if want is not None and f.normal.dot(Vector(want)) < 0:
            f.normal_flip()
        c = self._cache.get(col) or self._cache.setdefault(col, hex_lin(col))
        if self.grime:
            # road grime: darker toward the rails, plus a faint per-face variation so big panels don't read as plastic
            z = f.calc_center_median().z
            k = 0.80 + 0.20 * min(1.0, max(0.0, (z - 0.3) / 2.2))
            k *= 0.97 + 0.03 * ((hash((round(f.calc_center_median().x, 2), round(f.calc_center_median().y, 2), round(z, 2))) % 1000) / 1000)
            c = (c[0] * k, c[1] * k * 0.99, c[2] * k * 0.97, 1.0)
        for lp in f.loops:
            lp[self.col] = c
        f.smooth = smooth
        return f

    # -- boxes
    def box(self, lo, hi, col, skip=(), rot=None, pivot=None):
        """Axis-aligned box from corner lo to hi (then optionally rotated by `rot` about `pivot`). `col` is a hex or
        {'+x': hex, ..., 'default': hex}; `skip` lists faces to leave out ('-z', '+y', ...)."""
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        quads = {
            "+x": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            "-x": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
            "+y": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
            "-y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            "+z": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
            "-z": [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)],
        }
        out = []
        for k, q in quads.items():
            if k in skip:
                continue
            c = col.get(k, col.get("default")) if isinstance(col, dict) else col
            pts = [Vector(p) for p in q]
            if rot is not None:
                pv = Vector(pivot or (0, 0, 0))
                pts = [pv + rot @ (p - pv) for p in pts]
            out.append(self.face(pts, c))
        return out

    def bx(self, cx, cy, cz, sx, sy, sz, col, skip=()):
        """Box by centre and size."""
        return self.box((cx - sx / 2, cy - sy / 2, cz - sz / 2), (cx + sx / 2, cy + sy / 2, cz + sz / 2), col, skip)

    # -- prisms (a 2D polygon extruded along an axis)
    def prism(self, poly, axis, w0, w1, col, caps=(True, True), colf=None, smooth=False):
        """poly: [(u, v)] in the plane across `axis` ('x': (y, z); 'y': (x, z); 'z': (x, y)). Extruded from w0 to w1.
        colf(normal, centre) -> hex overrides col per face."""
        def P(u, v, w):
            return Vector((w, u, v)) if axis == "x" else Vector((u, w, v)) if axis == "y" else Vector((u, v, w))
        area = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
        if area < 0:
            poly = list(reversed(poly))
        cu = sum(p[0] for p in poly) / len(poly)
        cv = sum(p[1] for p in poly) / len(poly)
        W = P(0, 0, 1) - P(0, 0, 0)
        faces = []
        a = [self.bm.verts.new(P(u, v, w0)) for u, v in poly]
        b = [self.bm.verts.new(P(u, v, w1)) for u, v in poly]
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            du, dv = poly[j][0] - poly[i][0], poly[j][1] - poly[i][1]
            out = P(dv, -du, 0) - P(0, 0, 0)                      # right of a CCW edge = outward
            pts = [a[i], a[j], b[j], b[i]]
            centre = sum((v.co for v in pts), Vector()) / 4
            c = colf(out.normalized(), centre) if colf else col
            f = self.face(pts, c, smooth=smooth, want=out)
            faces.append(f)
        if caps[0]:
            centre = P(cu, cv, w0)
            faces.append(self.face(list(a), colf(-W, centre) if colf else col, want=-W))
        if caps[1]:
            centre = P(cu, cv, w1)
            faces.append(self.face(list(b), colf(W, centre) if colf else col, want=W))
        return faces

    # -- lathes (a profile revolved about an axis)
    def lathe(self, profile, origin, axis, segs, col, smooth=True, closed=False, phase=0.0, colf=None):
        """profile: [(a, r)] along the axis (a) at radius r, in order around the outline. `closed` joins the last
        point back to the first. Faces point away from the solid (right of the outline when it runs a-forward on
        the outside). colf(i_edge) -> hex per profile edge."""
        o = Vector(origin)
        ax = Vector(axis).normalized()
        ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
        e1 = ax.cross(ref).normalized()
        e2 = ax.cross(e1).normalized()
        area = 0.0
        if closed:
            pts = profile
            area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        rings = []
        for a, r in profile:
            ring = []
            for k in range(segs):
                t = phase + 2 * math.pi * k / segs
                ring.append(self.bm.verts.new(o + ax * a + (e1 * math.cos(t) + e2 * math.sin(t)) * r))
            rings.append(ring)
        faces = []
        npf = len(profile) if closed else len(profile) - 1
        for i in range(npf):
            j = (i + 1) % len(profile)
            (a0, r0), (a1, r1) = profile[i], profile[j]
            da, dr = a1 - a0, r1 - r0
            # outward normal in the (a, r) half plane: for an open profile running +a on the outside, (-dr, da)
            na, nr = (-dr, da)
            if closed and area > 0:
                na, nr = (dr, -da)
            c = colf(i) if colf else col
            for k in range(segs):
                kk = (k + 1) % segs
                t = phase + 2 * math.pi * (k + 0.5) / segs
                radial = e1 * math.cos(t) + e2 * math.sin(t)
                want = ax * na + radial * nr
                if rings[i][k] is rings[j][k]:
                    continue
                pts = [rings[i][k], rings[i][kk], rings[j][kk], rings[j][k]]
                if r0 < 1e-6:
                    pts = [rings[i][k], rings[j][kk], rings[j][k]]
                elif r1 < 1e-6:
                    pts = [rings[i][k], rings[i][kk], rings[j][k]]
                faces.append(self.face(pts, c, smooth=smooth, want=want))
        return faces, rings

    def disc(self, centre, normal, r, segs, col, phase=0.0):
        n = Vector(normal).normalized()
        ref = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
        e1 = n.cross(ref).normalized()
        e2 = n.cross(e1).normalized()
        c = Vector(centre)
        pts = [c + (e1 * math.cos(phase + 2 * math.pi * k / segs) + e2 * math.sin(phase + 2 * math.pi * k / segs)) * r for k in range(segs)]
        return self.face(pts, col, want=n)

    def cyl(self, p0, p1, r, segs, col, caps=True, smooth=True, phase=None):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        ph = math.pi / segs if phase is None else phase
        faces, _ = self.lathe([(0, r), (L, r)], p0, d, segs, col, smooth=smooth, phase=ph)
        if caps:
            faces.append(self.disc(p0, -d, r, segs, col, ph))
            faces.append(self.disc(p1, d, r, segs, col, ph))
        return faces

    def rod(self, pts, r, col, segs=4):
        """A bent bar through pts (handrails, grab irons, ladder stiles): square section by default, no caps."""
        for a, b in zip(pts[:-1], pts[1:]):
            self.cyl(a, b, r, segs, col, caps=False, smooth=False, phase=math.pi / 4)

    def decal(self, centre, normal, right, w, h, col, lift=0.004):
        """A flat quad lying on a surface (seams, grilles, reflective strips): 2 triangles."""
        n = Vector(normal).normalized()
        rt = Vector(right).normalized()
        up = n.cross(rt)
        c = Vector(centre) + n * lift
        pts = [c - rt * w / 2 - up * h / 2, c + rt * w / 2 - up * h / 2, c + rt * w / 2 + up * h / 2, c - rt * w / 2 + up * h / 2]
        return self.face(pts, col, want=n)

    def loft(self, rings, col, caps=(False, False), smooth=False, colf=None):
        """Quads between consecutive rings of equal length (closed loops); caps close the first / last ring."""
        vr = [[self.bm.verts.new(Vector(p)) for p in ring] for ring in rings]
        cen = sum((Vector(p) for ring in rings for p in ring), Vector()) / sum(len(r) for r in rings)
        faces = []
        for i in range(len(vr) - 1):
            rc = sum((Vector(p) for p in rings[i] + rings[i + 1]), Vector()) / (2 * len(rings[i]))
            n = len(vr[i])
            for k in range(n):
                kk = (k + 1) % n
                pts = [vr[i][k], vr[i][kk], vr[i + 1][kk], vr[i + 1][k]]
                fc = sum((v.co for v in pts), Vector()) / 4
                c = colf(fc) if colf else col
                faces.append(self.face(pts, c, smooth=smooth, want=fc - rc))
        for flag, ring, other in ((caps[0], vr[0], vr[1]), (caps[1], vr[-1], vr[-2])):
            if flag:
                rc = sum((v.co for v in ring), Vector()) / len(ring)
                oc = sum((v.co for v in other), Vector()) / len(other)
                faces.append(self.face(list(ring), col, want=rc - oc))
        return faces

    # -- lettering from real font glyphs
    def text(self, s, origin, right, up, cap, col, align="CENTER", stretch=1.0, lift=0.006, spacing=1.0):
        """Glyph outlines of `s` (Liberation Sans Bold) as flat faces on a surface. origin = the baseline point at
        the alignment anchor, right / up = the reading direction and the up of the letters (the face normal is
        right x up). cap = cap height (m)."""
        if not FONT_PATH:
            raise RuntimeError("no font found: pass --font <ttf>")
        font = bpy.data.fonts.load(FONT_PATH, check_existing=True)
        cu = bpy.data.curves.new("txt", "FONT")
        cu.body = s
        cu.font = font
        cu.size = cap / CAP
        cu.align_x = align
        cu.align_y = "BOTTOM_BASELINE"
        cu.resolution_u = 3
        cu.space_character = spacing
        ob = bpy.data.objects.new("txt", cu)
        bpy.context.scene.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        rt, upv = Vector(right).normalized(), Vector(up).normalized()
        n = rt.cross(upv)
        o = Vector(origin) + n * lift
        vmap = [self.bm.verts.new(o + rt * (v.co.x * stretch) + upv * v.co.y) for v in me.vertices]
        count = 0
        for p in me.polygons:
            f = self.face([vmap[i] for i in p.vertices], col, want=n)
            count += 1 if f else 0
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        bpy.data.meshes.remove(me)
        return count

    def both_sides(self, fn):
        """Call fn(sign) for the left (-1) and right (+1) side."""
        for s in (-1, 1):
            fn(s)


def side_text(mb, s, x, y, z, cap, col, text, mirror=True, **kw):
    """Lettering on a vehicle side at |x|, reading left to right for a viewer outside (s = -1 left, +1 right).
    y is the anchor as seen on the RIGHT side; with `mirror` the left side mirrors it so both sides read the same
    way (freight-car stencils), without it the anchor stays at the same y (lettering tied to the cab or hood)."""
    yy = y if (s > 0 or not mirror) else -y
    return mb.text(text, (s * x, yy, z), (0, s, 0), (0, 0, 1), cap, col, **kw)


def end_text(mb, e, y, x, z, cap, col, text, **kw):
    """Lettering on an end face at |y| (e = +1 front, -1 rear), x as seen from outside."""
    return mb.text(text, (-e * x, e * y, z), (-e, 0, 0), (0, 0, 1), cap, col, **kw)


# ------------------------------------------------------------------------------------------------ materials
def material(name, rough, metal=0.0, alpha=1.0, base=(0.8, 0.8, 0.8, 1.0), emit=None, vcol=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Base Color"].default_value = base
    if emit:
        bsdf.inputs["Emission Color"].default_value = emit
        bsdf.inputs["Emission Strength"].default_value = 2.0
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except AttributeError:
            m.blend_method = "BLEND"
    elif vcol:
        attr = nt.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Color"
        nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    return m


MATS = {}


def mats():
    MATS["paint"] = material("TrainPaint", 0.62, 0.1)
    MATS["wheel"] = material("TrainWheel", 0.45, 0.55)
    MATS["glass"] = material("TrainGlass", 0.05, 0.0, alpha=0.5, base=(0.03, 0.045, 0.06, 1.0), vcol=False)
    MATS["lamp"] = material("TrainLamp", 0.2, 0.0, base=(1.0, 0.95, 0.8, 1.0), emit=(1.0, 0.92, 0.75, 1.0), vcol=False)


def to_object(mb, name, mat, parent=None, loc=(0, 0, 0), rot_z=0.0):
    me = bpy.data.meshes.new(name)
    mb.bm.to_mesh(me)
    mb.bm.free()
    if me.color_attributes.get("Color"):
        me.color_attributes.active_color_name = "Color"
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = (0, 0, rot_z)
    return ob


def linked(name, me, parent, loc, rot_z=0.0, rot_x=0.0):
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = (rot_x, 0, rot_z)
    return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons) if ob.type == "MESH" else 0


# ------------------------------------------------------------------------------------------------ shared running gear
def wheelset(r, segs, name="WHEELSET"):
    """Two wheels on an axle, origin on the axle centre, axle along X. Tread on the rail heads (|x| = RAIL_X).
    Roller-bearing end caps turn with the axle (they carry three bolt heads so the spin shows)."""
    mb = MB(name)
    tw = 0.14                       # wheel width (5.5 in)
    xo = RAIL_X + 0.075             # outer face
    xi = xo - tw                    # flange side (inner)
    fl = 0.028                      # flange height
    for s in (-1, 1):
        # outline in (a = x, r), running around the wheel's cross-section
        prof = [(xo, 0.10), (xo, r - 0.03), (xo - 0.02, r), (xi + 0.01, r + 0.003), (xi, r + fl),
                (xi - 0.012, r - 0.04), (xi + 0.03, r - 0.08), (xi + 0.03, 0.12)]
        if s < 0:
            prof = [(-a, rr) for a, rr in prof]
        def colf(i, n=len(prof)):
            return TREAD if i in (1, 2, 3, 4) else WHEEL_PLATE
        mb.lathe(prof, (0, 0, 0), (1, 0, 0), segs, WHEEL_PLATE, smooth=False, closed=True, colf=colf)
        # hub face
        mb.disc((s * xo, 0, 0), (s, 0, 0), 0.10, 8, RUST)
        # bearing end cap outside the wheel (in the truck's journal), with bolt heads
        mb.cyl((s * (xo + 0.08), 0, 0), (s * (xo + 0.24), 0, 0), 0.105, 8, DARK, caps=False)
        mb.disc((s * (xo + 0.24), 0, 0), (s, 0, 0), 0.105, 8, DARK)
        for k in range(3):
            t = 2 * math.pi * k / 3
            mb.bx(s * (xo + 0.255), 0.06 * math.cos(t), 0.06 * math.sin(t), 0.03, 0.035, 0.035, STEEL, skip=("-x" if s > 0 else "+x",))
    mb.cyl((-xi + 0.02, 0, 0), (xi - 0.02, 0, 0), 0.095, 8, RUST, caps=False)
    return mb


def coupler_mesh():
    """Type E/F coupler: shank from the pivot (origin) to the knuckle head; pulling face at +REACH on +Y."""
    mb = MB("COUPLER")
    mb.bx(0, 0.18, 0, 0.17, 0.42, 0.15, DARK)                         # shank
    mb.bx(0, 0.47, 0, 0.30, 0.20, 0.30, DARK)                         # head
    mb.bx(0.10, REACH - 0.06, 0, 0.13, 0.12, 0.26, DARK)              # knuckle
    mb.bx(-0.11, REACH - 0.08, 0, 0.09, 0.14, 0.22, DARK)             # guard arm
    mb.bx(0, 0.5, 0.17, 0.05, 0.08, 0.05, RUST)                       # lock lift
    return mb


def htcr_truck(wr):
    """EMD HTCR three-axle radial truck (SD70MAC). +Y toward the vehicle's end. Axles from the spec."""
    t = TYPES["sd70mac"]
    ax = t["axles"]
    mb = MB("TRUCK")
    y_out, y_in = max(ax) + 0.55, min(ax) - 0.55
    for s in (-1, 1):
        x0, x1 = s * 0.94, s * 1.14
        # side frame: a deep box girder over the journals, with pedestal legs down past each journal box
        top = [(y_in, 0.80), (y_in + 0.25, 0.70), (y_out - 0.25, 0.70), (y_out, 0.80), (y_out, 1.06), (y_out - 0.3, 1.13),
               (y_in + 0.3, 1.13), (y_in, 1.06)]
        mb.prism(top, "x", min(x0, x1), max(x0, x1), TRUCK)
        for a in ax:
            # journal box + bearing adapter, coil springs above it
            mb.box((min(x0, x1) + 0.02 * s, a - 0.22, wr - 0.20), (max(x0, x1) + 0.02 * s, a + 0.22, wr + 0.12), TRUCK)
            for dy in (-0.15, 0.15):
                mb.cyl((s * 1.04, a + dy, wr + 0.12), (s * 1.04, a + dy, 0.70), 0.075, 6, RUST, caps=False)
            # pedestal jaws either side of the journal box
            for dy in (-0.27, 0.27):
                mb.bx(s * 1.04, a + dy, wr - 0.02, 0.18, 0.08, 0.52, TRUCK)
            # brake unit (tread brake) beside the wheel, inboard of the frame
            mb.bx(s * 0.84, a + (0.62 if a < max(ax) else -0.62), wr + 0.05, 0.22, 0.30, 0.26, DARK)
        # sand box on the outer end
        mb.bx(s * 1.04, y_out - 0.1, 0.92, 0.26, 0.35, 0.3, TRUCK)
        # yaw damper (diagonal bar)
        mb.rod([(s * 1.17, y_in + 0.6, 0.95), (s * 1.17, (ax[0] + ax[1]) / 2, 0.82)], 0.04, DARK, segs=6)
    # transoms and bolster between the side frames
    for yy in (ax[1] + 0.95, ax[1] - 0.95):
        mb.bx(0, yy, 0.98, 1.88, 0.32, 0.22, TRUCK, skip=("-x", "+x"))
    # traction motors between the axles (hung on each axle, inboard)
    for a in ax:
        mid = a - 0.55 if a > min(ax) + 0.1 else a + 0.55
        mb.cyl((-0.62, mid, wr - 0.02), (0.62, mid, wr - 0.02), 0.34, 10, DARK, caps=True)
    return mb


def freight_truck(wr):
    """Three-piece 100-ton freight truck (Barber S-2 / ASF Ride Control type), 5 ft 10 in wheelbase."""
    mb = MB("TRUCK")
    a = 0.889
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.91, s * 1.07))
        # side frame: top member over the journals, tension member dipping under the bolster window, two columns
        topm = [(-1.17, 0.47), (-1.17, 0.63), (-0.55, 0.76), (0.55, 0.76), (1.17, 0.63), (1.17, 0.47), (0.55, 0.62), (-0.55, 0.62)]
        mb.prism(topm, "x", x0, x1, TRUCK)
        botm = [(-1.02, 0.43), (-0.40, 0.21), (0.40, 0.21), (1.02, 0.43), (0.92, 0.51), (0.36, 0.31), (-0.36, 0.31), (-0.92, 0.51)]
        mb.prism(botm, "x", x0, x1, TRUCK)
        for yy in (-0.38, 0.38):
            mb.bx((x0 + x1) / 2, yy, 0.47, x1 - x0, 0.07, 0.32, TRUCK)
        # pedestal jaws / bearing adapters over the journals
        for yy in (-a, a):
            mb.bx((x0 + x1) / 2, yy, wr + 0.10, x1 - x0 + 0.02, 0.32, 0.12, TRUCK)
        # spring nest in the window
        for yy in (-0.22, 0, 0.22):
            mb.cyl((s * 0.99, yy, 0.32), (s * 0.99, yy, 0.49), 0.075, 6, RUST, caps=False)
        # bolster end in the window
        mb.bx(s * 0.99, 0, 0.56, 0.22, 0.62, 0.14, TRUCK)
    # bolster across, brake beams, centre plate
    mb.bx(0, 0, 0.58, 1.86, 0.40, 0.20, TRUCK, skip=("-x", "+x"))
    for yy in (-0.62, 0.62):
        mb.cyl((-0.86, yy, 0.40), (0.86, yy, 0.40), 0.045, 6, DARK, caps=False)
        for s in (-1, 1):
            mb.bx(s * RAIL_X, yy * 0.93, 0.42, 0.10, 0.10, 0.20, DARK)  # brake heads on the treads
    mb.cyl((0, 0, 0.68), (0, 0, 0.73), 0.20, 10, DARK, caps=True)
    return mb


def running_gear(root, t, truck_mb, wr, wsegs):
    """TRUCK_F / TRUCK_R (one shared mesh) with AXLE_* wheelsets and COUPLER_F / COUPLER_R."""
    T2 = t["truckCentres"] / 2
    paint, wheel = MATS["paint"], MATS["wheel"]
    tf = to_object(truck_mb, "TRUCK_F", paint, root, (0, T2, 0))
    tr = linked("TRUCK_R", tf.data, root, (0, -T2, 0), rot_z=math.pi)
    ws = to_object(wheelset(wr, wsegs), "AXLE_F1", wheel, tf, (0, t["axles"][0], wr))
    nodes = [tf, tr, ws]
    for i, a in enumerate(t["axles"]):
        if i:
            nodes.append(linked(f"AXLE_F{i + 1}", ws.data, tf, (0, a, wr)))
        nodes.append(linked(f"AXLE_R{i + 1}", ws.data, tr, (0, a, wr)))
    pivot = t["length"] / 2 - REACH
    cf = to_object(coupler_mesh(), "COUPLER_F", paint, root, (0, pivot, COUPLER_Z))
    cr = linked("COUPLER_R", cf.data, root, (0, -pivot, COUPLER_Z), rot_z=math.pi)
    return nodes + [cf, cr]


# ------------------------------------------------------------------------------------------------ freight car parts
def car_underframe(mb, t, floor_z, half_w, stub=False, sill_z=(0.66, 1.06)):
    """Centre sill (or stub sills), body bolsters, draft gear / strikers, end sills, uncoupling levers,
    air brake equipment, sill steps."""
    Lh = t["length"] / 2
    T2 = t["truckCentres"] / 2
    ys = Lh - 0.40                            # striker face
    z0, z1 = sill_z
    if stub:
        for e in (-1, 1):
            mb.box((-0.2, min(e * (T2 - 1.3), e * ys), z0), (0.2, max(e * (T2 - 1.3), e * ys), z1), DARK)
    else:
        mb.box((-0.2, -ys, z0), (0.2, ys, z1), DARK)
    for e in (-1, 1):
        mb.box((-half_w + 0.05, e * T2 - 0.25, 0.86), (half_w - 0.05, e * T2 + 0.25, floor_z), DARK, skip=("-x", "+x"))
        # striker casting around the coupler and the draft gear pocket
        mb.bx(0, e * (ys - 0.10), COUPLER_Z, 0.62, 0.20, 0.50, DARK)
        mb.decal((0, e * ys, COUPLER_Z), (0, e, 0), (1, 0, 0), 0.30, 0.26, GRILLE)
        # uncoupling lever across the end
        mb.rod([(0.15, e * (ys + 0.05), COUPLER_Z + 0.22), (half_w - 0.15, e * (ys + 0.05), COUPLER_Z + 0.22),
                (half_w - 0.05, e * (ys - 0.05), COUPLER_Z + 0.15)], 0.016, STEEL)
        # sill steps (stirrups) at the four corners, with a grab iron above
        for s in (-1, 1):
            xs = s * (half_w - 0.02)
            y_a, y_b = e * (ys - 0.62), e * (ys - 0.18)
            mb.rod([(xs, y_a, floor_z - 0.12), (xs, y_a, 0.42), (xs, y_b, 0.42), (xs, y_b, floor_z - 0.12)], 0.018, STEEL)
    # air brake: reservoir, control valve, brake cylinder (B end half)
    mb.cyl((0.55, -2.6, 0.82), (0.55, -1.4, 0.82), 0.19, 10, DARK)
    mb.bx(0.62, -0.9, 0.86, 0.32, 0.36, 0.30, DARK)
    mb.cyl((-0.5, -2.3, 0.86), (-0.5, -1.8, 0.86), 0.15, 8, DARK)
    mb.rod([(-0.32, -ys + 0.2, 0.84), (-0.32, ys - 0.2, 0.84)], 0.025, DARK, segs=6)   # train line


def side_ladder(mb, s, y_end, e, z0, z1, x, rungs=None, width=0.46):
    """Ladder on a car side near an end: stiles and rungs (rods), mounted just proud of the side at |x|."""
    xs = s * (x + 0.04)
    ya, yb = e * y_end, e * (y_end - width)
    mb.rod([(xs, ya, z0), (xs, ya, z1)], 0.016, STEEL)
    mb.rod([(xs, yb, z0), (xs, yb, z1)], 0.016, STEEL)
    n = rungs or max(2, int((z1 - z0) / 0.42))
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        mb.rod([(xs, ya, z), (xs, yb, z)], 0.013, STEEL)
        mb.rod([(s * x, ya, z), (xs, ya, z)], 0.01, STEEL)


def brake_wheel(mb, y, z, x=0.0, facing=-1):
    """Vertical hand-brake wheel on the B end (housing + wheel rim + spokes)."""
    mb.bx(x, y + facing * 0.06, z - 0.18, 0.22, 0.10, 0.45, DARK)
    o = (x, y + facing * 0.16, z)
    mb.lathe([(0, 0.29), (0.035, 0.29), (0.035, 0.25), (0, 0.25)], o, (0, facing, 0), 14, DARK, smooth=False, closed=True)
    for k in range(3):
        t = math.pi * k / 3
        p0 = Vector(o) + Vector((math.cos(t), 0, math.sin(t))) * 0.26
        p1 = Vector(o) - Vector((math.cos(t), 0, math.sin(t))) * 0.26
        mb.rod([p0, p1], 0.014, DARK)


def data_block(mb, s, y, z, lines, cap=0.06, col=WHITE, x=1.5):
    for i, line in enumerate(lines):
        side_text(mb, s, x, y, z - i * cap * 1.6, cap, col, line, align="LEFT")


# ------------------------------------------------------------------------------------------------ locomotive
def build_sd70mac(root, t):
    mb = MB("BODY")
    L, T2 = t["length"], t["truckCentres"] / 2
    FE = L / 2 - 0.62                         # frame end (pilot face); coupler face 0.62 beyond
    DECK = 1.842                               # walkway / underframe top (72.5 in)
    SILL = 1.42
    HWF = 1.55                                 # half width of frame and cab (10 ft 3 in overall)
    HWH = 1.03                                 # half width of the long hood
    NOSE_F, CAB_F, CAB_R = FE - 0.90, FE - 2.45, FE - 5.60
    RAD_F, HOOD_R = -5.10, -FE + 0.95
    HOOD_TOP, CAB_TOP = 4.484, 4.763

    # frame and deck: blue sills with reflective strips, black walkway
    mb.box((-HWF, -FE, SILL), (HWF, FE, DECK), {"+z": BLACK, "-z": BLACK, "default": CSX_BLUE})
    for s in (-1, 1):
        for i in range(14):
            y = -FE + 1.0 + i * (2 * FE - 2.0) / 13
            mb.decal((s * HWF, y, SILL + 0.2), (s, 0, 0), (0, s, 0), 0.30, 0.07, CSX_YELLOW)
    # pilots with plow (front) and end sills
    for e in (-1, 1):
        mb.box((-HWF + 0.05, min(e * (FE - 0.18), e * FE), 0.42), (HWF - 0.05, max(e * (FE - 0.18), e * FE), SILL),
               {"default": CSX_BLUE, "-z": BLACK})
        mb.decal((0, e * FE, COUPLER_Z), (0, e, 0), (1, 0, 0), 0.52, 0.40, GRILLE)
        for s in (-1, 1):   # yellow/black stripes on the pilot face
            mb.decal((s * 0.95, e * FE, 0.78), (0, e, 0), (1, 0, 0), 0.65, 0.18, CSX_YELLOW)
        if e > 0:
            # snowplow: a V-shaped blade ahead of the pilot
            tip, back = FE + 0.28, FE - 0.05
            for s in (-1, 1):
                mb.face([(0, tip, 0.13), (s * (HWF - 0.1), back, 0.13), (s * (HWF - 0.1), back, 0.62), (0, tip, 0.70)], BLACK,
                        want=(s * 0.5, 1, 0.2))
        # air / MU hoses hanging beside the coupler
        for x in (-0.55, -0.35, 0.35, 0.55):
            mb.rod([(x, e * (FE + 0.02), 0.95), (x, e * (FE + 0.12), 0.70), (x, e * (FE + 0.10), 0.52)], 0.03, BLACK, segs=4)
        # corner steps: stringer plates and three treads, opening to the side, grab irons in yellow
        for s in (-1, 1):
            ya, yb = e * (FE - 0.12), e * (FE - 0.80)
            for yy in (ya, yb):
                mb.box((s * HWF - 0.48 if s > 0 else -HWF, min(yy, yy + e * 0.04), 0.36),
                       (HWF if s > 0 else -HWF + 0.48, max(yy, yy + e * 0.04), SILL), CSX_BLUE)
            for k, z in enumerate((0.42, 0.82, 1.22)):
                xi = s * (HWF - 0.46 + k * 0.0)
                mb.box((min(xi, s * HWF), min(ya, yb), z - 0.03), (max(xi, s * HWF), max(ya, yb), z), BLACK)
            mb.rod([(s * (HWF + 0.04), ya, 0.45), (s * (HWF + 0.04), ya, DECK + 1.05)], 0.02, CSX_YELLOW)
            mb.rod([(s * (HWF + 0.04), yb, 0.45), (s * (HWF + 0.04), yb, DECK + 1.05)], 0.02, CSX_YELLOW)
        # end railings: stanchions and rails across the platform
        ye = e * (FE - 0.05)
        for s in (-1, 1):
            mb.rod([(s * (HWF - 0.05), ye, DECK), (s * (HWF - 0.05), ye, DECK + 1.05)], 0.022, CSX_YELLOW)
            mb.rod([(s * 0.55, ye, DECK), (s * 0.55, ye, DECK + 1.05)], 0.022, CSX_YELLOW)
            mb.rod([(s * (HWF - 0.05), ye, DECK + 1.05), (s * 0.55, ye, DECK + 1.05)], 0.022, CSX_YELLOW)
            mb.rod([(s * (HWF - 0.05), ye, DECK + 0.55), (s * 0.55, ye, DECK + 0.55)], 0.018, CSX_YELLOW)
        # ditch lights housings on the front corners (lamps in LAMPS)
        if e > 0:
            for s in (-1, 1):
                mb.bx(s * 1.18, FE - 0.10, DECK + 0.14, 0.22, 0.16, 0.24, LAMP_HOUSING)

    # side handrails along the long hood (blue, stanchions every ~1.6 m)
    for s in (-1, 1):
        ys = [CAB_R - 0.05] + [CAB_R - 0.05 - (CAB_R - 0.05 + FE - 0.95) * i / 8 for i in range(1, 9)]
        for y in ys:
            mb.rod([(s * (HWF - 0.04), y, DECK), (s * (HWF - 0.04), y, DECK + 1.0)], 0.02, CSX_BLUE)
        mb.rod([(s * (HWF - 0.04), ys[0], DECK + 1.0), (s * (HWF - 0.04), ys[-1], DECK + 1.0)], 0.022, CSX_BLUE)

    # fuel tank (22 ft 10 in, ~5000 gal) and air reservoirs
    ft = [(-1.40, SILL), (1.40, SILL), (1.40, 0.86), (1.12, 0.56), (-1.12, 0.56), (-1.40, 0.86)]
    mb.prism(ft, "y", -3.48, 3.48, BLACK)
    for s in (-1, 1):
        mb.decal((s * 1.40, 2.6, 1.10), (s, 0, 0), (0, s, 0), 0.12, 0.30, WHITE)   # fuel gauge
        mb.cyl((s * 0.62, 3.62, 1.12), (s * 0.62, 4.40, 1.12), 0.22, 10, DARK)       # air reservoirs
        mb.cyl((s * 0.62, -3.62, 1.12), (s * 0.62, -4.40, 1.12), 0.22, 10, DARK)
    # truck bolster pads under the frame
    for e in (-1, 1):
        mb.bx(0, e * T2 + e * (-0.4), SILL - 0.16, 1.9, 0.9, 0.32, DARK, skip=("+z",))

    # short hood (nose): yellow, black on top (YN3), front door outline, headlights and number boards
    nose = [(CAB_F, DECK), (NOSE_F, DECK), (NOSE_F, 3.10), (NOSE_F - 0.28, 3.36), (CAB_F, 3.52)]
    def nose_col(n, c):
        return BLACK if n.z > 0.55 else CSX_YELLOW
    mb.prism(nose, "x", -1.22, 1.22, CSX_YELLOW, colf=nose_col)
    for s in (-1, 1):        # chamfered front corners
        mb.face([(s * 1.22, NOSE_F, DECK), (s * 1.22, NOSE_F, 3.10), (s * 1.12, NOSE_F + 0.001, 3.10), (s * 1.12, NOSE_F + 0.001, DECK)], CSX_YELLOW, want=(s, 1, 0))
    for dx in (-0.40, 0.40):
        mb.decal((dx, NOSE_F, 2.30), (0, 1, 0), (1, 0, 0), 0.025, 0.95, GRILLE)
    mb.decal((0, NOSE_F, 2.78), (0, 1, 0), (1, 0, 0), 0.80, 0.025, GRILLE)
    mb.decal((0, NOSE_F, 2.50), (0, 1, 0), (1, 0, 0), 0.40, 0.40, GRILLE)          # door window frame (glass on top)
    mb.bx(0, NOSE_F + 0.06, 2.95, 0.70, 0.12, 0.26, LAMP_HOUSING)                  # headlight housing
    for s in (-1, 1):
        mb.bx(s * 0.78, NOSE_F + 0.04, 2.95, 0.48, 0.08, 0.20, LAMP_HOUSING)       # number board frames
        mb.decal((s * 0.78, NOSE_F + 0.08, 2.95), (0, 1, 0), (1, 0, 0), 0.44, 0.16, WHITE, lift=0.002)

    # cab: yellow sides and front, blue roof and rear wall
    cab = [(-HWF, DECK), (HWF, DECK), (HWF, 4.58), (1.30, 4.71), (0, CAB_TOP), (-1.30, 4.71), (-HWF, 4.58)]
    def cab_col(n, c):
        if n.z > 0.5:
            return CSX_BLUE
        if n.y < -0.9:
            return CSX_BLUE
        return CSX_YELLOW
    mb.prism(cab, "y", CAB_R, CAB_F, CSX_YELLOW, colf=cab_col)
    # roof overhang lip, sun visors, horn, antennas
    for s in (-1, 1):
        mb.box((s * HWF - 0.02 if s > 0 else -HWF - 0.03, CAB_R, 4.54), (HWF + 0.03 if s > 0 else -HWF + 0.02, CAB_F + 0.04, 4.60), CSX_BLUE)
        mb.bx(s * 0.70, CAB_F + 0.10, 4.55, 0.95, 0.20, 0.025, BLACK)
    mb.cyl((0.25, CAB_R + 0.9, CAB_TOP), (0.25, CAB_R + 0.9, CAB_TOP + 0.10), 0.05, 6, DARK)
    for k, dx in enumerate((-0.15, 0.0, 0.15)):
        mb.cyl((0.25 + dx, CAB_R + 0.9, CAB_TOP + 0.13), (0.25 + dx, CAB_R + 0.9 + (0.25 + 0.08 * k) * (1 if k != 1 else -1), CAB_TOP + 0.13), 0.04, 6, DARK)
    mb.bx(-0.6, CAB_R + 1.4, CAB_TOP + 0.03, 0.35, 0.35, 0.06, DARK)
    mb.rod([(-0.9, CAB_R + 0.6, CAB_TOP - 0.02), (-0.9, CAB_R + 0.6, CAB_TOP + 0.35)], 0.012, BLACK)
    # window frames (glass in GLASS)
    for dx in (-0.66, 0.66):
        mb.decal((dx, CAB_F, 4.08), (0, 1, 0), (1, 0, 0), 1.12, 0.92, BLACK)
    for s in (-1, 1):
        for yc in (CAB_F - 0.75, CAB_F - 1.75):
            mb.decal((s * HWF, yc, 3.98), (s, 0, 0), (0, s, 0), 0.90, 0.82, BLACK)
        mb.decal((s * 1.30, CAB_R, 3.98), (0, -1, 0), (1, 0, 0), 0.40, 0.70, BLACK)
        # cab side grab irons beside the rear walkway door
        mb.rod([(s * (HWF + 0.04), CAB_R + 0.15, DECK + 0.3), (s * (HWF + 0.04), CAB_R + 0.15, DECK + 1.6)], 0.016, CSX_YELLOW)

    # long hood: blue, door seams, engine air intakes, dynamic brake hatch, exhaust stack
    hood = [(-HWH, DECK), (HWH, DECK), (HWH, HOOD_TOP - 0.12), (HWH - 0.11, HOOD_TOP), (-HWH + 0.11, HOOD_TOP), (-HWH, HOOD_TOP - 0.12)]
    mb.prism(hood, "y", RAD_F, CAB_R, CSX_BLUE, caps=(False, False))
    for s in (-1, 1):
        n = 12
        for i in range(n + 1):
            y = RAD_F + 0.3 + (CAB_R - RAD_F - 0.6) * i / n
            mb.decal((s * HWH, y, (DECK + HOOD_TOP - 0.15) / 2), (s, 0, 0), (0, s, 0), 0.02, HOOD_TOP - DECK - 0.35, "#141c30")
        for i in range(4):
            y = RAD_F + 0.65 + i * 0.95
            mb.decal((s * HWH, y, 3.85), (s, 0, 0), (0, s, 0), 0.80, 0.70, GRILLE)          # inertial filter intakes
        mb.decal((s * HWH, CAB_R - 1.2, 3.95), (s, 0, 0), (0, s, 0), 1.5, 0.55, GRILLE)       # DB blower intake
    mb.box((-0.95, CAB_R - 2.3, HOOD_TOP), (0.95, CAB_R - 0.15, HOOD_TOP + 0.14), CSX_BLUE)   # dynamic brake hatch
    for i in range(3):
        mb.decal((0, CAB_R - 0.55 - i * 0.6, HOOD_TOP + 0.14), (0, 0, 1), (1, 0, 0), 1.6, 0.45, GRILLE)
    mb.bx(0, -0.6, HOOD_TOP + 0.07, 0.38, 1.0, 0.14, DARK)                                  # exhaust stack
    mb.decal((0, -0.6, HOOD_TOP + 0.14), (0, 0, 1), (1, 0, 0), 0.30, 0.9, GRILLE)
    for i in range(5):                                                                     # roof hatch seams
        mb.decal((0, RAD_F + 0.9 + i * 1.6, HOOD_TOP), (0, 0, 1), (1, 0, 0), 1.7, 0.02, "#141c30")

    # radiator section: flared upper sides with grilles, two big fans on top
    rad = [(-HWH, DECK), (HWH, DECK), (HWH, 4.05), (1.16, 4.30), (1.08, 4.62), (-1.08, 4.62), (-1.16, 4.30), (-HWH, 4.05)]
    def rad_col(n, c):
        if c.z > 4.25 and abs(n.x) > 0.5:
            return GRILLE
        return CSX_BLUE
    mb.prism(rad, "y", HOOD_R, RAD_F, CSX_BLUE, colf=rad_col)
    for yc in (RAD_F - 1.15, RAD_F - 3.35):
        mb.lathe([(0, 0.70), (0.08, 0.70), (0.08, 0.64)], (0, yc, 4.62), (0, 0, 1), 16, DARK, smooth=False)
        mb.disc((0, yc, 4.66), (0, 0, 1), 0.64, 16, GRILLE)
        mb.rod([(-0.64, yc, 4.70), (0.64, yc, 4.70)], 0.012, DARK)
        mb.rod([(0, yc - 0.64, 4.70), (0, yc + 0.64, 4.70)], 0.012, DARK)
    # rear of the hood: rear headlights and number boards (unlit)
    mb.bx(0, HOOD_R - 0.05, 4.05, 0.62, 0.10, 0.24, LAMP_HOUSING)
    for dx in (-0.16, 0.16):
        mb.disc((dx, HOOD_R - 0.101, 4.05), (0, -1, 0), 0.09, 10, "#cfc9b0")
    for s in (-1, 1):
        mb.decal((s * 0.62, HOOD_R, 4.05), (0, -1, 0), (-1, 0, 0), 0.44, 0.16, WHITE)

    # YN3 lettering: big yellow CSX on both sides of the long hood
    mb.both_sides(lambda s: side_text(mb, s, HWH, -0.4, 2.42, 1.40, CSX_YELLOW, "CSX", mirror=False, stretch=1.1, spacing=1.05))
    body = to_object(mb, "BODY", MATS["paint"], root)

    # glass
    gl = MB("GLASS", grime=False)
    for dx in (-0.66, 0.66):
        gl.decal((dx, CAB_F, 4.08), (0, 1, 0), (1, 0, 0), 1.02, 0.82, "#ffffff", lift=0.008)
    gl.decal((0, NOSE_F, 2.50), (0, 1, 0), (1, 0, 0), 0.32, 0.32, "#ffffff", lift=0.008)
    for s in (-1, 1):
        for yc in (CAB_F - 0.75, CAB_F - 1.75):
            gl.decal((s * HWF, yc, 3.98), (s, 0, 0), (0, s, 0), 0.82, 0.74, "#ffffff", lift=0.008)
        gl.decal((s * 1.30, CAB_R, 3.98), (0, -1, 0), (1, 0, 0), 0.34, 0.62, "#ffffff", lift=0.008)
    glass = to_object(gl, "GLASS", MATS["glass"], root)

    # lamps: twin headlights on the nose, ditch lights on the pilot corners
    lm = MB("LAMPS", grime=False)
    for dx in (-0.17, 0.17):
        lm.disc((dx, NOSE_F + 0.121, 2.95), (0, 1, 0), 0.095, 12, "#ffffff")
    for s in (-1, 1):
        lm.disc((s * 1.18, FE - 0.019, DECK + 0.14), (0, 1, 0), 0.075, 10, "#ffffff")
    lamps = to_object(lm, "LAMPS", MATS["lamp"], root)

    # road numbers: cab sides (blue on yellow) and the number boards (black on white), front and rear
    marks = []
    for k, num in enumerate(t["numbers"]):
        m = MB(f"MARKS_{k}")
        m.both_sides(lambda s: side_text(m, s, HWF, CAB_F - 1.3, 2.62, 0.40, CSX_BLUE, num, mirror=False))
        for s in (-1, 1):
            m.text(num, (s * 0.78, NOSE_F + 0.085, 2.905), (-1, 0, 0), (0, 0, 1), 0.10, BLACK, lift=0.002)
            m.text(num, (s * 0.62, HOOD_R - 0.005, 4.005), (1, 0, 0), (0, 0, 1), 0.10, BLACK, lift=0.002)
        ob = to_object(m, f"MARKS_{k}", MATS["paint"], root)
        ob["text"] = f"{t['reporting']} {num}"
        marks.append(ob)

    wr = t["wheelDiameter"] / 2
    gear = running_gear(root, t, htcr_truck(wr), wr, 16)
    return [body, glass, lamps, *marks, *gear]


# ------------------------------------------------------------------------------------------------ boxcar
def build_boxcar(root, t):
    mb = MB("BODY")
    Lh = t["length"] / 2
    YB = Lh - 0.42                       # body end (over end sheets)
    FL = 1.12                            # floor height
    HW = 1.50                            # side sheet half width
    EAVE, PEAK = 4.30, 4.56
    DOOR = 1.525                         # half of the 10 ft door opening
    car_underframe(mb, t, FL, HW)
    # side sheets and ends
    mb.box((-HW, -YB, 0.98), (HW, YB, EAVE), BOX_RED, skip=("-z",))
    mb.box((-HW, -YB, 0.98), (HW, YB, 1.06), DARK, skip=("+z",))
    # roof: shallow peak with overhang, panel seams
    roof = [(-HW - 0.05, EAVE - 0.03), (HW + 0.05, EAVE - 0.03), (HW + 0.05, EAVE + 0.03), (0, PEAK), (-HW - 0.05, EAVE + 0.03)]
    mb.prism(roof, "y", -YB - 0.05, YB + 0.05, BOX_RED)
    sl = math.atan2(PEAK - EAVE, HW)
    for i in range(13):
        y = -YB + 0.65 + i * (2 * YB - 1.3) / 12
        for s in (-1, 1):
            c = (s * HW * 0.5, y, (EAVE + 0.03 + PEAK) / 2)
            n = Vector((s * math.sin(sl), 0, math.cos(sl)))
            mb.decal(c, n, (0, 1, 0), 0.05, HW * 1.0, "#5a2217")
    # side sill
    for s in (-1, 1):
        mb.box((min(s * HW, s * (HW + 0.05)), -YB, 0.98), (max(s * HW, s * (HW + 0.05)), YB, 1.16), BOX_RED)
    # exterior posts (none across the door), top chord
    for s in (-1, 1):
        x0, x1 = sorted((s * HW, s * (HW + 0.06)))
        posts = [i for i in range(-6, 7)]
        for i in posts:
            y = i * 1.24
            if abs(y) < DOOR + 0.25:
                continue
            mb.box((x0, y - 0.06, 1.16), (x1, y + 0.06, EAVE - 0.06), BOX_RED, skip=("-x" if s > 0 else "+x",))
        mb.box((x0, -YB, EAVE - 0.12), (x1, YB, EAVE), BOX_RED)
        # sliding door (corrugated panel) with top and bottom tracks; it slides toward -y (seen from the right)
        xd0, xd1 = sorted((s * (HW + 0.02), s * (HW + 0.10)))
        mb.box((xd0, -DOOR, 1.10), (xd1, DOOR, EAVE - 0.14), BOX_RED)
        for k in range(7):
            z = 1.35 + k * (EAVE - 1.65) / 6
            mb.decal((s * (HW + 0.10), 0, z), (s, 0, 0), (0, 1, 0), 2 * DOOR - 0.1, 0.06, "#5a2217")
        for dy in (-DOOR + 0.12, DOOR - 0.12):
            mb.rod([(s * (HW + 0.13), dy, 1.4), (s * (HW + 0.13), dy, EAVE - 0.5)], 0.016, STEEL)
        # door tracks run past the opening on the side the door slides to (toward the B end, -y)
        ylo, yhi = -DOOR - 0.1 - 2 * DOOR, DOOR + 0.1
        xt0, xt1 = sorted((s * (HW + 0.01), s * (HW + 0.12)))
        mb.box((xt0, ylo, EAVE - 0.16), (xt1, yhi, EAVE - 0.10), DARK)
        mb.box((xt0, ylo, 1.02), (xt1, yhi, 1.10), DARK)
        # ladders at the four corners, end grab irons
        for e in (-1, 1):
            side_ladder(mb, s, YB - 0.08, e, 1.25, 3.95, HW + 0.05, rungs=7)
    # corrugated ends (improved Dreadnaught: horizontal ribs)
    for e in (-1, 1):
        for k in range(7):
            z = 1.40 + k * 0.42
            mb.box((-HW + 0.06, min(e * YB, e * (YB + 0.05)), z - 0.09), (HW - 0.06, max(e * YB, e * (YB + 0.05)), z + 0.09), BOX_RED)
        mb.rod([(-0.9, e * (YB + 0.06), 2.1), (-0.3, e * (YB + 0.06), 2.1)], 0.015, STEEL)
    brake_wheel(mb, -YB - 0.05, 3.1, x=0.75, facing=-1)
    mb.rod([(0.75, -YB - 0.10, 2.9), (0.75, -YB - 0.10, 1.2), (0.3, -YB - 0.1, 0.9)], 0.02, DARK)
    # constant data: capacity and load limits, plate C, built date
    def dat(s):
        data_block(mb, s, DOOR + 0.7, 2.10, ["CAPY 152000", "LD LMT 155400", "LT WT 67600"], x=HW + 0.005 + 0.06)
        side_text(mb, s, HW + 0.065, DOOR + 0.7, 1.35, 0.07, WHITE, "EXCESS HEIGHT CAR  PLATE C", align="LEFT")
    mb.both_sides(dat)
    body = to_object(mb, "BODY", MATS["paint"], root)
    marks = []
    for k, num in enumerate(t["numbers"]):
        m = MB(f"MARKS_{k}")
        def lettering(s):
            side_text(m, s, HW + 0.065, -(DOOR + 2.6), 3.15, 0.26, WHITE, t["reporting"])
            side_text(m, s, HW + 0.065, -(DOOR + 2.6), 2.72, 0.26, WHITE, num)
        m.both_sides(lettering)
        for e in (-1, 1):
            end_text(m, e, YB + 0.06, 0.0, 3.62, 0.09, WHITE, f"{t['reporting']} {num}")
        ob = to_object(m, f"MARKS_{k}", MATS["paint"], root)
        ob["text"] = f"{t['reporting']} {num}"
        marks.append(ob)
    wr = t["wheelDiameter"] / 2
    return [body, *marks, *running_gear(root, t, freight_truck(wr), wr, 14)]


# ------------------------------------------------------------------------------------------------ tank car
def build_tank(root, t):
    mb = MB("BODY")
    Lh = t["length"] / 2
    T2 = t["truckCentres"] / 2
    R = 1.53                              # jacket radius (2.83 m inside + 4 in insulation + jacket)
    ZC = 1.17 + R                         # tank bottom sits 1.17 m over the rail
    YC = 7.18                             # end of the cylindrical shell; ellipsoidal heads 0.74 deep beyond it
    HD = 0.74
    SEG = 32
    car_underframe(mb, t, 1.17, 1.3, stub=True, sill_z=(0.70, 1.12))
    # shell + heads as one loft (smooth)
    rings = []
    for phi in (0.18, 0.5, 0.85, 1.2, math.pi / 2):
        rr, yy = R * math.sin(phi), YC + HD * math.cos(phi)
        rings.insert(0, [(rr * math.cos(2 * math.pi * k / SEG), yy, ZC + rr * math.sin(2 * math.pi * k / SEG)) for k in range(SEG)])
    rear = [[(p[0], -p[1], p[2]) for p in ring] for ring in rings]
    allr = list(reversed(rings)) + rear
    # rings from +y tip to -y tip
    mb.loft(allr, TANK_BLACK, caps=(True, True), smooth=True)
    # jacket girth seams
    for y in (-5.4, -1.8, 1.8, 5.4):
        mb.lathe([(y - 0.03, R + 0.006), (y + 0.03, R + 0.006)], (0, 0, ZC), (0, 1, 0), SEG, "#101112", smooth=True)
    # saddles / bolster pads on the stub sills
    for e in (-1, 1):
        mb.box((-1.15, e * T2 - 0.35, 0.86), (1.15, e * T2 + 0.35, 1.30), DARK, skip=("+z",))
        # end platform over the stub sill, grab irons and a short railing
        y0, y1 = sorted((e * (YC + 0.35), e * (Lh - 0.45)))
        mb.box((-1.25, y0, 1.12), (1.25, y1, 1.18), DARK)
        for s in (-1, 1):
            mb.rod([(s * 1.2, e * (Lh - 0.5), 1.18), (s * 1.2, e * (Lh - 0.5), 2.10), (s * 0.5, e * (Lh - 0.5), 2.10)], 0.02, STEEL)
    # top fittings protective housing, platform with railing
    mb.box((-0.85, -0.95, ZC + R - 0.06), (0.85, 0.95, ZC + R - 0.02), DARK)
    mb.cyl((0, 0, ZC + R - 0.06), (0, 0, ZC + R + 0.38), 0.52, 14, TANK_BLACK)
    mb.cyl((0, 0, ZC + R + 0.38), (0, 0, ZC + R + 0.42), 0.40, 12, DARK)
    for s in (-1, 1):
        mb.rod([(s * 0.82, -0.9, ZC + R - 0.02), (s * 0.82, -0.9, ZC + R + 0.85), (s * 0.82, 0.9, ZC + R + 0.85), (s * 0.82, 0.9, ZC + R - 0.02)], 0.018, STEEL)
    # side ladders to the platform, following the jacket
    for s in (-1, 1):
        for dy in (-0.25, 0.25):
            pts = [(s * 1.62, dy, 0.55), (s * 1.62, dy, ZC + 0.1), (s * 1.35, dy, ZC + 0.95), (s * 0.85, dy, ZC + R - 0.02)]
            mb.rod(pts, 0.018, STEEL)
        for i in range(9):
            z = 0.62 + i * 0.36
            x = 1.62 if z < ZC + 0.1 else 1.62 - (z - ZC - 0.1) * 0.32
            mb.rod([(s * x, -0.25, z), (s * x, 0.25, z)], 0.014, STEEL)
    # bottom outlet valve with skid
    mb.cyl((0, 0, 1.22), (0, 0, 0.78), 0.12, 8, DARK)
    mb.bx(0, 0, 0.92, 0.55, 0.55, 0.10, DARK)
    # hand brake on the B end platform
    brake_wheel(mb, -(Lh - 0.55), 1.95, x=0.7, facing=-1)
    # constant stencils: spec, capacity, placard holders
    def dat(s):
        side_text(mb, s, R + 0.004, 3.1, ZC - 0.62, 0.11, WHITE, "DOT-117J100W", align="LEFT")
        side_text(mb, s, R + 0.004, 3.1, ZC - 0.82, 0.08, WHITE, "SHELL FULL 25498 GALS", align="LEFT")
        mb.decal((s * (R + 0.003), (-1 if s > 0 else 1) * 5.9 * -1, ZC - 0.25), (s, 0, 0), (0, s, 0), 0.38, 0.38, "#d9d6cc")
    mb.both_sides(dat)
    body = to_object(mb, "BODY", MATS["paint"], root)
    marks = []
    for k, num in enumerate(t["numbers"]):
        m = MB(f"MARKS_{k}")
        def lettering(s):
            side_text(m, s, R + 0.004, -3.2, ZC + 0.05, 0.30, WHITE, f"{t['reporting']} {num}")
        m.both_sides(lettering)
        ob = to_object(m, f"MARKS_{k}", MATS["paint"], root)
        ob["text"] = f"{t['reporting']} {num}"
        marks.append(ob)
    wr = t["wheelDiameter"] / 2
    return [body, *marks, *running_gear(root, t, freight_truck(wr), wr, 14)]


# ------------------------------------------------------------------------------------------------ covered hopper
def build_hopper(root, t):
    mb = MB("BODY")
    Lh = t["length"] / 2
    T2 = t["truckCentres"] / 2
    HW = 1.60
    YT = 8.15                     # top of the body ends
    ZS, ZT = 4.36, 4.60           # side top, roof crown
    ZB = 1.30                     # bottom of the side sheets
    car_underframe(mb, t, 1.25, 1.45)
    # body slab: sides with the end slope sheets cut in
    prof = [(-YT, 3.90), (-6.55, ZB), (6.55, ZB), (YT, 3.90), (YT, ZS), (-YT, ZS)]
    mb.prism(prof, "x", -HW, HW, HOPPER_GREY)
    # roof (crowned) with the long trough hatch and its lids
    roof = [(-HW, ZS), (HW, ZS), (HW - 0.12, ZS + 0.12), (0.9, ZT), (-0.9, ZT), (-HW + 0.12, ZS + 0.12)]
    mb.prism(roof, "y", -YT, YT, HOPPER_GREY)
    mb.box((-0.38, -7.27, ZT), (0.38, 7.27, ZT + 0.07), HOPPER_GREY, skip=("-z",))
    for i in range(6):
        y0 = -7.2 + i * 2.42
        mb.box((-0.36, y0, ZT + 0.07), (0.36, y0 + 2.34, ZT + 0.11), "#9a9c9c", skip=("-z",))
    # top chord and side sill, bolster-line posts, end slope sheet stiffeners
    for s in (-1, 1):
        x0, x1 = sorted((s * HW, s * (HW + 0.025)))
        mb.box((x0, -YT, ZS - 0.10), (x1, YT, ZS), HOPPER_GREY, skip=("-x" if s > 0 else "+x",))
        mb.box((x0, -6.55, ZB), (x1, 6.55, ZB + 0.14), HOPPER_GREY, skip=("-x" if s > 0 else "+x",))
        for y in (-T2, -2.3, 2.3, T2):
            mb.box((x0, y - 0.06, ZB + 0.14), (x1, y + 0.06, ZS - 0.10), HOPPER_GREY, skip=("-x" if s > 0 else "+x",))
        for e in (-1, 1):
            side_ladder(mb, s, YT - 0.1, e, 0.55, 3.75, HW + 0.01, rungs=8)
    # hopper bays: three funnels to 30 x 30 in gates, with gate operators
    for yc in (-4.55, 0.0, 4.55):
        top = [(-1.5, yc - 2.15, ZB + 0.001), (1.5, yc - 2.15, ZB + 0.001), (1.5, yc + 2.15, ZB + 0.001), (-1.5, yc + 2.15, ZB + 0.001)]
        bot = [(-0.40, yc - 0.40, 0.62), (0.40, yc - 0.40, 0.62), (0.40, yc + 0.40, 0.62), (-0.40, yc + 0.40, 0.62)]
        mb.loft([top, bot], HOPPER_GREY)
        mb.box((-0.48, yc - 0.48, 0.44), (0.48, yc + 0.48, 0.62), DARK)
        mb.cyl((-1.25, yc - 0.55, 0.50), (1.25, yc - 0.55, 0.50), 0.05, 6, DARK)
        for s in (-1, 1):
            mb.lathe([(0, 0.16), (0.05, 0.16), (0.05, 0.05)], (s * 1.25, yc - 0.55, 0.50), (s, 0, 0), 8, DARK, smooth=False)
    # end platforms (grating), end railings, end ladders on the slope sheets
    for e in (-1, 1):
        y0, y1 = sorted((e * 7.0, e * (Lh - 0.42)))
        mb.box((-1.45, y0, 1.18), (1.45, y1, 1.25), DARK)
        mb.decal((0, (y0 + y1) / 2, 1.25), (0, 0, 1), (1, 0, 0), 2.7, abs(y1 - y0) - 0.1, GRILLE, lift=0.003)
        for s in (-1, 1):
            mb.rod([(s * 1.42, e * (Lh - 0.45), 1.25), (s * 1.42, e * (Lh - 0.45), 2.30), (s * 0.4, e * (Lh - 0.45), 2.30)], 0.02, STEEL)
            mb.rod([(s * 0.5, e * 7.6, 2.4 if e else 0), (s * 0.5, e * YT, 3.90), (s * 0.5, e * YT, ZS + 0.35)], 0.018, STEEL)
        for i in range(5):
            f = 0.2 + i * 0.17
            y = e * (7.6 + (YT - 7.6) * f)
            z = 2.4 + (3.9 - 2.4) * f
            mb.rod([(-0.5, y, z), (0.5, y, z)], 0.014, STEEL)
    brake_wheel(mb, -(YT + 0.02), 3.4, x=-0.9, facing=-1)
    def dat(s):
        data_block(mb, s, 1.0, 2.3, ["CAPY 202000", "LD LMT 223400", "LT WT 62600", "CU FT 5161"], x=HW + 0.026)
    mb.both_sides(dat)
    body = to_object(mb, "BODY", MATS["paint"], root)
    marks = []
    for k, num in enumerate(t["numbers"]):
        m = MB(f"MARKS_{k}")
        def lettering(s):
            side_text(m, s, HW + 0.026, -3.6, 3.45, 0.27, "#141414", t["reporting"])
            side_text(m, s, HW + 0.026, -3.6, 3.03, 0.27, "#141414", num)
        m.both_sides(lettering)
        ob = to_object(m, f"MARKS_{k}", MATS["paint"], root)
        ob["text"] = f"{t['reporting']} {num}"
        marks.append(ob)
    wr = t["wheelDiameter"] / 2
    return [body, *marks, *running_gear(root, t, freight_truck(wr), wr, 14)]


# ------------------------------------------------------------------------------------------------ mill gondola
def build_gondola(root, t):
    mb = MB("BODY")
    Lh = t["length"] / 2
    YI = 8.0                      # inside length 52 ft 6 in
    YO = YI + 0.08
    WI = 1.448                    # inside width 9 ft 6 in
    WO = WI + 0.05
    FL = 1.12
    TOP = FL + 1.676              # inside height 5 ft 6 in
    car_underframe(mb, t, FL - 0.06, WO)
    # floor
    mb.box((-WI, -YI, FL - 0.08), (WI, YI, FL), {"+z": GON_INSIDE, "default": DARK})
    # sides and ends: outer face brown, inner face rusty
    for s in (-1, 1):
        x0, x1 = sorted((s * WI, s * WO))
        mb.box((x0, -YO, 0.92), (x1, YO, TOP), {("+x" if s > 0 else "-x"): GON_BROWN, ("-x" if s > 0 else "+x"): GON_INSIDE,
                                               "default": GON_BROWN})
        # side sill, top chord, exterior posts
        xa, xb = sorted((s * WO, s * (WO + 0.06)))
        mb.box((xa, -YO, 0.88), (xb, YO, 1.08), GON_BROWN)
        xc0, xc1 = sorted((s * (WI - 0.03), s * (WO + 0.08)))
        mb.box((xc0, -YO - 0.02, TOP - 0.02), (xc1, YO + 0.02, TOP + 0.12), GON_BROWN)
        for i in range(12):
            y = -YO + 0.66 + i * (2 * YO - 1.32) / 11
            xp0, xp1 = sorted((s * WO, s * (WO + 0.05)))
            mb.box((xp0, y - 0.07, 1.08), (xp1, y + 0.07, TOP - 0.02), GON_BROWN, skip=("-x" if s > 0 else "+x",))
        # inside: rust streaks at the posts
        for i in range(12):
            y = -YO + 0.66 + i * (2 * YO - 1.32) / 11
            mb.decal((s * WI, y, (FL + TOP) / 2), (-s, 0, 0), (0, -s, 0), 0.10, TOP - FL - 0.1, "#3e2219")
        for e in (-1, 1):
            mb.rod([(s * (WO + 0.10), e * (YO - 0.1), 1.5), (s * (WO + 0.10), e * (YO - 0.1), 2.3)], 0.016, STEEL)
    for e in (-1, 1):
        y0, y1 = sorted((e * YI, e * YO))
        mb.box((-WI, y0, 0.92), (WI, y1, TOP), {("+y" if e > 0 else "-y"): GON_BROWN, ("-y" if e > 0 else "+y"): GON_INSIDE,
                                                "default": GON_BROWN})
        # end ribs and top chord
        for z in (1.45, 2.05, 2.62):
            ya, yb = sorted((e * YO, e * (YO + 0.07)))
            mb.box((-WI + 0.05, ya, z - 0.06), (WI - 0.05, yb, z + 0.06), GON_BROWN)
        ya, yb = sorted((e * (YI - 0.03), e * (YO + 0.06)))
        mb.box((-WO - 0.06, ya, TOP - 0.02), (WO + 0.06, yb, TOP + 0.12), GON_BROWN)
        for s in (-1, 1):
            mb.rod([(s * 0.45, e * (YO + 0.10), 1.35), (s * 1.1, e * (YO + 0.10), 1.35)], 0.015, STEEL)
    brake_wheel(mb, -(YO + 0.08), 2.30, x=0.85, facing=-1)
    def dat(s):
        data_block(mb, s, 2.6, 1.88, ["CAPY 200000", "LD LMT 220500", "LT WT 65500"], x=WO + 0.052)
    mb.both_sides(dat)
    body = to_object(mb, "BODY", MATS["paint"], root)
    marks = []
    for k, num in enumerate(t["numbers"]):
        m = MB(f"MARKS_{k}")
        def lettering(s):
            side_text(m, s, WO + 0.052, -3.4, 2.30, 0.25, WHITE, f"{t['reporting']} {num}")
        m.both_sides(lettering)
        for e in (-1, 1):
            end_text(m, e, YO + 0.071, 0.0, 2.20, 0.10, WHITE, f"{t['reporting']} {num}")
        ob = to_object(m, f"MARKS_{k}", MATS["paint"], root)
        ob["text"] = f"{t['reporting']} {num}"
        marks.append(ob)
    wr = t["wheelDiameter"] / 2
    return [body, *marks, *running_gear(root, t, freight_truck(wr), wr, 14)]


BUILDERS = {"sd70mac": build_sd70mac, "boxcar": build_boxcar, "tank": build_tank, "hopper": build_hopper, "gondola": build_gondola}


# ------------------------------------------------------------------------------------------------ checks + renders
def render_views(t, objs, out_dir):
    """EEVEE check renders: afternoon sun, sky-coloured world, on a short piece of track."""
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH"):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            continue
    try:
        scene.eevee.taa_render_samples = 16
    except Exception:
        pass
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    try:
        scene.view_settings.view_transform = "Standard"
    except Exception:
        pass
    world = bpy.data.worlds.new("W")
    try:
        world.use_nodes = True
    except Exception:
        pass
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.62, 0.72, 0.85, 1.0)
    bg.inputs["Strength"].default_value = 0.9
    scene.world = world
    sun = bpy.data.objects.new("SUN", bpy.data.lights.new("SUN", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    scene.collection.objects.link(sun)
    # rails and ballast for scale
    rb = MB("RAILS")
    for s in (-1, 1):
        rb.box((s * RAIL_X - 0.036, -16, -0.17), (s * RAIL_X + 0.036, 16, 0.0), "#6b6660")
    for i in range(53):
        rb.box((-1.3, -15.6 + i * 0.6 - 0.12, -0.35), (1.3, -15.6 + i * 0.6 + 0.12, -0.17), "#4a4038")
    rb.box((-2.4, -16, -0.6), (2.4, 16, -0.35), "#5d5852")
    rails = to_object(rb, "RAILS", MATS["paint"])
    cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    L = t["length"]
    views = {
        "front_quarter": ((8.5, L * 0.5 + 7.0, 3.4), (0, L * 0.18, 1.9), 32),
        "side": ((L * 1.25, 0, 2.2), (0, 0, 2.0), 35),
        "rear_quarter": ((-8.0, -L * 0.5 - 6.5, 3.0), (0, -L * 0.18, 1.8), 32),
        "truck": ((3.4, t["truckCentres"] / 2 + 2.6, 1.1), (0, t["truckCentres"] / 2, 0.6), 24),
        "above": ((11.0, L * 0.35, 13.0), (0, 0, 2.4), 32),
    }
    for name, (eye, target, lens) in views.items():
        cam.location = Vector(eye)
        cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        scene.render.filepath = os.path.join(out_dir, f"{t['id']}_{name}.png")
        bpy.ops.render.render(write_still=True)
    for ob in (rails, cam, sun):
        bpy.data.objects.remove(ob)


def build(t):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats()
    root = bpy.data.objects.new(t["id"].upper(), None)
    bpy.context.scene.collection.objects.link(root)
    objs = BUILDERS[t["id"]](root, t)
    # MARKS_k: show only the first in Blender renders
    for ob in objs:
        if ob.name.startswith("MARKS_") and ob.name != "MARKS_0":
            ob.hide_render = True
    counts = {}
    for ob in objs:
        counts[ob.name] = tris(ob)
    # the shape each vehicle draws: body + one marks variant + glass + lamps + 2 trucks + wheelsets + 2 couplers
    drawn = sum(c for n, c in counts.items() if not n.startswith("MARKS_") or n == "MARKS_0")
    bbox_min = Vector((1e9, 1e9, 1e9))
    bbox_max = -bbox_min
    bpy.context.view_layer.update()
    for ob in objs:
        if ob.type != "MESH":
            continue
        for v in ob.data.vertices:
            w = ob.matrix_world @ v.co
            bbox_min = Vector(map(min, bbox_min, w))
            bbox_max = Vector(map(max, bbox_max, w))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, t["glb"])
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for ob in objs:
        ob.select_set(True)
    kw = dict(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
              export_extras=True, export_texcoords=False, export_normals=True, export_materials="EXPORT")
    try:
        bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE")
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    if BLEND:
        os.makedirs(BLEND, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, f"train_{t['id']}.blend"))
    if RENDER:
        os.makedirs(RENDER, exist_ok=True)
        render_views(t, objs, RENDER)
    print("CMUSIM_RESULT " + json.dumps({
        "type": t["id"], "glb": os.path.relpath(path, ROOT).replace("\\", "/"), "bytes": os.path.getsize(path),
        "tris_drawn": drawn, "parts": counts,
        "bbox": {"min": [round(c, 3) for c in bbox_min], "max": [round(c, 3) for c in bbox_max]},
        "font": FONT_PATH}))


for _t in SPEC["types"]:
    if ONLY and _t["id"] not in ONLY:
        continue
    build(_t)
