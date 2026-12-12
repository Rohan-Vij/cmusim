import bpy, bmesh, math
from mathutils import Vector
dg = bpy.context.evaluated_depsgraph_get()
for name in ["Trim_S", "Tracery_E", "Tracery_S"]:
    o = bpy.data.objects[name]
    bm = bmesh.new(); bm.from_mesh(o.evaluated_get(dg).to_mesh()); bm.transform(o.matrix_world); bm.normal_update()
    seen = set(); shown = 0; nin = 0; nall = 0; area_in = 0.0
    for f in bm.faces:
        if f.index in seen: continue
        comp = []; st = [f]; seen.add(f.index)
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        c = sum((v.co for g in comp for v in g.verts), Vector()) / sum(len(g.verts) for g in comp)
        dots = [g.normal.dot(g.calc_center_median() - c) for g in comp]
        inward = sum(1 for d in dots if d < -1e-6)
        nall += 1
        if inward == len(comp):
            nin += 1; area_in += sum(g.calc_area() for g in comp)
            if shown < 2:
                shown += 1
                print(name, "comp faces", len(comp), "all inward; centroid", tuple(round(x, 2) for x in c), "dims", [round(max(v.co[k] for g in comp for v in g.verts) - min(v.co[k] for g in comp for v in g.verts), 3) for k in range(3)])
    print(name, "fully-inward comps", nin, "of", nall, "area", round(area_in, 2))
