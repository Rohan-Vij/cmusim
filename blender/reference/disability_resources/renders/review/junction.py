"""Vertices of Delta Tau Delta's street frame / podium / terrace near the shared line u 332.5 (grid G +29.1), read-only."""
import bpy, math, collections
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.1); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
with bpy.data.libraries.load(f"{ROOT}/blender/delta_tau_delta_house.blend", link=True) as (src, dst):
    dst.collections = ["DELTA_TAU_DELTA_HOUSE"]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
for src_name, c in (("DTD", dst.collections[0]), ("DR", bpy.data.collections["DISABILITY_RESOURCES"])):
    for cc in walk(c):
        for o in cc.objects:
            if o.type != "MESH" or o.hide_render: continue
            if src_name == "DTD" and o.name not in ("M_Frame", "M_Podium", "F_Terrace", "M_Link", "F_Terrace_rail"): continue
            if src_name == "DR" and o.name not in ("M_Band", "M_Beam", "M_Pier_0_Low", "M_Pier_0_Up", "M_Deck", "F_Band_coping", "M_Store", "F_Shop_skin"): continue
            me = o.data; M = o.matrix_world
            # faces near the junction: report faces whose centre is within u 330.5..334, v > -567
            rows = collections.defaultdict(list)
            for p in me.polygons:
                pts = [M @ me.vertices[i].co for i in p.vertices]
                g = [G(q.x, q.y) for q in pts]
                cu = sum(t[0] for t in g) / len(g); cv = sum(t[1] for t in g) / len(g)
                if not (330.5 < cu < 334.0 and cv > -567): continue
                n = (M.to_3x3() @ p.normal).normalized(); nu, nv = n.x * C + n.y * S, -n.x * S + n.y * C
                mat = me.materials[p.material_index].name if me.materials else "?"
                print(src_name, o.name, mat, "n(u,v,z)=(%.2f,%.2f,%.2f)" % (nu, nv, n.z),
                      "u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f" % (min(t[0] for t in g), max(t[0] for t in g), min(t[1] for t in g), max(t[1] for t in g), min(q.z for q in pts), max(q.z for q in pts)))
