# 415-419 South Craig Street (Sushi Fuku; OSM way/172661493) massing for CMU Sim. Re-runnable; rebuilds
# CRAIG_417 > CRAIG_417_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_417.blend \
#       --python blender/reference/craig_417/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_417/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G and prints height maps; src/rtu.py gives the edges, the roof
# plane and the rooftop-unit components; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = the craig_407 / craig_411 / craig_413 grid: origin O = (-266.0, -8.75), rotated 5.0 deg.
#       u = dx cos + dy sin (+u = E, away from S Craig St), v = -dx sin + dy cos (+v = N, toward Union Grill).
#       The front (S Craig St) is the WEST face.
#   Heights h = z - 5.44 (as craig_411 / 413); Z = 5.44 + h.
# Building: the north 15.5 m of the three-storey white-painted commercial block at S Craig / Forbes. The block is one
#   building with one flat roof from Union Grill (N) to Forbes Ave (S); OSM splits it into this way (Sushi Fuku 415,
#   the 417 upper-floor door, the 419 Bank of America ATM vestibule) and Starbucks (way/1306720931) at the corner. The
#   split is put on the wide ground-floor pier where the STARBUCKS COFFEE fascia starts (v -32.30, see SPLIT).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_417", "CRAIG_417", "CRAIG_417_MASSING"

OX, OY, TH = -266.0, -8.75, 5.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 5.44


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 5.44) ----------------
# Front wall face: u 1.40. Facade returns at h 4.5-7.5 sit at u 1.41-1.53 (p10 1.44-1.61); the top parapet's returns
#   start at u 1.25-1.49. The street line of 411 / 413 is u 1.00; this block's upper wall is 0.4 m behind it, and its
#   storefront belt cornice (h 3.5-4.5, returns from u 0.87) and top cornice (from u 0.37-0.8) stand proud of it.
FRONT = 1.40
# Top cornice: returns u 0.3..1.3 at h p10 12.23 / p50 12.31-12.35 / p90 12.35-12.39 (min u per 2 m strip 0.37-0.77).
CORN_U, CORN_BOT, CORN_TOP = 0.55, 11.70, 12.38
# Front parapet / attic above the cornice: returns u 1.25..2.37 at h p50 13.18-13.25, p90 13.26-13.31.
PARA_W_U1, PARA_W_TOP = 2.30, 13.24
# North party wall with Union Grill (craig_413): craig_413 put its south wall at v -16.80 (constant). The lidar edge
#   slants from v -16.7 at the front to -17.3 at u 17 (max v of h > 11 returns), and Union Grill's roof returns reach
#   v -17.1 at the rear, so the constant line is within 0.45 m everywhere. We take it, 1 cm north, so the two models
#   neither leave a slot nor share a plane (our face is hidden inside 413 below its roof).
NORTH = -16.79
# North parapet: dh +0.47..0.58 over v -17.30..-17.05 all along; the 0.5 m map reads h 12.5-12.7 (p50 ~12.62).
PARA_N_V0, PARA_N_TOP = -17.30, 12.62
# South: the Starbucks split. No step in the roof or parapet: the block's roof runs on to Forbes (v -44). Street View
#   (Sep 2026, pano aNRG4N12..., heading 85, measured on the front plane) puts the ground-floor bays at: Sushi Fuku
#   v -17.9..-22.1, the 417 wooden double door -22.8..-24.9, the 419 ATM vestibule -25.8..-28.9, a window + door bay
#   -29.0..-32.1, the wide pier under the start of the STARBUCKS COFFEE fascia -32.35..-33.64, then the Starbucks
#   windows. OSM's split (v -30.39 front / -31.26 rear) moved by the same 1.9 m that OSM's north line is off the lidar
#   (-14.92 vs -16.8) lands at -32.3, the north face of that pier.
SPLIT = -32.30
# Rear (E) wall toward the Joseph Stern Building (way/172661098, roof h 10.6 at v > -26, 11.5 at v < -26):
#   v -32.3..-25.6: u 16.05 (our parapet band u p95 15.7-16.1; a no-return gap u 16.1 -> 16.8-17.0, then Stern's roof).
#   v -25.6..-24.55: u 16.70 (roof / unit returns to u 16.5-16.6, Stern's roof h 10.8-10.9 from u 17.0).
#   v -24.55..north: u 17.60 (parapet band u p90 17.33-17.65; Stern's h 10.6 from u 17.75-18.0).
#   OSM has the same notch 1.3-2.4 m further west (u 13.5 / 14.3 / 15.6 at v -31.3 / -23.0 / -22.8).
REAR_S, REAR_J, REAR_N = 16.05, 16.70, 17.60
STEP_S, STEP_N = -25.60, -24.55
# Rear parapets: dh +0.55..0.62 (north part u 17.1..17.85; south part u 15.1..16.35).
PARA_E = [(REAR_N - 0.55, REAR_N, STEP_N, PARA_N_V0, 12.55), (REAR_S - 0.60, REAR_S, SPLIT, STEP_S, 12.47)]


# Roof membrane plane (lstsq over 2,573 returns u 3..15, v -32.3..-18, |res| < 0.12 kept; median |res| 0.030 m):
#   h = 12.638 - 0.0194 u + 0.0152 v: 12.30 at the NW corner, 11.84 at the SE corner; drains to the SE.
def roof(u, v):
    return 12.6383 - 0.01940 * u + 0.01524 * v


# Rooftop units: connected components of the 0.25 m raster of max(h - roof) > 0.45 (src/rtu.py), split by eye on the
# 0.5 m map. (name, u0, u1, v0, v1, top above the roof plane at the unit centre = p50 of the unit cells).
UNITS = [
    ("M_RTU_1", 12.10, 13.85, -30.80, -28.05, 1.31),   # big grey unit, rear south
    ("M_RTU_2", 14.85, 15.45, -29.60, -27.80, 1.00),   # against the rear parapet (one 1.9 m return: a vent on it)
    ("M_RTU_3", 11.85, 14.10, -25.30, -24.30, 1.04),
    ("M_RTU_4", 14.35, 15.35, -25.05, -24.55, 0.99),
    ("M_RTU_5", 15.60, 16.60, -25.55, -24.05, 0.74),
    ("M_RTU_6", 13.50, 15.75, -21.60, -20.80, 1.35),   # base unit beside the stack
    ("M_RTU_7", 13.60, 14.60, -20.80, -19.80, 1.29),
    ("M_RTU_8", 6.60, 9.60, -20.60, -19.00, 1.30),     # long unit, front half
    ("M_RTU_9", 7.75, 11.60, -24.20, -21.00, 1.30),    # long unit, front half (L with RTU_8 in the map)
    ("M_RTU_10", 11.35, 13.35, -22.55, -21.30, 1.11),
    ("M_RTU_11", 5.50, 6.90, -18.20, -17.30, 0.85),    # small unit against the north parapet
    ("M_Vent_1", 12.40, 12.90, -25.40, -24.60, 2.25),  # vent stack on RTU_3 (p90 2.27, max 2.31)
    # A flat raised roof slab against the north parapet: median dh +0.33..0.46 over u 10.25..13.25, v -19.4..-17.3
    #   (0.25 x 0.5 m median map); east of it the roof rises gently (+0.12..0.26, a cricket, not modelled).
    ("M_RoofRaise", 10.25, 13.25, -19.40, -17.25, 0.42),
]
# The tall rooftop box (a kitchen-exhaust stack / hood; light grey in Google 3D, review pass): returns h 15.0-16.1 over u 13.75..16.75,
#   v -23.0..-21.6 (p90 of the component dh 3.99, max 4.11). Top h 16.05 absolute.
STACK = ("M_Stack", 13.75, 16.75, -23.00, -21.60, 16.05)
# Not modelled (NOTES.md): the black roof hatch / skylight at u 4..6, v -26..-25.5 (no lidar returns at all, so its
#   height is unknown), the storefront belt cornice (facade pass), the S Craig street trees.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


# CCW outline (u, v): front SW, SE, rear jog, NE, NW
POLY = [(FRONT, SPLIT), (REAR_S, SPLIT), (REAR_S, STEP_S), (REAR_J, STEP_S), (REAR_J, STEP_N), (REAR_N, STEP_N),
        (REAR_N, NORTH), (FRONT, NORTH)]


def ring_ground(poly, off=1.0):
    out = []
    n = len(poly)
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / L, -(u1 - u0) / L
        for t in range(21):
            f = t / 20
            out.append(dem_at(*G(u0 + (u1 - u0) * f + nu * off, v0 + (v1 - v0) * f + nv * off)))
    return out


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

MATS = {
    "MAT_PaintedMasonry": ((0.80, 0.79, 0.76, 1), 0.85, 0.0),   # white / cream painted brick (as craig_407)
    "MAT_RoofMembraneLight": ((0.62, 0.62, 0.60, 1), 0.9, 0.0),  # light grey membrane roof (Google top-down)
    "MAT_CorniceGrey": ((0.45, 0.48, 0.50, 1), 0.6, 0.1),       # top cornice (facade pass recolours if needed)
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),         # rooftop units
    "MAT_MetalDark": ((0.10, 0.10, 0.11, 1), 0.5, 0.5),         # the black exhaust stack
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


def box(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def buried(u, v):
    return roof(u, v) - 0.15


# ---- main block: walls straight up to the roof plane ----
prism("M_Main", POLY, hb, roof, ["MAT_PaintedMasonry", "MAT_RoofMembraneLight"], top_mat=1)

# ---- front: projecting top cornice (outer face u 0.55, back 0.05 into the wall) and the parapet / attic above it ----
prism("M_Cornice_W", box(CORN_U, FRONT + 0.05, SPLIT, NORTH), CORN_BOT, CORN_TOP, ["MAT_CorniceGrey"])
prism("M_Parapet_W", box(FRONT, PARA_W_U1, SPLIT, NORTH), buried, PARA_W_TOP, ["MAT_PaintedMasonry"])

# ---- north parapet (over the Union Grill party wall) and rear parapets ----
prism("M_Parapet_N", box(PARA_W_U1 - 0.05, REAR_N, PARA_N_V0, NORTH), buried, PARA_N_TOP, ["MAT_PaintedMasonry"])
for k, (a0, a1, b0, b1, top) in enumerate(PARA_E):
    prism(f"M_Parapet_E{'NS'[k]}", box(a0, a1, b0, b1 if k else b1 + 0.05), buried, top, ["MAT_PaintedMasonry"])

# ---- rooftop units (bottoms buried 0.15 m in the roof; tops relative to the roof plane at the unit centre) ----
for nm, a0, a1, b0, b1, dh in UNITS:
    top = roof((a0 + a1) / 2, (b0 + b1) / 2) + dh
    prism(nm, box(a0, a1, b0, b1), buried, top, ["MAT_RoofMembraneLight" if nm == "M_RoofRaise" else "MAT_MetalGrey"])
nm, a0, a1, b0, b1, top = STACK
prism(nm, box(a0, a1, b0, b1), buried, top, ["MAT_MetalGrey"])   # light grey in Google 3D (review defect 3)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("corners W:", [tuple(round(c, 2) for c in G(*p)) for p in POLY])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()
