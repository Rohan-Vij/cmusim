"""Read-only: for each closed component, count faces whose normal points toward the component centroid."""
import bpy, bmesh, math
SL = "BELLEFIELD_CHURCH_TOWER"
TH = math.radians(20.0); C, S = math.cos(TH), math.sin(TH); OX, OY = -539.40, 203.00
def UV(p): dx, dy = p.x - OX, p.y - OY; return (round(dx * C + dy * S, 2), round(-dx * S + dy * C, 2), round(p.z, 2))
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, "cull", m.use_backface_culling)
dg = bpy.context.evaluated_depsgraph_get()
for o in [o for o in bpy.data.objects if o.type == "MESH" and any(c.name.startswith(SL) for c in o.users_collection)]:
    bm = bmesh.new(); bm.from_mesh(o.evaluated_get(dg).to_mesh()); bm.transform(o.matrix_world); bm.normal_update()
    seen = set(); tot = 0; inv = 0; inv_area = 0.0; ex = []
    comps = 0; incon = 0
    for f in bm.faces:
        if f.index in seen: continue
        comp = []; stack = [f]; seen.add(f.index)
        while stack:
            g = stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        comps += 1
        # winding consistency across shared edges
        for g in comp:
            for e in g.edges:
                if len(e.link_faces) == 2:
                    a, b = e.link_faces
                    # consistent if the edge is traversed in opposite directions
                    def dirn(face):
                        vs = list(face.verts)
                        i = vs.index(e.verts[0]); j = vs.index(e.verts[1])
                        return (j - i) % len(vs) == 1
                    if dirn(a) == dirn(b): incon += 1
        vol = 0.0
        for g in comp:
            vs = [v.co for v in g.verts]
            for i in range(1, len(vs) - 1): vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
        closed = all(len(e.link_faces) == 2 for g in comp for e in g.edges)
        if closed and vol < -1e-6:
            inv += 1; inv_area += sum(g.calc_area() for g in comp)
            if len(ex) < 3: ex.append((len(comp), round(vol, 4), UV(sum((g.calc_center_median() for g in comp), comp[0].calc_center_median()*0)/len(comp)), sorted({o.material_slots[g.material_index].material.name for g in comp})))
    print(f"{o.name}: comps {comps}, inconsistent-edge pairs {incon//2}, inverted closed comps {inv} (area {inv_area:.2f} m2)", ex)
