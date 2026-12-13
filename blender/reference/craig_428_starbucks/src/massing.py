# Starbucks, 425-428 South Craig Street / 4601 Forbes Ave (OSM way/1306720931, building=yes, NOT CMU) massing for
# CMU Sim. Re-runnable; rebuilds CRAIG_428_STARBUCKS > CRAIG_428_STARBUCKS_MASSING, runs the lidar check and saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_428_starbucks.blend \
#       --python blender/reference/craig_428_starbucks/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_428_starbucks/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G and prints a height map; src/scan.py strip scans; NOTES.md
#  has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = the craig_407 / 411 / 413 / 417 grid: origin O = (-266.0, -8.75), rotated 5.0 deg.
#       u = dx cos + dy sin (+u = E, away from S Craig St), v = -dx sin + dy cos (+v = N, toward Union Grill).
#       S Craig St is the WEST face, Forbes Ave the SOUTH face (skewed ~2.8 deg in G, see s_face).
#   Heights h = Z - 5.44 (as craig_411 / 413 / 417); Z = 5.44 + h.
# Building: the south 11 m of the three-storey white-painted commercial block at the NE corner of S Craig St and
#   Forbes Ave (Street View: "4601 Forbes Ave" on the Forbes front, "425 S Craig St" on the Craig front). The block is
#   one building under one flat roof from Union Grill to Forbes; OSM splits it into craig_417 (way/172661493, Sushi
#   Fuku / 417 / 419) and this Starbucks part. Both heroes use the same split line (craig_417 SPLIT = v -32.30), front
#   line, cornice and parapet sections and rear line, so the two models meet without a gap or an overlap.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_428_starbucks", "CRAIG_428_STARBUCKS", "CRAIG_428_STARBUCKS_MASSING"

OX, OY, TH = -266.0, -8.75, 5.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 5.44


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 5.44) ----------------
# West (S Craig St) wall face: u 1.40, craig_417's FRONT. Our facade returns (h 4.5-7.5, sparse here: 1-15 per 1 m
#   strip) sit at u 1.45-1.89 (p5), so the same line holds; the top cornice returns reach u 0.57-0.93 (417: 0.37-0.77).
FRONT = 1.40
# Top cornice (as 417): soffit h 11.70, top h 12.38 (our S-face cornice returns p50 12.26-12.33), projecting 0.85 m.
CORN_P, CORN_BOT, CORN_TOP = 0.85, 11.70, 12.38
CORN_U = FRONT - CORN_P                                  # 0.55, the west cornice's outer face
# West parapet / attic above the cornice: returns u p5 1.58 .. p95 2.35, top p50 13.25 (417: u 1.40..2.30, top 13.24).
PARA_W_U1, PARA_W_TOP = 2.30, 13.24
# North: the split with craig_417 (its SPLIT, on the north face of the wide pier where the STARBUCKS COFFEE fascia
#   starts; the roof and parapets run through it with no step, so the lidar cannot place it). Our north face is 1 cm
#   south of it, hidden inside craig_417.
SPLIT = -32.30
NORTH = SPLIT - 0.01


# South (Forbes Ave) wall face. It is NOT square to S Craig St in G: the p5 of the facade returns (h 4.5-11.5) is
#   v -42.75 at u 2.5, -42.97 at u 6, -43.18 at u 10, -43.28 at u 13.5 (p10 0.02-0.06 m behind), a line of slope
#   -0.049 (2.8 deg). Face v = -42.65 - 0.049 u: v -42.72 at the SW corner, -43.44 at the SE corner. OSM's south edge
#   is 1.6-1.9 m further north (the same shift as OSM's north and west lines).
def s_face(u, d=0.0):
    """v of the south face moved d m inward (north)"""
    return -42.65 - 0.049 * u + d


# South cornice: the minimum v of returns h > 11.9 per 2 m strip is 0.84-0.91 m south of the face from u 1 to 15.5,
#   and it stops at u ~16 (Stern's face, no cornice, is at v -43.3 from u 16.5). Same section as the west cornice.
# South parapet: returns h > 12.8 from the face to 0.68 m inside (p95), top p50 13.26 / p90 13.34; it runs to u ~15.4,
#   where it meets the rear parapet.
PARA_S_D, PARA_S_TOP = 0.90, 13.26
# Rear (E) wall toward the Joseph Stern Building (way/172661098, roof h 11.7-11.9 here): the rear parapet returns sit
#   at u p5 14.95 .. p95 15.67 (tops p50 12.47, p90 12.54), then a no-return slot u 15.75..16.5 (a light slot or dark
#   flashing between the parapets), then Stern's roof from u 16.5-16.75. craig_417 puts its rear wall at u 16.05 over
#   the same slot (v -32.3..-25.6), so we use 16.05 too and the two rear walls line up at the split.
REAR = 16.05
PARA_E_U0, PARA_E_TOP = 15.15, 12.47       # 0.9 m thick like the front and south parapets (417 uses 15.45..16.05)


# Roof membrane. The roof is one surface with craig_417's: 417 fits h = 12.638 - 0.0194 u + 0.0152 v north of the
#   split, but south of it the roof RISES toward Forbes (h 11.95-12.16 at the split, 12.13-12.34 at v -42.5): the drain
#   line is near the split. A free plane over our 2,181 returns (u 3..14.5, v -42..-32.3, |res| < 0.12) gives
#   h = 11.617 - 0.0164 u - 0.0179 v (median |res| 0.020 m). We use a bilinear surface that equals 417's plane along
#   the split, so the two roofs meet with no step: h = 417(u, -32.3) + (v + 32.3)(C + D u), with C, D fitted by least
#   squares (median |res| 0.029 m, p95 0.092 m).
_C, _D = -0.02063, -0.00100


def roof(u, v):
    return 12.6383 - 0.01940 * u + 0.01524 * SPLIT + (v - SPLIT) * (_C + _D * u)


# Rooftop units: none. The residual map (h - roof > 0.25) inside the parapets has only parapet returns, and the
#   Google top-down shows a bare light membrane on this part (craig_417's units start north of the split).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


# CCW outline (u, v): SW (Craig / Forbes corner), SE (Stern), NE, NW (split)
POLY = [(FRONT, s_face(FRONT)), (REAR, s_face(REAR)), (REAR, NORTH), (FRONT, NORTH)]


def ring_ground(poly, off=1.0, sides=(0, 3)):
    """bare earth 1 m outside the street faces (side k runs poly[k] -> poly[k+1]; 0 = Forbes, 3 = Craig)"""
    out = []
    n = len(poly)
    for k in sides:
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / L, -(u1 - u0) / L
        for t in range(21):
            f = t / 20
            out.append(dem_at(*G(u0 + (u1 - u0) * f + nu * off, v0 + (v1 - v0) * f + nv * off)))
    return out


# Base: 0.3 m below the lowest bare-earth cell 1 m outside the Forbes and Craig faces (the rear is buried in Stern).
_g = ring_ground(POLY)
Z_GROUND_MIN = min(_g)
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

# Same material names and values as craig_417 (the runtime shares materials by name and colour).
MATS = {
    "MAT_PaintedMasonry": ((0.80, 0.79, 0.76, 1), 0.85, 0.0),   # white / cream painted brick (as craig_407 / 417)
    "MAT_RoofMembraneLight": ((0.62, 0.62, 0.60, 1), 0.9, 0.0),  # light grey membrane roof (Google top-down)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.6, 0.0),          # painted cornice (417's facade pass repaints to it)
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
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def prism(name, poly, h0, h1, mats, top_mat=0, side_mat=0):
    """Closed prism over a CCW (u, v) polygon; h0 / h1 are numbers or f(u, v) (bottom / top)."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), Z(h0(u, v) if callable(h0) else h0))) for u, v in poly]
    b = [bm.verts.new((*G(u, v), Z(h1(u, v) if callable(h1) else h1))) for u, v in poly]
    n = len(poly)
    f = bm.faces.new(a[::-1])
    f.material_index = side_mat
    f = bm.faces.new(b)
    f.material_index = top_mat
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = side_mat
    return finish(name, bm, mats)


def buried(u, v):
    return roof(u, v) - 0.15


# ---- main block: walls straight up to the roof surface ----
# The roof is bilinear, so the top is split into a 2 x 2 grid of quads to keep the triangulation within ~1 cm of it.
bm = bmesh.new()
_us = [FRONT, (FRONT + REAR) / 2, REAR]
_ts = [0.0, 0.5, 1.0]                       # 0 = south face, 1 = split


def _uv(i, j):
    u = _us[i]
    return (u, s_face(u) + (NORTH - s_face(u)) * _ts[j])


top = [[bm.verts.new((*G(*_uv(i, j)), Z(roof(*_uv(i, j))))) for j in range(3)] for i in range(3)]
bot = [[bm.verts.new((*G(*_uv(i, j)), Z(hb))) for j in range(3)] for i in range(3)]
for i in range(2):
    for j in range(2):
        f = bm.faces.new([top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]])
        f.material_index = 1
# outline ring (CCW from the SW corner): south edge, east edge, north edge, west edge
ring = [(i, 0) for i in range(3)] + [(2, j) for j in (1, 2)] + [(i, 2) for i in (1, 0)] + [(0, 1)]
for k in range(len(ring)):
    (i0, j0), (i1, j1) = ring[k], ring[(k + 1) % len(ring)]
    f = bm.faces.new([bot[i0][j0], bot[i1][j1], top[i1][j1], top[i0][j0]])
    f.material_index = 0
f = bm.faces.new([bot[i][j] for i, j in ring][::-1])
f.material_index = 0
finish("M_Main", bm, ["MAT_PaintedMasonry", "MAT_RoofMembraneLight"])

# ---- top cornices: west (outer face u 0.55, back 0.05 into the wall) and south (outer face 0.85 m south of the
#      skewed face, back 0.05 into the wall); the south one runs under the west one's end to make the corner ----
prism("M_Cornice_W", [(CORN_U, s_face(CORN_U)), (FRONT + 0.05, s_face(FRONT + 0.05)), (FRONT + 0.05, NORTH),
                      (CORN_U, NORTH)], CORN_BOT, CORN_TOP, ["MAT_TrimWhite"])
prism("M_Cornice_S", [(CORN_U, s_face(CORN_U, -CORN_P)), (REAR, s_face(REAR, -CORN_P)), (REAR, s_face(REAR, 0.05)),
                      (CORN_U, s_face(CORN_U, 0.05))], CORN_BOT, CORN_TOP, ["MAT_TrimWhite"])

# ---- parapets above the cornice: west (u 1.40..2.30), south (0.9 m deep along the skewed face), rear ----
prism("M_Parapet_W", [(FRONT, s_face(FRONT, PARA_S_D - 0.05)), (PARA_W_U1, s_face(PARA_W_U1, PARA_S_D - 0.05)),
                      (PARA_W_U1, NORTH), (FRONT, NORTH)], buried, PARA_W_TOP, ["MAT_PaintedMasonry"])
prism("M_Parapet_S", [(FRONT, s_face(FRONT)), (REAR, s_face(REAR)), (REAR, s_face(REAR, PARA_S_D)),
                      (FRONT, s_face(FRONT, PARA_S_D))], buried, PARA_S_TOP, ["MAT_PaintedMasonry"])
prism("M_Parapet_E", [(PARA_E_U0, s_face(PARA_E_U0, PARA_S_D - 0.05)), (REAR, s_face(REAR, PARA_S_D - 0.05)),
                      (REAR, NORTH), (PARA_E_U0, NORTH)], buried, PARA_E_TOP, ["MAT_PaintedMasonry"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("corners W:", [tuple(round(c, 2) for c in G(*p)) for p in POLY])
print("corners G:", [tuple(round(c, 2) for c in p) for p in POLY])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()
