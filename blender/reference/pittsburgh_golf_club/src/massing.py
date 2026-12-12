"""Pittsburgh Golf Club (5280 Northumberland St, Squirrel Hill North; club founded 1896) massing (PASS 1).  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/pittsburgh_golf_club.blend \
        --python blender/reference/pittsburgh_golf_club/src/massing.py

Rebuilds PITTSBURGH_GOLF_CLUB > PITTSBURGH_GOLF_CLUB_MASSING and saves the .blend.  Not a CMU building (cmu:false).

Two OSM ways, both name="Pittsburgh Golf Club", modelled together (ref.json is the merged reference written by
src/export_ref.py):
  way/544173624  WEST BUILDING (the "Cortile" / sports building): a red-brick hall with a light-grey standing-seam
                 double-gable roof (ridges N-S), a one-storey shed annex on its SW side, flat-roofed brick blocks on
                 its north side (skylights), and a lower red-brick wing with dark grey shingle gables running east.
  way/544173665  EAST BUILDING, the clubhouse proper: dark grey hipped/gabled main roof with end chimneys, a pedimented
                 four-column portico on the south (golf course / drive court) front, flat-roofed one-storey glazed
                 porches each side, a 3-storey flat-roofed north block clad in dark green siding facing Northumberland St.
The two are separate buildings (a drive / service ramp runs between them), one club complex.

Plan frames (all numbers from the 2024 USGS 3DEP lidar in ref.json via src/fit.py, src/grid.py, src/sec.py):
  west building  TH_W = -13.3 deg:  u = x cos TH + y sin TH,  v = -x sin TH + y cos TH   (u ~ east, v ~ north)
  clubhouse      TH_E = -14.9 deg   (same formulas)
Each part is a convex prism whose top is the lower envelope (min) of one or more roof planes
z = z0 + su (u - u0) + sv (v - v0); a gable is two planes, a flat roof one.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/pittsburgh_golf_club/ref.json"
SLUG_COLL = "PITTSBURGH_GOLF_CLUB"

TH_W = math.radians(-13.3)
TH_E = math.radians(-14.9)


def to_xy(th, u, v):
    c, s = math.cos(th), math.sin(th)
    return (u * c - v * s, u * s + v * c)


def P(z0, su=0.0, sv=0.0, u0=0.0, v0=0.0):
    """plane z = z0 + su (u - u0) + sv (v - v0), stored as (a, b, c) with z = a + b u + c v"""
    return (z0 - su * u0 - sv * v0, su, sv)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ------------------------------------------------------------------------------------------------ numbers
# WEST BUILDING (TH_W).  Hall roof: four planes of slope 0.483 (25.8 deg), mad 0.015 m.
HALL = dict(u0=592.2, u1=630.0, v0=-423.4, v1=-385.6)
HALL_W1 = P(53.70, 0.483, 0, 593.0)      # west slope of the west gable, ridge u 601.37 z 57.74
HALL_W2 = P(57.44, -0.483, 0, 602.0)
HALL_E1 = P(54.27, 0.483, 0, 610.5)      # east gable, ridge u 617.69 z 57.74
HALL_E2 = P(57.35, -0.482, 0, 618.5)     # long east slope, eave 51.8 at u 630
VALLEY = dict(u0=608.6, u1=610.4, z=54.3)    # flat valley gutter between the gables
SW_ANNEX = dict(u0=585.3, u1=HALL["u0"] + 0.2, v0=-422.3, v1=-407.7, plane=P(48.85, 0.167, 0, 585.5))
N_BLOCK_A = dict(ring=rect(613.2, 626.5, -385.8, -371.5), z=52.72)        # 2-storey flat block, skylights
N_BLOCK_B = dict(ring=[(626.5, -386.2), (642.6, -386.2), (642.6, -379.0), (635.2, -371.5), (626.5, -371.5)], z=49.75)
# flat block between the hall and block A, half under the big tree north of the hall (OSM omits it; Google 3D shows a
# dark flat roof with one rooftop unit). Lower lidar returns through the canopy sit at 54.5-56; west end uncertain.
N_BLOCK_C = dict(ring=rect(605.0, 613.3, -385.7, -372.0), z=55.5)
# grey-shingle gabled wing running east from the hall (ridge along u)
WING_W = dict(ring=rect(629.8, 653.0, -399.3, -386.0), planes=[P(49.51, 0, 0.504, 0, -398.5), P(53.2, 0, -0.5, 0, -391.2)])
WING_E = dict(ring=rect(653.0, 668.8, -399.3, -388.4), planes=[P(49.48, 0, 0.50, 0, -398.5), P(51.68, 0, -0.504, 0, -393.0)])
WING_PORCH = dict(ring=[(629.8, -401.6), (668.6, -401.6), (668.6, -399.2), (629.8, -399.2)], z=49.3)
WING_NOTCH = dict(ring=rect(629.8, 634.8, -404.9, -401.5), z=49.6)
LOW_NE = dict(ring=[(642.5, -386.6), (656.0, -386.6), (656.0, -384.6), (651.5, -381.6), (647.8, -380.4), (642.5, -380.4)],
              plane=P(50.47, -0.2, -0.26, 643.0, -386.5))
WING_CHIMNEY = dict(ring=rect(632.7, 634.1, -393.6, -391.6), z=58.4)

# CLUBHOUSE (TH_E)
CH_MAIN = dict(ring=rect(682.5, 708.2, -407.2, -396.6), planes=[P(59.93, 0, 0.538, 0, -407.0), P(63.02, 0, -0.547, 0, -401.0)])
CH_MAIN_W = dict(ring=rect(675.9, 682.6, -406.3, -396.6), z=59.62)       # low flat roofs at the gable ends
CH_MAIN_E = dict(ring=rect(708.1, 711.9, -407.2, -396.6), z=59.52)
CH_PORTICO = dict(ring=rect(689.4, 700.6, -414.2, -403.0), planes=[P(59.70, 0.456, 0, 690.0), P(61.96, -0.47, 0, 696.0)])
CH_NORTH = dict(ring=[(671.0, -400.6), (676.0, -400.6), (676.0, -396.6), (707.5, -396.6), (707.5, -386.2), (671.0, -386.2)], z=56.38)
CH_STEP = dict(ring=rect(707.4, 714.2, -396.7, -391.0), z=56.33)
CH_PENT1 = dict(ring=rect(693.0, 697.2, -395.0, -391.2), z=58.48)
CH_PENT2 = dict(ring=rect(699.2, 707.6, -395.6, -391.4), z=59.42)
CH_PORCH_W = dict(ring=rect(677.8, 689.5, -411.5, -406.2), plane=P(55.5, 0.103, 0.08, 678.5, -411.0))
CH_LOW_E = dict(ring=[(700.5, -411.6), (723.8, -411.6), (723.8, -396.0), (711.8, -396.0), (711.8, -407.1), (700.5, -407.1)], z=56.58)
CH_W_STEP = dict(ring=rect(671.3, 675.6, -403.1, -400.5), z=51.8)
CH_E_STACK = dict(ring=rect(709.3, 711.8, -400.2, -396.6), z=61.9)      # stack on the east end of the main roof
# flat canopy roof at the clubhouse SE corner running south toward the parking (white-trimmed porch in Google 3D)
CH_S_PORCH = dict(ring=rect(705.2, 710.8, -419.5, -411.5), z=56.0)
CH_CHIMNEYS = [rect(682.4, 684.1, -402.6, -400.6), rect(706.1, 707.9, -402.6, -400.6), rect(692.9, 697.0, -398.1, -396.4)]
CH_CHIMNEY_TOP = [64.28, 64.27, 64.43]

MATS = {
    "MAT_Brick": (0.46, 0.20, 0.15, 1),             # red brick of the west building (Google 3D)
    "MAT_RoofMetal": (0.72, 0.73, 0.72, 1),         # light grey standing-seam double gable
    "MAT_RoofShingleGrey": (0.30, 0.31, 0.32, 1),   # dark grey shingle / slate roofs
    "MAT_RoofMembraneDark": (0.22, 0.22, 0.23, 1),  # flat roofs
    "MAT_SidingGreen": (0.18, 0.27, 0.24, 1),       # dark green painted siding of the clubhouse
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(th, ring, buf=1.5):
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 12):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 12):
            x, y = to_xy(th, u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


# ------------------------------------------------------------------------------------------------ collections
parent = bpy.data.collections.get(SLUG_COLL)
if parent is None:
    parent = bpy.data.collections.new(SLUG_COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUG_COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUG_COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85
        if n == "MAT_RoofMetal":
            bsdf.inputs["Metallic"].default_value = 0.6
            bsdf.inputs["Roughness"].default_value = 0.45


# ------------------------------------------------------------------------------------------------ geometry
def zplane(pl, u, v):
    return pl[0] + pl[1] * u + pl[2] * v


def clip(poly, f):
    """keep the part of a convex polygon where f(p) <= 0 (f linear)"""
    out = []
    n = len(poly)
    for k in range(n):
        a, b = poly[k], poly[(k + 1) % n]
        fa, fb = f(a), f(b)
        if fa <= 0:
            out.append(a)
        if (fa < 0 < fb) or (fb < 0 < fa):
            t = fa / (fa - fb)
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def area(poly):
    return 0.5 * sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1]
                     for k in range(len(poly)))


def on_segment(p, a, b, tol=1e-6):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2
    if t < -tol or t > 1 + tol:
        return None
    px, py = a[0] + t * dx, a[1] + t * dy
    return t if math.hypot(px - p[0], py - p[1]) < 1e-5 else None


def prism(name, th, ring, planes, mat_wall, mat_roof, bottom=None):
    """closed convex prism, top = min(planes), bottom = ground min - 1 m (or `bottom`)"""
    if area(ring) < 0:
        ring = ring[::-1]
    regions = []
    for i, pi in enumerate(planes):
        reg = list(ring)
        for j, pj in enumerate(planes):
            if i != j:
                reg = clip(reg, lambda p, pi=pi, pj=pj: zplane(pi, *p) - zplane(pj, *p) - (1e-9 if i < j else -1e-9))
                if len(reg) < 3:
                    break
        if len(reg) >= 3 and abs(area(reg)) > 1e-6:
            regions.append((pi, reg))
    zb = ground_min(th, ring) - 1.0 if bottom is None else bottom
    PLAN[name] = [list(to_xy(th, *q)) for q in ring]

    def top(p):
        return min(zplane(pl, *p) for pl in planes)

    # boundary vertices: ring corners plus every region vertex on the ring
    bnd = []
    n = len(ring)
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        pts = {0.0: a}
        for _, reg in regions:
            for p in reg:
                t = on_segment(p, a, b)
                if t is not None and 1e-6 < t < 1 - 1e-6:
                    pts[round(t, 7)] = p
        bnd += [pts[t] for t in sorted(pts)]

    bm = bmesh.new()
    cache = {}

    def V(p, z):
        key = (round(p[0], 5), round(p[1], 5), round(z, 5))
        if key not in cache:
            x, y = to_xy(th, *p)
            cache[key] = bm.verts.new((x, y, z))
        return cache[key]

    faces = []
    for pl, reg in regions:
        f = bm.faces.new([V(p, zplane(pl, *p)) for p in reg])
        f.material_index = 1
    m = len(bnd)
    for k in range(m):
        a, b = bnd[k], bnd[(k + 1) % m]
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-6:
            continue
        f = bm.faces.new([V(a, zb), V(b, zb), V(b, top(b)), V(a, top(a))])
        f.material_index = 0
    f = bm.faces.new([V(p, zb) for p in reversed(bnd)])
    f.material_index = 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    # region tops that share a boundary vertex but not the full edge get stitched here
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[mat_wall])
    me.materials.append(bpy.data.materials[mat_roof])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


PLAN = {}


def flat(z):
    return [P(z)]


W, E = TH_W, TH_E
# west building ------------------------------------------------------------------------------
prism("M_HallWest", W, rect(HALL["u0"], VALLEY["u0"], HALL["v0"], HALL["v1"]), [HALL_W1, HALL_W2], "MAT_Brick", "MAT_RoofMetal")
prism("M_HallValley", W, rect(VALLEY["u0"], VALLEY["u1"], HALL["v0"], HALL["v1"]), flat(VALLEY["z"]), "MAT_Brick", "MAT_RoofMetal")
prism("M_HallEast", W, rect(VALLEY["u1"], HALL["u1"], HALL["v0"], HALL["v1"]), [HALL_E1, HALL_E2], "MAT_Brick", "MAT_RoofMetal")
prism("M_SWAnnex", W, rect(SW_ANNEX["u0"], SW_ANNEX["u1"], SW_ANNEX["v0"], SW_ANNEX["v1"]), [SW_ANNEX["plane"]], "MAT_Brick", "MAT_RoofMembraneDark")
prism("M_NorthBlockA", W, N_BLOCK_A["ring"], flat(N_BLOCK_A["z"]), "MAT_Brick", "MAT_RoofMembraneDark")
prism("M_NorthBlockB", W, N_BLOCK_B["ring"], flat(N_BLOCK_B["z"]), "MAT_Brick", "MAT_RoofMembraneDark")
prism("M_NorthBlockC", W, N_BLOCK_C["ring"], flat(N_BLOCK_C["z"]), "MAT_Brick", "MAT_RoofMembraneDark")
prism("M_WingWest", W, WING_W["ring"], WING_W["planes"], "MAT_Brick", "MAT_RoofShingleGrey")
prism("M_WingEast", W, WING_E["ring"], WING_E["planes"], "MAT_Brick", "MAT_RoofShingleGrey")
prism("M_WingPorch", W, WING_PORCH["ring"], flat(WING_PORCH["z"]), "MAT_Brick", "MAT_RoofMembraneDark")
prism("M_WingNotch", W, WING_NOTCH["ring"], flat(WING_NOTCH["z"]), "MAT_Brick", "MAT_RoofMembraneDark")
prism("M_LowNE", W, LOW_NE["ring"], [LOW_NE["plane"]], "MAT_Brick", "MAT_RoofMembraneDark")
prism("M_WingChimney", W, WING_CHIMNEY["ring"], flat(WING_CHIMNEY["z"]), "MAT_Brick", "MAT_Brick")
# clubhouse ------------------------------------------------------------------------------------
prism("M_CH_Main", E, CH_MAIN["ring"], CH_MAIN["planes"], "MAT_SidingGreen", "MAT_RoofShingleGrey")
prism("M_CH_MainW", E, CH_MAIN_W["ring"], flat(CH_MAIN_W["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_MainE", E, CH_MAIN_E["ring"], flat(CH_MAIN_E["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_Portico", E, CH_PORTICO["ring"], CH_PORTICO["planes"], "MAT_SidingGreen", "MAT_RoofShingleGrey")
for k, ring in enumerate([[(671.0, -400.6), (676.0, -400.6), (676.0, -386.2), (671.0, -386.2)],
                          rect(676.0, 707.5, -396.6, -386.2)]):
    prism(f"M_CH_North{'AB'[k]}", E, ring, flat(CH_NORTH["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_Step", E, CH_STEP["ring"], flat(CH_STEP["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_Pent1", E, CH_PENT1["ring"], flat(CH_PENT1["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_Pent2", E, CH_PENT2["ring"], flat(CH_PENT2["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_PorchW", E, CH_PORCH_W["ring"], [CH_PORCH_W["plane"]], "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_LowE_S", E, rect(700.5, 723.8, -411.6, -407.1), flat(CH_LOW_E["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_LowE_N", E, rect(711.8, 723.8, -407.2, -396.0), flat(CH_LOW_E["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_WStep", E, CH_W_STEP["ring"], flat(CH_W_STEP["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
prism("M_CH_EastStack", E, CH_E_STACK["ring"], flat(CH_E_STACK["z"]), "MAT_Brick", "MAT_Brick")
prism("M_CH_SouthPorch", E, CH_S_PORCH["ring"], flat(CH_S_PORCH["z"]), "MAT_SidingGreen", "MAT_RoofMembraneDark")
for k, (ring, zt) in enumerate(zip(CH_CHIMNEYS, CH_CHIMNEY_TOP)):
    prism(f"M_CH_Chimney{k + 1}", E, ring, flat(zt), "MAT_Brick", "MAT_Brick")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print("MASSING objects", len(coll.objects), "triangles", tris)
(Path(__file__).resolve().parent / "_plan.json").write_text(json.dumps(PLAN)) if "__file__" in globals() else None
bpy.ops.wm.save_mainfile()
