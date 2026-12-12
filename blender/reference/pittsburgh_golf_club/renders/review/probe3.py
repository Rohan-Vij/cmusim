# Review probe 3 (read-only): awning geometry in the door frame, collider parts around it, F_Approach pads.
import bpy, math, sys, json
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
from mathutils import Vector
th = math.radians(-13.3); eu = (math.cos(th), math.sin(th)); ev = (-math.sin(th), math.cos(th))
X0, Y0 = 520.51, -537.41
def uv(p): x, y = p.x - X0, p.y - Y0; return (x * eu[0] + y * eu[1], x * ev[0] + y * ev[1])
o = bpy.data.objects["F_Awning"]; M = o.matrix_world
for p in o.data.polygons:
    pts = [M @ o.data.vertices[i].co for i in p.vertices]
    U = [uv(q) for q in pts]
    print("AWN", o.data.materials[p.material_index].name, "u", round(min(a for a, b in U), 2), round(max(a for a, b in U), 2),
          "v", round(min(b for a, b in U), 2), round(max(b for a, b in U), 2), "z", round(min(q.z for q in pts), 2), round(max(q.z for q in pts), 2))
built, rep = proxies.build_all(bpy.data.collections["PITTSBURGH_GOLF_CLUB"], "pittsburgh_golf_club")
col = [b for b in built if b.name.startswith("COLLIDER")][0]
for p in col.data.polygons:
    pts = [col.matrix_world @ col.data.vertices[i].co for i in p.vertices]
    U = [uv(q) for q in pts]
    if all(-2 < a < 7 and -4 < b < 1.5 for a, b in U) and min(q.z for q in pts) > 47.5 and max(q.z for q in pts) < 50:
        print("COLF u", round(min(a for a, b in U), 2), round(max(a for a, b in U), 2), "v", round(min(b for a, b in U), 2), round(max(b for a, b in U), 2),
              "z", round(min(q.z for q in pts), 2), round(max(q.z for q in pts), 2), "n", tuple(round(c, 2) for c in p.normal))
proxies.remove(built)
# F_Approach parts summary (loose islands)
import bmesh
ap = bpy.data.objects["F_Approach"]; bm = bmesh.new(); bm.from_mesh(ap.data); bm.transform(ap.matrix_world)
seen = set(); 
for f in bm.faces:
    if f.index in seen: continue
    stack = [f]; isl = []
    while stack:
        g = stack.pop()
        if g.index in seen: continue
        seen.add(g.index); isl.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: stack.append(h)
    vs = {v for g in isl for v in g.verts}
    xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
    print("PAD", len(isl), "x", round(min(xs), 2), round(max(xs), 2), "y", round(min(ys), 2), round(max(ys), 2), "z", round(min(zs), 2), round(max(zs), 2))
