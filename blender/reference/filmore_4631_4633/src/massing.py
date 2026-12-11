# 4631-4633 Filmore St. (OSM way/543159689) massing for CMU Sim.
# Re-runnable; rebuilds FILMORE_4631_4633 > FILMORE_4631_4633_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/filmore_4631_4633.blend \
#       --python blender/reference/filmore_4631_4633/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/filmore_4631_4633/ref.json
# (src/_pts.npy; src/grid.py prints height grids in G, src/edges.py finds roof edges per strip, src/fits.py fits roof
# planes, src/resid.py maps the residual against the two main roofs). NOTES.md has the tables.
# Frame:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +6.08 deg CCW from world (the OSM outline edges):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = east (along Filmore St), +v = north (away from the street: the street front faces -v).
# Building: a CMU-owned pair of 1999 frame townhouses on the N side of Filmore St, on a slope falling east. Two units
# of the same design, the E one (4633, pale grey siding) set 1.77 m further back (north) and 1.03 m lower than the
# W one (4631, cream siding). Each unit: a shallow (18 deg) gable roof with the ridge parallel to the street (ridge
# off-centre: 5.8 m to the front eave, 5.1 m to the rear eave), a 3-storey front bay on the E part of the front
# that projects ~0.55 m and carries a small front gable (24 deg), a recessed entry strip on the W part, a full-width
# shed-roofed front porch over a street-level garage / basement, grey asphalt-shingle roofs.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "filmore_4631_4633", "FILMORE_4631_4633", "FILMORE_4631_4633_MASSING"

TH = 6.08
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
T_ROOF = 0.22        # roof slab / fascia depth
PARTY_U = -149.85    # party wall: last W-roof returns at u -149.72, first E-roof returns at -149.97 (1.03 m step)

# W unit (4631). Roof planes (fits.py, 267 / 314 returns, med |res| 0.022 / 0.015; u terms < 0.004 / m, dropped):
#   S slope z = -13.384 + 0.3259 v (18.1 deg), N slope z = 35.767 - 0.3316 v -> ridge v 74.755, z 10.979.
W_S = (-13.384, 0.3259)
W_N = (35.767, -0.3316)
# Eaves (edges.py, first returns per 0.25 m strip): rake W u -155.95; front eave of the entry strip v 69.55
#   (u -155.95..-154.35), of the bay v 69.00 (u -154.35..-149.85); rear eave v 79.85 (uniform).
# Walls 0.2 m inside the rake, 0.35 m inside the front eaves (porch-roof returns run in to v 69.5-69.9 under the
#   entry eave), 0.3 m inside the rear eave.
# Export pass (review defect 1): the split moved from -154.35 to -154.00. Street View pano V3QE... (head-on) gives an
#   entry / bay width ratio of 0.48 (model was 0.31; the 4633 control matched), and a bay symmetric about the lidar
#   front-gable peak (u -151.95) from the party line starts at -154.05. The lidar eave split (-154.45..-154.2) sits
#   under the 0.15 m rake overhang, so it was ambiguous.
W_RAKE_U, W_SPLIT_U = -155.95, -154.00
W_EAVE_ENTRY_V, W_EAVE_BAY_V, W_EAVE_N_V = 69.55, 69.00, 79.85
W_WALL_U0 = -155.75
W_WALL_ENTRY_V, W_WALL_BAY_V, W_WALL_N_V = 69.90, 69.35, 79.55
# Front gable over the bay (resid.py: +0.70 m peak at u -151.9 on the eave line, horizontal ridge dies into the main
#   S slope at v ~71.3): peak 9.88, eaves at the bay eave height. Facade pass: Street View (Nov 2024, head-on from the
#   street and from the SE) shows the gable spanning the whole bay, so its rakes now run from the bay's W corner
#   (-0.15 overhang) to the party line; the lidar's ~0.4-0.5 /m sides come from the sparse first returns at the
#   rake ends (max residual 0.24 at u -153.4, 0.03 at -150.6). W_FG_U / W_FG_SLOPE are no longer used.
W_FG_U, W_FG_Z, W_FG_SLOPE, W_FG_FRONT_V = -151.95, 9.88, 0.50, 68.95
# Rear canopy (edges.py / raw points): a band of returns 0.9 m below the main N plane, z 8.42 at v 79.95 to 8.03 at
#   v 80.65, u -155.45..-150.45, with open returns at z 5.2-5.9 and 3.0-3.5 below it: a roofed rear balcony.
W_CAN = (-155.45, -150.45, W_WALL_N_V, 80.65, 8.42, 8.00)
# Porch (fits.py on z 2.6-4.8): shed roof z = -23.233 + 0.3921 v from the front edge v 66.95 (z 3.02) up to the
#   walls; u -156.10..PARTY_U. Garage / basement level under it (Street View Nov 2024: garage door under the porch
#   deck, steps up on the W side); porch floor ~0.6 (2.4 m posts).
W_PORCH = (-156.10, PARTY_U, 66.95, W_WALL_ENTRY_V, (-23.233, 0.3921))
W_PORCH_FLOOR = 0.60
# W side lean-to (raw points W of the W wall, 116 returns, med |res| 0.031): z = 42.041 + 0.2681 u + 0.0309 v, i.e.
#   ~15 deg falling W, from 2.65 at the wall to 1.78 at u -159.0; returns u -159.0..-156.2, v 74.3..79.0. Ground
#   there -0.7..-0.9, so its eave is ~2.6 m up. Enclosure unknown (trees hide it in Google 3D): modelled as a roof
#   slab only.
W_LEANTO = (-159.00, W_WALL_U0, 74.30, 79.00, (42.041, 0.2681, 0.0309))
# W side chimney chase (raw points through the lean-to): a stepped box on the W wall, v 75.3..76.8: the outer step
#   u -157.0..-156.5 tops at 5.4, the inner chase u -156.5..-155.95 at 8.3 (under the rake overhang).
W_CHASE_LOW = (-157.00, W_WALL_U0 + 0.05, 75.30, 76.80, 5.40)
W_CHASE_HIGH = (-156.50, W_WALL_U0 + 0.05, 75.30, 76.80, 8.30)

# E unit (4633). Roof planes (fits.py, 267 / 285 returns, med |res| 0.019 / 0.013):
#   S slope z = -14.787 + 0.3232 v, N slope z = 35.031 - 0.3278 v -> ridge v 76.525, z 9.946.
E_S = (-14.787, 0.3232)
E_N = (35.031, -0.3278)
# Eaves: rake E u -144.20; front eave of the entry strip v 71.35 (u PARTY..-148.0), of the bay v 70.70
#   (u -148.0..-144.2); rear eave v 81.60.
E_RAKE_U, E_SPLIT_U = -144.20, -148.00
E_EAVE_ENTRY_V, E_EAVE_BAY_V, E_EAVE_N_V = 71.35, 70.70, 81.60
E_WALL_U1 = -144.45
E_WALL_ENTRY_V, E_WALL_BAY_V, E_WALL_N_V = 71.70, 71.05, 81.30
# Front gable over the bay (resid.py: +0.73 m peak at u -146.3 on the eave line, dies at v ~72.8).
E_FG_U, E_FG_Z, E_FG_SLOPE, E_FG_FRONT_V = -146.30, 8.83, 0.50, 70.65
# Porch: shed roof z = -23.552 + 0.3727 v from v 68.85 (z 2.11) to the walls; u PARTY..-144.20; floor ~-0.45.
E_PORCH = (PARTY_U, -144.20, 68.85, E_WALL_ENTRY_V, (-23.552, 0.3727))
E_PORCH_FLOOR = -0.45


def plane(p, v):
    return p[0] + p[1] * v


def ridge(ps, pn):
    v = (pn[0] - ps[0]) / (ps[1] - pn[1])
    return v, plane(ps, v)


# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int(round((x - X0) / C)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / C)), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(u0, u1, v0, v1, off=1.5):
    out = []
    for k in range(41):
        t = k / 40
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * t), (u1 + off, v0 + (v1 - v0) * t),
                       (u0 + (u1 - u0) * t, v0 - off), (u0 + (u1 - u0) * t, v1 + off)):
            out.append(dem_at(*G(u, v)))
    return out


_gw = ring_ground(W_WALL_U0, PARTY_U, W_PORCH[2], W_WALL_N_V)
_ge = ring_ground(PARTY_U, E_WALL_U1, E_PORCH[2], E_WALL_N_V)
Z_BASE_W = round(min(_gw) - 0.3, 2)
Z_BASE_E = round(min(_ge) - 0.3, 2)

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

# Shared names / values with the other heroes so the runtime shares them.
MATS = {
    "MAT_SidingCream": ((0.80, 0.76, 0.64, 1), 0.85, 0.0),   # 4631 (W unit): cream vinyl lap siding (Street View 2024)
    "MAT_SidingWhite": ((0.80, 0.80, 0.77, 1), 0.8, 0.0),    # 4633 (E unit): pale grey-white lap siding (Google 3D)
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),   # all roofs: grey asphalt shingle (Google top-down)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),      # fascias, rakes, soffits, porch-roof edges
    "MAT_Concrete": ((0.62, 0.61, 0.58, 1), 0.9, 0.0),       # garage / basement storey under the porches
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
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zs = [v.co.z for v in bm.verts]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def P(u, v, z):
    return (*G(u, v), z)


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mi=0, side_mi=0):
    bm = bmesh.new()
    lo = [bm.verts.new(P(u, v, z0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    hi = [bm.verts.new(P(u, v, z1)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    bm.faces.new(hi).material_index = top_mi
    bm.faces.new(lo[::-1]).material_index = side_mi
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]]).material_index = side_mi
    return finish(name, bm, mats)


def prism(name, section, axis, a0, a1, mats, mat_of_edge, cap_mi=0):
    """Closed prism: `section` is a list of (s, z) across the extrusion axis; extruded along `axis` ('u' or 'v')
    from a0 to a1. mat_of_edge[i] = material index of the side face from section[i] to section[i+1]; the two
    end caps take cap_mi."""
    bm = bmesh.new()

    def pt(s, z, a):
        return P(a, s, z) if axis == "u" else P(s, a, z)

    r0 = [bm.verts.new(pt(s, z, a0)) for s, z in section]
    r1 = [bm.verts.new(pt(s, z, a1)) for s, z in section]
    n = len(section)
    f = bm.faces.new(r0)
    f.material_index = cap_mi
    f = bm.faces.new(r1[::-1])
    f.material_index = cap_mi
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
        f.material_index = mat_of_edge[i]
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, mats)


def sloped_slab(name, u0, u1, v0, v1, z_at_v0, z_at_v1, t, mats, top_mi=0, side_mi=1):
    """Shed slab sloping along v: top from z_at_v0 (at v0) to z_at_v1 (at v1), thickness t."""
    sec = [(v0, z_at_v0 - t), (v1, z_at_v1 - t), (v1, z_at_v1), (v0, z_at_v0)]
    return prism(name, sec, "u", u0, u1, mats, [side_mi, side_mi, top_mi, side_mi], cap_mi=side_mi)


ROOF = ["MAT_RoofShingle", "MAT_TrimWhite"]


def unit(tag, siding, ps, pn, z_base, rake0, rake1, split, eave_entry, eave_bay, eave_n,
         wall0, wall1, wall_entry, wall_bay, wall_n, entry_is_west=True):
    """One townhouse: entry-strip and bay wall prisms (gable ends E / W) and the two matching roof slabs."""
    vr, zr = ridge(ps, pn)
    # entry strip on the W, bay on the E (both units)
    strips = [("Entry", wall0, split, rake0, split, wall_entry, eave_entry),
              ("Bay", split, wall1, split, rake1, wall_bay, eave_bay)]
    for nm, wu0, wu1, ru0, ru1, wv, ev in strips:
        sec = [(wv, z_base), (wall_n, z_base), (wall_n, plane(pn, wall_n) - T_ROOF), (vr, zr - T_ROOF),
               (wv, plane(ps, wv) - T_ROOF)]
        prism(f"M_{tag}_{nm}_Walls", sec, "u", wu0, wu1, [siding], [0, 0, 0, 0, 0], cap_mi=0)
        rsec = [(ev, plane(ps, ev) - T_ROOF), (vr, zr - T_ROOF), (eave_n, plane(pn, eave_n) - T_ROOF),
                (eave_n, plane(pn, eave_n)), (vr, zr), (ev, plane(ps, ev))]
        prism(f"M_{tag}_{nm}_Roof", rsec, "u", ru0, ru1, ROOF, [1, 1, 1, 0, 0, 1], cap_mi=1)
    return vr, zr


def front_gable(tag, siding, ps, pk_z, front_v, eave_v, wall_v, ru0, ru1, wu0, wu1):
    """Front gable over the bay, spanning the whole bay (facade pass, Street View Nov 2024: on both units the gable's
    rakes run from bay corner to bay corner, siding up to the peak, no attic window). Rakes ru0..ru1, wall wu0..wu1,
    peak at the rake centre, rise = pk_z - bay eave height (the lidar peak)."""
    z_e = plane(ps, eave_v)
    pk_u = (ru0 + ru1) / 2
    half = (ru1 - ru0) / 2
    slope = (pk_z - z_e) / half
    back_v = (pk_z - ps[0]) / ps[1]  # the horizontal ridge meets the main slope
    sec = [(ru0, z_e - T_ROOF), (pk_u, pk_z - T_ROOF), (ru1, z_e - T_ROOF), (ru1, z_e),
           (pk_u, pk_z), (ru0, z_e)]
    # section runs W -> peak -> E along the bottom, then back over the top
    prism(f"M_{tag}_FrontGable_Roof", sec, "v", front_v, back_v, ROOF, [1, 1, 1, 0, 0, 1], cap_mi=1)
    zr = lambda uu: pk_z - T_ROOF - slope * abs(uu - pk_u) - 0.02  # noqa: E731
    zw = z_e - T_ROOF
    wsec = [(wu0, zw - 1.0), (wu1, zw - 1.0), (wu1, zr(wu1)), (pk_u, zr(pk_u)), (wu0, zr(wu0))]
    prism(f"M_{tag}_FrontGable_Wall", wsec, "v", wall_v, back_v - 0.3, [siding], [0, 0, 0, 0, 0], cap_mi=0)
    print(tag, "front gable u", round(ru0, 2), "..", round(ru1, 2), "peak", round(pk_u, 2), "slope", round(slope, 3),
          "v", front_v, "..", round(back_v, 2))
    return pk_u, slope


# ---- W unit (4631) ----
vrw, zrw = unit("W", "MAT_SidingCream", W_S, W_N, Z_BASE_W, W_RAKE_U, PARTY_U, W_SPLIT_U, W_EAVE_ENTRY_V,
                W_EAVE_BAY_V, W_EAVE_N_V, W_WALL_U0, PARTY_U, W_WALL_ENTRY_V, W_WALL_BAY_V, W_WALL_N_V)
W_FG = front_gable("W", "MAT_SidingCream", W_S, W_FG_Z, W_FG_FRONT_V, W_EAVE_BAY_V, W_WALL_BAY_V,
                   W_SPLIT_U - 0.15, PARTY_U, W_SPLIT_U, PARTY_U)
cu0, cu1, cv0, cv1, cz0, cz1 = W_CAN
sloped_slab("M_W_RearCanopy", cu0, cu1, cv0, cv1, cz0, cz1, 0.12, ROOF)
lu0, lu1, lv0, lv1, lp = W_LEANTO
_lz = lambda uu: lp[0] + lp[1] * uu + lp[2] * (lv0 + lv1) / 2  # noqa: E731  (v term: 0.15 m over the run, dropped)
prism("M_W_SideLeanTo_Roof", [(lu0, _lz(lu0) - 0.15), (lu1, _lz(lu1) - 0.15), (lu1, _lz(lu1)), (lu0, _lz(lu0))],
      "v", lv0, lv1, ROOF, [1, 1, 0, 1], cap_mi=1)
for nm, (bu0, bu1, bv0, bv1, btop) in (("Low", W_CHASE_LOW), ("High", W_CHASE_HIGH)):
    add_box(f"M_W_Chase_{nm}", bu0, bu1, bv0, bv1, Z_BASE_W, btop, ["MAT_SidingCream"])

# ---- E unit (4633) ----
vre, zre = unit("E", "MAT_SidingWhite", E_S, E_N, Z_BASE_E, PARTY_U, E_RAKE_U, E_SPLIT_U, E_EAVE_ENTRY_V,
                E_EAVE_BAY_V, E_EAVE_N_V, PARTY_U, E_WALL_U1, E_WALL_ENTRY_V, E_WALL_BAY_V, E_WALL_N_V)
E_FG = front_gable("E", "MAT_SidingWhite", E_S, E_FG_Z, E_FG_FRONT_V, E_EAVE_BAY_V, E_WALL_BAY_V,
                   E_SPLIT_U - 0.15, E_RAKE_U, E_SPLIT_U, E_WALL_U1)

# ---- porches: shed roof slab + the garage / basement storey under the porch deck ----
for tag, (pu0, pu1, pv0, pv1, pp), floor, zb in (("W", W_PORCH, W_PORCH_FLOOR, Z_BASE_W),
                                                  ("E", E_PORCH, E_PORCH_FLOOR, Z_BASE_E)):
    sloped_slab(f"M_{tag}_PorchRoof", pu0, pu1, pv0, pv1, plane(pp, pv0), plane(pp, pv1), 0.15, ROOF)
    add_box(f"M_{tag}_Garage", pu0 + 0.15, pu1 - (0.0 if tag == "W" else 0.10), pv0 + 0.20, pv1 - 0.05, zb, floor,
            ["MAT_Concrete"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b_ in built:
    print("built", b_)
print("RIDGE W", round(vrw, 3), round(zrw, 3), "E", round(vre, 3), round(zre, 3))
print("Z_GROUND W", round(min(_gw), 2), "..", round(max(_gw), 2), "E", round(min(_ge), 2), "..", round(max(_ge), 2),
      "Z_BASE", Z_BASE_W, Z_BASE_E, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
