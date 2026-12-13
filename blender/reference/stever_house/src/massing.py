# Stever House (1030 Morewood Ave, OSM way/27591700) massing for CMU Sim.
# Re-runnable; rebuilds STEVER_HOUSE > STEVER_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   blender -b blender/stever_house.blend --python blender/reference/stever_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/stever_house/ref.json with
# src/zgrid.py, src/prof.py, src/rotfit.py and src/lidar_probe.py; see NOTES.md.
# Frames (world: X east, Y north, Z = NAVD88 - 272):
#   M = main grid, rotated +2.2 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos. u runs east (toward
#       Morewood Ave), v north along the long bar. West/east faces fit at 2.05-2.31 deg (rotfit.py).
#   S = SE wing grid, rotated -12.2 deg (CW): the wing at the Morewood Ave corner follows the street (east wall fits
#       -11.8 deg, south wall -12.6 deg).
# Plan: a 5-storey red-brick bar (flat PVC roof 29.15, parapet 29.8) with a narrower north half (W face steps in
# 1.9 m at v 138.8), a brick stair tower at the SW corner (32.2 / parapet 32.9), a raised central block (33.1-33.4,
# monopitch up to the east) and a mechanical penthouse (37.3-37.6) on the roof, a skewed SE wing with 31.8 parapets
# and a steep Tudor gable (ridge 34.35, gable-end finial 35.6) facing Morewood Ave, a dark curtain-wall stair bay
# on the E face (parapet 30.8), and the main entrance between the wing and that bay: a one-storey white block (15.9),
# a glass-roofed vestibule with the storefront doors, and a flat canopy (16.25-16.85) in front of them.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "stever_house", "STEVER_HOUSE", "STEVER_HOUSE_MASSING"

TH_M, TH_S = 2.2, -12.2


def _w(th, u, v):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (u * c - v * s, u * s + v * c)


def M(u, v):
    return _w(TH_M, u, v)


def S(u, v):
    return _w(TH_S, u, v)


def rect(F, u0, u1, v0, v1):
    return [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]


# ---------------- measured lines ----------------
Z_ROOF = 29.15        # main PVC roof, p50 29.13-29.17 over the whole bar
Z_PARA = 29.80        # main parapet coping (W, E and N faces), 0.4-0.5 m band
PT = 0.45             # parapet thickness

# Main bar, south half (wider): W face u 234.3 (scanline first returns 234.1-234.8 for v 104-138.5),
# E face at the entrance court u 252.5 (v 123-128.5), S face v 107.0 west of the SE wing (u 242.5-245.4).
MS = (234.3, 252.5, 107.0, 138.8)
# North half: W face u 236.2 (v 139-162.5), E face u 254.85 (v 128-164), N face v 162.65 (u 236.2-242.3), recessed
# north entry v 160.9 -> 159.6 (u 242.6-246.8), NE block to v 164.25 (u 246.8-254.85).
MN = [(236.2, 128.5), (254.85, 128.5), (254.85, 164.25), (246.8, 164.25), (246.8, 159.6), (242.6, 160.9),
      (242.3, 162.65), (236.2, 162.65)]

V = []


def add_prism(name, ring, top, base="ground", mat="MAT_Brick", roofmat="MAT_RoofMembrane", **kw):
    """top: a number (flat roof) or a list of per-vertex z with kw topfaces = index lists (sloped roofs)"""
    V.append(dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
                  roofmat=roofmat, **kw))


def walls(name, F, u0, u1, v0, v1, z0, z1, t, sides="wens", mat="MAT_Brick"):
    """parapet / screen walls of thickness t inside the rectangle u0..u1 x v0..v1 on the given sides"""
    boxes = {"w": (u0, u0 + t, v0, v1), "e": (u1 - t, u1, v0, v1),
             "s": (u0, u1, v0, v0 + t), "n": (u0, u1, v1 - t, v1)}
    for k in sides:
        add_prism(f"{name}_{k.upper()}", rect(F, *boxes[k]), z1, base=z0, mat=mat, roofmat=mat)


def mono_u(name, F, u0, u1, v0, v1, z_at, base="ground", mat="MAT_Brick", roofmat="MAT_RoofMembrane"):
    """box whose flat roof slopes along u: z = z_at(u)"""
    add_prism(name, rect(F, u0, u1, v0, v1), [z_at(u0), z_at(u1), z_at(u1), z_at(u0)], base=base, mat=mat,
              roofmat=roofmat, topfaces=[(0, 1, 2, 3)])


def gable_u(name, F, u0, u1, v0, v1, eave, ridge, rv, base="ground", mat="MAT_Brick", roofmat="MAT_Slate"):
    """ridge along u at v = rv; gable ends at u0 / u1"""
    ring = [F(u0, v0), F(u1, v0), F(u1, rv), F(u1, v1), F(u0, v1), F(u0, rv)]
    add_prism(name, ring, [eave, eave, ridge, eave, eave, ridge], base=base, mat=mat, roofmat=roofmat,
              topfaces=[(0, 1, 2, 5), (5, 2, 3, 4)])


# ---- main bar ----
add_prism("M_Bar_S", rect(M, *MS), Z_ROOF)
add_prism("M_Bar_N", [M(u, v) for u, v in MN], Z_ROOF)
# parapets 29.8 (lidar 29.7-29.9 bands on the W, E and N edges)
walls("M_Para_S", M, MS[0], MS[1], 107.0, 138.8, Z_ROOF - 0.1, Z_PARA, PT, "w")
walls("M_Para_SE", M, MS[0], MS[1], 122.5, 128.5, Z_ROOF - 0.1, Z_PARA, PT, "e")
# review fix 1: the N-half W parapet starts at the step (v 138.35-138.8 is the step parapet below), not at v 128.5 --
# lidar is flat 29.17-29.21 on the S half's roof at u 236.2-236.65, v 128.5-138.3
walls("M_Para_N", M, 236.2, 254.85, 138.35, 162.65, Z_ROOF - 0.1, Z_PARA, PT, "w")
# parapet along the W step face (v 138.8, u 234.3-236.65): lidar 29.7-29.8 at v 138.0-138.5 (zgrid 233.5 238 136.5 141)
walls("M_Para_Step", M, 234.3, 236.65, 138.35, 138.8, Z_ROOF - 0.1, Z_PARA, PT, "n")
walls("M_Para_E", M, 236.2, 254.85, 133.8, 157.8, Z_ROOF - 0.1, Z_PARA, PT, "e")
walls("M_Para_NW", M, 236.2, 242.3, 128.5, 162.65, Z_ROOF - 0.1, Z_PARA, PT, "n")
# review fix 7: parapet on the NW block's E edge at the recessed N entry (raw lidar 29.7-29.8 at u 241-242,
# v 159.5-162.5; the roof there is 29.15). Placed on the 0.25 m raw-point grid: 29.6-29.8 at u 241.5-242.05,
# v 159.6-162.2 (zgrid.py 239.5 244 157.5 163.5 0.25), i.e. ~0.3 m W of the review's estimate
add_prism("M_Para_NWE_E", rect(M, 241.55, 242.05, 159.5, 162.65), Z_PARA, base=Z_ROOF - 0.1, roofmat="MAT_Brick")

# ---- SW brick stair tower: u 234.1-242.45, v 103.15-107.1, deck 32.2, parapet 32.88 ----
add_prism("M_SWTower", rect(M, 234.1, 242.45, 103.15, 107.1), 32.2)
walls("M_SWTower_Para", M, 234.1, 242.45, 103.15, 107.1, 32.1, 32.88, 0.5)
# brick wall from the tower to the raised block (u 241.4-242.45, v 107-110.8, 32.8)
add_prism("M_SWLink", rect(M, 241.4, 242.45, 107.0, 110.8), 32.8, base=Z_ROOF - 0.1, roofmat="MAT_Brick")

# ---- raised central block: u 241.35-248.4, v 110.75-127.8; monopitch 33.09 (W) -> 33.39 (E) ----
mono_u("M_Raised", M, 241.35, 248.4, 110.75, 127.8, lambda u: 33.09 + 0.043 * (u - 241.5), base=Z_ROOF - 0.1)
# ---- mechanical penthouse: u 241.4-248.35, v 127.8-134.2; 37.27 (W) -> 37.57 (E) ----
mono_u("M_Penthouse", M, 241.4, 248.35, 127.8, 134.2, lambda u: 37.27 + 0.043 * (u - 241.5), base=Z_ROOF - 0.1,
       mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

# ---- E stair bay (dark curtain wall): projects to u 256.6 over v 128.6-133.8; parapet ring 30.8 ----
add_prism("M_EBay", rect(M, 254.7, 256.6, 128.6, 133.8), Z_ROOF, mat="MAT_DarkPanel")
walls("M_EBay_Para", M, 250.5, 256.6, 128.4, 133.8, Z_ROOF - 0.1, 30.8, 0.6, mat="MAT_DarkPanel")
# ---- NE corner block parapet 30.8 (W side u 247.0, N side, E side v 160.5-164.25) ----
add_prism("M_NE_Para_W", rect(M, 247.0, 247.6, 158.4, 164.25), 30.8, base=Z_ROOF - 0.1, roofmat="MAT_Brick")
add_prism("M_NE_Para_N", rect(M, 247.0, 254.85, 163.65, 164.25), 30.8, base=Z_ROOF - 0.1, roofmat="MAT_Brick")
add_prism("M_NE_Para_E", rect(M, 254.25, 254.85, 160.5, 164.25), 30.8, base=Z_ROOF - 0.1, roofmat="MAT_Brick")

# ---- SE wing (frame S): walls u_s 211.4-217.95, v_s 163.15-181.4; roof 29.2 ----
Z_WING, Z_WPAR = 29.2, 31.8
add_prism("M_Wing", rect(S, 211.4, 217.95, 163.15, 181.4), Z_WING)
# tall brick parapets (screen walls) 31.8: S edge, W return, E edge (double band 31.0 inside / 31.8 outside)
add_prism("M_Wing_ParaS", rect(S, 211.4, 217.95, 163.15, 164.25), Z_WPAR, base=Z_WING - 0.1, roofmat="MAT_Brick")
add_prism("M_Wing_ParaW", rect(S, 211.4, 212.6, 164.25, 167.8), Z_WPAR, base=Z_WING - 0.1, roofmat="MAT_Brick")
add_prism("M_Wing_ParaE", rect(S, 216.95, 217.95, 164.25, 173.3), Z_WPAR, base=Z_WING - 0.1, roofmat="MAT_Brick")
add_prism("M_Wing_ParaE2", rect(S, 215.95, 216.95, 164.25, 173.3), 31.0, base=Z_WING - 0.1, roofmat="MAT_Brick")
# 3 m wide block at 31.8 west of the gable (u_s 211.9-215.0, v_s 174.0-181.6)
add_prism("M_Wing_Block", rect(S, 211.9, 215.0, 174.0, 181.6), Z_WPAR, base=Z_WING - 0.1)
# gable pavilion facing Morewood Ave: u_s 215.0-220.6, v_s 173.3-178.3, eaves 31.8, ridge 34.35 at v_s 175.8
gable_u("M_Gable", S, 215.0, 220.6, 173.3, 178.3, 31.8, 34.35, 175.8)
# east gable-end wall with raised peak (finial returns 35.3-35.7 over u_s 219.5-220.6)
gable_u("M_GableEnd", S, 219.8, 220.6, 173.3, 178.3, 32.4, 35.6, 175.8, roofmat="MAT_CastStone")
# north part of the pavilion: u_s 215.0-219.8, v_s 178.3-181.4, roof 29.2 inside a 31.8 parapet
add_prism("M_Pav_N", rect(S, 215.0, 219.8, 178.3, 181.4), Z_WING)
walls("M_Pav_N_Para", S, 215.0, 219.8, 178.3, 181.4, Z_WING - 0.1, Z_WPAR, 0.8, "en")

# ---- main entrance between the wing and the E bay (entrance fix, Dec 2026) ----
# Raw 2024 lidar, all classes, 0.5 m cells (zgrid.py 249 262 118 133 0.5): two flat roofs, not a slope.
#   low roof 15.8-15.9 over u 252.5-255.2, v 122.4-124.4 (the old 15.85 -> 16.85 slope was edge mixing with the canopy);
#   high canopy 16.7-16.9 over u 255.5-258.1, v 124.3-128.8 (not v 123.0-129.4: ground 12.9-13.0 at v 123-124.2);
#   no returns at all over u 252.5-255.5, v 125.5-128.5 (12 cells at 2-4 points / cell elsewhere) = a glazed roof.
# Street View Sep 2023 (Morewood Ave, headings 262-268, and from the SE at 315): a one-storey white block with a tan
# band over dark double doors (the low roof), and a glass storefront with the main doors under a thick tan canopy
# fascia with downlights, between that block and the white S pier of the stair bay (sign on the pier). The doors sit
# about 1.5-2 m behind the fascia, near the pier's face; the door sills are at grade (lidar ground 12.85-12.95, no step).
WING_N = lambda u: 122.46 - (u - 252.48) * (1.43 / 5.52)   # wing N face: M(252.48, 122.46) -> M(258.0, 121.03)
U_PORCH, U_STORE, V_SPLIT = 255.25, 256.0, 124.35
add_prism("M_Porch", [M(252.45, WING_N(252.45)), M(U_PORCH, WING_N(U_PORCH)), M(U_PORCH, V_SPLIT), M(252.45, V_SPLIT)],
          15.9, mat="MAT_WhitePanel")
add_prism("M_Vestibule", rect(M, 252.45, U_STORE, V_SPLIT, 128.55), 16.25, mat="MAT_DarkPanel",
          roofmat="MAT_GlassDark")
add_prism("M_Canopy", rect(M, 255.5, 258.1, V_SPLIT, 128.75), 16.85, base=16.25, mat="MAT_CastStone",
          roofmat="MAT_RoofMembrane")

# =====================================================================================================
# Build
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
    "MAT_Brick": ((0.50, 0.22, 0.16, 1), 0.85, 0.0),          # red-brown brick, all elevations (Street View 2023)
    "MAT_RoofMembrane": ((0.80, 0.80, 0.78, 1), 0.85, 0.0),   # white Energy Star PVC roof (CMU green-building page)
    "MAT_MetalPanel": ((0.62, 0.63, 0.64, 1), 0.4, 0.6),      # penthouse, canopy
    "MAT_DarkPanel": ((0.10, 0.11, 0.12, 1), 0.35, 0.5),      # dark curtain-wall stair bay on the E face
    "MAT_Slate": ((0.24, 0.25, 0.27, 1), 0.7, 0.0),           # steep gable roof (dark)
    "MAT_CastStone": ((0.80, 0.76, 0.68, 1), 0.8, 0.0),       # gable coping / finial
    "MAT_WhitePanel": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),     # entrance porch (same as facades.py)
    "MAT_GlassDark": ((0.09, 0.11, 0.13, 1), 0.06, 0.3),     # glazed roof of the entrance vestibule (as facades.py)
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


def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def finish(name, bm, mats, z0, ztop):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(ztop, 2)
    coll.objects.link(ob)
    return ob


built = []
for vol in V:
    ring = list(vol["poly"])
    n = len(ring)
    tops = vol["top"] if isinstance(vol["top"], list) else [float(vol["top"])] * n
    topfaces = vol.get("topfaces") or [tuple(range(n))]
    if signed_area(ring) < 0:                     # make CCW; remap per-vertex tops and top faces
        ring = ring[::-1]
        tops = tops[::-1]
        topfaces = [tuple(n - 1 - i for i in f)[::-1] for f in topfaces]
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z)) for (x, y), z in zip(ring, tops)]
    bm.faces.new(bot[::-1])
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    for f in topfaces:
        bm.faces.new([top[i] for i in f]).material_index = mats.index(vol["roofmat"])
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    finish(vol["name"], bm, mats, z0, max(tops))
    built.append((vol["name"], round(z0, 2), round(max(tops), 2)))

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
