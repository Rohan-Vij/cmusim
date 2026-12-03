# Disability Resources house (Margaret Morrison Plaza, 5136 Margaret Morrison St / OSM way/27591646) massing for CMU Sim.
# Re-runnable; rebuilds DISABILITY_RESOURCES > DISABILITY_RESOURCES_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/disability_resources.blend \
#       --python blender/reference/disability_resources/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/disability_resources/ref.json
# (src/_uv.npy = the points in grid G as u, v, z; NOTES.md has the edge tables and the fits).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +29.1 deg (CCW) from world (wall-return histogram sharpness peaks at 29.0-29.15):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = ENE along Margaret Morrison St, +v = NNW toward the street.
# Building: one of the Margaret Morrison Plaza row (same brick, same flat roof and the same street terrace as
# Delta Tau Delta to the W): a 4-level flat-roofed brick block cut into the slope. Along the street (N) the street-level
# floor is a storefront arcade under a raised terrace (deck 23.05) with a brick parapet band; square brick piers rise
# from the band to a continuous beam at 26.65 (open between the piers, 3.55 m bays), and a full-height end pier closes
# the row at the E end. The S (back) side is at grade 23.2 (terrace level). Rooftop: a light duct run with two boxes.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "disability_resources", "DISABILITY_RESOURCES", "DISABILITY_RESOURCES_MASSING"

TH = 29.1
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Wall faces = the peak of the wall returns (z 24-30.5, 0.1 m bins): W 332.5-332.6, E 354.9-355.1, N -565.9..-565.8,
# S -581.6..-581.5. Roof returns run 0.25-0.4 m past those peaks on all four sides at 31.4-31.87 (the parapet coping
# overhangs; a constant flight-line shift would push one side out and the opposite side in, not all four out).
U_W, U_E = 332.50, 355.05
V_N, V_S = -565.85, -581.60
Z_ROOF = 31.27        # plane fit over 5241 deck returns: 31.26-31.28 at the corners, median |res| 0.019 (dead flat)
# Parapet + coping ring: outer edge = last coping returns (W 332.30, E 355.30, N -565.60, S -581.85),
# top 31.70 (edge maxima N 31.75-31.87, S 31.68-31.75, W 31.60-31.70, E 31.62-31.68), 0.30 m inside the wall faces.
COP = 0.25
PAR_IN = 0.30
Z_PARAPET = 31.70

# Street front (N). Profile across the front at u 335-352 (0.1 m bins):
#   terrace deck 22.99-23.10 (p50 23.05) from the N wall (-565.6) to v -563.6;
#   beam-top returns 26.3-26.75 (p50 26.5, max 26.70) at v -563.6..-562.9; parapet band top 24.0-24.3 at -563.9..-563.6;
#   street-level pier / band faces 19.7-22.0 at v -563.3..-562.9. Front face of band, piers and beam = -562.85.
# Export pass (REVIEW.md defect 2): the lidar frame-face peak is at v -563.1..-563.0 on this row and DTD's frame face is
# at -562.97 in this grid, so the face moves back from -562.85 to -562.97 (flush with DTD; the depth stays 0.8 m).
V_FRONT = -562.97
V_BAND_IN = -563.77   # beam / pier / band depth 0.8 m (same as Delta Tau Delta's frame)
# W end of the street frame (band, beam, pier 0, deck): DTD's E end faces are at u 332.37-332.38 in this grid, so the
# frame runs to u 332.34 and tucks 3-4 cm into them (closes the 0.12 m slot the review found; no coplanar end faces).
U_FRAME_W = 332.34
Z_DECK = 23.05
# Export pass (REVIEW.md defect 1): lidar band / parapet top between the piers 23.85-23.95 (DTD coping top 23.92), and
# Street View 5123 puts the band bottom at about 22.0-22.2 (DTD 21.90). So band 21.90-23.85 and a concrete coping
# 23.85-23.92 (facades.py), the same heights as DTD's.
Z_BAND_BOT, Z_BAND_TOP = 21.90, 23.85   # brick spandrel + terrace parapet band (Street View Nov 2024: one solid band)
# Arcade soffit / deck slab underside: raised from 22.45 so the band hangs no more than 0.3 m below it (review defect 7:
# the pano shows the band underside almost flush with the soffit). Still a Street View estimate.
Z_SOFFIT = 22.20
Z_BEAM_BOT, Z_BEAM_TOP = 25.95, 26.65
# Storefront line under the terrace: not visible to the lidar. Street View (Nov 2024, 5123 Margaret Morrison St pano,
# headings 105 and 152) shows glazed storefronts set back behind freestanding square piers: about 2.0 m behind the
# pier faces (1.2 m clear walk behind the piers). Estimated from the panos; the facade pass should confirm.
V_STORE = -564.85
# Piers: clusters of pier-height returns (z 24.4-25.9 and 19-22.6) in v -563.8..-562.7 at u 332.5-333, 336.5, 340,
# 343.5, 347, 350.5-351, 353.5-354, 357-358 -> a 3.55 m rhythm, centres below; 0.60 m wide.
PIERS = [332.80, 336.35, 339.90, 343.45, 347.00, 350.55, 354.10]
PIER_W = 0.60
# Street level (facade pass, Street View Nov 2024 pano "5123 Margaret Morrison St", heading 152, square onto the
# front; E is on the left; the upper piers cast onto the frame plane land within 0.3 m of the lidar ones): below the
# band only piers 0, 4 and 6 stand (u 332.8 / 347.0 / 354.1); the band spans the storefront between them, so the
# 19-22.6 "pier" returns at 336.5 / 340 / 343.5 / 350.5 are the band's underside and the
# shopfront.
LOW_PIERS = (0, 4, 6)
# E end: the terrace deck stops at the E wall (u 355.0-355.3), but the band and the beam run on to a full-height end
# pier (returns 19.7-26.6 at u 357.2-358.1; Street View heading 105 shows the brick end pier from the pavement to the
# beam). Behind it, u 355-357.3, a stair climbs from the street to the terrace (no returns at v -566..-564).
U_ENDPIER0, U_ENDPIER1 = 357.25, 358.10

# Roof equipment (returns > 31.7 inside the parapet, 144 points, p10/50/90 31.76/31.89/32.02):
# 0.25 m raster: the run is a narrow bar (high returns 31.8-32.1 at v -574.1..-573.3) in two pieces with a gap at
# u 342.5-345.4, and two short branches running S from it (u 339.0-339.8 and 349.6-350.4, to v -575.6, max 32.2/32.3).
DUCTS = [
    ("M_Duct_W", 335.00, 342.45, -574.10, -573.25, 31.95),   # u 335.1-342.4
    ("M_Duct_E", 345.40, 352.40, -574.10, -573.25, 31.95),   # u 345.4-352.3
    ("M_Branch_W", 339.00, 339.85, -575.60, -574.10, 32.15),  # returns 32.0-32.2 at u 339.0-339.8, v -575.5..-574.2
    ("M_Branch_E", 349.55, 350.40, -575.60, -574.10, 32.20),  # returns 32.0-32.3 at u 349.6-350.3, v -575.5..-574.5
]

# Not modelled (NOTES.md): the Delta Tau Delta link block W of u 332.5 (part of that hero), the E stair gap
# (u 355-359.5, low railings 21.8-23.0) and the E neighbour way/27591588 (roof 28.1-28.8 from u 359.6), the S alley
# (sparse 24.8-25.1 returns at v -582.1..-583.6: fence / rail), overhead wires along Margaret Morrison St.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = int((x - X0) / C)
    j = int((y - Y0) / C)
    i = min(max(i, 0), NX - 1)
    j = min(max(j, 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(ring, off=1.0):
    out = []
    for k in range(len(ring)):
        (u0, v0), (u1, v1) = ring[k], ring[(k + 1) % len(ring)]
        du, dv = (u1 - u0), (v1 - v0)
        L = math.hypot(du, dv)
        n = max(2, int(L / 0.5))
        nu, nv = dv / L, -du / L          # outward normal for a counter-clockwise ring
        for t in range(n + 1):
            out.append(dem_at(*G(u0 + du * t / n + off * nu, v0 + dv * t / n + off * nv)))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (the street pavement in front of the arcade).
_g = ring_ground([(U_W, V_S), (U_ENDPIER1, V_S), (U_ENDPIER1, V_FRONT), (U_W, V_FRONT)])
Z_GROUND_MIN = min(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),        # main block walls: red-brown brick (Street View Nov 2024),
                                                              # same as Delta Tau Delta / McGill / Margaret Morrison Apts
    "MAT_BrickBrown": ((0.30, 0.245, 0.215, 1), 0.9, 0.0),    # street frame (piers, band, beam, end pier): darker brown
                                                              # brick, the name Delta Tau Delta's facade pass uses
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.9, 0.0),    # flat roof: white membrane
    "MAT_Concrete": ((0.62, 0.61, 0.58, 1), 0.9, 0.0),        # terrace deck
    "MAT_MetalGrey": ((0.55, 0.56, 0.57, 1), 0.5, 0.6),       # rooftop duct run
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


def finish(name, bm, mats, z0, z1):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    coll.objects.link(ob)
    built.append((name, round(z0, 2), round(z1, 2)))
    return ob


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0):
    """Closed box over a grid-G rectangle."""
    bm = bmesh.new()
    corners = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    lo = [bm.verts.new((*G(u, v), z0)) for u, v in corners]
    hi = [bm.verts.new((*G(u, v), z1)) for u, v in corners]
    ft = bm.faces.new(hi)
    ft.material_index = top_mat
    fb = bm.faces.new(lo[::-1])
    fb.material_index = side_mat
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        f.material_index = side_mat
    return finish(name, bm, mats, z0, z1)


# ---- main block: grade to roof membrane ----
add_box("M_Body", U_W, U_E, V_S, V_N, Z_BASE, Z_ROOF, ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)

# ---- parapet + overhanging coping ring (four closed strips) ----
oW, oE, oN, oS = U_W - COP, U_E + COP, V_N + COP, V_S - COP
iW, iE, iN, iS = U_W + PAR_IN, U_E - PAR_IN, V_N - PAR_IN, V_S + PAR_IN
PM = ["MAT_BrickRed"]
add_box("M_Parapet_N", oW, oE, iN, oN, Z_ROOF, Z_PARAPET, PM)
add_box("M_Parapet_S", oW, oE, oS, iS, Z_ROOF, Z_PARAPET, PM)
add_box("M_Parapet_W", oW, iW, iS, iN, Z_ROOF, Z_PARAPET, PM)
add_box("M_Parapet_E", iE, oE, iS, iN, Z_ROOF, Z_PARAPET, PM)

# ---- street level: storefront enclosure under the terrace (set back behind the piers) ----
add_box("M_Store", U_W, U_E, V_N, V_STORE, Z_BASE, Z_SOFFIT, ["MAT_BrickRed"])
# terrace deck slab over the arcade (behind the band)
add_box("M_Deck", U_FRAME_W, U_E, V_N, V_BAND_IN, Z_SOFFIT, Z_DECK, ["MAT_BrickBrown", "MAT_Concrete"], top_mat=1)
# spandrel + terrace parapet band at the street edge, to the E end pier (across the stair head)
add_box("M_Band", U_FRAME_W, U_ENDPIER0, V_BAND_IN, V_FRONT, Z_BAND_BOT, Z_BAND_TOP, ["MAT_BrickBrown"])
# beam over the open frame, W wall line to the E end pier (stops at the end pier's W face: the pier caps it, so
# the two tops are no longer coplanar at 26.65; review defect 6)
add_box("M_Beam", U_FRAME_W, U_ENDPIER0, V_BAND_IN, V_FRONT, Z_BEAM_BOT, Z_BEAM_TOP, ["MAT_BrickBrown"])
# piers: street level (grade to the band) and terrace level (band to the beam)
for k, uc in enumerate(PIERS):
    u0, u1 = max(U_FRAME_W, uc - PIER_W / 2), uc + PIER_W / 2
    if k == 0:
        u0 = U_FRAME_W                 # pier 0 runs to DTD's end faces (review defect 2)
    if k in LOW_PIERS:
        add_box(f"M_Pier_{k}_Low", u0, u1, V_BAND_IN, V_FRONT, Z_BASE, Z_BAND_BOT, ["MAT_BrickBrown"])
    add_box(f"M_Pier_{k}_Up", u0, u1, V_BAND_IN, V_FRONT, Z_BAND_TOP, Z_BEAM_BOT, ["MAT_BrickBrown"])
# full-height E end pier
add_box("M_EndPier_E", U_ENDPIER0, U_ENDPIER1, V_BAND_IN, V_FRONT, Z_BASE, Z_BEAM_TOP, ["MAT_BrickBrown"])

# ---- roof equipment ----
for name, u0, u1, v0, v1, z1 in DUCTS:
    add_box(name, u0, u1, v0, v1, Z_ROOF, z1, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
