# Neville Apartments (617 N Neville St / OSM way/545283419) massing for CMU Sim.
# Re-runnable; rebuilds NEVILLE_APARTMENTS > NEVILLE_APARTMENTS_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/neville_apartments.blend \
#       --python blender/reference/neville_apartments/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/neville_apartments/ref.json with
# src/xsec.py, src/ugrid.py, src/hgrid.py, src/roofplane.py and src/topimg.py (TH = 5.71); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.71 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the building (east = larger u, away from N Neville St),
#       v across it (north = larger v). Every OSM edge is axis-aligned in G (same grid as the fifth_neville hero).
# Building: CMU housing, 2 storeys, 8 three-person apartments. Red-brick block with a Prairie-style front to N Neville
# St (west): a 2 m projecting NW bay, a recessed entrance with a small green-metal canopy, and green standing-seam
# hipped "crown" roofs with ~1 m eaves that wrap the W front and return ~6 m along the N and S faces. Behind the
# crowns the roof is a flat membrane falling 4.2 % to the east, with a low brick parapet on the N and S faces.
# A narrow rear bay on the E face; a glass skylight on a curb mid-roof.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "neville_apartments", "NEVILLE_APARTMENTS", "NEVILLE_APARTMENTS_MASSING"

TH = 5.71
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Flat roof (roofplane.py, least squares on 1727 raw points, u -123..-101.5, v 281.5..294, skylight excluded):
#   z = 8.738 - 0.04198 u - 0.00123 v, rms 0.039 -> falls 4.2 % to the E, level across v (the v term varies by
#   only 0.02 m over the 15.4 m width, so it is folded into the constant at v 287.6: 8.738 - 0.354 = 8.384).
#   13.66 at the W wall, 13.41 at the crown ends (u -119.4), 12.61 at the E bay face. The interiors of both crowns
#   (u -127..-120) sit on the same plane (13.6-13.7).
ROOF_A, ROOF_B = 8.384, -0.04198

# Walls. N/S/E are the parapet / roof edges (no overhang there):
#   S parapet outer edge v 279.90 (points start at v 280.0, top 13.86-13.91, roof inside 13.0-13.4),
#   N v 295.30 (parapet p90 13.83-13.90 at v 294.5-295.0, wall-face returns 7.2-12.5 at v 295.0-295.25),
#   E corners u -102.10 (roof 12.56-12.63 ends at -102.25 for v 280.5-283 and 292-294.5),
#   E bay u -100.60 for v 283.8..291.4 (roof 12.51-12.69 to u -100.75; v extent from the u -101.6..-100.7 band).
# W walls sit under the green crowns, so they are taken 1.00 m inside the measured eave lines (the N and S crown
#   eaves are 0.95-1.10 m outside the parapet walls above): S section eave u -126.40 -> wall -125.45; NW bay eave
#   -128.35 -> wall -127.40; NW bay S eave v 288.35 -> recess wall v 289.30.
WS, WN, WE, WE_BAY = 279.90, 295.30, -102.10, -100.60
BAY_V0, BAY_V1 = 283.80, 291.40
W_SSEC, W_NWBAY, V_RECESS = -125.45, -127.40, 289.30

# Green hipped crowns (xsec.py across each eave): eave edge z 13.62-13.70, slope up to a flat top at z 15.03
#   (p50 15.02-15.05 on all four runs), top 0.4-0.6 m wide, then a drop to the flat roof inside.
#   Runs: S eave v 278.95 -> top 280.55 (rise/run 0.88); S-section W eave u -126.4 -> top -124.75 (0.81);
#   NW bay W eave -128.35 -> top -127.0 (0.96); N eave v 296.4 -> top 294.75 (0.82).
#   The N and S returns end at u -119.4 (15.0-15.1 up to -119.5, 13.5-13.9 parapet from -119.25 east).
CROWN = dict(over=1.00, top_out=-0.60, top_in=-1.10, z_eave=13.64, z_fascia=13.40, z_top=15.03, u_end=-119.40)

# N/S parapets east of the crowns (roofplane.py profiles, max per 1 m): 13.86-13.98 for u -119..-111,
#   13.38-13.51 for u -110..-103; the step is at u -110.5. No parapet on the E face (roof edge 12.6).
PARAPET = dict(t=0.35, z_hi=13.88, z_lo=13.45, u_step=-110.50)

# Skylight curb (ugrid.py 0.5 m): no returns (glass) over u -111.0..-108.5, v 286.0..289.5, ringed by 13.5-13.7.
SKY = dict(u0=-111.20, u1=-108.40, v0=285.80, v1=289.80, top=13.65)

# Three brick stacks (ugrid.py 0.5 m max, z 11-20): tops 13.7-13.9 over u -103.6..-102.1 / v 281.9..283.3 (SE),
#   u -103.1..-102.1 / v 291.9..293.2 (NE), u -105.6..-104.5 / v 286.9..288.4 (mid, the worst roof cell before).
STACKS = [("SE", -103.60, -102.10, 281.90, 283.30, 13.90), ("NE", -103.10, -102.10, 291.90, 293.20, 13.85),
          ("Mid", -105.60, -104.50, 286.90, 288.40, 13.90)]

# Not modelled here (lidar-checked; for the facade pass): an E-face stair/rail falling 9.0 -> 7.4 at
# u -101.5, v 291.5..293.3; the backyard brick wall (top 7.8-7.9) along v 296.8 (u -121.8..-96.1) and u -97.6
# (v 279..297); the entrance canopy in the recess (under the crown eaves, no clear returns); a box truck parked
# S of the building (z 9.0, u -112..-106, v 275-277.5); trees W of the front (u -136..-129, z 10-16.6).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def roof_z(u):
    return ROOF_A + ROOF_B * u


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
    "MAT_BrickRed": ((0.42, 0.19, 0.13, 1), 0.9, 0.0),         # walls, parapets: red-orange brick (Street View 2025)
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),  # flat roof: dark membrane (Google 3D top-down)
    "MAT_MetalRoofGreen": ((0.20, 0.36, 0.28, 1), 0.5, 0.3),    # hipped crowns: green standing-seam metal
    "MAT_Soffit": ((0.30, 0.22, 0.17, 1), 0.85, 0.0),           # crown soffits: dark brown-painted wood
    "MAT_GlassSkylight": ((0.35, 0.42, 0.45, 1), 0.1, 0.0),     # skylight glazing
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
    """Vertical prism over a G-frame polygon (any winding, may be concave) from z0 up to ztop(u) (a plane or const)."""
    zt = ztop if callable(ztop) else (lambda u, _z=ztop: _z)
    n = len(poly)
    verts = [(*G(u, v), z0) for u, v in poly] + [(*G(u, v), zt(u)) for u, v in poly]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [bottom_mat, top_mat]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(side_mat)
    return add_mesh(name, verts, faces, mats, fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ---- main brick body: one closed prism (main block + NW bay + E bay), top on the roof plane ----
BODY = [(W_SSEC, WS), (WE, WS), (WE, BAY_V0), (WE_BAY, BAY_V0), (WE_BAY, BAY_V1), (WE, BAY_V1), (WE, WN),
        (W_NWBAY, WN), (W_NWBAY, V_RECESS), (W_SSEC, V_RECESS)]
z_ground = ground_min(BODY) - 0.5
add_block("M_Body", BODY, z_ground, roof_z, ["MAT_BrickRed", "MAT_RoofMembraneDark"], top_mat=1)

# ---- N / S parapets east of the crowns (inside the wall line, 0.05 m down into the body) ----
P = PARAPET
for side, (v0, v1) in (("S", (WS, WS + P["t"])), ("N", (WN - P["t"], WN))):
    add_block(f"M_Parapet_{side}_W", rect(CROWN["u_end"] - 0.3, P["u_step"], v0, v1), roof_z(CROWN["u_end"]) - 0.3,
              P["z_hi"], ["MAT_BrickRed"])
    add_block(f"M_Parapet_{side}_E", rect(P["u_step"], WE, v0, v1), roof_z(P["u_step"]) - 0.3, P["z_lo"],
              ["MAT_BrickRed"])

# ---- skylight curb ----
S = SKY
add_block("M_Skylight", rect(S["u0"], S["u1"], S["v0"], S["v1"]), roof_z(S["u1"]) - 0.1, S["top"],
          ["MAT_BrickRed", "MAT_GlassSkylight"], top_mat=1)

for nm, u0, u1, v0, v1, top in STACKS:
    add_block(f"M_Stack_{nm}", rect(u0, u1, v0, v1), roof_z(u1) - 0.1, top, ["MAT_BrickRed"])


# ---- green hipped crowns: one swept section along the W front and its N / S returns ----
def offset_path(path, d):
    """Offset an open G polyline by d to the LEFT of travel (miter joins)."""
    out = []
    n = len(path)
    nl = []
    for i in range(n - 1):
        du, dv = path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1]
        L = math.hypot(du, dv)
        nl.append((-dv / L, du / L))
    for i, (u, v) in enumerate(path):
        if i == 0:
            a = nl[0]
            out.append((u + d * a[0], v + d * a[1]))
        elif i == n - 1:
            a = nl[-1]
            out.append((u + d * a[0], v + d * a[1]))
        else:
            a, b = nl[i - 1], nl[i]
            k = 1 + a[0] * b[0] + a[1] * b[1]
            out.append((u + d * (a[0] + b[0]) / k, v + d * (a[1] + b[1]) / k))
    return out


# Wall path with the building on the RIGHT, so the outside is on the LEFT (positive offset = outward).
CR = CROWN
PATH = [(CR["u_end"], WS), (W_SSEC, WS), (W_SSEC, V_RECESS), (W_NWBAY, V_RECESS), (W_NWBAY, WN), (CR["u_end"], WN)]
# section (offset, z), closed loop: fascia bottom, eave, top outer, top inner, inner bottom
SEC = [(CR["over"], CR["z_fascia"]), (CR["over"], CR["z_eave"]), (CR["top_out"], CR["z_top"]),
       (CR["top_in"], CR["z_top"]), (CR["top_in"], CR["z_fascia"])]
SEC_MAT = [0, 0, 0, 0, 1]     # edge k -> k+1: fascia, slope, top, inner face (all metal), soffit
rings = [offset_path(PATH, d) for d, _ in SEC]
ns, npth = len(SEC), len(PATH)
verts, faces, fm = [], [], []
for i in range(npth):
    for k in range(ns):
        u, v = rings[k][i]
        verts.append((*G(u, v), SEC[k][1]))
for i in range(npth - 1):
    for k in range(ns):
        k2 = (k + 1) % ns
        faces.append([i * ns + k, i * ns + k2, (i + 1) * ns + k2, (i + 1) * ns + k])
        fm.append(SEC_MAT[k])
faces.append(list(range(ns)))                                       # end caps (convex section)
faces.append(list(range((npth - 1) * ns, npth * ns)))
fm += [0, 0]
add_mesh("M_Crown", verts, faces, ["MAT_MetalRoofGreen", "MAT_Soffit"], fm)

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
