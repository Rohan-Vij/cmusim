# University Technology Development Center (UTDC), 4516 Henry St (OSM way/29094259) massing for CMU Sim.
# Re-runnable; rebuilds UTDC > UTDC_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/utdc.blend \
#       --python blender/reference/utdc/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/utdc/ref.json with
# src/fit.py (0.5 m max-z grids) and src/an.py (edge / level statistics); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.49 deg (CCW) from world (the Oakland street grid, same as fifth_4721):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       u runs east (towards S Craig St), v north (Winthrop St at the S end -> Henry St at the N end).
#       Every OSM edge is axis-aligned in G to < 0.05 m. The OSM outline (u -340.72..-324.92, v 123.80..172.83) sits
#       ~0.3 m E of the lidar building; the massing uses the lidar.
# Building: a five-storey former loft / light-industrial block (concrete frame behind painted masonry), now CMU's
#   University Technology Development Center. One plain rectangular volume 15.7 x 49.3 m, flat membrane roof
#   18.4 m above Winthrop St, no setbacks. Rooftop: one packaged HVAC unit with a U of ductwork round a small roof
#   court, plus a small unit north of it (Google Maps 3D, Dec 2026).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "utdc", "UTDC", "UTDC_MASSING"

TH = 5.49
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls (an.py edge p50 of per-1 m slice extremes of roof returns z 24-30; p10..p90 in brackets):
#   W (Utica Way) u -340.93 [-341.05..-340.74]; the W rim strip u -341.15..-341.00 still has 15 returns at 26.94,
#   so the wall face is taken at -341.05. E (gap to Craig Hall) u -325.35 [-325.52..-325.21], returns to -325.09
#   -> -325.20. S (Winthrop St) v 123.81 [123.63..123.95] -> 123.68. N (Henry St) v 172.97 [172.92..173.04] -> 173.05.
U_W, U_E, V_S, V_N = -341.05, -325.20, 123.68, 173.05
# Roof (membrane, 7770 returns): falls from the W wall to the E wall, steepest in the W third:
#   median z per 1 m strip u -341: 26.90, -340: 26.82, -339: 26.76, -338: 26.70, -337: 26.66, -336: 26.62,
#   -335: 26.60, then 26.54-26.58 to the E wall (no N-S fall: 4 m bands v 124-172 all 26.50-26.72).
#   Modelled as a flat roof at 26.58 plus a planar W wedge from 26.95 at the W wall to 26.58 at u -335.0.
Z_ROOF = 26.58
Z_ROOF_W, U_WEDGE = 26.95, -335.0
# Edges: W no parapet (the rise above is the roof fall; rim 26.94-26.95); E no parapet (rim 26.30-26.60:
#   gutter / edge flashing). S a low coping / upstand: 26.96-27.01 over v 123.6-124.0 (roof 26.75 behind it).
#   N a parapet: 27.37-27.42 (p50) over v 172.5-173.0, 0.55 m wide; roof 26.66-26.78 inside it.
S_COPE = (V_S, V_S + 0.40, 27.00)
N_PAR = (V_N - 0.55, V_N, 27.40)
# Rooftop (z 27-29, edge stats + 0.25 m max-z maps):
#   main packaged unit u -334.4..-330.4 (E rim returns to -330.29), v 150.6..160.4, top 28.80 (p50 28.78, p95 28.85)
#   duct U round a roof court (court u -337.7..-334.5, v 149..155.5 at roof level):
#     S leg v 147.05..148.95, u -339.5..-331.0, top 28.50 (p50 28.49)
#     W leg u -339.5..-337.75, v 147.05..155.5, top 28.50 (p50 28.51)
#     NW drop u -340.6..-337.6, v 154.0..155.5, top 28.30 (p50 28.28; ducts turning down)
#     N leg u -340.6..-334.5, v 155.5..157.0, top 28.55 (p50 28.55)
#   small unit u -337.2..-334.6, v 160.25..162.33, top 27.45 (p50 27.42)
#   pipe run on sleepers u -340.7..-337.5, v 159.5..159.8, top 27.80
UNITS = [("M_RoofUnit", -334.4, -330.4, 150.6, 160.4, 28.80),
         ("M_DuctS", -339.5, -331.0, 147.05, 148.95, 28.50),
         ("M_DuctW", -339.5, -337.75, 148.95, 155.5, 28.50),
         ("M_DuctNW", -340.6, -339.5, 154.0, 155.5, 28.30),
         ("M_DuctN", -340.6, -334.5, 155.5, 157.0, 28.55),
         ("M_RoofUnit2", -337.2, -334.6, 160.25, 162.33, 27.45),
         ("M_RoofPipe", -340.7, -337.5, 159.5, 159.8, 27.80)]
# Not modelled (NOTES.md): returns z 10.4-10.9 (2.5 m above the street) at v 175-180 along Henry St = parked
#   vans / trucks; tree crowns z 16-20 S of Winthrop St; the 4517 Utica Way neighbour W of the wall (u <= -342.5,
#   way/543159676, procedural) and its low E wing and Craig Hall E of the 3 m gap (u >= -322).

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
    "MAT_PaintedMasonry": ((0.86, 0.85, 0.81, 1), 0.85, 0.0),  # white / off-white painted masonry, S + N + E faces
    "MAT_RoofMembrane": ((0.48, 0.33, 0.24, 1), 0.85, 0.0),    # rust-brown weathered membrane (Maps top-down), shared name
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),       # rooftop unit and ducts (shared name)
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


# ---- body ----
BODY = rect(U_W, U_E, V_S, V_N)
z_ground = ground_min([G(u, v) for u, v in BODY]) - 1.0


def gz(u, v):
    x, y = G(u, v)
    i = min(max(int(round((x - X0) / C)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / C)), 0), NY - 1)
    return DZ[j * NX + i]


# Henry St main entrance (export pass, review defect 1; Street View Nov 2024 pano tY6oKs02jD4d7P-8bgMm5A): a square
# recessed portal ~4.2 m wide, grade to ~11.2, >= 1.5 m deep, doors at the back. Cut as a notch into the N end of the
# body under the roof (no roof cell changes). Floor = the lower of the street grades at the portal's two jambs.
PORTAL = (-334.5, -330.3, V_N - 1.80, 11.20)          # u0, u1, v_back, z_head
PORTAL_ZF = min(gz(PORTAL[0], V_N + 1.2), gz(PORTAL[1], V_N + 1.2))


def body_notched(name):
    """M_Body as one closed manifold mesh: the full box with the portal notch cut into its N wall (zf..zh)."""
    a, b, s, n = U_W, U_E, V_S, V_N
    uw, ue, nb, zh = PORTAL
    zf, zg, zr = PORTAL_ZF, z_ground, Z_ROOF
    pts = {"B0": (a, s, zg), "B1": (b, s, zg), "B2": (b, n, zg), "B3": (a, n, zg),
           "T0": (a, s, zr), "T1": (b, s, zr), "T2": (b, n, zr), "T3": (a, n, zr),
           "P2": (b, n, zf), "P3": (a, n, zf), "Q2": (b, n, zh), "Q3": (a, n, zh),
           "Ne0": (ue, n, zf), "Nw0": (uw, n, zf), "Ne1": (ue, n, zh), "Nw1": (uw, n, zh),
           "Ke0": (ue, nb, zf), "Kw0": (uw, nb, zf), "Ke1": (ue, nb, zh), "Kw1": (uw, nb, zh)}
    keys = list(pts)
    verts = [(*G(u, v), z) for u, v, z in pts.values()]
    ix = {k: i for i, k in enumerate(keys)}
    F = [  # (loop, slot) slot 0 wall, 1 top, 2 bottom
        (["B0", "B3", "B2", "B1"], 2), (["T0", "T1", "T2", "T3"], 1),
        (["B0", "B1", "T1", "T0"], 0),                                   # S
        (["B1", "B2", "P2", "Q2", "T2", "T1"], 0),                       # E
        (["B3", "B0", "T0", "T3", "Q3", "P3"], 0),                       # W
        (["B2", "B3", "P3", "Nw0", "Ne0", "P2"], 0),                     # N below the portal floor
        (["P2", "Ne0", "Ne1", "Q2"], 0), (["Nw0", "P3", "Q3", "Nw1"], 0),  # N beside the portal
        (["Q2", "Ne1", "Nw1", "Q3", "T3", "T2"], 0),                     # N above the portal
        (["Ne0", "Nw0", "Kw0", "Ke0"], 0),                               # portal floor
        (["Ne1", "Ke1", "Kw1", "Nw1"], 0),                               # portal soffit
        (["Ke0", "Kw0", "Kw1", "Ke1"], 0),                               # portal back wall
        (["Ne0", "Ke0", "Ke1", "Ne1"], 0), (["Nw0", "Nw1", "Kw1", "Kw0"], 0),  # portal jambs
    ]
    return add_mesh(name, verts, [[ix[k] for k in f] for f, _ in F],
                    ["MAT_PaintedMasonry", "MAT_RoofMembrane", "MAT_PaintedMasonry"], [m for _, m in F])


body_notched("M_Body")
# W third of the roof: planar fall from the W wall to u U_WEDGE (closed wedge sitting on the roof)
prism("M_RoofFallW", rect(U_W, U_WEDGE, V_S, V_N), Z_ROOF - 0.1, None, "MAT_PaintedMasonry", "MAT_RoofMembrane",
      ztop=lambda u, v: Z_ROOF_W + (Z_ROOF - Z_ROOF_W) * (u - U_W) / (U_WEDGE - U_W))
v0, v1, zt = S_COPE
prism("M_CopingS", rect(U_W, U_E, v0, v1), Z_ROOF - 0.1, zt, "MAT_PaintedMasonry", "MAT_PaintedMasonry")
v0, v1, zt = N_PAR
prism("M_ParapetN", rect(U_W, U_E, v0, v1), Z_ROOF - 0.1, zt, "MAT_PaintedMasonry", "MAT_PaintedMasonry")

# ---- rooftop ----
for nm, u0, u1, a0, a1, zt in UNITS:
    prism(nm, rect(u0, u1, a0, a1), Z_ROOF - 0.1, zt, "MAT_MetalPanel", "MAT_MetalPanel")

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
