# 5216 Forbes Avenue (OSM way/544174416, CMU-owned house, 1930, red brick) massing for CMU Sim.
# Re-runnable; rebuilds FORBES_5216 > FORBES_5216_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_5216.blend \
#       --python blender/reference/forbes_5216/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/forbes_5216/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 19.76 and prints a height map; src/map.py prints
# p50 / max / min maps of a window, src/plot.py draws top views / sections into renders/, src/fit.py fits the roof
# planes, src/edges.py prints wall / eave extents; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (670.333, -313.623) (the OSM SW corner), rotated TH = 30.82 deg (the OSM S wall
#       bearing). u = dx cos + dy sin (+u = ENE, toward Forbes Ave, whose centreline runs along v at u ~30),
#       v = -dx sin + dy cos (+v = NNW, toward 5210 Forbes / Woodlawn Apartments). The street front is the EAST (+u) face.
#   All heights are h = z - 19.76 (the median bare-earth level of ref.json); Z = 19.76 + h.
# Building (Street View Nov 2024 from Forbes Ave, Google 3D obliques): a red-brick two-storey main block with a
#   side-gabled roof (ridge parallel to Forbes, along v), white siding on the upper storey of both eave walls (E, W) over
#   a pent roof at the floor line on the rear (W) wall; a one-and-a-half-storey front wing toward Forbes with a steep
#   front-facing gable (ridge along u), a wide four-light window and a small attic window; a chimney where the wing
#   ridge meets the main block; a shed hood over the entrance in the angle S of the wing.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "forbes_5216", "FORBES_5216", "FORBES_5216_MASSING"

OX, OY, TH = 670.333, -313.623, 30.82
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 19.76


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 19.76) ----------------
# Main block walls (edges.py):
#   S gable wall: 52 wall-face returns (u 1..8, h 1..5.8) at v -1.55..-1.01, median -1.31 -> v -1.33.
#   N gable wall: 122 wall-face returns at v 6.63..7.02, median 6.84 -> v 6.82.
#   Rakes: roof returns reach v -1.53 (p5) and 6.88..7.10 -> rake edges v -1.53 / 6.97 (~0.2 m gable overhang).
#   Eaves (fit.py on-plane returns, min / max u per 0.5 m strip): W 0.31..0.65 (typ. 0.35-0.5), E 8.38..8.66 -> eaves
#     u 0.38 / 8.58, symmetric about the ridge (u 4.48).
#   E wall: the entrance hood's top returns start at u 8.04-8.07 (h 4.64) and 3 wall-face returns sit at u 7.60-8.06 ->
#     u 8.06. W wall: by symmetry about the ridge u 0.90, which is also where the W pent-roof returns stop (max u 0.93).
#     Eave overhang ~0.52 on both sides.
MAIN_W, MAIN_E, MAIN_S, MAIN_N = 0.90, 8.06, -1.33, 6.82
EAVE_W, EAVE_E, RAKE_S, RAKE_N = 0.38, 8.58, -1.53, 6.97
ROOF_T = 0.25  # massing roof slab thickness (vertical)


# Main roof (fit.py robust lstsq, chimney / wing / trees excluded):
#   W slope  h = 6.252 + 0.5083 u - 0.0185 v   (455 returns, med |res| 0.021; 27.0 deg)
#   E slope  h = 10.838 - 0.5163 u + 0.0147 v  (327 returns, med |res| 0.018; 27.3 deg)
#   -> ridge u 4.48 / h 8.48; eaves h 6.44 (W, u 0.38) and 6.41 (E, u 8.58).
def wslope(u, v):
    return 6.252 + 0.5083 * u - 0.0185 * v


def eslope(u, v):
    return 10.838 - 0.5163 * u + 0.0147 * v


def ridge_u(v):
    return (10.838 - 6.252 + (0.0147 + 0.0185) * v) / (0.5083 + 0.5163)


def main_top(u, v):
    return min(wslope(u, v), eslope(u, v))


# Front wing (toward Forbes): fit.py symmetric gable h = 6.471 - 0.0035 u - 0.7283 |v - 3.38| (391 returns, med 0.024;
#   36.1 deg), ridge along u at v 3.38 / h ~6.44.
#   Walls (edges.py): N wall-face returns v 6.52..6.74 (median 6.64); S wall-face returns v -0.02..0.39 (9, median 0.09)
#   -> v 0.05 / 6.64 (centred on the ridge, 3.33 / 3.26). E gable wall: 41 wall-face returns u 12.89..13.52, median 13.23.
#   Eaves: S roof returns reach v -0.21 (p5) / -0.36, N 6.75 (p95) / 6.94 -> eaves v -0.25 / 6.94; E rake u 13.40.
WING_W, WING_E, WING_S, WING_N = 7.90, 13.23, 0.05, 6.64      # W end buried 0.16 m inside the main block
WING_EAVE_S, WING_EAVE_N, WING_RAKE_E = -0.25, 6.94, 13.40
WING_RV = 3.38


def wing_top(u, v):
    return 6.471 - 0.0035 * u - 0.7283 * abs(v - WING_RV)


# W pent roof (rear wall, floor line; the 3D oblique shows a dark skirt roof between the brick ground floor and the
#   white-sided upper storey): fit.py h = 3.798 + 0.8036 u (54 returns under the main eave, med 0.059; 38.8 deg), from
#   the drip edge at u -0.18 (min u of the returns) up to the wall. Returns span v -1.2..6.7: the full wall length.
PENT_U0 = -0.18


def pent_h(u):
    return 3.798 + 0.8036 * u


# Entrance hood (in the angle S of the wing, on the main E wall): shed h = 7.573 - 0.3846 u - 0.0204 v (34 returns, med
#   0.033; 21 deg), 4.48 at the wall -> 3.82 at its drip edge u 9.75 (max u of the returns 9.74), over v -1.55 (min v of
#   the returns -1.58) to the wing's S wall. Street View shows a lantern and the house-number plaque under it.
HOOD_U1, HOOD_V0 = 9.75, -1.55
HOOD_T = 0.20


def hood_h(u, v):
    return 7.573 - 0.3846 * u - 0.0204 * v


# Chimney (15 returns h > 7.0 at u 8.03..9.04, v 2.98..3.94, h p50 7.43, max 7.56): on the wing ridge against the main E
#   wall. Box grown ~0.08 m past the outermost returns (lidar under-reads small stacks), top 7.52.
CHIMNEY = (8.00, 9.12, 2.90, 4.02, 7.52)

# Not modelled: the hedges / shrubs in front (returns h 1.1-1.6 at u 14.5..17.5), the trees S of the house, the 1.6-2 m
#   object at u -21..-17, v 6..7.5 (a parked vehicle at the edge of the rear parking pad).
# The garage way/544174118 (OSM u -21.3..-14.8, v 6.7..12.4) is NOT built: lidar has no return >= 1.5 m over its outline
#   and the DSM there equals the bare earth within 0.1-0.2 m (v 8..12) -> no standing structure in 2024; the outline is a
#   parking pad. Hide it in the manifest instead.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int(round((x - X0) / C)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / C)), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(poly, off=1.0):
    out = []
    n = len(poly)
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / L, -(u1 - u0) / L          # outward normal of a CCW polygon
        for t in range(21):
            f = t / 20
            out.append(dem_at(*G(u0 + (u1 - u0) * f + nu * off, v0 + (v1 - v0) * f + nv * off)))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (the site falls ~2.5 m from the rear yard
# to the Forbes Ave front).
OUTLINE = [(MAIN_W, MAIN_S), (MAIN_E, MAIN_S), (MAIN_E, WING_S), (WING_E, WING_S), (WING_E, WING_N), (MAIN_E, WING_N),
           (MAIN_E, MAIN_N), (MAIN_W, MAIN_N)]
_g = ring_ground(OUTLINE)
Z_GROUND_MIN, Z_GROUND_MAX = min(_g), max(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)
hb = Z_BASE - H0

parent = bpy.data.collections.get(TOP)
if parent is None:
    parent = bpy.data.collections.new(TOP)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_BrickRed": ((0.36, 0.14, 0.10, 1), 0.9, 0.0),          # walls, chimney: red brick (Street View Nov 2024)
    "MAT_RoofShingle": ((0.22, 0.18, 0.17, 1), 0.85, 0.0),      # all roofs: dark brown-grey asphalt shingle (3D oblique)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),         # roof edges, rake boards, hood fascia
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met

built = []


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2), len(me.polygons)))
    return ob


def prism_u2(name, u0, u1, prof0, prof1, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism along u: section prof0 [(v, h), ...] at u0 and prof1 (same vertex count, same order) at u1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u0, v), Z(h))) for v, h in prof0]
    b = [bm.verts.new((*G(u1, v), Z(h))) for v, h in prof1]
    bm.faces.new(a).material_index = cap_mat
    bm.faces.new(b[::-1]).material_index = cap_mat
    n = len(prof0)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([a[i], a[j], b[j], b[i]]).material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def prism_v2(name, v0, v1, prof0, prof1, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism along v: section prof0 [(u, h), ...] at v0 and prof1 (same vertex count, same order) at v1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v0), Z(h))) for u, h in prof0]
    b = [bm.verts.new((*G(u, v1), Z(h))) for u, h in prof1]
    bm.faces.new(a).material_index = cap_mat
    bm.faces.new(b[::-1]).material_index = cap_mat
    n = len(prof0)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([a[i], a[j], b[j], b[i]]).material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def box(name, u0, u1, v0, v1, h0, h1, mats):
    p = [(u0, h0), (u1, h0), (u1, h1), (u0, h1)]
    return prism_v2(name, v0, v1, p, p, mats)


# ---- main block walls: gable-ended prism along v; the gable top sits 0.12 m inside the roof slab (no coplanar faces) ----
def main_wall_section(v):
    ur = ridge_u(v)
    return [(MAIN_W, hb), (MAIN_E, hb), (MAIN_E, eslope(MAIN_E, v) - 0.12), (ur, wslope(ur, v) - 0.12),
            (MAIN_W, wslope(MAIN_W, v) - 0.12)]


prism_v2("M_Main", MAIN_S, MAIN_N, main_wall_section(MAIN_S), main_wall_section(MAIN_N), ["MAT_BrickRed"])


# ---- main roof slab: top on the fitted planes, eaves u 0.38 / 8.58, rakes v -1.53 / 6.97 ----
def main_roof_section(v):
    ur = ridge_u(v)
    return [(EAVE_W, wslope(EAVE_W, v) - ROOF_T), (ur, wslope(ur, v) - ROOF_T), (EAVE_E, eslope(EAVE_E, v) - ROOF_T),
            (EAVE_E, eslope(EAVE_E, v)), (ur, wslope(ur, v)), (EAVE_W, wslope(EAVE_W, v))]


# section edges: 0 W soffit, 1 E soffit, 2 E fascia, 3 E slope, 4 W slope, 5 W fascia
prism_v2("M_MainRoof", RAKE_S, RAKE_N, main_roof_section(RAKE_S), main_roof_section(RAKE_N),
         ["MAT_TrimWhite", "MAT_RoofShingle"], cap_mat=0, mat_of_edge=lambda i: 1 if i in (3, 4) else 0)


# ---- front wing walls: gable-ended prism along u; gable top 0.12 m inside the wing roof slab ----
def wing_wall_section(u):
    return [(WING_S, hb), (WING_N, hb), (WING_N, wing_top(u, WING_N) - 0.12), (WING_RV, wing_top(u, WING_RV) - 0.12),
            (WING_S, wing_top(u, WING_S) - 0.12)]


prism_u2("M_Wing", WING_W, WING_E, wing_wall_section(WING_W), wing_wall_section(WING_E), ["MAT_BrickRed"])


# ---- front wing roof slab: from inside the main block (u 7.90, under the main E eave) to the E rake u 13.40 ----
def wing_roof_section(u):
    return [(WING_EAVE_S, wing_top(u, WING_EAVE_S) - ROOF_T), (WING_RV, wing_top(u, WING_RV) - ROOF_T),
            (WING_EAVE_N, wing_top(u, WING_EAVE_N) - ROOF_T), (WING_EAVE_N, wing_top(u, WING_EAVE_N)),
            (WING_RV, wing_top(u, WING_RV)), (WING_EAVE_S, wing_top(u, WING_EAVE_S))]


prism_u2("M_WingRoof", WING_W, WING_RAKE_E, wing_roof_section(WING_W), wing_roof_section(WING_RAKE_E),
         ["MAT_TrimWhite", "MAT_RoofShingle"], cap_mat=0, mat_of_edge=lambda i: 1 if i in (3, 4) else 0)

# ---- W pent roof (rear wall, floor line): sloped slab from the drip edge u -0.18 into the wall (to u 1.00) ----
PENT_U1 = MAIN_W + 0.10
psec = [(PENT_U0, pent_h(PENT_U0) - 0.15), (PENT_U1, pent_h(PENT_U1) - 0.15), (PENT_U1, pent_h(PENT_U1)),
        (PENT_U0, pent_h(PENT_U0))]
prism_v2("M_PentW", MAIN_S, MAIN_N, psec, psec, ["MAT_TrimWhite", "MAT_RoofShingle"], cap_mat=0,
         mat_of_edge=lambda i: 1 if i == 2 else 0)

# ---- entrance hood (S of the wing, on the main E wall): shed slab from inside the wall (u 7.96) to u 9.75 ----
bm = bmesh.new()
hu0 = MAIN_E - 0.10
cs = [(hu0, HOOD_V0), (HOOD_U1, HOOD_V0), (HOOD_U1, WING_S + 0.05), (hu0, WING_S + 0.05)]
lo = [bm.verts.new((*G(u, v), Z(hood_h(u, v) - HOOD_T))) for u, v in cs]
hi = [bm.verts.new((*G(u, v), Z(hood_h(u, v)))) for u, v in cs]
bm.faces.new(lo[::-1]).material_index = 0
bm.faces.new(hi).material_index = 1
for i in range(4):
    j = (i + 1) % 4
    bm.faces.new([lo[i], lo[j], hi[j], hi[i]]).material_index = 0
finish("M_EntryHood", bm, ["MAT_TrimWhite", "MAT_RoofShingle"])

# ---- chimney (bottom buried in the wing roof / main wall) ----
cu0, cu1, cv0, cv1, ctop = CHIMNEY
box("M_Chimney", cu0, cu1, cv0, cv1, wing_top(cu1, cv0) - 0.6, ctop, ["MAT_BrickRed"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_GROUND_MAX", round(Z_GROUND_MAX, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("ridge u", round(ridge_u(2.7), 3), "h", round(wslope(ridge_u(2.7), 2.7), 3), "eaves h W", round(wslope(EAVE_W, 2.7), 2),
      "E", round(eslope(EAVE_E, 2.7), 2), "wing ridge h", round(wing_top(10.5, WING_RV), 2),
      "wing eaves h S", round(wing_top(10.5, WING_EAVE_S), 2), "N", round(wing_top(10.5, WING_EAVE_N), 2))

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
