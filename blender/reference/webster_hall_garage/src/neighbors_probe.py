# Analysis only (never saves): import the Webster Hall and Bellefield Towers hero glbs and dump their geometry near the
# garage in frame G, so the garage meets them cleanly.
#   blender -b blender/webster_hall_garage.blend --python blender/reference/webster_hall_garage/src/neighbors_probe.py
import math
import bpy
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY, A = -524.766, 257.883, math.radians(22.25)
C, S = math.cos(A), math.sin(A)
out = []
for slug in ("webster_hall", "bellefield_towers"):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{ROOT}/public/models/{slug}.glb")
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in new:
        M = o.matrix_world
        V = np.array([tuple(M @ v.co) for v in o.data.vertices])
        if not len(V):
            continue
        u = (V[:, 0] - OX) * C + (V[:, 1] - OY) * S
        v = -(V[:, 0] - OX) * S + (V[:, 1] - OY) * C
        m = (v > -4) & (u > -35) & (u < 60)
        if m.sum():
            out.append((slug, o.name, int(m.sum()), u[m].min(), u[m].max(), v[m].min(), v[m].max(), V[m, 2].min(), V[m, 2].max()))
        if o.name.startswith("SHADOW") or o.name.startswith("COLLIDER"):
            np.save(f"{ROOT}/blender/reference/webster_hall_garage/src/_nb_{o.name}.npy", np.c_[u, v, V[:, 2]])
for r in out:
    print("NB %-18s %-34s n%5d u %7.2f..%7.2f v %6.2f..%6.2f z %6.2f..%6.2f" % r)
