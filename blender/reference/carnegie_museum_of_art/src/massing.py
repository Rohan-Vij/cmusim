"""Carnegie Museum of Art - Sarah Scaife Galleries (Edward Larrabee Barnes, 1974), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/carnegie_museum_of_art.blend \
        --python blender/reference/carnegie_museum_of_art/src/massing.py

Rebuilds CARNEGIE_MUSEUM_OF_ART > CARNEGIE_MUSEUM_OF_ART_MASSING and saves the .blend.  Not a CMU building.
Only OSM way/31899525 (the Scaife wing on Forbes Ave); the 1895/1907 Carnegie Institute (relation 16196638) that
it abuts on the west is out of scope (and outside the sim AOI).

Plan frame, TH = 18.5 deg (CCW from east): u runs ENE along Forbes Ave, v runs NNW (north = the Forbes front).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
Every line below is from the 2024 USGS 3DEP lidar (ref.json, extended west past the AOI edge by src/extend_ref.py).
The OSM outline is ~1.3 m too far north, ~2.4 m too far west on the sawtooth, and runs ~4 m into the Institute.

  M_Slab        one flat-roofed Larvikite block (roof 16.52) over the whole L: the west wing along Forbes
                (u -398.6..-355.5, v -24.4..sawtooth) and the main gallery block (u -363.6..-296.6, v -78.05..-4.1),
                minus four glazed corner bays.  The wing's Forbes face is a sawtooth: 4 teeth of 9.5 m, each
                slanting from v -7.0 (west) to v -4.45 (east), plus a flat 5.4 m stub at the Institute end.
  M_WingBase    the straight ground storey under the teeth (v -7.4..-4.45, roof 9.6): the teeth are the raised
                upper gallery floor only.
  M_Skylight_1..7   seven A-frame skylight monitors (solar panels on top), ridge along u, u -348.4..-305.0,
                half-width 2.8, peak 18.4-18.6, on 9.2-9.8 m centres (v -67.0 .. -9.6).
  M_Gallery_S   the copper-roofed gallery south of the Sculpture Court, u -393.1..-362.4 x v -78.25..-62.2,
                gable along u: ridge 18.97 at v -70.36, eaves 16.81 (S) / 16.88 (N).
  M_Bay_N / M_Bay_S   recessed glazed bays at u -355.5..-352.0 on the Forbes (v -14.5..-4.1) and south
                (v -78.05..-68.5) faces; sloped glass roof rising 0.35/m inward from 9.5 / 9.4.
  M_Bay_NE / M_Bay_SE   the same at the two east corners (u -302.0..-298.1), with a flat stone rim
  M_BayRim_NE / M_BayRim_SE   (u -298.1..-296.6, top 9.55) on the east face.
  M_RTU_*       rooftop mechanical units.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/carnegie_museum_of_art/ref.json"
SLUG_COLL = "CARNEGIE_MUSEUM_OF_ART"

TH = math.radians(18.5)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
ROOF = 16.55                     # flat roof membrane (lidar point median 16.45 wing .. 16.58 main; DSM bias)
WING_W, WING_S = -398.6, -24.4   # west end at the Institute wall, courtyard (Sculpture Court) north wall
MAIN_W, MAIN_E = -363.6, -296.6  # courtyard east wall, east face (parking side)
MAIN_N, MAIN_S = -4.1, -78.05    # Forbes face, south face
TOOTH_STEPS = [-355.5, -364.8, -374.2, -383.7, -393.2]  # east..west; each tooth rises west->east
TOOTH_LO, TOOTH_HI = -7.0, -4.45
STUB_V = -4.5                    # flat stub between the last step and the Institute
BASE_TOP = 9.6                   # ground storey roof in the tooth recesses (returns 9.5-9.97)
BAY_U = (-355.5, -352.0)         # the north and south recessed bays
BAY_N_IN, BAY_S_IN = -13.5, -68.5   # export pass: N bay ends at -13.5 (lidar 16.87 at v -14.2)
EBAY_U = (-302.0, -298.1)        # east corner bays (sloped glass), rim to MAIN_E
EBAY_N_IN, EBAY_S_IN = -14.0, -68.2
BAY_SLOPE = 0.35
RIM_TOP = 9.55
# facades pass (Street View Sep 2026 / Apr 2024): the stone mass is cantilevered over a recessed, glazed ground storey
# on Forbes (main block, u -352..-302) and on the east face (between the corner bays).  Soffit ~5 m above the Forbes
# sidewalk; the recess depth is a Street View estimate (2.4 m Forbes), and 1.5 m on the east = the BayRim depth.
SOFFIT = 8.0
REC_N, REC_E = 2.4, 1.5
# the copper gallery's stone mass is lifted the same way over a glazed, recessed south ground storey along its whole
# length (Street View Apr 2024, south lot): soffit ~7.7 m above the lot (-1.4), recess depth estimated 3.0 m.
GAL_SOFFIT, GAL_REC = 6.3, 3.0

SKY_U = (-348.4, -305.0)
SKYLIGHTS = [(-67.00, 2.80, 18.40), (-57.50, 2.85, 18.60), (-47.75, 2.85, 18.60), (-38.00, 2.85, 18.575),
             (-28.20, 2.85, 18.60), (-18.80, 2.65, 18.425), (-9.60, 2.75, 18.425)]  # (v centre, half-width, peak)

GAL = dict(u0=-393.1, u1=-362.4, v0=-78.25, v1=-62.2, ridge_v=-70.36, ridge=18.97)
GAL_SLOPE_S, GAL_SLOPE_N = 0.2737, 0.2555   # robust plane fits, med |r| 0.04 / 0.03

RTUS = [  # (name, u0, u1, v0, v1, top)
    ("M_RTU_1", -362.3, -357.0, -71.4, -68.6, 18.38),
    ("M_RTU_2", -357.2, -353.5, -34.4, -31.5, 17.65),
    ("M_RTU_3", -305.3, -301.8, -55.2, -52.8, 17.95),
    ("M_RTU_4", -327.6, -325.4, -33.6, -31.4, 18.42),
    ("M_RTU_5", -356.6, -354.6, -59.6, -57.5, 17.70),
    ("M_RTU_6", -327.8, -325.2, -16.1, -14.8, 17.98),
    ("M_RTU_7", -327.8, -325.2, -64.1, -62.9, 17.98),
    ("M_RTU_8", -352.7, -351.6, -49.0, -48.1, 17.85),
    ("M_RTU_9", -301.9, -301.0, -46.1, -45.5, 17.50),
]

MATS = {
    "MAT_Larvikite": (0.16, 0.12, 0.085, 1),      # Norwegian Larvikite cladding: mid-dark warm brown (review: Sep 2026 SV, Apr 2024 pano)
    "MAT_RoofMembrane": (0.30, 0.30, 0.30, 1),    # shared name
    "MAT_SolarPanel": (0.08, 0.11, 0.18, 1),      # shared name (panels over the skylight monitors)
    "MAT_CopperRoof": (0.36, 0.56, 0.50, 1),      # shared name, green patina
    "MAT_Glass": (0.15, 0.20, 0.24, 1),           # shared name
    "MAT_MetalGrey": (0.42, 0.44, 0.45, 1),       # shared name
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min_uv(pts_uv, buf=1.5):
    us, vs = [p[0] for p in pts_uv], [p[1] for p in pts_uv]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 24):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 24):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


def gz(ring):
    return ground_min_uv(ring) - 0.6


# export pass (review defect 3): the sim terrain ends at x = TERRAIN_EDGE_X (AOI -300 minus the 40 m pad).  West of it
# there is no ground to bury a base in, so a wall bottom there follows the DEM minus 0.3 instead of a deep flat base.
TERRAIN_EDGE_X = -340.0
SEG = 2.5          # max wall segment west of the edge, so the bottom follows the DEM


def dem_min_near(x, y, r=1):
    i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
    w = DZ[max(j - r, 0):min(j + r + 1, NY), max(i - r, 0):min(i + r + 1, NX)]
    return float(w.min())


def resample(ring):
    """split ring edges at the terrain edge (a 2 cm step) and into SEG pieces west of it; returns (u, v, west?)"""
    out = []
    n = len(ring)
    for k in range(n):
        (ua, va), (ub, vb) = ring[k], ring[(k + 1) % n]
        xa, xb = W(ua, va)[0], W(ub, vb)[0]
        L = math.hypot(ub - ua, vb - va)
        ts = {0.0}
        if (xa - TERRAIN_EDGE_X) * (xb - TERRAIN_EDGE_X) < 0:
            tc = (TERRAIN_EDGE_X - xa) / (xb - xa)
            e = 0.01 / L
            ts |= {max(tc - e, 0.0), min(tc + e, 1.0)}
        if min(xa, xb) < TERRAIN_EDGE_X:
            m = max(1, math.ceil(L / SEG))
            ts |= {i / m for i in range(m) if (xa + (xb - xa) * i / m) < TERRAIN_EDGE_X}
        for t in sorted(ts):
            if t < 1.0:
                u, v = ua + (ub - ua) * t, va + (vb - va) * t
                out.append((u, v, W(u, v)[0] < TERRAIN_EDGE_X))
    return out


def prism_dem(name, ring, z_deep, ztop, wall_mat, roof_mat):
    """prism whose bottom is z_deep inside the sim terrain and DEM - 0.3 west of the terrain edge"""
    ring = ccw(ring)
    pts = resample(ring)
    PLAN[name] = [W(u, v) for u, v, _ in pts]
    n = len(pts)
    z0 = [(dem_min_near(*W(u, v)) - 0.3) if west else z_deep for u, v, west in pts]
    vs = [(u, v, z) for (u, v, _), z in zip(pts, z0)] + [(u, v, ztop(u, v)) for u, v, _ in pts]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


# ------------------------------------------------------------------------------------------------ collections
parent = bpy.data.collections.get(SLUG_COLL)
if parent is None:
    parent = bpy.data.collections.new(SLUG_COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUG_COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUG_COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.3 if n in ("MAT_Glass", "MAT_SolarPanel") else 0.8


def mesh(name, verts_uvz, faces, wall_mat, roof_mat):
    """Closed solid from (u, v, z) verts and index faces; faces with normal z > 0.3 get roof_mat."""
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


PLAN = {}  # object name -> plan ring in world (x, y), dumped to src/_plan.json for iou_cells.py


def prism(name, ring, z0, ztop, wall_mat, roof_mat):
    """Vertical prism over a (u, v) ring; ztop(u, v) gives the top (flat or a plane)."""
    ring = ccw(ring)
    PLAN[name] = [W(u, v) for u, v in ring]
    n = len(ring)
    vs = [(u, v, z0) for u, v in ring] + [(u, v, ztop(u, v)) for u, v in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_Larvikite", roof_mat="MAT_RoofMembrane"):
    return prism(name, rect(u0, u1, v0, v1), z0, lambda u, v: z1, wall_mat, roof_mat)


def gable_u(name, u0, u1, v0, v1, z0, eave0, eave1, rv, ridge, wall_mat, roof_mat):
    """Gabled block, ridge along u at v = rv; eave0 at v0, eave1 at v1 (unequal slopes allowed)."""
    PLAN[name] = [W(u, v) for u, v in rect(u0, u1, v0, v1)]
    sec = [(v0, z0), (v1, z0), (v1, eave1), (rv, ridge), (v0, eave0)]
    vs = [(u0, a, z) for a, z in sec] + [(u1, a, z) for a, z in sec]
    n = 5
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


# ------------------------------------------------------------------------------------------------ main slab
bu0, bu1 = BAY_U
eu0, eu1 = EBAY_U
WB_S = TOOTH_LO - 0.4            # south line of the wing ground storey (M_WingBase) = north line of the slab's wing part
ring = [
    (WING_W, WING_S), (MAIN_W, WING_S), (MAIN_W, MAIN_S),
    (bu0, MAIN_S), (bu0, BAY_S_IN), (bu1, BAY_S_IN), (bu1, MAIN_S),
    (eu0, MAIN_S), (eu0, EBAY_S_IN), (MAIN_E - REC_E, EBAY_S_IN),
    (MAIN_E - REC_E, EBAY_N_IN), (eu0, EBAY_N_IN), (eu0, MAIN_N - REC_N),
    (bu1, MAIN_N - REC_N), (bu1, BAY_N_IN), (bu0, BAY_N_IN), (bu0, WB_S), (WING_W, WB_S),
]
slab = prism_dem("M_Slab", ring, gz(ring + [(bu0, TOOTH_HI), (WING_W, STUB_V)]), lambda u, v: ROOF,
                 "MAT_Larvikite", "MAT_RoofMembrane")
# export pass (review defect 3): the sawtooth upper floor is its own block standing on M_WingBase (z 9.6), so no
# tooth corner reaches below the straight ground storey ("legs" past the terrain edge).
teeth = [(bu0, WB_S), (bu0, TOOTH_HI)]
for a, b in zip(TOOTH_STEPS[:-1], TOOTH_STEPS[1:]):   # walking west: slant down to the step, then jump north
    teeth += [(b, TOOTH_LO), (b, TOOTH_HI if b != TOOTH_STEPS[-1] else STUB_V)]
teeth += [(WING_W, STUB_V), (WING_W, WB_S)]
prism("M_Slab_Teeth", teeth, BASE_TOP, lambda u, v: ROOF, "MAT_Larvikite", "MAT_RoofMembrane")

# the cantilevered stone mass over the recessed ground storey (Forbes and east faces)
box("M_Overhang_N", bu1, eu0, MAIN_N - REC_N, MAIN_N, SOFFIT, ROOF)
box("M_Overhang_E", MAIN_E - REC_E, MAIN_E, EBAY_S_IN, EBAY_N_IN, SOFFIT, ROOF)

# ground storey under the sawtooth: below z 9.6 the wing's Forbes face is straight at v -4.45 (lidar wall-face returns
# z 3.8-9.97 reach v -4.45 all along u -384..-356, while the 10-16 m returns follow the teeth), so the teeth are the
# raised upper gallery floor set back over a flat-roofed ground storey.
r = rect(WING_W, bu0, WB_S, TOOTH_HI)
prism_dem("M_WingBase", r, gz(r), lambda u, v: BASE_TOP, "MAT_Larvikite", "MAT_RoofMembrane")

# ------------------------------------------------------------------------------------------------ skylights
for k, (vc, hw, peak) in enumerate(SKYLIGHTS, 1):
    gable_u(f"M_Skylight_{k}", SKY_U[0], SKY_U[1], vc - hw, vc + hw, ROOF - 0.05, ROOF, ROOF, vc, peak,
            "MAT_MetalGrey", "MAT_SolarPanel")

# ------------------------------------------------------------------------------------------------ south gallery
g = GAL
gv0 = g["v0"] + GAL_REC                      # recessed glazed ground storey line
eave_s = g["ridge"] - GAL_SLOPE_S * (g["ridge_v"] - gv0)
eave_n = g["ridge"] - GAL_SLOPE_N * (g["v1"] - g["ridge_v"])
# export pass: two halves split at the ridge (each a planar copper slope) so the bottom can follow the DEM past the
# terrain edge (prism_dem); the shared ridge wall is interior.
gzg = gz(rect(g["u0"], g["u1"], g["v0"], g["v1"]))
prism_dem("M_Gallery_S", rect(g["u0"], g["u1"], gv0, g["ridge_v"]), gzg,
          lambda u, v: g["ridge"] - GAL_SLOPE_S * (g["ridge_v"] - v), "MAT_Larvikite", "MAT_CopperRoof")
prism_dem("M_Gallery_S_N", rect(g["u0"], g["u1"], g["ridge_v"], g["v1"]), gzg,
          lambda u, v: g["ridge"] - GAL_SLOPE_N * (v - g["ridge_v"]), "MAT_Larvikite", "MAT_CopperRoof")
# the cantilevered south slice of the gallery over the recess (same copper slope, eave 16.81 at v0)
prism("M_Gallery_S_Overhang", rect(g["u0"], g["u1"], g["v0"], gv0), GAL_SOFFIT,
      lambda u, v: g["ridge"] - GAL_SLOPE_S * (g["ridge_v"] - v), "MAT_Larvikite", "MAT_CopperRoof")

# ------------------------------------------------------------------------------------------------ glazed bays
def bay(name, u0, u1, v_out, v_in, z_out, wall="MAT_Larvikite"):
    r = rect(u0, u1, min(v_out, v_in), max(v_out, v_in))
    return prism(name, r, gz(r), lambda u, v: z_out + BAY_SLOPE * abs(v - v_out), wall, "MAT_Glass")


# facades pass: Street View shows the S, NE and SE bays as low Larvikite blocks (walls stone, roof sloped glass);
# only the Forbes bay between the wing and the main block reads as glass behind Serra's "Carnegie".
bay("M_Bay_N", bu0, bu1, MAIN_N, BAY_N_IN, 9.50, "MAT_Glass")
bay("M_Bay_S", bu0, bu1, MAIN_S, BAY_S_IN, 9.40)
bay("M_Bay_NE", eu0, eu1, MAIN_N, EBAY_N_IN, 9.50)
bay("M_Bay_SE", eu0, eu1, MAIN_S, EBAY_S_IN, 9.40)
for nm, v0, v1 in (("M_BayRim_NE", EBAY_N_IN, MAIN_N), ("M_BayRim_SE", MAIN_S, EBAY_S_IN)):
    r = rect(eu1, MAIN_E, v0, v1)
    box(nm, eu1, MAIN_E, v0, v1, gz(r), RIM_TOP)

# ------------------------------------------------------------------------------------------------ rooftop units
for nm, u0, u1, v0, v1, top in RTUS:
    box(nm, u0, u1, v0, v1, ROOF - 0.1, top, "MAT_MetalGrey", "MAT_MetalGrey")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} tris")
(Path(__file__).resolve().parent / "_plan.json").write_text(json.dumps(PLAN))
if __name__ != "__v__":      # facades.py execs this file and saves itself
    bpy.ops.wm.save_mainfile()
