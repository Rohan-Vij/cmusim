"""Read-only collider probe (export pass, review defect 1): builds COLLIDER_ROSELAWN_HOUSES_11 with kit/proxies, casts
rays down through both porch step openings and along the walk line onto each deck, prints the hits, removes the proxies.
Never saves the .blend.
    blender -b blender/roselawn_houses_11.blend --python blender/reference/roselawn_houses_11/renders/review/collider_probe.py
"""
import sys, math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
G = lambda u, v: (u * C - v * S, u * S + v * C)
built, rep = proxies.build_all(bpy.data.collections["ROSELAWN_HOUSES_11"], "roselawn_houses_11")
col = bpy.data.objects["COLLIDER_ROSELAWN_HOUSES_11"]
dg = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(col, dg)
mw = col.matrix_world
print("COLLIDER tris", rep["COLLIDER_ROSELAWN_HOUSES_11"]["tris"])
ok = True
for nm, vc in (("S", -585.35), ("N", -573.28)):
    for u in (393.45, 393.30, 393.60, 394.5):
        hits, z = [], 40.0
        while True:
            x, y = G(u, vc)
            h = bvh.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)), 40)
            if h[0] is None:
                break
            hits.append(round(h[0].z, 2))
            z = h[0].z - 0.005
        print("RAY", nm, "u", u, "v", vc, "hits", hits)
    # clear height over the top tread / deck under the post line: lowest overhead hit above the deck surface
    x, y = G(393.45, vc)
    up = bvh.ray_cast(Vector((x, y, 22.0)), Vector((0, 0, 1)), 10)
    x2, y2 = G(393.0, vc)
    dn = bvh.ray_cast(Vector((x2, y2, 30.0)), Vector((0, 0, -1)), 15)   # top tread just outside the deck edge
    # first overhead surface above the deck at u 393.45
    deck = bvh.ray_cast(Vector((x, y, 24.0)), Vector((0, 0, -1)), 5)
    beam = bvh.ray_cast(Vector((x, y, deck[0].z + 0.01)), Vector((0, 0, 1)), 10)
    clear_deck = beam[0].z - deck[0].z
    clear_tread = beam[0].z - dn[0].z if dn[0] is not None else None
    print("CLEAR", nm, "deck", round(deck[0].z, 3), "overhead", round(beam[0].z, 3), "clear over deck", round(clear_deck, 3),
          "top tread", round(dn[0].z, 3), "clear over top tread", round(clear_tread, 3))
    ok &= clear_deck >= 2.2 and clear_tread >= 2.0
    # horizontal walk at chest (1.0 m) and head (1.75 m) height over each step from u 390 to 396.5
    for hgt in (1.0, 1.75):
        u = 389.5
        blocked = None
        while u < 396.5:
            x, y = G(u, vc)
            d = bvh.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)), 40)
            # floor under the walker: highest surface below 23.5 + ... use first downward hit under head height
            zf = None
            zz = 30.0
            while True:
                hh = bvh.ray_cast(Vector((x, y, zz)), Vector((0, 0, -1)), 30)
                if hh[0] is None:
                    break
                if hh[0].z < 23.2:
                    zf = hh[0].z
                    break
                zz = hh[0].z - 0.005
            if zf is None:
                zf = 21.5 if vc > -580 else 22.0
            dirn = Vector((C, S, 0))
            f = bvh.ray_cast(Vector((x, y, zf + hgt)), dirn, 0.25)
            if f[0] is not None and blocked is None:
                blocked = round(u, 2)
            u += 0.1
        print("WALK", nm, "height", hgt, "first block at u", blocked)
print("COLLIDER_PROBE_OK", ok)
proxies.remove(built)
