"""Carnegie Mellon Racing's Formula SAE car for the sim, from the team's own CAD (a surface export of their aero model).

    blender -b --factory-startup --python blender/vehicles/build_racecar.py -- --cad data/raw/cmr/car.npz --out <raw.glb> [--shots <dir>]
    node blender/vehicles/pack_racecar.mjs <raw.glb> public/models/vehicles/buggy_racecar.glb

The CAD never goes into the repository (data/raw is ignored): car.npz holds one triangle mesh per CAD face (v<i>, f<i>).
CAD axes: +x to the nose, y across, z down, road at z = 0, rear axle at x = 0. Here: X right, Y forward, Z up, origin on the
road under the middle of the car, so three.js gets nose toward -Z (src/vehicles/model.ts node contract: BODY, DRIVER, WHEEL_*).

Faces are sorted into parts by where they are, joined, thinned to the budgets below, and painted per face. Stripes and the red
bands on the nose are cut into the mesh (bisect), so their edges are straight; the swoosh, the white band and the lettering are thin
meshes laid on the body. The wheels are rebuilt (the CAD's are bare discs standing on
contact pads), the driver gets arms and a visor. Livery after the team's photos of their 2026 car,
number 46 (black carbon, a red swoosh swelling into a teardrop behind the front wheel, a white band over the shoulder, a red stripe
and the wordmark on the rear wing's end plates); no sponsor marks.
"""
import json, math, os, sys
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
arg = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
LENGTH = 2.8764
MID = 0.995            # the car's middle, forward of the rear axle
AXLES = (1.55, 0.0)    # front, rear (CAD x)
R, W, TX = 0.203, 0.19, 0.6245
RED, CARBON, WHITE, BLACK = "#b3121d", "#17181b", "#eceae4", "#0c0d0f"
STEEL, TUBE, ALU, RUBBER = "#5b5f66", "#1f2024", "#a9adb3", "#151515"
BUDGET = dict(tub=6000, floor=2600, front=3000, rear=1700, tubes=4200, cockpit=700, driver=900,
              flap1=300, flap2=380, flapf1=320, flapf2=360)
# the moving wing elements (active aero): glb node and its hinge, the leading edge (y ahead of the car's middle, z up)
FLAPS = dict(flap1=("FLAP_R1", -1.255, .892), flap2=("FLAP_R2", -1.345, 1.022), flapf1=("FLAP_F1", .968, .199), flapf2=("FLAP_F2", 1.105, .120))


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c], 1.0)


def material(name, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = rough
    a = m.node_tree.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Color"; m.node_tree.links.new(a.outputs["Color"], b.inputs["Base Color"])
    return m


def link(name, me):
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob


# ---------------------------------------------------------------------------------------------- sort the CAD faces
d = np.load(arg("--cad")); n = len(d.files) // 2
raw = [d[f"v{i}"] for i in range(n)]
k = LENGTH / np.ptp(np.vstack(raw)[:, 0])
verts = [np.c_[v[:, 1], v[:, 0], -v[:, 2]] * k for v in raw]
faces = [d[f"f{i}"] for i in range(n)]


def part(lo, hi):
    ax = max(abs(lo[0]), abs(hi[0])); inn = min(abs(lo[0]), abs(hi[0])) if lo[0] * hi[0] > 0 else 0
    a, b = lo[1] - MID, hi[1] - MID
    if hi[0] - lo[0] > .3 and ax < .5 and b < -1.24:
        if lo[2] > .88 and hi[2] < 1.0185 and a > -1.37: return "flap1"
        if lo[2] > 1.015: return "flap2"
    if inn > .29 and ax < .43 and a > .88 and b < 1.12 and hi[2] < .26: return "flapf1" if lo[2] > .19 else "flapf2"
    if inn >= .528 and hi[2] < .408 and any(lo[1] > a - .206 and hi[1] < a + .206 for a in AXLES): return None          # wheels, pads
    if ax <= .2 and lo[2] >= .615 and hi[2] < .91 and hi[1] > .55 and lo[1] > .29: return "driver"                       # helmet
    if ax <= .23 and lo[1] >= .364 and hi[1] <= .635 and lo[2] >= .372 and hi[2] <= .63: return "driver"                 # neck, chest
    if ax <= .312 and lo[1] >= .23 and hi[1] <= 1.105 and lo[2] >= .352 and hi[2] <= .58 and not (ax > .29 and lo[1] > .7): return "cockpit"
    if lo[1] >= 1.8 and hi[2] < .36 and ax > .23: return "front"
    if hi[1] < .35 and lo[2] > .37 and (ax > .34 or lo[2] > .5): return "rear"
    if ax < .3465 and hi[2] < .58 and (hi[0] - lo[0] > .05 or hi[2] - lo[2] > .05) and hi[1] - lo[1] > .12: return "tub"
    if hi[2] < .23 and ax > .3 and hi[1] < 1.4 and lo[1] > .3: return "floor"
    return "tubes"


groups = {k: [] for k in BUDGET}
for i in range(n):
    p = part(verts[i].min(0), verts[i].max(0))
    if p: groups[p].append(i)


def mesh_of(ids):
    V, F, o = [], [], 0
    for i in ids: V.append(verts[i]); F.append(faces[i] + o); o += len(verts[i])
    me = bpy.data.meshes.new("m"); me.from_pydata((np.vstack(V) - (0, MID, 0)).tolist(), [], np.vstack(F).tolist())
    return me


def thin(name, target):
    ob = link(name, mesh_of(groups[name]))
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=4e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); before = len(bm.faces); bm.free()
    if before > target:
        m = ob.modifiers.new("d", "DECIMATE"); m.ratio = target / before
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me
    print(name, "cad", before, "->", len(ob.data.polygons))
    return ob


def cut(bm, co, no):
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=co, plane_no=no, dist=1e-5)


def paint(ob, fn, mat, angle=32):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    lay = bm.loops.layers.color.new("Color")
    for f in bm.faces:
        c = lin(fn(f.calc_center_median(), f.normal))
        for l in f.loops: l[lay] = c
        f.smooth = True
    bm.normal_update()
    for e in bm.edges: e.smooth = e.is_manifold and e.calc_face_angle(0) < math.radians(angle)
    bm.to_mesh(ob.data); bm.free(); ob.data.materials.clear(); ob.data.materials.append(mat)


bpy.ops.wm.read_factory_settings(use_empty=True)
PAINT, RUB = material("BuggyPaint", .28), material("BuggyRubber", .75)
obs = {k: thin(k, v) for k, v in BUDGET.items()}

# ---------------------------------------------------------------------------------------------- livery
TIP = LENGTH / 2 - .06             # the nose tip (the front wing reaches a little further)
BANDS = [(.040, RED), (.105, CARBON), (.165, RED), (9, CARBON)]   # |x| per metre behind the tip
tub = obs["tub"]
bm = bmesh.new(); bm.from_mesh(tub.data)
for a, _ in BANDS[:-1]:
    for s in (-1, 1): cut(bm, (0, TIP + .02, 0), Vector((1, s * a, 0)))
cut(bm, (0, .14, 0), Vector((0, 1, 0)))
bm.to_mesh(tub.data); bm.free()


def tub_colour(c, nn):
    if c.y < .14 or nn.z < .3: return CARBON
    u = abs(c.x) / max(.05, TIP + .02 - c.y)
    return next(col for a, col in BANDS if u < a)


paint(tub, tub_colour, PAINT)
for fw in (obs["flapf1"], obs["flapf2"], obs["front"]):
    bm = bmesh.new(); bm.from_mesh(fw.data)
    for y in (1.02, 1.13): cut(bm, (0, y, 0), Vector((0, 1, 0)))
    bm.to_mesh(fw.data); bm.free()
    paint(fw, lambda c, nn: RED if 1.02 < c.y < 1.13 and nn.z > .15 and abs(c.x) > .24 else CARBON, PAINT)
paint(obs["flap1"], lambda c, nn: CARBON, PAINT); paint(obs["flap2"], lambda c, nn: RED, PAINT)
paint(obs["rear"], lambda c, nn: CARBON, PAINT)
paint(obs["floor"], lambda c, nn: RED if abs(c.x) > .655 else CARBON, PAINT)
paint(obs["cockpit"], lambda c, nn: BLACK, PAINT)


def tubes_colour(c, nn):
    if abs(c.x) < .36 and c.z > .4 and c.y < 0: return TUBE               # roll hoop and stays
    if .354 < abs(c.x) + .05 and c.y < -.5 and c.y > -.65 and c.z < .3: return BLACK
    if c.z > .4: return ALU if abs(c.x) > .2 and c.y > .4 else TUBE      # dampers
    return STEEL


paint(obs["tubes"], tubes_colour, PAINT, 45)
helmet_c = Vector((0, .452 - MID, .76))


def driver_colour(c, nn):
    q = c - helmet_c
    if c.z < .635: return BLACK if .05 < abs(c.x) < .085 and c.y > -.62 or c.z > .60 else "#8f1a22"      # race suit, harness
    return "#07090c" if q.y > .04 and -.045 < q.z < .035 else WHITE                                      # visor, plain white helmet


drv = obs["driver"]
bm = bmesh.new(); bm.from_mesh(drv.data)
for z in (-.045, .035, .635 - .76): cut(bm, helmet_c + Vector((0, 0, z)), Vector((0, 0, 1)))
cut(bm, helmet_c + Vector((0, .04, 0)), Vector((0, 1, 0)))
for x in (-.085, -.05, .05, .085): cut(bm, (x, 0, 0), Vector((1, 0, 0)))


def rod(bm, a, b, r1, r2, seg=8):
    a, b = Vector(a), Vector(b); ax = b - a
    m = Matrix.Translation((a + b) / 2) @ ax.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=ax.length, matrix=m)


for s in (-1, 1):
    el = (s * .235, -.36, .465)
    rod(bm, (s * .175, -.50, .515), el, .05, .042)
bm.to_mesh(drv.data); bm.free()
paint(drv, driver_colour, PAINT, 50)

# ---------------------------------------------------------------------------------------------- cockpit: tub liner, seat, wheel
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, -.52, .372)) @ Matrix.Diagonal((.56, .36, .012, 1)))
bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, -.60, .47)) @ Matrix.Rotation(math.radians(18), 4, "X") @ Matrix.Diagonal((.34, .03, .24, 1)))
# (the steering wheel, hands, forearms, dash and lamps move or light up: src/vehicles/raceCarLive.ts builds them)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("cockpit"); bm.to_mesh(me); bm.free()
cockpit = link("cockpit", me); paint(cockpit, lambda c, nn: "#101114", PAINT)

# ---------------------------------------------------------------------------------------------- lettering (real glyphs) laid on the flanks
dg = bpy.context.evaluated_depsgraph_get()
tree = BVHTree.FromObject(tub, dg)
FONT = {"serif": "C:/Windows/Fonts/georgiab.ttf", "sans": "C:/Windows/Fonts/arialbd.ttf"}


def flat(kind, text="", size=.1):
    if kind == "disc":
        bm = bmesh.new(); n, m = 32, 5; mid = bm.verts.new((0, 0, 0))          # rings, so the disc can bend with the body
        rings = [[bm.verts.new((size * k / m * math.cos(2 * math.pi * i / n), size * k / m * math.sin(2 * math.pi * i / n), 0)) for i in range(n)] for k in range(1, m + 1)]
        for i in range(n):
            bm.faces.new((mid, rings[0][i], rings[0][(i + 1) % n]))
            for a, b in zip(rings, rings[1:]): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
        me = bpy.data.meshes.new("disc"); bm.to_mesh(me); bm.free(); return me
    cu = bpy.data.curves.new("t", "FONT"); cu.body = text; cu.size = size; cu.font = bpy.data.fonts.load(FONT[kind], check_existing=True)
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.resolution_u = 1; cu.space_line = .82
    ob = link("t", cu); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob)
    return me


decals = []


def lay(me, place, ray, lift, colour, tree=tree, pull=None):
    """drop a flat mesh onto the body: place(u, v) = start point, ray = direction (or a function of u, v); keeps its outline.
    pull(u, v) = a point inside: what hangs over an edge is drawn back to that edge"""
    bm = bmesh.new(); bm.from_mesh(me); miss = 0; gone = []; way = {}
    cast = lambda u, v: (r := ray(u, v) if callable(ray) else ray, tree.ray_cast(place(u, v), r, 1.0))
    for v in bm.verts:
        u, w = v.co.x, v.co.y; r, hit = cast(u, w)
        if hit[0] is None and pull:
            (a, b), lo, hi = pull(u, w), 0.0, 1.0
            for _ in range(12):
                t = (lo + hi) / 2; h = cast(a + (u - a) * t, b + (w - b) * t)[1]
                if h[0] is None: hi = t
                else: lo, hit = t, h
        if hit[0] is None: miss += 1; gone.append(v); continue
        nn = hit[1] if hit[1].dot(r) < 0 else -hit[1]
        v.co = hit[0] + (nn - r).normalized() * lift; way[v] = r
    if miss: bmesh.ops.delete(bm, geom=gone, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if sum(f.normal.dot(way[f.verts[0]]) * f.calc_area() for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    out = bpy.data.meshes.new("decal"); bm.to_mesh(out); bm.free(); ob = link("decal", out); paint(ob, lambda c, nn: colour, PAINT, 80); decals.append(ob)
    if miss: print("decal misses", miss)


def curve(knots, y):
    """smooth interpolation through (y, value, ...) knots, y falling"""
    ys = [k[0] for k in knots]; i = max(0, min(len(ys) - 2, sum(1 for a in ys if a >= y) - 1))
    a, b = knots[i], knots[i + 1]; t = max(0, min(1, (a[0] - y) / (a[0] - b[0])))
    p, q = knots[max(0, i - 1)], knots[min(len(knots) - 1, i + 2)]
    out = []
    for c in range(1, len(a)):
        m0 = (b[c] - p[c]) / (p[0] - b[0]) * (a[0] - b[0]); m1 = (q[c] - a[c]) / (a[0] - q[0]) * (a[0] - b[0])
        out.append((2 * t ** 3 - 3 * t * t + 1) * a[c] + (t ** 3 - 2 * t * t + t) * m0 + (3 * t * t - 2 * t ** 3) * b[c] + (t ** 3 - t * t) * m1)
    return out


def grid(n, m, at):
    """a strip of n x m quads; at(i / n, j / m) = (u, v)"""
    bm = bmesh.new(); vs = [[bm.verts.new((*at(i / n, j / m), 0)) for j in range(m + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(m): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    me = bpy.data.meshes.new("strip"); bm.to_mesh(me); bm.free(); return me


def flank(s, y):
    """the flank's lower and upper edge at y: where the skin turns to face sideways"""
    zs = [z / 200 for z in range(8, 118)]
    ok = [z for z in zs if (h := tree.ray_cast(Vector((s * .7, y, z)), Vector((-s, 0, 0)), .69))[0] is not None and abs(h[1].x) > .5]
    return (min(ok), max(ok)) if ok else (.3, .3)


def wings(size):
    """the team's winged badge, simplified: a disc with a crossed weave between two three-feathered wings"""
    bm = bmesh.new(); r = size * .16
    bmesh.ops.create_circle(bm, cap_ends=True, segments=20, radius=r)
    for s in (-1, 1):
        for k in range(3):
            x0, x1, z = r * 1.18, size * (.5 - .085 * k), r * (.62 - .56 * k); h = r * .4
            q = [(x0, z), (x1, z), (x1 - h * .7, z - h), (x0, z - h)]
            bm.faces.new([bm.verts.new((s * a, b, 0)) for a, b in (q if s > 0 else q[::-1])])
    bmesh.ops.triangulate(bm, faces=bm.faces); me = bpy.data.meshes.new("wings"); bm.to_mesh(me); bm.free(); return me


def weave(size):
    bm = bmesh.new(); r = size * .16
    for d in (1, -1):
        for o in (-.45, 0, .45):
            L = math.sqrt(1 - o * o) * r * .92; w = r * .055; c, n = Vector((math.cos(.62), d * math.sin(.62), 0)), Vector((-d * math.sin(.62), math.cos(.62), 0))
            bm.faces.new([bm.verts.new(n * o * r + c * a * L + n * b * w) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    me = bpy.data.meshes.new("weave"); bm.to_mesh(me); bm.free(); return me


#        y    lower  upper (fractions of the flank's height)
SWOOSH = [(1.29, .50, .58), (1.12, .50, .82), (.92, .55, .92), (.70, .60, .95), (.52, .60, .95), (.41, .50, .94), (.31, .30, .90),
          (.17, .19, .83), (.0, .17, .73), (-.2, .20, .55), (-.42, .30, .31)]
#        y    middle |x|  half width
WHITE_BAND = [(1.28, .0125, .004), (1.0, .042, .0065), (.70, .0735, .008), (.45, .101, .011), (.25, .146, .018), (.10, .205, .025),
              (-.05, .258, .025), (-.20, .287, .02), (-.35, .303, .012), (-.47, .312, .003)]
STRIPE = [(.60, -.80), (.74, -.885), (.88, -1.0), (1.0, -1.14), (1.08, -1.25), (1.16, -1.42)]       # z, y up the end plate
wing_tree, front_tree = (BVHTree.FromObject(obs[k], dg) for k in ("rear", "front"))
NS = 120
for s in (-1, 1):
    side = lambda y0, z0, x=.7: (lambda u, v: Vector((s * x, y0 + s * u, z0 + v)))
    into = Vector((-s, 0, 0))
    ys = [1.29 + (-.42 - 1.29) * i / NS for i in range(NS + 1)]
    raw_edges = np.array([flank(s, y) for y in ys]); pad = np.pad(raw_edges, ((9, 9), (0, 0)), mode="edge")
    edges = np.stack([np.median(pad[i:i + 19], axis=0) for i in range(NS + 1)]); pad = np.pad(edges, ((6, 6), (0, 0)), mode="edge")
    edges = np.stack([pad[i:i + 13].mean(0) for i in range(NS + 1)])

    def at(i, j):
        y = ys[round(i * NS)]; lo, hi = edges[round(i * NS)]; a, b = curve(SWOOSH, y)
        return y, lo + (hi - lo) * (a + (b - a) * j)
    lay(grid(NS, 12, at), lambda u, v: Vector((s * .7, u, v)), into, .003, RED)

    # the white band is laid from around the car's long axis: the nose's bands on top, then the shoulder beside the cockpit
    NB, ZC = 110, .30; by = [1.28 - 1.77 * i / NB for i in range(NB + 1)]
    out = lambda a: Vector((s * math.sin(a), 0, math.cos(a)))
    around = lambda y, a: tree.ray_cast(Vector((0, y, ZC)) + out(a) * .9, -out(a), .9)[0]
    turn, reach = [], []
    for y in by:
        x = curve(WHITE_BAND, y)[0]; h = tree.ray_cast(Vector((s * x, y, 1.0)), Vector((0, 0, -1)), 1.0)[0]
        on_top = math.atan2(x, h.z - ZC) if h else None
        rim = [(abs(q.x) + 1.15 * q.z, a) for a in (k * .02 for k in range(20, 75)) if (q := around(y, a)) is not None]
        rim = max(rim)[1] + 1.25 * curve(WHITE_BAND, y)[1] / .4 if rim else on_top or 1.0        # just below the cockpit's rim
        t = max(0, min(1, (.34 - y) / .32)); t = t * t * (3 - 2 * t); a = rim if on_top is None else on_top + (rim - on_top) * t
        q = around(y, a); turn.append(a); reach.append((q - Vector((0, y, ZC))).length if q else .3)
    smooth = lambda v, k: np.convolve(np.pad(np.array(v), k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
    turn, reach = smooth(smooth(turn, 8), 6), smooth(reach, 6)

    def band(i, j):
        k = round(i * NB); return by[k], turn[k] + curve(WHITE_BAND, by[k])[1] / reach[k] * (2 * j - 1)
    lay(grid(NB, 4, band), lambda u, v: Vector((0, u, ZC)) + out(v) * .9, lambda u, v: -out(v), .0045, WHITE)
    lay(flat("serif", "Carnegie\nMellon\nUniversity", .064), side(.165, .405), into, .0052, WHITE)
    lay(flat("disc", size=.102), side(-.175, .355), into, .0052, WHITE)
    lay(flat("sans", "46", .135), side(-.175, .355), into, .0068, BLACK)

    def stripe(i, j):
        z = .585 + (1.15 - .585) * i; k = [(-a, b) for a, b in STRIPE]; y = curve(k, -z)[0]; return y + .042 * (2 * j - 1) * (1 + .5 * i), z
    lay(grid(48, 4, stripe), lambda u, v: Vector((s * .9, u, v)), into, .0016, RED, wing_tree, pull=lambda u, v: (curve([(-a, b) for a, b in STRIPE], -.9)[0], .9))
    lay(flat("serif", "Carnegie\nMellon\nUniversity", .043), side(-1.30, .90, .9), into, .002, WHITE, wing_tree)
    lay(wings(.17), side(1.0, .165, .9), into, .0016, WHITE, front_tree)
    lay(weave(.17), side(1.0, .165, .9), into, .0026, BLACK, front_tree)
top = lambda u, v: Vector((-u, .36 - v, 1.0))
lay(flat("disc", size=.095), top, Vector((0, 0, -1)), .005, WHITE)
lay(flat("sans", "46", .125), top, Vector((0, 0, -1)), .0065, BLACK)
lay(wings(.14), lambda u, v: Vector((-u, -.6, .765 + v)), Vector((0, -1, 0)), .002, RED, wing_tree)


# ---------------------------------------------------------------------------------------------- wheels: slick on a five-spoke rim
def wheel(name, x, y):
    s = 1 if x > 0 else -1
    prof = [(-.5, .125), (-.5, .172), (-.44, .195), (-.36, .203), (.36, .203), (.44, .195), (.5, .172), (.5, .125)]        # tyre
    bm = bmesh.new(); N = 28; cols = {}

    def lathe(pr, col, n=N):
        rows = [[bm.verts.new((u, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))) for i in range(n)] for u, r in pr]
        for a, b in zip(rows, rows[1:]):
            for i in range(n): cols[bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))] = col
        return rows
    lathe([(u * W, r) for u, r in prof], RUBBER)
    lathe([(s * .5 * W, .1255), (s * .47 * W, .134), (s * .40 * W, .118), (-s * .3 * W, .118)], TUBE)       # rim lip and barrel
    disc = lathe([(s * .05 * W, .119), (s * .05 * W, .001)], BLACK, 12)
    hub = lathe([(s * .05 * W, .055), (s * .34 * W, .05), (s * .37 * W, .043), (s * .37 * W, .001)], ALU, 12)
    for i in range(5):
        a = 2 * math.pi * i / 5; before = set(bm.faces)
        m = Matrix.Rotation(a, 4, "X") @ Matrix.Translation((s * .31 * W, 0, .075)) @ Matrix.Diagonal((.018, .03, .092, 1))
        bmesh.ops.create_cube(bm, size=1, matrix=m)
        for f in set(bm.faces) - before: cols[f] = "#2a2b2f"
    lathe([(-s * .5 * W, .1255), (-s * .3 * W, .118), (-s * .3 * W, .04)], TUBE)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    order = [cols[f] for f in bm.faces]
    # open lathes: make every face look away from the rubber / toward the outside
    me = bpy.data.meshes.new(name); bm.faces.index_update(); bm.to_mesh(me); bm.free()
    ob = link(name, me); it = iter(order); paint(ob, lambda c, nn: next(it), RUB, 40); ob.location = (x, y, R)
    return ob


ws = [wheel(f"WHEEL_{'F' if a else 'R'}{'R' if s > 0 else 'L'}", s * TX, (AXLES[0] if a else AXLES[1]) - MID) for a in (1, 0) for s in (-1, 1)]

# ---------------------------------------------------------------------------------------------- join and export
bpy.ops.object.select_all(action="DESELECT")
bodies = [tub, fw, obs["rear"], obs["floor"], obs["tubes"], obs["cockpit"], cockpit, *decals]
for o in bodies: o.select_set(True)
bpy.context.view_layer.objects.active = tub; bpy.ops.object.join(); tub.name = "BODY"; drv.name = "DRIVER"
root = link("BUGGY_RACECAR", None)
for k, (name, y, z) in FLAPS.items():
    o = obs[k]; o.data.transform(Matrix.Translation((0, -y, -z))); o.location = (0, y, z); o.name = name; ws.append(o)
for o in [tub, drv, *ws]: o.parent = root
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print("CMUSIM_RESULT", json.dumps({o.name: tri(o) for o in [tub, drv, *ws]}))
for o in [tub, drv, *ws]:
    o.data.color_attributes.active_color_name = "Color"; o.data.color_attributes.render_color_index = o.data.color_attributes.active_color_index
for o in [root, tub, drv, *ws]: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=arg("--out"), export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_texcoords=False,
                          export_normals=True, export_materials="EXPORT", export_vertex_color="ACTIVE")
if arg("--shots"):
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 1000, 620
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .62, .7, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
    su = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); su.data.energy = 3; su.rotation_euler = (.7, .3, .6); sc.collection.objects.link(su)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.lens = 50; sc.collection.objects.link(cam); sc.camera = cam; sc.view_settings.view_transform = "Standard"
    V = dict(a=((-2.6, 3.2, 1.5), (0, 0, .4)), b=((2.6, -3.2, 1.7), (0, 0, .4)), c=((-1.1, .9, 1.7), (0, -.4, .5)), d=((4.0, .1, .7), (0, 0, .45)), e=((0, 3.4, 1.7), (0, .3, .4)), f=((.5, 1.5, 1.3), (0, -.3, .5)))
    for nm, (p, t) in V.items():
        drv.hide_render = nm == "f"; p, t = Vector(p), Vector(t); cam.location = p; cam.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(arg("--shots"), f"r_{nm}.png"); bpy.ops.render.render(write_still=True)
