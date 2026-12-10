# Woodlawn Apartments (5176 Margaret Morrison St at Forbes Ave / OSM way/27591503) massing for CMU Sim.
# Re-runnable; rebuilds WOODLAWN_APARTMENTS > WOODLAWN_APARTMENTS_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/woodlawn_apartments.blend \
#       --python blender/reference/woodlawn_apartments/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/woodlawn_apartments/ref.json
# with src/ugrid.py, src/xsec.py, src/edges.py, src/walls.py and src/probe.py (TH = 29.1); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +29.1 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the building (larger u = ENE, toward Forbes Ave),
#       v across it (larger v = NNW, toward Margaret Morrison St). Every OSM edge is axis-aligned in G.
# Building: CMU housing, three storeys of buff brick over a partly sunken basement, flat membrane roof inside a
# ~0.55 m brick parapet with stone coping. Long NNW front to Margaret Morrison St with a central entrance bay
# (quoined, arched "WOODLAWN" doorway) whose parapet rises 0.25 m; the short ENE end to Forbes Ave has the Frame
# gallery storefront on the first floor and a raised central parapet panel. A light-well notch in the SSE (rear)
# face; red top-floor canopies on the SSE and WSW faces.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "woodlawn_apartments", "WOODLAWN_APARTMENTS", "WOODLAWN_APARTMENTS_MASSING"

TH = 29.1
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls (walls.py: wall-face returns z 19.5-27.3, outermost dense band; parapet-top returns agree to 0.1 m):
#   N (Margaret Morrison) v -563.15 (face p95 -563.17), S (rear) v -577.00 (face p5 -576.97),
#   E (Forbes) u 450.75 (face p95 450.68, parapet p95 450.85), W u 426.55 (face p5 426.58).
#   -> 24.20 x 13.85 m. OSM (way/27591503) is ~0.5 m small on every side (u 427.05-450.33, v -576.13..-562.72).
WN, WS, WE, WW = -563.15, -577.00, 450.75, 426.55

# Rear light-well notch (ugrid.py 0.25 m): no roof returns over u 438.0..440.8, v -577.0..-574.45; side-wall
#   returns at u 437.9-438.3 and 440.75-440.95; only threshold-level points (18.5 = 1.5 m above the 17.0 DEM) inside,
#   so it runs down to the ground.
NOTCH = dict(u0=438.00, u1=440.80, v_back=-574.45)

# Roof membrane (probe.py, least squares on 4222 points inside the parapets, notch excluded):
#   z = 27.153 - 0.0037 (u - 438) + 0.0160 (v + 570), rms 0.075 -> 27.27 at the N parapet, 27.03 at the S one.
ROOF0, ROOF_U, ROOF_V = 27.153, -0.0037, 0.0160

# Parapets (probe.py max per 0.25-1 m along each face): 27.72 on N/S/W, 27.65 at the E ends;
#   raised over the N entrance bay u 437.45..441.00 (27.87-27.99 -> 27.95) and over the E central panel
#   v -573.80..-567.50 (27.75-27.92 -> 27.87). Thickness 0.35 m (parapet-top returns span ~0.35 m inside the face).
PAR = dict(t=0.35, z=27.72, z_e=27.66, n_bay=(437.45, 441.00, 27.95), e_panel=(-573.80, -567.50, 27.87))

# Roof hatch / exhaust box: 15 returns 0.9-1.1 m above the membrane over u 439.0..439.8, v -571.9..-570.7, top 28.2.
HATCH = dict(u0=438.95, u1=439.85, v0=-571.95, v1=-570.65, top=28.22)
# Flue stack at the S parapet: 7 returns at 29.13-29.27 over u 445.55..445.95, v -576.3..-576.0 (metal flue).
FLUE = dict(u0=445.50, u1=446.00, v0=-576.40, v1=-575.95, top=29.25)

# Red top-floor canopies (xsec.py): top 27.0-27.1 at the wall falling to 26.55 at the outer edge, returns beneath
#   at 19-24 (steel below the canopy: fire-escape landings or brackets; for the facade pass).
#   S face: u 430.0..436.5, out to v -578.75 (1.75 m). W face: v -569.70..-566.00, out to u 424.50 (2.05 m).
CANOPY_S = dict(u0=430.00, u1=436.50, out=-578.75)
CANOPY_W = dict(v0=-569.70, v1=-566.00, out=424.50)
CAN_Z = dict(wall=27.05, edge=26.55, bottom=26.20)

# Not modelled here (lidar-checked; for the facade / landscape passes): a 2.3-2.5 m high object outside the NW
# corner (z 18.8-19.1, u 424.8..426.5, v -566..-563.3; dumpsters / enclosure by the Margaret Morrison curb in the
# Google 3D view); tree crowns S of the rear wall (z 22-27, v < -578.5) and between the W face and Spirit House.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def roof_z(u, v):
    return ROOF0 + ROOF_U * (u - 438.0) + ROOF_V * (v + 570.0)


def ground_min(pts_g, buf=1.5):
    us = [p[0] for p in pts_g]
    vs = [p[1] for p in pts_g]
    best = None
    u = min(us) - buf
    while u <= max(us) + buf:
        v = min(vs) - buf
        while v <= max(vs) + buf:
            x, y = G(u, v)
            i, j = int(round((x - X0) / C)), int(round((y - Y0) / C))
            if 0 <= i < NX and 0 <= j < NY:
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
            v += 0.5
        u += 0.5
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
    "MAT_BrickBuff": ((0.55, 0.45, 0.32, 1), 0.9, 0.0),         # walls: buff / tan brick (Street View Nov 2024)
    "MAT_StoneCoping": ((0.72, 0.70, 0.65, 1), 0.85, 0.0),      # parapet coping: light cast stone / metal cap
    "MAT_RoofMembraneLight": ((0.78, 0.78, 0.76, 1), 0.85, 0.0),  # flat roof: white/light grey membrane (top-down)
    "MAT_MetalGrey": ((0.45, 0.46, 0.47, 1), 0.5, 0.6),         # roof hatch, flue
    "MAT_CanopyRed": ((0.55, 0.10, 0.09, 1), 0.7, 0.0),         # red top-floor canopies (Google 3D)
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


def add_block(name, poly, z0, ztop, mats, top_mat=0, side_mat=0, bottom_mat=0):
    """Vertical prism over a G-frame polygon (any winding, may be concave) from z0 up to ztop(u, v) (or a constant)."""
    zt = ztop if callable(ztop) else (lambda u, v, _z=ztop: _z)
    n = len(poly)
    verts = [(*G(u, v), z0) for u, v in poly] + [(*G(u, v), zt(u, v)) for u, v in poly]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [bottom_mat, top_mat]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(side_mat)
    return add_mesh(name, verts, faces, mats, fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ---- main brick body: one closed prism with the rear light-well notch, top on the roof plane ----
N_ = NOTCH
BODY = [(WW, WS), (N_["u0"], WS), (N_["u0"], N_["v_back"]), (N_["u1"], N_["v_back"]), (N_["u1"], WS), (WE, WS),
        (WE, WN), (WW, WN)]
z_ground = ground_min(BODY) - 0.5
add_block("M_Body", BODY, z_ground, roof_z, ["MAT_BrickBuff", "MAT_RoofMembraneLight"], top_mat=1)

# ---- parapets: brick runs inside the wall line, 0.1 m down into the body; coping material on top ----
t = PAR["t"]
zb = lambda u, v: roof_z(u, v) - 0.10  # noqa: E731
PM = ["MAT_BrickBuff", "MAT_StoneCoping"]
nb0, nb1, nbz = PAR["n_bay"]
ep0, ep1, epz = PAR["e_panel"]
runs = [
    # N face (W -> E), with the raised entrance-bay section
    ("N_W", rect(WW, nb0, WN - t, WN), PAR["z"]),
    ("N_Bay", rect(nb0, nb1, WN - t, WN), nbz),
    ("N_E", rect(nb1, WE - t, WN - t, WN), PAR["z"]),
    # E face (Forbes), with the raised central panel
    ("E_N", rect(WE - t, WE, ep1, WN), PAR["z_e"]),
    ("E_Panel", rect(WE - t, WE, ep0, ep1), epz),
    ("E_S", rect(WE - t, WE, WS, ep0), PAR["z_e"]),
    # S face split by the notch, and the three notch walls
    ("S_E", rect(N_["u1"], WE - t, WS, WS + t), PAR["z"]),
    ("S_W", rect(WW + t, N_["u0"], WS, WS + t), PAR["z"]),
    ("Notch_W", rect(N_["u0"] - t, N_["u0"], WS + t, N_["v_back"]), PAR["z"]),
    ("Notch_E", rect(N_["u1"], N_["u1"] + t, WS + t, N_["v_back"]), PAR["z"]),
    ("Notch_N", rect(N_["u0"] - t, N_["u1"] + t, N_["v_back"], N_["v_back"] + t), PAR["z"]),
    # W face
    ("W", rect(WW, WW + t, WS, WN - t), PAR["z"]),
]
for nm, poly, ztop in runs:
    add_block(f"M_Parapet_{nm}", poly, zb(*poly[0]) - 0.1, ztop, PM, top_mat=1)

# ---- roof hatch and flue ----
H = HATCH
add_block("M_RoofHatch", rect(H["u0"], H["u1"], H["v0"], H["v1"]), roof_z(H["u0"], H["v0"]) - 0.1, H["top"],
          ["MAT_MetalGrey"])
F = FLUE
add_block("M_Flue", rect(F["u0"], F["u1"], F["v0"], F["v1"]), roof_z(F["u0"], F["v0"]) - 0.1, F["top"],
          ["MAT_MetalGrey"])


# ---- red top-floor canopies: closed wedges, sloping top from the wall line to the outer edge ----
def canopy(name, a0, a1, wall, out, along_u):
    """a0..a1 along the wall; wall -> out across it (u for the W face, v for the S face)."""
    zw, ze, zb_ = CAN_Z["wall"], CAN_Z["edge"], CAN_Z["bottom"]
    w_in = wall + (0.05 if out < wall else -0.05)   # 0.05 m into the wall so the wedge is attached

    def P(a, b, z):
        return (*G(a, b), z) if along_u else (*G(b, a), z)
    verts = [P(a0, w_in, zb_), P(a1, w_in, zb_), P(a1, out, zb_), P(a0, out, zb_),
             P(a0, w_in, zw), P(a1, w_in, zw), P(a1, out, ze), P(a0, out, ze)]
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    ob = add_mesh(name, verts, faces, ["MAT_CanopyRed"])
    ob["cm_collide"] = 0
    return ob


canopy("M_Canopy_S", CANOPY_S["u0"], CANOPY_S["u1"], WS, CANOPY_S["out"], True)
canopy("M_Canopy_W", CANOPY_W["v0"], CANOPY_W["v1"], WW, CANOPY_W["out"], False)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
