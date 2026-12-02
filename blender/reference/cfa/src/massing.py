"""College of Fine Arts massing (PASS 1). Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/cfa.blend \
        --python blender/reference/cfa/src/massing.py

Rebuilds CFA > CFA_MASSING and saves the .blend.

Plan numbers are in the campus grid frame G shared with Baker / Doherty: u along TH = -15.04 deg (CCW from east, ESE,
along the Mall), v = 90 deg further (NNE):
    x = u cos TH - v sin TH,  y = u sin TH + v cos TH        (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
CFA closes the east end of the Mall: its main (Mall) front faces -u (WNW, toward Hamerschlag), the back faces +u
(Kraus Campo / Purnell), the north pavilion faces the Fine Arts parking lot (+v), the south pavilion Hunt / Posner (-v).

Plan (all lidar; z = NAVD88 - 272): a hollow rectangle u 290.85..331.6 x v -351.3..-272.0.
  * NP / SP: north and south pavilions, full depth (u 291.9 / 291.6 .. 331.6), hipped roofs (slope ~0.48-0.51) from
    eaves ~44.0 up to a raised flat deck 48.3 (deck ~0.8 m proud of where the slopes would reach).
  * BR: back range along the Kraus Campo side (u 314.0..331.6) between the pavilions: gabled, slopes 0.48 / 0.51,
    with a raised flat ridge cap 48.25 (u 321.65..324.1) that joins the two pavilion decks.
  * CB: the low central block on the Mall (two storeys, the five arched niches): flat membrane roof 33.72 filling the
    "courtyard" (u 290.85..314.0, v -331.0..-292.3), with a front parapet (34.68), a sloped attic band (34.8..35.15)
    behind it, an octagonal skylight lantern (top 35.66) on the axis and two low ridged skylights either side.
Each massing block is a convex solid: plan rectangle (u0, u1, v0, v1), cut from below at local ground - 1 m (or ZBOT)
and from above by the MINIMUM of its roof planes. Blocks overlap where roofs interpenetrate (the union is the building).
A plane is (z0, dz/du, dz/dv, u_ref, v_ref):  z = z0 + dz/du (u - u_ref) + dz/dv (v - v_ref).
Plane fits: src/planefit.py on raw REF lidar (median |res| 0.02-0.05 m); edges: src/edges.py. See ../NOTES.md.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/cfa/ref.json"
SLUG_COLL = "CFA"
TH = -15.04
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


# The 1 m max-surface DSM stores the uphill edge of each cell, so it reads above a sloped plane fit; pitched planes
# are lifted ROOF_LIFT toward it (as on Baker / Doherty). Set 0 to model the raw fit exactly.
ROOF_LIFT = 0.12


def flat(z):
    return (z, 0.0, 0.0, 0.0, 0.0)


def abs_plane(a, b, c):
    """planefit.py 'abs' form z = a + b u + c v."""
    return (a, b, c, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------
# Wall / eave lines (G frame, raw-point roof edges)
U_FRONT_CB = 290.85     # central block front (cornice / parapet line on the Mall)
U_FRONT_NP = 291.9      # north pavilion front eave
U_FRONT_SP = 291.6      # south pavilion front eave
U_BACK = 331.6          # back eave (Kraus Campo side), whole length
U_COURT = 314.0         # back range west eave = back of the central block
V_N = -272.0            # north eave (parking lot side)
V_S = -351.3            # south eave (Hunt / Posner side)
V_NP_IN = -292.3        # north pavilion inner (courtyard-side) eave
V_SP_IN = -331.0        # south pavilion inner eave

# raised flat decks on the hips
NP_DECK = (299.3, 324.2, -285.4, -279.6, 48.35)
SP_DECK = (299.0, 324.2, -343.7, -338.2, 48.30)
BR_CAP = (321.65, 324.1, -338.2, -285.4, 48.25)

P = {
    # north pavilion
    "NP_W": abs_plane(-98.727, 0.4863, -0.0025),
    "NP_N": abs_plane(-93.718, -0.0026, -0.5092),
    "NP_S": abs_plane(181.308, 0.0009, 0.4707),
    "NP_E": abs_plane(206.026, -0.4866, 0.0021),
    # south pavilion
    "SP_W": abs_plane(-93.847, 0.4758, 0.0027),
    "SP_S": abs_plane(210.813, -0.0008, 0.4744),
    "SP_N": abs_plane(-122.897, -0.0040, -0.5081),
    "SP_E": abs_plane(205.671, -0.4816, 0.0059),
    # back range
    "BR_W": abs_plane(-108.683, 0.4824, -0.0033),
    "BR_E": abs_plane(219.233, -0.5263, 0.0027),
}

# central block roof features
CB_ROOF = 33.72
OCT_C = (304.05, -311.9)        # octagonal lantern centre
OCT_TOP = (300.2, 308.0, -317.1, -306.7, 35.66)   # flat top rectangle (before chamfers)
OCT_SLOPE = 0.85
OCT_CHAMFER = 4.95              # distance of the top's diagonal faces from the centre (along the diagonal)


def lantern_planes():
    u0, u1, v0, v1, zt = OCT_TOP
    s = OCT_SLOPE
    pl = [(zt, s, 0.0, u0, 0.0), (zt, -s, 0.0, u1, 0.0), (zt, 0.0, s, 0.0, v0), (zt, 0.0, -s, 0.0, v1), flat(zt)]
    uc, vc = OCT_C
    r2 = 1.0 / math.sqrt(2.0)
    for su in (1, -1):
        for sv in (1, -1):
            # z = zt + s (d - (su (u-uc) + sv (v-vc)) / sqrt2)
            pl.append((zt + s * OCT_CHAMFER, -s * su * r2, -s * sv * r2, uc, vc))
    return pl


BLOCKS = [
    # ---- pavilions (hip bodies) + raised decks
    ("M_NorthPavilion", (U_FRONT_NP, U_BACK, V_NP_IN, V_N), [P["NP_W"], P["NP_N"], P["NP_S"], P["NP_E"], flat(48.35)],
     "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_NorthDeck", NP_DECK[:4], [flat(NP_DECK[4])], "MAT_MetalRoof", "MAT_MetalRoof"),
    ("M_SouthPavilion", (U_FRONT_SP, U_BACK, V_S, V_SP_IN), [P["SP_W"], P["SP_S"], P["SP_N"], P["SP_E"], flat(48.30)],
     "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_SouthDeck", SP_DECK[:4], [flat(SP_DECK[4])], "MAT_MetalRoof", "MAT_MetalRoof"),
    # mechanical / vent box on the south deck
    ("M_SouthDeckVent", (316.0, 318.9, -344.0, -341.3), [flat(49.40)], "MAT_MetalRoof", "MAT_MetalRoof"),
    # ---- back range (gable between the decks) + ridge cap
    ("M_BackRange", (U_COURT, U_BACK, SP_DECK[3], NP_DECK[2]), [P["BR_W"], P["BR_E"], flat(48.25)],
     "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_BackRidgeCap", BR_CAP[:4], [flat(BR_CAP[4])], "MAT_MetalRoof", "MAT_MetalRoof"),
    # ---- central block on the Mall
    ("M_CentralBlock", (U_FRONT_CB, U_COURT, V_SP_IN, V_NP_IN), [flat(CB_ROOF)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_CentralFrontStrip", (U_FRONT_CB, 296.1, V_SP_IN, V_NP_IN), [flat(34.05)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_CentralParapet", (U_FRONT_CB, 291.8, V_SP_IN, V_NP_IN), [flat(34.68)], "MAT_BuffBrick", "MAT_BuffBrick"),
    ("M_CentralAttic", (292.9, 296.1, V_SP_IN, V_NP_IN), [(34.77, 0.13, 0.0, 293.0, 0.0), flat(35.15)],
     "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_CentralRearStrip", (310.5, U_COURT, V_SP_IN, V_NP_IN), [(33.72, 0.17, 0.0, 310.5, 0.0), flat(34.10)],
     "MAT_BuffBrick", "MAT_RoofMembrane"),
    # two small rooftop units just behind the attic band (white boxes in the imagery)
    ("M_RoofUnitS", (296.1, 297.9, -314.3, -312.3), [flat(34.92)], "MAT_MetalRoof", "MAT_MetalRoof"),
    ("M_RoofUnitN", (296.1, 298.2, -304.1, -301.2), [flat(34.78)], "MAT_MetalRoof", "MAT_MetalRoof"),
    ("M_Lantern", (297.9, 310.2, -319.4, -304.4), lantern_planes(), "MAT_BuffBrick", "MAT_MetalRoof"),
    # south skylight: gable, ridge along u at v -325.2
    ("M_SkylightS", (299.2, 308.3, -328.8, -321.6), [(34.68, 0.0, 0.15, 0.0, -325.2), (34.68, 0.0, -0.15, 0.0, -325.2)],
     "MAT_BuffBrick", "MAT_MetalRoof"),
    # north skylight: gable, ridge along v at u 304.0
    ("M_SkylightN", (300.6, 307.3, -303.7, V_NP_IN), [(34.63, 0.15, 0.0, 304.0, 0.0), (34.63, -0.15, 0.0, 304.0, 0.0)],
     "MAT_BuffBrick", "MAT_MetalRoof"),
]

# Blocks that do not run down to the ground (they start inside the roof body they rise from).
ZBOT = {
    "M_NorthDeck": 46.0, "M_SouthDeck": 46.0, "M_SouthDeckVent": 47.5, "M_BackRidgeCap": 46.5,
    "M_CentralFrontStrip": 32.5, "M_CentralParapet": 32.5, "M_CentralAttic": 32.5, "M_CentralRearStrip": 32.5,
    "M_Lantern": 32.5, "M_RoofUnitS": 33.2, "M_RoofUnitN": 33.2, "M_SkylightS": 32.5, "M_SkylightN": 32.5,
}

MATS = {
    "MAT_BuffBrick": (0.80, 0.71, 0.55, 1),     # cream / buff brick + terra-cotta trim (facade pass refines)
    "MAT_MetalRoof": (0.55, 0.58, 0.55, 1),     # grey-green metal hip roofs (imagery; confirm in facade pass)
    "MAT_RoofMembrane": (0.30, 0.29, 0.28, 1),  # dark flat roof over the central block
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def ground_min(u0, u1, v0, v1, buf=1.5):
    best = None
    for (u, v) in [(a, b) for a in np.linspace(u0 - buf, u1 + buf, 12) for b in np.linspace(v0 - buf, v1 + buf, 12)]:
        x, y = W(u, v)
        i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
        if 0 <= i < NX and 0 <= j < NY:
            z = DZ[j * NX + i]
            best = z if best is None else min(best, z)
    return best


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
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85


def convex_block(name, rect, planes, z_bot, wall_mat, roof_mat):
    """Solid = {u0<=u<=u1, v0<=v<=v1, z>=z_bot, z <= every roof plane}. Vertices by enumerating plane triples."""
    u0, u1, v0, v1 = rect
    if u0 > u1:
        u0, u1 = u1, u0
    if v0 > v1:
        v0, v1 = v1, v0
    H = [((-1, 0, 0), -u0), ((1, 0, 0), u1), ((0, -1, 0), -v0), ((0, 1, 0), v1), ((0, 0, -1), -z_bot)]
    for (z0, b, c, ur, vr) in planes:
        if abs(b) > 0.2 or abs(c) > 0.2:
            z0 += ROOF_LIFT
        a = z0 - b * ur - c * vr                   # z = a + b u + c v  ->  -b u - c v + z <= a
        H.append(((-b, -c, 1.0), a))
    N = np.array([h[0] for h in H], float)
    D = np.array([h[1] for h in H], float)
    pts = []
    n = len(H)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                A = N[[i, j, k]]
                if abs(np.linalg.det(A)) < 1e-9:
                    continue
                p = np.linalg.solve(A, D[[i, j, k]])
                if np.all(N @ p <= D + 1e-6) and not any(np.linalg.norm(p - q) < 1e-4 for q in pts):
                    pts.append(p)
    bm = bmesh.new()
    vs = [bm.verts.new((*W(p[0], p[1]), p[2])) for p in pts]
    bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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


tris = 0
for name, rect, planes, wm, rm in BLOCKS:
    zb = ZBOT.get(name, ground_min(*rect) - 1.0)
    ob = convex_block(name, rect, planes, zb, wm, rm)
    t = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris += t
    print("  %-22s z_bot %6.2f  top %6.2f  tris %d" % (name, zb, max(v.co.z for v in ob.data.vertices), t))
print("massing objects", len(BLOCKS), "triangles", tris)
bpy.ops.wm.save_mainfile()
