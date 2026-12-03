"""Door-height islands vs DEM (read-only)."""
import bpy, json, math, bmesh
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/greek_house_27630030/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
C, S = math.cos(math.radians(-23.6)), math.sin(math.radians(-23.6))
def G(x, y): return (x * C + y * S, -x * S + y * C)
root = bpy.data.collections["GREEK_HOUSE_27630030"]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
for c in walk(root):
    for o in c.objects:
        if o.type != "MESH" or o.hide_render: continue
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        seen = set()
        for f0 in bm.faces:
            if f0.index in seen: continue
            st = [f0]; isl = []; seen.add(f0.index)
            while st:
                f = st.pop(); isl.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen: seen.add(g.index); st.append(g)
            ws = [o.matrix_world @ v.co for f in isl for v in f.verts]
            zlo = min(p.z for p in ws); zhi = max(p.z for p in ws)
            mats = {o.data.materials[f.material_index].name for f in isl if o.data.materials}
            if 1.9 < zhi - zlo < 3.2 and ("MAT_MetalPanel" in mats or "MAT_GlassDark" in mats or "MAT_WhitePanel" in mats or "MAT_DarkBronze" in mats):
                cx = sum(p.x for p in ws) / len(ws); cy = sum(p.y for p in ws) / len(ws)
                xs = [p.x for p in ws]; ys = [p.y for p in ws]
                gl = [gz(x, y) for x in (min(xs), max(xs)) for y in (min(ys), max(ys))]
                u, v = G(cx, cy)
                print("DOORISH", o.name, sorted(mats), "u,v", round(u, 2), round(v, 2), "z", round(zlo, 2), round(zhi, 2), "grade", round(min(gl), 2), round(max(gl), 2), "gap", round(zlo - max(gl), 2), "faces", len(isl))
        bm.free()
