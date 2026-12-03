# Hamerschlag House (5134 Margaret Morrison St / 5122 Skibo Dr, OSM way/27591466) massing for CMU Sim.
# Re-runnable; rebuilds HAMERSCHLAG_HOUSE > HAMERSCHLAG_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hamerschlag_house.blend \
#       --python blender/reference/hamerschlag_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/hamerschlag_house/ref.json with
# src/fit.py, src/edgefit.py, src/zgrid.py and src/demgrid.py (TH = 29.4); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +29.4 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs ACROSS the wings (ENE), v ALONG them (NNW; larger v = north,
#       toward McGill House). Same grid as Boss / McGill House; every edge is placed by its own fit, so the small
#       residual lean of the long edges (+0.2..0.3 m over 35 m at 29.4) is carried by the polygon vertices.
# Building (1960; Bohlin Cywinski Jackson commons 2024): two parallel flat-roofed residence wings (three floors, First /
# Second / Third, on an open storey of concrete columns), angled ends ("modernist, angular"), joined by a one-storey
# link with a chevron front; a deck at the first-floor level (the 2024 Margaret Morrison Street Neighborhood Commons
# roof / "Schroof" patio) wraps the north ends and the gap between the wings.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "hamerschlag_house", "HAMERSCHLAG_HOUSE", "HAMERSCHLAG_HOUSE_MASSING"

TH = 29.4
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def meet(p, d, q, e):
    """intersection of lines p + t d and q + s e (2D)."""
    den = d[0] * e[1] - d[1] * e[0]
    t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return (p[0] + t * d[0], p[1] + t * d[1])


# ---------------- measured lines (grid G) ----------------
# Roof: flat. Wing roofs p25/p50/p75 38.58/38.60/38.63 (W 8875 pts, E 6674 pts); a 0.1 m coping (edge p50 38.70 vs
# centre 38.59). Link roof p50 34.04 (1488 pts, p5-p95 33.98-34.12). Deck p50 29.62 (between the wings, 1100 pts).
Z_WING, Z_LINK, Z_DECK = 38.62, 34.04, 29.62

# Long edges (src/edgefit.py on roof returns z 38.2-39.3, 3rd-extreme per 1 m strip, robust line):
#   W wing W edge 265.22 (v -614) .. 265.07 (v -648)   |res| p50 0.04
#   W wing E edge 280.02 (v -612..-623)  /  279.82 (v -640..-648)
#   E wing W edge 290.92 (v -612..-623)  /  290.75 (v -640..-648)
#   E wing E edge 305.80 (v -612) .. 305.48 (v -642)   |res| p50 0.04 (trees hang over S of -642)
def lerp_v(a, b, v):
    """point on edge a->b at v"""
    t = (v - a[1]) / (b[1] - a[1])
    return (a[0] + t * (b[0] - a[0]), v)


WW = ((265.22, -614.0), (265.07, -648.0))     # W wing, W edge (two points on the line)
WE = ((280.02, -617.5), (279.82, -644.0))     # W wing, E (inner) edge
EW = ((290.92, -617.5), (290.75, -644.0))     # E wing, W (inner) edge
EE = ((305.80, -612.0), (305.48, -642.0))     # E wing, E edge

# North ends: a chevron. Each wing's N edge rises toward the inner corner, then a short chamfer drops to the inner edge.
#   W N edge: v = -611.29 + 0.3324 (u - 271.5)  (18.4 deg, |res| p50 0.03, u 265.5-277.5)
#   W chamfer: u = 278.93 - 0.3530 (v + 609.8)   (v -611.5..-608)
#   E N edge: v = -611.19 - 0.3456 (u - 298.8)  (19.1 deg, |res| p50 0.05)
#   E chamfer: u = 292.27 + 0.3283 (v + 609.8)
def line_u(u0, v0, k):
    return (u0, v0), (1.0, k)          # v = v0 + k (u - u0)


def line_v(u0, v0, k):
    return (u0, v0), (k, 1.0)          # u = u0 + k (v - v0)


def edge_dir(a, b):
    return a, (b[0] - a[0], b[1] - a[1])


W_N = line_u(271.5, -611.29, 0.3324)
W_CH = line_v(278.93, -609.8, -0.3530)
E_N = line_u(298.8, -611.19, -0.3456)
E_CH = line_v(292.27, -609.8, 0.3283)

W_NW = meet(*W_N, *edge_dir(*WW))
W_PEAK = meet(*W_N, *W_CH)
W_NE = meet(*W_CH, *edge_dir(*WE))
E_NE = meet(*E_N, *edge_dir(*EE))
E_PEAK = meet(*E_N, *E_CH)
E_NW = meet(*E_CH, *edge_dir(*EW))

# South ends (under tree crowns; read from 0.5 m cells whose roof-band returns are planar, std < 0.08):
#   W wing: W edge holds to v -649.0, a chamfer runs to the low point (267.2, -654.3), then the S edge rises to the
#   inner corner (279.82, -650.2) (slope 0.32: u 272 -> -652.75, u 276 -> -651.45 both match the cell map).
#   E wing: the S edge falls from the inner corner (290.75, -650.8) to (299.6, -653.3) (cells: u 293 -651.7,
#   u 295 -652.5, u 297-299 -653.2), a notch runs N along u 299.6-299.9 to v -648.3 (cells: roof to u 299.5 for
#   v -652..-649, to u 303.5 at v -647.5), then a chamfer to the E edge at v -644.0 (v -645 to u 304.7). OSM has the
#   same notch (298.4,-652.1 / 298.6,-647.1 / 304.8,-645.3).
W_SW1 = lerp_v(*WW, -649.0)
W_SW2 = (267.2, -654.3)
W_SE = lerp_v(*WE, -650.2)
E_SW = lerp_v(*EW, -650.8)
E_S1 = (299.6, -653.3)
E_S2 = (299.9, -648.3)
E_S3 = (303.6, -648.0)
E_SE = lerp_v(*EE, -644.0)

WING_W = [W_SW2, W_SE, W_NE, W_PEAK, W_NW, W_SW1]                    # CCW
WING_E = [E_SW, E_S1, E_S2, E_S3, E_SE, E_NE, E_PEAK, E_NW]          # CCW

# Link (one storey, roof 34.04): chevron N edge, peak (285.3, -624.3), ends -626.1 at u 280 / 290.5 (fit.py edge,
# 3rd-extreme per 1 m strip, z 33.5-34.8); S edge -638.95 (3rd-extreme median, u 280-291). Its sides run in under the
# wing walls (no separate side edge: the wing roofs hide them), so it spans inner edge to inner edge.
L_S = -638.95
LINK = [lerp_v(*WE, L_S), lerp_v(*EW, L_S), lerp_v(*EW, -626.1), (285.3, -624.3), lerp_v(*WE, -626.1)]

# Deck (29.62): N edge v -608.27 (edgefit, u 265-306, |res| p50 0.04, level); W edge u 264.15 (v -624..-609, a 1 m
# strip W of the wing); E edge u 306.45 (v -620..-609, trees S of that); between the wings it runs back to the link
# (its returns stop at v -620 only because the deck is < 1.5 m above the interpolated DEM there). The wings and the
# link stand on it.
DECK = [(264.15, -624.5), (280.0, -624.5), (280.0, -626.0), (290.9, -626.0), (290.9, -620.5), (306.45, -620.5),
        (306.45, -608.27), (264.15, -608.27)]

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
    "MAT_BuffBrick": ((0.72, 0.62, 0.48, 1), 0.9, 0.0),      # wing walls: buff / tan brick (Street View 2022)
    "MAT_Concrete": ((0.62, 0.60, 0.56, 1), 0.85, 0.0),      # deck, link, columns storey, coping
    "MAT_RoofMembrane": ((0.42, 0.42, 0.41, 1), 0.9, 0.0),   # flat roofs: grey pavers / membrane (Google 3D)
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


def add_prism(name, ring_g, z0, z1, mat, roofmat):
    """ring_g: CCW list of (u, v); z0 'ground' -> DEM min under the ring - 1 m. Closed prism, n-gon caps."""
    ring = [G(u, v) for u, v in ring_g]
    if z0 == "ground":
        z0 = ground_min(ring) - 1.0
    n = len(ring)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    f = bm.faces.new(list(reversed(bot)))
    f.material_index = 0
    f = bm.faces.new(top)
    f.material_index = 1
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([bot[i], bot[j], top[j], top[i]])
        f.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # concave caps (E wing notch, deck, link chevron): triangulate so every consumer sees the same surface
    caps = [f for f in bm.faces if len(f.verts) > 4]
    bmesh.ops.triangulate(bm, faces=caps, quad_method="BEAUTY", ngon_method="EAR_CLIP")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[mat])
    me.materials.append(bpy.data.materials[roofmat])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    coll.objects.link(ob)
    built.append((name, round(z0, 2), round(z1, 2), [(round(u, 2), round(v, 2)) for u, v in ring_g]))
    return ob


add_prism("M_Deck", DECK, "ground", Z_DECK, "MAT_Concrete", "MAT_Concrete")
add_prism("M_Link", LINK, "ground", Z_LINK, "MAT_Concrete", "MAT_RoofMembrane")
add_prism("M_Wing_W", WING_W, "ground", Z_WING, "MAT_BuffBrick", "MAT_RoofMembrane")
add_prism("M_Wing_E", WING_E, "ground", Z_WING, "MAT_BuffBrick", "MAT_RoofMembrane")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
