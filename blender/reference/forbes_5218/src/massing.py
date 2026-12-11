# 5218 Forbes Ave. (OSM way/544173747, CMU-owned house, 1931, 2.5 storeys, brick) massing for CMU Sim.
# Re-runnable; rebuilds FORBES_5218 > FORBES_5218_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_5218.blend \
#       --python blender/reference/forbes_5218/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/forbes_5218/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 20.45 and prints a height map; src/map.py prints
# p50 / max / min maps of a window, src/prof2.py the robust roof-plane fits, dormer edges and chimney points; NOTES.md
# has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (672.438, -317.176) (the OSM W corner), rotated TH = -60.9 deg. The OSM ring
#       is at -59.18 deg, but the lidar wall-face returns of both long walls drift 0.4 m across the ring in that frame;
#       at -60.9 deg they are straight (NW wall u 0.18-0.29 for every 2 m strip, SE wall u 7.42-7.46).
#       u = dx cos + dy sin (+u = SE, from the NW side wall toward 5214 / the SE side wall),
#       v = -dx sin + dy cos (+v = NE, from the back yard toward Forbes Ave; the street front is the NE face).
#   All heights are h = z - 20.45 (the median bare-earth level of ref.json); Z = 20.45 + h.
# Building (Street View Nov 2024, Google 3D): a dark red-brown brick house, two full storeys under a SIDE-GABLED roof
#   whose ridge runs parallel to Forbes Ave (along u): the long NW and SE walls are brick gable walls, the eaves face
#   the street and the back yard. Wide shed dormers (white siding) sit on both slopes. A two-storey front porch fills
#   the NW 3/4 of the street front (open entry porch below, dark wood-panelled upper porch, shed roof), a tall
#   chimney rises on the SE wall near the front, a smaller one on the NW wall behind the ridge, and a two-storey open
#   rear porch carries a roof deck (railing) off the rear dormer.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "forbes_5218", "FORBES_5218", "FORBES_5218_MASSING"

OX, OY, TH = 672.438, -317.176, -60.9
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 20.45


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 20.45) ----------------
# Side walls (wall-face returns h 1..6.4, per 2 m strip): NW u 0.18 / 0.24 / 0.23 / 0.27 / 0.26 / 0.23 / 0.29 (median
#   0.24, p25 0.18) -> 0.20; SE u 7.42 / 7.45 / 7.46 / 7.43 / 7.42 / 7.43 (p50 7.43) -> 7.45.
# Rear wall: the NW-wall returns start at v 1.38 and a cluster of rear-wall returns sits at v 1.37-1.61 (u 0..1,
#   h 2.8-4.9) -> v 1.35. Front wall: the NW-wall returns of the house run to v 14.25 (further N they are the porch),
#   two front-face returns at v 14.17 / 14.32 -> v 14.30. 7.25 x 12.95 m = 94 m2 (OSM 96 m2).
WALL_NW, WALL_SE, WALL_R, WALL_F = 0.20, 7.45, 1.35, 14.30

# Main roof (prof2.py robust lstsq over the strips u -0.4..0.9 and 6.6..8.0, i.e. clear of the dormers):
#   rear slope   h = 6.305 + 0.642 v     (295 returns, median |res| 0.035; 32.7 deg)
#   front slope  h = 16.176 - 0.6326 v   (280, 0.036; 32.3 deg)
#   -> ridge v 7.744, h 11.277 (the ridge-band returns read 11.05-11.2: the ridge cap is rounded by the 0.3 m lidar
#   footprint; kept as the plane intersection).
# Eaves / rakes (roof-return extents): rear eave v 0.65-0.94 at the gable strips -> 0.70; front eave v 14.59-14.90 ->
#   14.85; rakes u -0.29..-0.52 (min u per v strip) -> -0.40 and 7.91..8.09 -> 8.05. So ~0.55-0.6 m overhangs all
#   round (Google 3D: deep boxed eaves, white fascia / soffits).
EAVE_R, EAVE_F, RAKE_NW, RAKE_SE = 0.70, 14.85, -0.40, 8.05
ROOF_T = 0.25            # roof shell thickness (vertical)


def rear_h(v):
    return 6.305 + 0.642 * v


def front_h(v):
    return 16.176 - 0.6326 * v


RIDGE_V = (16.176 - 6.305) / (0.642 + 0.6326)
RIDGE_H = rear_h(RIDGE_V)

# Shed dormers (prof2.py; edges where the returns rise > 0.5 m above the gable-strip slope per 0.5 m strip):
#   rear  h = 9.091 + 0.198 v   (336 returns, 0.020; 11.2 deg), u 1.31-1.53 .. 6.06-6.54 -> u 1.35..6.25; it dies
#         into the rear slope at v 6.27 / h 10.33; roof edge = min v of its returns 0.79 -> 0.80; face: main-roof
#         returns (h 6.85-7.4) run in under the dormer roof to v 1.5-1.7 -> face v 1.65 (0.85 m overhang).
#   front h = 12.799 - 0.2605 v (343, 0.023; 14.6 deg), u 1.27-1.75 .. 5.83-6.25 -> u 1.35..6.20; meets the front slope
#         at v 9.075 / h 10.435; roof edge = max v of its returns 14.11-14.24 -> 14.20; main-slope returns under it
#         (h 7.0-8.2, on the plane) run back to v 13.0 -> face v 13.05 (1.15 m overhang; Street View: the dormer sits
#         behind the main fascia with a deep boxed eave).
DR_U0, DR_U1, DR_FACE, DR_EDGE = 1.35, 6.25, 1.65, 0.80
DF_U0, DF_U1, DF_FACE, DF_EDGE = 1.35, 6.20, 13.05, 14.20
DORMER_T = 0.20


def dr_h(v):
    return 9.091 + 0.198 * v


def df_h(v):
    return 12.799 - 0.2605 * v


DR_JV = (9.091 - 6.305) / (0.642 - 0.198)
DF_JV = (16.176 - 12.799) / (0.6326 - 0.2605)

# Chimneys (raw returns > 0.4 m above the slope):
#   SE  20 returns u 6.99..7.60, v 11.32..12.60, h 11.03-11.27 (p50 11.12) on the SE wall near the front (Street View:
#       the tall stack at the left of the street front). Kept inside the wall line (u 6.85..7.44) so it does not hang
#       below the rake soffit; grown ~0.1 m along v (lidar footprints under-read small stacks).
#   NW   8 returns u 0.04..0.56, v 5.49..6.09, h 10.57-11.38 on the NW wall behind the ridge (Google 3D).
CHIMNEYS = [
    ("M_Chimney_SE", 6.85, 7.44, 11.20, 12.70, 11.20, front_h),
    ("M_Chimney_NW", 0.21, 0.80, 5.35, 6.20, 11.30, rear_h),
]

# Front porch, two storeys (Street View Nov 2024: open entry porch at the top of the front steps, an upper porch with a
#   dark wood-panelled parapet, a shed roof under the main fascia). Lidar (u 0.33..5.55, v 14.33..16.74):
#   roof   h = 12.105 + 0.021 u - 0.399 v (52 returns, 0.035): 6.4 at the wall -> 5.5 at the front edge v 16.70.
#   floor  of the upper porch h = 3.572 + 0.026 u + 0.009 v (120 returns, 0.033), p50 3.78 (seen under the roof).
#   Massing: the roof as a 0.25 m slab and the upper-porch floor as a 0.30 m slab; posts, parapet, entry steps and
#   the lower porch are the facade pass's.
PORCH_U0, PORCH_U1, PORCH_F = WALL_NW, 5.55, 16.70
PORCH_FLOOR = 3.78


def porch_h(u, v):
    return 12.105 + 0.021 * u - 0.399 * v


# Rear porch, two storeys, open (Google 3D: under the rear dormer; lidar u 1.85..6.19, v -1.22..0.36):
#   roof deck h 6.671 + 0.006 u - 0.011 v (58 returns, 0.042) ~ 6.71, rear edge v -1.00..-1.22 -> -1.05, u 1.90..6.20;
#   railing returns h 7.5-7.7 round its edge (facade pass); the upper-porch floor shows under it at h 3.86 (24 returns,
#   u 1.9..3.6, v -1.0..0). An outside stair runs down to the yard at u 1.8..2.9, v -2.45..-1.1 (landing h 3.3,
#   facade pass).
RP_U0, RP_U1, RP_V0 = 1.90, 6.20, -1.05
RP_DECK, RP_FLOOR = 6.71, 3.86

# Not modelled: the OSM garage way/544173882 (G u -2.0..4.0, v -20.7..-15.3): DSM - DEM is 0.0-0.3 m over it, i.e.
#   no roof in the 2024 lidar (Google 3D shows a parking pad there); the street tree before the porch; rear trees.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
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


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls and porches (the lot falls ~2.2 m from the
# back yard to the front; the front porch sits on a high stone base).
OUTLINE = [(WALL_NW, WALL_R), (RP_U0, WALL_R), (RP_U0, RP_V0), (RP_U1, RP_V0), (RP_U1, WALL_R), (WALL_SE, WALL_R),
           (WALL_SE, WALL_F), (PORCH_U1, WALL_F), (PORCH_U1, PORCH_F), (PORCH_U0, PORCH_F)]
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
    "MAT_BrickRed": ((0.36, 0.14, 0.10, 1), 0.9, 0.0),          # walls, chimneys: dark red-brown brick (SV Nov 2024)
    "MAT_RoofShingleBrown": ((0.36, 0.23, 0.18, 1), 0.85, 0.0),  # main + dormer slopes: brown asphalt shingle (Google 3D)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),         # fascias, soffits, rake boards, porch-roof edges
    "MAT_SidingWhite": ((0.80, 0.80, 0.77, 1), 0.8, 0.0),       # dormer faces and cheeks: white siding (SV, Google 3D)
    "MAT_RoofMembraneDark": ((0.17, 0.17, 0.18, 1), 0.85, 0.0),  # porch roofs, rear roof deck, porch floors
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


def prism_u(name, u0, u1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism along u: the same section prof [(v, h), ...] at u0 and u1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u0, v), Z(h))) for v, h in prof]
    b = [bm.verts.new((*G(u1, v), Z(h))) for v, h in prof]
    bm.faces.new(a).material_index = cap_mat
    bm.faces.new(b[::-1]).material_index = cap_mat
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([a[i], a[j], b[j], b[i]]).material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def slab(name, u0, u1, v0, v1, top, t, mats, top_mat=1):
    """Closed slab under the plane top(u, v), thickness t (vertical)."""
    bm = bmesh.new()
    cs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    lo = [bm.verts.new((*G(u, v), Z(top(u, v) - t))) for u, v in cs]
    hi = [bm.verts.new((*G(u, v), Z(top(u, v)))) for u, v in cs]
    bm.faces.new(lo[::-1]).material_index = 0
    bm.faces.new(hi).material_index = top_mat
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]]).material_index = 0
    return finish(name, bm, mats)


def box(name, u0, u1, v0, v1, h0, h1, mats):
    return slab(name, u0, u1, v0, v1, lambda u, v: h1, h1 - h0, mats, top_mat=0)


# ---- main block: brick walls + the two gable triangles, its top 0.12 m inside the roof shell (no coplanar faces) ----
SINK = 0.12
main_sec = [(WALL_R, hb), (WALL_F, hb), (WALL_F, front_h(WALL_F) - SINK), (RIDGE_V, RIDGE_H - SINK),
            (WALL_R, rear_h(WALL_R) - SINK)]
prism_u("M_Main", WALL_NW, WALL_SE, main_sec, ["MAT_BrickRed"])

# ---- roof shell: both slopes with the eave and rake overhangs ----
# section edges: 0 rear slope, 1 front slope, 2 front fascia, 3 front soffit, 4 rear soffit, 5 rear fascia
roof_sec = [(EAVE_R, rear_h(EAVE_R)), (RIDGE_V, RIDGE_H), (EAVE_F, front_h(EAVE_F)),
            (EAVE_F, front_h(EAVE_F) - ROOF_T), (RIDGE_V, RIDGE_H - ROOF_T), (EAVE_R, rear_h(EAVE_R) - ROOF_T)]
prism_u("M_Roof", RAKE_NW, RAKE_SE, roof_sec, ["MAT_TrimWhite", "MAT_RoofShingleBrown"], cap_mat=0,
        mat_of_edge=lambda i: 1 if i in (0, 1) else 0)


# ---- shed dormers: face, roof with its overhang, and a bottom chord buried below the main slope ----
def dormer(name, u0, u1, face, edge, jv, dh, mh):
    sec = [(face, mh(face) - 0.15), (face, dh(face) - DORMER_T), (edge, dh(edge) - DORMER_T), (edge, dh(edge)),
           (jv, dh(jv))]
    # edges: 0 face, 1 soffit, 2 fascia, 3 roof, 4 bottom chord (hidden in the main roof)
    return prism_u(name, u0, u1, sec, ["MAT_SidingWhite", "MAT_RoofShingleBrown", "MAT_TrimWhite"], cap_mat=0,
                   mat_of_edge=lambda i: {0: 0, 1: 2, 2: 2, 3: 1}.get(i, 0))


dormer("M_DormerRear", DR_U0, DR_U1, DR_FACE, DR_EDGE, DR_JV, dr_h, rear_h)
dormer("M_DormerFront", DF_U0, DF_U1, DF_FACE, DF_EDGE, DF_JV, df_h, front_h)

# ---- chimneys (bottoms 0.5 m under the lowest roof point of their footprint, inside M_Main) ----
for nm, u0, u1, v0, v1, top, slope in CHIMNEYS:
    bot = min(slope(v0), slope(v1)) - 0.5
    box(nm, u0, u1, v0, v1, bot, top, ["MAT_BrickRed"])

# ---- front porch: shed roof slab + upper-porch floor slab ----
slab("M_PorchRoof", PORCH_U0, PORCH_U1, WALL_F, PORCH_F, porch_h, 0.25, ["MAT_TrimWhite", "MAT_RoofMembraneDark"])
slab("M_PorchFloor", PORCH_U0, PORCH_U1, WALL_F, PORCH_F, lambda u, v: PORCH_FLOOR, 0.30,
     ["MAT_TrimWhite", "MAT_RoofMembraneDark"])

# ---- rear porch: roof deck + upper-porch floor (stop 0.02 m short of the rear wall plane) ----
slab("M_RearPorchDeck", RP_U0, RP_U1, RP_V0, WALL_R - 0.02, lambda u, v: RP_DECK, 0.30,
     ["MAT_TrimWhite", "MAT_RoofMembraneDark"])
slab("M_RearPorchFloor", RP_U0, RP_U1, RP_V0, WALL_R - 0.02, lambda u, v: RP_FLOOR, 0.30,
     ["MAT_TrimWhite", "MAT_RoofMembraneDark"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_GROUND_MAX", round(Z_GROUND_MAX, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("ridge v %.3f h %.3f | rear dormer joins v %.2f h %.2f | front dormer joins v %.2f h %.2f"
      % (RIDGE_V, RIDGE_H, DR_JV, dr_h(DR_JV), DF_JV, df_h(DF_JV)))
for nm, (u, v) in [("NW-rear", (WALL_NW, WALL_R)), ("SE-rear", (WALL_SE, WALL_R)), ("SE-front", (WALL_SE, WALL_F)),
                   ("NW-front", (WALL_NW, WALL_F)), ("ridge-NW", (RAKE_NW, RIDGE_V)), ("ridge-SE", (RAKE_SE, RIDGE_V))]:
    x, y = G(u, v)
    print("corner %-9s (%.2f, %.2f)" % (nm, x, y))

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
