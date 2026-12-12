"""Read-only: faces whose normal disagrees with bmesh's outward recalculation (massing, closed meshes), and the north block's
upper faces. Never saves."""
import bpy, bmesh, math
TH = math.radians(24.0); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (round(x * C + y * S, 2), round(-x * S + y * C, 2))
for o in bpy.data.collections["ST_PAUL_CATHEDRAL_RECTORY_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    orig = [f.normal.copy() for f in bm.faces]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bad = [(i, f) for i, f in enumerate(bm.faces) if f.normal.dot(orig[i]) < 0]
    area = sum(f.calc_area() for i, f in bad)
    print("NORM", o.name, "flipped", len(bad), "area", round(area, 1))
    for i, f in bad[:12]:
        c = f.calc_center_median(); print("   F", G(c.x, c.y), round(c.z, 2), "orig n", tuple(round(v, 2) for v in orig[i]), "area", round(f.calc_area(), 2), o.data.materials[f.material_index].name)
    bm.free()
o = bpy.data.objects["M_NorthBlock"]; M = o.matrix_world
for p in o.data.polygons:
    c = M @ p.center
    if c.z > 22.8 and p.area > 0.5:
        print("NB_TOP", G(c.x, c.y), round(c.z, 2), "n", tuple(round(v, 2) for v in p.normal), "area", round(p.area, 2), o.data.materials[p.material_index].name)
