# Fifth and Clyde Residence Hall (4735 Fifth Ave / OSM way/1007453778) massing for CMU Sim.
# Re-runnable; rebuilds FIFTH_CLYDE > FIFTH_CLYDE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_clyde.blend \
#       --python blender/reference/fifth_clyde/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/fifth_clyde/ref.json with
# src/fit.py (roof outline edges, roof grids), src/walls.py (wall-face returns) and src/section.py; see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.55 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs east (along Fifth Ave), v north (toward the N bar).
#       Every OSM edge is axis-aligned in G to < 0.05 m.
# Building: LTL Architects (design) with Perfido Weiskopf Wagstaff + Goettel (AoR), opened Aug 2021, 6 storeys,
# ~264 beds, brick / metal panel / cement panel enclosure. A C-shaped plan open to the WEST:
#   S bar along Fifth Ave (green roof), E wing along Clyde St (mechanical penthouse on top), N bar (screened
#   rooftop mechanical yard), a one-storey wing against the S bar's courtyard face, courtyard plaza to the west.
# The roof is flat with a ~0.45 m parapet all round (top 25.10); roof membrane 24.6-24.8, green-roof tray 24.86.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "fifth_clyde", "FIFTH_CLYDE", "FIFTH_CLYDE_MASSING"

TH = 5.55
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Outer roof edges (fit.py edge, roof points z 20-30, per-1 m slice extremes, p50 [p10..p90]):
#   S face v 261.80 [261.71..261.90]  (OSM says 263.45: the OSM S edges sit 1.6 m north of the lidar roof)
#   N face v 314.70 [314.54..314.78]  (wall-face returns peak at 314.2-314.4, z 4.5-22: the brick plane is ~0.3 m
#                                      inside the roof edge / corbelled frames; the massing takes the roof edge)
#   E face u 21.40  [21.27..21.52]    (Clyde St)
#   S bar W end u -19.23 [-19.29..-19.10]
# Courtyard faces: S bar N face v 276.30 [276.18..276.43]; N bar S face v 300.22 [300.09..300.39].
#   E wing W face is stepped: u 3.31 [3.25..3.43] for v 276.3-290.2, then u 6.97 [6.90..7.08] for v 290.2-300.22
#   (the step's S face v 290.15; DSM and raw points are empty at u 3.5-6.5 there: a recessed courtyard corner;
#   OSM has the same notch at u 3.42 / 7.15, v 291.2).
# N bar W end is stepped (roof vmin per 0.5 m u-strip): u -17.80 for v 307.6-314.7, u -16.32 for v 305.9-307.6,
#   u -14.22 for v 300.22-305.9 (OSM has the same steps 1.6 m further north).
S_U0, S_U1, S_V0, S_V1 = -19.23, 21.40, 261.80, 276.30
E_U0, E_V1 = 3.35, 300.22
E_U1, E_STEP = 6.97, 290.20
N_V1 = 314.70
N_RING = [(-14.22, E_V1), (S_U1, E_V1), (S_U1, N_V1), (-17.80, N_V1), (-17.80, 307.60), (-16.32, 307.60),
          (-16.32, 305.90), (-14.22, 305.90)]
# whole C outline (CCW) for the parapet
C_RING = [(S_U0, S_V0), (S_U1, S_V0), (S_U1, N_V1), (-17.80, N_V1), (-17.80, 307.60), (-16.32, 307.60),
          (-16.32, 305.90), (-14.22, 305.90), (-14.22, E_V1), (E_U1, E_V1), (E_U1, E_STEP), (E_U0, E_STEP),
          (E_U0, S_V1), (S_U0, S_V1)]
E_RING = [(E_U0, S_V1), (S_U1, S_V1), (S_U1, E_V1), (E_U1, E_V1), (E_U1, E_STEP), (E_U0, E_STEP)]

# Roof levels (roof points z 23-25.6, p50): S bar membrane ends 24.60 (u < -14.5 and u > 17), green-roof tray
#   24.86 (u -14.5..17.0, v 262.4..275.6, the sedum in the imagery); E wing 24.71; N bar 24.75 (W part 24.79).
#   Parapet ring p50: S 25.12, N 25.06, E 25.10, S bar courtyard side 25.08; ring width 0.4-0.6 m.
Z_ROOF_S, Z_ROOF_E, Z_ROOF_N = 24.62, 24.71, 24.75
GREEN = (-14.5, 17.0, 262.4, 275.6, 24.86)
Z_PARAPET, PARAPET_W = 25.10, 0.45

# One-storey wing in the courtyard against the S bar (roof points z 6.8-10 per 0.5 m v-strip): roof p50 8.32
#   (p95 8.50); W edge -19.3 at v 276-278 then a chamfer to (-14.6, 283.0); N edge v 283.0 (282.6-283.0);
#   NE edge slants from (-0.9, 278.3) to (-3.6, 283.0) (OSM has the same slant); a 2 m strip v 276.3-278.3 runs
#   on to the E wing (u 3.4-3.9). Its S side tucks 0.3 m into the S bar.
LOW_RING = [(S_U0, 276.00), (E_U0 + 0.3, 276.00), (E_U0 + 0.3, 278.30), (-0.85, 278.30), (-3.60, 283.00),
            (-14.60, 283.00), (S_U0, 278.30)]
Z_LOW = 8.35

# Rooftop (fit.py, z > 27.3 points):
#   E-wing penthouse: u 9.11 [9.02..9.20] .. 17.66 [17.52..17.74], v 278.74 .. 303.8 (runs into the screen S wall),
#     flat top p50 28.37 (edge 28.45-28.5): mechanical penthouse along Clyde St.
#   N-bar screen enclosure (open-top louvred screen, interior roof visible): S wall v 303.28..303.77,
#     N wall v 310.91..311.46, W wall u -1.48..-0.95, E wall u 16.75..17.33; tops p50 28.28.
#   AHU inside the screen: u 4.50..15.26, v 307.18..309.60, top 27.9 (p50 27.87).
#   E-wing roof unit E of the penthouse: u 17.8..18.9, v 284.66..287.48, top 26.2.
#   S-bar roof: stack u 1.88..2.93, v 270.34..271.90, z max 27.36; vent u 6.93..7.85, v 269.52..270.91, z 26.65.
PH = (9.08, 17.70, 278.74, 303.77, 28.37)
SCREEN_TOP = 28.28
SCREENS = [("M_ScreenS", -1.48, PH[0] + 0.05, 303.28, 303.77),
           ("M_ScreenW", -1.48, -0.95, 303.28, 311.46),
           ("M_ScreenN", -1.48, 17.33, 310.91, 311.46),
           ("M_ScreenE", 16.80, 17.33, PH[3] - 0.05, 311.46)]
AHU = (4.50, 15.26, 307.18, 309.60, 27.90)
UNIT_E = (17.80, 18.90, 284.66, 287.48, 26.20)
STACK_S = (1.88, 2.93, 270.34, 271.90, 27.30)
VENT_S = (6.93, 7.85, 269.52, 270.91, 26.60)

# Not modelled (NOTES.md): low returns west of the courtyard (z 5.5-9, u -26..-15, v 285-302) = plaza trees and
#   planting; tree crowns north and east (Clyde St street trees); a 1 m object at u 15.8-16.1 v 270.6-271.0
#   (z 25.8) on the S bar roof; the green roof's small vents.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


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
    "MAT_BrickLightGrey": ((0.63, 0.63, 0.62, 1), 0.85, 0.0),  # walls: grey blend brick (Street View; facade pass
                                                                 # refines: metal + cement panel bays, coloured jambs)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),     # white TPO membrane (imagery), shared name
    "MAT_GreenRoof": ((0.24, 0.34, 0.15, 1), 0.95, 0.0),       # sedum tray on the S bar (shared name)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),       # penthouse, screens, units, parapet coping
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


def add_mesh(name, verts, faces, mats, face_mats=None):
    """verts in world xyz; faces = vertex index loops; face_mats = material slot per face (default 0)."""
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for k, f in enumerate(faces):
        face = bm.faces.new([bv[i] for i in f])
        face.material_index = face_mats[k] if face_mats else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [p[2] for p in verts]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def prism(name, ring_uv, z0, z1, wall, roof):
    """closed vertical prism over a (possibly concave) CCW ring in grid G; slot 0 = walls + bottom, 1 = top."""
    n = len(ring_uv)
    verts = [(*G(u, v), z0) for u, v in ring_uv] + [(*G(u, v), z1) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [0, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, roof], fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_MetalPanel", roof="MAT_MetalPanel"):
    return prism(name, rect(u0, u1, v0, v1), z0, z1, wall, roof)


def inset(ring, d):
    """offset a CCW orthogonal ring inward by d (edge lines shifted left of travel, re-intersected)."""
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L          # left normal = inward for CCW
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


def ring_wall(name, outer, d, z0, z1, mat):
    """closed parapet ring: outer ring, inward offset by d, from z0 to z1."""
    inner = inset(outer, d)
    n = len(outer)
    V = ([(*G(u, v), z0) for u, v in outer] + [(*G(u, v), z1) for u, v in outer] +
         [(*G(u, v), z0) for u, v in inner] + [(*G(u, v), z1) for u, v in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])      # outer face
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])      # inner face
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])      # top
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])      # bottom
    return add_mesh(name, V, F, [mat])


# ---- facade pass revision (Street View Sep 2022 / Sep 2026, see NOTES.md "Facades") ----
# The lidar roof outline is a metal-panel ROOF CAP (fascia 23.60-25.10) that overhangs set-back walls:
#   S face 0.4 m, N face 0.4 m (wall returns 314.2-314.4), E face 0.4 m (returns at u 21.0-21.4);
#   S bar W end 2.8 m (Street View: SW obliques put the brick/metal W face at u -16.0..-17.0; the lidar sees a
#     one-storey roof at z 8.5-9.1 under the cap at u -19.0);
#   S bar SE corner 2.8 m (Clyde St views: the S bar's E end sits back under a deep soffit, the E wing is flush;
#     lidar sees z 8.4-8.7 under the cap at u 20-20.5);
#   S bar courtyard side 3.3 m (lidar sees the one-storey roof at z 8.3-8.7 under the cap from v 273.0 to 276.3).
# BRICK planes (outer face of the facade skin; facades.py) per storey band; the massing walls sit SKIN inside them
# so the facade skin is proud of the massing.
SKIN = 0.20
Z_CAP0 = 23.60                       # cap underside (soffit); fascia 23.60 -> parapet top 25.10
Z_BASE = 8.40                        # top of the ground storey (low wing / lobby roof 8.3-8.5 in the lidar)
W_UP = -16.40                        # S bar W face (upper storeys)
V_SN = 273.00                        # S bar courtyard face (upper storeys)
U_SE = 18.60                         # S bar E end face (upper storeys + ground storey)
V_S, U_E, V_N = S_V0 + 0.40, S_U1 - 0.40, N_V1 - 0.40       # 262.20, 21.00, 314.30
U_N0 = [-17.80 + 0.40, -16.32 + 0.40, -14.22 + 0.40]         # N bar W-end steps
V_NS = E_V1 + 0.40                   # 300.62 N bar courtyard face
U_EW1, U_EW0, V_STEP = E_U1 + 0.40, E_U0 + 0.40, E_STEP - 0.40   # 7.37, 3.75, 289.80
# Clyde St entrance slot (review defect 1): between the S bar and the E wing the upper wall is the S bar's E-end plane
#   (u 18.60) carried north to v 284.5 as a recessed full-height metal-panel slot (lidar: flat z 8.3-8.9 and nothing
#   higher at u 20.0-21.5, v 270-284); the E wing's brick face starts at v 284.5. On the ground storey the storefront
#   is recessed to u 17.60 over v 270.5-284.5 under a canopy slab (top 8.40, facades.py).
V_SLOT = 284.50
U_ENT, V_ENT0 = 17.60, 270.50
N_TAIL = [(U_E, V_SLOT), (U_E, V_N), (U_N0[0], V_N), (U_N0[0], 308.00), (U_N0[1], 308.00), (U_N0[1], 306.30),
          (U_N0[2], 306.30), (U_N0[2], V_NS), (U_EW1, V_NS), (U_EW1, V_STEP), (U_EW0, V_STEP)]
U_RING = [(W_UP, V_S), (U_SE, V_S), (U_SE, V_SLOT)] + N_TAIL + [(U_EW0, V_SN), (W_UP, V_SN)]
# ground storey: the SW lobby is glazed 1.0 m behind the brick plane under a fascia (u -18.9..-6.0) and runs W under
# the cap to u -18.9; the one-storey courtyard wing (LOW_RING) joins it
U_LOB0, U_LOB1, V_LOB = -18.90, -6.00, V_S + 1.00
L_RING = [(U_LOB0, V_LOB), (U_LOB1, V_LOB), (U_LOB1, V_S), (U_SE, V_S), (U_SE, V_ENT0), (U_ENT, V_ENT0),
          (U_ENT, V_SLOT)] + N_TAIL + \
         [(U_EW0, 278.30), (-0.85, 278.30), (-3.60, 283.00), (-14.60, 283.00), (U_LOB0, 278.30)]


def prism3(name, ring_uv, z0, z1, wall, top, bottom):
    n = len(ring_uv)
    verts = [(*G(u, v), z0) for u, v in ring_uv] + [(*G(u, v), z1) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom], fm)


z_ground = ground_min([G(u, v) for u, v in C_RING]) - 1.0
prism3("M_Base", inset(L_RING, SKIN), z_ground, Z_BASE, "MAT_BrickLightGrey", "MAT_RoofMembrane", "MAT_BrickLightGrey")
prism3("M_Upper", inset(U_RING, SKIN), Z_BASE, Z_CAP0, "MAT_BrickLightGrey", "MAT_BrickLightGrey", "MAT_MetalPanel")
# the cap: three prisms over the lidar roof outline (soffit underneath, membrane on top)
prism3("M_CapSouth", rect(S_U0, S_U1, S_V0, S_V1), Z_CAP0, Z_ROOF_S, "MAT_MetalPanel", "MAT_RoofMembrane",
       "MAT_MetalPanel")
prism3("M_CapEast", E_RING, Z_CAP0, Z_ROOF_E, "MAT_MetalPanel", "MAT_RoofMembrane", "MAT_MetalPanel")
prism3("M_CapNorth", N_RING, Z_CAP0, Z_ROOF_N, "MAT_MetalPanel", "MAT_RoofMembrane", "MAT_MetalPanel")
gu0, gu1, gv0, gv1, gz = GREEN
box("M_GreenRoof", gu0, gu1, gv0, gv1, Z_ROOF_S - 0.05, gz, "MAT_GreenRoof", "MAT_GreenRoof")
ring_wall("M_Parapet", C_RING, PARAPET_W, min(Z_ROOF_S, Z_ROOF_E, Z_ROOF_N) - 0.10, Z_PARAPET, "MAT_MetalPanel")
z_low_ground = z_ground

# ---- rooftop: penthouse, screen walls, units ----
pu0, pu1, pv0, pv1, pz = PH
box("M_Penthouse", pu0, pu1, pv0, pv1, Z_ROOF_E - 0.1, pz, "MAT_MetalPanel", "MAT_RoofMembrane")
for nm, u0, u1, v0, v1 in SCREENS:
    box(nm, u0, u1, v0, v1, Z_ROOF_N - 0.1, SCREEN_TOP)
for nm, (u0, u1, v0, v1, zt), zb in (("M_AHU", AHU, Z_ROOF_N), ("M_RoofUnitE", UNIT_E, Z_ROOF_E),
                                     ("M_StackS", STACK_S, GREEN[4]), ("M_VentS", VENT_S, GREEN[4])):
    box(nm, u0, u1, v0, v1, zb - 0.1, zt)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "Z_LOW_GROUND", round(z_low_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
