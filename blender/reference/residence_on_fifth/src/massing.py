# Residence on Fifth (4700 Fifth Ave / OSM way/739910512) massing for CMU Sim.
# Re-runnable; rebuilds RESIDENCE_ON_FIFTH > RESIDENCE_ON_FIFTH_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/residence_on_fifth.blend \
#       --python blender/reference/residence_on_fifth/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/residence_on_fifth/ref.json with
# src/ana.py (edge extremes per slice, z percentiles in a box, coded height grids); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.5 deg (CCW) from world (the Fifth Ave grid; edge spread is smallest at 5.5):
#       u = x cos + y sin, v = -x sin + y cos;  x = u cos - v sin, y = u sin + v cos.
#       u runs east along Fifth Ave, v north (Fifth Ave side = high v).
# Building: former senior housing (a 1960s-70s brick slab block), bought by CMU May 2010 and converted to student
#   apartments (31 apts 2010, +20 in phase II 2011); first-year housing, 126 residents. Five brick storeys over a
#   light concrete base storey; full-height light concrete pilasters; flat entrance canopy on Fifth Ave.
#   OSM: building=apartments, building:levels=6. No other OSM building / building:part way touches the footprint
#   (data/raw/osm.json: only streets, footways and the surface lot), so the manifest hides nothing else.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "residence_on_fifth", "RESIDENCE_ON_FIFTH", "RESIDENCE_ON_FIFTH_MASSING"

TH = 5.5
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof outline (edge extremes per 1 m slice, roof points z 18-27, p50 [p10..p90]):
#   N face (Fifth Ave)   v 229.46 [229.35..229.65]   (OSM ~230.1: the OSM N edge sits ~0.6 m north of the lidar)
#   S face               v 203.02 [202.87..203.14]
#   E face               u -66.91 [-67.01..-66.79]
#   W face (oblique, 12.85 deg off the grid, parallel to the OSM edge): least squares on 0.5 m slice extremes
#                        u = -0.2281 v - 57.403 (resid p10/p90 -0.15/+0.17) -> u -103.71 at v 203.02, -109.75 at 229.46
N_V, S_V, E_U = 229.46, 203.02, -66.91
W_A, W_B = -0.2281, -57.403


def w_u(v):
    return W_A * v + W_B


MAIN_RING = [(w_u(S_V), S_V), (E_U, S_V), (E_U, N_V), (w_u(N_V), N_V)]  # CCW

# Roof (z 20-30, interior boxes): membrane p50 23.43-23.47 (W 23.44, mid 23.43, E 23.44, N 23.47), rising to
#   23.53 in the outer 1 m. Edge curb / parapet: z climbs 23.55 -> 23.82 over the outer 0.5 m on S, E, N
#   (S edge p50 23.82, E 23.78, N 23.73): a low parapet ~0.4 m wide, top 23.80.
Z_ROOF = 23.46
Z_PARAPET, PARAPET_W = 23.80, 0.40

# Penthouse (brick, imagery: red brick box on the roof centre-east), z > 26:
#   high L-block top p50 27.05 (p95 27.16-27.32): u -90.09 [-90.93..-89.99] .. -76.66, v 213.05 [212.75..213.15]
#   .. 219.45 [219.40..219.49]; NE quarter cut out: inner step at u -81.51 [-81.65..-81.42] and v 216.11.
#   NE quarter pad / low enclosure u -81.45 .. -76.69, v 216.05 .. 219.38 [219.20..219.43], top p50 24.29 (p5-p95 24.27-24.32).
#   Vent stacks to z 29.9 (13 points) are left to the facade pass.
PH_RING = [(-90.09, 213.05), (-76.66, 213.05), (-76.66, 216.11), (-81.51, 216.11), (-81.51, 219.45),
           (-90.09, 219.45)]
PH_TOP = 27.05
# (name, u0, u1, v0, v1, top, material)
BOXES = [
    # low NE enclosure next to the penthouse (flat top 24.29)
    ("M_PenthousePad", -81.51, -76.69, 216.11, 219.38, 24.29, "MAT_BrickRed"),
    # air handler with 8 fans (imagery), S of the penthouse: u -83.84..-81.59, v 208.14..211.76, top p50 25.88
    ("M_AirHandler", -83.84, -81.59, 208.14, 211.76, 25.88, "MAT_MetalPanel"),
    # small unit W of the air handler: u -88.6..-87.1, v 209.9..211.2, top p50 25.15
    ("M_UnitS", -88.60, -87.10, 209.90, 211.20, 25.15, "MAT_MetalPanel"),
    # units against the penthouse W wall: u -91.8..-90.09, v 218.45..219.10 top 25.9; u -92.4..-91.4,
    #   v 215.0..217.3 top ~24.85
    ("M_UnitW1", -91.80, -90.09, 218.45, 219.15, 25.90, "MAT_MetalPanel"),
    ("M_UnitW2", -92.40, -91.40, 215.00, 217.30, 24.85, "MAT_MetalPanel"),
]

# Entrance canopy on Fifth Ave (Street View: flat cream canopy with a dark fascia on two light square posts at the
#   outer corners): lidar slab u -88.03 [-88.13..-87.84] .. -84.43 [-84.53..-84.24], out to v 234.12
#   [234.00..234.21], top p50 9.28 (p95 9.34), underside ~8.9 (p5 8.92); Fifth Ave sidewalk 5.1 -> 3.8 m clear.
CANOPY = (-88.03, -84.43, N_V, 234.12, 8.90, 9.30)
POST = 0.35  # square post side (Street View; the facade pass details them)

# Not modelled (NOTES.md): Fifth Ave street trees (z 13-19, v > 230), trees W (S Neville side, u < -105) and S of
#   the building, trees at u -75, v 195-198 (crowns to z 17).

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),        # red brick, all elevations + penthouse (shared name)
    "MAT_Concrete": ((0.70, 0.69, 0.66, 1), 0.85, 0.0),       # base storey, pilasters, canopy (shared name)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.85, 0.0),   # light grey-white flat roofs (imagery, shared name)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),      # rooftop units (shared name)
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


def prism(name, ring_uv, z0, z1, wall, top, bottom=None):
    """closed vertical prism over a (possibly concave) CCW ring in grid G; slots: 0 walls, 1 top, 2 bottom."""
    n = len(ring_uv)
    verts = [(*G(u, v), z0) for u, v in ring_uv] + [(*G(u, v), z1) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_MetalPanel", roof=None):
    return prism(name, rect(u0, u1, v0, v1), z0, z1, wall, roof or wall)


def inset(ring, d):
    """offset a CCW ring inward by d (edge lines shifted left of travel, re-intersected)."""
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


# ---- main block ----
z_ground = ground_min([G(u, v) for u, v in MAIN_RING]) - 1.0
prism("M_Main", MAIN_RING, z_ground, Z_ROOF, "MAT_BrickRed", "MAT_RoofMembrane")
ring_wall("M_Parapet", MAIN_RING, PARAPET_W, Z_ROOF - 0.10, Z_PARAPET, "MAT_BrickRed")

# ---- rooftop ----
prism("M_Penthouse", PH_RING, Z_ROOF - 0.10, PH_TOP, "MAT_BrickRed", "MAT_RoofMembrane")
for nm, u0, u1, v0, v1, zt, mat in BOXES:
    box(nm, u0, u1, v0, v1, Z_ROOF - 0.10, zt, mat, "MAT_RoofMembrane" if mat == "MAT_BrickRed" else mat)

# ---- Fifth Ave entrance canopy + posts ----
cu0, cu1, cv0, cv1, cz0, cz1 = CANOPY
box("M_Canopy", cu0, cu1, cv0 - 0.05, cv1, cz0, cz1, "MAT_Concrete", "MAT_RoofMembrane")
z_walk = ground_min([G(u, v) for u, v in rect(cu0, cu1, cv0, cv1)], buf=0.5)
for k, uu in enumerate((cu0 + 0.15, cu1 - 0.15 - POST)):
    box(f"M_CanopyPost{k}", uu, uu + POST, cv1 - 0.15 - POST, cv1 - 0.15, z_walk - 0.5, cz0, "MAT_Concrete")

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "Z_WALK", round(z_walk, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
