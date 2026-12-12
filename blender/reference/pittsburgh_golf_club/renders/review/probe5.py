# Review probe 5 (read-only): west porch stair profile (collider + render) along the flight.
import bpy, math, sys, json
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
from mathutils import Vector
from mathutils.bvhtree import BVHTree
d = json.load(open(ROOT + "/blender/reference/pittsburgh_golf_club/ref.json"))["dem"]
def dem(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i = int(math.floor(fx)); j = int(math.floor(fy)); tx = fx - i; ty = fy - j
    g = lambda a, b: d["z"][min(max(b, 0), d["ny"] - 1) * d["nx"] + min(max(a, 0), d["nx"] - 1)]
    return (g(i, j) * (1 - tx) + g(i + 1, j) * tx) * (1 - ty) + (g(i, j + 1) * (1 - tx) + g(i + 1, j + 1) * tx) * ty
th = math.radians(-14.9)
W = lambda u, v: (u * math.cos(th) - v * math.sin(th), u * math.sin(th) + v * math.cos(th))
built, rep = proxies.build_all(bpy.data.collections["PITTSBURGH_GOLF_CLUB"], "pittsburgh_golf_club")
col = [b for b in built if b.name.startswith("COLLIDER")][0]
T = BVHTree.FromPolygons([col.matrix_world @ v.co for v in col.data.vertices], [list(p.vertices) for p in col.data.polygons])
ap = bpy.data.objects["F_Approach"]
R = BVHTree.FromPolygons([ap.matrix_world @ v.co for v in ap.data.vertices], [list(p.vertices) for p in ap.data.polygons])
for v in (-411.8, -412.25, -412.7):
    row = []
    for k in range(0, 31):
        u = 672.5 + k * 0.25; x, y = W(u, v)
        h = T.ray_cast(Vector((x, y, 56)), Vector((0, 0, -1)), 20); a = R.ray_cast(Vector((x, y, 56)), Vector((0, 0, -1)), 20)
        row.append(f"{u:.2f}:{(h[0].z if h[0] else 0):.2f}/{(a[0].z if a[0] else 0):.2f}/{dem(x, y):.2f}")
    print("STAIR v", v); print("   ", " ".join(row))
proxies.remove(built)
