"""Schenley Plaza Pavilion ("the Tent", OSM way/839133827; not CMU), PASS 2: membrane look, perimeter, details.
Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/schenley_plaza_pavilion.blend \
        --python blender/reference/schenley_plaza_pavilion/src/facades.py

1. re-execs massing.py in-process (no verify, no save), then edits the massing without touching its fit
   (A, PROFILE, R_EAVE kept):
   - M_Membrane rebuilt as a 15-bay pole tent: the eave runs in straight chords between the 15 side poles (the eave
     vertex of each pole sits on the measured R_EAVE outline), the inner rings blend from the smooth lidar outline
     (crown) to that polygon (eave) linearly in s, 2 vertices per bay (pole line + mid-bay). Top faces
     MAT_TentFabric (off-white), underside / valance lining / hem MAT_TentFabricUnder (the warm translucent look
     from inside). Straight 0.67 m valance (Street View Nov 2024: no scallops).
   - M_Mast thinner (r 0.085; the photosphere shows a ~0.17 m aluminium centre pole), M_Pole_00..14 at the 15
     fitted pole positions (src/poles_fit.py -> src/_poles.json), r 0.035, 0.20 m inside the eave.
2. details: underside seams (radial at every pole line and mid-bay, 8 cross seams), crown ring + spokes under the
   crown, pole-top caps, the floodlight cluster clamped to the mast (Mar 2017), the mast base plate;
3. the 15 grey side-wall curtains, each gathered and tied back at its pole (curtain colour Nov 2024; tie-backs as
   in the Mar 2017 / Dec 2018 imagery) -- these collide, so the player stops at the poles and walks in through the
   open bays;
4. the brick-paver floor pad under the canopy (+0.03 over REF DEM, no collision): the Schenley Plaza landscape
   spec only has the asphalt tent_ring round the old OSM outline, with a hole where the procedural building was;
5. box UVs (1 unit = 1 m), report, save.

Sources: USGS 3DEP 2024 lidar (ref.json); Street View Nov 2024 (Schenley Dr), the Mar 2017 photosphere inside the
tent, Google Maps 3D; reference only. Frame: X east, Y north, Z = NAVD88 - 272 m.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "schenley_plaza_pavilion", "SCHENLEY_PLAZA_PAVILION"
SRC = ROOT / f"blender/reference/{SLUG}/src"

# ------------------------------------------------------------------------------------------------ clean previous pass
top = bpy.data.collections.get(TOP)
if top is not None:
    for c in list(top.children):
        if c.name != TOP + "_MASSING":
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

# ------------------------------------------------------------------------------------------------ massing (re-exec)
NS = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}   # "__v__": massing skips its verify + save
exec(compile((SRC / "massing.py").read_text(encoding="utf-8"), str(SRC / "massing.py"), "exec"), NS)
A, R_EAVE, PROFILE, RINGS_S = NS["A"], NS["R_EAVE"], NS["PROFILE"], NS["RINGS_S"]
prof, link, cylinder = NS["prof"], NS["link"], NS["cylinder"]
MEMBRANE_T, Z_VALANCE_BOT, VALANCE_T, Z_GROUND = NS["MEMBRANE_T"], NS["Z_VALANCE_BOT"], NS["VALANCE_T"], NS["Z_GROUND"]
Z_EAVE = prof(1.0)
# ------------------------------------------------------------------------------------------------ materials
# (rgb, roughness, metallic, backface culling)
MATS = {
    "MAT_TentFabric": ((0.80, 0.76, 0.62), 0.8, 0.0, True),       # light cream PVC membrane top (Google 3D, Street View)
    "MAT_TentFabricUnder": ((0.86, 0.75, 0.57), 0.9, 0.0, True),  # sunlit underside: warm translucent tan (2017 sphere)
    "MAT_TentSeam": ((0.74, 0.64, 0.48), 0.9, 0.0, True),         # welded seams / webbing, seen from below
    "MAT_MetalAluminium": ((0.72, 0.73, 0.74), 0.4, 0.8, True),   # mast, side poles, crown ring, floodlights
    "MAT_TentCurtain": ((0.50, 0.52, 0.53), 0.95, 0.0, True),     # grey side-wall curtains (Nov 2024)
    "MAT_BrickPaver": ((0.40, 0.34, 0.28), 0.9, 0.0, True),       # weathered grey-tan / brown pavers (Dec 2018 pano)
}
for n, (rgb, rough, metal, cull) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.use_backface_culling = cull
FAB, UNDER, SEAM, ALU, CURT, PAVER = MATS.keys()

top = bpy.data.collections[TOP]
MASS = bpy.data.collections[TOP + "_MASSING"]


def remove_obj(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


# ------------------------------------------------------------------------------------------------ ground (REF DEM)
REF = json.load(open(ROOT / f"blender/reference/{SLUG}/ref.json"))
DEM = REF["dem"]


def dem(x, y):
    nx, ny, c = DEM["nx"], DEM["ny"], DEM["cell"]
    fx, fy = (x - DEM["x0"]) / c, (y - DEM["y0"]) / c
    i, j = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - i, fy - j
    z = lambda a, b: float(DEM["z"][min(max(b, 0), ny - 1) * nx + min(max(a, 0), nx - 1)])
    return (z(i, j) * (1 - tx) + z(i + 1, j) * tx) * (1 - ty) + (z(i, j + 1) * (1 - tx) + z(i + 1, j + 1) * tx) * ty


# ------------------------------------------------------------------------------------------------ plan geometry
def r_eave(bearing):
    """Measured eave radius from A at a bearing (deg cw from N), linear between the 7.5 deg samples."""
    b = bearing % 360
    k = int(b // 7.5)
    f = (b - k * 7.5) / 7.5
    return R_EAVE[k % 48] * (1 - f) + R_EAVE[(k + 1) % 48] * f


def bearing_of(x, y):
    return math.degrees(math.atan2(x - A[0], y - A[1])) % 360


def polar(b, r):
    return (A[0] + r * math.sin(math.radians(b)), A[1] + r * math.cos(math.radians(b)))


# 15 side poles: Mar 2017 photosphere inside the tent, 15 distinct poles in six overlapping views (every overlap
# matched within 2-5 deg); camera / compass / phase fitted with equal arc spacing (src/poles_fit.py, rms ~3 deg).
POLES = json.load(open(SRC / "_poles.json"))
PB = sorted(bearing_of(x, y) for x, y in POLES["xy"])
NP = len(PB)
# The measured outline (p97 radius every 7.5 deg, median-5 filtered over 37.5 deg > one 24 deg bay) averages vertex
# and chord, so the eave vertices sit 1.5 % outside it: a straight bay of +-12 deg then has the measured mean radius
# (mean of cos12/cos(t) over the bay = 0.985), which keeps the lidar fit unbiased.
VERT_K = 1.015
V = [polar(b, r_eave(b) * VERT_K) for b in PB]  # eave vertex over each pole
POLE_IN = 0.20                                  # pole axis inside the eave line (valance 0.10 + curtain)
SUB = 2                                         # membrane vertices per bay: pole line + mid-bay
NU = NP * SUB


def eave_poly(u):
    """Eave polygon point at perimeter parameter u (0..NP, integer = pole k)."""
    k = int(math.floor(u)) % NP
    f = u - math.floor(u)
    a, b = V[k], V[(k + 1) % NP]
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)


def eave_pt(s, u):
    """Eave point used for the ring at s: smooth lidar outline at the crown, the pole polygon at the eave."""
    p = eave_poly(u)
    b = bearing_of(*p)
    q = polar(b, r_eave(b))
    return (q[0] + (p[0] - q[0]) * s, q[1] + (p[1] - q[1]) * s)


def ring_xy(s, u, inset=0.0):
    e = eave_pt(s, u)
    dx, dy = e[0] - A[0], e[1] - A[1]
    d = math.hypot(dx, dy)
    k = (s * d - inset) / d
    return (A[0] + dx * k, A[1] + dy * k)


RZ = [prof(s) for s in RINGS_S]


def zmesh(s):
    """Membrane top z as the mesh has it (linear between RINGS_S rings)."""
    for (s0, z0), (s1, z1) in zip(zip(RINGS_S, RZ), zip(RINGS_S[1:], RZ[1:])):
        if s <= s1:
            return z0 + (z1 - z0) * (max(s, s0) - s0) / (s1 - s0)
    return RZ[-1]


def outward(k):
    """Unit outward normal (plan) at pole k: bisector of the two adjacent bays."""
    a, b, c = V[(k - 1) % NP], V[k], V[(k + 1) % NP]
    t = Vector((c[0] - a[0], c[1] - a[1], 0)).normalized()
    n = Vector((t.y, -t.x, 0))
    if n.dot(Vector((b[0] - A[0], b[1] - A[1], 0))) < 0:
        n = -n
    return n, t


# ------------------------------------------------------------------------------------------------ 1. massing edits
remove_obj("M_Membrane")
loops, mats = [], []
for s in RINGS_S:                                                   # top, crown -> eave
    loops.append([(*ring_xy(s, i / SUB), prof(s)) for i in range(NU)])
loops.append([(*ring_xy(1.0, i / SUB), Z_VALANCE_BOT) for i in range(NU)])              # valance outer hem
loops.append([(*ring_xy(1.0, i / SUB, VALANCE_T), Z_VALANCE_BOT) for i in range(NU)])   # valance inner hem
loops.append([(*ring_xy(1.0, i / SUB, VALANCE_T), Z_EAVE - MEMBRANE_T) for i in range(NU)])
for s in reversed(RINGS_S[:-1]):                                    # underside, eave -> crown
    loops.append([(*ring_xy(s, i / SUB), prof(s) - MEMBRANE_T) for i in range(NU)])
N_TOPGAPS = len(RINGS_S)            # top rings gaps + the valance outer face use the top fabric
bm = bmesh.new()
VV = [[bm.verts.new(p) for p in lp] for lp in loops]
for gi, (a, b) in enumerate(zip(VV, VV[1:])):
    for k in range(NU):
        f = bm.faces.new([a[k], a[(k + 1) % NU], b[(k + 1) % NU], b[k]])
        f.material_index = 0 if gi < N_TOPGAPS else 1
bm.faces.new(VV[0]).material_index = 0
bm.faces.new(list(reversed(VV[-1]))).material_index = 1
memb = link("M_Membrane", bm, [FAB, UNDER])

for o in [o for o in MASS.objects if o.name.startswith("M_Pole_") or o.name == "M_Mast"]:
    remove_obj(o.name)
MAST_R = 0.085
Z_MAST_TOP = RZ[0] - MEMBRANE_T + 0.05
cylinder("M_Mast", A[0], A[1], MAST_R, Z_GROUND - 0.3, Z_MAST_TOP, 10, ALU)
Z_POLE_TOP = Z_EAVE - MEMBRANE_T + 0.06
POLE_XY = []
for k in range(NP):
    n, _t = outward(k)
    x, y = V[k][0] - n.x * POLE_IN, V[k][1] - n.y * POLE_IN
    POLE_XY.append((x, y))
    cylinder(f"M_Pole_{k:02d}", x, y, 0.035, Z_GROUND - 0.3, Z_POLE_TOP, 6, ALU)

# ------------------------------------------------------------------------------------------------ collections, builders
COLLS = {}


def coll(key, collide=True):
    name = f"{TOP}_{key}"
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        top.children.link(c)
    if not collide:
        c["cm_collide"] = 0
    COLLS[key] = c
    return c


def emit(name, bm, mat_list, collection, collide=True, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mat_list:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    if not collide:
        ob["cm_collide"] = 0
    collection.objects.link(ob)
    return ob


def tube(bm, pts, r, seg=8, cap=True, mi=0):
    """Closed round tube along a polyline."""
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * j / seg) * a + math.sin(2 * math.pi * j / seg) * b))
                      for j in range(seg)])
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(seg):
            bm.faces.new([r0[j], r0[(j + 1) % seg], r1[(j + 1) % seg], r1[j]]).material_index = mi
    if cap:
        bm.faces.new(rings[0]).material_index = mi
        bm.faces.new(list(reversed(rings[-1]))).material_index = mi


def box(bm, c, ax, ay, az, hx, hy, hz, mi=0):
    """Oriented box: centre c, unit axes ax/ay/az, half sizes."""
    vs = [bm.verts.new(c + sx * hx * ax + sy * hy * ay + sz * hz * az)
          for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f]).material_index = mi


# ------------------------------------------------------------------------------------------------ 2. underside seams
# Mar 2017 photosphere: a radial seam on every pole line and one mid-bay, and cross seams about every 1.2 m of slope.
SEAM_W, SEAM_OFF = 0.022, 0.035
seams = bmesh.new()


def under(s, u):
    x, y = ring_xy(s, u)
    return Vector((x, y, zmesh(s) - MEMBRANE_T - SEAM_OFF))


def strip(p0, p1, side, down=True):
    """Flat quad strip p0 -> p1 offset +-side, facing down."""
    vs = [seams.verts.new(p) for p in (p0 - side, p0 + side, p1 + side, p1 - side)]
    f = seams.faces.new(vs)
    f.normal_update()
    if (f.normal.z > 0) == down:
        f.normal_flip()


S_RAD = [s for s in RINGS_S[:-1]]
for i in range(NU):
    u = i / SUB
    for s0, s1 in zip(S_RAD, S_RAD[1:]):
        p0, p1 = under(s0, u), under(s1, u)
        d = p1 - p0
        side = Vector((-d.y, d.x, 0)).normalized() * SEAM_W
        strip(p0, p1, side)
for s in (0.2, 0.275, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85):
    for i in range(NU):
        p0, p1 = under(s, i / SUB), under(s, (i + 1) / SUB)
        rad = Vector((p0.x + p1.x - 2 * A[0], p0.y + p1.y - 2 * A[1], 0)).normalized()
        dz = (zmesh(s + 0.01) - zmesh(s - 0.01)) / 0.02 / max(math.hypot(p0.x - A[0], p0.y - A[1]) / s, 1e-6)
        side = (rad + Vector((0, 0, dz))).normalized() * SEAM_W
        strip(p0, p1, side)
emit("D_Seams", seams, [SEAM], coll("SEAM_DETAIL", False), collide=False, recalc=False)

# ------------------------------------------------------------------------------------------------ crown, poles, lights
det = bmesh.new()
Z_RING = RZ[0] - MEMBRANE_T - 0.06
ring_pts = [Vector((A[0] + 0.66 * math.cos(2 * math.pi * j / 16), A[1] + 0.66 * math.sin(2 * math.pi * j / 16), Z_RING))
            for j in range(17)]
tube(det, ring_pts, 0.045, seg=6, cap=False)                       # crown ring (a closed loop: ends meet)
for j in range(2):                                                  # spokes across the oculus
    a = math.pi / 4 + j * math.pi / 2
    d = Vector((math.cos(a), math.sin(a), 0))
    box(det, Vector((A[0], A[1], Z_RING)), d, Vector((-d.y, d.x, 0)), Vector((0, 0, 1)), 0.66, 0.025, 0.025)
for k, (x, y) in enumerate(POLE_XY):                                # pole-top caps (eave fitting)
    n, t = outward(k)
    box(det, Vector((x, y, Z_POLE_TOP - 0.12)), t, n, Vector((0, 0, 1)), 0.06, 0.06, 0.06)
box(det, Vector((A[0], A[1], Z_GROUND + 0.012)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)),
    0.20, 0.20, 0.012)                                              # mast base plate
# floodlight cluster clamped to the mast (Mar 2017: four PAR-can heads at ~3.6-4.4 m on short arms, aimed down/out)
for j, (zl, bdeg) in enumerate(((3.65, 20), (3.9, 110), (4.15, 200), (4.4, 290))):
    d = Vector((math.sin(math.radians(bdeg)), math.cos(math.radians(bdeg)), 0))
    base = Vector((A[0], A[1], zl)) + d * (MAST_R + 0.05)
    box(det, base, d, Vector((-d.y, d.x, 0)), Vector((0, 0, 1)), 0.05, 0.02, 0.02)          # clamp arm
    axis = (d - Vector((0, 0, 0.9))).normalized()
    c = base + d * 0.12
    tube(det, [c - axis * 0.12, c + axis * 0.12], 0.085, seg=10)
emit("D_MastLights_PoleCaps", det, [ALU], coll("METAL_DETAIL", False), collide=False)

# ------------------------------------------------------------------------------------------------ 3. curtains
# Each bay has a grey side-wall curtain; tied back, every pole carries a gathered bundle: wide where it hangs from
# the eave track, pinched at the tie (~1.2 m), flaring onto the pavers. Folds: 7 lobes round the section.
CURTAIN = coll("FACADE_PERIMETER")
LEVELS = [  # z above floor, half width along the eave, half depth across it
    (0.00, 0.30, 0.15), (0.25, 0.25, 0.13), (0.65, 0.17, 0.10), (1.00, 0.11, 0.08), (1.18, 0.08, 0.07),
    (1.36, 0.11, 0.08), (1.85, 0.20, 0.09), (2.45, 0.30, 0.10), (2.95, 0.38, 0.10), (Z_EAVE - MEMBRANE_T - 0.02, 0.42, 0.10)]
SEC = 14
cb = bmesh.new()
for k, (x, y) in enumerate(POLE_XY):
    n, t = outward(k)
    g = dem(x, y)
    rings = []
    for zi, (z, hw, hd) in enumerate(LEVELS):
        zz = z if zi == len(LEVELS) - 1 else g + z
        ring = []
        for j in range(SEC):
            a = 2 * math.pi * j / SEC
            fold = 1.0 + 0.14 * math.cos(7 * a + 0.6 * zi)
            p = Vector((x, y, zz)) + t * (hw * math.cos(a) * fold) + n * (hd * math.sin(a) * fold - 0.01)
            ring.append(cb.verts.new(p))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(SEC):
            cb.faces.new([r0[j], r0[(j + 1) % SEC], r1[(j + 1) % SEC], r1[j]])
    cb.faces.new(list(reversed(rings[0])))
    cb.faces.new(rings[-1])
emit("F_Curtains", cb, [CURT], CURTAIN)

# curtain feet: a round light-grey foot disc (~0.5 m) on the pavers under each bundle (Dec 2018 pano), no collision
feet = bmesh.new()
for k, (x, y) in enumerate(POLE_XY):
    g = dem(x, y) + 0.03
    bot = [feet.verts.new((x + 0.25 * math.cos(2 * math.pi * j / 12), y + 0.25 * math.sin(2 * math.pi * j / 12), g))
           for j in range(12)]
    tp = [feet.verts.new((v.co.x, v.co.y, g + 0.035)) for v in bot]
    for j in range(12):
        feet.faces.new([bot[j], bot[(j + 1) % 12], tp[(j + 1) % 12], tp[j]])
    feet.faces.new(tp)
emit("D_CurtainFeet", feet, [ALU], coll("METAL_DETAIL", False), collide=False)

# ------------------------------------------------------------------------------------------------ 4. paver floor
FLOOR_S = [0.0, 0.3, 0.6, 0.85, 1.0]
fb = bmesh.new()
centre = fb.verts.new((A[0], A[1], dem(*A) + 0.03))
FR = []
for s in FLOOR_S[1:]:
    ring = []
    for i in range(NU):
        x, y = ring_xy(s, i / SUB, 0.05 if s == 1.0 else 0.0)
        ring.append(fb.verts.new((x, y, dem(x, y) + 0.03)))
    FR.append(ring)
for i in range(NU):
    fb.faces.new([centre, FR[0][i], FR[0][(i + 1) % NU]])
for r0, r1 in zip(FR, FR[1:]):
    for i in range(NU):
        fb.faces.new([r0[i], r1[i], r1[(i + 1) % NU], r0[(i + 1) % NU]])
skirt = [fb.verts.new((v.co.x, v.co.y, v.co.z - 0.06)) for v in FR[-1]]
for i in range(NU):
    fb.faces.new([FR[-1][i], skirt[i], skirt[(i + 1) % NU], FR[-1][(i + 1) % NU]])
for f in fb.faces:
    f.normal_update()
    if f.normal.z < -0.1 or (abs(f.normal.z) < 0.1 and f.normal.dot(Vector((f.calc_center_median().x - A[0], f.calc_center_median().y - A[1], 0))) < 0):
        f.normal_flip()
emit("F_FloorPavers", fb, [PAVER], coll("FLOOR_DETAIL", False), collide=False, recalc=False)


# ------------------------------------------------------------------------------------------------ 5. UVs, report, save
def box_uv(ob):
    me = ob.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    mw = ob.matrix_world
    for p in me.polygons:
        nrm = p.normal
        ax = max(range(3), key=lambda i: abs(nrm[i]))
        for li in p.loop_indices:
            co = mw @ me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


tris = 0
for o in all_objs(top):
    if o.type == "MESH":
        box_uv(o)
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
report = {
    "poles": NP, "pole_bearings": [round(b, 1) for b in PB], "pole_xy": [[round(x, 2), round(y, 2)] for x, y in POLE_XY],
    "z_eave": round(Z_EAVE, 2), "z_valance_hem": Z_VALANCE_BOT, "z_pole_top": round(Z_POLE_TOP, 2),
    "floor_z": [round(min(dem(x, y) for x, y in POLE_XY) + 0.03, 2), round(max(dem(x, y) for x, y in POLE_XY) + 0.03, 2)],
    "triangles": tris, "collections": [c.name for c in top.children],
}
print("FACADES", json.dumps(report))
json.dump(report, open(SRC / "_facades_report.json", "w"), indent=1)
bpy.ops.wm.save_mainfile()
