# Delta Tau Delta House (Margaret Morrison Greek Row, OSM way/27591621) massing for CMU Sim.
# Re-runnable; rebuilds DELTA_TAU_DELTA_HOUSE > DELTA_TAU_DELTA_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/delta_tau_delta_house.blend \
#       --python blender/reference/delta_tau_delta_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/delta_tau_delta_house/ref.json
# with src/fit.py, src/zgrid.py and src/demgrid.py (TH = 28.07); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +28.07 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along Margaret Morrison St (ENE, larger u = east, toward
#       the CMU EMS / Disability Resources building), v runs across it (larger v = NNW = the street side).
#       The OSM outline's street edges are at 28.07 deg; at 28.07 the W and E wall-face scanlines are flat to
#       < 0.1 m over 13 m and the N roof edge to < 0.15 m.
# Building: a flat-roofed red-brick house of the Margaret Morrison Greek Row (CMU houses 101-105), between McGill
# House (W, gabled, a hero) and the CMU EMS / Disability Resources house (E, same row, flat roof 31.3).  Grade falls
# 4.6 m from the back (S, 23.1) to Margaret Morrison St (N, 18.4): the street level is a storefront floor under a
# raised brick terrace (deck 23.05) that runs along the whole row, with an open brick frame (piers + top beam at
# 26.65) along the terrace's street edge (Street View Nov 2024).  Three floors above the terrace, flat membrane
# roof at 31.30 behind a low parapet (31.62), a duct run on the roof.  A lower brick link (roof 27.15) fills the
# 4.5 m gap to the EMS house.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "delta_tau_delta_house", "DELTA_TAU_DELTA_HOUSE", "DELTA_TAU_DELTA_HOUSE_MASSING"

TH = 28.07
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Main block walls (wall-face returns, z 24-31.2, histograms in 0.1 m bins):
#   W face u 322.6-322.9 (peak 322.7-322.8, fit.py median 3rd-extreme 322.75; roof edge 322.71) -> 322.72
#   E face u 337.9-338.0 (v -575..-568, below the link; roof edge 338.15 incl. the link junction) -> 338.00
#   N face v -560.1..-559.9 (peak -560.0..-559.9; roof edge -559.83, coping) -> -559.90
#   S face v -575.8..-575.5 (peak -575.7..-575.6; roof edge -575.70) -> -575.68
# Roof deck (3054 pts, u 324-336, v -574..-561): p5 31.21 / p50 31.26 / p95 31.37 -> 31.30.
# Parapet band (0.5 m strips at the edges): p50 31.39-31.45, p75 31.47-31.57, p95 31.60-31.69 -> top 31.62,
#   0.35 m wide (0.5 m grid: the edge column is 31.6, the next one 31.4-31.5 mixed).
BODY = dict(u0=322.72, u1=338.00, v0=-575.68, v1=-559.90, deck=31.30)
PARAPET = dict(w=0.35, top=31.62)

# Roof duct run (src/zgrid.py 0.25 m): 113 returns over the deck, p10/50/90 31.74 / 31.89 / 32.03.
#   Bar u 325.65..335.24, v -568.18..-567.18; stem to the S at u 328.68..329.5, v -569.63..-568.2.
#   Google top-down: a light metal duct with short branches (an H-shaped vent run).  Detail in the facade pass.
DUCT = dict(top=31.95, bar=(325.65, 335.24, -568.15, -567.20), stem=(328.68, 329.50, -569.60, -568.15))

# Street-front podium (the storefront floor under the raised terrace that runs along the whole Greek Row):
#   deck returns z 22.8-23.35 per 1 m: v -560.0..-557.27, u from 321.5-322 (W end; W of it only tree crowns at
#   25-27) to 362.5 (past the EMS house).  Deck level p50 23.05.  The DEM below is 18.2-18.6 (Margaret Morrison St).
#   For this hero the podium runs from its W end to the EMS house's W wall (u 342.45, parapet column 342.5).
#   Front face: the frame-beam returns centre on v -557.17 and the deck stops at -557.27; Street View shows the
#   brick spandrel band of the podium flush with the frame piers -> front face -556.90.
PODIUM = dict(u0=321.80, u1=342.45, v0=-559.95, v1=-556.90, top=23.05)
# Open brick frame along the terrace edge: a continuous beam whose top returns are 26.04 / 26.51 / 26.69
#   (p5/p50/p95), v -557.82..-556.60 (p2/p98), u 312.7..362.5 along the row; Street View: square brick piers rise from
#   the terrace parapet to the beam, open between (the terrace and the 2nd-floor windows are seen through it).
#   The beam is modelled here; the piers (spacing not resolvable in the lidar) are placed by the facade pass.
#   The W end pier is a full-height brick pier from the street (Street View) at the podium's W end.
FRAME = dict(v0=-557.70, v1=-556.90, z0=25.95, top=26.65, pier_w=0.80)
# Export pass (review defect 1, 5): the outer face is flush with the podium band (-556.90; pano A reads band, parapet
# and piers as one brick plane).  The frame runs one bay further W than the podium: beam-top returns 26.45-26.66 with
# low spread continue along the beam line to u 319.5, and both panos show a second, full-height end pier at about
# u 319.1-320.5 with the street stair in the open bay between it and the podium's W end (u 321.80).
FRAME_W = 319.20                    # W end of the beam / end pier
END_PIER = (319.20, 320.30)         # full-height brick end pier, street -> beam
BAY = (320.30, 321.80)              # the open stair bay (lintel over it at band level)

# Link in the 4.5 m gap to the EMS house (0.25 m grid): flat roof 26.9-27.4 (mode 27.0-27.1) over u 338.0..342.3,
#   v -559.9..-564.4; a strip u 338.0..340.2 continues to v -566.6 at 27.1-27.4 (stair enclosure); scattered 28.0-28.5
#   returns at v -560.8..-563.8 (skylight / units) and a 28.1-28.3 band at v -564.0..-564.3 (an upstand on the S edge).
#   S of v -566.6 the gap is open: a 23.0 walk with a 24.0 strip at u 339.5-340.5 (steps / planter wall): landscape.
LINK = dict(u0=338.00, u1=342.43, v0=-564.35, v1=-559.90, top=27.15)   # u1 2 cm inside the podium end (no coplanar)
LINK_STAIR = dict(u0=338.00, u1=340.20, v0=-566.60, v1=-564.35, top=27.30)

# Not modelled (lidar-checked):
#   - McGill House (hero) W of u 320.3 and the EMS / Disability Resources house E of u 342.45 (both full height 31.3-31.7).
#   - a raised plaza with a round pavilion at u 320-324, v -577..-585 (S of the SW corner; McGill's notes: landscape).
#   - tree crowns W of the podium (u 313-321, z 25-27.5) and overhead wires along the street.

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),        # all walls, podium, frame, link: red-brown brick (SV Nov 2024)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.9, 0.0),    # flat roofs: white membrane (Google top-down)
    "MAT_Concrete": ((0.62, 0.61, 0.58, 1), 0.9, 0.0),        # terrace deck (paving / concrete: facade pass)
    "MAT_MetalGrey": ((0.55, 0.56, 0.57, 1), 0.5, 0.6),       # rooftop duct run (same name as Margaret Morrison Apts)
    "MAT_BrickBrown": ((0.30, 0.245, 0.215, 1), 0.9, 0.0),    # facade pass: the dark brown brick of the street frame,
}                                                             # terrace band and piers (SV Nov 2024; shared name)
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


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box_geom(ring_g, z0, z1, top_slot=0, side_slot=0, off=0):
    """closed prism over a CCW (u, v) ring; returns verts, faces, face slots (vertex indices offset by off)."""
    ring = [G(u, v) for u, v in ring_g]
    n = len(ring)
    verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    faces = [[off + i for i in range(n)][::-1], [off + n + i for i in range(n)]]
    fm = [side_slot, top_slot]
    for i in range(n):
        faces.append([off + i, off + (i + 1) % n, off + n + (i + 1) % n, off + n + i])
        fm.append(side_slot)
    return verts, faces, fm


def add_boxes(name, parts, mats):
    """parts: list of (ring_g, z0, z1, top_slot, side_slot); one object of separate closed boxes."""
    V, F, FM = [], [], []
    for ring_g, z0, z1, ts, ss in parts:
        v, f, fm = box_geom(ring_g, z0, z1, ts, ss, len(V))
        V += v
        F += f
        FM += fm
    return add_mesh(name, V, F, mats, FM)


def gz(ring_g):
    return ground_min([G(u, v) for u, v in ring_g]) - 1.0


B, P = BODY, PARAPET
# ---- main block: brick walls to the roof deck, membrane top ----
r = rect(B["u0"], B["u1"], B["v0"], B["v1"])
z_ground = gz(r)
add_boxes("M_Body", [(r, z_ground, B["deck"], 1, 0)], ["MAT_BrickRed", "MAT_RoofMembrane"])

# ---- parapet ring: four closed boxes (N/S full length, W/E between them), 0.05 m into the deck ----
w = P["w"]
zp0 = B["deck"] - 0.05
add_boxes("M_Parapet", [
    (rect(B["u0"], B["u1"], B["v1"] - w, B["v1"]), zp0, P["top"], 0, 0),
    (rect(B["u0"], B["u1"], B["v0"], B["v0"] + w), zp0, P["top"], 0, 0),
    (rect(B["u0"], B["u0"] + w, B["v0"] + w, B["v1"] - w), zp0, P["top"], 0, 0),
    (rect(B["u1"] - w, B["u1"], B["v0"] + w, B["v1"] - w), zp0, P["top"], 0, 0),
], ["MAT_BrickRed"])

# ---- rooftop duct run (bar + stem) ----
D = DUCT
add_boxes("M_Roof_Duct", [(rect(*D["bar"]), B["deck"] - 0.05, D["top"], 0, 0),
                          (rect(*D["stem"]), B["deck"] - 0.05, D["top"], 0, 0)], ["MAT_MetalGrey"])

# ---- street-front podium (storefront floor) with the terrace deck on top; its back 0.05 m into the body ----
# Facade pass (Street View Nov 2024, NOTES.md "Facades"): the podium is not one solid block.
#   - a dark-brick band under the terrace deck, 21.90 -> 23.05, over the whole length (the shop openings stop under it);
#   - the W pier u 321.80..323.05 at street level (the E pier of the stair bay, see FRAME);
#   - the shop floor u 323.05..338.83 with its storefront wall 0.50 m behind the pier faces (v -557.40);
#   - the link section u 338.83..342.45 is an open covered passage under the band (back wall = the link front).
# Export pass (review defect 1): the earlier stair slot at u 323.05..324.30 is closed (storefront + band run across
# it); the street stair is in the open frame bay W of the podium (BAY), under a 0.40 m brick lintel at band level.
PD = PODIUM
SHOP_U0 = 323.05
SHOP_V = -557.40
BAND_Z = 21.90
rp = rect(PD["u0"], PD["u1"], PD["v0"], PD["v1"])
zg_p = gz(rp)
add_boxes("M_Podium", [
    (rect(PD["u0"], PD["u1"], PD["v0"], PD["v1"]), BAND_Z, PD["top"], 1, 0),        # band + deck
    (rect(BAY[0], PD["u0"] + 0.02, PD["v1"] - 0.40, PD["v1"]), BAND_Z, PD["top"], 1, 0),   # lintel over the stair bay
    (rect(PD["u0"], SHOP_U0, PD["v0"], PD["v1"]), zg_p, BAND_Z + 0.01, 0, 0),        # W pier (street part)
    (rect(SHOP_U0, 338.83, PD["v0"], SHOP_V), zg_p, BAND_Z + 0.01, 0, 2),            # shop floor behind the storefront
], ["MAT_BrickBrown", "MAT_Concrete", "MAT_BrickRed"])

# ---- open brick frame: top beam (to the W end pier) + the full-height end pier + the bay's E pier on the deck ----
FR = FRAME
rep = rect(END_PIER[0], END_PIER[1], FR["v0"], FR["v1"])
add_boxes("M_Frame", [
    (rect(FRAME_W, PD["u1"], FR["v0"], FR["v1"]), FR["z0"], FR["top"], 0, 0),
    (rect(PD["u0"], PD["u0"] + FR["pier_w"], FR["v0"], FR["v1"]), PD["top"] - 0.05, FR["z0"] + 0.05, 0, 0),
    (rep, gz(rep), FR["z0"] + 0.05, 0, 0),                                              # full-height W end pier
], ["MAT_BrickBrown"])

# ---- link to the EMS house (front part + the stair strip behind it) ----
L, LS = LINK, LINK_STAIR
rl = rect(L["u0"], L["u1"], L["v0"], L["v1"])
rs = rect(LS["u0"], LS["u1"], LS["v0"], LS["v1"] + 0.05)
add_boxes("M_Link", [(rl, gz(rl), L["top"], 1, 0), (rs, gz(rs), LS["top"], 1, 0)],
          ["MAT_BrickRed", "MAT_RoofMembrane"])

# ---- raised walk in the E gap (review defect 2): the link's S door opens onto it ----
# Lidar (src/zgrid.py, 0.5 m): a flat surface p50 23.0-23.1 over u 338.5..342.0, v -564.5..-571.5 (min z), 3-4 m over
# the bare-earth DEM (19.7 at the door), meeting the back grade (23.1) at the body's S line; a 24.0 strip at
# u 339.5..340.5, v -567.5..-574.2 (a low wall, facades.py).  The slab runs from 5 cm inside the body's E face to
# the link's E end, and from the link's S faces to the body's S line.
GAP_WALK_E = dict(u0=337.95, u1=L["u1"] - 0.02, v0=-575.70, v1=LS["v0"] + 0.05, v1b=L["v0"] + 0.05, u_strip=LS["u1"] - 0.05,
                  top=23.05)
GW = GAP_WALK_E
rg1 = rect(GW["u0"], GW["u1"], GW["v0"], GW["v1"])
rg2 = rect(GW["u_strip"], GW["u1"], GW["v1"] - 0.01, GW["v1b"])
add_boxes("M_GapWalk_E", [(rg1, gz(rg1), GW["top"], 1, 0), (rg2, gz(rg2), GW["top"], 1, 0)],
          ["MAT_BrickBrown", "MAT_Concrete"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    res = dict(g["result"])
    print("VERIFY", json.dumps(res))
    bpy.ops.wm.save_mainfile()
