# 4721 Fifth Avenue (OSM way/545283494) massing for CMU Sim.
# Re-runnable; rebuilds FIFTH_4721 > FIFTH_4721_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_4721.blend \
#       --python blender/reference/fifth_4721/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/fifth_4721/ref.json with
# src/fit.py (0.5 m max-z grids) and src/an.py (edge / level statistics); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.49 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs east (along Fifth Ave), v north (away from the street).
#       Every OSM edge is axis-aligned in G to < 0.05 m. The OSM outline sits 0.9 m W and 1.3 m N of the lidar
#       building on every side (same shift as the fifth_clyde / fifth_neville outlines); the massing uses the lidar.
# Building: built 1918 for the Winchester Thurston School, later the Cardinal Dearden Center (diocesan home for
# retired priests), bought by CMU 2012, renovated 2016-17 (GBBN Architects, Turner; LEED Gold) for University
# Communications & Marketing; 24,000 sq ft, three floors over a raised basement. Neo-classical: buff brick on a
# stone base, a tetrastyle portico with a pediment on Fifth Ave, a deep main cornice at the top of floor 2 and an
# attic storey (floor 3) above it on the front and east parts; the west-rear part stops at the main cornice, and a
# one-storey rear wing fills the NE corner.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "fifth_4721", "FIFTH_4721", "FIFTH_4721_MASSING"

TH = 5.49
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Wall planes (attic-storey roof edges, an.py edge p50 of per-0.5/1 m slice extremes, roof points z 17.8-19.5):
#   S (Fifth Ave) v 285.34 [285.16..285.55]; E u -26.88 [-26.99..-26.79]; W u -52.36 [-52.52..-52.30]
#   (sparser: Fifth Neville's E wing stands 6 m west); attic N face (E block) v 305.10 [305.00..305.13];
#   attic W face over the low W-rear roof u -42.41 [-45.25 (DSM smear)..-42.10]; attic N face over the low roof
#   v 292.96 [292.88..].
# Rear: N wall v 311.95 (one-storey NE wing roof edge 312.04 [311.92..312.14]; low W-rear cornice 312.65 sits
#   0.7 m out from it like the main cornice); the low W-rear block's E wall over the NE wing u -41.90 (its parapet
#   returns at u -42.5..-42.0, its cornice at -41.5..-41.0, z 15.0).
U_W, U_E, V_S, V_N = -52.36, -26.88, 285.32, 311.95
U_AW, V_AN, V_AS2 = -42.40, 305.10, 292.95          # attic: W face over the low roof, N face, low-roof S edge
U_LE = -41.90                                       # low W-rear block E wall (north of the attic)
# Main cornice: a continuous band, top 15.35-15.42 (p50 of 102 S / 196 E returns), projecting 0.75 m
#   (S line v 284.55 vs wall 285.32; E line u -26.10 vs wall -26.88; low W-rear N line 312.65 vs 311.95).
Z_CORN0, Z_CORN1, CORN_P = 14.80, 15.40, 0.75
# Roof levels: attic roof membrane 18.32 (p50 of 2854 returns, p5 18.24, p95 18.38); attic parapet top 18.78
#   (front p50, 160 returns 18.43-18.85; E / N / W rims 18.6-18.8), ~0.45 m wide.
#   Low W-rear roof (terrace with railings in the imagery) 14.61 (p50 of 1567); its parapet top 15.65 (rim 15.5-15.8).
#   NE one-storey wing: roof 11.02 at its S end (v 305.8-307.4) falling to 10.76 (v 307.5-311.8): a low-slope roof
#   draining north, no parapet.
Z_ROOF, Z_PAR, PAR_W = 18.32, 18.78, 0.45
Z_LOW, Z_LOWPAR, LOWPAR_W = 14.61, 15.65, 0.45
Z_NE_S, Z_NE_N = 11.10, 10.70
# Portico (pediment roof seen by the lidar, 390 returns): eaves 15.4 at u -45.70 [-45.80..-45.41] and
#   -35.19 [-35.35..-35.07], ridge 17.10 at u -40.40, front v 281.36 [281.23..281.55], back into the wall.
#   Entablature underside assumed 13.40 (Street View: the frieze + architrave are ~1.5 m under the eaves); the four
#   columns, porch and steps are the facade pass's.
PORT_U0, PORT_U1, PORT_V0 = -45.70, -35.19, 281.36
Z_PORT_EAVE, Z_PORT_RIDGE, Z_PORT_BOT = 15.40, 17.10, 13.40
# Rooftop units on the attic roof (fit.py fine grid, z 18-20.4):
#   sloped box (skylight / hatch housing) u -38.5..-34.8, v 292.6..296.4, 19.8 at its W side -> 18.9 at its E side
#   RTU u -32.6..-30.4, v 292.2..296.6, top 19.80
#   RTU u -37.6..-33.0, v 298.0..301.2, top 19.60 (bits to 20.4: fans)
#   RTU u -33.0..-30.4, v 299.4..302.6, top 19.60
#   duct curb u -38.0..-35.0, v 289.9..290.6, top 19.60
# Export pass (REVIEW.md defect 5, raw-point 0.5 m max-z map): RTU1 is really u -33.5..-31.5, v 291.5..296.5 (57 % of
#   the returns inside the old box were roof). A 0.5 m max-z map of the raw points splits the N block into RTU2
#   (u -37.5..-33.9, v 298.0..301.4, top 19.60, fans 20.4) and RTU3 (u -33.5..-31.0, v 298.5..302.5, top 19.75). A pipe /
#   conduit run on sleepers at 19.3-19.4 runs N-S at u -30.0..-29.5, v 292.0..302.5 (p50 of those bins is roof, so it
#   is narrow: modelled 0.25 m wide).
UNITS = [("M_RoofUnit1", -33.5, -31.5, 291.5, 296.5, 19.80),
         ("M_RoofUnit2", -37.5, -33.9, 298.0, 301.4, 19.60),
         ("M_RoofUnit3", -33.5, -31.0, 298.5, 302.5, 19.75),
         ("M_RoofDuct", -38.0, -35.0, 289.9, 290.6, 19.60),
         ("M_RoofPipe", -29.87, -29.62, 292.0, 302.5, 19.35)]
SKY = (-38.5, -34.8, 292.6, 296.4, 19.80, 18.90)
# One-storey rear shed north of the low W-rear block (bike storage / service, not in OSM): u -47.82 [-47.96..-47.64]
#   .. -40.92 [-40.98..-40.76], v 313.28 .. 316.68 [316.49..316.79], flat top 7.41 (p50 of 187, p5 7.29, p95 7.52).
SHED = (-47.82, -40.92, 313.28, 316.68, 7.41)

# Not modelled (NOTES.md): a 2.5 m strip of noisy returns z 6.3-8.0 W of the building (u -55.8..-53.0,
#   v 284-300) = shrubs / hedge between it and Fifth Neville; tree crowns over the front lawn (v 276-284) and at the NW
#   corner; the porch, steps and columns (facade pass).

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
    "MAT_BuffBrick": ((0.80, 0.71, 0.55, 1), 0.85, 0.0),     # buff / tan brick walls (Street View Apr 2023)
    "MAT_Limestone": ((0.78, 0.74, 0.66, 1), 0.8, 0.0),      # cornice, portico entablature + pediment (shared name)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),   # reflective (LEED) roof membrane, shared name
    "MAT_MetalRoof": ((0.46, 0.47, 0.48, 1), 0.6, 0.3),      # portico gable roof: grey standing seam (Maps 3D)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # rooftop units, shed (shared name)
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


def prism(name, ring_uv, z0, z1, wall, top, bottom=None, ztop=None):
    """closed vertical prism over a CCW ring in grid G; slots 0 walls, 1 top, 2 bottom.
    ztop(u, v) optionally gives a sloped (planar) top."""
    n = len(ring_uv)
    verts = [(*G(u, v), z0) for u, v in ring_uv] + \
            [(*G(u, v), ztop(u, v) if ztop else z1) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def inset(ring, d):
    """offset a CCW orthogonal ring inward by d (negative d = outward)."""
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


def ring_band(name, outer, inner, z0, z1, mat):
    """closed ring between two CCW rings with the same vertex count, z0 -> z1."""
    n = len(outer)
    V = ([(*G(u, v), z0) for u, v in outer] + [(*G(u, v), z1) for u, v in outer] +
         [(*G(u, v), z0) for u, v in inner] + [(*G(u, v), z1) for u, v in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])
    return add_mesh(name, V, F, [mat])


# ---- outlines (CCW, grid G) ----
# L outline at main-cornice level: everything except the one-storey NE wing
L_RING = [(U_W, V_S), (U_E, V_S), (U_E, V_AN), (U_LE, V_AN), (U_LE, V_N), (U_W, V_N)]
# attic storey (floor 3): front range full width + the E block back to v 305.10
A_RING = [(U_W, V_S), (U_E, V_S), (U_E, V_AN), (U_AW, V_AN), (U_AW, V_AS2), (U_W, V_AS2)]
# low W-rear block roof (its S and part of its E side run under the attic walls)
LOW_RING = rect(U_W, U_LE, V_AS2 - 0.5, V_N)
NE_RING = rect(U_LE - 0.3, U_E, V_AN - 0.3, V_N)

z_ground = ground_min([G(u, v) for u, v in L_RING]) - 1.0

prism("M_Body", L_RING, z_ground, Z_LOW, "MAT_BuffBrick", "MAT_RoofMembrane")
prism("M_Attic", A_RING, Z_LOW - 0.1, Z_ROOF, "MAT_BuffBrick", "MAT_RoofMembrane", "MAT_BuffBrick")
ring_band("M_AtticParapet", A_RING, inset(A_RING, PAR_W), Z_ROOF - 0.1, Z_PAR, "MAT_BuffBrick")
ring_band("M_LowParapet", LOW_RING, inset(LOW_RING, LOWPAR_W), Z_LOW - 0.1, Z_LOWPAR, "MAT_BuffBrick")
ring_band("M_Cornice", inset(L_RING, -CORN_P), inset(L_RING, 0.30), Z_CORN0, Z_CORN1, "MAT_Limestone")


def ne_top(u, v):
    t = (v - V_AN) / (V_N - V_AN)
    return Z_NE_S + (Z_NE_N - Z_NE_S) * max(0.0, min(1.0, t))


# wing roof: dark ribbed metal (Google 3D N / NE; REVIEW.md defect 4), not the light membrane of the attic roof
prism("M_NEWing", NE_RING, z_ground, None, "MAT_BuffBrick", "MAT_MetalRoof", ztop=ne_top)

# ---- portico: pediment roof volume (entablature + gable), columns etc. in the facade pass ----
pu_mid = 0.5 * (PORT_U0 + PORT_U1)
sec = [(PORT_U0, Z_PORT_BOT), (PORT_U1, Z_PORT_BOT), (PORT_U1, Z_PORT_EAVE), (pu_mid, Z_PORT_RIDGE),
       (PORT_U0, Z_PORT_EAVE)]
v_back = V_S + 0.4
Vp = [(*G(u, PORT_V0), z) for u, z in sec] + [(*G(u, v_back), z) for u, z in sec]
Fp = [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5]]
fm = [0, 0]
for i in range(5):
    j = (i + 1) % 5
    Fp.append([i, 5 + i, 5 + j, j])
    fm.append(1 if i in (2, 3) else 0)          # the two roof slopes
add_mesh("M_Portico", Vp, Fp, ["MAT_Limestone", "MAT_MetalRoof"], fm)

# ---- rooftop ----
for nm, u0, u1, v0, v1, zt in UNITS:
    prism(nm, rect(u0, u1, v0, v1), Z_ROOF - 0.1, zt, "MAT_MetalPanel", "MAT_MetalPanel")
su0, su1, sv0, sv1, szw, sze = SKY
prism("M_RoofHatch", rect(su0, su1, sv0, sv1), Z_ROOF - 0.1, None, "MAT_MetalPanel", "MAT_MetalPanel",
      ztop=lambda u, v: szw + (sze - szw) * (u - su0) / (su1 - su0))
hu0, hu1, hv0, hv1, hz = SHED
prism("M_RearShed", rect(hu0, hu1, V_N - 0.2, hv1), z_ground, hz, "MAT_MetalPanel", "MAT_MetalPanel")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps({k: v for k, v in r.items() if k != "worst_cells"}))
    print("WORST", json.dumps(r.get("worst_cells", [])[:25]))
    bpy.ops.wm.save_mainfile()
